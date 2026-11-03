import { Component, OnDestroy, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import {mastermethodmatch, mastermethodmatchseletion} from '../model/body';
import {ColDef, GridApi, GridReadyEvent} from 'ag-grid-community';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';
import {
  ColumnManagerApiService,
  ColumnManagerColumn,
  ColumnManagerSaveResult,
  ManagedColumnDef,
  applyColumnManagerConfigToGrid,
  buildColumnManagerDefaults,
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
  selector: 'app-master-method-match',
  templateUrl: './master-method-match.component.html',
  styleUrls: [
    '../shared/styles/enovia-table-page-layout.css',
    './master-method-match.component.css',
  ]
})
export class MasterMethodMatchComponent implements OnInit, OnDestroy {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errMsg: any = [];
  private gridApi: GridApi | null = null;
  private readonly destroy$ = new Subject<void>();

  readonly columnManagerTableId = 'enovia.master-method-match';
  readonly columnManagerTableLabel = 'Master Method table';
  readonly paginationPageSize = ENOVIA_GRID_PAGE_SIZE;
  readonly paginationPageSizeOptions = [...ENOVIA_GRID_PAGE_SIZE_OPTIONS];
  readonly tooltipShowMode = ENOVIA_GRID_TOOLTIP_SHOW_MODE;
  readonly tooltipShowDelay = ENOVIA_GRID_TOOLTIP_SHOW_DELAY;
  readonly defaultColDef: ColDef = createEnoviaDefaultColDef();
  readonly columnTypes = createEnoviaColumnTypes();

  constructor(
    private productservice: ProductService,
    private router: Router,
    @Inject(SESSION_STORAGE) private storage: StorageService,
    private AuditTrailService: AuditTrailService,
    private columnManagerApiService: ColumnManagerApiService,
  ) { }

  readonly baseColumnDefs: readonly ManagedColumnDef[] = [
    // { field: '', headerName: '', cellRenderer: this.checkseln.bind(this), checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'MASTER_GCAS', cellRenderer: this.checkseln.bind(this), tooltipValueGetter: () => null, sortable: true, filter: true,  headerName: 'Master GCAS', resizable: true, suppressSizeToFit: true, checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, minWidth:100, width: 130, columnManager: { system: true, systemOrder: 0 }},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'Master Rev', resizable: true, suppressSizeToFit: true, minWidth:70, width: 70},
    { field: 'source_label_s_field', sortable: true, checkboxSelection: false, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, headerCheckboxSelection: false, headerCheckboxSelectionFilteredOnly: false, minWidth:100, width: 200,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'incoming_method_id', sortable: true, filter: true,  headerName: 'ENOV Method ID', resizable: true, suppressSizeToFit: true, minWidth:100, width: 380},
    { field: 'incoming_reportable_parameter', sortable: true, filter: true,  headerName: 'ENOV Reportable Parameter', resizable: true, suppressSizeToFit: true, minWidth:100, width: 200},
    { field: 'enovia_tm_specifics', sortable: true, filter: true,  headerName: 'Enovia TM Specifies', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, minWidth:70, width: 200},
    { field: 'existing_method_id', sortable: true, filter: true,  headerName: 'NEXUS Method ID', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:100, width: 310,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'existing_reportable_parameter', sortable: true, filter: true,  headerName: 'NEXUS Reportable Parameter', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:200, width: 300,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'nexus_parameter_list_id', sortable: true, filter: true,  headerName: 'Nexus Parameter List ID', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:70, width: 200,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }}
  ];

  columnDefs: ColDef[] = toAgGridColumnDefs(this.baseColumnDefs);
  initialColumnDefs: ColDef[] = this.columnDefs;

  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
      return;
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.storage.get(this.productservice.username);
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.test_methods = this.productservice.getTMFrame();
    this.body.tm_frame_testmethod=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_testmethod');
    this.body.new_arr_masterframe=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_masterframe');
    this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
    this.body.product_api_call=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
    this.productservice.postMasterMatch(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match', this.res.master_match);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_match_keys', this.res.tm_match_keys);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_mastermatching', this.res.tm_frame_mastermatching);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_mastermatching', this.res.new_arr_mastermatching);

                },
                error => {

                  this.errMsg = error;

                  console.log(error,'antyhing');
                }        )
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
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    params.api.forEachLeafNode( (Node: any) => {
      Node.setSelected(Node.data.approve_match == 'Y');
    })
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
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    // set selected product data, saving it in the service
    this.SelectedTM = selectedNodes.map(node => node.data );
    this.productservice.setMasterMatch(this.SelectedTM);

    const selectionMap = new mastermethodmatchseletion();
    selectedNodes.forEach(obj => {
      const myMap = new mastermethodmatch();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.existing_method_id=obj.data.existing_method_id;
      myMap.existing_reportable_parameter=obj.data.existing_reportable_parameter;
      selectionMap.mastermethodmatch.push(myMap)
    });
    console.log(selectionMap)
    this.productservice.setMasterMethodMatchSelection(selectionMap)
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method']);
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRowsData=this.productservice.getMasterMethodMatchSelection()

    params.api.forEachLeafNode( (Node: any) => {
      if (selectedRowsData!=null && selectedRowsData.mastermethodmatch!=null && selectedRowsData.mastermethodmatch.length!=0){//(storedRowIds) {
        selectedRowsData.mastermethodmatch.forEach(item1 => { if(Node.id == item1.id) {
          Node.setDataValue('source_label_s_field',item1.sourceLabel)
          Node.setDataValue('existing_method_id',item1.existing_method_id)
          Node.setDataValue('existing_reportable_parameter',item1.existing_reportable_parameter)
          Node.setSelected(true);
        }
        })
      }
    })
  }
}
