import {Component, OnInit, Inject, ViewEncapsulation} from '@angular/core';
import { FormGroup, FormBuilder, Validators, FormArray } from '@angular/forms';
import { ProductService } from '../services/product.service';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import { FileImportConfig } from '../shared/fpc-value-selector';
import { of } from 'rxjs';
import { catchError, map, switchMap, tap } from 'rxjs/operators';

@Component({
  selector: 'app-product-select',
  templateUrl: './product-select.component.html',
  styleUrls: ['./product-select.component.css'],
  encapsulation: ViewEncapsulation.None
})
export class ProductSelectComponent implements OnInit {
  public ProductDetails: FormGroup;
  res: any = [];
  retailRespList: any =[];
  products: any = [];
  sampleObj: any;
  errorMsg = '';
  errorDefault = '';
  typeApproval: any = false;
  samplingPlanId: any = '';
  loading = false;
  isEnabled = false;
  isDisabled = false;
  autoBatchApproval: any = false;
  curTstMethodVersion: any = false;

  // Configuration for file import component
  fileImportConfig: FileImportConfig = {
    defaultColumnName: 'Finished Product Name',
    maxFileSize: 5 * 1024 * 1024, // 5MB
    maxItemCount: 100,
    itemValidatorPattern: /^\d{8}$/,
    acceptedFormats: ['.txt', '.csv', '.xlsx', '.xls']
  };

  selected:any;
  selectedTemplate:any;
  selectedSourceLabel:any;
  typeOfWorks = [
    { catalogname: '', value:'Select'},
    { catalogname: 'GxP', value:'GxP'},
    { catalogname: 'GxP with Auto Approval', value:'GxP with Auto Approval'},
    { catalogname: 'Non-GxP', value:'Non-GxP'},
    { catalogname: 'Non-GxP with Approval', value:'Non-GxP with Approval'}
  ];
  templates = [
    { catalogname: 'Select', value:''}
  ];
  SourceLabel = [
    { catalogname: '', value:'Select'},
    { catalogname: 'Retain', value:'Retain'}
  ];

  constructor(
    private router: Router,
    private productservice: ProductService,
    private formBuilder: FormBuilder,
    @Inject(SESSION_STORAGE) private storage: StorageService,
    private AuditTrailService: AuditTrailService
  ) {
    this.ProductDetails = this.formBuilder.group({
      SiteCode: [{value: '', disabled: false}, Validators.required],
      GCAS: [{value: '', disabled: false}, Validators.required],
      FpGCAS: this.formBuilder.array([]),
      CRExist: [{value: '', disabled: false}, Validators.required],
      CRCreate: [{value: '', disabled: false}, Validators.required],
      typeApprove: this.typeApproval,
      username: '',
      SamplingPlanId: [{value: '', disabled: false}],
      SourceLabel: this.SourceLabel,
      autoBatchApproval: this.autoBatchApproval,
      curTstMethodVersion: this.curTstMethodVersion,
      //control: !this.control,
      typeOfWorks: this.typeOfWorks,
      templates: this.templates
    });
  }
  disableButton() {
  console.log(this.ProductDetails.controls['CRCreate'].value);
  console.log(this.ProductDetails.controls['CRExist'].value);
    if(this.ProductDetails.controls['CRCreate'].value) {
      console.log('CRExist disable');
      this.ProductDetails.controls['CRExist'].disable();
      this.isDisabled = true;
      this.ProductDetails.controls['CRExist'].reset()
    } else {
      console.log('CRExist enable');
      this.ProductDetails.controls['CRExist'].enable();
      this.isDisabled = false;
    }

    if(this.ProductDetails.controls['CRExist'].value) {
      console.log('CRCreate disable');
      this.ProductDetails.controls['CRCreate'].disable();
      this.isDisabled = true;
      this.ProductDetails.controls['CRCreate'].reset()
    } else {
      console.log('CRCreate enable');
      this.ProductDetails.controls['CRCreate'].enable();
      this.isDisabled = false;
    }
  }
  FpGCAS (): FormArray {
    return this.ProductDetails.get("FpGCAS") as FormArray
  }
  newFpGCAS(): FormGroup {
    return this.formBuilder.group({
      FpGCAS: ''

    })
  }
  addFpGCAS() {
    this.FpGCAS().push(this.newFpGCAS());
  }

  removeFpGCAS(i:number) {
    this.FpGCAS().removeAt(i);
  }

