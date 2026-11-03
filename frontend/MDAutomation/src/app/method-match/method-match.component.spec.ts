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
import { MethodMatchComponent } from './method-match.component';

describe('MethodMatchComponent', () => {
  let component: MethodMatchComponent;
  let fixture: ComponentFixture<MethodMatchComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let productService: jasmine.SpyObj<ProductService>;
  let storage: { get: jasmine.Spy };

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));
    productService = jasmine.createSpyObj<ProductService>('ProductService', [
      'getMasterMatchError',
      'logout',
      'getMMFrame',
      'getMethodMatchSelection',
      'getMasterMatch',
      'postMethodMatch',
      'setMMFrame',
      'setMethodMatchSelection',
    ]);
    productService.token = 'token';
    productService.username = 'user';
    productService.getMasterMatchError.and.returnValue(undefined);
    productService.getMMFrame.and.returnValue([]);
    productService.getMethodMatchSelection.and.returnValue(null);
    productService.getMasterMatch.and.returnValue([]);
    productService.postMethodMatch.and.returnValue(of({ match_store: [] }));
    storage = { get: jasmine.createSpy('get').and.returnValue(null) };

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [MethodMatchComponent],
      providers: [
        {
          provide: ProductService,
          useValue: productService,
        },
        {
          provide: AuditTrailService,
          useValue: {
            AuditFilter: false,
            AuditValues: { match_store: [] },
            getFromLocalStorage: jasmine.createSpy('getFromLocalStorage').and.returnValue([]),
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
    fixture = TestBed.createComponent(MethodMatchComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(MethodMatchComponent);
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

  it('should keep 14 method-match columns in ag-Grid and expose 13 managed columns', () => {
    expect(component.baseColumnDefs.length).toBe(14);
    expect(component.columnDefs.length).toBe(14);
    expect(component.columnManagerColumns.length).toBe(13);
    expect(component.columnManagerColumns.map(c => c.name)).toEqual([
      'source_label_s_field',
      'part_gcas',
      'part_type',
      'part_description',
      'incoming_method_id',
      'incoming_reportable_parameter',
      'enovia_tm_specifics',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
      'method_gcas',
      'MASTER_GCAS',
      'MASTER_VERSION',
    ]);
  });

  it('should mark approve_match as system and keep it out of manager defaults', () => {
    const approveMatchBaseColumn = component.baseColumnDefs.find(c => c.field === 'approve_match');
    const approveMatchManagedColumn = component.columnManagerColumns.find(c => c.name === 'approve_match');

    expect(approveMatchBaseColumn).toBeDefined();
    expect(approveMatchBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(approveMatchManagedColumn).toBeUndefined();
  });

  it('should not set any managed column as hidden by default when current columnDefs have no hidden columns', () => {
    expect(component.columnManagerColumns.every(column => column.hidden === false)).toBeTrue();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(component.columnDefs[0].field).toBe('approve_match');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, and preserve approve_match preselection', () => {
    const hiddenColumn = component.columnManagerColumns.find(column => column.name === 'MASTER_VERSION')!;
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === hiddenColumn.name,
      })),
    }));
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MethodMatchComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.method-match', localComponent.columnManagerColumns);
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain(hiddenColumn.name);
    expect(localComponent.columnDefs[0].field).toBe('approve_match');
    expectColumnContracts(localComponent);
    expectNoAppOnlyMetadata(localComponent.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const approvedNode = createLeafNode('Y');
    const rejectedNode = createLeafNode('N');
    const gridApi = createGridApi([approvedNode, rejectedNode]);

    localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(gridApi.forEachLeafNode).toHaveBeenCalled();
    expect(approvedNode.setSelected).toHaveBeenCalledWith(true);
    expect(rejectedNode.setSelected).toHaveBeenCalledWith(false);
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    localComponent.onColumnManagerConfigSaved({
      tableId: 'enovia.method-match',
      columns: localComponent.columnManagerColumns,
    });

    expect(gridApi.applyColumnState).toHaveBeenCalledWith(jasmine.objectContaining({
      state: jasmine.arrayContaining([{ colId: 'approve_match', hide: false }]),
      applyOrder: true,
    }));
  });

  it('should not request Column Manager config when there is no active session token', () => {
    productService.token = '';
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MethodMatchComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing editable columns, wrapped columns or tooltip contracts', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.method-match',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(14);
    expect(component.columnDefs[0].field).toBe('approve_match');
    expect(findRuntimeColumn(component.columnDefs, 'approve_match').cellRenderer)
      .toBe(component.baseColumnDefs[0].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').cellRenderer)
      .toBe(component.baseColumnDefs[1].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'source_label_s_field').tooltipValueGetter)
      .toBe(component.defaultColDef.tooltipValueGetter);
    expect(findRuntimeColumn(component.columnDefs, 'part_description').type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    expect(findRuntimeColumn(component.columnDefs, 'incoming_method_id').type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    expect(findRuntimeColumn(component.columnDefs, 'existing_method_id').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'existing_method_id').cellRenderer)
      .toBe(component.baseColumnDefs[8].cellRenderer);
    expect(findRuntimeColumn(component.columnDefs, 'nexus_parameter_list_id').editable).toBeTrue();
    expect(findRuntimeColumn(component.columnDefs, 'nexus_parameter_list_id').tooltipValueGetter)
      .toBe(component.defaultColDef.tooltipValueGetter);
    expectColumnContracts(component);
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should hide managed columns only in UI and keep full row data in business selection payload', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.method-match',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_GCAS' || column.name === 'method_gcas',
      })),
    });

    expect(component.columnDefs[0].field).toBe('approve_match');
    expect(component.columnDefs.map(column => column.field)).not.toContain('MASTER_GCAS');
    expect(component.columnDefs.map(column => column.field)).not.toContain('method_gcas');
    expectColumnContracts(component);

    component.agGrid = {
      api: {
        getSelectedNodes: () => [{ id: 'node-1', data: createSelectedRowData() }],
      },
    } as unknown as AgGridAngular;

    component.updateSelection();

    const setMMFramePayload = productService.setMMFrame.calls.mostRecent().args[0] as unknown as readonly Record<string, unknown>[];
    const selectionPayload = productService.setMethodMatchSelection.calls.mostRecent().args[0] as {
      readonly mastermethodmatch: readonly Record<string, unknown>[];
    };

    expect(setMMFramePayload).toEqual([jasmine.objectContaining({
      MASTER_GCAS: 'MPMP-00027474',
      method_gcas: 'METHOD-1',
    })]);
    expect(selectionPayload.mastermethodmatch).toEqual([jasmine.objectContaining({
      MASTER_GCAS: 'MPMP-00027474',
      method_gcas: 'METHOD-1',
      sourceLabel: 'Analytical',
      existing_method_id: 'Existing Method',
      existing_reportable_parameter: 'Existing Parameter',
    })]);
  });

  it('should apply host defaults immediately when reset result is emitted as configSaved', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.method-match',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'MASTER_VERSION',
      })),
    });

    expect(component.columnDefs[0].field).toBe('approve_match');
    expect(component.columnDefs.map(column => column.field)).not.toContain('MASTER_VERSION');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.method-match',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(14);
    expect(component.columnDefs[0].field).toBe('approve_match');
    expect(component.columnDefs.map(column => column.field)).toContain('MASTER_VERSION');
    expectColumnContracts(component);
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

  it('should wrap only part_description and incoming_method_id with the agreed widths and no upper resize limit', () => {
    const wrappedColumns = component.baseColumnDefs.filter(column => column.type === ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);

    expect(wrappedColumns.map(column => column.field)).toEqual(['part_description', 'incoming_method_id']);

    ['part_description', 'incoming_method_id'].forEach(field => {
      const wrapped = component.baseColumnDefs.find(column => column.field === field)!;

      expect(wrapped).toEqual(jasmine.objectContaining({
        field,
        type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
        resizable: true,
        width: 300,
        minWidth: 100,
      }));
      expect(wrapped.maxWidth).toBeUndefined();
    });

    component.baseColumnDefs
      .filter(column => !['part_description', 'incoming_method_id'].includes(column.field))
      .forEach(column => expect(column.type).not.toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE));
  });

  it('should share the default tooltip getter across editable icon-renderer columns and disable it for approve_match', () => {
    const tooltipGetter = component.defaultColDef.tooltipValueGetter;

    expect(tooltipGetter).toEqual(jasmine.any(Function));
    expect((findRuntimeColumn(component.columnDefs, 'approve_match').tooltipValueGetter as Function | undefined)?.({})).toBeNull();

    [
      'source_label_s_field',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
    ].forEach(field => {
      expect(component.baseColumnDefs.find(column => column.field === field)?.tooltipValueGetter).toBe(tooltipGetter);
      expect(findRuntimeColumn(component.columnDefs, field).tooltipValueGetter).toBe(tooltipGetter);
    });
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

  it('should not render the errorDefault container and should keep Next enabled when the message is empty', () => {
    component.errorDefault = '';
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.div-3')).toBeNull();
    expect((fixture.nativeElement.querySelector('.enovia-nav-button-next') as HTMLButtonElement).disabled).toBeFalse();
  });

  it('should not render the errorDefault container or disable Next for whitespace', () => {
    component.errorDefault = '   ';
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.div-3')).toBeNull();
    expect((fixture.nativeElement.querySelector('.enovia-nav-button-next') as HTMLButtonElement).disabled).toBeFalse();
  });

  it('should render errorDefault as an alert between instructions and toolbar and disable Next when the message is present', () => {
    component.errorDefault = 'Matching failed for selected rows';
    fixture.detectChanges();

    const page = fixture.nativeElement.querySelector('.enovia-table-page') as HTMLElement;
    const errorMessage = fixture.nativeElement.querySelector('.div-3') as HTMLElement | null;
    const nextButton = fixture.nativeElement.querySelector('.enovia-nav-button-next') as HTMLButtonElement | null;

    expect(page.children.length).toBe(4);
    expect(page.children[0].classList.contains('enovia-table-page__instructions')).toBeTrue();
    expect(page.children[1].classList.contains('div-3')).toBeTrue();
    expect(page.children[2].classList.contains('enovia-table-page__toolbar')).toBeTrue();
    expect(page.children[3].classList.contains('enovia-table-page__grid')).toBeTrue();
    expect(errorMessage).not.toBeNull();
    expect(errorMessage!.classList.contains('enovia-table-page__message')).toBeTrue();
    expect(errorMessage!.getAttribute('role')).toBe('alert');
    expect(errorMessage!.getAttribute('aria-live')).toBe('assertive');
    expect(errorMessage!.textContent?.trim()).toBe('Matching failed for selected rows');
    expect(nextButton).not.toBeNull();
    expect(nextButton!.disabled).toBeTrue();
  });
});

