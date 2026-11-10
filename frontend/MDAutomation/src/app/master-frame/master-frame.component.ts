import {Component, Inject, OnDestroy, OnInit, ViewChild} from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {ColDef, GridApi, GridReadyEvent} from 'ag-grid-community';
import { of, Subject } from 'rxjs';
import { catchError, map, switchMap, takeUntil, tap } from 'rxjs/operators';
import { MatchingErrorIndexes, masterMatchError } from '../model/body';
import { environment } from '../../environments/environment';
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
export class MasterFrameComponent implements OnInit, OnDestroy {
  panelOpenState: boolean = false;
  allExpandState = false;
  skipPanelOpenState = true;
  loading = false;
  skipSelectionError = '';
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  private gridApi: GridApi | null = null;
  private readonly destroy$ = new Subject<void>();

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
  initialColumnDefs: ColDef[] = this.columnDefs;

  readonly columnManagerColumns: readonly ColumnManagerColumn[] =
    buildColumnManagerDefaults(this.baseColumnDefs);

  get skipSelectionDetails(): any {
    return environment.enableEnoviaSkipToTransformation === true
      ? this.res?.skip_selection_details ?? null
      : null;
  }

  get canSkipToTransformation(): boolean {
    return environment.enableEnoviaSkipToTransformation === true && !!this.res?.skip_selection_flow;
  }

