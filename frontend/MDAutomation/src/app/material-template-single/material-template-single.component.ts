import {AfterViewInit, ChangeDetectorRef, Component, ElementRef, Inject, OnInit, ViewChild, ViewEncapsulation} from '@angular/core';
import {FormBuilder, FormGroup, FormsModule, Validators} from '@angular/forms';
import {FileHandle} from '../services/drag.dropdown';
import {DomSanitizer} from '@angular/platform-browser';
import {
  MatDialog,
  MAT_DIALOG_DATA,
  MatDialogRef,
  MatDialogTitle,
  MatDialogContent,
  MatDialogActions,
  MatDialogClose, MatDialogModule,
} from '@angular/material/dialog';
import {MatFormFieldModule} from '@angular/material/form-field';
import {MatInputModule} from '@angular/material/input';
import {MatButtonModule} from '@angular/material/button';
import {ProductService} from '../services/product.service';
import {SESSION_STORAGE, StorageService} from 'ngx-webstorage-service';
import {Router} from '@angular/router';
import {interval, Observable, Observer, Subscription} from 'rxjs';
import {fpc, material} from '../model/body';
import {MatTableDataSource} from '@angular/material/table';
import {MatSort} from '@angular/material/sort';
import {environment} from '../../environments/environment';

export interface DialogData {
  name: string;
}
@Component({
  selector: 'app-material-template-single',
  templateUrl: './material-template-single.component.html',
  styleUrl: './material-template-single.component.css'
})
export class MaterialTemplateSingleComponent implements OnInit {
  @ViewChild('uploadTemplate') uploadElRef: ElementRef

  displayedColumns: string[] = ['title',
    'product_id',
    'enovia_product_revision',
    'source_site',
    'target_site',
    'category',
    'change_request',
    'type_of_work',
    'is_auto_batch_release',
    'spec_version_status',
    'sampling_plan_version_status',
    'template_data_created',
    'template_data_created_by',
    'template_name',
    'template_version',
    'ou',
    'target_environment',
    'start_automation',
    'automation_status',
    'automation_details'];
  public dataSource:any;
  body: material;
  hasErrors: boolean;
  res: any;
  name: string;
  response: any;

  uploadConfirmationTitle='File Uploaded';
  uploadMsg='File has been uploaded';
  uploadErrorTitle='File Upload Failed';

  validationConfirmationTitle='File Validation';
  validationMsg='File has been validated';
  validationErrorTitle='File Validation Failed';

  SingleItemConfirmationTitle='Item Uploaded';
  SingleItemMsg='Single Item has been uploaded';
  SingleItemErrorTitle='Single Item upload Failed';

  templatepath: any;
  public CompletedTemplate: FormGroup;
  public NewTemplate: FormGroup;

  null_errors_arr: Array<string>;
  membership_errors_arr: Array<string>;
  uniqueness_errors_arr: Array<string>;
  length_errors_arr:Array<string>;
  equality_errors_arr:Array<string>;

  isDisabled=false;
  isValidated=false;
  isValidateInProcess=false;
  files: FileHandle[] = [];
  fileInfo: string;
  changerequest:any;
  title: any;
  productId: any;
  newFppGcas:any;
  category: any;
  selectedCr:any;
  sites:any;
  selectedSite:any;
  selectedSourceSitesKeyRefNo:any;
  selectedTargetSite:any;
  selectedSiteFpc:any;
  selectedSpecVersionStatus:any;
  templateName:any;
  isCRLoaded:boolean;
  isSitesLoaded:boolean;
  loading = false;
  selectedtab = 0;
  file: File; // Variable to store file
  shortLink: string = "";

  titleError: Array<number>;
  productIdError: Array<number>;
  enoviaProductRevisionError: Array<number>;
  typeOfWorkError: Array<number>;
  isAutoBatchReleaseError: Array<number>;
  categoryError: Array<number>;
  changeRequestError: Array<number>;
  templateDataCreatedByError: Array<number>;
  templateDataCreatedError: Array<number>;
  specVersionStatusError: Array<number>;
  sourceSiteError: Array<number>;
  sourceSitesKeyRefNoError: Array<number>;
  targetSiteError: Array<number>;
  samplingPlanVersionStatusError: Array<number>;
  ouError: Array<number>;
  automationStatusError: Array<number>;
  automationDetailsError: Array<number>;
  targetEnvironmentError: Array<number>;
  startAutomationError: Array<number>;
  templateNameError: Array<number>;
  templateVersionError: Array<number>;
  typeOfWorks = [
    { catalogname: 'GxP', value:'GxP'},
    { catalogname: 'Non-GxP', value:'Non-GxP'},
    { catalogname: 'Non-GxP with Approval', value:'Non-GxP with Approval'}
  ];
  isAutoBatchReleaseOpt = [
    { catalogname: 'Yes', value:'Y'},
    { catalogname: 'No', value:'N'}
  ];
  specVersionStatusOpt = [
    { catalogname: 'Provisional', value:'P'},
    { catalogname: 'Current', value:'C'}
  ];
  samplingPlanVersionStatus = [
    { catalogname: 'Provisional', value:'P'},
    { catalogname: 'Current', value:'C'}
  ];
  ouOptions = [
    { catalogname: 'Baby', value:'Baby'},
    { catalogname: 'Beauty', value:'Beauty'},
    { catalogname: 'Corporate', value:'Corporate'},
    { catalogname: 'Fabric&Home', value:'Fabric & Home'},
    { catalogname: 'Family', value:'Family'},
    { catalogname: 'Feminine', value:'Feminine'},
    { catalogname: 'Grooming', value:'Grooming'},
    { catalogname: 'Health', value:'Health'}
  ];
  selectedOUOptions: any;
  selectedSamplingPlanVersionStatus: any;
  selectedOldFppControlledRelease:any;
  selectedFppFinalVersionStatus:any;
  selectedNewFppControlledRelease:any;
  selectedAutoBatchRelease:any;
  enoviaProductRevision: any = [];
  sourceSitesKeyRefNo: any = [];
  selectedEnoviaProductRevision: any;
  selectedTypeOfWorks:any;
  asyncTabs: Observable<DialogData[]>;

