import { CommonModule } from '@angular/common';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { GridApi, GridReadyEvent } from 'ag-grid-community';
import { SESSION_STORAGE } from 'ngx-webstorage-service';
import { of, Subject } from 'rxjs';
import { environment } from '../../environments/environment';

import { ColumnManagerApiService, ColumnManagerConfig } from '../column-manager';
import { AuditTrailService } from '../services/audit-trail.service';
import {
  ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
  createEnoviaColumnTypes,
  createEnoviaDefaultColDef,
} from '../shared/enovia-grid/enovia-grid.config';
import { ProductService } from '../services/product.service';
import { MasterFrameComponent } from './master-frame.component';

describe('MasterFrameComponent', () => {
  let component: MasterFrameComponent;
  let fixture: ComponentFixture<MasterFrameComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let productServiceMock: any;
  let auditTrailServiceMock: any;
  let routerMock: any;
  const originalShortcutFlag = environment.enableEnoviaSkipToTransformation;

  afterEach(() => {
    environment.enableEnoviaSkipToTransformation = originalShortcutFlag;
  });

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['loadColumnConfig']);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));
    productServiceMock = {
      token: 'token',
      username: 'user',
      getProductSelect: () => [],
      postMasterFrame: () => of({ master_frame: [] }),
      postSamplingPlanShortcutCheck: jasmine.createSpy('postSamplingPlanShortcutCheck').and.returnValue(of({ eligible: true })),
      logout: jasmine.createSpy('logout'),
      setMasterFrame: jasmine.createSpy('setMasterFrame'),
    };
    auditTrailServiceMock = {
      AuditFilter: false,
      AuditValues: { master_frame: [] },
      getFromLocalStorage: jasmine.createSpy('getFromLocalStorage').and.returnValue(null),
      storeOnLocalStorage: jasmine.createSpy('storeOnLocalStorage'),
      clearStorageKey: jasmine.createSpy('clearStorageKey'),
    };
    routerMock = { navigate: jasmine.createSpy('navigate') };

    await TestBed.configureTestingModule({
      imports: [CommonModule],
      declarations: [ MasterFrameComponent ],
      providers: [
        {
          provide: ProductService,
          useValue: productServiceMock,
        },
        {
          provide: AuditTrailService,
          useValue: auditTrailServiceMock,
        },
        {
          provide: Router,
          useValue: routerMock,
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
    fixture = TestBed.createComponent(MasterFrameComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  [true, false].forEach(eligible => {
    it(`should hide the entire shortcut panel when disabled and backend eligibility is ${eligible}`, () => {
      environment.enableEnoviaSkipToTransformation = false;
      component.res = {
        skip_selection_flow: eligible,
        skip_selection_details: {
          sampling_plan_id: 'PLAN1',
          expected_spec_ids: ['SPEC1', 'SPEC2'],
          green_spec_ids: ['SPEC1'],
          missing_spec_ids: ['SPEC2'],
        },
      };
      fixture.detectChanges();

      expect(fixture.nativeElement.querySelector('.skip-selection-panel-wrapper')).toBeNull();
      expect(fixture.nativeElement.querySelector('.skip-selection-panel__button')).toBeNull();
      expect(component.canSkipToTransformation).toBeFalse();

      component.skipToBeginTransformation();

      expect(productServiceMock.postSamplingPlanShortcutCheck).not.toHaveBeenCalled();
      expect(routerMock.navigate).not.toHaveBeenCalled();
    });
  });

  it('should not render the enabled panel without sampling plan details', () => {
    environment.enableEnoviaSkipToTransformation = true;
    component.res = { skip_selection_flow: true };
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.skip-selection-panel-wrapper')).toBeNull();
  });

  it('should keep the initialization binding stable and cancel pending column config on destroy', () => {
    const response = new Subject<ColumnManagerConfig>();
    columnManagerApiService.loadColumnConfig.and.returnValue(response);
    const localFixture = TestBed.createComponent(MasterFrameComponent);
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

  it('should disable the shortcut when the backend found no green specs', () => {
    environment.enableEnoviaSkipToTransformation = true;
    component.res = {
      skip_selection_flow: false,
      skip_selection_details: { expected_spec_ids: ['SPEC1'], green_spec_ids: [] },
    };
    fixture.detectChanges();

    const button = fixture.nativeElement.querySelector('.skip-selection-panel__button') as HTMLButtonElement;
    expect(button.disabled).toBeTrue();
  });

  it('should enable skip to transformation when eligible and not loading', () => {
    environment.enableEnoviaSkipToTransformation = true;
    component.res = {
      skip_selection_details: {},
      skip_selection_flow: true,
    };
    fixture.detectChanges();

    const button = fixture.nativeElement.querySelector('.skip-selection-panel__button') as HTMLButtonElement;

    expect(button.disabled).toBeFalse();
  });

  it('should not revalidate when the backend says skipping is unavailable', () => {
    environment.enableEnoviaSkipToTransformation = true;
    component.res = {
      skip_selection_details: {},
      skip_selection_flow: false,
    };

    component.skipToBeginTransformation();

    expect(productServiceMock.postSamplingPlanShortcutCheck).not.toHaveBeenCalled();
  });

  it('should revalidate and route an eligible shortcut directly to data-load', () => {
    environment.enableEnoviaSkipToTransformation = true;
    component.res = {
      skip_selection_flow: true,
      skip_selection_details: { sampling_plan_id: 'PLAN1', green_spec_ids: ['SPEC1'] },
    };

    component.skipToBeginTransformation();

    expect(productServiceMock.postSamplingPlanShortcutCheck).toHaveBeenCalledWith({
      username: 'user',
      sampling_plan_id: 'PLAN1',
    });
    expect(auditTrailServiceMock.storeOnLocalStorage).toHaveBeenCalledWith(
      'user-sampling-plan-shortcut',
      JSON.stringify({ sampling_plan_id: 'PLAN1' }),
    );
    expect(routerMock.navigate).toHaveBeenCalledWith([
      'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load',
    ]);
  });

  it('should leave the shortcut screen available when click-time revalidation fails', () => {
    environment.enableEnoviaSkipToTransformation = true;
    productServiceMock.postSamplingPlanShortcutCheck.and.returnValue(of({
      eligible: false,
      details: { sampling_plan_id: 'PLAN1', green_spec_ids: [] },
    }));
    component.res = {
      skip_selection_flow: true,
      skip_selection_details: { sampling_plan_id: 'PLAN1', green_spec_ids: ['SPEC1'] },
    };

    component.skipToBeginTransformation();

    expect(component.canSkipToTransformation).toBeFalse();
    expect(component.skipSelectionError).toContain('no longer eligible');
    expect(routerMock.navigate).not.toHaveBeenCalled();
  });

  it('should preserve the normal Next route', () => {
    component.agGrid = { api: { getSelectedNodes: () => [] } } as any;

    component.getSelectedRows();

    expect(productServiceMock.setMasterFrame).toHaveBeenCalledWith([]);
    expect(auditTrailServiceMock.clearStorageKey).toHaveBeenCalledWith('user-sampling-plan-shortcut');
    expect(routerMock.navigate).toHaveBeenCalledWith(['home/enovia/prod-select/prod/master-frame/test-method']);
  });

  it('should render the shared Enovia table page structure', () => {
    const element = fixture.nativeElement as HTMLElement;
    const page = element.querySelector('.enovia-table-page');
    const instructions = page?.querySelector('.enovia-table-page__instructions');
    const toolbar = page?.querySelector('.enovia-table-page__toolbar');
    const gridWrapper = page?.querySelector('.enovia-table-page__grid');

    expect(page).not.toBeNull();
    expect(instructions).not.toBeNull();
    expect(instructions?.getAttribute('tabindex')).toBe('0');
    expect(instructions?.getAttribute('role')).toBe('region');
    expect(instructions?.getAttribute('aria-label')).toBe('Master row selector instructions');
    expect(toolbar).not.toBeNull();
    expect(gridWrapper).not.toBeNull();
    expect(gridWrapper?.querySelector('ag-grid-angular.enovia-data-grid')).not.toBeNull();
  });

  it('should not set a fixed inline height on ag-Grid', () => {
    const grid = fixture.nativeElement.querySelector('ag-grid-angular') as HTMLElement;

    expect(grid.style.height).toBe('');
    expect(grid.getAttribute('style')).not.toContain('1000px');
  });

  it('should use 50 rows by default and expose the supported page sizes', () => {
    expect(component.paginationPageSize).toBe(50);
    expect(component.paginationPageSizeOptions).toEqual([5, 20, 35, 50]);
    expect(component.paginationPageSizeOptions).toContain(component.paginationPageSize);
  });

  it('should create isolated shared grid configuration objects', () => {
    const firstDefaultColDef = createEnoviaDefaultColDef();
    const secondDefaultColDef = createEnoviaDefaultColDef();
    const firstColumnTypes = createEnoviaColumnTypes();
    const secondColumnTypes = createEnoviaColumnTypes();

    expect(firstDefaultColDef).not.toBe(secondDefaultColDef);
    expect(firstColumnTypes).not.toBe(secondColumnTypes);
    expect(firstColumnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE])
      .not.toBe(secondColumnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE]);
    expect(firstColumnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE].cellStyle)
      .not.toBe(secondColumnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE].cellStyle);
  });

  it('should wrap column headers and clamp them to two lines', () => {
    expect(component.defaultColDef).toEqual({
      headerClass: 'enovia-two-line-header',
      tooltipValueGetter: jasmine.any(Function),
      wrapHeaderText: true,
    });
    expect(documentContainsCss('.enovia-data-grid .enovia-two-line-header .ag-header-cell-text')).toBeTrue();
    expect(documentContainsCss('-webkit-line-clamp: 2')).toBeTrue();
    expect(documentContainsCss('max-height: 2.4em')).toBeTrue();
    expect(documentContainsCss('overflow-wrap: anywhere')).toBeTrue();
  });

  it('should configure truncated-only tooltips for all columns with half the default delay', () => {
    expect(component.tooltipShowMode).toBe('whenTruncated');
    expect(component.tooltipShowDelay).toBe(1000);
    expect(component.defaultColDef.tooltipValueGetter).toEqual(jasmine.any(Function));
    expect(component.baseColumnDefs[0].tooltipValueGetter).toEqual(jasmine.any(Function));
    expect(component.columnDefs[0].tooltipValueGetter).toBe(component.baseColumnDefs[0].tooltipValueGetter);
  });

  it('should reduce horizontal header and cell padding below 1900px viewport width', () => {
    expect(documentContainsCss('@media (max-width: 1899.98px)')).toBeTrue();
    expect(documentContainsCss('.enovia-data-grid .ag-cell')).toBeTrue();
    expect(documentContainsCss('.enovia-data-grid .ag-header-cell')).toBeTrue();
    expect(documentContainsCss('.enovia-data-grid .ag-header-group-cell')).toBeTrue();
    expect(documentContainsCss('padding-left: 8px')).toBeTrue();
    expect(documentContainsCss('padding-right: 8px')).toBeTrue();
  });

  it('should use the shared wrapped-text type with screen-local widths', () => {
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

    for (const field of ['S_TEST_METHOD_SPECIFICS', 'RELEASE_CRITERIA']) {
      const baseColumn = component.baseColumnDefs.find(c => c.field === field);
      const runtimeColumn = component.columnDefs.find(c => c.field === field);

      for (const column of [baseColumn, runtimeColumn]) {
        expect(column).toBeDefined();
        expect(column!.width).toBe(400);
        expect(column!.minWidth).toBe(200);
        expect(column!.maxWidth).toBeUndefined();
        expect(column!.resizable).toBeTrue();
        expect(column!.type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
        expect(column!.wrapText).toBeUndefined();
        expect(column!.autoHeight).toBeUndefined();
        expect(column!.cellStyle).toBeUndefined();
      }
    }
  });

  it('should center the page summary and place the row summary immediately to its left', () => {
    const grid = fixture.nativeElement.querySelector('ag-grid-angular') as HTMLElement;
    const paginationPanel = document.createElement('div');
    const pageSizePanel = document.createElement('div');
    const rowSummaryPanel = document.createElement('div');
    const pageSummaryPanel = document.createElement('div');
    const externalPaginationPanel = document.createElement('div');
    paginationPanel.className = 'ag-paging-panel';
    paginationPanel.style.width = '800px';
    pageSizePanel.className = 'ag-paging-page-size';
    pageSizePanel.textContent = `Page size: ${component.paginationPageSize}`;
    rowSummaryPanel.className = 'ag-paging-row-summary-panel';
    rowSummaryPanel.textContent = `1 to ${component.paginationPageSize} of 100`;
    pageSummaryPanel.className = 'ag-paging-page-summary-panel';
    pageSummaryPanel.textContent = `Page 1 of ${Math.ceil(100 / component.paginationPageSize)}`;
    externalPaginationPanel.className = 'ag-paging-panel';
    paginationPanel.append(pageSizePanel, rowSummaryPanel, pageSummaryPanel);
    grid.appendChild(paginationPanel);
    document.body.appendChild(externalPaginationPanel);

    try {
      const paginationRect = paginationPanel.getBoundingClientRect();
      const rowSummaryRect = rowSummaryPanel.getBoundingClientRect();
      const pageSummaryRect = pageSummaryPanel.getBoundingClientRect();
      const paginationCenter = paginationRect.left + paginationRect.width / 2;
      const pageSummaryCenter = pageSummaryRect.left + pageSummaryRect.width / 2;

      expect(getComputedStyle(paginationPanel).display).toBe('grid');
      expect(Math.abs(pageSummaryCenter - paginationCenter)).toBeLessThan(0.5);
      expect(rowSummaryRect.right).toBeLessThanOrEqual(pageSummaryRect.left);
      expect(getComputedStyle(pageSizePanel).position).toBe('absolute');
      expect(getComputedStyle(pageSizePanel).insetInlineStart).toBe('0px');
      expect(getComputedStyle(rowSummaryPanel).gridColumnStart).toBe('1');
      expect(getComputedStyle(rowSummaryPanel).justifySelf).toBe('end');
      expect(getComputedStyle(pageSummaryPanel).gridColumnStart).toBe('2');
      expect(pageSizePanel.getBoundingClientRect().top).toBe(pageSummaryRect.top);
      expect(getComputedStyle(externalPaginationPanel).display).not.toBe('grid');
    } finally {
      externalPaginationPanel.remove();
    }
  });

  it('should apply the shared flex and overflow layout contract', () => {
    const host = fixture.nativeElement as HTMLElement;
    const page = host.querySelector('.enovia-table-page') as HTMLElement;
    const instructions = host.querySelector('.enovia-table-page__instructions') as HTMLElement;
    const gridWrapper = host.querySelector('.enovia-table-page__grid') as HTMLElement;

    expect(getComputedStyle(host).display).toBe('flex');
    expect(getComputedStyle(host).paddingBottom).toBe('15px');
    expect(getComputedStyle(host).paddingLeft).toBe('15px');
    expect(getComputedStyle(host).paddingRight).toBe('15px');
    expect(getComputedStyle(page).display).toBe('flex');
    expect(getComputedStyle(page).minWidth).toBe('0px');
    expect(getComputedStyle(instructions).alignItems).toBe('flex-start');
    expect(getComputedStyle(instructions).overflowY).toBe('auto');
    expect(getComputedStyle(gridWrapper).flexGrow).toBe('1');
    expect(getComputedStyle(gridWrapper).overflow).toBe('hidden');
  });

  it('should include the low viewport host scroll fallback', () => {
    expect(documentContainsCss('@media (max-height: 480px)')).toBeTrue();
    expect(documentContainsCss('min-height: 480px')).toBeTrue();
    expect(documentContainsCss('min-height: 240px')).toBeTrue();
  });

  it('should keep 15 master-frame columns in ag-Grid and expose 14 managed columns to Column Manager', () => {
    expect(component.baseColumnDefs.length).toBe(15);
    expect(component.columnDefs.length).toBe(15);
    expect(component.columnManagerColumns.length).toBe(14);
    expect(component.columnManagerColumns.map(c => c.name)).toEqual([
      'MASTER_VERSION',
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
    ]);
  });

  it('should mark MASTER_GCAS selection column as system and keep it out of manager defaults', () => {
    const masterGcasBaseColumn = component.baseColumnDefs.find(c => c.field === 'MASTER_GCAS');
    const masterGcasColumn = component.columnManagerColumns.find(c => c.name === 'MASTER_GCAS');

    expect(masterGcasBaseColumn).toBeDefined();
    expect(masterGcasBaseColumn!.columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(masterGcasColumn).toBeUndefined();
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ system: true, systemOrder: 0 });
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should load saved config in ngOnInit before grid ready, without a second load on grid ready, and preserve ag-Grid column capabilities', () => {
    const hiddenColumn = component.columnManagerColumns.find(column => column.canHide !== false)!;
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: component.columnManagerTableId,
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === hiddenColumn.name,
      })),
    }));
    columnManagerApiService.loadColumnConfig.calls.reset();

    const localFixture = TestBed.createComponent(MasterFrameComponent);
    const localComponent = localFixture.componentInstance;
    localFixture.detectChanges();

    expect(columnManagerApiService.loadColumnConfig)
      .toHaveBeenCalledOnceWith('enovia.master-frame', localComponent.columnManagerColumns);
    expect(localComponent.columnDefs.map(column => column.field)).not.toContain(hiddenColumn.name);
    expect(localComponent.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(localComponent.columnDefs[0].cellRenderer).toBe(localComponent.baseColumnDefs[0].cellRenderer);
    expect(localComponent.columnDefs[0].tooltipValueGetter).toBe(localComponent.baseColumnDefs[0].tooltipValueGetter);
    expect(localComponent.columnDefs[0].checkboxSelection).toBeTrue();
    expectNoAppOnlyMetadata(localComponent.columnDefs);

    const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
    const gridApi = createGridApi();

    localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

    expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
    expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);

    // The GridApi captured by onGridReady must still be wired for later config applications.
    localComponent.onColumnManagerConfigSaved({
      tableId: 'enovia.master-frame',
      columns: localComponent.columnManagerColumns,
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

    const localFixture = TestBed.createComponent(MasterFrameComponent);
    localFixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
    expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
  });

  it('should apply configSaved result without losing cellRenderer for MASTER_GCAS', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-frame',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(15);
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(component.columnDefs[0].cellRenderer).toBe(component.baseColumnDefs[0].cellRenderer);
    expect(component.columnDefs[0].tooltipValueGetter).toBe(component.baseColumnDefs[0].tooltipValueGetter);
    for (const field of ['S_TEST_METHOD_SPECIFICS', 'RELEASE_CRITERIA']) {
      expect(component.columnDefs.find(column => column.field === field)).toEqual(jasmine.objectContaining({
        width: 400,
        minWidth: 200,
        type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
      }));
    }
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should apply host defaults immediately when reset result is emitted as configSaved', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-frame',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'RefKey',
      })),
    });

    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(component.columnDefs.map(column => column.field)).not.toContain('RefKey');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.master-frame',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.length).toBe(15);
    expect(component.columnDefs[0].field).toBe('MASTER_GCAS');
    expect(component.columnDefs[0].cellRenderer).toBe(component.baseColumnDefs[0].cellRenderer);
    expect(component.columnDefs.map(column => column.field)).toContain('RefKey');
    expectNoAppOnlyMetadata(component.columnDefs);
  });
});

function expectNoAppOnlyMetadata(definitions: readonly object[]): void {
  expect(definitions.every(columnDef => !('columnManager' in columnDef))).toBeTrue();
}

function documentContainsCss(fragment: string): boolean {
  return Array.from(document.styleSheets).some(styleSheet => {
    try {
      return Array.from(styleSheet.cssRules).some(rule => rule.cssText.includes(fragment));
    } catch {
      return false;
    }
  });
}

function createGridApi(): GridApi {
  return {
    isDestroyed: jasmine.createSpy('isDestroyed').and.returnValue(false),
    getAllDisplayedColumns: jasmine.createSpy('getAllDisplayedColumns').and.returnValue([]),
    setGridOption: jasmine.createSpy('setGridOption'),
    sizeColumnsToFit: jasmine.createSpy('sizeColumnsToFit'),
    applyColumnState: jasmine.createSpy('applyColumnState'),
  } as unknown as GridApi;
}
