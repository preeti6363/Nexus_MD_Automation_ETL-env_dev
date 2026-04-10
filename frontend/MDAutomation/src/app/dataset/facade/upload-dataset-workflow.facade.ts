import { Injectable } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { SelectItem } from 'primeng/api';
import { BehaviorSubject } from 'rxjs';
import { finalize } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { UploadDatasetModel } from '../models/dataset-upload.model';
import { toUploadDatasetFormData } from '../models/dataset-upload.mapper';
import { DatasetSitesFacade } from './dataset-sites.facade';

@Injectable()
export class UploadDatasetWorkflowFacade {
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly submitSuccessSubject = new BehaviorSubject<boolean>(false);
  private readonly errorMessageSubject = new BehaviorSubject<string | null>(null);
  private readonly sitesSubject = new BehaviorSubject<SelectItem[]>([]);

  readonly loading$ = this.loadingSubject.asObservable();
  readonly submitSuccess$ = this.submitSuccessSubject.asObservable();
  readonly errorMessage$ = this.errorMessageSubject.asObservable();
  readonly sites$ = this.sitesSubject.asObservable();

  constructor(
    private readonly datasetApiService: DatasetApiService,
    private readonly datasetSitesFacade: DatasetSitesFacade,
    private readonly toastService: ToastService
  ) {}

  loadSites(): void {
    this.datasetSitesFacade.fetchSitesOptionsWithCache().subscribe({
      next: (response) => {
        this.sitesSubject.next(this.toSelectItems(response.result));
      },
      error: () => {
        this.toastService.showError('Failed to load Site options');
      }
    });
  }

  submitUpload(model: UploadDatasetModel): void {
    this.errorMessageSubject.next(null);
    this.submitSuccessSubject.next(false);

    let payload: FormData;
    try {
      payload = toUploadDatasetFormData(model);
    } catch {
      const validationMessage = 'Please provide Title, Site and a valid file';
      this.errorMessageSubject.next(validationMessage);
      this.toastService.showError(validationMessage);
      return;
    }

    this.loadingSubject.next(true);

    this.datasetApiService
      .uploadDataset(payload)
      .pipe(finalize(() => this.loadingSubject.next(false)))
      .subscribe({
        next: () => {
          this.submitSuccessSubject.next(true);
          this.toastService.showSuccess('Dataset uploaded successfully');
        },
        error: (errorResponse: unknown) => {
          const errorMessage = this.toUploadErrorMessage(errorResponse);
          this.errorMessageSubject.next(errorMessage);
          this.toastService.showError(errorMessage);
        }
      });
  }

  resetState(): void {
    this.submitSuccessSubject.next(false);
    this.errorMessageSubject.next(null);
  }

  private toSelectItems(items: string[]): SelectItem[] {
    return items.map((value: string) => ({ label: value, value }));
  }

  private toUploadErrorMessage(errorResponse: unknown): string {
    if (errorResponse instanceof HttpErrorResponse) {
      if (errorResponse.status === 400) {
        return 'Upload failed. Please verify Title, Site and file format.';
      }

      if (errorResponse.status === 413) {
        return 'File is too large. Maximum allowed size is 25MB.';
      }
    }

    return 'Dataset upload failed. Please try again.';
  }
}


