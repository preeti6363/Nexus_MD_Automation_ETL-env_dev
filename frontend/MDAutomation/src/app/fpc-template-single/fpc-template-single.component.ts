import {Component, Inject} from '@angular/core';
import {FormGroup, FormsModule} from '@angular/forms';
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

export interface DialogData {
  animal: string;
  name: string;
}
@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  animal: string;
  name: string;
  public CompletedTemplate: FormGroup;
  isDisabled=false;
  isValidated=false;
  files: FileHandle[] = [];
  fileInfo: string;

  constructor(private sanitizer: DomSanitizer, public dialog: MatDialog) { }

  filesDropped(files: FileHandle[]): void {
    console.log("file uploaded")
    this.files = files;
  }
  removeFile(filename: String): void {
    console.log("remove file "+filename);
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

    //
    /**
     * Format the size to a human readable string
     *
     * @param bytes
     * @returns the formatted string e.g. `105 kB` or 25.6 MB
     */
    /*
    function formatBytes(bytes: number): string {
      const UNITS = ['Bytes', 'kB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
      const factor = 1024;
      let index = 0;

      while (bytes >= factor) {
        bytes /= factor;
        index++;
      }
      return `${parseFloat(bytes.toFixed(2))} ${UNITS[index]}`;
    }*/
  }
  onSubmit() {
    if(!this.isValidated){
      const dialogRef = this.dialog.open(UploadConfirmationDialog);

      dialogRef.afterClosed().subscribe(result => {
        console.log(`Dialog result: ${result}`);
        if(result==true){
          console.log("Upload file");
        } else {
          console.log("Wait for Validation");
        }
      });

    } else {
      console.log("File upload");
    }
  }
  validationEnabled(): boolean{
    if(this.files.length == 0){
      return false;
    } else {
      return true;
    }
  }
  validate(): void{
    console.log("validate");
    this.isValidated=true;
  }
}

@Component({
  selector: 'upload-confirmation-dialog',
  templateUrl: 'upload-confirmation-dialog.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule]
})
export class UploadConfirmationDialog {}
