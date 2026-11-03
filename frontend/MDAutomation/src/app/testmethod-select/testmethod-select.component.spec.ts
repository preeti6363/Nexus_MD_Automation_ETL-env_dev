import { CommonModule } from '@angular/common';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router } from '@angular/router';
import { AgGridAngular } from 'ag-grid-angular';
import { GridApi, GridReadyEvent } from 'ag-grid-community';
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
import { TestmethodSelectComponent } from './testmethod-select.component';

describe('TestmethodSelectComponent', () => {
  let component: TestmethodSelectComponent;
  let fixture: ComponentFixture<TestmethodSelectComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let productService: jasmine.SpyObj<ProductService>;
  let auditTrailService: jasmine.SpyObj<AuditTrailService>;
  let storage: { get: jasmine.Spy };

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));
    productService = jasmine.createSpyObj<ProductService>('ProductService', [
      'getMasterFrame',
      'logout',
      'postTestMethod',
      'setTMFrame',
    ]);
    productService.token = 'token';
    productService.username = 'user';
    productService.getMasterFrame.and.returnValue([]);
    productService.postTestMethod.and.returnValue(of({ testMethods: [], tm_frame_testmethod: [] }));
    auditTrailService = jasmine.createSpyObj<AuditTrailService>('AuditTrailService', [
      'clearStorageKey',
      'getFromLocalStorage',
      'storeOnLocalStorage',
    ]);
    auditTrailService.AuditFilter = false;
    auditTrailService.AuditValues = { testMethods: [] };
    auditTrailService.getFromLocalStorage.and.returnValue('');
    storage = { get: jasmine.createSpy('get').and.returnValue(null) };

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [ TestmethodSelectComponent ],
      providers: [
        {
          provide: ProductService,
          useValue: productService,
        },
        {
          provide: AuditTrailService,
          useValue: auditTrailService,
        },
        {
          provide: Router,
          useValue: {
            navigate: jasmine.createSpy('navigate'),
          },
        },
        {
          provide: SESSION_STORAGE,
          useValue: storage,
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
    fixture = TestBed.createComponent(TestmethodSelectComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(TestmethodSelectComponent);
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

  it('should render instructions, toolbar and shared grid in that exact order without fixed height', () => {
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
  });

  it('should expose the shared pagination, tooltip, header and wrapped-text contracts', () => {
    expect(component.paginationPageSize).toBe(ENOVIA_GRID_PAGE_SIZE);
    expect(component.paginationPageSizeOptions).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    expect(component.tooltipShowMode).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    expect(component.tooltipShowDelay).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
    expect(component.defaultColDef).toEqual({
      headerClass: 'enovia-two-line-header',
      tooltipValueGetter: jasmine.any(Function),
      wrapHeaderText: true,
    });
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

  it('should wrap exactly the three approved columns with their local widths and no upper resize limit', () => {
    const expectedColumns = new Map<string, { width: number; minWidth: number }>([
      ['S_APPLICATION', { width: 155, minWidth: 100 }],
      ['S_TEST_METHOD_SPECIFICS', { width: 560, minWidth: 400 }],
      ['RELEASE_CRITERIA', { width: 450, minWidth: 400 }],
    ]);

    expect(component.baseColumnDefs.filter(column => column.type === ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)
      .map(column => column.field)).toEqual([...expectedColumns.keys()]);

    for (const [field, dimensions] of expectedColumns) {
      const column = component.baseColumnDefs.find(candidate => candidate.field === field);

      expect(column).toEqual(jasmine.objectContaining({
        field,
        type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
        resizable: true,
        ...dimensions,
      }));
      expect(column!.maxWidth).toBeUndefined();
      expect(column!.suppressSizeToFit).toBeUndefined();
    }

    expect(component.baseColumnDefs.find(column => column.field === 'TestMethodID')!.type).toBeUndefined();
  });

  it('should keep 19 test-method columns in ag-Grid and expose 18 managed columns', () => {
    expect(component.baseColumnDefs.length).toBe(19);
    expect(component.columnDefs.length).toBe(19);
    expect(component.columnManagerColumns.length).toBe(18);
    expect(component.columnManagerColumns.map(c => c.name)).toEqual([
      'S_GCAS',
      'BAP_TYPE',
      'BAP_SAP_DESCRIPTION',
      'S_NO',
      'TestMethodID',
      'S_CHARACTERISTIC',
      'S_CHARACTERISTIC_SPECIFICS',
      'S_APPLICATION',
      'S_TEST_METHOD_SPECIFICS',
      'S_TEST_GROUP',
      'PLANT_TESTING_LEVEL',
      'REPORT_TYPE',
      'RELEASE_CRITERIA',
      'ACTION_REQUIRED',
      'CRITICALITY_FACTOR',
      'RefKey',
      'MASTER_GCAS',
      'MASTER_VERSION',
    ]);
  });

  it('should mark selection column as system and keep it out of manager defaults', () => {
    const selectionBaseColumn = component.baseColumnDefs.find(c => c.field === '__selection');
    const selectionManagedColumn = component.columnManagerColumns.find(c => c.name === '__selection');

    expect(selectionBaseColumn).toBeDefined();
    expect(selectionBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(selectionManagedColumn).toBeUndefined();
  });

  it('should not set any managed column as hidden by default until business confirms the subset', () => {
    expect(component.columnManagerColumns.every(column => column.hidden === false)).toBeTrue();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(component.columnDefs[0].field).toBe('__selection');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, and keep selection column first', () => {
    // Config was already loaded and applied during ngOnInit (fixture.detectChanges() in
    // the outer beforeEach), i.e. before the grid was ever created.
    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.test-method', component.columnManagerColumns);
    expect(component.columnDefs.length).toBe(19);
    expect(component.columnDefs[0].field).toBe('__selection');
    expect(component.columnDefs[0].cellRenderer).toBe(component.baseColumnDefs[0].cellRenderer);
    expect(component.columnDefs[0].checkboxSelection).toBeTrue();
    expectNoAppOnlyMetadata(component.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const gridApi = createGridApi();

    component.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.test-method',
      columns: component.columnManagerColumns,
    });

    expect(gridApi.applyColumnState).toHaveBeenCalledWith(jasmine.objectContaining({
      state: jasmine.arrayContaining([{ colId: '__selection', hide: false }]),
      applyOrder: true,
    }));
  });

  it('should not request Column Manager config when there is no active session token', () => {
    productService.token = '';
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(TestmethodSelectComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing selection renderer', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.test-method',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(19);
    expect(component.columnDefs[0].field).toBe('__selection');
    expect(component.columnDefs[0].cellRenderer).toBe(component.baseColumnDefs[0].cellRenderer);
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should hide managed columns only in UI and keep full row data in business selection payload', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.test-method',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_GCAS' || column.name === 'RefKey',
      })),
    });

    expect(component.columnDefs[0].field).toBe('__selection');
    expect(component.columnDefs.map(column => column.field)).not.toContain('MASTER_GCAS');
    expect(component.columnDefs.map(column => column.field)).not.toContain('RefKey');

    component.agGrid = {
      api: {
        getSelectedNodes: () => [{ id: 'node-1', data: createSelectedRowData() }],
      },
    } as unknown as AgGridAngular;

    component.getSelectedRows();

    const selectedRowsPayload = productService.setTMFrame.calls.mostRecent().args[0] as unknown as Record<string, unknown>[];

    expect(selectedRowsPayload).toEqual([jasmine.objectContaining({
      MASTER_GCAS: 'MPMP-00027474',
      RefKey: 'PROC-1',
    })]);
    expect(auditTrailService.storeOnLocalStorage)
      .toHaveBeenCalledWith('user-test_method_selection', JSON.stringify(['node-1']));
  });

  it('should apply host defaults immediately when reset result is emitted as configSaved', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.test-method',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_VERSION',
      })),
    });

    expect(component.columnDefs[0].field).toBe('__selection');
    expect(component.columnDefs.map(column => column.field)).not.toContain('MASTER_VERSION');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.test-method',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(19);
    expect(component.columnDefs[0].field).toBe('__selection');
    expect(component.columnDefs.map(column => column.field)).toContain('MASTER_VERSION');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should preserve base functional properties through Column Manager load, save, hide and reset', () => {
    const hiddenOnLoad = component.columnManagerColumns.map(column => ({
      ...column,
      hidden: column.name === 'RefKey',
    }));
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: hiddenOnLoad,
    }));

    const localFixture = TestBed.createComponent(TestmethodSelectComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    // Config is applied in ngOnInit, before the grid is created.
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('RefKey');
    expectGridFunctionalContract(localComponent);

    localComponent.onGridReady({ api: createGridApi() } as GridReadyEvent);
    expectGridFunctionalContract(localComponent);

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns,
    });
    expect(localComponent.columnDefs.map(column => column.field)).toContain('RefKey');
    expectGridFunctionalContract(localComponent);

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_GCAS' || column.name === 'MASTER_VERSION',
      })),
    });
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('MASTER_GCAS');
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain('MASTER_VERSION');
    expectGridFunctionalContract(localComponent);

    localComponent.onColumnManagerConfigSaved({
      tableId: localComponent.columnManagerTableId,
      columns: localComponent.columnManagerColumns,
    });
    expect(localComponent.columnDefs.length).toBe(19);
    expect(localComponent.columnDefs.map(column => column.field)).toContain('MASTER_GCAS');
    expect(localComponent.columnDefs.map(column => column.field)).toContain('MASTER_VERSION');
    expectGridFunctionalContract(localComponent);
  });

  it('should restore stored selection ids from the technical selection renderer', () => {
    const selectedNode = createLeafNode('node-1', '');
    const unselectedNode = createLeafNode('node-2', 'MPMP-00027474');
    const gridApi = createGridApi([selectedNode, unselectedNode]);
    storage.get.withArgs('user-test_method_selection').and.returnValue(JSON.stringify(['node-1']));

    component.checkseln({ api: gridApi });

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(selectedNode.setSelected).toHaveBeenCalledWith(true);
    expect(unselectedNode.setSelected).not.toHaveBeenCalled();
  });

  it('should default-select rows with MASTER_GCAS when there is no stored selection', () => {
    const selectedNode = createLeafNode('node-1', 'MPMP-00027474');
    const unselectedNode = createLeafNode('node-2', '');
    const gridApi = createGridApi([selectedNode, unselectedNode]);

    component.checkseln({ api: gridApi });

    expect(selectedNode.setSelected).toHaveBeenCalledWith(true);
    expect(unselectedNode.setSelected).toHaveBeenCalledWith(false);
  });
});

