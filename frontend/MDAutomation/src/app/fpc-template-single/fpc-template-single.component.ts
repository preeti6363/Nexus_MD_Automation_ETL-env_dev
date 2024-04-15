import { Component } from '@angular/core';
import {FormGroup} from '@angular/forms';
import {FileHandle} from '../services/drag.dropdown';
import {DomSanitizer} from '@angular/platform-browser';

@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  public CompletedTemplate: FormGroup;
  isDisabled=false;
  isValidated=false;
  name = 'Angular 5';
  files: FileHandle[] = [];
  fileInfo: string;

  constructor(private sanitizer: DomSanitizer) { }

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
  onSubmit() {}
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
