import { ColDef, GridApi } from 'ag-grid-community';

import { ColumnManagerColumn } from '../models/column-manager.models';

export interface ManagedColumnDef extends ColDef {
  readonly field: string;
  readonly columnManager?: ManagedColumnManagerConfig;
}

export interface ManagedColumnManagerConfig {
  readonly label?: string;
  readonly canHide?: boolean;
  readonly hiddenByDefault?: boolean;
  readonly metadata?: Readonly<Record<string, unknown>>;
  readonly system?: boolean;
  readonly systemOrder?: number;
}

/**
 * Builds `ColumnManagerColumn[]` defaults from ag-Grid `ManagedColumnDef[]`.
 *
 * Pure function — no side effects.
 */
export function buildColumnManagerDefaults(
  baseColumnDefs: readonly ManagedColumnDef[]
): ColumnManagerColumn[] {
  return baseColumnDefs.reduce((defaults, col) => {
    if (isSystemColumnDef(col)) {
      return defaults;
    }

    const field = col.field;
    const columnManager = col.columnManager;
    const canHide = columnManager?.canHide === false ? false : undefined;
    const hidden = canHide === false ? false : columnManager?.hiddenByDefault === true;
    const label = normalizeColumnLabel(columnManager?.label || col.headerName, field);
    const metadata = cloneMetadata(columnManager?.metadata);

    defaults.push({
      name: field,
      label,
      hidden,
      orderNum: defaults.length,
      ...(canHide === false ? { canHide: false } : {}),
      ...(metadata ? { metadata } : {}),
    } as ColumnManagerColumn);

    return defaults;
  }, [] as ColumnManagerColumn[]);
}

export function toAgGridColumnDefs(managedColumnDefs: readonly ManagedColumnDef[]): ColDef[] {
  return managedColumnDefs.map(toAgGridColumnDef);
}

/**
 * Merges a saved/remote column config with hardcoded defaults.
 *
 * Rules:
 * - Source of truth for which columns exist is `defaults` (derived from hardcoded baseColumnDefs).
 * - If a column key exists in both `savedConfig` and `defaults`, the saved config overrides
 *   `hidden` and `orderNum` (user preferences).
 * - If a column key exists only in `defaults` (new column), it keeps its hardcoded defaults
 *   and is appended after the last saved orderNum.
 * - If a column key exists only in `savedConfig` (removed column), it is discarded.
 *
 * This function should be called after loading the remote config and before passing columns
 * to the Column Manager dialog or to `applyColumnManagerConfigToGrid`.
 */
export function mergeColumnConfigs(
  savedConfig: readonly ColumnManagerColumn[],
  defaults: readonly ColumnManagerColumn[]
): ColumnManagerColumn[] {
  const savedByKey = new Map(savedConfig.map(c => [c.name, c]));
  const defaultKeys = new Set(defaults.map(c => c.name));

  // Determine max orderNum from saved columns that still exist in defaults
  let maxOrder = -1;
  for (const saved of savedConfig) {
    if (defaultKeys.has(saved.name) && saved.orderNum > maxOrder) {
      maxOrder = saved.orderNum;
    }
  }

  const merged: ColumnManagerColumn[] = [];

  for (const def of defaults) {
    const saved = savedByKey.get(def.name);
    if (saved) {
      // Saved config overrides hidden/orderNum; keep canHide/label/metadata from defaults.
      merged.push({
        ...def,
        hidden: def.canHide === false ? false : saved.hidden,
        orderNum: saved.orderNum,
      });
    } else {
      // New column not in saved config — append after last saved orderNum
      maxOrder++;
      merged.push({
        ...def,
        orderNum: maxOrder,
      });
    }
  }

  return merged;
}

/**
 * Result of applying column manager config to ag-Grid.
 */
export interface ApplyColumnManagerResult {
  /** Reordered/filtered definitions for initialization and the host's runtime snapshot. */
  columnDefs: ColDef[];
}

