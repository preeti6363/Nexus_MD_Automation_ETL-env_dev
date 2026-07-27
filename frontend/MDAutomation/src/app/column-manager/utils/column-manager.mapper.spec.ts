import {
  assertUniqueColumnNames,
  buildOrderedSavePayload,
  mapColumnManagerConfigToDto,
  mapTableColumnConfigDtoToConfig,
  normalizeColumns,
  splitColumns
} from './column-manager.mapper';

describe('column-manager.mapper', () => {
  it('normalizes columns, trims values and falls back label to name', () => {
    const columns = normalizeColumns([
      {
        name: '  status  ',
        label: '   ',
        hidden: true,
        orderNum: 10,
        canHide: false,
        metadata: { source: 'api' }
      },
      {
        name: ' batchId ',
        label: ' Batch id ',
        hidden: false,
        orderNum: 2
      },
      {
        name: 'owner',
        label: ' Owner ',
        hidden: null,
        orderNum: null
      }
    ]);

    expect(columns).toEqual([
      {
        name: 'batchId',
        label: 'Batch id',
        hidden: false,
        orderNum: 0
      },
      {
        name: 'status',
        label: 'status',
        hidden: false,
        orderNum: 1,
        canHide: false,
        metadata: { source: 'api' }
      },
      {
        name: 'owner',
        label: 'Owner',
        hidden: false,
        orderNum: 2
      }
    ]);
  });

  it('throws when column name is missing or duplicated after trim', () => {
    expect(() => normalizeColumns([{ name: '   ' }])).toThrowError('Column name is required');
    expect(() =>
      assertUniqueColumnNames([
        { name: ' status ' },
        { name: 'status' }
      ])
    ).toThrowError('Duplicate column name: status');
  });

  it('splits normalized columns into active and hidden lists', () => {
    const result = splitColumns([
      { name: 'hidden-2', hidden: true, orderNum: 3 },
      { name: 'active-1', hidden: false, orderNum: 0 },
      { name: 'hidden-1', hidden: true, orderNum: 1 },
      { name: 'active-2', hidden: false, orderNum: 2 }
    ]);

    expect(result.activeColumns.map((column) => column.name)).toEqual(['active-1', 'active-2']);
    expect(result.activeColumns.map((column) => column.orderNum)).toEqual([0, 1]);
    expect(result.hiddenColumns.map((column) => column.name)).toEqual(['hidden-1', 'hidden-2']);
    expect(result.hiddenColumns.every((column) => column.hidden)).toBeTrue();
  });


  it('builds ordered save payload without moving hidden columns to the end', () => {
    const columns = [
      { name: ' status ', label: ' Status ', hidden: false, orderNum: 10 },
      { name: ' owner ', label: ' Owner ', hidden: true, orderNum: 2 },
      { name: ' batchId ', label: ' Batch ID ', hidden: false, orderNum: 0 }
    ];
    const snapshot = JSON.parse(JSON.stringify(columns));

    const payload = buildOrderedSavePayload(' table.runs ', columns);

    expect(payload).toEqual({
      tableId: 'table.runs',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    });
    expect(columns).toEqual(snapshot);
  });

  it('maps dto payload to config and back to dto with snake_case fields', () => {
    const config = mapTableColumnConfigDtoToConfig({
      table_id: 'table.runs',
      version: 3,
      updated_at: '2026-05-15T10:00:00Z',
      columns: [
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 5 },
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 1 }
      ]
    });

    expect(config).toEqual({
      tableId: 'table.runs',
      version: 3,
      updatedAt: '2026-05-15T10:00:00Z',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ]
    });

    expect(mapColumnManagerConfigToDto(config)).toEqual({
      table_id: 'table.runs',
      version: 3,
      updated_at: '2026-05-15T10:00:00Z',
      columns: [
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 },
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 1 }
      ]
    });
  });

  it('maps config to dto preserving ordered array even when hidden columns are in the middle', () => {
    expect(mapColumnManagerConfigToDto({
      tableId: 'table.runs',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    })).toEqual({
      table_id: 'table.runs',
      columns: [
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 },
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 1 },
        { column_name: 'batchId', column_label: 'Batch ID', hidden: false, order_num: 2 }
      ]
    });
  });

  it('returns empty arrays for empty input', () => {
    expect(normalizeColumns([])).toEqual([]);
    expect(splitColumns([])).toEqual({ activeColumns: [], hiddenColumns: [] });
  });
});
