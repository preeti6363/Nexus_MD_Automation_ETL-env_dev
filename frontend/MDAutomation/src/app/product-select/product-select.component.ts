import {Component, OnInit, Inject, ViewEncapsulation} from '@angular/core';
import { FormGroup, FormBuilder, Validators, FormArray } from '@angular/forms';
import { ProductService } from '../services/product.service';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import { FileImportConfig } from '../shared/fpc-value-selector';

@Component({
  selector: 'app-product-select',
  templateUrl: './product-select.component.html',
  styleUrls: ['./product-select.component.css', '../shared/switch.css'],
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
      autoPrintLabel: false,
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
            this.loading = false;
            this.persistProductResponse(this.products);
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
            this.errorDefault = error.error?.permissionError || 'Finished Product not found for this site';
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
  toggleAutoPrintLabel(event: { target: { checked: boolean; }; }): void {
    this.ProductDetails.controls['autoPrintLabel'].setValue(event.target.checked);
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