  @ViewChild(MatSort, { static: true }) sort: MatSort;
  ngOnInit(): void{
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    this.templatepath = environment.materialtemplate;
    this.asyncTabs = new Observable((observer: Observer<DialogData[]>) => {
      setTimeout(() => {
        observer.next([
          {name: 'Completed Template(s)'},
          {name: 'New Template'},
        ]);
      }, 1000);
    });

    if(this.storage.get("copy_material_cr")){
      this.changerequest=this.storage.get("copy_material_cr");
      this.selectedCr = this.changerequest[0];
      this.isCRLoaded=true;
    } else {
    this.loading = true;
      console.log('loaded from api');
    this.productservice.fetchChangeRequests().subscribe(
      data => {
        this.changerequest = data;
        this.storage.set("copy_material_cr",this.changerequest);
        this.selectedCr = this.changerequest[0];
        this.isCRLoaded=true;
        this.loading=!(this.isSitesLoaded && this.isCRLoaded);
      });
    }

    if(this.storage.get("copy_material_sites")){
      this.sites=this.storage.get("copy_material_sites");
      this.selectedSite = this.sites[0];
      this.isSitesLoaded=true;
    } else{
      this.loading = true;
      this.productservice.fetchSitesOptions().subscribe(
        data => {
          this.sites = data;
          this.storage.set("copy_material_sites",this.sites);
          this.selectedSite = this.sites[0];
          this.isSitesLoaded=true;
          this.loading=!(this.isSitesLoaded && this.isCRLoaded);
        });
    }
    this.cdr.detectChanges();
  }
  constructor(private sanitizer: DomSanitizer, public dialog: MatDialog,
              public productservice: ProductService,  private formBuilder: FormBuilder,
              @Inject(SESSION_STORAGE) private storage: StorageService, public router: Router, private cdr: ChangeDetectorRef) {
    console.log(this.router.url);
    this.CompletedTemplate = this.formBuilder.group({
      cr: [{value: '', disabled: false}, Validators.required],
      site: [{value: '', disabled: false}, Validators.required],
      fileTemplate: [{value: null, disabled: false}, Validators.required],
      templateName: [{value: '', disabled: false}, Validators.required],
    });
    this.NewTemplate = this.formBuilder.group({
      title: [{value: '', disabled: false}, Validators.required],
      product_id: [{value: '', disabled: false}, Validators.required],
      is_auto_batch_release: [{value: '', disabled: false}, Validators.required],
      enovia_product_revision: [{value: '', disabled: false}, Validators.required],
      type_of_work: [{value: '', disabled: false}, Validators.required],
      category: [{value: '', disabled: false}],
      ou: [{value: '', disabled: false}, Validators.required],
      sampling_plan_version_status: [{value: '', disabled: false}, Validators.required],
      created_by: this.productservice.username,
      source_site: [{value: '', disabled: false}, Validators.required],
      source_site_reference_key_revision_number: [{value: '', disabled: false}, Validators.required],
      target_site: [{value: '', disabled: false}, Validators.required],
      spec_version_status: [{value: '', disabled: false}, Validators.required],
      change_request: [{value: '', disabled: false}, Validators.required]
    });
    if(this.router.url == '/home/material/material-template-single/completed-templates'){
      this.selectedtab=0;
    } else {
      this.selectedtab=1;
    }
    for(var i=1;i<=100;i++){
      if(i<10){
        this.enoviaProductRevision.push({id:i,value:'00'+i});
      } else if(i<100) {
        this.enoviaProductRevision.push({id:i,value:'0'+i});
      } else{
        this.enoviaProductRevision.push({id:i,value:i});
      }
    }
    for(var i=1;i<=76;i++){
      if(i<10){
        this.sourceSitesKeyRefNo.push({id:i,value:'00'+i});
      } else{
        this.sourceSitesKeyRefNo.push({id:i,value:'0'+i});
      }
    }
  }

