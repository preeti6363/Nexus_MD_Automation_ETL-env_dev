import { Component, OnDestroy, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Button } from 'primeng/button';
import { SelectItem } from 'primeng/api';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';

import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { MdDropdownComponent } from '../../../../shared/form/md-dropdown/md-dropdown.component';
import { FileDropAreaComponent } from '../../../../shared/file-drop-area';
import { UploadDatasetWorkflowFacade } from '../../../facade/upload-dataset-workflow.facade';
import { UploadDatasetFormModel } from '../../../models/dataset-upload-form.model';
import { buildUploadDatasetForm } from '../../../utils/upload-dataset-form.utils';

@Component({
  selector: 'app-upload-dataset',
  standalone: true,
  imports: [ReactiveFormsModule, MdTextFieldComponent, MdDropdownComponent, FileDropAreaComponent, Button],
  providers: [UploadDatasetWorkflowFacade],
  templateUrl: './upload-dataset.component.html',
  styleUrls: ['./upload-dataset.component.scss']
})
export class UploadDatasetComponent implements OnInit, OnDestroy {
  uploadForm!: FormGroup<UploadDatasetFormModel>;
  sites: SelectItem[] = [];
  savingUpload = false;
  fileValidationError: string | null = null;
  uploadErrorMessage: string | null = null;

  readonly acceptedFormats = ['.xlsx', '.xls', '.csv'];
  readonly maxFileSizeBytes = 25 * 1024 * 1024;

  get selectedFileName(): string | null {
    if (!this.uploadForm) {
      return null;
    }

    return this.uploadForm.controls.file.value?.name ?? null;
  }

  private readonly destroy$ = new Subject<void>();

  constructor(
    private readonly fb: FormBuilder,
    private readonly workflowFacade: UploadDatasetWorkflowFacade
  ) {}

  ngOnInit(): void {
    this.uploadForm = buildUploadDatasetForm(this.fb);
    this.bindWorkflowState();
    this.workflowFacade.loadSites();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  onFileSelected(file: File): void {
    this.fileValidationError = null;
    this.uploadErrorMessage = null;
    const fileControl = this.uploadForm.controls.file;
    fileControl.setValue(file);
    fileControl.markAsDirty();
    fileControl.updateValueAndValidity();
  }

  onFileValidationError(error: string | null): void {
    this.fileValidationError = error;
    this.uploadErrorMessage = error;
    const fileControl = this.uploadForm.controls.file;

    if (error) {
      fileControl.setValue(null);
      fileControl.setErrors({ invalidFile: true });
      fileControl.markAsTouched();
      return;
    }

    fileControl.updateValueAndValidity();
  }

  submitUpload(): void {
    if (this.uploadForm.invalid || this.fileValidationError) {
      this.uploadForm.markAllAsTouched();
      return;
    }

    const value = this.uploadForm.getRawValue();
    if (!value.file || !value.site) {
      this.uploadForm.markAllAsTouched();
      return;
    }

    this.workflowFacade.submitUpload({
      title: value.title,
      site: value.site,
      file: value.file
    });
  }

  private bindWorkflowState(): void {
    this.workflowFacade.sites$
      .pipe(takeUntil(this.destroy$))
      .subscribe((sites) => {
        this.sites = sites;
      });

    this.workflowFacade.loading$
      .pipe(takeUntil(this.destroy$))
      .subscribe((isLoading) => {
        this.savingUpload = isLoading;
      });

    this.workflowFacade.errorMessage$
      .pipe(takeUntil(this.destroy$))
      .subscribe((message) => {
        this.uploadErrorMessage = message;
        if (!message) {
          return;
        }

        const fileControl = this.uploadForm.controls.file;
        fileControl.setValue(null);
        fileControl.markAsTouched();
        fileControl.updateValueAndValidity();
      });

    this.workflowFacade.submitSuccess$
      .pipe(takeUntil(this.destroy$))
      .subscribe((isSuccess) => {
        if (!isSuccess) {
          return;
        }

        this.uploadForm.reset();
        this.fileValidationError = null;
        this.uploadErrorMessage = null;
        this.workflowFacade.resetState();
      });
  }
}

