import { ColumnManagerColumn } from '../models/column-manager.models';
import { normalizeColumns } from './column-manager.mapper';

export function toggleColumnVisibility(
  columns: readonly ColumnManagerColumn[] | null | undefined,
  index: number
): readonly ColumnManagerColumn[] {
  const normalizedColumns = normalizeColumns(columns, { preserveArrayOrder: true });

  if (!isValidIndex(index, normalizedColumns.length)) {
    return normalizedColumns;
  }

  return setColumnHidden(normalizedColumns, index, !normalizedColumns[index].hidden);
}

export function setColumnHidden(
  columns: readonly ColumnManagerColumn[] | null | undefined,
  index: number,
  hidden: boolean
): readonly ColumnManagerColumn[] {
  const normalizedColumns = normalizeColumns(columns, { preserveArrayOrder: true });

  if (!isValidIndex(index, normalizedColumns.length)) {
    return normalizedColumns;
  }

  const targetColumn = normalizedColumns[index];
  const nextHidden = hidden === true;

  if (targetColumn.canHide === false && nextHidden) {
    throw new Error(`Column cannot be hidden: ${targetColumn.name}`);
  }

  return normalizedColumns.map((column, columnIndex) => columnIndex === index
    ? {
        ...column,
        hidden: nextHidden
      }
    : column
  );
}

function isValidIndex(index: number, length: number): boolean {
  return Number.isInteger(index) && index >= 0 && index < length;
}

