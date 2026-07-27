import {
  ColumnConfigDto,
  ColumnManagerColumn,
  ColumnManagerColumnGroups,
  ColumnManagerColumnInput,
  ColumnManagerConfig,
  TableColumnConfigDto
} from '../models/column-manager.models';

const COLUMN_NAME_REQUIRED_ERROR = 'Column name is required';
const TABLE_ID_REQUIRED_ERROR = 'Table id is required';

interface IndexedColumn {
  readonly index: number;
  readonly rawOrderNum: number | null;
  readonly column: ColumnManagerColumn;
}

export interface NormalizeColumnsOptions {
  readonly preserveArrayOrder?: boolean;
  readonly forceHidden?: boolean;
}

export function normalizeColumns(
  columns: readonly ColumnManagerColumnInput[] | null | undefined,
  options: NormalizeColumnsOptions = {}
): readonly ColumnManagerColumn[] {
  if (!columns?.length) {
    return [];
  }

  const normalizedColumns = columns.map((column, index) => normalizeColumn(column, index, options));

  assertUniqueColumnNames(normalizedColumns.map((item) => item.column));

  const orderedColumns = options.preserveArrayOrder
    ? normalizedColumns
    : normalizedColumns.slice().sort(compareIndexedColumns);

  return orderedColumns.map(({ column }, index) => ({
    ...column,
    orderNum: index
  }));
}

export function splitColumns(columns: readonly ColumnManagerColumnInput[] | null | undefined): ColumnManagerColumnGroups {
  if (!columns?.length) {
    return {
      activeColumns: [],
      hiddenColumns: []
    };
  }

  const normalizedColumns = normalizeColumns(columns);
  const activeColumns: ColumnManagerColumn[] = [];
  const hiddenColumns: ColumnManagerColumn[] = [];

  normalizedColumns.forEach((column) => {
    if (column.hidden) {
      hiddenColumns.push(column);
      return;
    }

    activeColumns.push(column);
  });

  return {
    activeColumns: normalizeColumns(activeColumns, { preserveArrayOrder: true, forceHidden: false }),
    hiddenColumns: normalizeColumns(hiddenColumns, { preserveArrayOrder: true, forceHidden: true })
  };
}

export function buildOrderedSavePayload(
  tableId: string | null | undefined,
  columns: readonly ColumnManagerColumnInput[] | null | undefined
): ColumnManagerConfig {
  const normalizedTableId = normalizeRequiredText(tableId, TABLE_ID_REQUIRED_ERROR);
  const normalizedColumns = normalizeColumns(columns, { preserveArrayOrder: true });

  return {
    tableId: normalizedTableId,
    columns: normalizedColumns.map((column, index) => ({
      ...column,
      orderNum: index
    }))
  };
}

export function assertUniqueColumnNames(
  columns: readonly Pick<ColumnManagerColumnInput, 'name'>[] | null | undefined
): void {
  if (!columns?.length) {
    return;
  }

  const names = new Set<string>();

  columns.forEach((column) => {
    const normalizedName = normalizeRequiredText(column.name, COLUMN_NAME_REQUIRED_ERROR);

    if (names.has(normalizedName)) {
      throw new Error(`Duplicate column name: ${normalizedName}`);
    }

    names.add(normalizedName);
  });
}

export function mapTableColumnConfigDtoToConfig(dto: TableColumnConfigDto): ColumnManagerConfig {
  const updatedAt = normalizeOptionalText(dto.updated_at) || undefined;

  return {
    tableId: normalizeRequiredText(dto.table_id, TABLE_ID_REQUIRED_ERROR),
    columns: normalizeColumns((dto.columns || []).map(mapColumnConfigDtoToColumn)),
    ...(typeof dto.version === 'number' ? { version: dto.version } : {}),
    ...(updatedAt ? { updatedAt } : {})
  };
}

export function mapColumnManagerConfigToDto(config: ColumnManagerConfig): TableColumnConfigDto {
  const normalizedConfig = buildOrderedSavePayload(config.tableId, config.columns);

  return {
    table_id: normalizedConfig.tableId,
    columns: normalizedConfig.columns.map((column) => ({
      column_name: column.name,
      column_label: column.label,
      hidden: column.hidden,
      order_num: column.orderNum
    })),
    ...(typeof config.version === 'number' ? { version: config.version } : {}),
    ...(config.updatedAt ? { updated_at: config.updatedAt } : {})
  };
}

function mapColumnConfigDtoToColumn(dto: ColumnConfigDto): ColumnManagerColumnInput {
  return {
    name: dto.column_name,
    label: dto.column_label,
    hidden: dto.hidden,
    orderNum: dto.order_num
  };
}

function normalizeColumn(
  column: ColumnManagerColumnInput,
  index: number,
  options: NormalizeColumnsOptions
): IndexedColumn {
  const name = normalizeRequiredText(column.name, COLUMN_NAME_REQUIRED_ERROR);
  const label = normalizeOptionalText(column.label) || name;
  const canHide = column.canHide === false ? false : undefined;
  const rawOrderNum = options.preserveArrayOrder ? index : normalizeOrderNum(column.orderNum);
  const forcedHidden = typeof options.forceHidden === 'boolean' ? options.forceHidden : column.hidden === true;
  const hidden = canHide === false ? false : forcedHidden;
  const metadata = cloneMetadata(column.metadata);

  return {
    index,
    rawOrderNum,
    column: {
      name,
      label,
      hidden,
      orderNum: rawOrderNum === null ? index : rawOrderNum,
      ...(canHide === false ? { canHide: false } : {}),
      ...(metadata ? { metadata } : {})
    }
  };
}

function compareIndexedColumns(a: IndexedColumn, b: IndexedColumn): number {
  if (a.rawOrderNum === null && b.rawOrderNum === null) {
    return a.index - b.index;
  }

  if (a.rawOrderNum === null) {
    return 1;
  }

  if (b.rawOrderNum === null) {
    return -1;
  }

  if (a.rawOrderNum !== b.rawOrderNum) {
    return a.rawOrderNum - b.rawOrderNum;
  }

  return a.index - b.index;
}

function normalizeOrderNum(orderNum: number | null | undefined): number | null {
  if (typeof orderNum !== 'number' || !Number.isFinite(orderNum) || orderNum < 0) {
    return null;
  }

  return orderNum;
}

function normalizeOptionalText(value: string | null | undefined): string {
  return typeof value === 'string' ? value.trim() : '';
}

function normalizeRequiredText(value: string | null | undefined, errorMessage: string): string {
  const normalizedValue = normalizeOptionalText(value);

  if (!normalizedValue) {
    throw new Error(errorMessage);
  }

  return normalizedValue;
}

function cloneMetadata(
  metadata: Readonly<Record<string, unknown>> | null | undefined
): Readonly<Record<string, unknown>> | undefined {
  if (!metadata) {
    return undefined;
  }

  return { ...metadata };
}
