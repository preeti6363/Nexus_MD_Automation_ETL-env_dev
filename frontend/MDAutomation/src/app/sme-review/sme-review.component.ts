import { Component, OnDestroy, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {ColDef, GridApi, GridReadyEvent} from 'ag-grid-community';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';
import {smereview, smereviewseletion} from '../model/body';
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
  createEnoviaColumnTypes,
  createEnoviaDefaultColDef,
} from '../shared/enovia-grid/enovia-grid.config';

@Component({
  selector: 'app-sme-review',
  templateUrl: './sme-review.component.html',
  styleUrls: [
    '../shared/styles/enovia-table-page-layout.css',
    './sme-review.component.css',
  ]
})
export class SmeReviewComponent implements OnInit, OnDestroy {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedRev: any = [];
  errMsg: any = '';
  private gridApi: GridApi | null = null;
  private readonly destroy$ = new Subject<void>();

  readonly columnManagerTableId = 'enovia.sme-review';
  readonly columnManagerTableLabel = 'SME Review';
  readonly paginationPageSize = ENOVIA_GRID_PAGE_SIZE;
  readonly paginationPageSizeOptions = [...ENOVIA_GRID_PAGE_SIZE_OPTIONS];
  readonly tooltipShowMode = ENOVIA_GRID_TOOLTIP_SHOW_MODE;
  readonly tooltipShowDelay = ENOVIA_GRID_TOOLTIP_SHOW_DELAY;
  readonly defaultColDef: ColDef = createEnoviaDefaultColDef();
  readonly columnTypes = createEnoviaColumnTypes();

  constructor(
    private productservice: ProductService,
    private router: Router,
    private AuditTrailService: AuditTrailService,
    @Inject(SESSION_STORAGE) private storage: StorageService,
    private columnManagerApiService: ColumnManagerApiService,
  ) { }
  readonly baseColumnDefs: readonly ManagedColumnDef[] = [
    { field: '__selection', headerName: '', checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, cellRenderer: this.checkseln.bind(this), tooltipValueGetter: () => null, columnManager: { system: true, systemOrder: 0 }},
    { field: 'JoinKey', sortable: true, filter: true,  headerName: 'Part GCAS', resizable: true, suppressSizeToFit: false},
    { field: 'PART_TYPE', sortable: true, filter: true,  headerName: 'Part Type', resizable: true, suppressSizeToFit: false},
    { field: 'source_label_s_field', sortable: true, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: false, editable: true, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'TestMethodID', editable: true , sortable: true, filter: true,  headerName: 'Test Method ID', resizable: true, suppressSizeToFit: false, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'TestMethodDesc', editable: true ,sortable: true, filter: true,  headerName: 'Test Method Desc', resizable: true, suppressSizeToFit: false, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'Parameter_Consumable_Instrument', editable: true ,sortable: true, filter: true,  headerName: 'Parameter ID', resizable: true, suppressSizeToFit: false, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'RefKey', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Number', resizable: true, suppressSizeToFit: false, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'Refsys', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Source', resizable: true, suppressSizeToFit: false, tooltipValueGetter: this.defaultColDef.tooltipValueGetter,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
   ];

  columnDefs: ColDef[] = toAgGridColumnDefs(this.baseColumnDefs);
  initialColumnDefs: ColDef[] = this.columnDefs;

  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
      return;
    }
    else if ((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
    }
    else if((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.tm_frame_masterReview=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_masterReview');
    this.body.master_review=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-master_review');
    this.productservice.postSMEReview(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-sme-review', this.res.review_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_tmrev', this.res.master_tmrev);
          if (this.res['MethodMatchError']){
            this.errMsg = this.res['MethodMatchError'];
            // this.router.navigate(['home/prod-select']);
          }
          },
          error => {
          this.errMsg = `Error: ${error.error.message}`;
        }
      )
    }

    this.loadColumnManagerConfig();
  }

  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    params.api.forEachLeafNode( (Node: any) => {
      Node.setSelected(Node.data.approve_match == 'Y');
    })
    let selectedRowsData=this.productservice.getSmeReviewSelection()
    params.api.forEachLeafNode( (Node: any) => {
      if (selectedRowsData!=null && selectedRowsData.smereview!=null && selectedRowsData.smereview.length!=0) {
        selectedRowsData.smereview.forEach(item1 => { if(Node.id == item1.id) {
          Node.setDataValue('source_label_s_field',item1.sourceLabel)
          Node.setDataValue('TestMethodID',item1.testMethodID)
          Node.setDataValue('TestMethodDesc',item1.testMethodDesc)
          Node.setDataValue('Parameter_Consumable_Instrument',item1.parameterConsumableInstrument)
          Node.setDataValue('RefKey',item1.refKey)
          Node.setDataValue('Refsys',item1.refsys)
          Node.setSelected(true);
        }
        })
      }
    })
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
    // const selectedData = selectedNodes;
    // set selected product data, saving it in the service
    this.SelectedRev = selectedNodes.map(node => node.data );
    this.productservice.setReviewFrame(this.SelectedRev);
    const selectionMap = new smereviewseletion();
    selectedNodes.forEach(obj => {
      const myMap = new smereview();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.testMethodID=obj.data.TestMethodID;
      myMap.testMethodDesc=obj.data.TestMethodDesc;
      myMap.parameterConsumableInstrument=obj.data.Parameter_Consumable_Instrument;
      myMap.refKey=obj.data.RefKey;
      myMap.refsys=obj.data.Refsys;
      selectionMap.smereview.push(myMap)
    });
    this.productservice.setSmeReviewSelection(selectionMap)

    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
  }

}
