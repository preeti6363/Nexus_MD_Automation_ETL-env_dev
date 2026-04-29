import { Injectable } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { AbstractControl, FormArray, FormGroup } from '@angular/forms';
import { SelectItem } from 'primeng/api';
import { BehaviorSubject } from 'rxjs';
import { finalize } from 'rxjs/operators';

import { ApplyErrorsConfig, BackendValidationErrorService } from '../../shared/backend-validation-error.service';
import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { UploadDatasetResponseDto } from '../models/dataset.dto';
import { UploadDatasetFormModel } from '../models/dataset-upload-form.model';
import { UploadDatasetModel } from '../models/dataset-upload.model';
import { toUploadDatasetFormData } from '../models/dataset-upload.mapper';
import { DatasetSitesFacade } from './dataset-sites.facade';

@Injectable()
export class UploadDatasetWorkflowFacade {
  private readonly genericUploadErrorMessage = 'Dataset upload failed. Please try again.';

  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly sitesLoadingSubject = new BehaviorSubject<boolean>(false);
  private readonly submitSuccessSubject = new BehaviorSubject<boolean>(false);
  private readonly submitSuccessDataSubject = new BehaviorSubject<UploadDatasetResponseDto | null>(null);
  private readonly unmappedErrorMessageSubject = new BehaviorSubject<string | null>(null);
  private readonly sitesSubject = new BehaviorSubject<SelectItem[]>([]);

  readonly loading$ = this.loadingSubject.asObservable();
  readonly sitesLoading$ = this.sitesLoadingSubject.asObservable();
  readonly submitSuccess$ = this.submitSuccessSubject.asObservable();
  readonly submitSuccessData$ = this.submitSuccessDataSubject.asObservable();
  readonly unmappedErrorMessage$ = this.unmappedErrorMessageSubject.asObservable();
  readonly sites$ = this.sitesSubject.asObservable();

  constructor(
    private readonly datasetApiService: DatasetApiService,
    private readonly datasetSitesFacade: DatasetSitesFacade,
    private readonly toastService: ToastService,
    private readonly backendValidationErrorService: BackendValidationErrorService
  ) {}

  loadSites(): void {
    this.sitesLoadingSubject.next(true);
    this.datasetSitesFacade.fetchSitesOptionsWithCache()
      .pipe(finalize(() => this.sitesLoadingSubject.next(false)))
      .subscribe({
        next: (response) => {
          this.sitesSubject.next(this.toSelectItems(response.result));
        },
        error: () => {
          this.toastService.showError('Failed to load Site options');
        }
      });
  }

  submitUpload(model: UploadDatasetModel, uploadForm: FormGroup<UploadDatasetFormModel>): void {
    this.clearBackendErrors(uploadForm);
    this.unmappedErrorMessageSubject.next(null);
    this.submitSuccessSubject.next(false);
    this.submitSuccessDataSubject.next(null);

    let payload: FormData;
    try {
      payload = toUploadDatasetFormData(model);
    } catch {
      const validationMessage = 'Please provide Title, Site and a valid file';
      this.toastService.showError(validationMessage);
      return;
    }

    this.loadingSubject.next(true);

    this.datasetApiService
      .uploadDataset(payload)
      .pipe(finalize(() => this.loadingSubject.next(false)))
      .subscribe({
        next: (response: UploadDatasetResponseDto) => {
          this.submitSuccessDataSubject.next(response);
          this.submitSuccessSubject.next(true);
          this.toastService.showSuccess('Dataset uploaded successfully');
        },
        error: (errorResponse: unknown) => {
          this.handleUploadError(uploadForm, errorResponse);
        }
      });
  }

  resetState(): void {
    this.submitSuccessSubject.next(false);
    this.submitSuccessDataSubject.next(null);
    this.unmappedErrorMessageSubject.next(null);
  }

  private toSelectItems(items: string[]): SelectItem[] {
    return items.map((value: string) => ({ label: value, value }));
  }

  private handleUploadError(uploadForm: FormGroup<UploadDatasetFormModel>, errorResponse: unknown): void {
    if (!(errorResponse instanceof HttpErrorResponse)) {
      this.unmappedErrorMessageSubject.next(this.genericUploadErrorMessage);
      return;
    }

    if (errorResponse.status === 500) {
      this.unmappedErrorMessageSubject.next(this.genericUploadErrorMessage);
      return;
    }

    if (errorResponse.status === 413) {
      this.unmappedErrorMessageSubject.next('File is too large. Maximum allowed size is 25MB.');
      return;
    }

    if (this.tryApplyMappedValidationErrors(uploadForm, errorResponse.error)) {
      this.toastService.showError('Please fix the errors in the form');
      return;
    }

    this.unmappedErrorMessageSubject.next(
      this.extractDrfErrorMessage(errorResponse.error) || this.genericUploadErrorMessage
    );
  }

  private tryApplyMappedValidationErrors(uploadForm: FormGroup<UploadDatasetFormModel>, payload: unknown): boolean {
    if (!this.backendValidationErrorService.isValidationErrorPayload(payload)) {
      return false;
    }

    const payloadObject = payload as Record<string, unknown>;
    const knownKeys = Object.keys(payloadObject).filter((key) => key in this.uploadApplyErrorsConfig().flatFieldToFormPath);
    if (knownKeys.length === 0) {
      return false;
    }

    this.backendValidationErrorService.applyValidationErrors(uploadForm, payload, this.uploadApplyErrorsConfig());
    return true;
  }

  private extractDrfErrorMessage(payload: unknown): string | null {
    if (typeof payload === 'string') {
      const message = payload.trim();
      return message || null;
    }

    if (Array.isArray(payload)) {
      const messages = payload
        .map((entry: unknown) => this.extractDrfErrorMessage(entry))
        .filter((entry): entry is string => Boolean(entry));

      return messages.length > 0 ? messages.join(' ') : null;
    }

    if (!this.isRecord(payload)) {
      return null;
    }

    const directDetail = payload['detail'];
    if (typeof directDetail === 'string' && directDetail.trim()) {
      return directDetail.trim();
    }

    const fieldMessages = Object.entries(payload)
      .map(([field, value]) => {
        const message = this.extractDrfErrorMessage(value);
        if (!message) {
          return null;
        }

        return field === 'non_field_errors' ? message : `${field}: ${message}`;
      })
      .filter((entry): entry is string => Boolean(entry));

    return fieldMessages.length > 0 ? fieldMessages.join(' ') : null;
  }

  private isRecord(payload: unknown): payload is Record<string, unknown> {
    return payload !== null && typeof payload === 'object';
  }

  private uploadApplyErrorsConfig(): ApplyErrorsConfig {
    return {
      flatFieldToFormPath: {
        title: 'title',
        site: 'site',
        file: 'file'
      }
    };
  }

  private clearBackendErrors(uploadForm: FormGroup<UploadDatasetFormModel>): void {
    this.clearBackendErrorsFromControl(uploadForm);
  }

  private clearBackendErrorsFromControl(control: AbstractControl): void {
    if (control instanceof FormGroup) {
      Object.values(control.controls).forEach((child) => this.clearBackendErrorsFromControl(child));
    } else if (control instanceof FormArray) {
      control.controls.forEach((child) => this.clearBackendErrorsFromControl(child));
    }

    const currentErrors = control.errors;
    if (!currentErrors || !('backend' in currentErrors)) {
      return;
    }

    const { backend, ...remainingErrors } = currentErrors;
    void backend;
    control.setErrors(Object.keys(remainingErrors).length > 0 ? remainingErrors : null);
  }
}


