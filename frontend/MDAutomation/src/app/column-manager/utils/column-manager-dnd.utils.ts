import { ColumnManagerColumn } from '../models/column-manager.models';
import { normalizeColumns } from './column-manager.mapper';

export function reorderColumn(
  columns: readonly ColumnManagerColumn[] | null | undefined,
  previousIndex: number,
  currentIndex: number
): readonly ColumnManagerColumn[] {
  const normalizedColumns = normalizeColumns(columns, { preserveArrayOrder: true });

  if (!isValidIndex(previousIndex, normalizedColumns.length) || !isValidIndex(currentIndex, normalizedColumns.length)) {
    return normalizedColumns;
  }

  if (previousIndex === currentIndex) {
    return normalizedColumns;
  }

  const reorderedColumns = normalizedColumns.slice();
  const movedColumn = reorderedColumns[previousIndex];

  reorderedColumns.splice(previousIndex, 1);

  reorderedColumns.splice(currentIndex, 0, movedColumn);

  return normalizeColumns(reorderedColumns, { preserveArrayOrder: true });
}

function isValidIndex(index: number, length: number): boolean {
  return Number.isInteger(index) && index >= 0 && index < length;
}
