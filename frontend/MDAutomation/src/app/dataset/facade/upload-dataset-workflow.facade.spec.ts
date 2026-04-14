import { of, throwError } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';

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
  let facade: UploadDatasetWorkflowFacade;

  const uploadModel: UploadDatasetModel = {
    title: 'Upload title',
    site: 'B680',
    file: new File(['csv'], 'dataset.csv', { type: 'text/csv' })
  };

  beforeEach(() => {
    datasetApiService = jasmine.createSpyObj<DatasetApiService>('DatasetApiService', ['uploadDataset']);
    datasetSitesFacade = jasmine.createSpyObj<DatasetSitesFacade>('DatasetSitesFacade', ['fetchSitesOptionsWithCache']);
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError']);
    facade = new UploadDatasetWorkflowFacade(datasetApiService, datasetSitesFacade, toastService);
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
    datasetApiService.uploadDataset.and.returnValue(of({ message: 'ok' }));

    facade.submitUpload(uploadModel);

    expect(datasetApiService.uploadDataset).toHaveBeenCalled();
    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(true);
    expect(latestValue(facade.errorMessage$)).toBeNull();
    expect(toastService.showSuccess).toHaveBeenCalledWith('Dataset uploaded successfully');
  });

  it('sets error state and toast on upload failure', () => {
    datasetApiService.uploadDataset.and.returnValue(
      throwError(new HttpErrorResponse({ status: 400, statusText: 'Bad Request' }))
    );

    facade.submitUpload(uploadModel);

    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.errorMessage$)).toBe('Upload failed. Please verify Title, Site and file format.');
    expect(toastService.showError).toHaveBeenCalledWith('Upload failed. Please verify Title, Site and file format.');
  });

  it('maps unknown upload error to safe generic message', () => {
    datasetApiService.uploadDataset.and.returnValue(throwError({ status: 500 }));

    facade.submitUpload(uploadModel);

    expect(latestValue(facade.errorMessage$)).toBe('Dataset upload failed. Please try again.');
    expect(toastService.showError).toHaveBeenCalledWith('Dataset upload failed. Please try again.');
  });

  it('does not keep loading when mapper throws synchronously', () => {
    const invalidModel = {
      ...uploadModel,
      title: '   '
    } as UploadDatasetModel;

    facade.submitUpload(invalidModel);

    expect(datasetApiService.uploadDataset).not.toHaveBeenCalled();
    expect(latestValue(facade.loading$)).toBe(false);
    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.errorMessage$)).toBe('Please provide Title, Site and a valid file');
    expect(toastService.showError).toHaveBeenCalledWith('Please provide Title, Site and a valid file');
  });

  it('resets local submit state', () => {
    datasetApiService.uploadDataset.and.returnValue(of({ message: 'ok' }));
    facade.submitUpload(uploadModel);

    facade.resetState();

    expect(latestValue(facade.submitSuccess$)).toBe(false);
    expect(latestValue(facade.errorMessage$)).toBeNull();
  });
});

