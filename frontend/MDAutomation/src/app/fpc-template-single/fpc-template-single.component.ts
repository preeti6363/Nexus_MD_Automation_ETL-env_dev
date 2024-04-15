import { Component } from '@angular/core';
import {FormGroup} from '@angular/forms';

@Component({
  selector: 'app-fpc-template-single',
  templateUrl: './fpc-template-single.component.html',
  styleUrl: './fpc-template-single.component.css'
})
export class FpcTemplateSingleComponent {
  public CompletedTemplate: FormGroup;

  filesDropped(): void {

  }

  upload(): void {
    //get image upload file obj;
  }
  onSubmit() {}
}
