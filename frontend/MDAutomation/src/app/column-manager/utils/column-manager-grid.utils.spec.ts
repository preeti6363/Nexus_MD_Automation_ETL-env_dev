import { ColumnManagerColumn } from '../models/column-manager.models';
import {
  buildColumnManagerDefaults,
  applyColumnManagerConfigToGrid,
  mergeColumnConfigs,
  ManagedColumnDef,
  toAgGridColumnDefs,
} from './column-manager-grid.utils';

describe('column-manager-grid.utils', () => {
  const sampleColDefs: ManagedColumnDef[] = [
    { field: 'id', headerName: 'ID', checkboxSelection: true },
    { field: 'name', headerName: 'Name' },
    { field: 'status', headerName: 'Status' },
  ];

  describe('buildColumnManagerDefaults', () => {
    it('should create ColumnManagerColumn[] from ManagedColumnDef[] with correct order', () => {
      const result = buildColumnManagerDefaults(sampleColDefs);

      expect(result.length).toBe(3);
      expect(result[0]).toEqual(jasmine.objectContaining({ name: 'id', label: 'ID', hidden: false, orderNum: 0 }));
      expect(result[1]).toEqual(jasmine.objectContaining({ name: 'name', label: 'Name', hidden: false, orderNum: 1 }));
      expect(result[2]).toEqual(jasmine.objectContaining({ name: 'status', label: 'Status', hidden: false, orderNum: 2 }));
    });

    it('should skip system columns and assign sequential order only to managed defaults', () => {
      const result = buildColumnManagerDefaults([
        { field: 'selection', headerName: 'Selection', columnManager: { system: true, systemOrder: 0 } },
        { field: 'name', headerName: 'Name' },
        { field: 'status', headerName: 'Status', columnManager: { hiddenByDefault: true } },
      ]);

      expect(result.map(column => column.name)).toEqual(['name', 'status']);
      expect(result.map(column => column.orderNum)).toEqual([0, 1]);
    });

    it('should mark columns as not hideable from columnManager.canHide false', () => {
      const result = buildColumnManagerDefaults([
        { field: 'id', headerName: 'ID' },
        { field: 'name', headerName: 'Name', columnManager: { canHide: false } },
      ]);

      expect(result[1].canHide).toBe(false);
      expect(result[1].hidden).toBe(false);
    });

    it('should mark columns as hidden by default from columnManager metadata', () => {
      const result = buildColumnManagerDefaults([
        { field: 'status', headerName: 'Status', columnManager: { hiddenByDefault: true } },
      ]);

      expect(result[0].hidden).toBe(true);
    });

    it('should use columnManager label and metadata when provided', () => {
      const result = buildColumnManagerDefaults([
        {
          field: 'status',
          headerName: 'Status',
          columnManager: {
            label: ' Product status ',
            metadata: { source: 'product' },
          },
        },
      ]);

      expect(result[0]).toEqual(jasmine.objectContaining({
        name: 'status',
        label: 'Product status',
        metadata: { source: 'product' },
      }));
    });

    it('should NOT hide a column with canHide false even if hiddenByDefault is set', () => {
      const result = buildColumnManagerDefaults([
        { field: 'status', headerName: 'Status', columnManager: { canHide: false, hiddenByDefault: true } },
      ]);

      expect(result[0].hidden).toBe(false);
      expect(result[0].canHide).toBe(false);
    });

    it('should keep columnManager metadata attached to fields after ColDef reorder', () => {
      const reorderedColDefs: ManagedColumnDef[] = [
        { field: 'status', headerName: 'Status', columnManager: { hiddenByDefault: true } },
        { field: 'id', headerName: 'ID', checkboxSelection: true, columnManager: { canHide: false } },
        { field: 'name', headerName: 'Name' },
      ];

      const result = buildColumnManagerDefaults(reorderedColDefs);

      expect(result.map(c => c.name)).toEqual(['status', 'id', 'name']);
      expect(result.find(c => c.name === 'id')!.canHide).toBe(false);
      expect(result.find(c => c.name === 'id')!.hidden).toBe(false);
      expect(result.find(c => c.name === 'status')!.hidden).toBe(true);
    });

    it('should use field as label fallback when headerName is missing', () => {
      const defs: ManagedColumnDef[] = [{ field: 'myField' }];
      const result = buildColumnManagerDefaults(defs);
      expect(result[0].label).toBe('myField');
    });

    it('should strip columnManager metadata from ag-Grid runtime ColDefs', () => {
      const result = toAgGridColumnDefs([
        { field: 'status', headerName: 'Status', columnManager: { canHide: false, system: true, systemOrder: 0 } },
      ]);

      expect(result).toEqual([{ field: 'status', headerName: 'Status' }]);
      expect('columnManager' in result[0]).toBe(false);
    });
  });

  describe('mergeColumnConfigs', () => {
    const defaults: ColumnManagerColumn[] = [
      { name: 'id', label: 'ID', hidden: false, orderNum: 0, canHide: false },
      { name: 'name', label: 'Name', hidden: false, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 },
    ];

    it('should return defaults when saved config is empty', () => {
      const result = mergeColumnConfigs([], defaults);
      expect(result).toEqual(defaults);
    });

    it('should override hidden/orderNum from saved config for known columns', () => {
      const saved: ColumnManagerColumn[] = [
        { name: 'name', label: 'Name', hidden: true, orderNum: 5 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'id', label: 'ID', hidden: false, orderNum: 1 },
      ];

      const result = mergeColumnConfigs(saved, defaults);

      expect(result.find(c => c.name === 'name')!.hidden).toBe(true);
      expect(result.find(c => c.name === 'name')!.orderNum).toBe(5);
      expect(result.find(c => c.name === 'status')!.orderNum).toBe(0);
      expect(result.find(c => c.name === 'id')!.orderNum).toBe(1);
    });

    it('should NOT hide a canHide false column even if saved config says hidden', () => {
      const saved: ColumnManagerColumn[] = [
        { name: 'id', label: 'ID', hidden: true, orderNum: 0 },
      ];

      const result = mergeColumnConfigs(saved, defaults);
      expect(result.find(c => c.name === 'id')!.hidden).toBe(false);
    });

    it('should discard columns from saved config that are not in defaults', () => {
      const saved: ColumnManagerColumn[] = [
        { name: 'id', label: 'ID', hidden: false, orderNum: 0 },
        { name: 'obsolete', label: 'Obsolete', hidden: false, orderNum: 1 },
      ];

      const result = mergeColumnConfigs(saved, defaults);
      expect(result.find(c => c.name === 'obsolete')).toBeUndefined();
      expect(result.length).toBe(3);
    });

    it('should append new columns (in defaults but not in saved) after max saved orderNum', () => {
      const saved: ColumnManagerColumn[] = [
        { name: 'id', label: 'ID', hidden: false, orderNum: 0 },
        { name: 'name', label: 'Name', hidden: false, orderNum: 3 },
      ];

      const result = mergeColumnConfigs(saved, defaults);
      const statusCol = result.find(c => c.name === 'status')!;
      // max saved orderNum for existing columns is 3, so status gets 4
      expect(statusCol.orderNum).toBe(4);
    });

    it('should preserve label and canHide from defaults, not from saved', () => {
      const saved: ColumnManagerColumn[] = [
        { name: 'id', label: 'Old Label', hidden: false, orderNum: 0, canHide: true },
      ];

      const result = mergeColumnConfigs(saved, defaults);
      const idCol = result.find(c => c.name === 'id')!;
      expect(idCol.label).toBe('ID'); // from defaults
      expect(idCol.canHide).toBe(false); // from defaults
    });
  });

  describe('applyColumnManagerConfigToGrid', () => {
    const baseColumns: ColumnManagerColumn[] = [
      { name: 'id', label: 'ID', hidden: false, orderNum: 0 },
      { name: 'name', label: 'Name', hidden: false, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 },
    ];

    it('should return all visible columns in order when none are hidden', () => {
      const result = applyColumnManagerConfigToGrid(baseColumns, sampleColDefs);
      expect(result.columnDefs.length).toBe(3);
      expect(result.columnDefs.map(cd => cd.field)).toEqual(['id', 'name', 'status']);
    });

    it('should exclude hidden columns from columnDefs', () => {
      const columns: ColumnManagerColumn[] = [
        { name: 'id', label: 'ID', hidden: false, orderNum: 0 },
        { name: 'name', label: 'Name', hidden: true, orderNum: 1 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 2 },
      ];

      const result = applyColumnManagerConfigToGrid(columns, sampleColDefs);
      expect(result.columnDefs.map(cd => cd.field)).toEqual(['id', 'status']);
    });

    it('should reorder columns according to orderNum', () => {
      const columns: ColumnManagerColumn[] = [
        { name: 'id', label: 'ID', hidden: false, orderNum: 2 },
        { name: 'name', label: 'Name', hidden: false, orderNum: 0 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
      ];

      const result = applyColumnManagerConfigToGrid(columns, sampleColDefs);
      expect(result.columnDefs.map(cd => cd.field)).toEqual(['name', 'status', 'id']);
    });

    it('should preserve full ColDef properties from baseColumnDefs', () => {
      const result = applyColumnManagerConfigToGrid(baseColumns, sampleColDefs);
      expect(result.columnDefs[0].checkboxSelection).toBe(true);
    });

    it('should not expose app-only metadata in returned ColDefs', () => {
      const result = applyColumnManagerConfigToGrid(baseColumns, [
        { field: 'id', headerName: 'ID', columnManager: { canHide: false } },
        { field: 'name', headerName: 'Name' },
        { field: 'status', headerName: 'Status' },
      ]);

      expect(result.columnDefs[0].field).toBe('id');
      expectNoAppOnlyMetadata(result.columnDefs);
    });

    it('should always render system columns before visible managed columns sorted by systemOrder', () => {
      const result = applyColumnManagerConfigToGrid([
        { name: 'id', label: 'ID', hidden: true, orderNum: 0 },
        { name: 'name', label: 'Name', hidden: false, orderNum: 1 },
      ], [
        { field: 'id', headerName: 'ID' },
        { field: 'systemB', headerName: 'System B', columnManager: { system: true, systemOrder: 1, hiddenByDefault: true } },
        { field: 'name', headerName: 'Name' },
        { field: 'systemA', headerName: 'System A', columnManager: { system: true, systemOrder: 0 } },
      ]);

      expect(result.columnDefs.map(columnDef => columnDef.field)).toEqual(['systemA', 'systemB', 'name']);
      expectNoAppOnlyMetadata(result.columnDefs);
    });

    it('should use input order as deterministic fallback for system columns without systemOrder', () => {
      const result = applyColumnManagerConfigToGrid(baseColumns, [
        { field: 'systemB', headerName: 'System B', columnManager: { system: true } },
        { field: 'id', headerName: 'ID' },
        { field: 'systemA', headerName: 'System A', columnManager: { system: true, systemOrder: 0 } },
        { field: 'systemC', headerName: 'System C', columnManager: { system: true } },
        { field: 'name', headerName: 'Name' },
        { field: 'status', headerName: 'Status' },
      ]);

      expect(result.columnDefs.map(columnDef => columnDef.field))
        .toEqual(['systemA', 'systemB', 'systemC', 'id', 'name', 'status']);
    });

    it('should call gridApi.applyColumnState when gridApi is provided', () => {
      const mockGridApi = { applyColumnState: jasmine.createSpy('applyColumnState') } as any;

      applyColumnManagerConfigToGrid(baseColumns, sampleColDefs, mockGridApi);

      expect(mockGridApi.applyColumnState).toHaveBeenCalledWith({
        state: [
          { colId: 'id', hide: false },
          { colId: 'name', hide: false },
          { colId: 'status', hide: false },
        ],
        applyOrder: true,
      });
    });

    it('should include system columns as visible first entries in grid column state', () => {
      const mockGridApi = { applyColumnState: jasmine.createSpy('applyColumnState') } as any;

      applyColumnManagerConfigToGrid([
        { name: 'id', label: 'ID', hidden: false, orderNum: 1 },
        { name: 'name', label: 'Name', hidden: true, orderNum: 0 },
        { name: 'systemA', label: 'Stale system user setting', hidden: true, orderNum: 2 },
      ], [
        { field: 'systemA', headerName: 'System A', columnManager: { system: true, systemOrder: 0 } },
        { field: 'id', headerName: 'ID' },
        { field: 'name', headerName: 'Name' },
      ], mockGridApi);

      expect(mockGridApi.applyColumnState).toHaveBeenCalledWith({
        state: [
          { colId: 'systemA', hide: false },
          { colId: 'name', hide: true },
          { colId: 'id', hide: false },
        ],
        applyOrder: true,
      });
    });

    it('should not throw when gridApi is null', () => {
      expect(() => applyColumnManagerConfigToGrid(baseColumns, sampleColDefs, null)).not.toThrow();
    });

    it('should ignore columns in config that do not exist in baseColumnDefs', () => {
      const columns: ColumnManagerColumn[] = [
        ...baseColumns,
        { name: 'ghost', label: 'Ghost', hidden: false, orderNum: 3 },
      ];

      const result = applyColumnManagerConfigToGrid(columns, sampleColDefs);
      expect(result.columnDefs.length).toBe(3);
      expect(result.columnDefs.find(cd => cd.field === 'ghost')).toBeUndefined();
    });
  });
});

function expectNoAppOnlyMetadata(definitions: readonly object[]): void {
  expect(definitions.every(columnDef => !('columnManager' in columnDef))).toBeTrue();
}

