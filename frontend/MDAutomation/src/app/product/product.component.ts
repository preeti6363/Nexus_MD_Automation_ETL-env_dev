import { Component, OnDestroy, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { ColDef, GridApi, GridReadyEvent } from 'ag-grid-community';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';
import {
  ColumnManagerColumn,
  ColumnManagerSaveResult,
  ColumnManagerApiService,
  ManagedColumnDef,
  buildColumnManagerDefaults,
  applyColumnManagerConfigToGrid,
  toAgGridColumnDefs,
} from '../column-manager';
import {
  ENOVIA_GRID_PAGE_SIZE,
  ENOVIA_GRID_PAGE_SIZE_OPTIONS,
  ENOVIA_GRID_TOOLTIP_SHOW_DELAY,
  ENOVIA_GRID_TOOLTIP_SHOW_MODE,
  ENOVIA_WRAPPED_TEXT_COLUMN_TYPE,
  EnoviaColumnTypes,
  createEnoviaColumnTypes,
  createEnoviaDefaultColDef,
} from '../shared/enovia-grid/enovia-grid.config';

@Component({
  selector: 'app-product',
  templateUrl: './product.component.html',
  styleUrls: [
    '../shared/styles/enovia-table-page-layout.css',
    './product.component.css',
  ],
})
export class ProductComponent implements OnInit, OnDestroy {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedProd: any = [];
  public data: any = [];
  errorMsg = '';

  private gridApi: GridApi | null = null;
  private readonly destroy$ = new Subject<void>();

  // ── Enovia Grid shared contract ────────────────────────────────────────────
  readonly defaultColDef: ColDef = createEnoviaDefaultColDef();
  readonly columnTypes: EnoviaColumnTypes = createEnoviaColumnTypes();
  readonly paginationPageSize = ENOVIA_GRID_PAGE_SIZE;
  readonly paginationPageSizeOptions = [...ENOVIA_GRID_PAGE_SIZE_OPTIONS];
  readonly tooltipShowMode = ENOVIA_GRID_TOOLTIP_SHOW_MODE;
  readonly tooltipShowDelay = ENOVIA_GRID_TOOLTIP_SHOW_DELAY;

  readonly columnManagerTableId = 'enovia.prod';
  readonly columnManagerTableLabel = 'Product table';

  // Base column definitions — source of truth for ag-Grid capabilities
  readonly baseColumnDefs: readonly ManagedColumnDef[] = [
    { field: 'U_REFERENCEKEY', sortable: true, filter: true, checkboxSelection: true, headerName: 'Part GCAS', resizable: true, suppressSizeToFit: false, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, minWidth: 150, tooltipValueGetter: () => null, columnManager: { canHide: false } },
    { field: 'SAMPLETYPEID', sortable: true, filter: true, headerName: 'Part Type', resizable: true, suppressSizeToFit: false, width: 210, minWidth: 100 },
    { field: 'PRODUCTCLASSIFICATION', sortable: true, filter: true, headerName: 'Part Classification', resizable: true, suppressSizeToFit: false, width: 250, minWidth: 100 },
    { field: 'PRODUCTDESC', sortable: true, filter: true, headerName: 'Part Description', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, width: 400, minWidth: 100 },
    { field: 'U_REVISIONNUMBER', sortable: true, filter: true, headerName: 'Part Revision', resizable: true, suppressSizeToFit: true, width: 100, minWidth: 50 },
    { field: 'U_ENOVIAPRODSTATUS', sortable: true, filter: true, headerName: 'ENOV Status', resizable: true, suppressSizeToFit: true, width: 120, minWidth: 50 }
  ];

  columnDefs: ColDef[] = toAgGridColumnDefs(this.baseColumnDefs);
  initialColumnDefs: ColDef[] = this.columnDefs;

  // Column Manager defaults — Part GCAS cannot be hidden, declared next to its ag-Grid definition.
  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  constructor(
    private productservice: ProductService,
    private router: Router,
    private AuditTrailService: AuditTrailService,
    @Inject(SESSION_STORAGE) private storage: StorageService,
    private columnManagerApiService: ColumnManagerApiService,
  ) {}

  ngOnInit() {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
      return;
    }
    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
    }
    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
      this.res = this.productservice.getProductFrame();
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-product_load', this.res.product_load);
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-product_api_call', this.res.product_api_call);
    }

    this.loadColumnManagerConfig();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
    this.gridApi = null;
  }

  onGridReady(params: GridReadyEvent) {
    this.gridApi = params.api;
    params.api.sizeColumnsToFit();
  }

  onColumnManagerConfigSaved(result: ColumnManagerSaveResult): void {
    this.applyColumnManagerConfig(result.columns);
  }

  private loadColumnManagerConfig(): void {
    this.columnManagerApiService
      .loadColumnConfig(this.columnManagerTableId, this.columnManagerColumns)
      .pipe(takeUntil(this.destroy$))
      .subscribe(config => this.applyColumnManagerConfig(config.columns));
  }

  private applyColumnManagerConfig(columns: readonly ColumnManagerColumn[]): void {
    const result = applyColumnManagerConfigToGrid(columns, this.baseColumnDefs, this.gridApi);
    this.columnDefs = result.columnDefs;

    // Keep Angular's initialization input stable once GridApi owns runtime updates.
    if (!this.gridApi) {
      this.initialColumnDefs = result.columnDefs;
    }
  }

  getSelectedRows() {
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    let finishedItem=0;
    let formulationItem=0;
    for(let i=0; i<selectedData.length; i++){
      if(selectedData[i].SAMPLETYPEID==='Finished'){
        finishedItem++;
      }
      if(selectedData[i].PRODUCTCLASSIFICATION==='Formulation Part'){
        formulationItem++;
      }
    }
    if((finishedItem==1 || finishedItem>1) && formulationItem<1){
      this.errorMsg = 'Please select Formulation Part with Finished Product Part Type!!!';
      return;
    }
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-test_method_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-master_frame_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-master_sme_review_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-method_match_selection');
    this.productservice.resetSelections();

    this.SelectedProd = selectedData;
    this.productservice.setProductSelect(this.SelectedProd);
    this.router.navigate(['home/enovia/prod-select/prod/master-frame']);
  }

  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select']);
  }
}