  private persistMasterFrameResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame', response.master_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame', response.tm_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_masterframe', response.new_arr_masterframe);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_new_arr', response.tm_new_arr);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-prod_frame_masterframe', response.prod_frame_masterframe);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-finished_product', response.finished_product);
  }

  private persistTestMethodResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-test-method', response.testMethods);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_testmethod', response.tm_frame_testmethod);
  }

  private persistMasterMatchResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match', response.master_match);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_match_keys', response.tm_match_keys);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_mastermatching', response.tm_frame_mastermatching);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_mastermatching', response.new_arr_mastermatching);
  }

  private persistMethodMatchResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_store', response.master_store);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-match_store', response.match_store);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match_ui', response.master_match_ui);
  }

  private persistMasterReviewResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_review', response.master_review);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_masterReview', response.tm_frame_masterReview);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-matches', response.matches);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_match_keys_ui', response.tm_match_keys_ui);
  }

  private persistSmeReviewResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-sme-review', response.review_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_tmrev', response.master_tmrev);
  }

  private persistModelAssignResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-model-assign', response.model_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_for_model_match', response.tm_frame_for_model_match);
  }

  private runSkipSelectionFlow(masterFrameResponse: any): void {
    const productLoad = this.body.product_load ?? this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
    const productApiCall = this.body.product_api_call ?? this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
    this.loading = true;
    this.skipSelectionError = '';
    this.productservice.setMasterFrame(masterFrameResponse.master_frame ?? []);
    this.productservice.postTestMethod({
      testMethods: [],
      master_frame: masterFrameResponse.master_frame ?? [],
      new_arr_masterframe: masterFrameResponse.new_arr_masterframe ?? [],
      product_load: productLoad,
      tm_frame: masterFrameResponse.tm_frame ?? [],
      tm_new_arr: masterFrameResponse.tm_new_arr ?? [],
      prod_frame_masterframe: masterFrameResponse.prod_frame_masterframe ?? [],
    }).pipe(
      map((testMethodResponse: any) => ({ masterFrameResponse, testMethodResponse })),
      tap(({ testMethodResponse }) => {
        this.persistTestMethodResponse(testMethodResponse);
        this.productservice.setTMFrame(testMethodResponse.testMethods ?? []);
      }),
      switchMap(({ masterFrameResponse, testMethodResponse }) => this.productservice.postMasterMatch({
        test_methods: testMethodResponse.testMethods ?? [],
        new_arr_masterframe: masterFrameResponse.new_arr_masterframe ?? [],
        tm_frame_testmethod: testMethodResponse.tm_frame_testmethod ?? [],
        product_load: productLoad,
        product_api_call: productApiCall,
      }).pipe(map((masterMatchResponse: any) => ({ masterMatchResponse })))),
      tap(({ masterMatchResponse }) => {
        this.persistMasterMatchResponse(masterMatchResponse);
        this.productservice.setMasterMatch(masterMatchResponse.master_match ?? []);
      }),
      switchMap(({ masterMatchResponse }) => this.productservice.postMethodMatch({
        match_store: masterMatchResponse.master_match ?? [],
        tm_frame: masterMatchResponse.tm_frame_mastermatching ?? [],
        master_match: masterMatchResponse.master_match ?? [],
        new_arr_mastermatching: masterMatchResponse.new_arr_mastermatching ?? [],
        tm_match_keys: masterMatchResponse.tm_match_keys ?? [],
      }).pipe(map((methodMatchResponse: any) => ({ masterMatchResponse, methodMatchResponse })))),
      tap(({ methodMatchResponse }) => {
        this.persistMethodMatchResponse(methodMatchResponse);
        this.productservice.setMMFrame(methodMatchResponse.match_store ?? []);
      }),
      switchMap(({ masterMatchResponse, methodMatchResponse }) => this.productservice.postMasterReview({
        match_store: methodMatchResponse.match_store ?? [],
        tm_frame_mastermatching: masterMatchResponse.tm_frame_mastermatching ?? [],
        tm_match_keys: masterMatchResponse.tm_match_keys ?? [],
        new_arr_mastermatching: masterMatchResponse.new_arr_mastermatching ?? [],
      }).pipe(map((masterReviewResponse: any) => ({ masterMatchResponse, masterReviewResponse })))),
      tap(({ masterReviewResponse }) => {
        this.persistMasterReviewResponse(masterReviewResponse);
        this.productservice.setMasterReview(masterReviewResponse.master_review ?? []);
      }),
      switchMap(({ masterMatchResponse, masterReviewResponse }) => this.productservice.postSMEReview({
        master_review: masterReviewResponse.master_review ?? [],
        tm_frame_masterReview: masterReviewResponse.tm_frame_masterReview ?? [],
      }).pipe(map((smeReviewResponse: any) => ({ masterMatchResponse, masterReviewResponse, smeReviewResponse })))),
      tap(({ smeReviewResponse }) => {
        this.persistSmeReviewResponse(smeReviewResponse);
        this.productservice.setReviewFrame(smeReviewResponse.review_frame ?? []);
      }),
      switchMap(({ masterMatchResponse, masterReviewResponse, smeReviewResponse }) => this.productservice.postMatchAssign({
        review_frame: smeReviewResponse.review_frame ?? [],
        new_arr_mastermatching: masterMatchResponse.new_arr_mastermatching ?? [],
        master_tmrev: smeReviewResponse.master_tmrev ?? [],
        tm_frame_masterReview: masterReviewResponse.tm_frame_masterReview ?? [],
      })),
      tap((modelAssignResponse: any) => {
        this.persistModelAssignResponse(modelAssignResponse);
        this.productservice.setMAFrame(modelAssignResponse.model_frame ?? []);
      }),
      catchError((error) => {
        console.error('Skip to Transformation failed', error);
        this.loading = false;
        if (error?.error?.MatchingErrorIndexes) {
          const response = new masterMatchError();
          error.error.MatchingErrorIndexes.forEach(value => {
            const errorRow = new MatchingErrorIndexes();
            errorRow.existing_method_id = value.existing_method_id;
            errorRow.existing_reportable_parameter = value.existing_reportable_parameter;
            response.MatchingErrorIndexes.push(errorRow);
          });
          this.productservice.setMasterMatchError(response);
          this.skipSelectionError = 'Skip to Transformation cannot continue because some Nexus Method ID and Reportable Parameter matches are unresolved. Opening Method Match for review.';
          this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
        } else {
          this.skipSelectionError = error?.error?.error ?? error?.error?.message ?? error?.message ?? 'The transformation setup could not be completed.';
        }
        return of(null);
      })
    ).subscribe((modelAssignResponse: any) => {
      if (!modelAssignResponse) {
        return;
      }

      this.loading = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load']);
    });
  }

  skipToBeginTransformation(): void {
    if (!this.skipSelectionDetails || !this.canSkipToTransformation || this.loading) {
      return;
    }

    const samplingPlanId = this.skipSelectionDetails.sampling_plan_id;
    this.loading = true;
    this.skipSelectionError = '';
    this.productservice.postSamplingPlanShortcutCheck({
      username: this.productservice.username,
      sampling_plan_id: samplingPlanId,
    }).subscribe({
      next: (response: any) => {
        this.loading = false;
        if (!response?.eligible) {
          this.res = {
            ...this.res,
            skip_selection_flow: false,
            skip_selection_details: response?.details ?? this.skipSelectionDetails,
          };
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username, this.res);
          this.skipSelectionError = 'The selected Sampling Plan is no longer eligible. Continue with the normal selection flow.';
          return;
        }

        this.AuditTrailService.storeOnLocalStorage(
          `${this.productservice.username}-sampling-plan-shortcut`,
          JSON.stringify({ sampling_plan_id: samplingPlanId }),
        );
        this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load']);
      },
      error: (error: any) => {
        this.loading = false;
        this.skipSelectionError = error?.error?.error ?? error?.error?.message ?? error?.message ?? 'Sampling Plan eligibility could not be revalidated.';
      },
    });
  }

  isMissingSpec(specId: string): boolean {
    return (this.skipSelectionDetails?.missing_spec_ids ?? []).includes(specId);
  }

  isUnlinkedSpec(specId: string): boolean {
    return (this.skipSelectionDetails?.unlinked_spec_ids ?? []).includes(specId);
  }

  getSpecStatusClass(specId: string): string {
    if ((this.skipSelectionDetails?.green_spec_ids ?? []).includes(specId)) {
      return 'skip-selection-panel__spec--existing';
    }

    if (this.isMissingSpec(specId)) {
      return 'skip-selection-panel__spec--missing';
    }

    if (this.isUnlinkedSpec(specId)) {
      return 'skip-selection-panel__spec--unlinked';
    }

    return 'skip-selection-panel__spec--unlinked';
  }

  getSpecStatusLabel(specId: string): string {
    if ((this.skipSelectionDetails?.green_spec_ids ?? []).includes(specId)) {
      return 'Green';
    }

    if (this.isMissingSpec(specId)) {
      return 'Do not exist';
    }

    if (this.isUnlinkedSpec(specId)) {
      return 'Not linked';
    }

    return 'Not eligible';
  }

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
      this.loading = true;
      this.productservice.postMasterFrame(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.persistMasterFrameResponse(this.res);
          this.loading = false;
        },
        error => {
          console.log(error);
          this.loading = false;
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
  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
    this.gridApi = null;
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
    this.productservice.setMasterFrame(this.SelectedTM);
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-sampling-plan-shortcut');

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
