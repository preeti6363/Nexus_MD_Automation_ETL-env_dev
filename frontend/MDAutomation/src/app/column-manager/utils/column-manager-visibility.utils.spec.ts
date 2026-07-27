import { setColumnHidden, toggleColumnVisibility } from './column-manager-visibility.utils';

describe('column-manager-visibility.utils', () => {
  it('toggles hidden flag without changing array order or mutating input', () => {
    const columns = [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 },
      { name: 'batchId', label: 'Batch ID', hidden: true, orderNum: 2 }
    ];
    const snapshot = JSON.parse(JSON.stringify(columns));

    const result = toggleColumnVisibility(columns, 1);

    expect(result).toEqual([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
      { name: 'batchId', label: 'Batch ID', hidden: true, orderNum: 2 }
    ]);
    expect(result.map((column) => column.name)).toEqual(['status', 'owner', 'batchId']);
    expect(columns).toEqual(snapshot);
  });

  it('sets hidden flag explicitly while keeping orderNum sequence from the current list order', () => {
    const result = setColumnHidden([
      { name: 'status', label: 'Status', hidden: false, orderNum: 10 },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 3 }
    ], 1, false);

    expect(result).toEqual([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
    ]);
  });

  it('returns normalized copy when index is invalid', () => {
    expect(toggleColumnVisibility([
      { name: 'status', label: 'Status', hidden: false, orderNum: 7 }
    ], -1)).toEqual([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 }
    ]);
  });

  it('throws when trying to hide a column with canHide false', () => {
    expect(() => setColumnHidden([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0, canHide: false }
    ], 0, true)).toThrowError('Column cannot be hidden: status');
  });

  it('allows showing a column with canHide false if an invalid saved state is provided', () => {
    expect(setColumnHidden([
      { name: 'status', label: 'Status', hidden: true, orderNum: 0, canHide: false }
    ], 0, false)).toEqual([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0, canHide: false }
    ]);
  });
});

