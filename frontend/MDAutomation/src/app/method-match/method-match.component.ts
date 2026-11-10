import { Component, OnDestroy, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import {CellValueChangedEvent, ColDef, GridApi, GridReadyEvent} from 'ag-grid-community';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';
import { mastermethodmatch, mastermethodmatchseletion } from '../model/body';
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
  selector: 'app-method-match',
  templateUrl: './method-match.component.html',
  styleUrls: [
    '../shared/styles/enovia-table-page-layout.css',
    './method-match.component.css',
  ]
})
export class MethodMatchComponent implements OnInit, OnDestroy {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errMsg: any = [];
  errorDefault: any = [];
  components: any;
  savedErrResp : any = [];
  modifiedResp : any = [];
  private gridApi: GridApi | null = null;
  private readonly destroy$ = new Subject<void>();

  readonly columnManagerTableId = 'enovia.method-match';
  readonly columnManagerTableLabel = 'Method table';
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
  rowOptions = {
    // set background colour on every row, this is probably bad, should be using CSS classes
    "row-fail": (params)=>{return !params.data.isValid;},
    "row-pass": (params)=>{return params.data.isValid;}
  }
  readonly baseColumnDefs: readonly ManagedColumnDef[] = [
    { field: 'approve_match', sortable: true, filter: true, headerName: '', resizable: true, suppressSizeToFit: true, tooltipValueGetter: () => null, cellRenderer: this.checkseln.bind(this), checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, maxWidth: 50, columnManager: { system: true, systemOrder: 0 }},
    { field: 'source_label_s_field',sortable: true, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, headerCheckboxSelection: false, headerCheckboxSelectionFilteredOnly: false, maxWidth: 180,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'part_gcas', sortable: true, filter: true, headerName: 'Part GCAS', suppressSizeToFit: true, resizable: true, minWidth:100,width:100},
    { field: 'part_type', sortable: true, filter: true,  headerName: 'Part Type', resizable: true, suppressSizeToFit: true, minWidth:100,width:120},
    { field: 'part_description', sortable: true, filter: true,  headerName: 'Part Description', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, minWidth:100,width:300},
    { field: 'incoming_method_id', sortable: true, filter: true,  headerName: 'ENOV Method ID', resizable: true, type: ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, minWidth:100,width:300},
    { field: 'incoming_reportable_parameter', sortable: true, filter: true,  headerName: 'ENOV Reportable Parameter', resizable: true, suppressSizeToFit: true, minWidth:100,width: 230},
    { field: 'enovia_tm_specifics', sortable: true, filter: true,  headerName: 'Enovia TM Specifies', resizable: true, suppressSizeToFit: true, minWidth:70, width: 200},
    { field: 'existing_method_id', sortable: true, filter: true,  headerName: 'NEXUS Method ID', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:100,width: 320,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'existing_reportable_parameter', sortable: true, filter: true,  headerName: 'NEXUS Reportable Parameter', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:100,width: 250,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'nexus_parameter_list_id', sortable: true, filter: true,  headerName: 'Nexus Parameter List ID', resizable: true, suppressSizeToFit: true, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter, minWidth:70, width: 200,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'method_gcas', sortable: true, filter: true,  headerName: 'Method GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_GCAS', sortable: true, filter: true,  headerName: 'Master GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'Master Rev', resizable: true, suppressSizeToFit: true, minWidth:100,width: 160}
      ];

  columnDefs: ColDef[] = toAgGridColumnDefs(this.baseColumnDefs);
  initialColumnDefs: ColDef[] = this.columnDefs;

  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  get hasErrorDefaultMessage(): boolean {
    if (Array.isArray(this.errorDefault)) {
      return this.errorDefault.some(value => String(value ?? '').trim() !== '');
    }

    if (this.errorDefault == null) {
      return false;
    }

    return String(this.errorDefault).trim() !== '';
  }

  ngOnInit(): void {
    this.savedErrResp=this.productservice.getMasterMatchError();
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
      return;
    }
    else if((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.productservice.getMMFrame();
      let orgResp  : any = this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-match_store');

      let selectedRowsData=this.productservice.getMethodMatchSelection()
      if (selectedRowsData && selectedRowsData.mastermethodmatch!=null && selectedRowsData.mastermethodmatch.length!=0) {
        orgResp.forEach((Node: any) => {
          selectedRowsData.mastermethodmatch.forEach(item1 => {
            if (Node.JoinIndex==item1.JoinIndex &&
            Node.MASTER_GCAS==item1.MASTER_GCAS &&
            Node.MASTER_VERSION==item1.MASTER_VERSION &&
            Node.approve_match==item1.approve_match &&
            Node.dataload_id==item1.dataload_id &&
            Node.enovia_tm_specifics==item1.enovia_tm_specifics &&
            Node.incoming_method_id==item1.incoming_method_id &&
            Node.incoming_reportable_parameter==item1.incoming_reportable_parameter &&
            Node.index1==item1.index1 &&
            Node.method_gcas==item1.method_gcas &&
            Node.nexus_parameter_list_id==item1.nexus_parameter_list_id &&
            Node.part_description==item1.part_description &&
            Node.part_gcas==item1.part_gcas &&
            Node.part_type==item1.part_type &&
            Node.temp_key==item1.temp_key &&
            Node.tm_gcas==item1.tm_gcas) {
              Node.source_label_s_field=item1.sourceLabel;
              Node.existing_method_id = item1.existing_method_id
              Node.existing_reportable_parameter=item1.existing_reportable_parameter
            }
          })
        })
      }

      this.modifiedResp=this.getModifiedData(orgResp)
    }
    else if((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.match_store = this.productservice.getMasterMatch();
    this.body.tm_frame=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame');
    this.body.master_match=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-master_match');
    this.body.tm_match_keys=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_match_keys');
    this.body.new_arr_mastermatching=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_mastermatching');

    this.productservice.postMethodMatch(this.body)
      .subscribe(
        data => {
          this.res = data;
          if (this.res['matchError']){
            this.errorDefault = this.res['matchError'];

            this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);

          }
          else {
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_store', this.res.master_store);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-match_store', this.res.match_store);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match_ui', this.res.master_match_ui);
            this.modifiedResp=this.getModifiedData(this.res.match_store);
          }

                },
                error => {

                  this.errMsg = error;
                }        )
              }

    this.loadColumnManagerConfig();
  }
  getModifiedData(resp:any):any{
    let response : any = [];
    for (var _i = 0, products_1 = resp; _i < products_1.length; _i++) {
      products_1[_i]['isValid']=true
      if(this.savedErrResp !=undefined && this.savedErrResp.MatchingErrorIndexes!=undefined && this.savedErrResp.MatchingErrorIndexes.length!=0) {
        for (var _j = 0, errArr = this.savedErrResp.MatchingErrorIndexes; _j < errArr.length; _j++) {
          if (errArr[_j].existing_method_id === products_1[_i].existing_method_id &&
            errArr[_j].existing_reportable_parameter === products_1[_i].existing_reportable_parameter) {
            products_1[_i]['isValid'] = false;
            response[_i] = products_1[_i]
            break;
          }
        }
      }
      response[_i]=products_1[_i];
    }
    return response;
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
    if(this.storage.get(this.productservice.username+'-method_match_selection')==null){
      params.api.forEachLeafNode((Node: any) => {
        Node.setSelected(Node.data.approve_match == 'Y');
      })
    }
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
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRowsData=this.productservice.getMethodMatchSelection()

    if (selectedRowsData && selectedRowsData.mastermethodmatch!=null && selectedRowsData.mastermethodmatch.length!=0) {
      params.api.forEachLeafNode((Node: any) => {
        selectedRowsData.mastermethodmatch.forEach(item1 => {
          if (Node.id == item1.id) {
            Node.setDataValue('source_label_s_field', item1.sourceLabel)
            Node.setDataValue('existing_method_id', item1.existing_method_id)
            Node.setDataValue('existing_reportable_parameter', item1.existing_reportable_parameter)
            Node.setSelected(true);
          }
        })
      })
    }
  }
  updateSelection(){
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    // set selected product data, saving it in the service
    this.SelectedTM = selectedNodes.map(node => node.data );
    this.productservice.setMMFrame(this.SelectedTM);

    const selectionMap = new mastermethodmatchseletion();
    selectedNodes.forEach(obj => {
      const myMap = new mastermethodmatch();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.existing_method_id=obj.data.existing_method_id;
      myMap.existing_reportable_parameter=obj.data.existing_reportable_parameter;
      myMap.JoinIndex=obj.data.JoinIndex;
      myMap.MASTER_GCAS=obj.data.MASTER_GCAS;
      myMap.MASTER_VERSION=obj.data.MASTER_VERSION;
      myMap.approve_match=obj.data.approve_match;
      myMap.dataload_id=obj.data.dataload_id;
      myMap.enovia_tm_specifics=obj.data.enovia_tm_specifics;
      myMap.incoming_method_id=obj.data.incoming_method_id;
      myMap.incoming_reportable_parameter=obj.data.incoming_reportable_parameter;
      myMap.index1=obj.data.index1;
      myMap.method_gcas=obj.data.method_gcas;
      myMap.nexus_parameter_list_id=obj.data.nexus_parameter_list_id;
      myMap.part_description=obj.data.part_description;
      myMap.part_gcas=obj.data.part_gcas;
      myMap.part_type=obj.data.part_type;
      myMap.temp_key=obj.data.temp_key;
      myMap.tm_gcas=obj.data.tm_gcas;
      selectionMap.mastermethodmatch.push(myMap)
    });
    this.productservice.setMethodMatchSelection(selectionMap)
  }
  getSelectedRows() {
    this.updateSelection();

    //const selectedRowIds = selectedNodes.map(node => node.id);
    //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-method_match_selection', JSON.stringify(selectedRowIds));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match']);
  }
  onRowSelected(_event) {
    this.updateSelection();
  }
  onCellValueChanged(_event: CellValueChangedEvent) {
    // You can now access event.data, event.newValue, event.oldValue, etc.
    // Call your desired method here, e.g., update a backend service
    this.updateSelection();
  }
}