  clearAllFpGCAS() {
    while (this.FpGCAS().length > 0) {
      this.FpGCAS().removeAt(0);
    }
  }

  // Get all existing product codes from the form array
  private getExistingProductCodes(): Set<string> {
    const existingCodes = new Set<string>();
    const fpGCASArray = this.FpGCAS();

    for (let i = 0; i < fpGCASArray.length; i++) {
      const control = fpGCASArray.at(i);
      const value = control.get('FpGCAS')?.value;
      if (value && value.trim().length > 0) {
        existingCodes.add(value.trim());
      }
    }

    return existingCodes;
  }

  // Event handlers for fpc-value-selector component
  onValuesImported(values: string[]): void {
    const existingCodes = this.getExistingProductCodes();
    const newValues: string[] = [];
    const duplicates: string[] = [];

    // Filter out duplicates
    values.forEach(value => {
      const trimmedValue = value.trim();
      if (existingCodes.has(trimmedValue)) {
        duplicates.push(trimmedValue);
      } else {
        newValues.push(trimmedValue);
        existingCodes.add(trimmedValue); // Add to set to prevent duplicates within imported batch
      }
    });

    newValues.forEach(value => {
      const newGroup = this.formBuilder.group({
        FpGCAS: value
      });
      this.FpGCAS().push(newGroup);
    });

    if (duplicates.length > 0) {
      console.log(`Skipped ${duplicates.length} duplicate(s):`, duplicates);
    }

    if (newValues.length > 0) {
      console.log(`Added ${newValues.length} new product(s)`);
    }
  }

  onImportError(error: string): void {
    console.error('Import error:', error);
  }

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    this.selectedSourceLabel = this.SourceLabel[0].catalogname;
    this.selectedTemplate = this.SourceLabel[0].catalogname;
    this.selected = this.typeOfWorks[0].catalogname;

