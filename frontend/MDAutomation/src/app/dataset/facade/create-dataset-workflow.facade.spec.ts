import { HttpErrorResponse } from '@angular/common/http';
import { discardPeriodicTasks, fakeAsync, TestBed, tick } from '@angular/core/testing';
import { FormBuilder, FormGroup } from '@angular/forms';
import { of, Subject, throwError } from 'rxjs';

import { BackendValidationErrorService } from '../../shared/backend-validation-error.service';
import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { DatasetFormModel } from '../models/dataset-form.model';
import { buildDatasetForm, buildSamplesItemForm } from '../utils/create-dataset-form.utils';
import { CreateDatasetWorkflowFacade } from './create-dataset-workflow.facade';
import { DatasetOptionsFacade } from './dataset-options.facade';
import { DatasetSitesFacade } from './dataset-sites.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let captured: T;
  const subscription = stream$.subscribe((value: T) => {
    captured = value;
  });
  subscription.unsubscribe();
  return captured as T;
}

describe('CreateDatasetWorkflowFacade', () => {
  let facade: CreateDatasetWorkflowFacade;
  let datasetApiService: jasmine.SpyObj<DatasetApiService>;
  let toastService: jasmine.SpyObj<ToastService>;
  let errorService: jasmine.SpyObj<BackendValidationErrorService>;
  let optionsFacade: jasmine.SpyObj<DatasetOptionsFacade>;
  let datasetSitesFacade: jasmine.SpyObj<DatasetSitesFacade>;
  let datasetForm: FormGroup<DatasetFormModel>;
  let destroy$: Subject<void>;

  beforeEach(() => {
    datasetApiService = jasmine.createSpyObj<DatasetApiService>('DatasetApiService', [
      'fetchSitesOptions',
      'fetchProductTypes',
      'fetchSampleTemplates',
      'fetchProductVariants',
      'fetchMultipleOptionsOnVariantChange',
      'saveDataset'
    ]);

    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError']);
    errorService = jasmine.createSpyObj<BackendValidationErrorService>('BackendValidationErrorService', [
      'isValidationErrorPayload',
      'applyValidationErrors'
    ]);

    optionsFacade = jasmine.createSpyObj<DatasetOptionsFacade>('DatasetOptionsFacade', [
      'reset',
      'setProductVariantSelected',
      'setValidProductProvided',
      'setLoadingPV',
      'setLoading',
      'setProductVariants',
      'setInspectionTypes',
      'setLevels',
      'setProcessStages',
      'setSourceLabels',
      'clearProductVariants',
      'clearInspectionTypes',
      'clearLevels',
      'clearProcessStages',
      'clearSourceLabels'
    ]);

    datasetSitesFacade = jasmine.createSpyObj<DatasetSitesFacade>('DatasetSitesFacade', ['fetchSitesOptionsWithCache']);

    TestBed.configureTestingModule({
      providers: [
        FormBuilder,
        CreateDatasetWorkflowFacade,
        { provide: DatasetApiService, useValue: datasetApiService },
        { provide: ToastService, useValue: toastService },
        { provide: BackendValidationErrorService, useValue: errorService },
        { provide: DatasetOptionsFacade, useValue: optionsFacade },
        { provide: DatasetSitesFacade, useValue: datasetSitesFacade }
      ]
    });

    facade = TestBed.inject(CreateDatasetWorkflowFacade);
    datasetForm = buildDatasetForm(TestBed.inject(FormBuilder));
    destroy$ = new Subject<void>();

    datasetSitesFacade.fetchSitesOptionsWithCache.and.returnValue(of({ result: ['Site A'] }));
    datasetApiService.fetchProductTypes.and.returnValue(of({ batch_types: ['Type A'] }));
    datasetApiService.fetchSampleTemplates.and.returnValue(of({ sample_templates: ['Template A'] }));
    datasetApiService.fetchProductVariants.and.returnValue(of({ product_variants: [] }));
    datasetApiService.fetchMultipleOptionsOnVariantChange.and.returnValue(of({
      process_stages: [],
      inspection_types: [],
      source_labels: [],
      levels: []
    }));
  });

  it('loads initial options during init()', () => {
    facade.init(datasetForm, destroy$);

    expect(datasetSitesFacade.fetchSitesOptionsWithCache).toHaveBeenCalled();
    expect(latestValue(facade.productTypes$)).toEqual([{ label: 'Type A', value: 'Type A' }]);
    expect(latestValue(facade.sites$)).toEqual([{ label: 'Site A', value: 'Site A' }]);
    expect(latestValue(facade.sampleTemplates$)).toEqual([{ label: 'Template A', value: 'Template A' }]);
    expect(latestValue(facade.fetchingInitialData$)).toBe(false);
  });

  it('uses sites source from DatasetSitesFacade', () => {
    datasetSitesFacade.fetchSitesOptionsWithCache.and.returnValue(of({ result: ['Cached Site'] }));
    datasetApiService.fetchSitesOptions.calls.reset();

    facade.init(datasetForm, destroy$);

    expect(datasetSitesFacade.fetchSitesOptionsWithCache).toHaveBeenCalled();
    expect(datasetApiService.fetchSitesOptions).not.toHaveBeenCalled();
    expect(latestValue(facade.sites$)).toEqual([{ label: 'Cached Site', value: 'Cached Site' }]);
  });

  it('saveDataset() resets form and reports success', () => {
    datasetApiService.saveDataset.and.returnValue(of({ id: 1 }));

    facade.saveDataset(datasetForm);

    expect(datasetApiService.saveDataset).toHaveBeenCalled();
    expect(toastService.showSuccess).toHaveBeenCalledWith('Dataset created successfully');
    expect(optionsFacade.reset).toHaveBeenCalled();
    expect(latestValue(facade.saving$)).toBe(false);
  });

  it('saveDataset() handles validation error payload', () => {
    const validationError = {
      status: 400,
      error: { title: ['Required'] },
      message: 'Validation failed'
    } as HttpErrorResponse;

    datasetApiService.saveDataset.and.returnValue(throwError(validationError));
    errorService.isValidationErrorPayload.and.returnValue(true);

    facade.saveDataset(datasetForm);

    expect(errorService.applyValidationErrors).toHaveBeenCalled();
    expect(toastService.showError).toHaveBeenCalledWith('Please fix the errors in the form');
  });

  it('resets productVariant on product change and updates product validity', fakeAsync(() => {
    facade.init(datasetForm, destroy$);
    const batchForm = datasetForm.controls.batch;
    batchForm.controls.productVariant.setValue('PV-OLD');

    batchForm.controls.product.setValue('12345678');
    tick(500);

    expect(optionsFacade.setValidProductProvided).toHaveBeenCalledWith(true);
    expect(optionsFacade.clearProductVariants).toHaveBeenCalled();
    expect(batchForm.controls.productVariant.value).toBeNull();
    expect(batchForm.controls.productVariant.pristine).toBe(true);

    destroy$.next();
    destroy$.complete();
    discardPeriodicTasks();
  }));

  it('resets dependent controls on variant change', fakeAsync(() => {
    facade.init(datasetForm, destroy$);
    const batchForm = datasetForm.controls.batch;
    batchForm.controls.inspectionType.setValue('Visual');

    const sampleForm = buildSamplesItemForm(TestBed.inject(FormBuilder));
    sampleForm.controls.level.setValue('L1');
    sampleForm.controls.additionalSamplesProcessStage.setValue('Stage 1');
    sampleForm.controls.additionalSamplesSourceLabel.setValue('SRC');
    datasetForm.controls.samples.push(sampleForm);

    batchForm.controls.productVariant.setValue('VAR-1');
    tick(200);

    expect(optionsFacade.clearInspectionTypes).toHaveBeenCalled();
    expect(optionsFacade.clearLevels).toHaveBeenCalled();
    expect(optionsFacade.clearProcessStages).toHaveBeenCalled();
    expect(optionsFacade.clearSourceLabels).toHaveBeenCalled();
    expect(optionsFacade.setProductVariantSelected).toHaveBeenCalledWith(true);

    expect(batchForm.controls.inspectionType.value).toBeNull();
    expect(sampleForm.controls.level.value).toBeNull();
    expect(sampleForm.controls.additionalSamplesProcessStage.value).toBeNull();
    expect(sampleForm.controls.additionalSamplesSourceLabel.value).toBeNull();

    destroy$.next();
    destroy$.complete();
    discardPeriodicTasks();
  }));

  it('toggles groupQcMethods based on createQcBatches', () => {
    facade.init(datasetForm, destroy$);
    const batchForm = datasetForm.controls.batch;

    batchForm.controls.createQcBatches.setValue(true);
    expect(batchForm.controls.groupQcMethods.disabled).toBe(false);

    batchForm.controls.groupQcMethods.setValue(true);
    batchForm.controls.createQcBatches.setValue(false);
    expect(batchForm.controls.groupQcMethods.disabled).toBe(true);
    expect(batchForm.controls.groupQcMethods.value).toBe(false);
  });

  it('shows error and resets loading flag on product variants fetch failure', fakeAsync(() => {
    datasetApiService.fetchProductVariants.and.returnValue(throwError({ status: 500 }));
    facade.init(datasetForm, destroy$);
    toastService.showError.calls.reset();
    optionsFacade.setLoadingPV.calls.reset();

    datasetForm.controls.batch.controls.product.setValue('12345678');
    tick(500);

    expect(toastService.showError).toHaveBeenCalledWith('Error fetching options for Dataset form');
    expect(optionsFacade.setLoadingPV).toHaveBeenCalledWith(true);
    expect(optionsFacade.setLoadingPV).toHaveBeenCalledWith(false);

    destroy$.next();
    destroy$.complete();
    discardPeriodicTasks();
  }));

  it('shows error and resets loading flag on variant options fetch failure', fakeAsync(() => {
    datasetApiService.fetchMultipleOptionsOnVariantChange.and.returnValue(throwError({ status: 500 }));
    facade.init(datasetForm, destroy$);
    toastService.showError.calls.reset();
    optionsFacade.setLoading.calls.reset();

    datasetForm.controls.batch.controls.productVariant.setValue('VAR-1');
    tick(200);

    expect(toastService.showError).toHaveBeenCalledWith('Error fetching options for Dataset form');
    expect(optionsFacade.setLoading).toHaveBeenCalledWith(true);
    expect(optionsFacade.setLoading).toHaveBeenCalledWith(false);

    destroy$.next();
    destroy$.complete();
    discardPeriodicTasks();
  }));
});