interface MockLeafNode {
  readonly data: { readonly approve_match: string };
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

function expectColumnContracts(component: MethodMatchComponent): void {
  const approveMatch = findRuntimeColumn(component.columnDefs, 'approve_match');
  const approveMatchBase = component.baseColumnDefs.find(column => column.field === 'approve_match')!;

  expect(component.columnDefs[0].field).toBe('approve_match');
  expect(approveMatch.cellRenderer).toBe(approveMatchBase.cellRenderer);
  expect(approveMatch.checkboxSelection).toBeTrue();
  expect(approveMatch.headerCheckboxSelection).toBeTrue();
  expect((approveMatch.tooltipValueGetter as Function)({})).toBeNull();

  ['part_description', 'incoming_method_id'].forEach(field => {
    const wrapped = findRuntimeColumn(component.columnDefs, field);

    expect(wrapped.type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    expect(wrapped.width).toBe(300);
    expect(wrapped.minWidth).toBe(100);
    expect(wrapped.resizable).toBeTrue();
    expect(wrapped.maxWidth).toBeUndefined();
  });

  [
    'source_label_s_field',
    'existing_method_id',
    'existing_reportable_parameter',
    'nexus_parameter_list_id',
  ].forEach(field => {
    const editable = findRuntimeColumn(component.columnDefs, field);
    const editableBase = component.baseColumnDefs.find(column => column.field === field)!;

    expect(editable.editable).toBeTrue();
    expect(editable.cellRenderer).toBe(editableBase.cellRenderer);
    expect(editable.tooltipValueGetter).toBe(component.defaultColDef.tooltipValueGetter);
  });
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

function createSelectedRowData(): Record<string, unknown> {
  return {
    source_label_s_field: 'Analytical',
    existing_method_id: 'Existing Method',
    existing_reportable_parameter: 'Existing Parameter',
    JoinIndex: 118,
    MASTER_GCAS: 'MPMP-00027474',
    MASTER_VERSION: '002',
    approve_match: 'Y',
    dataload_id: 'DL_jbtest3_All_1',
    enovia_tm_specifics: 'Visual',
    incoming_method_id: 'Appearance Visual',
    incoming_reportable_parameter: 'Appearance Overall',
    index1: 118,
    method_gcas: 'METHOD-1',
    nexus_parameter_list_id: 'Nexus Parameter',
    part_description: 'Part Description',
    part_gcas: 'Part GCAS',
    part_type: 'Part Type',
    temp_key: 'temp-key',
    tm_gcas: 'TM GCAS',
  };
}
