import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { DynamicDialogRef, DynamicDialogConfig } from 'primeng/dynamicdialog';
import { ButtonModule } from 'primeng/button';
import { ValidationErrorData } from './validation-error-data.interface';

@Component({
  selector: 'app-validation-error-dialog',
  standalone: true,
  imports: [
    CommonModule,
    ButtonModule
  ],
  templateUrl: './validation-error-dialog.component.html',
  styleUrls: ['./validation-error-dialog.component.css']
})
export class ValidationErrorDialogComponent {
  data: ValidationErrorData;

  constructor(
    public ref: DynamicDialogRef,
    public config: DynamicDialogConfig
  ) {
    this.data = this.config.data as ValidationErrorData;
  }

  onClose(): void {
    this.ref.close();
  }
}

