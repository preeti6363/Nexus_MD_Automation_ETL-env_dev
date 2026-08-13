import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { GridApi, GridReadyEvent } from 'ag-grid-community';
import { SESSION_STORAGE } from 'ngx-webstorage-service';
import { of } from 'rxjs';

import { ColumnManagerApiService } from '../column-manager';
import {
  ENOVIA_GRID_PAGE_SIZE,
  ENOVIA_GRID_PAGE_SIZE_OPTIONS,
  ENOVIA_GRID_TOOLTIP_SHOW_DELAY,
  ENOVIA_GRID_TOOLTIP_SHOW_MODE,
  ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
} from '../shared/enovia-grid/enovia-grid.config';
import { AuditTrailService } from '../services/audit-trail.service';
import { ProductService } from '../services/product.service';
import { ProductComponent } from './product.component';

describe('ProductComponent', () => {
  let component: ProductComponent;
  let fixture: ComponentFixture<ProductComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>(
      'ColumnManagerApiService',
      ['loadColumnConfig'],
    );
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({
      tableId,
      columns,
    }));

    await TestBed.configureTestingModule({
      declarations: [ProductComponent],
      providers: [
        {
          provide: ProductService,
          useValue: {
            token: 'token',
            username: 'user',
            getProductFrame: () => ({ products: [] }),
            logout: jasmine.createSpy('logout'),
            resetSelections: jasmine.createSpy('resetSelections'),
            setProductSelect: jasmine.createSpy('setProductSelect'),
          },
        },
        {
          provide: AuditTrailService,
          useValue: {
            AuditFilter: false,
            AuditValues: { products: [] },
            storeOnLocalStorage: jasmine.createSpy('storeOnLocalStorage'),
            clearStorageKey: jasmine.createSpy('clearStorageKey'),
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
    fixture = TestBed.createComponent(ProductComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should mark Part GCAS as not hideable by ManagedColumnDef metadata', () => {
    const partGcasColumn = component.columnManagerColumns.find(c => c.name === 'U_REFERENCEKEY');

    expect(partGcasColumn).toBeDefined();
    expect(partGcasColumn!.label).toBe('Part GCAS');
    expect(partGcasColumn!.canHide).toBe(false);
    expect(partGcasColumn!.hidden).toBe(false);
  });

  it('should not pass app-only metadata to ag-Grid runtime definitions', () => {
    expect(component.baseColumnDefs[0].columnManager).toEqual({ canHide: false });
    expect(component.columnDefs[0].field).toBe('U_REFERENCEKEY');
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  it('should apply host defaults immediately when reset result is emitted as configSaved', () => {
    component.onColumnManagerConfigSaved({
      tableId: 'enovia.prod',
      columns: component.columnManagerColumns.map(column => ({
        ...column,
        hidden: column.name === 'PRODUCTDESC',
      })),
    });

    expect(component.columnDefs.map(column => column.field)).not.toContain('PRODUCTDESC');

    component.onColumnManagerConfigSaved({
      tableId: 'enovia.prod',
      columns: component.columnManagerColumns,
    });

    expect(component.columnDefs.map(column => column.field)).toEqual([
      'U_REFERENCEKEY',
      'SAMPLETYPEID',
      'PRODUCTCLASSIFICATION',
      'PRODUCTDESC',
      'U_REVISIONNUMBER',
      'U_ENOVIAPRODSTATUS',
    ]);
    expectNoAppOnlyMetadata(component.columnDefs);
  });

  // ── Enovia Grid contract ───────────────────────────────────────────────────

  describe('Enovia Grid contract', () => {
    it('should have paginationPageSize set to ENOVIA_GRID_PAGE_SIZE (50)', () => {
      expect(component.paginationPageSize).toBe(ENOVIA_GRID_PAGE_SIZE);
    });

    it('should have paginationPageSizeOptions matching ENOVIA_GRID_PAGE_SIZE_OPTIONS', () => {
      expect(component.paginationPageSizeOptions).toEqual([...ENOVIA_GRID_PAGE_SIZE_OPTIONS]);
    });

    it('should have tooltipShowMode set to whenTruncated', () => {
      expect(component.tooltipShowMode).toBe(ENOVIA_GRID_TOOLTIP_SHOW_MODE);
    });

    it('should have tooltipShowDelay set to 1000 ms', () => {
      expect(component.tooltipShowDelay).toBe(ENOVIA_GRID_TOOLTIP_SHOW_DELAY);
    });

    it('should expose defaultColDef from createEnoviaDefaultColDef factory', () => {
      expect(component.defaultColDef).toBeDefined();
      expect(component.defaultColDef.wrapHeaderText).toBeTrue();
    });

    it('should expose columnTypes containing enoviaWrappedText type', () => {
      expect(component.columnTypes).toBeDefined();
      expect(component.columnTypes[ENOVIA_WRAPPED_TEXT_COLUMN_TYPE]).toBeDefined();
    });
  });

  // ── Column definitions — functional properties ────────────────────────────

  describe('Column definitions', () => {
    it('should configure PRODUCTDESC with enoviaWrappedText type', () => {
      const col = component.baseColumnDefs.find(c => c.field === 'PRODUCTDESC');

      expect(col).toBeDefined();
      expect(col!.type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    });

    it('should configure PRODUCTDESC with width 400 and minWidth 200', () => {
      const col = component.baseColumnDefs.find(c => c.field === 'PRODUCTDESC');

      expect(col).toBeDefined();
      expect(col!.width).toBe(400);
      expect(col!.minWidth).toBe(200);
    });

    it('should suppress U_REFERENCEKEY tooltip — tooltipValueGetter returns null', () => {
      const col = component.baseColumnDefs.find(c => c.field === 'U_REFERENCEKEY');

      expect(col).toBeDefined();
      expect(col!.tooltipValueGetter).toBeDefined();
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      expect((col!.tooltipValueGetter as Function)({} as any)).toBeNull();
    });
  });

  // ── Column Manager integration — functional properties survive round-trip ─

  describe('Column Manager integration', () => {
    it('should preserve functional column properties and metadata after config load', () => {
      const gridApi = createGridApi();

      component.onGridReady({ api: gridApi } as GridReadyEvent);

      const baseColumn = component.baseColumnDefs.find(c => c.field === 'U_REFERENCEKEY');
      const runtimeColumn = component.columnDefs.find(c => c.field === 'U_REFERENCEKEY');
      const productDescriptionColumn = component.columnDefs.find(c => c.field === 'PRODUCTDESC');
      const managedColumn = component.columnManagerColumns.find(c => c.name === 'U_REFERENCEKEY');

      expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
      expect(columnManagerApiService.loadColumnConfig)
        .toHaveBeenCalledWith('enovia.prod', component.columnManagerColumns);
      expect(runtimeColumn!.checkboxSelection).toBeTrue();
      expect(runtimeColumn!.headerCheckboxSelection).toBeTrue();
      expect(runtimeColumn!.tooltipValueGetter).toBe(baseColumn!.tooltipValueGetter);
      expect(productDescriptionColumn!.type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
      expect(productDescriptionColumn!.width).toBe(400);
      expect(productDescriptionColumn!.minWidth).toBe(200);
      expect(managedColumn).toEqual(jasmine.objectContaining({
        canHide: false,
        hidden: false,
      }));
      expectNoAppOnlyMetadata(component.columnDefs);
    });

    it('should preserve PRODUCTDESC type enoviaWrappedText after Column Manager config is applied', () => {
      component.onColumnManagerConfigSaved({
        tableId: 'enovia.prod',
        columns: component.columnManagerColumns,
      });

      const col = component.columnDefs.find(c => c.field === 'PRODUCTDESC');

      expect(col).toBeDefined();
      expect(col!.type).toBe(ENOVIA_WRAPPED_TEXT_COLUMN_TYPE);
    });

    it('should preserve PRODUCTDESC width and minWidth after Column Manager config is applied', () => {
      component.onColumnManagerConfigSaved({
        tableId: 'enovia.prod',
        columns: component.columnManagerColumns,
      });

      const col = component.columnDefs.find(c => c.field === 'PRODUCTDESC');

      expect(col).toBeDefined();
      expect(col!.width).toBe(400);
      expect(col!.minWidth).toBe(200);
    });

    it('should preserve U_REFERENCEKEY selection, tooltip and Column Manager metadata after config save', () => {
      component.onColumnManagerConfigSaved({
        tableId: 'enovia.prod',
        columns: component.columnManagerColumns,
      });

      const baseColumn = component.baseColumnDefs.find(c => c.field === 'U_REFERENCEKEY');
      const col = component.columnDefs.find(c => c.field === 'U_REFERENCEKEY');
      const managedColumn = component.columnManagerColumns.find(c => c.name === 'U_REFERENCEKEY');

      expect(col).toBeDefined();
      expect(col!.checkboxSelection).toBeTrue();
      expect(col!.headerCheckboxSelection).toBeTrue();
      expect(col!.tooltipValueGetter).toBe(baseColumn!.tooltipValueGetter);
      expect(managedColumn).toEqual(jasmine.objectContaining({
        canHide: false,
        hidden: false,
      }));
      expectNoAppOnlyMetadata(component.columnDefs);
    });
  });

  // ── Column Manager initialization order ────────────────────────────────────

  describe('Column Manager initialization order', () => {
    it('should apply the loaded config in ngOnInit before the grid becomes ready, and not reload it in onGridReady', () => {
      const hiddenColumn = component.columnManagerColumns.find(column => column.canHide !== false)!;
      columnManagerApiService.loadColumnConfig.and.returnValue(of({
        tableId: component.columnManagerTableId,
        columns: component.columnManagerColumns.map(column => ({
          ...column,
          hidden: column.name === hiddenColumn.name,
        })),
      }));
      columnManagerApiService.loadColumnConfig.calls.reset();

      const localFixture = TestBed.createComponent(ProductComponent);
      const localComponent = localFixture.componentInstance;
      localFixture.detectChanges();

      expect(columnManagerApiService.loadColumnConfig)
        .toHaveBeenCalledOnceWith('enovia.prod', localComponent.columnManagerColumns);
      expect(localComponent.columnDefs.map(column => column.field)).not.toContain(hiddenColumn.name);

      const callsBeforeGridReady = columnManagerApiService.loadColumnConfig.calls.count();
      const gridApi = createGridApi();

      localComponent.onGridReady({ api: gridApi } as GridReadyEvent);

      expect(gridApi.sizeColumnsToFit).toHaveBeenCalled();
      expect(columnManagerApiService.loadColumnConfig.calls.count()).toBe(callsBeforeGridReady);
    });

    it('should not request Column Manager config when there is no active session token', () => {
      const productService = TestBed.inject(ProductService);
      productService.token = '';
      columnManagerApiService.loadColumnConfig.calls.reset();

      const localFixture = TestBed.createComponent(ProductComponent);
      localFixture.detectChanges();

      expect(productService.logout).toHaveBeenCalled();
      expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/']);
      expect(columnManagerApiService.loadColumnConfig).not.toHaveBeenCalled();
    });
  });

  // ── Layout — common contract ───────────────────────────────────────────────

  describe('Layout — common contract', () => {
    it('should render the enovia-table-page section container', () => {
      const section = fixture.nativeElement.querySelector('section.enovia-table-page');

      expect(section).not.toBeNull();
    });

    it('should contain the enovia-table-page__grid container', () => {
      const grid = fixture.nativeElement.querySelector('.enovia-table-page__grid');

      expect(grid).not.toBeNull();
    });

    it('should contain the enovia-table-page__toolbar container', () => {
      const toolbar = fixture.nativeElement.querySelector('.enovia-table-page__toolbar');

      expect(toolbar).not.toBeNull();
    });

    it('should not have inline height on ag-grid-angular', () => {
      const gridEl: HTMLElement | null = fixture.nativeElement.querySelector('ag-grid-angular');

      expect(gridEl).not.toBeNull();
      expect(gridEl!.style.height).toBe('');
      expect(gridEl!.getAttribute('style')).not.toContain('1000px');
    });

    it('should consume responsive padding rules from the shared stylesheet', () => {
      expect(documentContainsCss('@media (max-width: 1899.98px)')).toBeTrue();
      expect(documentContainsCss('.enovia-data-grid .ag-cell')).toBeTrue();
      expect(documentContainsCss('.enovia-data-grid .ag-header-cell')).toBeTrue();
      expect(documentContainsCss('.enovia-data-grid .ag-header-group-cell')).toBeTrue();
      expect(documentContainsCss('padding-left: 8px')).toBeTrue();
      expect(documentContainsCss('padding-right: 8px')).toBeTrue();
    });

    it('should not render errorMsg container when errorMsg is empty', () => {
      component.errorMsg = '';
      fixture.detectChanges();

      const msg = fixture.nativeElement.querySelector('.enovia-table-page__message');

      expect(msg).toBeNull();
    });

    it('should not render errorMsg container when errorMsg contains only whitespace', () => {
      component.errorMsg = '   ';
      fixture.detectChanges();

      const msg = fixture.nativeElement.querySelector('.enovia-table-page__message');

      expect(msg).toBeNull();
    });

    it('should render errorMsg container when errorMsg is non-empty', () => {
      component.errorMsg = 'Please select Formulation Part!';
      fixture.detectChanges();

      const msg = fixture.nativeElement.querySelector('.enovia-table-page__message');
      const instructions = fixture.nativeElement.querySelector('.enovia-table-page__instructions');
      const toolbar = fixture.nativeElement.querySelector('.enovia-table-page__toolbar');

      expect(msg).not.toBeNull();
      expect(msg.textContent.trim()).toBe('Please select Formulation Part!');
      expect(msg.getAttribute('role')).toBe('alert');
      expect(msg.getAttribute('tabindex')).toBe('0');
      expect(msg.hasAttribute('aria-live')).toBeFalse();
      expect(instructions.nextElementSibling).toBe(msg);
      expect(msg.nextElementSibling).toBe(toolbar);
    });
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
    sizeColumnsToFit: jasmine.createSpy('sizeColumnsToFit'),
    applyColumnState: jasmine.createSpy('applyColumnState'),
  } as unknown as GridApi;
}
