import { CommonModule } from '@angular/common';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router } from '@angular/router';
import { AgGridAngular } from 'ag-grid-angular';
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
import { MasterSmeReviewComponent } from './master-sme-review.component';

describe('MasterSmeReviewComponent', () => {
  let component: MasterSmeReviewComponent;
  let fixture: ComponentFixture<MasterSmeReviewComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let productService: jasmine.SpyObj<ProductService>;
  let auditTrailService: jasmine.SpyObj<AuditTrailService>;

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));
    productService = jasmine.createSpyObj<ProductService>('ProductService', [
      'getMMFrame',
      'getMasterSmeReviewSelection',
      'logout',
      'postMasterReview',
      'setMasterMatchError',
      'setMasterReview',
      'setMasterSmeReviewSelection',
    ]);
    productService.token = 'token';
    productService.username = 'user';
    productService.getMMFrame.and.returnValue([]);
    productService.getMasterSmeReviewSelection.and.returnValue(null);
    productService.postMasterReview.and.returnValue(of({ master_review: [] }));

    auditTrailService = jasmine.createSpyObj<AuditTrailService>('AuditTrailService', [
      'getFromLocalStorage',
      'storeOnLocalStorage',
    ]);
    auditTrailService.AuditFilter = false;
    auditTrailService.AuditValues = { master_review: [] };
    auditTrailService.getFromLocalStorage.and.returnValue('');

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [ MasterSmeReviewComponent ],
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
          useValue: {
            get: jasmine.createSpy('get').and.returnValue(null),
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
    fixture = TestBed.createComponent(MasterSmeReviewComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(MasterSmeReviewComponent);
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

  it('should keep 8 master-sme-review columns in ag-Grid and expose 7 managed columns to Column Manager', () => {
    expect(component.baseColumnDefs.length).toBe(8);
    expect(component.columnDefs.length).toBe(8);
    expect(component.columnManagerColumns.length).toBe(7);
    expect(component.columnManagerColumns.map(column => column.name)).toEqual([
      'MASTER_VERSION',
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ]);
  });

  it('should mark MASTER_GCAS selection column as system and keep it out of manager defaults', () => {
    const masterGcasBaseColumn = component.baseColumnDefs.find(column => column.field === 'MASTER_GCAS');
    const masterGcasManagedColumn = component.columnManagerColumns.find(column => column.name === 'MASTER_GCAS');

    expect(masterGcasBaseColumn).toBeDefined();
    expect(masterGcasBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(masterGcasManagedColumn).toBeUndefined();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, and preserve selection/editable column capabilities', () => {
    const hiddenColumn = component.columnManagerColumns.find(column => column.canHide !== false)!;
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === hiddenColumn.name,
      })),
    }));
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MasterSmeReviewComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.master-sme-review', localComponent.columnManagerColumns);
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain(hiddenColumn.name);
    expect(localComponent.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(findRuntimeColumn(localComponent.columnDefs, 'MASTER_GCAS').cellRenderer)
      .toBe(localComponent.baseColumnDefs[0].cellRenderer);
    expect(findRuntimeColumn(localComponent.columnDefs, 'MASTER_GCAS').checkboxSelection).toBeTrue();
    expect(findRuntimeColumn(localComponent.columnDefs, 'source_label_s_field').editable).toBeTrue();
    expect(findRuntimeColumn(localComponent.columnDefs, 'Refsys').editable).toBeTrue();
    expectNoAppOnlyMetadata(localComponent.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const gridApi = createGridApi();

    localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    localComponent.onColumnManagerConfigSaved({
      tableId: 'enovia.master-sme-review',
      columns: localComponent.columnManagerColumns,
    });

    expect(gridApi.applyColumnState).toHaveBeenCalledWith(jasmine.objectContaining({
      state: jasmine.arrayContaining([{ colId: 'MASTER_GCAS', hide: false }]),
      applyOrder: true,
    }));
  });

  it('should not request Column Manager config when there is no active session token', () => {
    productService.token = '';
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MasterSmeReviewComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing editable columns or cell renderers', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-sme-review',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(8);
    expect(findRuntimeColumn(component.columnDefs, 'MASTER_GCAS').cellRenderer)
      .toBe(component.baseColumnDefs[0].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'TestMethodID').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'TestMethodID').cellRenderer)
      .toBe(component.baseColumnDefs[3].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'RefKey').editable).toBeTrue();
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should hide managed columns only in UI and keep full row data in business selection payload', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-sme-review',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'RefKey' || column.name === 'Refsys',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).not.toContain('RefKey');
    expect(component.columnDefs.map(column => column.field)).not.toContain('Refsys');
    expect(component.columnDefs.map(column => column.field)).toContain('MASTER_GCAS');

    component.agGrid = {
      api: {
        getSelectedNodes: () => [{ id: 'node-1', data: createSelectedRowData() }],
      },
    } as unknown as AgGridAngular;

    component.getSelectedRows();

    const setMasterReviewPayload = productService.setMasterReview.calls.mostRecent().args[0] as unknown as Record<string, unknown>[];

    expect(setMasterReviewPayload).toEqual([jasmine.objectContaining({
      RefKey: 'PROC-1',
      Refsys: 'Nexus',
    })]);
    const selectionPayload = productService.setMasterSmeReviewSelection.calls.mostRecent().args[0] as {
      readonly smereview: readonly Record<string, unknown>[];
    };
    expect(selectionPayload.smereview).toEqual([jasmine.objectContaining({
      id: 'node-1',
      sourceLabel: 'Analytical',
      testMethodID: 'TM-1',
      testMethodDesc: 'Description',
      parameterConsumableInstrument: 'Parameter-1',
      refKey: 'PROC-1',
      refsys: 'Nexus',
    })]);
  });

  it('should apply host defaults immediately when reset result is emitted as configSaved', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-sme-review',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_VERSION',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).not.toContain('MASTER_VERSION');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-sme-review',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(8);
    expect(component.columnDefs.map(column => column.field)).toContain('MASTER_VERSION');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should expose the shared pagination, tooltip, header and column-type contracts', () => {
    const gridContract = component as unknown as {
      readonly paginationPageSize: number;
      readonly paginationPageSizeOptions: readonly number[];
      readonly tooltipShowMode: string;
      readonly tooltipShowDelay: number;
      readonly defaultColDef: ColDef;
      readonly columnTypes: Record<string, ColDef>;
    };

    expect(gridContract.paginationPageSize).toBe(ENOVIA_GRID_PAGE_SIZE);
    expect(gridContract.paginationPageSizeOptions).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    expect(gridContract.tooltipShowMode).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    expect(gridContract.tooltipShowDelay).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
    expect(gridContract.defaultColDef).toEqual(jasmine.objectContaining({
      headerClass: 'enovia-two-line-header',
      tooltipValueGetter: jasmine.any(Function),
      wrapHeaderText: true,
    }));
    expect(gridContract.columnTypes?.[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE]).toEqual({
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

  it('should not wrap any master SME review column', () => {
    expect(component.baseColumnDefs.every(column => column.type !== ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)).toBeTrue();
    expect(component.columnDefs.every(column => column.type !== ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)).toBeTrue();
  });

  it('should disable tooltip for MASTER_GCAS and reuse the shared getter on all six editable renderers', () => {
    const gridContract = component as unknown as { readonly defaultColDef: ColDef };
    const masterGcas = component.baseColumnDefs.find(column => column.field === 'MASTER_GCAS')!;
    const editableFields = [
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ];

    expect(component.baseColumnDefs[0]).toBe(masterGcas);
    expect(masterGcas.checkboxSelection).toBeTrue();
    expect(masterGcas.headerCheckboxSelection).toBeTrue();
    expect(typeof masterGcas.tooltipValueGetter).toBe('function');
    expect((masterGcas.tooltipValueGetter as Function)({})).toBeNull();

    editableFields.forEach(field => {
      const column = component.baseColumnDefs.find(candidate => candidate.field === field)!;

      expect(column.editable).toBeTrue();
      expect(column.tooltipValueGetter).toBe(gridContract.defaultColDef?.tooltipValueGetter);
      expect(typeof column.cellRenderer).toBe('function');
    });
  });

  it('should render instructions, toolbar and shared grid in order without fixed height or auto page size', () => {
    const page = fixture.nativeElement.querySelector('.enovia-table-page') as HTMLElement | null;

    expect(page).not.toBeNull();
    expect(page?.children.length).toBe(3);
    expect(page?.children[0].classList.contains('enovia-table-page__instructions')).toBeTrue();
    expect(page?.children[1].classList.contains('enovia-table-page__toolbar')).toBeTrue();
    expect(page?.children[2].classList.contains('enovia-table-page__grid')).toBeTrue();

    const grid = page?.querySelector('.enovia-table-page__grid ag-grid-angular.enovia-data-grid') as HTMLElement | null;
    const gridDebugElement = fixture.debugElement.query(By.css('ag-grid-angular'));

    expect(grid).not.toBeNull();
    expect(grid?.style.width).toBe('');
    expect(grid?.style.height).toBe('');
    expect(grid?.getAttribute('style')).not.toContain('1000px');
    expect(gridDebugElement.properties['paginationAutoPageSize']).toBeUndefined();
    expect(gridDebugElement.properties['paginationPageSize']).toBe(ENOVIA_GRID_PAGE_SIZE);
    expect(gridDebugElement.properties['paginationPageSizeSelector']).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    expect(gridDebugElement.properties['defaultColDef']).toBe(
      (component as unknown as { readonly defaultColDef: ColDef }).defaultColDef,
    );
    expect(gridDebugElement.properties['columnTypes']).toBe(
      (component as unknown as { readonly columnTypes: Record<string, ColDef> }).columnTypes,
    );
    expect(gridDebugElement.properties['tooltipShowMode']).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    expect(gridDebugElement.properties['tooltipShowDelay']).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
  });

  it('should render errMsg only when non-empty and preserve the existing Next disabled rule', () => {
    expect(fixture.nativeElement.querySelector('.enovia-table-page__message')).toBeNull();

    const nextButton = fixture.debugElement.query(By.css('.enovia-nav-button-next'));
    expect(nextButton.properties['disabled']).toBeFalse();

    component.errMsg = 'Backend failure';
    fixture.detectChanges();

    const page = fixture.nativeElement.querySelector('.enovia-table-page') as HTMLElement;
    const errorMessage = fixture.nativeElement.querySelector('.enovia-table-page__message') as HTMLElement | null;
    expect(errorMessage).not.toBeNull();
    expect(page.children.length).toBe(4);
    expect(page.children[0].classList.contains('enovia-table-page__instructions')).toBeTrue();
    expect(page.children[1].classList.contains('enovia-table-page__message')).toBeTrue();
    expect(page.children[2].classList.contains('enovia-table-page__toolbar')).toBeTrue();
    expect(page.children[3].classList.contains('enovia-table-page__grid')).toBeTrue();
    expect(errorMessage?.textContent).toContain('Backend failure');
    expect(errorMessage?.getAttribute('role')).toBe('alert');
    expect(errorMessage?.getAttribute('aria-live')).toBe('assertive');
    expect(nextButton.properties['disabled']).toBeTrue();
  });

  it('should preserve the system, editable, renderer, tooltip and no-wrap contracts through Column Manager changes', () => {
    const editableFields = [
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ];

    component.onColumnManagerConfigSaved({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'TestMethodDesc' || column.name === 'RefKey',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).not.toContain('TestMethodDesc');
    expect(component.columnDefs.map(column => column.field)).not.toContain('RefKey');
    expectMasterSmeGridContract(component, editableFields);

    component.onColumnManagerConfigSaved({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(8);
    expectMasterSmeGridContract(component, editableFields);
  });

  it('should restore edited values and selection from saved master SME review selection', () => {
    const selectedNode = createLeafNode('node-1');
    const otherNode = createLeafNode('node-2');
    const gridApi = createGridApi([selectedNode, otherNode]);
    productService.getMasterSmeReviewSelection.and.returnValue({
      smereview: [{
        id: 'node-1',
        sourceLabel: 'Restored Source',
        testMethodID: 'Restored TM',
        testMethodDesc: 'Restored Desc',
        parameterConsumableInstrument: 'Restored Param',
        refKey: 'Restored Proc',
        refsys: 'Restored Source System',
      }],
    });

    component.checkseln({ api: gridApi });

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(selectedNode.setDataValue).toHaveBeenCalledWith('source_label_s_field', 'Restored Source');
    expect(selectedNode.setDataValue).toHaveBeenCalledWith('TestMethodID', 'Restored TM');
    expect(selectedNode.setDataValue).toHaveBeenCalledWith('Refsys', 'Restored Source System');
    expect(selectedNode.setSelected).toHaveBeenCalledWith(true);
    expect(otherNode.setSelected).not.toHaveBeenCalled();
  });
});

interface MockLeafNode {
  readonly id: string;
  readonly setDataValue: jasmine.Spy;
  readonly setSelected: jasmine.Spy;
}

function expectNoAppOnlyMetadata(definitions: readonly object[]): void {
  expect(definitions.every(columnDef => !('columnManager' in columnDef))).toBeTrue();
}

function findRuntimeColumn(definitions: readonly ColDef[], field: string): ColDef {
  const columnDef = definitions.find(column => column.field === field);
  expect(columnDef).toBeDefined();
  return columnDef as ColDef;
}

function expectMasterSmeGridContract(
  component: MasterSmeReviewComponent,
  editableFields: readonly string[],
): void {
  const gridContract = component as unknown as { readonly defaultColDef: ColDef };
  const masterGcasBase = component.baseColumnDefs.find(column => column.field === 'MASTER_GCAS')!;
  const masterGcasRuntime = findRuntimeColumn(component.columnDefs, 'MASTER_GCAS');

  expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
  expect(masterGcasRuntime.cellRenderer).toBe(masterGcasBase.cellRenderer);
  expect(masterGcasRuntime.checkboxSelection).toBeTrue();
  expect(masterGcasRuntime.headerCheckboxSelection).toBeTrue();
  expect(masterGcasRuntime.tooltipValueGetter).toBe(masterGcasBase.tooltipValueGetter);
  expect((masterGcasRuntime.tooltipValueGetter as Function)({})).toBeNull();

  editableFields.forEach(field => {
    const runtimeColumn = component.columnDefs.find(column => column.field === field);
    if (!runtimeColumn) {
      return;
    }

    const baseColumn = component.baseColumnDefs.find(column => column.field === field)!;
    expect(runtimeColumn.editable).toBeTrue();
    expect(runtimeColumn.cellRenderer).toBe(baseColumn.cellRenderer);
    expect(runtimeColumn.tooltipValueGetter).toBe(gridContract.defaultColDef?.tooltipValueGetter);
    expect(runtimeColumn.type).not.toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
  });

  expect(component.columnDefs.every(column => column.type !== ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)).toBeTrue();
  expectNoAppOnlyMetadata(component.columnDefs);
}

function createLeafNode(id: string): MockLeafNode {
  return {
    id,
    setDataValue: jasmine.createSpy('setDataValue'),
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
    MASTER_GCAS: 'MPMP-00027474',
    MASTER_VERSION: '002',
    source_label_s_field: 'Analytical',
    TestMethodID: 'TM-1',
    TestMethodDesc: 'Description',
    Parameter_Consumable_Instrument: 'Parameter-1',
    RefKey: 'PROC-1',
    Refsys: 'Nexus',
  };
}
