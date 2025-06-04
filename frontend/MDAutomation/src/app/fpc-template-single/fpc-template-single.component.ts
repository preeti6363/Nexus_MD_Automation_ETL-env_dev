import {AfterViewInit, ChangeDetectorRef, Component, ElementRef, Inject, ViewChild, ViewEncapsulation} from '@angular/core';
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
import {fpc} from '../model/body';
import {MatTableDataSource} from '@angular/material/table';
import {MatSort} from '@angular/material/sort';
import {environment} from '../../environments/environment';

export interface DialogData {
  name: string;
}
@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  @ViewChild('uploadTemplate') uploadElRef: ElementRef
  displayedColumns: string[] = ['title', 'new_fpp_gcas', 'new_fpp_revision', 'is_new_fpp_in_controlled_release',
    'old_fpp_gcas','old_fpp_revision','is_old_fpp_in_controlled_release','category',
    'change_request','department', 'created', 'created_by','template_name','template_version','ou','target_environment',
    'start_automation','automation_status', 'automation_details','new_fpp_final_status'];
  public dataSource:any;
  body: fpc;
  hasErrors: boolean;
  res: any;
  name: string;
  response: any;
  templatepath: any;

  uploadConfirmationTitle='File Uploaded';
  uploadMsg='File has been uploaded';
  uploadErrorTitle='File Upload Failed';

  validationConfirmationTitle='File Validation';
  validationMsg='File has been validated';
  validationErrorTitle='File Validation Failed';

  SingleItemConfirmationTitle='Item Uploaded';
  SingleItemMsg='Single Item has been uploaded';
  SingleItemErrorTitle='Single Item upload Failed';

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
  oldFppGcas: any;
  newFppGcas:any;
  category: any;
  old_fpp_nexus_product_version: any;
  oldFppNexusProductVersionList: any = [];
  selectedCr:any;
  sites:any;
  selectedSite:any;
  selectedSiteFpc:any;
  templateName:any;
  isCRLoaded:boolean;
  isSitesLoaded:boolean;
  isNewTemplateDataLoaded:boolean;
  loading = false;
  selectedtab = 0;
  file: File; // Variable to store file
  shortLink: string = "";

  titleError: Array<number>;
  newFppGcasError: Array<number>;
  newFppFinaleStatusError: Array<number>;
  isNewFppControlledReleaseError: Array<number>;
  isOldFppControlledReleaseError: Array<number>;
  oldFppGcasError: Array<number>;
  categoryError: Array<number>;
  oldFppNxsVersionError: Array<number>;
  changeRequestError: Array<number>;
  createdByError: Array<number>;
  departmentError: Array<number>;
  newFppRevisionError: Array<number>;
  oldFppRevisionError: Array<number>;
  ouError: Array<number>;
  automationStatusError: Array<number>;
  automationDetailsError: Array<number>;
  targetEnvironmentError: Array<number>;
  templateNameError: Array<number>;
  templateVersionError: Array<number>;

  isNewFppControlledRelease = [
    { catalogname: 'Yes', value:'Y'},
    { catalogname: 'No', value:'N'}
  ];
  isOldFppControlledRelease = [
    { catalogname: 'Yes', value:'Y'},
    { catalogname: 'No', value:'N'}
  ];
  fppFinalVersionStatus = [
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
  selectedFppFinalVersionStatus: any;
  selectedOldFppControlledRelease:any;
  selectedNewFppControlledRelease:any;
  selectedOldFppNexusProductVersion:any;
  newFPPRevision: any = [];
  oldFPPRevision: any = [];
  selectedOldFppRevision: any;
  selectedNewFppRevision: any;
  asyncTabs: Observable<DialogData[]>;

  @ViewChild(MatSort, { static: true }) sort: MatSort;
  ngOnInit(): void{
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    this.templatepath = environment.fpctemplate;
    this.asyncTabs = new Observable((observer: Observer<DialogData[]>) => {
      setTimeout(() => {
        observer.next([
          {name: 'Completed Template(s)'},
          {name: 'New Template'},
        ]);
      }, 1000);
    });

    if(this.storage.get("copy_fpc_cr")){
      this.changerequest=this.storage.get("copy_fpc_cr");
      this.selectedCr = this.changerequest[0];
      this.isCRLoaded=true;
    } else {
      this.loading = true;
      console.log('loaded from api');
      this.productservice.fetchChangeRequests().subscribe(
        data => {
          this.changerequest = data;
          this.storage.set("copy_fpc_cr",this.changerequest);
          this.selectedCr = this.changerequest[0];
          this.isCRLoaded=true;
          this.loading=!(this.isSitesLoaded&&this.isCRLoaded);
        });
    }

    if(this.storage.get("copy_fpc_sites")){
      this.sites=this.storage.get("copy_fpc_sites");
      this.selectedSite = this.sites[0];
      this.isSitesLoaded=true;
    } else{
      this.loading = true;
      this.productservice.fetchSitesOptions().subscribe(
        data => {
          this.sites = data;
          this.storage.set("copy_fpc_sites",this.sites);
          this.selectedSite = this.sites[0];
          this.isSitesLoaded=true;
          this.loading=!(this.isSitesLoaded&&this.isCRLoaded);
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
      old_fpp_gcas: [{value: '', disabled: false}, Validators.required],
      change_request: [{value: '', disabled: false}, Validators.required],
      old_fpp_revision: [{value: '', disabled: false}, Validators.required],
      new_fpp_gcas: [{value: '', disabled: false}, Validators.required],
      new_fpp_revision: [{value: '', disabled: false}, Validators.required],
      is_old_fpp_in_controlled_release: [{value: '', disabled: false}, Validators.required],
      is_new_fpp_in_controlled_release: [{value: '', disabled: false}, Validators.required],
      category: [{value: '', disabled: false}],
      old_fpp_nexus_product_version: [{value: '', disabled: false}],
      ou: [{value: '', disabled: false}, Validators.required],
      new_fpp_final_status: [{value: '', disabled: false}, Validators.required],
      department: [{value: '', disabled: false}, Validators.required],
      created_by: this.productservice.username,
      site: [{value: '', disabled: false}, Validators.required]
    });
    if(this.router.url == '/home/fpc/fpc-template-single/completed-templates'){
      this.selectedtab=0;
    } else {
      this.selectedtab=1;
    }
    for(var i=1;i<=100;i++){
      if(i<10){
        this.newFPPRevision.push({id:i,value:'00'+i});
        this.oldFPPRevision.push({id:i,value:'00'+i});
      } else if(i<100) {
        this.newFPPRevision.push({id:i,value:'0'+i});
        this.oldFPPRevision.push({id:i,value:'0'+i});
      } else{
        this.newFPPRevision.push({id:i,value:i});
        this.oldFPPRevision.push({id:i,value:i});
      }
    }
    for(var i=1;i<=76;i++){
      if(i<10){
        this.oldFppNexusProductVersionList.push({id:i,value:'00'+i});
      } else{
        this.oldFppNexusProductVersionList.push({id:i,value:'0'+i});
      }
    }
    this.isNewTemplateDataLoaded=true;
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
  isInvalidLengthForGCAS(form :FormGroup,paramname: string){
    var resp=false;
    var defaultResp=(form.controls[paramname].invalid && form.controls[paramname].touched
      && form.controls[paramname].errors!.required)
    if(paramname === 'old_fpp_gcas' && this.oldFppGcas!=null && this.oldFppGcas.length<8){
      resp=false;
    } else if(paramname === 'new_fpp_gcas' && this.newFppGcas!=null && this.newFppGcas.length<8){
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
  isInvalidDropDown(form :FormGroup,paramname: string){
    var resp=false;
    var defaultResp=(form.controls[paramname].invalid && form.controls[paramname].touched && form.controls[paramname].errors!.required);
    if((paramname === 'cr' || paramname === 'change_request') && this.isCRLoaded){
      resp = this.changerequest.result.indexOf(this.selectedCr)> -1
    } else if(paramname === 'site' && this.isSitesLoaded){
      resp = this.sites.result.indexOf(this.selectedSite)> -1
    } else if(paramname === 'old_fpp_revision'){
      resp = this.oldFPPRevision.indexOf(this.selectedOldFppRevision)> -1
    } else if(paramname === 'new_fpp_revision'){
      resp = this.newFPPRevision.indexOf(this.selectedNewFppRevision)> -1
    } else if(paramname === 'new_fpp_final_status'){
      resp = this.fppFinalVersionStatus.indexOf(this.selectedFppFinalVersionStatus)> -1
    } else if(paramname === 'is_old_fpp_in_controlled_release'){
      resp = this.isOldFppControlledRelease.indexOf(this.selectedOldFppControlledRelease)> -1
    } else if(paramname === 'ou'){
      resp = this.ouOptions.indexOf(this.selectedOUOptions)> -1
    } else if(paramname === 'is_new_fpp_in_controlled_release'){
      resp = this.isNewFppControlledRelease.indexOf(this.selectedNewFppControlledRelease)> -1
    } else if(paramname === 'old_fpp_nexus_product_version' ) {
      resp = this.oldFppNexusProductVersionList.indexOf(this.selectedOldFppNexusProductVersion)> -1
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
          this.productservice.fpcupload(this.files[0].file, this.selectedCr, this.storage.get('username'), this.res.site,"1", this.templateName).subscribe(
            data => {
              this.loading = false;
              this.response = data;
              //send api request to trigger:-
              this.productservice.triggerFPCRun(this.response.filename).subscribe(data => { console.log(data); });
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
                  this.selectedSite='';
                  this.selectedCr='';
                  this.templateName='';
                  this.router.navigate(['/home/fpc/previous-runs']);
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
        this.body.new_fpp_revision =this.selectedNewFppRevision.value;
        this.body.old_fpp_revision = this.selectedOldFppRevision.value;
        this.body.ou=this.selectedOUOptions.value;
        this.body.new_fpp_final_status = this.selectedFppFinalVersionStatus.value;
        this.body.is_new_fpp_in_controlled_release=this.selectedNewFppControlledRelease.value;
        this.body.is_old_fpp_in_controlled_release=this.selectedOldFppControlledRelease.value;
        this.body.old_fpp_nexus_product_version=this.selectedOldFppNexusProductVersion.value;
        this.body.created_by = this.storage.get("username");
        this.body.department = this.selectedSite
          this.productservice.fpc(this.body).subscribe(
            data => {
              console.log('successfully uploaded single item')
              this.response=data;
              this.productservice.triggerFPCRun(this.response.filename).subscribe(data => { console.log(data); });
              this.loading = false;
              const dialogRef = this.dialog.open(ConfirmationDialog,{ disableClose: true });
              dialogRef.componentInstance.title=this.SingleItemConfirmationTitle;
              dialogRef.componentInstance.msg=this.SingleItemMsg+' : '+this.response.filename;;
              dialogRef.afterClosed().subscribe(result => {
                if (result == true) {
                  console.log('---> File uploaded and clicked ok');
                  this.NewTemplate.value.new_fpp_gcas = '';
                  this.NewTemplate.value.old_fpp_gcas = '';
                  this.NewTemplate.value.old_fpp_revision = '';
                  this.NewTemplate.value.new_fpp_revision = '';
                  this.NewTemplate.value.change_request = '';
                  this.NewTemplate.value.is_old_fpp_in_controlled_release = '';
                  this.NewTemplate.value.is_new_fpp_in_controlled_release = '';
                  this.NewTemplate.value.ou = '';
                  this.NewTemplate.value.new_fpp_final_status = '';
                  this.NewTemplate.value.site = '';
                  this.NewTemplate.value.title='';

                  this.selectedNewFppRevision='';
                  this.selectedOldFppRevision='';
                  this.selectedOUOptions='';
                  this.selectedFppFinalVersionStatus='';
                  this.selectedSite='';
                  this.selectedCr='';
                  this.selectedOldFppControlledRelease='';
                  this.selectedNewFppControlledRelease='';
                  this.title='';
                  this.newFppGcas='';
                  this.oldFppGcas='';
                  this.category='';
                  this.selectedOldFppNexusProductVersion='';
                  this.router.navigate(['/home/fpc/previous-runs']);
                }
              });
            }, error => {
              this.res=error.error;
              console.log(error.error);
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
    resp=this.checkForParamError(resp,error,"old_fpp_gcas");
    resp=this.checkForParamError(resp,error,"change_request");
    resp=this.checkForParamError(resp,error,"old_fpp_revision");
    resp=this.checkForParamError(resp,error,"new_fpp_gcas");
    resp=this.checkForParamError(resp,error,"is_old_fpp_in_controlled_release");
    resp=this.checkForParamError(resp,error,"is_new_fpp_in_controlled_release");
    resp=this.checkForParamError(resp,error,"ou");
    resp=this.checkForParamError(resp,error,"new_fpp_final_status");
    resp=this.checkForParamError(resp,error,"department");
    resp=this.checkForParamError(resp,error,"created_by");
    resp=this.checkForParamError(resp,error,"site");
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
        this.NewTemplate.value.old_fpp_gcas == null || this.NewTemplate.value.old_fpp_gcas == '' ||
        this.isInvalidLengthForGCAS(this.NewTemplate,'old_fpp_gcas') ||
        this.NewTemplate.value.new_fpp_gcas == null || this.NewTemplate.value.new_fpp_gcas == '' ||
        this.isInvalidLengthForGCAS(this.NewTemplate,'new_fpp_gcas') ||
        this.NewTemplate.value.old_fpp_revision == null || this.NewTemplate.value.old_fpp_revision == '' ||
        this.isInvalidDropDown(this.NewTemplate,'old_fpp_revision') ||
        this.NewTemplate.value.new_fpp_revision == null || this.NewTemplate.value.new_fpp_revision == '' ||
        this.isInvalidDropDown(this.NewTemplate,'new_fpp_revision') ||
        this.NewTemplate.value.new_fpp_final_status == null || this.NewTemplate.value.new_fpp_final_status == '' ||
        this.isInvalidDropDown(this.NewTemplate,'new_fpp_final_status') ||
        this.NewTemplate.value.site == null || this.NewTemplate.value.site == '' ||
        this.isInvalidDropDown(this.NewTemplate,'site') ||
        this.NewTemplate.value.change_request == null || this.NewTemplate.value.change_request == '' ||
        this.isInvalidDropDown(this.NewTemplate,'change_request') ||
        this.NewTemplate.value.is_old_fpp_in_controlled_release == null || this.NewTemplate.value.is_old_fpp_in_controlled_release == '' ||
        this.isInvalidDropDown(this.NewTemplate,'is_old_fpp_in_controlled_release') ||
        this.NewTemplate.value.is_new_fpp_in_controlled_release == null || this.NewTemplate.value.is_new_fpp_in_controlled_release == '' ||
        this.isInvalidDropDown(this.NewTemplate,'is_new_fpp_in_controlled_release') ||
        this.NewTemplate.value.ou == null || this.NewTemplate.value.ou == '' ||
        this.isInvalidDropDown(this.NewTemplate,'ou')
      ) {
        this.isValidated = false;
        return false;
      } else {
        this.isValidated = true;
        return true;
      }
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
      this.productservice.fpcupload(this.files[0].file, this.selectedCr, this.storage.get('username'), this.selectedSite, "0", this.templateName).subscribe(
        data => {
          this.loading = false;
          const dialogRef = this.dialog.open(ConfirmationDialog,{ disableClose: true });
          dialogRef.componentInstance.title=this.validationConfirmationTitle;
          dialogRef.componentInstance.msg=this.validationMsg;
          dialogRef.afterClosed().subscribe(result => {
            if (result == true) {
              this.response = data;
              //hasErrors
                if(this.response.hasOwnProperty("errors")==true &&
                  (this.response.errors.hasOwnProperty("null_errors")==true ||
                    this.response.errors.hasOwnProperty("length_errors")==true ||
                    this.response.errors.hasOwnProperty("membership_errors")==true ||
                    this.response.errors.hasOwnProperty("equality_errors")==true ||
                    this.response.errors.hasOwnProperty("uniqueness_error")==true)) {
                  this.hasErrors = true;
                }
                if(this.hasErrors) {
                  /* Null Errors */
                  if (this.response.errors.hasOwnProperty("null_errors") == true) {
                    this.null_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.null_errors, "title", this.titleError,this.null_errors_arr, "Title");
                    this.newFppGcasError = this.fetchData(this.response.errors.null_errors, "new_fpp_gcas", this.newFppGcasError,this.null_errors_arr, "New FPP GCAS");
                    this.oldFppGcasError = this.fetchData(this.response.errors.null_errors, "old_fpp_gcas", this.oldFppGcasError,this.null_errors_arr, "Old FPP GCAS");
                    this.isNewFppControlledReleaseError = this.fetchData(this.response.errors.null_errors, "is_new_fpp_in_controlled_release", this.isNewFppControlledReleaseError,this.null_errors_arr, "New Controlled");
                    this.isOldFppControlledReleaseError = this.fetchData(this.response.errors.null_errors, "is_old_fpp_in_controlled_release", this.isOldFppControlledReleaseError,this.null_errors_arr, "Old Controlled");
                    this.categoryError = this.fetchData(this.response.errors.null_errors, "category", this.categoryError,this.null_errors_arr,"Category");
                    this.oldFppNxsVersionError = this.fetchData(this.response.errors.null_errors, "old_fpp_nexus_product_version", this.oldFppNxsVersionError,this.null_errors_arr,"Old FPP Nexus Version");
                    this.changeRequestError = this.fetchData(this.response.errors.null_errors, "change_request", this.changeRequestError,this.null_errors_arr,"Change Request");
                    this.createdByError = this.fetchData(this.response.errors.null_errors, "created_by", this.createdByError,this.null_errors_arr,"Created By");
                    this.departmentError = this.fetchData(this.response.errors.null_errors, "department", this.departmentError,this.null_errors_arr, "Department");
                    this.newFppRevisionError = this.fetchData(this.response.errors.null_errors, "new_fpp_revision", this.newFppRevisionError,this.null_errors_arr, "New FPP Revision");
                    this.ouError = this.fetchData(this.response.errors.null_errors, "ou", this.ouError,this.null_errors_arr, "OU");
                    this.automationStatusError = this.fetchData(this.response.errors.null_errors, "automation_status", this.automationStatusError,this.null_errors_arr, "Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.null_errors, "automation_details", this.automationDetailsError,this.null_errors_arr, "Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.null_errors, "target_environment", this.targetEnvironmentError,this.null_errors_arr, "Target Env");
                    //this.startAutomationError = this.fetchData(this.response.errors.null_errors, "start_automation", this.startAutomationError,this.null_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.null_errors, "template_version", this.templateVersionError,this.null_errors_arr, "Template Version");
                    this.newFppFinaleStatusError = this.fetchData(this.response.errors.null_errors, "new_fpp_final_status", this.newFppFinaleStatusError,this.null_errors_arr, "New FPP Status");
                  }
                  /* Length Errors */
                  if (this.response.errors.hasOwnProperty("length_errors") == true) {
                    this.length_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.length_errors, "title", this.titleError,this.length_errors_arr,"Title");
                    this.newFppGcasError = this.fetchData(this.response.errors.length_errors, "new_fpp_gcas", this.newFppGcasError,this.length_errors_arr, "New FPP GCAS");
                    this.oldFppGcasError = this.fetchData(this.response.errors.length_errors, "old_fpp_gcas", this.oldFppGcasError,this.length_errors_arr, "Old FPP GCAS");
                    this.isNewFppControlledReleaseError = this.fetchData(this.response.errors.length_errors, "is_new_fpp_in_controlled_release", this.isNewFppControlledReleaseError,this.length_errors_arr,"New Controlled");
                    this.isOldFppControlledReleaseError = this.fetchData(this.response.errors.length_errors, "is_old_fpp_in_controlled_release", this.isOldFppControlledReleaseError,this.length_errors_arr, "Old Controlled");
                    this.categoryError = this.fetchData(this.response.errors.length_errors, "category", this.categoryError,this.length_errors_arr,"Category");
                    this.oldFppNxsVersionError = this.fetchData(this.response.errors.length_errors, "old_fpp_nexus_product_version", this.oldFppNxsVersionError,this.length_errors_arr,"Old FPP Nexus Version");
                    this.changeRequestError = this.fetchData(this.response.errors.length_errors, "change_request", this.changeRequestError,this.length_errors_arr,"Change Request");
                    this.createdByError = this.fetchData(this.response.errors.length_errors, "created_by", this.createdByError,this.length_errors_arr,"Created By");
                    this.departmentError = this.fetchData(this.response.errors.length_errors, "department", this.departmentError,this.length_errors_arr, "Department");
                    this.newFppRevisionError = this.fetchData(this.response.errors.length_errors, "new_fpp_revision", this.newFppRevisionError,this.length_errors_arr, "New FPP Revision");
                    this.ouError = this.fetchData(this.response.errors.length_errors, "ou", this.ouError,this.length_errors_arr,"OU");
                    this.automationStatusError = this.fetchData(this.response.errors.length_errors, "automation_status", this.automationStatusError,this.length_errors_arr, "Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.length_errors, "automation_details", this.automationDetailsError,this.length_errors_arr,"Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.length_errors, "target_environment", this.targetEnvironmentError,this.length_errors_arr,"Target Env");
                    //this.startAutomationError = this.fetchData(this.response.errors.length_errors, "start_automation", this.startAutomationError,this.length_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.length_errors, "template_version", this.templateVersionError,this.length_errors_arr, "Target Version");
                    this.newFppFinaleStatusError = this.fetchData(this.response.errors.length_errors, "new_fpp_final_status", this.newFppFinaleStatusError,this.length_errors_arr, "New FPP Status");
                  }
                  /* membership_errors */
                  if (this.response.errors.hasOwnProperty("membership_errors") == true) {
                    this.membership_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.membership_errors, "title", this.titleError, this.membership_errors_arr,"Title");
                    this.newFppGcasError = this.fetchData(this.response.errors.membership_errors, "new_fpp_gcas", this.newFppGcasError, this.membership_errors_arr, "New FPP GCAS");
                    this.oldFppGcasError = this.fetchData(this.response.errors.membership_errors, "old_fpp_gcas", this.oldFppGcasError, this.membership_errors_arr, "Old FPP GCAS");
                    this.isNewFppControlledReleaseError = this.fetchData(this.response.errors.membership_errors, "is_new_fpp_in_controlled_release", this.isNewFppControlledReleaseError, this.membership_errors_arr, "New Controlled");
                    this.isOldFppControlledReleaseError = this.fetchData(this.response.errors.membership_errors, "is_old_fpp_in_controlled_release", this.isOldFppControlledReleaseError, this.membership_errors_arr, "Old Controlled");
                    this.categoryError = this.fetchData(this.response.errors.membership_errors, "category", this.categoryError, this.membership_errors_arr,"Category");
                    this.oldFppNxsVersionError = this.fetchData(this.response.errors.membership_errors, "old_fpp_nexus_product_version", this.oldFppNxsVersionError,this.membership_errors_arr,"Old FPP Nexus Version");
                    this.changeRequestError = this.fetchData(this.response.errors.membership_errors, "change_request", this.changeRequestError, this.membership_errors_arr,"Change Request");
                    this.createdByError = this.fetchData(this.response.errors.membership_errors, "created_by", this.createdByError, this.membership_errors_arr, "Created By");
                    this.departmentError = this.fetchData(this.response.errors.membership_errors, "department", this.departmentError, this.membership_errors_arr, "Department");
                    this.newFppRevisionError = this.fetchData(this.response.errors.membership_errors, "new_fpp_revision", this.newFppRevisionError, this.membership_errors_arr, "New FPP Revision");
                    this.ouError = this.fetchData(this.response.errors.membership_errors, "ou", this.ouError, this.membership_errors_arr,"OU");
                    this.automationStatusError = this.fetchData(this.response.errors.membership_errors, "automation_status", this.automationStatusError, this.membership_errors_arr,"Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.membership_errors, "automation_details", this.automationDetailsError, this.membership_errors_arr,"Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.membership_errors, "target_environment", this.targetEnvironmentError, this.membership_errors_arr, "Target Env");
                    //this.startAutomationError = this.fetchData(this.response.errors.membership_errors, "start_automation", this.startAutomationError, this.membership_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.membership_errors, "template_version", this.templateVersionError, this.membership_errors_arr, "Target Version");
                    this.newFppFinaleStatusError = this.fetchData(this.response.errors.membership_errors, "new_fpp_final_status", this.newFppFinaleStatusError, this.membership_errors_arr, "New FPP Status");
                  }
                  /* equality_errors */
                  if (this.response.errors.hasOwnProperty("equality_errors") == true) {
                    this.equality_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.equality_errors, "title", this.titleError,this.equality_errors_arr,"Title");
                    this.newFppGcasError = this.fetchData(this.response.errors.equality_errors, "new_fpp_gcas", this.newFppGcasError,this.equality_errors_arr, "New FPP GCAS");
                    this.oldFppGcasError = this.fetchData(this.response.errors.equality_errors, "old_fpp_gcas", this.oldFppGcasError,this.equality_errors_arr, "Old FPP GCAS");
                    this.isNewFppControlledReleaseError = this.fetchData(this.response.errors.equality_errors, "is_new_fpp_in_controlled_release", this.isNewFppControlledReleaseError,this.equality_errors_arr, "New Controlled");
                    this.isOldFppControlledReleaseError = this.fetchData(this.response.errors.equality_errors, "is_old_fpp_in_controlled_release", this.isOldFppControlledReleaseError,this.equality_errors_arr, "Old Controlled");
                    this.categoryError = this.fetchData(this.response.errors.equality_errors, "category", this.categoryError,this.equality_errors_arr,"Category");
                    this.oldFppNxsVersionError = this.fetchData(this.response.errors.equality_errors, "old_fpp_nexus_product_version", this.oldFppNxsVersionError,this.equality_errors_arr,"Old FPP Nexus Version");
                    this.changeRequestError = this.fetchData(this.response.errors.equality_errors, "change_request", this.changeRequestError,this.equality_errors_arr,"Change Request");
                    this.createdByError = this.fetchData(this.response.errors.equality_errors, "created_by", this.createdByError,this.equality_errors_arr,"Created By");
                    this.departmentError = this.fetchData(this.response.errors.equality_errors, "department", this.departmentError,this.equality_errors_arr, "Department");
                    this.newFppRevisionError = this.fetchData(this.response.errors.equality_errors, "new_fpp_revision", this.newFppRevisionError,this.equality_errors_arr, "New FPP Revision");
                    this.ouError = this.fetchData(this.response.errors.equality_errors, "ou", this.ouError,this.equality_errors_arr,"OU");
                    this.automationStatusError = this.fetchData(this.response.errors.equality_errors, "automation_status", this.automationStatusError,this.equality_errors_arr,"Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.equality_errors, "automation_details", this.automationDetailsError,this.equality_errors_arr,"Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.equality_errors, "target_environment", this.targetEnvironmentError,this.equality_errors_arr, "Target Env");
                    //this.startAutomationError = this.fetchData(this.response.errors.equality_errors, "start_automation", this.startAutomationError,this.equality_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.equality_errors, "template_version", this.templateVersionError,this.equality_errors_arr, "Target Version");
                    this.newFppFinaleStatusError = this.fetchData(this.response.errors.equality_errors, "new_fpp_final_status", this.newFppFinaleStatusError,this.equality_errors_arr, "New FPP Status");
                  }
                  /* uniqueness_error */
                  if (this.response.errors.hasOwnProperty("uniqueness_error") == true) {
                    this.uniqueness_errors_arr=new Array<string>;
                    this.titleError = this.fetchData(this.response.errors.uniqueness_error, "title", this.titleError,this.uniqueness_errors_arr,"Title");
                    this.newFppGcasError = this.fetchData(this.response.errors.uniqueness_error, "new_fpp_gcas", this.newFppGcasError,this.uniqueness_errors_arr, "New FPP GCAS");
                    this.oldFppGcasError = this.fetchData(this.response.errors.uniqueness_error, "old_fpp_gcas", this.oldFppGcasError,this.uniqueness_errors_arr, "Old FPP GCAS");
                    this.isNewFppControlledReleaseError = this.fetchData(this.response.errors.uniqueness_error, "is_new_fpp_in_controlled_release", this.isNewFppControlledReleaseError,this.uniqueness_errors_arr,"New Controlled");
                    this.isOldFppControlledReleaseError = this.fetchData(this.response.errors.uniqueness_error, "is_old_fpp_in_controlled_release", this.isOldFppControlledReleaseError,this.uniqueness_errors_arr,"Old Controlled");
                    this.categoryError = this.fetchData(this.response.errors.uniqueness_error, "category", this.categoryError,this.uniqueness_errors_arr, "Category");
                    this.oldFppNxsVersionError = this.fetchData(this.response.errors.uniqueness_errors, "old_fpp_nexus_product_version", this.oldFppNxsVersionError,this.uniqueness_errors_arr,"Old FPP Nexus Version");
                    this.changeRequestError = this.fetchData(this.response.errors.uniqueness_error, "change_request", this.changeRequestError,this.uniqueness_errors_arr,"Change Request");
                    this.createdByError = this.fetchData(this.response.errors.uniqueness_error, "created_by", this.createdByError,this.uniqueness_errors_arr,"Created By");
                    this.departmentError = this.fetchData(this.response.errors.uniqueness_error, "department", this.departmentError,this.uniqueness_errors_arr, "Department");
                    this.newFppRevisionError = this.fetchData(this.response.errors.uniqueness_error, "new_fpp_revision", this.newFppRevisionError,this.uniqueness_errors_arr, "New FPP Revision");
                    this.ouError = this.fetchData(this.response.errors.uniqueness_error, "ou", this.ouError,this.uniqueness_errors_arr,"OU");
                    this.automationStatusError = this.fetchData(this.response.errors.uniqueness_error, "automation_status", this.automationStatusError,this.uniqueness_errors_arr,"Automation Status");
                    this.automationDetailsError = this.fetchData(this.response.errors.uniqueness_error, "automation_details", this.automationDetailsError,this.uniqueness_errors_arr,"Automation Details");
                    this.targetEnvironmentError = this.fetchData(this.response.errors.uniqueness_error, "target_environment", this.targetEnvironmentError,this.uniqueness_errors_arr, "Target Env");
                    //this.startAutomationError = this.fetchData(this.response.errors.uniqueness_error, "start_automation", this.startAutomationError,this.uniqueness_errors_arr);
                    this.templateVersionError = this.fetchData(this.response.errors.uniqueness_error, "template_version", this.templateVersionError,this.uniqueness_errors_arr, "Target Version");
                    this.newFppFinaleStatusError = this.fetchData(this.response.errors.uniqueness_error, "new_fpp_final_status", this.newFppFinaleStatusError,this.uniqueness_errors_arr, "New FPP Status");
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

  selectTab($event: any) : void{
    this.selectedtab = $event.index;
    if(this.selectedtab==0){
      this.router.navigate(['/home/fpc/fpc-template-single/completed-templates']);
    }
    else {
      this.router.navigate(['/home/fpc/fpc-template-single/new-template']);
    }
  }
  getClass(column: string, index: number) {
    var arr: Array<number>;
    if(column === 'title'){
      arr=this.titleError;
    } else if(column === 'new_fpp_gcas'){
      arr=this.newFppGcasError;
    } else if(column === 'old_fpp_gcas'){
      arr=this.oldFppGcasError;
    } else if(column === 'is_new_fpp_in_controlled_release'){
      arr=this.isNewFppControlledReleaseError;
    } else if(column === 'is_old_fpp_in_controlled_release'){
      arr=this.isOldFppControlledReleaseError;
    } else if(column === 'category'){
      arr=this.categoryError;
    } else if(column='old_fpp_nexus_product_version'){
      arr=this.oldFppNxsVersionError;
    } else if(column === 'change_request'){
      arr=this.changeRequestError;
    } else if(column === 'created_by'){
      arr=this.createdByError;
    } else if(column === 'new_fpp_revision'){
      arr=this.newFppRevisionError;
    } else if(column === 'old_fpp_revision'){
      arr=this.oldFppRevisionError;
    } else if(column === 'ou'){
      arr=this.ouError;
    } else if(column === 'automation_status'){
      arr=this.automationStatusError;
    } else if(column === 'automation_details'){
      arr=this.automationDetailsError;
    } else if(column === 'target_environment'){
      arr=this.targetEnvironmentError;
    } else if(column === 'template_name'){
      arr=this.templateNameError;
    } else if(column === 'template_version'){
      arr=this.templateVersionError;
    } else if(column === 'new_fpp_final_status'){
      arr=this.newFppFinaleStatusError;
    } else if(column === 'department'){
      arr=this.departmentError;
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