  filesDropped(files: FileHandle[]): void {
    this.files = files;
  }
  removeFile(filename: String): void {
    this.uploadElRef.nativeElement.value = ''
    this.files.pop();
    this.isValidated=false;
    this.hasErrors=false;
    this.isValidateInProcess=false;
  }
  isInvalid(form :FormGroup,paramname: string){
    return (form.controls[paramname].invalid && form.controls[paramname].touched
      && form.controls[paramname].errors!.required)
  }
  isInvalidDropDown(form :FormGroup,paramname: string){
    var resp=false;
    var defaultResp=(form.controls[paramname].invalid && form.controls[paramname].touched && form.controls[paramname].errors!.required);
    if((paramname === 'cr' || paramname === 'change_request') && this.isCRLoaded){
      resp = this.changerequest.result.indexOf(this.selectedCr)> -1
    } else if((paramname === 'site'||paramname === 'source_site' )&& this.isSitesLoaded){
      resp = this.sites.result.indexOf(this.selectedSite)> -1
    } else if(paramname === 'source_site_reference_key_revision_number' ) {
      resp = this.sourceSitesKeyRefNo.indexOf(this.selectedSourceSitesKeyRefNo)> -1
    } else if((paramname === 'target_site' )&& this.isSitesLoaded){
      resp = this.sites.result.indexOf(this.selectedSite)> -1
    } else if(paramname === 'type_of_work'){
      resp = this.typeOfWorks.indexOf(this.selectedTypeOfWorks)> -1
    } else if(paramname === 'is_auto_batch_release'){
      resp = this.isAutoBatchReleaseOpt.indexOf(this.selectedAutoBatchRelease)> -1
    } else if(paramname === 'enovia_product_revision'){
      resp = this.enoviaProductRevision.indexOf(this.selectedEnoviaProductRevision)> -1
    } else if(paramname === 'spec_version_status'){
      resp = this.specVersionStatusOpt.indexOf(this.selectedSpecVersionStatus)> -1
    } else if(paramname === 'ou'){
      resp = this.ouOptions.indexOf(this.selectedOUOptions)> -1
    } else if(paramname === 'sampling_plan_version_status'){
      resp = this.samplingPlanVersionStatus.indexOf(this.selectedSamplingPlanVersionStatus)> -1
    } else{
      return defaultResp;
    }
    if(form.controls[paramname].touched && !resp){
      return !resp;
    } else {
      defaultResp;
    }
  }
  upload(input: HTMLInputElement): void {
    //get image upload file obj;
    console.log("file " + input.files)
    //
    if(input.files==null){
      return;
    }
    for (let i = 0; i < input.files.length; i++) {
      const file = input.files[i];
      const name = file.name;
      const url = this.sanitizer.bypassSecurityTrustUrl(window.URL.createObjectURL(file));
      this.files.push({ file, name, url });
      //so that it picks only single file
      break;
    }
  }
  errorSubmit(){
  }
  onSubmit() {
    if(!this.isValidated || this.hasErrors){
      console.log("is not validated");
    } else {
      console.log("File upload");
      if(this.selectedtab == 0){
        this.res = this.CompletedTemplate.value;
        this.loading=true;
        this.productservice.materialupload(this.files[0].file, this.selectedCr, this.storage.get('username'), this.res.site,"1", this.templateName).subscribe(
          data => {
            this.loading=false;
              this.response = data;
              //send api request to trigger:-
            this.productservice.triggerMaterialRun(this.response.filename).subscribe(data => { console.log(data); });
              const dialogRef = this.dialog.open(ConfirmationDialog,{ disableClose: true });
              dialogRef.componentInstance.title=this.uploadConfirmationTitle;
              dialogRef.componentInstance.msg=this.uploadMsg+' : '+this.response.filename;
              dialogRef.afterClosed().subscribe(result => {
                if (result == true) {
                  console.log('---> File uploaded and clicked ok');
                  this.files.pop();
                  this.isValidated=false;
                  this.hasErrors=false;
                  this.isValidateInProcess=false;
                  this.selectedCr='';
                  this.selectedSite='';
                  this.templateName='';
                  this.router.navigate(['/home/material/previous-runs']);
                }
          });
            }, error => {
              console.log(error);
              this.res=error.error;
              const dialogRef=this.dialog.open(ErrorDialog,{ disableClose: true });
              dialogRef.componentInstance.title=this.uploadErrorTitle;
              dialogRef.componentInstance.msg=this.res.error;
            });
      } else {
        this.loading=true;
        this.body=this.NewTemplate.value;
        this.body.ou=this.selectedOUOptions.value;
        this.body.enovia_product_revision=this.selectedEnoviaProductRevision.value;
        this.body.source_site_reference_key_revision_number=this.selectedSourceSitesKeyRefNo.value;
        this.body.is_auto_batch_release=this.selectedAutoBatchRelease.value;
        this.body.sampling_plan_version_status=this.selectedSamplingPlanVersionStatus.value;
        this.body.spec_version_status=this.selectedSpecVersionStatus.value;
        this.body.type_of_work=this.selectedTypeOfWorks.value;
        this.body.created_by = this.storage.get("username");
        this.productservice.material(this.body).subscribe(
          data => {
              console.log('successfully uploaded single item')
              this.response=data;
              this.productservice.triggerMaterialRun(this.response.filename).subscribe(data => { console.log(data); });
              this.loading=false;
              const dialogRef = this.dialog.open(ConfirmationDialog,{ disableClose: true });
              dialogRef.componentInstance.title=this.SingleItemConfirmationTitle;
              dialogRef.componentInstance.msg=this.SingleItemMsg+' : '+this.response.filename;
              dialogRef.afterClosed().subscribe(result => {
                if (result == true) {
                  console.log('---> File uploaded and clicked ok');
                  this.NewTemplate.value.product_id = '';
                  this.NewTemplate.value.is_auto_batch_release = '';
                  this.NewTemplate.value.ou = '';
                  this.NewTemplate.value.source_site = '';
                  this.NewTemplate.value.source_site_reference_key_revision_number= '';
                  this.NewTemplate.value.target_site = '';
                  this.NewTemplate.value.title='';
                  this.NewTemplate.value.sampling_plan_version_status='';
                  this.NewTemplate.value.spec_version_status='';
                  this.NewTemplate.value.type_of_work='';

                  this.selectedEnoviaProductRevision='';
                  this.selectedOUOptions='';
                  this.selectedAutoBatchRelease='';
                  this.selectedSite='';
                  this.selectedSourceSitesKeyRefNo='';
                  this.selectedTargetSite='';
                  this.selectedSamplingPlanVersionStatus='';
                  this.selectedCr='';
                  this.selectedSpecVersionStatus='';
                  this.selectedTypeOfWorks='';
                  this.title='';
                  this.productId='';
                  this.category='';
                  this.router.navigate(['/home/material/previous-runs']);
                }
          });
              }, error => {
              console.log('upload single item failed')
              this.res=error.error;
              const dialogRef=this.dialog.open(ErrorDialog,{ disableClose: true });
              dialogRef.componentInstance.title=this.SingleItemErrorTitle;
              dialogRef.componentInstance.msg=this.fetchErrorResponse(error);
              this.loading = false;
        });
      }
    }
  }
  fetchErrorResponse(error: any){
    var resp='';
    resp=this.checkForParamError(resp,error,"title");
    resp=this.checkForParamError(resp,error,"product_id");
    resp=this.checkForParamError(resp,error,"is_auto_batch_release");
    resp=this.checkForParamError(resp,error,"enovia_product_revision");
    resp=this.checkForParamError(resp,error,"type_of_work");
    resp=this.checkForParamError(resp,error,"ou");
    resp=this.checkForParamError(resp,error,"sampling_plan_version_status");
    resp=this.checkForParamError(resp,error,"created_by");
    resp=this.checkForParamError(resp,error,"source_site");
    resp=this.checkForParamError(resp,error,"source_site_reference_key_revision_number");
    resp=this.checkForParamError(resp,error,"department");
    resp=this.checkForParamError(resp,error,"target_site");
    resp=this.checkForParamError(resp,error,"spec_version_status");
    resp=this.checkForParamError(resp,error,"change_request");
    return resp;
  }
  checkForParamError(resp: any ,error: any, paramname: string){
    if(error.error.hasOwnProperty(paramname)==true) {
      if (!Array.isArray(error.error)) {
        resp=paramname+ ': ' +error.error[paramname];
        /*error.error[paramname].forEach((element: string) => {
          console.log('----'+paramname + ' ' + element)
        });*/
      } else {
        resp=paramname+ ': ' +error.error[paramname]
      }
    }
    return resp;
  }
  uploadEnabled(): boolean{
    if (this.files.length == 0 && !this.isValidated) {
      return false;
    } else {
      return true;
    }
  }
  validationEnabled(): boolean{
    if (this.files.length == 0 && !this.isValidated) {
        return false;
      } else {
        return true;
    }
  }
  finalUplaodEnabled(): boolean{
    if(this.selectedtab==0){
     if (this.isValidated
       && this.CompletedTemplate.value.cr!=null
       && this.CompletedTemplate.value.site!=null
       && this.sites.result.indexOf(this.selectedSite)> -1
       && this.changerequest.result.indexOf(this.selectedCr)> -1
       && !this.hasErrors){
       return true;
     } else {
       return false;
      }
    } else {
      if (this.NewTemplate.value.title == null || this.NewTemplate.value.title == '' ||
        this.NewTemplate.value.product_id == null || this.NewTemplate.value.product_id == '' ||
        this.isInvalidLengthForProduct(this.NewTemplate,'product_id') ||
        this.NewTemplate.value.is_auto_batch_release == null || this.NewTemplate.value.is_auto_batch_release == '' ||
        this.isInvalidDropDown(this.NewTemplate,'is_auto_batch_release') ||
        this.NewTemplate.value.enovia_product_revision == null || this.NewTemplate.value.enovia_product_revision == '' ||
        this.isInvalidDropDown(this.NewTemplate,'enovia_product_revision') ||
        this.NewTemplate.value.type_of_work == null || this.NewTemplate.value.type_of_work == '' ||
        this.isInvalidDropDown(this.NewTemplate,'type_of_work') ||
        this.NewTemplate.value.sampling_plan_version_status == null || this.NewTemplate.value.sampling_plan_version_status == '' ||
        this.isInvalidDropDown(this.NewTemplate,'sampling_plan_version_status') ||
        this.NewTemplate.value.ou == null || this.NewTemplate.value.ou == '' ||
        this.isInvalidDropDown(this.NewTemplate,'ou') ||
        this.NewTemplate.value.spec_version_status == null || this.NewTemplate.value.spec_version_status == '' ||
        this.isInvalidDropDown(this.NewTemplate,'spec_version_status') ||
        this.NewTemplate.value.change_request == null || this.NewTemplate.value.change_request == '' ||
        this.isInvalidDropDown(this.NewTemplate,'change_request') ||
        this.NewTemplate.value.source_site == null || this.NewTemplate.value.source_site == '' ||
        this.isInvalidDropDown(this.NewTemplate,'source_site') ||
        this.NewTemplate.value.source_site_reference_key_revision_number == null || this.NewTemplate.value.source_site_reference_key_revision_number == '' ||
        this.isInvalidDropDown(this.NewTemplate,'source_site_reference_key_revision_number') ||
        this.NewTemplate.value.target_site == null || this.NewTemplate.value.target_site == '' ||
        this.isInvalidDropDown(this.NewTemplate,'target_site')
      ) {
        this.isValidated = false;
        return false;
      } else {
        this.isValidated = true;
        return true;
      }
    }
  }
  isInvalidLengthForProduct(form :FormGroup,paramname: string){
    var resp=false;
    var defaultResp=(form.controls[paramname].invalid && form.controls[paramname].touched
      && form.controls[paramname].errors!.required)
    if(paramname === 'product_id' && this.productId!=null && this.productId.length<8){
      resp=false;
    } else {
      return defaultResp;
    }

    if(form.controls[paramname].touched && !resp){
      return !resp;
    } else {
      defaultResp;
    }
  }
  fetchData(responsearray :any, paramname: string, errorsarray: Array<number>, errorsarraymenu: Array<string>, errorName: string): Array<number>{
    var data = new Array<number>();
    if(responsearray.hasOwnProperty(paramname)==true) {
      if(!Array.isArray(errorsarray)){
        responsearray[paramname].forEach( (element: number) => {
          errorsarraymenu.push(errorName + ' ' + element)
        });
        return responsearray[paramname];
      } else {
        data = responsearray[paramname];
        data.forEach( (element) => {
          errorsarray.push(element);
          errorsarraymenu.push(errorName + ' ' + element)
        });
        return errorsarray;
      }
    }
    return errorsarray;
  }
  disableValidation(): boolean{
    return (this.files.length == 0 || this.isValidated || this.isValidateInProcess || this.hasErrors
    || (this.selectedCr==null || this.isInvalidDropDown(this.CompletedTemplate,'cr')
      || this.selectedSite==null || this.isInvalidDropDown(this.CompletedTemplate,'site')));
  }
  validate(): void{
    this.isValidateInProcess = true;
    if(this.templateName==undefined){
      this.templateName='';
    }
    /* send request */
      this.productservice.materialupload(this.files[0].file, this.selectedCr, this.storage.get('username'), this.selectedSite, "0", this.templateName).subscribe(
      data => {
        this.loading = false;
          const dialogRef = this.dialog.open(ConfirmationDialog,{ disableClose: true });
          dialogRef.componentInstance.title=this.validationConfirmationTitle;
          dialogRef.componentInstance.msg=this.validationMsg;``
          dialogRef.afterClosed().subscribe(result => {
          if (result == true) {
            this.response=data;
            //hasErrors
            if(this.response.hasOwnProperty("errors")==true &&
              (this.response.errors.hasOwnProperty("null_errors")==true ||
                this.response.errors.hasOwnProperty("length_errors")==true ||
                this.response.errors.hasOwnProperty("membership_errors")==true ||
                this.response.errors.hasOwnProperty("equality_errors")==true ||
                this.response.errors.hasOwnProperty("uniqueness_error")==true)) {
              this.hasErrors=true;
            }
            if(this.hasErrors) {
              /* Null Errors */
              if (this.response.errors.hasOwnProperty("null_errors") == true) {
                    this.null_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.null_errors, "title", this.titleError,this.null_errors_arr,"Title");
                    this.productIdError = this.fetchData(this.response.errors.null_errors, "product_id", this.productIdError,this.null_errors_arr,"Product ID");
                    this.enoviaProductRevisionError = this.fetchData(this.response.errors.null_errors, "enovia_product_revision", this.enoviaProductRevisionError,this.null_errors_arr,"Enovia Product Revision");
                    this.typeOfWorkError = this.fetchData(this.response.errors.null_errors, "type_of_work", this.typeOfWorkError,this.null_errors_arr, "Type Of Work");
                    this.isAutoBatchReleaseError = this.fetchData(this.response.errors.null_errors, "is_auto_batch_release", this.isAutoBatchReleaseError,this.null_errors_arr,"Auto Batch Release");
                    this.categoryError = this.fetchData(this.response.errors.null_errors, "category", this.categoryError,this.null_errors_arr,"Category");
                    this.changeRequestError = this.fetchData(this.response.errors.null_errors, "change_request", this.changeRequestError,this.null_errors_arr,"Change Request");
                    this.specVersionStatusError = this.fetchData(this.response.errors.null_errors, "spec_version_status", this.specVersionStatusError,this.null_errors_arr,"Spec Version Status");
                    this.sourceSiteError = this.fetchData(this.response.errors.null_errors, "source_site", this.sourceSiteError,this.null_errors_arr,"Source Site");
                    this.sourceSitesKeyRefNoError = this.fetchData(this.response.errors.null_errors, "source_site_reference_key_revision_number", this.sourceSitesKeyRefNoError,this.null_errors_arr,"source_site_reference_key_revision_number");
                    this.targetSiteError = this.fetchData(this.response.errors.null_errors, "target_site", this.targetSiteError,this.null_errors_arr,"Target Site");
                    this.samplingPlanVersionStatusError = this.fetchData(this.response.errors.null_errors, "sampling_plan_version_status", this.samplingPlanVersionStatusError,this.null_errors_arr,"Sampling Plan Version Status");
                    this.ouError = this.fetchData(this.response.errors.null_errors, "ou", this.ouError,this.null_errors_arr,"OU");
                    this.automationStatusError = this.fetchData(this.response.errors.null_errors, "automation_status", this.automationStatusError,this.null_errors_arr,"Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.null_errors, "automation_details", this.automationDetailsError,this.null_errors_arr,"Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.null_errors, "target_environment", this.targetEnvironmentError,this.null_errors_arr, "Target Environment");
                    //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.null_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.null_errors, "template_version", this.templateVersionError,this.null_errors_arr, "Template Version");
                    this.templateDataCreatedError = this.fetchData(this.response.errors.null_errors, "template_data_created", this.templateDataCreatedError,this.null_errors_arr, "Template Data Created");
                    this.templateDataCreatedByError = this.fetchData(this.response.errors.null_errors, "template_data_created_by", this.templateDataCreatedByError,this.null_errors_arr, "Template Data Created By");
                    this.templateNameError = this.fetchData(this.response.errors.null_errors, "template_name", this.templateNameError,this.null_errors_arr, "Template Name");
              }
              /* Length Errors */
              if (this.response.errors.hasOwnProperty("length_errors") == true) {
                this.length_errors_arr=new Array<string>;
                this.titleError = this.fetchData(this.response.errors.length_errors, "title", this.titleError,this.length_errors_arr,"Title");
                this.productIdError = this.fetchData(this.response.errors.length_errors, "product_id", this.productIdError,this.length_errors_arr,"Product ID");
                this.enoviaProductRevisionError = this.fetchData(this.response.errors.length_errors, "enovia_product_revision", this.enoviaProductRevisionError,this.length_errors_arr,"Enovia Product Revision");
                this.typeOfWorkError = this.fetchData(this.response.errors.length_errors, "type_of_work", this.typeOfWorkError,this.length_errors_arr, "Type Of Work");
                this.isAutoBatchReleaseError = this.fetchData(this.response.errors.length_errors, "is_auto_batch_release", this.isAutoBatchReleaseError,this.length_errors_arr,"Auto Batch Release");
                this.categoryError = this.fetchData(this.response.errors.length_errors, "category", this.categoryError,this.length_errors_arr,"Category");
                this.changeRequestError = this.fetchData(this.response.errors.length_errors, "change_request", this.changeRequestError,this.length_errors_arr,"Change REquest");
                this.specVersionStatusError = this.fetchData(this.response.errors.length_errors, "spec_version_status", this.specVersionStatusError,this.length_errors_arr,"Spec Version Status");
                this.sourceSiteError = this.fetchData(this.response.errors.length_errors, "source_site", this.sourceSiteError,this.length_errors_arr,"Source Site");
                this.sourceSitesKeyRefNoError = this.fetchData(this.response.errors.length_errors, "source_site_reference_key_revision_number", this.sourceSitesKeyRefNoError,this.length_errors_arr,"source_site_reference_key_revision_number");
                this.targetSiteError = this.fetchData(this.response.errors.length_errors, "target_site", this.targetSiteError,this.length_errors_arr,"Target Site");
                this.samplingPlanVersionStatusError = this.fetchData(this.response.errors.length_errors, "sampling_plan_version_status", this.samplingPlanVersionStatusError,this.length_errors_arr,"Sampling Plan Version Status");
                this.ouError = this.fetchData(this.response.errors.length_errors, "ou", this.ouError,this.length_errors_arr,"OU");
                this.automationStatusError = this.fetchData(this.response.errors.length_errors, "automation_status", this.automationStatusError,this.length_errors_arr,"Automation Status");
                this.automationDetailsError = this.fetchData(this.response.errors.length_errors, "automation_details", this.automationDetailsError,this.length_errors_arr,"Automation Details");
                this.targetEnvironmentError = this.fetchData(this.response.errors.length_errors, "target_environment", this.targetEnvironmentError,this.length_errors_arr, "Target Environment");
                //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.length_errors_arr);
                this.templateVersionError = this.fetchData(this.response.errors.length_errors, "template_version", this.templateVersionError,this.length_errors_arr, "Template Version");
                this.templateDataCreatedError = this.fetchData(this.response.errors.length_errors, "template_data_created", this.templateDataCreatedError,this.length_errors_arr, "Template Data Created");
                this.templateDataCreatedByError = this.fetchData(this.response.errors.length_errors, "template_data_created_by", this.templateDataCreatedByError,this.length_errors_arr, "Template Data Created By");
                this.templateNameError = this.fetchData(this.response.errors.length_errors, "template_name", this.templateNameError,this.length_errors_arr, "Template Name");
              }
              /* membership_errors */
              if (this.response.errors.hasOwnProperty("membership_errors") == true) {
                this.membership_errors_arr=new Array<string>;
                this.titleError = this.fetchData(this.response.errors.membership_errors, "title", this.titleError,this.membership_errors_arr,"Title");
                this.productIdError = this.fetchData(this.response.errors.membership_errors, "product_id", this.productIdError,this.membership_errors_arr,"Product ID");
                this.enoviaProductRevisionError = this.fetchData(this.response.errors.membership_errors, "enovia_product_revision", this.enoviaProductRevisionError,this.membership_errors_arr,"Enovia Product Revision");
                this.typeOfWorkError = this.fetchData(this.response.errors.membership_errors, "type_of_work", this.typeOfWorkError,this.membership_errors_arr, "Type Of Work");
                this.isAutoBatchReleaseError = this.fetchData(this.response.errors.membership_errors, "is_auto_batch_release", this.isAutoBatchReleaseError,this.membership_errors_arr,"Auto Batch Release");
                this.categoryError = this.fetchData(this.response.errors.membership_errors, "category", this.categoryError,this.membership_errors_arr,"Category");
                this.changeRequestError = this.fetchData(this.response.errors.membership_errors, "change_request", this.changeRequestError,this.membership_errors_arr,"Change REquest");
                this.specVersionStatusError = this.fetchData(this.response.errors.membership_errors, "spec_version_status", this.specVersionStatusError,this.membership_errors_arr,"Spec Version Status");
                this.sourceSiteError = this.fetchData(this.response.errors.membership_errors, "source_site", this.sourceSiteError,this.membership_errors_arr,"Source Site");
                this.sourceSitesKeyRefNoError = this.fetchData(this.response.errors.membership_errors, "source_site_reference_key_revision_number", this.sourceSitesKeyRefNoError,this.membership_errors_arr,"source_site_reference_key_revision_number");
                this.targetSiteError = this.fetchData(this.response.errors.membership_errors, "target_site", this.targetSiteError,this.membership_errors_arr,"Target Site");
                this.samplingPlanVersionStatusError = this.fetchData(this.response.errors.membership_errors, "sampling_plan_version_status", this.samplingPlanVersionStatusError,this.membership_errors_arr,"Sampling Plan Version Status");
                this.ouError = this.fetchData(this.response.errors.membership_errors, "ou", this.ouError,this.membership_errors_arr,"OU");
                this.automationStatusError = this.fetchData(this.response.errors.membership_errors, "automation_status", this.automationStatusError,this.membership_errors_arr,"Automation Status");
                this.automationDetailsError = this.fetchData(this.response.errors.membership_errors, "automation_details", this.automationDetailsError,this.membership_errors_arr,"Automation Details");
                this.targetEnvironmentError = this.fetchData(this.response.errors.membership_errors, "target_environment", this.targetEnvironmentError,this.membership_errors_arr, "Target Environment");
                //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.membership_errors_arr);
                this.templateVersionError = this.fetchData(this.response.errors.membership_errors, "template_version", this.templateVersionError,this.membership_errors_arr, "Template Version");
                this.templateDataCreatedError = this.fetchData(this.response.errors.membership_errors, "template_data_created", this.templateDataCreatedError,this.membership_errors_arr, "Template Data Created");
                this.templateDataCreatedByError = this.fetchData(this.response.errors.membership_errors, "template_data_created_by", this.templateDataCreatedByError,this.membership_errors_arr, "Template Data Created By");
                this.templateNameError = this.fetchData(this.response.errors.membership_errors, "template_name", this.templateNameError,this.membership_errors_arr, "Template Name");
              }
              /* equality_errors */
              if (this.response.errors.hasOwnProperty("equality_errors") == true) {
                this.equality_errors_arr=new Array<string>;
                this.titleError = this.fetchData(this.response.errors.equality_errors, "title", this.titleError,this.equality_errors_arr,"Title");
                this.productIdError = this.fetchData(this.response.errors.equality_errors, "product_id", this.productIdError,this.equality_errors_arr,"Product ID");
                this.enoviaProductRevisionError = this.fetchData(this.response.errors.equality_errors, "enovia_product_revision", this.enoviaProductRevisionError,this.equality_errors_arr,"Enovia Product Revision");
                this.typeOfWorkError = this.fetchData(this.response.errors.equality_errors, "type_of_work", this.typeOfWorkError,this.equality_errors_arr, "Type Of Work");
                this.isAutoBatchReleaseError = this.fetchData(this.response.errors.equality_errors, "is_auto_batch_release", this.isAutoBatchReleaseError,this.equality_errors_arr,"Auto Batch Release");
                this.categoryError = this.fetchData(this.response.errors.equality_errors, "category", this.categoryError,this.equality_errors_arr,"Category");
                this.changeRequestError = this.fetchData(this.response.errors.equality_errors, "change_request", this.changeRequestError,this.equality_errors_arr,"Change Request");
                this.specVersionStatusError = this.fetchData(this.response.errors.equality_errors, "spec_version_status", this.specVersionStatusError,this.equality_errors_arr,"Spec Version Status");
                this.sourceSiteError = this.fetchData(this.response.errors.equality_errors, "source_site", this.sourceSiteError,this.equality_errors_arr,"Source Site");
                this.sourceSitesKeyRefNoError = this.fetchData(this.response.errors.equality_errors, "source_site_reference_key_revision_number", this.sourceSitesKeyRefNoError,this.equality_errors_arr,"source_site_reference_key_revision_number");
                this.targetSiteError = this.fetchData(this.response.errors.equality_errors, "target_site", this.targetSiteError,this.equality_errors_arr,"Target Site");
                this.samplingPlanVersionStatusError = this.fetchData(this.response.errors.equality_errors, "sampling_plan_version_status", this.samplingPlanVersionStatusError,this.equality_errors_arr,"Sampling Plan Version Status");
                this.ouError = this.fetchData(this.response.errors.equality_errors, "ou", this.ouError,this.equality_errors_arr,"OU");
                this.automationStatusError = this.fetchData(this.response.errors.equality_errors, "automation_status", this.automationStatusError,this.equality_errors_arr,"Automation Status");
                this.automationDetailsError = this.fetchData(this.response.errors.equality_errors, "automation_details", this.automationDetailsError,this.equality_errors_arr,"Automation Details");
                this.targetEnvironmentError = this.fetchData(this.response.errors.equality_errors, "target_environment", this.targetEnvironmentError,this.equality_errors_arr, "Target Environment");
                //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.equality_errors_arr);
                this.templateVersionError = this.fetchData(this.response.errors.equality_errors, "template_version", this.templateVersionError,this.equality_errors_arr, "Template Version");
                this.templateDataCreatedError = this.fetchData(this.response.errors.equality_errors, "template_data_created", this.templateDataCreatedError,this.equality_errors_arr, "Template Data Created");
                this.templateDataCreatedByError = this.fetchData(this.response.errors.equality_errors, "template_data_created_by", this.templateDataCreatedByError,this.equality_errors_arr, "Template Data Created By");
                this.templateNameError = this.fetchData(this.response.errors.equality_errors, "template_name", this.templateNameError,this.equality_errors_arr, "Template Name");
              }
              /* uniqueness_error */
              if (this.response.errors.hasOwnProperty("uniqueness_error") == true) {
                this.uniqueness_errors_arr=new Array<string>;
                this.titleError = this.fetchData(this.response.errors.uniqueness_error, "title", this.titleError,this.uniqueness_errors_arr,"Title");
                this.productIdError = this.fetchData(this.response.errors.uniqueness_error, "product_id", this.productIdError,this.uniqueness_errors_arr,"Product ID");
                this.enoviaProductRevisionError = this.fetchData(this.response.errors.uniqueness_error, "enovia_product_revision", this.enoviaProductRevisionError,this.uniqueness_errors_arr,"Enovia Product Revision");
                this.typeOfWorkError = this.fetchData(this.response.errors.uniqueness_error, "type_of_work", this.typeOfWorkError,this.uniqueness_errors_arr, "Type Of Work");
                this.isAutoBatchReleaseError = this.fetchData(this.response.errors.uniqueness_error, "is_auto_batch_release", this.isAutoBatchReleaseError,this.uniqueness_errors_arr,"Auto Batch Release");
                this.categoryError = this.fetchData(this.response.errors.uniqueness_error, "category", this.categoryError,this.uniqueness_errors_arr, "Category");
                this.changeRequestError = this.fetchData(this.response.errors.uniqueness_error, "change_request", this.changeRequestError,this.uniqueness_errors_arr,"Change REquest");
                this.specVersionStatusError = this.fetchData(this.response.errors.uniqueness_error, "spec_version_status", this.specVersionStatusError,this.uniqueness_errors_arr,"Spec Version Status");
                this.sourceSiteError = this.fetchData(this.response.errors.uniqueness_error, "source_site", this.sourceSiteError,this.uniqueness_errors_arr,"Source Site");
                this.sourceSitesKeyRefNoError = this.fetchData(this.response.errors.uniqueness_error, "source_site_reference_key_revision_number", this.sourceSitesKeyRefNoError,this.uniqueness_errors_arr,"source_site_reference_key_revision_number");
                this.targetSiteError = this.fetchData(this.response.errors.uniqueness_error, "target_site", this.targetSiteError,this.uniqueness_errors_arr,"Target Site");
                this.samplingPlanVersionStatusError = this.fetchData(this.response.errors.uniqueness_error, "sampling_plan_version_status", this.samplingPlanVersionStatusError,this.uniqueness_errors_arr,"Sampling Plan Version Status");
                this.ouError = this.fetchData(this.response.errors.uniqueness_error, "ou", this.ouError,this.uniqueness_errors_arr,"OU");
                this.automationStatusError = this.fetchData(this.response.errors.uniqueness_error, "automation_status", this.automationStatusError,this.uniqueness_errors_arr,"Automation Status");
                this.automationDetailsError = this.fetchData(this.response.errors.uniqueness_error, "automation_details", this.automationDetailsError,this.uniqueness_errors_arr, "Automation Details");
                this.targetEnvironmentError = this.fetchData(this.response.errors.uniqueness_error, "target_environment", this.targetEnvironmentError,this.uniqueness_errors_arr, "Target Environment");
                //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.uniqueness_errors_arr);
                this.templateVersionError = this.fetchData(this.response.errors.uniqueness_error, "template_version", this.templateVersionError,this.uniqueness_errors_arr, "Template Version");
                this.templateDataCreatedError = this.fetchData(this.response.errors.uniqueness_error, "template_data_created", this.templateDataCreatedError,this.uniqueness_errors_arr, "Template Data Created");
                this.templateDataCreatedByError = this.fetchData(this.response.errors.uniqueness_error, "template_data_created_by", this.templateDataCreatedByError,this.uniqueness_errors_arr,"Template Data Created By");
                this.templateNameError = this.fetchData(this.response.errors.uniqueness_error, "template_name", this.templateNameError,this.uniqueness_errors_arr, "Template Name");
              }
            }
            this.isValidateInProcess = false;
            this.isValidated = true;
            this.dataSource = new MatTableDataSource(this.response.data);
            this.dataSource.sort = this.sort;
          }
        });
      }, error => {
        console.log(error);
          this.res=error.error;
          let dialogWindow= this.dialog.open(ErrorDialog,{ disableClose: true });
          dialogWindow.componentInstance.title = this.validationErrorTitle;
          dialogWindow.componentInstance.msg = this.res.error;
          this.loading = false;
          this.isValidateInProcess = false;
      });
  }

  selectTab($event: any) : void {
    this.selectedtab = $event.index;
    if (this.selectedtab == 0) {
      this.router.navigate(['/home/material/material-template-single/completed-templates']);
    } else {
      this.router.navigate(['/home/material/material-template-single/new-template']);
    }
  }
  getClass(column: string, index: number) {
    var arr: Array<number>;
    if(column === 'title'){
      arr=this.titleError;
    } else if(column === 'product_id'){
      arr=this.productIdError;
    } else if(column === 'enovia_product_revision'){
      arr=this.enoviaProductRevisionError;
    } else if(column === 'source_site'){
      arr=this.sourceSiteError;
    } else if(column === 'source_site_reference_key_revision_number'){
      arr=this.sourceSitesKeyRefNoError;
    } else if(column === 'target_site'){
      arr=this.targetSiteError;
    } else if(column === 'category'){
      arr=this.categoryError;
    } else if(column === 'change_request'){
      arr=this.changeRequestError;
    } else if(column === 'type_of_work'){
      arr=this.typeOfWorkError;
    } else if(column === 'is_auto_batch_release'){
      arr=this.isAutoBatchReleaseError;
    } else if(column === 'spec_version_status'){
      arr=this.specVersionStatusError;
    } else if(column === 'ou'){
      arr=this.ouError;
    } else if(column === 'automation_status'){
      arr=this.automationStatusError;
    } else if(column === 'automation_details'){
      arr=this.automationDetailsError;
    } else if(column === 'target_environment'){
      arr=this.targetEnvironmentError;
    } else if(column === 'start_automation'){
      arr=this.startAutomationError;
    } else if(column === 'template_name'){
      arr=this.templateNameError;
    } else if(column === 'template_version'){
      arr=this.templateVersionError;
    } else if(column === 'sampling_plan_version_status'){
      arr=this.samplingPlanVersionStatusError;
    } else if(column === 'template_data_created'){
      arr=this.templateDataCreatedError;
    } else if(column === 'template_data_created_by'){
      arr=this.templateDataCreatedByError;
    } else {
      arr = new Array<number>();
    }

    if(arr != null && arr.find(x => x == index)){
      return 'make-red';
    } else {
        if(arr!=undefined && arr.find(x => x == index)!=undefined){
          return 'make-red';
        }
      return 'normal-cells';
    }
  }
}
@Component({
  selector: 'confirmation-template',
  templateUrl: 'confirmation-template.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule]
})
export class ConfirmationDialog {
  title: string;
  msg: string;
}

@Component({
  selector: 'error-template',
  templateUrl: 'error-template.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule]
})
export class ErrorDialog {
  title: string;
  msg: string;
}
