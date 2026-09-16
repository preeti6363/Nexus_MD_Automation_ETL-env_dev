import {Component, Inject, OnInit, ViewChild} from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {ColDef, GridApi, GridReadyEvent} from 'ag-grid-community';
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
  createEnoviaColumnTypes,
  createEnoviaDefaultColDef,
} from '../shared/enovia-grid/enovia-grid.config';

@Component({
  selector: 'app-master-frame',
  templateUrl: './master-frame.component.html',
  styleUrls: [
    '../shared/styles/enovia-table-page-layout.css',
    './master-frame.component.css',
  ]
})
export class MasterFrameComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  private gridApi: GridApi | null = null;

  readonly columnManagerTableId = 'enovia.master-frame';
  readonly columnManagerTableLabel = 'Master Frame table';
  readonly paginationPageSize = ENOVIA_GRID_PAGE_SIZE;
  readonly paginationPageSizeOptions = [...ENOVIA_GRID_PAGE_SIZE_OPTIONS];
  readonly tooltipShowMode = ENOVIA_GRID_TOOLTIP_SHOW_MODE;
  readonly tooltipShowDelay = ENOVIA_GRID_TOOLTIP_SHOW_DELAY;
  readonly defaultColDef: ColDef = createEnoviaDefaultColDef();
  readonly columnTypes = createEnoviaColumnTypes();

  constructor(
    public productservice: ProductService,
    private router: Router,
    private AuditTrailService: AuditTrailService,
    @Inject(SESSION_STORAGE) private storage: StorageService,
    private columnManagerApiService: ColumnManagerApiService,
  ) { }
   // Column properties for Ag-Grid
   readonly baseColumnDefs: readonly ManagedColumnDef[] =  [
     //{ field: '',  checkboxSelection: true, headerName: '', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
     { field: 'MASTER_GCAS', cellRenderer: this.checkseln.bind(this), tooltipValueGetter: () => null, sortable: true, filter: true, checkboxSelection: true, headerName: 'ENOV Master GCAS',  resizable: true, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, columnManager: { system: true, systemOrder: 0 }},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'ENOV Master Rev', resizable: true, suppressSizeToFit: true,  width:120,minWidth:80},
    { field: 'S_NO',sortable: true, filter: true,  headerName: 'ENOV Spec No', resizable: true, suppressSizeToFit: true, width:120,minWidth:80},
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Generated Test ID', resizable: true, suppressSizeToFit: true, minWidth:315},
    { field: 'S_CHARACTERISTIC', sortable: true, filter: true,  headerName: 'ENOV Characteristic',  resizable: true, suppressSizeToFit: true, width:150,minWidth:100},
    { field: 'S_CHARACTERISTIC_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV Char Spec', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'S_APPLICATION', sortable: true, filter: true,  headerName: 'ENOV Application', resizable: true, suppressSizeToFit: true, width:100, minWidth:80},
    { field: 'S_TEST_METHOD_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV TM Specifics', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, width: 400, minWidth: 200 },
    { field: 'S_TEST_GROUP', sortable: true, filter: true,  headerName: 'ENOV Test Group', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'PLANT_TESTING_LEVEL', sortable: true, filter: true,  headerName: 'ENOV Plnt Tsting', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'REPORT_TYPE', sortable: true, filter: true,  headerName: 'ENOV Rep Type', resizable: true, suppressSizeToFit: true, width:120,minWidth:110},
    { field: 'RELEASE_CRITERIA', sortable: true, filter: true,  headerName: 'ENOV Rel Criteria', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, width: 400, minWidth: 200 },
    { field: 'ACTION_REQUIRED', sortable: true, filter: true,  headerName: 'ENOV Action Req', resizable: true, suppressSizeToFit: true, width:120,minWidth:110},
    { field: 'CRITICALITY_FACTOR', sortable: true, filter: true,  headerName: 'ENOV Criticality Factor', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    // { field: 'BAP_SAP_DESCRIPTION', sortable: true, filter: true,  headerName: 'ENOV Prod Description', resizable: true, suppressSizeToFit: true},
    // { field: 'tm_gcas', sortable: true, filter: true,  headerName: 'FP GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'RefKey', sortable: true, filter: true,  headerName: 'TM Ref Key', resizable: true, suppressSizeToFit: true,  width:130}
  ];

  columnDefs: ColDef[] = toAgGridColumnDefs(this.baseColumnDefs);

  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
      return;
    }

    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      console.log(this.storage.get(this.productservice.username))
      this.res = this.storage.get(this.productservice.username);
      // this.productservice.postTestMethod(this.res)
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.storage.get(this.productservice.username);
    }
    else
    {
      // Retrieve test method data from backend through product service
      this.body.masterFrame = this.productservice.getProductSelect()
      //this.body.new_arr=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr');
      this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
      this.body.product_api_call=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
      this.productservice.postMasterFrame(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame', this.res.master_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame', this.res.tm_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_masterframe', this.res.new_arr_masterframe);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_new_arr', this.res.tm_new_arr);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-prod_frame_masterframe', this.res.prod_frame_masterframe);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-finished_product', this.res.finished_product);
        },
      )
    }

    this.loadColumnManagerConfig();
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRows
    let storedRowIds
    if(this.storage.get(this.productservice.username+'-master_frame_selection')) {
      storedRowIds = this.storage.get(this.productservice.username+'-master_frame_selection')
      selectedRows = JSON.parse(storedRowIds);
    }
    params.api.forEachLeafNode( (Node: any) => {
      if (storedRowIds) {
        selectedRows.forEach(item => {
          // Perform operations on each item
          if(Node.id === item) {
            Node.setSelected(true);
          }
        });
      }
    })
  }
  onGridReady(params: GridReadyEvent) {
    this.gridApi = params.api;
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit()
  }

  onColumnManagerConfigSaved(result: ColumnManagerSaveResult): void {
    this.applyColumnManagerConfig(result.columns);
  }

  private loadColumnManagerConfig(): void {
    this.columnManagerApiService
      .loadColumnConfig(this.columnManagerTableId, this.columnManagerColumns)
      .subscribe(config => this.applyColumnManagerConfig(config.columns));
  }

  private applyColumnManagerConfig(columns: readonly ColumnManagerColumn[]): void {
    const result = applyColumnManagerConfigToGrid(columns, this.baseColumnDefs, this.gridApi);
    this.columnDefs = result.columnDefs;
  }
  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    // set selected product data, saving it in the service
    this.SelectedTM = selectedNodes.map(node => node.data );
    this.productservice.setMasterFrame(this.SelectedTM);

    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame_selection', JSON.stringify(selectedRowIds));
    //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame_selection', JSON.stringify(this.agGrid.api.getSelectedRows()));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod']);
  }
}
