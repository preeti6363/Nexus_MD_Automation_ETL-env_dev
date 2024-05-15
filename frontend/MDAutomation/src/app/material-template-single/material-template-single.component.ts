import {AfterViewInit, ChangeDetectorRef, Component, Inject} from '@angular/core';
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

export interface DialogData {
  name: string;
}
@Component({
  selector: 'app-material-template-single',
  templateUrl: './material-template-single.component.html',
  styleUrl: './material-template-single.component.css'
})
export class MaterialTemplateSingleComponent {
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
  selectedCr:any;
  sites:any;
  selectedSite:any;
  isCRLoaded:boolean;
  isSitesLoaded:boolean;
  isNewTemplateDataLoaded:boolean;
  loading = false;
  selectedtab = 0;
  file: File; // Variable to store file
  shortLink: string = "";
  isNewFppControlledRelease = [
    { catalogname: 'Yes', value:'Yes'},
    { catalogname: 'No', value:'No'}
  ];
  isOldFppControlledRelease = [
    { catalogname: 'Yes', value:'Yes'},
    { catalogname: 'No', value:'No'}
  ];
  fppFinalVersionStatus = [
    { catalogname: 'P', value:'Provisional'},
    { catalogname: 'C', value:'Current'}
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
      this.changerequest=this.storage.get("copy_material_cr");
      console.log(this.changerequest);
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
        this.loading=!(this.isSitesLoaded&&this.isCRLoaded);
      });
    }

    if(this.storage.get("copy_material_sites")){
      this.sites=this.storage.get("copy_fpc_sites");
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
      oldFppGcas: [{value: '', disabled: false}, Validators.required],
      changeRequest: [{value: '', disabled: false}, Validators.required],
      oldFppRevision: this.isOldFppControlledRelease,
      newFppGcas: [{value: '', disabled: false}, Validators.required],
      newFppRevision: this.isNewFppControlledRelease,
      oldControlled: [{value: '', disabled: false}, Validators.required],
      category: [{value: '', disabled: false}, Validators.required]
    });
    if(this.router.url == '/home/material/material-template-single/completed-templates'){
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

      }
    }
  }
  validationEnabled(): boolean{
    if(this.selectedtab == 0) {
      if (this.files.length == 0) {
        return false;
      } else {
        return true;
      }
    } else {
      if(this.NewTemplate.value.newFppGcas==null || this.NewTemplate.value.newFppGcas==''){
        return false;
      } else {
        return true;
      }
    }
  }
  validate(): void{
    this.isValidateInProcess = true;
    setTimeout(() => {
      console.log('sleep');
      this.isValidateInProcess = false;
      this.isValidated=true;
      // And any other code that should run only after 5s
    }, 5000);
  }
  selectTab($event: any) : void{
    this.selectedtab = $event.index;
    if(this.selectedtab==0){
      this.router.navigate(['/home/material/material-template-single/completed-templates']);
    }
    else {
      this.router.navigate(['/home/material/material-template-single/new-template']);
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
