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
import { SmeReviewComponent } from './sme-review.component';

describe('SmeReviewComponent', () => {
  let component: SmeReviewComponent;
  let fixture: ComponentFixture<SmeReviewComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let productService: jasmine.SpyObj<ProductService>;

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({ tableId, columns }));
    productService = jasmine.createSpyObj<ProductService>('ProductService', [
      'getSmeReviewSelection',
      'logout',
      'postSMEReview',
      'setReviewFrame',
      'setSmeReviewSelection',
    ]);
    productService.token = 'token';
    productService.username = 'user';
    productService.getSmeReviewSelection.and.returnValue(null);
    productService.postSMEReview.and.returnValue(of({ review_frame: [] }));

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [ SmeReviewComponent ],
      providers: [
        { provide: ProductService, useValue: productService },
        {
          provide: AuditTrailService,
          useValue: {
            AuditFilter: false,
            AuditValues: { review_frame: [] },
            getFromLocalStorage: jasmine.createSpy('getFromLocalStorage').and.returnValue(''),
            storeOnLocalStorage: jasmine.createSpy('storeOnLocalStorage'),
          },
        },
        { provide: Router, useValue: { navigate: jasmine.createSpy('navigate') } },
        { provide: SESSION_STORAGE, useValue: { get: jasmine.createSpy('get').and.returnValue(null) } },
        { provide: ColumnManagerApiService, useValue: columnManagerApiService },
      ],
      schemas: [NO_ERRORS_SCHEMA],
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(SmeReviewComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(SmeReviewComponent);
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

  it('should keep 9 SME review columns in ag-Grid and expose 8 managed columns to Column Manager', () => {
    expect(component.baseColumnDefs.length).toBe(9);
    expect(component.columnDefs.length).toBe(9);
    expect(component.columnManagerColumns.length).toBe(8);
    expect(component.columnManagerColumns.map(column => column.name)).toEqual([
      'JoinKey',
      'PART_TYPE',
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ]);
  });

  it('should mark technical selection column as system and keep it out of manager defaults', () => {
    const selectionBaseColumn = component.baseColumnDefs.find(column => column.field === '__selection');
    const selectionManagedColumn = component.columnManagerColumns.find(column => column.name === '__selection');

    expect(selectionBaseColumn).toBeDefined();
    expect(selectionBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(selectionManagedColumn).toBeUndefined();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.columnDefs[0].field).toBe('__selection');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, and preserve selection/editable capabilities', () => {
    const hiddenColumn = component.columnManagerColumns.find(column => column.canHide !== false)!;
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === hiddenColumn.name,
      })),
    }));
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(SmeReviewComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.sme-review', localComponent.columnManagerColumns);
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain(hiddenColumn.name);
    expect(findRuntimeColumn(localComponent.columnDefs, '__selection').cellRenderer)
      .toBe(localComponent.baseColumnDefs[0].cellRenderer);
    expect(findRuntimeColumn(localComponent.columnDefs, '__selection').checkboxSelection).toBeTrue();
    expect(findRuntimeColumn(localComponent.columnDefs, 'TestMethodID').editable).toBeTrue();
    expect(findRuntimeColumn(localComponent.columnDefs, 'Refsys').editable).toBeTrue();
    expectNoAppOnlyMetadata(localComponent.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const gridApi = createGridApi();

    localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    localComponent.onColumnManagerConfigSaved({
      tableId: 'enovia.sme-review',
      columns: localComponent.columnManagerColumns,
    });

    expect(gridApi.applyColumnState).toHaveBeenCalledWith(jasmine.objectContaining({
      state: jasmine.arrayContaining([{ colId: '__selection', hide: false }]),
      applyOrder: true,
    }));
  });

  it('should not request Column Manager config when there is no active session token', () => {
    productService.token = '';
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(SmeReviewComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing editable columns or cell renderers', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.sme-review',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(9);
    expect(component.columnDefs[0].field).toBe('__selection');
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').cellRenderer)
      .toBe(component.baseColumnDefs[3].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'RefKey').editable).toBeTrue();
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should hide managed columns only in UI and keep full row data in business selection payload', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.sme-review',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'RefKey' || column.name === 'Refsys',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).toContain('__selection');
    expect(component.columnDefs.map(column => column.field)).not.toContain('RefKey');
    expect(component.columnDefs.map(column => column.field)).not.toContain('Refsys');

    component.agGrid = {
      api: {
        getSelectedNodes: () => [{ id: 'node-1', data: createSelectedRowData() }],
      },
    } as unknown as AgGridAngular;

    component.getSelectedRows();

    const setReviewFramePayload = productService.setReviewFrame.calls.mostRecent().args[0] as unknown as Record<string, unknown>[];
    expect(setReviewFramePayload).toEqual([jasmine.objectContaining({ RefKey: 'PROC-1', Refsys: 'Nexus' })]);
    const selectionPayload = productService.setSmeReviewSelection.calls.mostRecent().args[0] as {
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
      tableId: 'enovia.sme-review',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'PART_TYPE',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).not.toContain('PART_TYPE');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.sme-review',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(9);
    expect(component.columnDefs.map(column => column.field)).toContain('PART_TYPE');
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

  it('should not wrap any SME review column', () => {
    expect(component.baseColumnDefs.every(column => column.type !== ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)).toBeTrue();
    expect(component.columnDefs.every(column => column.type !== ENOVIA_WRAPPED_TEXT_COLUMN_TYPE)).toBeTrue();
  });

  it('should disable tooltip for __selection and reuse the shared getter on all six editable renderers', () => {
    const gridContract = component as unknown as { readonly defaultColDef: ColDef };
    const selectionColumn = component.baseColumnDefs.find(column => column.field === '__selection')!;
    const editableFields = [
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ];

    expect(component.baseColumnDefs[0]).toBe(selectionColumn);
    expect(selectionColumn.checkboxSelection).toBeTrue();
    expect(selectionColumn.headerCheckboxSelection).toBeTrue();
    expect(typeof selectionColumn.tooltipValueGetter).toBe('function');
    expect((selectionColumn.tooltipValueGetter as Function)({})).toBeNull();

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

  it('should render errMsg only when non-empty between instructions and toolbar and preserve the Next disabled rule', () => {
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

  it('should preserve system, editable, renderer, tooltip and no-wrap contracts through Column Manager changes', () => {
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
    expectSmeGridContract(component, editableFields);

    component.onColumnManagerConfigSaved({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(9);
    expectSmeGridContract(component, editableFields);
  });

  it('should restore default approved rows and edited values from saved SME review selection', () => {
    const approvedNode = createLeafNode('node-1', 'Y');
    const rejectedNode = createLeafNode('node-2', 'N');
    const gridApi = createGridApi([approvedNode, rejectedNode]);
    productService.getSmeReviewSelection.and.returnValue({
      smereview: [{
        id: 'node-2',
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
    expect(approvedNode.setSelected).toHaveBeenCalledWith(true);
    expect(rejectedNode.setSelected).toHaveBeenCalledWith(false);
    expect(rejectedNode.setDataValue).toHaveBeenCalledWith('source_label_s_field', 'Restored Source');
    expect(rejectedNode.setDataValue).toHaveBeenCalledWith('TestMethodID', 'Restored TM');
    expect(rejectedNode.setDataValue).toHaveBeenCalledWith('Refsys', 'Restored Source System');
    expect(rejectedNode.setSelected).toHaveBeenCalledWith(true);
  });
});

interface MockLeafNode {
  readonly id: string;
  readonly data: { readonly approve_match: string };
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

function expectSmeGridContract(
  component: SmeReviewComponent,
  editableFields: readonly string[],
): void {
  const gridContract = component as unknown as { readonly defaultColDef: ColDef };
  const selectionBase = component.baseColumnDefs.find(column => column.field === '__selection')!;
  const selectionRuntime = findRuntimeColumn(component.columnDefs, '__selection');

  expect(component.columnDefs[0].field).toBe('__selection');
  expect(selectionRuntime.cellRenderer).toBe(selectionBase.cellRenderer);
  expect(selectionRuntime.checkboxSelection).toBeTrue();
  expect(selectionRuntime.headerCheckboxSelection).toBeTrue();
  expect(selectionRuntime.tooltipValueGetter).toBe(selectionBase.tooltipValueGetter);
  expect((selectionRuntime.tooltipValueGetter as Function)({})).toBeNull();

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

function createLeafNode(id: string, approveMatch: string): MockLeafNode {
  return {
    id,
    data: { approve_match: approveMatch },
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
    JoinKey: 'Part GCAS',
    PART_TYPE: 'Part Type',
    source_label_s_field: 'Analytical',
    TestMethodID: 'TM-1',
    TestMethodDesc: 'Description',
    Parameter_Consumable_Instrument: 'Parameter-1',
    RefKey: 'PROC-1',
    Refsys: 'Nexus',
  };
}