interface MockLeafNode {
  readonly id: string;
  readonly data: { readonly MASTER_GCAS: string };
  readonly setSelected: jasmine.Spy;
}

function expectNoAppOnlyMetadata(definitions: readonly object[]): void {
  expect(definitions.every(columnDef => !('columnManager' in columnDef))).toBeTrue();
}

function expectGridFunctionalContract(component: TestmethodSelectComponent): void {
  const selectionBase = component.baseColumnDefs.find(column => column.field === '__selection')!;
  const selectionRuntime = component.columnDefs.find(column => column.field === '__selection')!;

  expect(component.columnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE].suppressSizeToFit).toBeTrue();
  expect(component.columnDefs[0].field).toBe('__selection');
  expect(selectionRuntime.cellRenderer).toBe(selectionBase.cellRenderer);
  expect(selectionRuntime.checkboxSelection).toBeTrue();
  expect(selectionRuntime.headerCheckboxSelection).toBeTrue();
  expect(selectionRuntime.headerCheckboxSelectionFilteredOnly).toBeTrue();
  expect(selectionRuntime.tooltipValueGetter).toBe(selectionBase.tooltipValueGetter);
  expect((selectionRuntime.tooltipValueGetter as Function)({})).toBeNull();

  const expectedColumns = new Map<string, { width: number; minWidth: number }>([
    ['S_APPLICATION', { width: 155, minWidth: 100 }],
    ['RELEASE_CRITERIA', { width: 450, minWidth: 400 }],
    ['S_TEST_METHOD_SPECIFICS', { width: 560, minWidth: 400 }],
  ]);

  for (const [field, dimensions] of expectedColumns) {
    const column = component.columnDefs.find(candidate => candidate.field === field)!;

    expect(column).toEqual(jasmine.objectContaining({
      field,
      type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
      resizable: true,
      ...dimensions,
    }));
    expect(column.maxWidth).toBeUndefined();
  }

  expect(component.columnDefs.find(column => column.field === 'TestMethodID')!.type).toBeUndefined();
  expectNoAppOnlyMetadata(component.columnDefs);
}

function createLeafNode(id: string, masterGcas: string): MockLeafNode {
  return {
    id,
    data: { MASTER_GCAS: masterGcas },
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

function createSelectedRowData(): Record<string, unknown> {
  return {
    S_GCAS: 'Part GCAS',
    BAP_TYPE: 'Part Type',
    BAP_SAP_DESCRIPTION: 'Part Description',
    S_NO: 'Spec-1',
    TestMethodID: 'TM-1',
    S_CHARACTERISTIC: 'Characteristic',
    S_CHARACTERISTIC_SPECIFICS: 'Specifics',
    S_APPLICATION: 'Application',
    S_TEST_METHOD_SPECIFICS: 'TM Specifics',
    S_TEST_GROUP: 'Group',
    PLANT_TESTING_LEVEL: 'Plant',
    REPORT_TYPE: 'Report',
    RELEASE_CRITERIA: 'Criteria',
    ACTION_REQUIRED: 'Action',
    CRITICALITY_FACTOR: 'Criticality',
    RefKey: 'PROC-1',
    MASTER_GCAS: 'MPMP-00027474',
    MASTER_VERSION: '002',
  };
}
