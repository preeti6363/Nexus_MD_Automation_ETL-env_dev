import {AfterViewInit, ChangeDetectorRef, Component, Inject, ViewChild} from '@angular/core';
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
import {Observable, Observer} from 'rxjs';
import {fpc, previousRuns, ResponseRows, UploadResponse} from '../model/body';
import uploadResponse from './uploadResponse.json';
import {MatTableDataSource} from '@angular/material/table';
import {MatSort} from '@angular/material/sort';

export interface DialogData {
  name: string;
}
@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  displayedColumns: string[] = ['title', 'new_fpp_gcas', 'new_fpp_revision', 'is_new_fpp_in_controlled_release', 'created', 'status', 'details'];
  public dataSource:any;
  body: fpc;
  hasErrors: boolean;
  res: any;
  name: string;
  public CompletedTemplate: FormGroup;
  public NewTemplate: FormGroup;
  isDisabled=false;
  isValidated=false;
  isValidateInProcess=false;
  files: FileHandle[] = [];
  fileInfo: string;
  changerequest:any;
  newFppGcas:any;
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
  newFPPRevision: any = [];
  oldFPPRevision: any = [];
  selectedOldFppRevision: any;
  selectedNewFppRevision: any;
  asyncTabs: Observable<DialogData[]>;

  @ViewChild(MatSort, { static: true }) sort: MatSort;
  ngOnInit(): void{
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
      console.log(this.changerequest);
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
      old_fpp_revision: this.isOldFppControlledRelease,
      new_fpp_gcas: [{value: '', disabled: false}, Validators.required],
      new_fpp_revision: this.isNewFppControlledRelease,
      is_old_fpp_in_controlled_release: this.selectedOldFppControlledRelease,
      is_new_fpp_in_controlled_release: this.selectedNewFppControlledRelease,
      category: [{value: '', disabled: false}, Validators.required],
      ou: this.selectedOUOptions,
      new_fpp_final_status: this.selectedFppFinalVersionStatus,
      department: this.selectedSiteFpc,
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
    this.isNewTemplateDataLoaded=true;
  }

  filesDropped(files: FileHandle[]): void {
    this.files = files;
  }
  removeFile(filename: String): void {
    this.files.pop();
    this.isValidated=false;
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
  onSubmit() {
    if(!this.isValidated){
      /*const dialogRef = this.dialog.open(UploadConfirmationDialog);

      dialogRef.afterClosed().subscribe(result => {
        if(result==true){
          if(this.selectedtab == 0){
            this.res = this.CompletedTemplate.value;
            this.loading=true;
            this.productservice.fpcupload(this.files[0].file, this.res.cr, this.storage.get('userid'), this.res.site).subscribe(
              data => {
                console.log(data)
                this.loading=false;
              });
          } else {

          }
        } else {
          console.log("Wait for Validation");
        }
      });
    */
      console.log("is not validated");
    } else {
      console.log("File upload");
      if(this.selectedtab == 0){
        this.res = this.CompletedTemplate.value;
        this.loading=true;
        this.productservice.fpcupload(this.files[0].file, this.res.cr, this.storage.get('userid'), this.res.site).subscribe(
          data => {
            console.log(data)
            this.loading=false;
          });
      } else {
        this.body=this.NewTemplate.value;
        this.body.new_fpp_revision =this.selectedNewFppRevision;
        this.body.old_fpp_revision = this.selectedOldFppRevision;
        this.body.ou=this.selectedOUOptions;
        this.body.new_fpp_final_status = this.selectedFppFinalVersionStatus;
        this.body.created_by = this.storage.get("userid");
        this.body.department = this.selectedSite

        this.productservice.fpc(this.body).subscribe(
          data => {
            console.log(data)
            this.loading=false;
          });
      }
    }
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
       && this.CompletedTemplate.value.templateName!=null){
       return true;
     } else {
       return false;
     }
    } else {
      if (this.NewTemplate.value.new_fpp_gcas == null || this.NewTemplate.value.new_fpp_gcas == '') {
        this.isValidated = false;
        return false;
      } else {
        this.isValidated = true;
        return true;
      }
    }
  }
  validate(): void{
    this.isValidateInProcess = true;
    setTimeout(() => {
      console.log('sleep');
      this.isValidateInProcess = false;
      //temp commentt
      // this.isValidated=true;

      this.hasErrors=true;
      this.dataSource = new MatTableDataSource(uploadResponse.data);
      this.dataSource.sort = this.sort;
      // And any other code that should run only after 5s
    }, 5000);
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
}

@Component({
  selector: 'upload-confirmation-dialog',
  templateUrl: 'upload-confirmation-dialog.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule]
})
export class UploadConfirmationDialog {}
