import { CommonModule } from '@angular/common';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router } from '@angular/router';
import { ColDef, GridApi, GridReadyEvent } from 'ag-grid-community';
import { SESSION_STORAGE } from 'ngx-webstorage-service';
import { of, Subject } from 'rxjs';

import { ColumnManagerApiService, ColumnManagerConfig } from '../column-manager';
import {
  ENOVIA_GRID_PAGE_SIZE,
  ENOVIA_GRID_PAGE_SIZE_OPTIONS,
  ENOVIA_GRID_TOOLTIP_SHOW_DELAY,
  ENOVIA_GRID_TOOLTIP_SHOW_MODE,
  ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
} from '../shared/enovia-grid/enovia-grid.config';
import { AuditTrailService } from '../services/audit-trail.service';
import { ProductService } from '../services/product.service';
import { MasterMethodMatchComponent } from './master-method-match.component';

describe('MasterMethodMatchComponent', () => {
  let component: MasterMethodMatchComponent;
  let fixture: ComponentFixture<MasterMethodMatchComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [ MasterMethodMatchComponent ],
      providers: [
        {
          provide: ProductService,
          useValue: {
            token: 'token',
            username: 'user',
            getTMFrame: jasmine.createSpy('getTMFrame').and.returnValue([]),
            postMasterMatch: jasmine.createSpy('postMasterMatch').and.returnValue(of({ master_match: [] })),
            logout: jasmine.createSpy('logout'),
            setMasterMatch: jasmine.createSpy('setMasterMatch'),
            setMasterMethodMatchSelection: jasmine.createSpy('setMasterMethodMatchSelection'),
            getMasterMethodMatchSelection: jasmine.createSpy('getMasterMethodMatchSelection').and.returnValue(null),
          },
        },
        {
          provide: AuditTrailService,
          useValue: {
            AuditFilter: false,
            getFromLocalStorage: jasmine.createSpy('getFromLocalStorage'),
            storeOnLocalStorage: jasmine.createSpy('storeOnLocalStorage'),
          },
        },
        {
          provide: Router,
          useValue: {
            navigate: jasmine.createSpy('navigate'),
          },
        },
        {
          provide: SESSION_STORAGE,
          useValue: {
            get: () => null,
          },
        },
        {
          provide: ColumnManagerApiService,
          useValue: columnManagerApiService,
        },
      ],
      schemas: [NO_ERRORS_SCHEMA],
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(MasterMethodMatchComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(MasterMethodMatchComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();
    response.next({ tableId: localComponent.columnManagerTableId, columns: localComponent.columnManagerColumns });
    expect(localComponent.initialColumnDefs).toBe(localComponent.columnDefs);
    const initialColumnDefs = localComponent.initialColumnDefs;
    const gridApi = createGridApi();
    localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

    response.next({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns.map(column => ({ ...column, hidden: column.canHide !== false })),
    });

    expect(localComponent.initialColumnDefs).toBe(initialColumnDefs);
    expect(localComponent.columnDefs).not.toBe(initialColumnDefs);
    expect(gridApi.setGridOption).toHaveBeenCalledOnceWith('columnDefs', localComponent.columnDefs);
    localFixture.destroy();
    expect(response.observers.length).toBe(0);
    response.next({ tableId: localComponent.columnManagerTableId, columns: localComponent.columnManagerColumns });
    expect(gridApi.setGridOption).toHaveBeenCalledTimes(1);
  });

  it('should keep 9 master-method-match columns in ag-Grid and expose 8 managed columns', () => {
    expect(component.baseColumnDefs.length).toBe(9);
    expect(component.columnDefs.length).toBe(9);
    expect(component.columnManagerColumns.length).toBe(8);
    expect(component.columnManagerColumns.map(c => c.name)).toEqual([
      'MASTER_VERSION',
      'source_label_s_field',
      'incoming_method_id',
      'incoming_reportable_parameter',
      'enovia_tm_specifics',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
    ]);
  });

  it('should mark MASTER_GCAS as system and keep it out of manager defaults', () => {
    const masterGcasBaseColumn = component.baseColumnDefs.find(c => c.field === 'MASTER_GCAS');
    const masterGcasManagedColumn = component.columnManagerColumns.find(c => c.name === 'MASTER_GCAS');

    expect(masterGcasBaseColumn).toBeDefined();
    expect(masterGcasBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(masterGcasManagedColumn).toBeUndefined();
  });

  it('should not set any managed column as hidden by default when current columnDefs have no hidden columns', () => {
    expect(component.columnManagerColumns.every(column => column.hidden === false)).toBeTrue();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, while preserving row preselection', () => {
    // Config was already loaded and applied during ngOnInit (fixture.detectChanges() in
    // the outer beforeEach), i.e. before the grid was ever created.
    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.master-method-match', component.columnManagerColumns);
    expect(component.columnDefs.length).toBe(9);
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expectNoAppOnlyMetadata(component.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const approvedNode = createLeafNode('Y');
    const rejectedNode = createLeafNode('N');
    const gridApi = createGridApi([approvedNode, rejectedNode]);

    component.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(gridApi.forEachLeafNode).toHaveBeenCalled();
    expect(approvedNode.setSelected).toHaveBeenCalledWith(true);
    expect(rejectedNode.setSelected).toHaveBeenCalledWith(false);
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-method-match',
      columns: component.columnManagerColumns,
    });

    expect(gridApi.applyColumnState).toHaveBeenCalledWith(jasmine.objectContaining({
      state: jasmine.arrayContaining([{ colId: 'MASTER_GCAS', hide: false }]),
      applyOrder: true,
    }));
  });

  it('should not request Column Manager config when there is no active session token', () => {
    const productService = TestBed.inject(ProductService);
    productService.token = '';
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MasterMethodMatchComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing editable columns or cell renderers', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-method-match',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(9);
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(findRuntimeColumn(component.columnDefs, 'MASTER_GCAS').cellRenderer)
      .toBe(component.baseColumnDefs[0].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').cellRenderer)
      .toBe(component.baseColumnDefs[2].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'existing_method_id').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'existing_method_id').cellRenderer)
      .toBe(component.baseColumnDefs[6].cellRenderer);
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should hide managed columns from saved config and restore host defaults after reset result', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-method-match',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'nexus_parameter_list_id',
      })),
    });

    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(component.columnDefs.map(column => column.field)).not.toContain('nexus_parameter_list_id');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-method-match',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(9);
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(component.columnDefs.map(column => column.field)).toContain('nexus_parameter_list_id');
    expect(findRuntimeColumn(component.columnDefs, 'nexus_parameter_list_id').editable).toBeTrue();
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should expose the shared pagination, tooltip, header and wrapped-text contracts', () => {
    expect(component.paginationPageSize).toBe(ENOVIA_GRID_PAGE_SIZE);
    expect(component.paginationPageSizeOptions).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    expect(component.tooltipShowMode).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    expect(component.tooltipShowDelay).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
    expect(component.defaultColDef).toEqual(jasmine.objectContaining({
      headerClass: 'enovia-two-line-header',
      tooltipValueGetter: jasmine.any(Function),
      wrapHeaderText: true,
    }));
    expect(component.columnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE]).toEqual({
      autoHeight: true,
      cellStyle: {
        lineHeight: '1.3',
        paddingTop: '6px',
        paddingBottom: '6px',
      },
      suppressSizeToFit: true,
      wrapText: true,
    });
  });

  it('should wrap only enovia_tm_specifics with the agreed width and no upper resize limit', () => {
    const wrappedColumns = component.baseColumnDefs.filter(column => column.type === ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    expect(wrappedColumns.map(column => column.field)).toEqual(['enovia_tm_specifics']);

    const wrapped = component.baseColumnDefs.find(column => column.field === 'enovia_tm_specifics')!;
    expect(wrapped).toEqual(jasmine.objectContaining({
      field: 'enovia_tm_specifics',
      type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
      resizable: true,
      width: 200,
      minWidth: 70,
    }));
    expect(wrapped.maxWidth).toBeUndefined();
    expect(wrapped.suppressSizeToFit).toBeUndefined();
    expect(component.columnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE].suppressSizeToFit).toBeTrue();

    component.baseColumnDefs
      .filter(column => column.field !== 'enovia_tm_specifics')
      .forEach(column => expect(column.type).not.toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE));
  });

  it('should render instructions, toolbar and shared grid in that exact order without fixed height or auto page size', () => {
    const page = fixture.nativeElement.querySelector('.enovia-table-page') as HTMLElement | null;

    expect(page).not.toBeNull();
    expect(page!.children.length).toBe(3);
    expect(page!.children[0].classList.contains('enovia-table-page__instructions')).toBeTrue();
    expect(page!.children[1].classList.contains('enovia-table-page__toolbar')).toBeTrue();
    expect(page!.children[2].classList.contains('enovia-table-page__grid')).toBeTrue();

    const gridWrapper = page!.querySelector('.enovia-table-page__grid');
    const grid = gridWrapper?.querySelector('ag-grid-angular.enovia-data-grid') as HTMLElement | null;
    const gridDebugElement = fixture.debugElement.query(By.css('ag-grid-angular'));

    expect(gridWrapper).not.toBeNull();
    expect(grid).not.toBeNull();
    expect(grid!.style.width).toBe('');
    expect(grid!.style.height).toBe('');
    expect(grid!.getAttribute('style')).not.toContain('1000px');
    expect(gridDebugElement.properties['paginationAutoPageSize']).toBeUndefined();
    expect(gridDebugElement.properties['paginationPageSize']).toBe(ENOVIA_GRID_PAGE_SIZE);
    expect(gridDebugElement.properties['paginationPageSizeSelector']).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    expect(gridDebugElement.properties['defaultColDef']).toBe(component.defaultColDef);
    expect(gridDebugElement.properties['columnTypes']).toBe(component.columnTypes);
    expect(gridDebugElement.properties['tooltipShowMode']).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    expect(gridDebugElement.properties['tooltipShowDelay']).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
  });

  it('should disable tooltip for MASTER_GCAS while keeping its checkbox renderer as the first column', () => {
    const masterGcas = component.baseColumnDefs.find(column => column.field === 'MASTER_GCAS')!;

    expect(masterGcas.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(masterGcas.checkboxSelection).toBeTrue();
    expect(masterGcas.headerCheckboxSelection).toBeTrue();
    expect(typeof masterGcas.tooltipValueGetter).toBe('function');
    expect((masterGcas.tooltipValueGetter as Function)({})).toBeNull();
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(findRuntimeColumn(component.columnDefs, 'MASTER_GCAS').cellRenderer).toBe(masterGcas.cellRenderer);
  });

  it('should reuse the shared defaultColDef tooltip getter on editable columns without duplicating conversion', () => {
    const editableFields = [
      'source_label_s_field',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
    ];

    editableFields.forEach(field => {
      const column = component.baseColumnDefs.find(candidate => candidate.field === field)!;

      expect(column.editable).toBeTrue();
      expect(column.tooltipValueGetter).toBe(component.defaultColDef.tooltipValueGetter);
      expect(typeof column.cellRenderer).toBe('function');

      const rendered = (column.cellRenderer as Function)({ value: 'ABC' });
      expect(rendered).toContain('material-symbols-outlined');
      expect(rendered).toContain('ABC');
    });
  });

  it('should preserve wrap, editable, renderer, tooltip getter and system column contract through Column Manager load, save, hide and reset', () => {
    const hiddenOnLoad = component.columnManagerColumns.map(column => ({
      ...column,
      hidden: column.name === 'incoming_method_id',
    }));
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: hiddenOnLoad,
    }));

    const localFixture = TestBed.createComponent(MasterMethodMatchComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    // Config is applied in ngOnInit, before the grid is created.
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('incoming_method_id');
    expectGridFunctionalContract(localComponent);

    localComponent.onGridReady({ api: createGridApi() } as GridReadyEvent);
    expectGridFunctionalContract(localComponent);

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns,
    });
    expect(localComponent.columnDefs.map(column => column.field)).toContain('incoming_method_id');
    expectGridFunctionalContract(localComponent);

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'enovia_tm_specifics' || column.name === 'nexus_parameter_list_id',
      })),
    });
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('enovia_tm_specifics');
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('nexus_parameter_list_id');

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns,
    });
    expect(localComponent.columnDefs.length).toBe(9);
    expectGridFunctionalContract(localComponent);
  });
});