    this.productservice.getretainresponseapi()
        .subscribe(
          data => {
            this.res = data;
              if (this.res['sample_template']){
                console.log('getting response');
                this.retailRespList=this.res['sample_template']

                for (var i in this.retailRespList) {
                  this.sampleObj={};
                  this.sampleObj.catalogname=this.retailRespList[i]['S_SAMPLEID'];
                  this.sampleObj.value=this.retailRespList[i]['S_SAMPLEID'];
                  this.templates.push(this.sampleObj);
                }
              } else {
                console.log('!sample_template');
              }
            });
  }
  toggleLoad(event: { target: { checked: any; }; }) {
    // variable passed into view variable (load_boolean)
    this.typeApproval = !this.typeApproval;
  }
  toggle(){
    this.ProductDetails.controls['CRExist'].enable();
    this.ProductDetails.controls['CRCreate'].enable();
  }
  clearVal(){
    if(this.ProductDetails.controls['CRExist'].value){
      console.log('disable create');
      this.ProductDetails.controls['CRCreate'].disable();
    }
    if(this.ProductDetails.controls['CRCreate'].value){
      console.log('disable exist');
      this.ProductDetails.controls['CRExist'].disable();
    }
  }
  removeSpace(){
    this.samplingPlanId = this.samplingPlanId.split(' ').join('')
  }

  private persistProductResponse(products: any): void {
    this.productservice.setProductFrame(products);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, products);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-product_load', products.product_load);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-product_api_call', products.product_api_call);
  }

  private persistMasterFrameResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_frame', response.master_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_frame', response.tm_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-new_arr_masterframe', response.new_arr_masterframe);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_new_arr', response.tm_new_arr);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-prod_frame_masterframe', response.prod_frame_masterframe);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-finished_product', response.finished_product);
  }

  private persistTestMethodResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-test-method', response.testMethods);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_frame_testmethod', response.tm_frame_testmethod);
  }

  private persistMasterMatchResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_match', response.master_match);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_match_keys', response.tm_match_keys);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_frame_mastermatching', response.tm_frame_mastermatching);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-new_arr_mastermatching', response.new_arr_mastermatching);
  }

  private persistMethodMatchResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_store', response.master_store);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-match_store', response.match_store);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_match_ui', response.master_match_ui);
  }

  private persistMasterReviewResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_review', response.master_review);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_frame_masterReview', response.tm_frame_masterReview);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-matches', response.matches);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_match_keys_ui', response.tm_match_keys_ui);
  }

  private persistSmeReviewResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-sme-review', response.review_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-master_tmrev', response.master_tmrev);
  }

  private persistModelAssignResponse(response: any): void {
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username, response);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-model-assign', response.model_frame);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username + '-tm_frame_for_model_match', response.tm_frame_for_model_match);
  }

  private runSkipSelectionFlow(products: any): void {
    const selectedProducts = products?.products ?? [];

    this.persistProductResponse(products);
    this.productservice.resetSelections();
    this.productservice.setProductSelect(selectedProducts);

    if (!selectedProducts.length) {
      this.loading = false;
      this.router.navigate(['home/enovia/prod-select/prod']);
      return;
    }

    const productLoad = products.product_load;
    const productApiCall = products.product_api_call;

    this.productservice.postMasterFrame({
      masterFrame: selectedProducts,
      product_load: productLoad,
      product_api_call: productApiCall,
    }).pipe(
      tap((masterFrameResponse: any) => {
        this.persistMasterFrameResponse(masterFrameResponse);
        this.productservice.setMasterFrame(masterFrameResponse.master_frame ?? []);
      }),
      switchMap((masterFrameResponse: any) => this.productservice.postTestMethod({
        testMethods: [],
        master_frame: masterFrameResponse.master_frame ?? [],
        new_arr_masterframe: masterFrameResponse.new_arr_masterframe ?? [],
        product_load: productLoad,
        tm_frame: masterFrameResponse.tm_frame ?? [],
        tm_new_arr: masterFrameResponse.tm_new_arr ?? [],
        prod_frame_masterframe: masterFrameResponse.prod_frame_masterframe ?? [],
      }).pipe(map((testMethodResponse: any) => ({ masterFrameResponse, testMethodResponse })))),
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
        console.log(error);
        this.loading = false;
        this.productservice.setProductFrame(products);
        this.router.navigate(['home/enovia/prod-select/prod']);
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

  onSubmit() {
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-data_load');
    this.errorDefault = '';
    this.ProductDetails.controls['typeApprove'].setValue(this.typeApproval);
    this.ProductDetails.controls['username'].setValue(this.productservice.username);
    this.toggle();
    this.res = this.ProductDetails.value;
    this.ProductDetails.disable();
    this.loading = true;
    this.productservice.res=this.res;
    this.productservice.postProd(this.res)
      .subscribe(
        data => {
          this.products = data;
          this.disableButton();
          if (this.products == null){
            this.errorDefault = 'All Data already exists in the target system';
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            this.router.navigate(['home/enovia/prod-select']);

          }
          else if (this.products['productsError']){
            this.errorDefault = this.products['productsError'];
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            this.router.navigate(['home/enovia/prod-select']);

          }
          else if(this.products['crError']){
            this.errorDefault = this.products['crError'];
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            this.router.navigate(['/home/enovia/prod-select']);
          }
          else if(this.products['crError_1']){
            this.errorDefault = this.products['crError_1'];
            this.loading = false;
            this.ProductDetails.enable();
            this.router.navigate(['/home/enovia/prod-select']);
          }
          else if(this.products['permissionError']){
            this.errorDefault = this.products['permissionError'];
            this.loading = false;
            this.ProductDetails.enable();
            this.router.navigate(['/home/enovia/prod-select']);
          }
          else {
            this.storage.remove(this.productservice.username)
            if (this.products['skip_selection_flow']) {
              this.runSkipSelectionFlow(this.products);
              return;
            }

            this.loading = false;
            this.productservice.setProductFrame(this.products);
            this.router.navigate(['home/enovia/prod-select/prod']);
          }},
        error => {
          console.log(error);

          if (error.error instanceof ErrorEvent) {
            this.errorMsg = `Error: ${error.error.message}`;
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            console.log(this.errorMsg);
          } else {
            this.errorMsg = `Error: ${error.message}`;
            this.errorDefault = 'Finished Product not found for this site';
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            console.log(this.errorMsg);
          }});
  }
  returnWelcome() {
    this.router.navigate(['/home']);
  }

  toggleAutoBatchApproval(event: { target: { checked: any; }; }) {
    // variable passed into view variable (load_boolean)
    this.autoBatchApproval = !this.autoBatchApproval;
  }
  toggleCurTstMethodVersion(event: { target: { checked: any; }; }) {
    // variable passed into view variable (load_boolean)
    this.curTstMethodVersion = !this.curTstMethodVersion;
  }
  /*toggleControl(event: { target: { checked: any; }; }) {
    // variable passed into view variable (load_boolean)
    this.control = !this.control;
  }*/
  enable() {
    this.isEnabled=true;
  }
}
