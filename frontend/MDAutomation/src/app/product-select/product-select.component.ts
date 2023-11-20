import { Component, OnInit, Inject } from '@angular/core';
import { FormControl, FormGroup, FormBuilder, Validators, FormArray } from '@angular/forms';
import { ProductService } from '../services/product.service';
import { Routes, RouterModule, Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { Body, SiteCode } from '../model/body';
import { catchError } from 'rxjs/operators';
import { of } from 'rxjs';
import { ThrowStmt } from '@angular/compiler';
import { AuditTrailService } from '../services/audit-trail.service';

@Component({
  selector: 'app-product-select',
  templateUrl: './product-select.component.html',
  styleUrls: ['./product-select.component.css']
})
export class ProductSelectComponent implements OnInit {
  public ProductDetails: FormGroup;
  res: any = [];
  products: any = [];
  errorMsg = '';
  errorDefault = '';
  typeApproval: any = false;
  loading = false;
  isEnabled = false;
  isDisabled = false;
  autoBatchApproval: any = false;
  curTstMethodVersion: any = false;
  selected:any;
  selectedTemplate:any;
  selectedSourceLabel:any;
  typeOfWorks = [
    { catalogname: '', value:'Select'},
    { catalogname: 'GxP', value:'GxP'},
    { catalogname: 'Non-GxP', value:'Non-GxP'},
    { catalogname: 'Non-GxP with Approval', value:'Non-GxP with Approval'}
  ];
  templates = [
    { catalogname: 'Select', value:''},
    { catalogname: 'ReceptReq', value:'ReceptReq'},
    { catalogname: 'RetainCreateDt+12M_A', value:'RetainCreateDt+12M_A'},
    { catalogname: 'RetainCreateDt+12M', value:'RetainCreateDt+12M‎'},
    { catalogname: 'RetainCreateDt+14D', value:'RetainCreateDt+14D'},
    { catalogname: 'RetainCreateDt+15M', value:'RetainCreateDt+15M‎'},
    { catalogname: 'RetainCreateDt+18M_A', value:'RetainCreateDt+18M_A'},
    { catalogname: 'RetainCreateDt+18M', value:'RetainCreateDt+18M‎'},
    { catalogname: 'RetainCreateDt+21M_A', value:'RetainCreateDt+21M_A'},
    { catalogname: 'RetainCreateDt+24M', value:'RetainCreateDt+24M‎'},
    { catalogname: 'RetainCreateDt+2M', value:'RetainCreateDt+2M'},
    { catalogname: 'RetainCreateDt+2M_A', value:'RetainCreateDt+2M_A'},
    { catalogname: 'RetainCreateDt+30D', value:'RetainCreateDt+30D'},
    { catalogname: 'RetainCreateDt+30M_A', value:'RetainCreateDt+30M_A'},
    { catalogname: 'RetainCreateDt+30M', value:'RetainCreateDt+30M‎'},
    { catalogname: 'RetainCreateDt+35M', value:'RetainCreateDt+35M'},
    { catalogname: 'RetainCreateDt+36M_A', value:'RetainCreateDt+36M_A'},
    { catalogname: 'RetainCreateDt+36M', value:'RetainCreateDt+36M‎'},
    { catalogname: 'RetainCreateDt+3M_A', value:'RetainCreateDt+3M_A'},
    { catalogname: 'RetainCreateDt+3M', value:'RetainCreateDt+3M‎'},
    { catalogname: 'RetainCreateDt+42M', value:'RetainCreateDt+42M'},
    { catalogname: 'RetainCreateDt+42M_A', value:'RetainCreateDt+42M_A'},
    { catalogname: 'RetainCreateDt+48M', value:'RetainCreateDt+48M'},
    { catalogname: 'RetainCreateDt+48M_A', value:'RetainCreateDt+48M_A'},
    { catalogname: 'RetainCreateDt+60M', value:'RetainCreateDt+60M'},
    { catalogname: 'RetainCreateDt+7D', value:'RetainCreateDt+7D'},
    { catalogname: 'RetainCreateDt+7D_A', value:'RetainCreateDt+7D_A'},
    { catalogname: 'RetainCreateDt+9M_A', value:'RetainCreateDt+9M_A'}
  ];
  SourceLabel = [
    { catalogname: '', value:'Select'},
    { catalogname: 'Retain', value:'Retain'}
  ];
  constructor(private router: Router, private productservice: ProductService, private formBuilder: FormBuilder, @Inject(SESSION_STORAGE) private storage: StorageService ,private AuditTrailService: AuditTrailService) {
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
            console.log('retain fetch success '+data);
              if (this.res['sample_template']){
                console.log('sample_template');

                // this.router.navigate(['home/prod-select']);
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
            this.router.navigate(['home/prod-select']);

          }
          else if (this.products['productsError']){
            this.errorDefault = this.products['productsError'];
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            this.router.navigate(['home/prod-select']);

          }
          else if(this.products['crError']){
            this.errorDefault = this.products['crError'];
            this.loading = false;
            this.ProductDetails.enable();
            // this.ProductDetails.reset();
            this.router.navigate(['/home/prod-select']);
          }
          else if(this.products['crError_1']){
            this.errorDefault = this.products['crError_1'];
            this.loading = false;
            this.ProductDetails.enable();
            this.router.navigate(['/home/prod-select']);
          }
          else {
            this.loading = false;
            this.productservice.setProductFrame(this.products);
            this.storage.remove(this.productservice.username)
            this.router.navigate(['home/prod-select/prod']);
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

  enable() {
    this.isEnabled=true;
  }
}