interface MockLeafNode {
  readonly data: { readonly approve_match: string };
  readonly setSelected: jasmine.Spy;
}

function expectNoAppOnlyMetadata(definitions: readonly object[]): void {
  expect(definitions.every(columnDef => !('columnManager' in columnDef))).toBeTrue();
}

function expectGridFunctionalContract(component: MasterMethodMatchComponent): void {
  const masterGcasBase = component.baseColumnDefs.find(column => column.field === 'MASTER_GCAS')!;
  const masterGcasRuntime = findRuntimeColumn(component.columnDefs, 'MASTER_GCAS');

  expect(masterGcasBase.columnManager).toEqual({ system: true, systemOrder: 0 });
  expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
  expect(masterGcasRuntime.cellRenderer).toBe(masterGcasBase.cellRenderer);
  expect(masterGcasRuntime.checkboxSelection).toBeTrue();
  expect(masterGcasRuntime.headerCheckboxSelection).toBeTrue();
  expect(masterGcasRuntime.tooltipValueGetter).toBe(masterGcasBase.tooltipValueGetter);
  expect((masterGcasRuntime.tooltipValueGetter as Function)({})).toBeNull();

  const editableFields = [
    'source_label_s_field',
    'existing_method_id',
    'existing_reportable_parameter',
    'nexus_parameter_list_id',
  ];

  editableFields.forEach(field => {
    const runtimeColumn = component.columnDefs.find(column => column.field === field);
    if (!runtimeColumn) {
      // Column may be hidden by Column Manager in this state; skip when absent.
      return;
    }

    const baseColumn = component.baseColumnDefs.find(column => column.field === field)!;
    expect(runtimeColumn.editable).toBeTrue();
    expect(runtimeColumn.cellRenderer).toBe(baseColumn.cellRenderer);
    expect(runtimeColumn.tooltipValueGetter).toBe(component.defaultColDef.tooltipValueGetter);
  });

  const wrappedRuntime = component.columnDefs.find(column => column.field === 'enovia_tm_specifics');
  if (wrappedRuntime) {
    expect(wrappedRuntime).toEqual(jasmine.objectContaining({
      field: 'enovia_tm_specifics',
      type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
      resizable: true,
      width: 200,
      minWidth: 70,
    }));
    expect(wrappedRuntime.maxWidth).toBeUndefined();
  }

  expect(component.columnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE].suppressSizeToFit).toBeTrue();
  expectNoAppOnlyMetadata(component.columnDefs);
}

function findRuntimeColumn(definitions: readonly ColDef[], field: string): ColDef {
  const columnDef = definitions.find(column => column.field === field);
  expect(columnDef).toBeDefined();
  return columnDef as ColDef;
}

function createLeafNode(approveMatch: string): MockLeafNode {
  return {
    data: { approve_match: approveMatch },
    setSelected: jasmine.createSpy('setSelected'),
  };
}

function createGridApi(nodes: readonly MockLeafNode[] = []): GridApi {
  return {
    isDestroyed: jasmine.createSpy('isDestroyed').and.returnValue(false),
    getAllDisplayedColumns: jasmine.createSpy('getAllDisplayedColumns').and.returnValue([]),
    setGridOption: jasmine.createSpy('setGridOption'),
    sizeColumnsToFit: jasmine.createSpy('sizeColumnsToFit'),
    forEachLeafNode: jasmine.createSpy('forEachLeafNode').and.callFake((callback: (node: MockLeafNode) => void) => {
      nodes.forEach(node => callback(node));
    }),
    applyColumnState: jasmine.createSpy('applyColumnState'),
  } as unknown as GridApi;
}