/**
 * Applies column manager configuration to an ag-Grid instance.
 *
 * Expects `columns` to already be merged (via `mergeColumnConfigs`) so that only
 * columns present in `baseColumnDefs` are included.
 *
 * - Rebuilds `columnDefs` (visible columns in correct order, preserving full ColDef properties).
 * - Updates the live grid definitions and state, fitting columns when visibility changes.
 */
export function applyColumnManagerConfigToGrid(
  columns: readonly ColumnManagerColumn[],
  baseColumnDefs: readonly ManagedColumnDef[],
  gridApi?: GridApi | null
): ApplyColumnManagerResult {
  const sortedManagedColumns = [...columns].sort((a, b) => a.orderNum - b.orderNum);
  const visibleManagedColumns = sortedManagedColumns.filter(c => !c.hidden);
  const systemEntries = getSystemColumnEntries(baseColumnDefs);
  const systemColumnDefs = systemEntries.map(entry => toAgGridColumnDef(entry.columnDef));
  const managedBaseByField = new Map(
    baseColumnDefs
      .filter(columnDef => !isSystemColumnDef(columnDef))
      .map(columnDef => [columnDef.field, toAgGridColumnDef(columnDef)])
  );

  const managedColumnDefs = visibleManagedColumns
    .map(vc => managedBaseByField.get(vc.name))
    .filter((cd): cd is ColDef => cd !== undefined);
  const columnDefs = [...systemColumnDefs, ...managedColumnDefs];

  if (gridApi && !gridApi.isDestroyed()) {
    const displayedFields = new Set(gridApi.getAllDisplayedColumns().map(column => column.getColDef().field));
    const visibilityChanged = displayedFields.size !== columnDefs.length
      || columnDefs.some(columnDef => !displayedFields.has(columnDef.field));
    const systemState = systemEntries.map(entry => ({
      colId: entry.columnDef.field,
      hide: false,
    }));
    const managedState = sortedManagedColumns
      .filter(col => managedBaseByField.has(col.name))
      .map(col => ({
        colId: col.name,
        hide: col.hidden,
      }));
    const state = [...systemState, ...managedState];

    // Fit only after restored columns exist, rather than waiting for the Angular binding.
    gridApi.setGridOption('columnDefs', columnDefs);
    gridApi.applyColumnState({ state, applyOrder: true });

    if (visibilityChanged) {
      gridApi.sizeColumnsToFit();
    }
  }

  return { columnDefs };
}

function toAgGridColumnDef(managedColumnDef: ManagedColumnDef): ColDef {
  const agGridColumnDef = { ...managedColumnDef };

  delete agGridColumnDef.columnManager;
  return { ...agGridColumnDef };
}

interface ManagedColumnDefEntry {
  readonly columnDef: ManagedColumnDef;
  readonly originalIndex: number;
}

function getSystemColumnEntries(baseColumnDefs: readonly ManagedColumnDef[]): ManagedColumnDefEntry[] {
  return baseColumnDefs
    .map((columnDef, originalIndex) => ({ columnDef, originalIndex }))
    .filter(entry => isSystemColumnDef(entry.columnDef))
    .sort((a, b) => getSystemOrder(a) - getSystemOrder(b) || a.originalIndex - b.originalIndex);
}

function isSystemColumnDef(columnDef: ManagedColumnDef): boolean {
  return columnDef.columnManager?.system === true;
}

function getSystemOrder(entry: ManagedColumnDefEntry): number {
  const systemOrder = entry.columnDef.columnManager?.systemOrder;

  return typeof systemOrder === 'number' && Number.isFinite(systemOrder)
    ? systemOrder
    : Number.MAX_SAFE_INTEGER + entry.originalIndex;
}

function normalizeColumnLabel(label: string | null | undefined, fallback: string): string {
  const normalizedLabel = typeof label === 'string' ? label.trim() : '';

  return normalizedLabel || fallback;
}

function cloneMetadata(
  metadata: Readonly<Record<string, unknown>> | null | undefined
): Readonly<Record<string, unknown>> | undefined {
  if (!metadata) {
    return undefined;
  }

  return { ...metadata };
}
