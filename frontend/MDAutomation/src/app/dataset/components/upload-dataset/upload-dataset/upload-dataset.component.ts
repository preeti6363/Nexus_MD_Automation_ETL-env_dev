import { CommonModule } from '@angular/common';
import { Component, OnDestroy, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { Button } from 'primeng/button';
import { DialogModule } from 'primeng/dialog';
import { ProgressSpinnerModule } from 'primeng/progressspinner';
import { SelectItem } from 'primeng/api';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';

import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { MdDropdownComponent } from '../../../../shared/form/md-dropdown/md-dropdown.component';
import { FileDropAreaComponent } from '../../../../shared/file-drop-area';
import { UploadErrorDialogComponent } from '../../../../shared/upload-error-dialog';
import { UploadDatasetWorkflowFacade } from '../../../facade/upload-dataset-workflow.facade';
import { UploadDatasetResponseDto } from '../../../models/dataset.dto';
import { UploadDatasetFormModel } from '../../../models/dataset-upload-form.model';
import { buildUploadDatasetForm } from '../../../utils/upload-dataset-form.utils';
import { ProductService } from '../../../../services/product.service';

@Component({
  selector: 'app-upload-dataset',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, MdTextFieldComponent, MdDropdownComponent, FileDropAreaComponent, UploadErrorDialogComponent, Button, DialogModule, ProgressSpinnerModule],
  providers: [UploadDatasetWorkflowFacade],
  templateUrl: './upload-dataset.component.html',
  styleUrls: ['./upload-dataset.component.scss']
})
export class UploadDatasetComponent implements OnInit, OnDestroy {
  uploadForm!: FormGroup<UploadDatasetFormModel>;
  sites: SelectItem[] = [];
  loadingSites = false;
  savingUpload = false;
  fileValidationError: string | null = null;
  successModalVisible = false;
  successDetailsMessage = '';
  backendErrorModalVisible = false;
  backendErrorModalMessage = '';

  readonly recentRunsHint = "You can monitor processing status on the 'Recent Runs' page.";
  readonly uploadInProgressMessage = 'Uploading file. This can take a while, please wait...';

  readonly acceptedFormats = ['.xlsx', '.xls', '.csv'];
  readonly maxFileSizeBytes = 25 * 1024 * 1024;
  readonly templateFileName = 'MD Automation Create Batches & Samples Template v001.xlsx';

  private readonly templateDirectory = 'assets/templates';

  get selectedFileName(): string | null {
    if (!this.uploadForm) {
      return null;
    }

    return this.uploadForm.controls.file.value?.name ?? null;
  }

  private readonly destroy$ = new Subject<void>();

  constructor(
    private readonly fb: FormBuilder,
    private readonly workflowFacade: UploadDatasetWorkflowFacade,
    private readonly router: Router,
    private readonly productService: ProductService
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
    const fileControl = this.uploadForm.controls.file;
    fileControl.setValue(file);
    fileControl.markAsDirty();
    fileControl.updateValueAndValidity();
  }

  onFileValidationError(error: string | null): void {
    this.fileValidationError = error;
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
      file: value.file,
      userId: this.productService.username
    }, this.uploadForm);
  }

  onCancel(): void {
    this.router.navigate(['/home/dataset']);
  }

  downloadTemplate(): void {
    const link = document.createElement('a');
    const encodedFileName = encodeURIComponent(this.templateFileName);

    link.href = `${this.templateDirectory}/${encodedFileName}`;
    link.download = this.templateFileName;
    link.click();
  }

  closeSuccessModal(): void {
    this.successModalVisible = false;
  }

  showInRecentRuns(): void {
    this.successModalVisible = false;
    this.router.navigate(['/home/dataset/recent-runs']);
  }

  closeBackendErrorModal(): void {
    this.backendErrorModalVisible = false;
    this.backendErrorModalMessage = '';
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

    this.workflowFacade.sitesLoading$
      .pipe(takeUntil(this.destroy$))
      .subscribe((isLoading) => {
        this.loadingSites = isLoading;
      });

    this.workflowFacade.unmappedErrorMessage$
      .pipe(takeUntil(this.destroy$))
      .subscribe((message) => {
        if (!message) {
          return;
        }

        this.backendErrorModalMessage = message;
        this.backendErrorModalVisible = true;
      });

    this.workflowFacade.submitSuccessData$
      .pipe(takeUntil(this.destroy$))
      .subscribe((response) => {
        if (!response) {
          return;
        }

        this.successDetailsMessage = this.resolveSuccessMessage(response);
        this.successModalVisible = true;
        this.resetUploadFormState();
      });
  }

  private resetUploadFormState(): void {
    this.uploadForm.reset();
    this.fileValidationError = null;
    this.workflowFacade.resetState();
  }

  private resolveSuccessMessage(response: UploadDatasetResponseDto): string {
    return response.details || 'Dataset was queued for processing.';
  }
}

