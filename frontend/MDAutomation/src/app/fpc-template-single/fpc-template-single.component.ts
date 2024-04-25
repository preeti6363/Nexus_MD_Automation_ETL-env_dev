import {Component, Inject} from '@angular/core';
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

export interface DialogData {
  name: string;
}
@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  res: any;
  name: string;
  public CompletedTemplate: FormGroup;
  public NewTemplate: FormGroup;
  isDisabled=false;
  isValidated=false;
  files: FileHandle[] = [];
  fileInfo: string;
  changerequest:any;
  selectedCr:any;
  sites:any;
  selectedSite:any;
  isCRLoaded:boolean;
  isSitesLoaded:boolean;
  loading = false;
  selectedtab = 0;
  file: File; // Variable to store file
  shortLink: string = "";

  ngOnInit(): void{
    this.loading = true;
    this.productservice.fetchChangeRequests().subscribe(
      data => {
        this.changerequest = data;
        this.selectedCr = this.changerequest[0];
        this.isCRLoaded=true;
        this.loading=!(this.isSitesLoaded&&this.isCRLoaded);
      });
    this.productservice.fetchSitesOptions().subscribe(
      data => {
        this.sites = data;
        this.selectedSite = this.sites[0];
        this.isSitesLoaded=true;
        this.loading=!(this.isSitesLoaded&&this.isCRLoaded);
      });
  }
  constructor(private sanitizer: DomSanitizer, public dialog: MatDialog,public productservice: ProductService,  private formBuilder: FormBuilder) {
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
      oldFppRevision: [{value: '', disabled: false}, Validators.required],
      newFppGcas: [{value: '', disabled: false}, Validators.required],
      newFppRevision: [{value: '', disabled: false}, Validators.required],
      oldControlled: [{value: '', disabled: false}, Validators.required]
    });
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
      const dialogRef = this.dialog.open(UploadConfirmationDialog);

      dialogRef.afterClosed().subscribe(result => {
        if(result==true){
          console.log("Upload file from tab"+this.selectedtab);
          if(this.selectedtab == 0){
            this.res = this.CompletedTemplate.value;
            this.loading=true;
            this.productservice.fpcupload(this.files[0], this.res.cr, this.productservice.username, this.res.site).subscribe(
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

    } else {
      console.log("File upload");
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
    this.isValidated=true;
  }
  selectTab($event: any) : void{
    this.selectedtab = $event.index;
  }

  onUpload() {
    this.loading = !this.loading;
    this.productservice.fpcupload(this.files[0], this.selectedCr, this.productservice.username, this.selectedSite).subscribe(
      data => {
        console.log(data)
        this.loading=false;
      });
  }
  onChange(event: any) {
    this.file = event.target.files[0];
  }
}

@Component({
  selector: 'upload-confirmation-dialog',
  templateUrl: 'upload-confirmation-dialog.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule]
})
export class UploadConfirmationDialog {}
