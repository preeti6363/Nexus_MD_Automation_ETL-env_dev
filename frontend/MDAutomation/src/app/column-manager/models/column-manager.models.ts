export type ColumnManagerTableId = string;
export type ColumnName = string;

export interface ColumnManagerColumnInput {
  readonly name: ColumnName | null | undefined;
  readonly label?: string | null | undefined;
  readonly hidden?: boolean | null | undefined;
  readonly orderNum?: number | null | undefined;
  readonly canHide?: boolean | null | undefined;
  readonly metadata?: Readonly<Record<string, unknown>> | null | undefined;
}

export interface ColumnManagerColumn {
  readonly name: ColumnName;
  readonly label: string;
  readonly hidden: boolean;
  readonly orderNum: number;
  readonly canHide?: boolean;
  readonly metadata?: Readonly<Record<string, unknown>>;
}

export interface ColumnManagerColumnGroups {
  readonly activeColumns: readonly ColumnManagerColumn[];
  readonly hiddenColumns: readonly ColumnManagerColumn[];
}


export interface ColumnManagerConfig {
  readonly tableId: ColumnManagerTableId;
  readonly columns: readonly ColumnManagerColumn[];
  readonly version?: number;
  readonly updatedAt?: string;
}

export interface ColumnManagerDialogData {
  readonly tableId: ColumnManagerTableId;
  readonly tableLabel?: string;
  readonly columns: readonly ColumnManagerColumn[];
}

export interface ColumnManagerSaveResult {
  readonly tableId: ColumnManagerTableId;
  readonly columns: readonly ColumnManagerColumn[];
}

export interface ColumnManagerVm {
  readonly tableId: ColumnManagerTableId;
  readonly tableLabel?: string;
  readonly columns: readonly ColumnManagerColumn[];
  readonly loading: boolean;
  readonly saving: boolean;
  readonly dirty: boolean;
  readonly errorMessage: string | null;
  readonly canSave: boolean;
}

export interface ColumnManagerState extends ColumnManagerVm {
  readonly initialized: boolean;
  readonly initialColumns: readonly ColumnManagerColumn[];
}

export interface ColumnConfigDto {
  readonly column_name: string;
  readonly column_label: string;
  readonly hidden: boolean;
  readonly order_num: number;
}

export interface TableColumnConfigDto {
  readonly table_id: string;
  readonly columns: readonly ColumnConfigDto[];
  readonly version?: number;
  readonly updated_at?: string;
}

/**
 * Envelope returned by the bulk `GET /mdauto/table-column-settings/all/` endpoint:
 * every saved `TableColumnConfigDto` for the current `X-MDAuto-User`, ordered by `table_id`.
 */
export interface TableColumnConfigListDto {
  readonly settings: readonly TableColumnConfigDto[];
}
