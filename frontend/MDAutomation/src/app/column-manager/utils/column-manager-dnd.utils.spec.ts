import { reorderColumn } from './column-manager-dnd.utils';

describe('column-manager-dnd.utils', () => {
  it('reorders columns within the same list without mutating input', () => {
    const columns = [
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 2 }
    ];
    const snapshot = JSON.parse(JSON.stringify(columns));

    const result = reorderColumn(columns, 2, 0);

    expect(result).toEqual([
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 0 },
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 }
    ]);
    expect(columns).toEqual(snapshot);
  });

  it('returns normalized copy when reorder indexes are invalid', () => {
    const columns = [{ name: 'status', label: 'Status', hidden: false, orderNum: 3 }];

    expect(reorderColumn(columns, -1, 0)).toEqual([
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 }
    ]);
  });

  it('reorders columns with canHide false like any other managed column', () => {
    const result = reorderColumn([
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 1, canHide: false },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 2 }
    ], 1, 2);

    expect(result).toEqual([
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2, canHide: false }
    ]);
  });
});
