import { of, throwError } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';
import { FormControl, FormGroup } from '@angular/forms';

import { BackendValidationErrorService } from '../../shared/backend-validation-error.service';
import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { UploadDatasetWorkflowFacade } from './upload-dataset-workflow.facade';
import { UploadDatasetModel } from '../models/dataset-upload.model';
import { DatasetSitesFacade } from './dataset-sites.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let captured: T;
  const subscription = stream$.subscribe((value: T) => {
    captured = value;
  });
  subscription.unsubscribe();
  return captured as T;
}

describe('UploadDatasetWorkflowFacade', () => {
  let datasetApiService: jasmine.SpyObj<DatasetApiService>;
  let datasetSitesFacade: jasmine.SpyObj<DatasetSitesFacade>;
  let toastService: jasmine.SpyObj<ToastService>;
  let backendValidationErrorService: jasmine.SpyObj<BackendValidationErrorService>;
  let facade: UploadDatasetWorkflowFacade;
  let uploadForm: FormGroup;

  const uploadModel: UploadDatasetModel = {
    title: 'Upload title',
    site: 'B680',
    file: new File(['csv'], 'dataset.csv', { type: 'text/csv' })
  };

  beforeEach(() => {
    datasetApiService = jasmine.createSpyObj<DatasetApiService>('DatasetApiService', ['uploadDataset']);
    datasetSitesFacade = jasmine.createSpyObj<DatasetSitesFacade>('DatasetSitesFacade', ['fetchSitesOptionsWithCache']);
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError']);
    backendValidationErrorService = jasmine.createSpyObj<BackendValidationErrorService>(
      'BackendValidationErrorService',
      ['isValidationErrorPayload', 'applyValidationErrors']
    );
    backendValidationErrorService.isValidationErrorPayload.and.returnValue(false);
    facade = new UploadDatasetWorkflowFacade(datasetApiService, datasetSitesFacade, toastService, backendValidationErrorService);

    uploadForm = new FormGroup({
      title: new FormControl('Upload title'),
      site: new FormControl('B680'),
      file: new FormControl(uploadModel.file)
    });
  });

  it('loads sites and maps them to SelectItem[]', () => {
    datasetSitesFacade.fetchSitesOptionsWithCache.and.returnValue(of({ result: ['B680', 'C100'] }));

    facade.loadSites();

    expect(datasetSitesFacade.fetchSitesOptionsWithCache).toHaveBeenCalled();
    expect(latestValue(facade.sites$)).toEqual([
      { label: 'B680', value: 'B680' },
      { label: 'C100', value: 'C100' }
    ]);
  });

  it('shows error when sites request fails', () => {
    datasetSitesFacade.fetchSitesOptionsWithCache.and.returnValue(throwError({ status: 500 }));

    facade.loadSites();

    expect(toastService.showError).toHaveBeenCalledWith('Failed to load Site options');
  });

  it('submits upload and sets success state', () => {
    datasetApiService.uploadDataset.and.returnValue(
      of({ dataset_run_id: 164, status: 'InProgress', details: 'Queued 4 batches for processing' })
    );

    facade.submitUpload(uploadModel, uploadForm as any);

    expect(datasetApiService.uploadDataset).toHaveBeenCalled();
    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(true);
    expect(latestValue(facade.submitSuccessData$)).toEqual({
      dataset_run_id: 164,
      status: 'InProgress',
      details: 'Queued 4 batches for processing'
    });
    expect(latestValue(facade.unmappedErrorMessage$)).toBeNull();
    expect(toastService.showSuccess).toHaveBeenCalledWith('Dataset uploaded successfully');
  });

  it('sets error state and toast on upload failure', () => {
    datasetApiService.uploadDataset.and.returnValue(
      throwError(
        new HttpErrorResponse({
          status: 400,
          statusText: 'Bad Request',
          error: {
            file: ['Only .csv and .xlsx files are supported.'],
            site: ['This field is required.']
          }
        })
      )
    );

    backendValidationErrorService.isValidationErrorPayload.and.returnValue(true);

    facade.submitUpload(uploadModel, uploadForm as any);

    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.submitSuccessData$)).toBeNull();
    expect(backendValidationErrorService.applyValidationErrors).toHaveBeenCalled();
    expect(latestValue(facade.unmappedErrorMessage$)).toBeNull();
    expect(toastService.showError).toHaveBeenCalledWith('Please fix the errors in the form');
  });

  it('shows modal error when backend payload cannot be mapped to controls', () => {
    datasetApiService.uploadDataset.and.returnValue(
      throwError(
        new HttpErrorResponse({
          status: 400,
          statusText: 'Bad Request',
          error: ['Row 7: Product Variant is required.']
        })
      )
    );

    facade.submitUpload(uploadModel, uploadForm as any);

    expect(latestValue(facade.unmappedErrorMessage$)).toBe('Row 7: Product Variant is required.');
    expect(toastService.showError).not.toHaveBeenCalledWith('Please fix the errors in the form');
  });

  it('uses generic message for server errors (500)', () => {
    datasetApiService.uploadDataset.and.returnValue(
      throwError(
        new HttpErrorResponse({
          status: 500,
          statusText: 'Server Error',
          error: { detail: 'Internal server error' }
        })
      )
    );

    facade.submitUpload(uploadModel, uploadForm as any);

    expect(latestValue(facade.unmappedErrorMessage$)).toBe('Dataset upload failed. Please try again.');
  });

  it('maps unknown upload error to safe generic message', () => {
    datasetApiService.uploadDataset.and.returnValue(
      throwError(new HttpErrorResponse({ status: 500, statusText: 'Server Error', error: {} }))
    );

    facade.submitUpload(uploadModel, uploadForm as any);

    expect(latestValue(facade.unmappedErrorMessage$)).toBe('Dataset upload failed. Please try again.');
    expect(latestValue(facade.submitSuccessData$)).toBeNull();
  });

  it('does not keep loading when mapper throws synchronously', () => {
    const invalidModel = {
      ...uploadModel,
      title: '   '
    } as UploadDatasetModel;

    facade.submitUpload(invalidModel, uploadForm as any);

    expect(datasetApiService.uploadDataset).not.toHaveBeenCalled();
    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.submitSuccessData$)).toBeNull();
    expect(toastService.showError).toHaveBeenCalledWith('Please provide Title, Site and a valid file');
  });

  it('resets local submit state', () => {
    datasetApiService.uploadDataset.and.returnValue(of({ dataset_run_id: 164, status: 'InProgress', details: 'Queued' }));
    facade.submitUpload(uploadModel, uploadForm as any);

    facade.resetState();

    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.submitSuccessData$)).toBeNull();
    expect(latestValue(facade.unmappedErrorMessage$)).toBeNull();
  });
});

