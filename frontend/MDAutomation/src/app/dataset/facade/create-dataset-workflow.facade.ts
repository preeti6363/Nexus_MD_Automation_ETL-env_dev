import { Injectable } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormGroup } from '@angular/forms';
import { SelectItem } from 'primeng/api';
import { BehaviorSubject, defer, EMPTY, forkJoin, Observable } from 'rxjs';
import { catchError, debounceTime, distinctUntilChanged, filter, finalize, switchMap, takeUntil, tap } from 'rxjs/operators';

import { BackendValidationErrorService, ApplyErrorsConfig } from '../../shared/backend-validation-error.service';
import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { MultipleOptionsResponse, ProductVariantsResponse } from '../models/dataset.dto';
import { DatasetFormModel } from '../models/dataset-form.model';
import { toCreateDatasetDto } from '../models/dataset.mapper';
import { resetDependentSamplesControls } from '../utils/create-dataset-form.utils';
import { DatasetSitesFacade } from './dataset-sites.facade';
import { DatasetOptionsFacade } from './dataset-options.facade';
import { ProductService } from '../../services/product.service';

@Injectable()
export class CreateDatasetWorkflowFacade {
  private readonly errMsgFetchOptions = 'Error fetching options for Dataset form';

  private readonly productTypesSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly sitesSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly sampleTemplatesSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly fetchingInitialDataSubject = new BehaviorSubject<boolean>(false);
  private readonly savingSubject = new BehaviorSubject<boolean>(false);

  productTypes$ = this.productTypesSubject.asObservable();
  sites$ = this.sitesSubject.asObservable();
  sampleTemplates$ = this.sampleTemplatesSubject.asObservable();
  fetchingInitialData$ = this.fetchingInitialDataSubject.asObservable();
  saving$ = this.savingSubject.asObservable();

  constructor(
    private readonly datasetApiService: DatasetApiService,
    private readonly datasetSitesFacade: DatasetSitesFacade,
    private readonly toastService: ToastService,
    private readonly errorService: BackendValidationErrorService,
    private readonly optionsFacade: DatasetOptionsFacade,
    private readonly productService: ProductService
  ) {}

  init(datasetForm: FormGroup<DatasetFormModel>, destroy$: Observable<void>): void {
    this.optionsFacade.reset();
    this.optionsFacade.setProductVariantSelected(false);
    this.optionsFacade.setValidProductProvided(false);

    this.loadInitialOptions();
    this.subscribeProductChanges(datasetForm, destroy$);
    this.subscribeProductVariantChanges(datasetForm, destroy$);
    this.subscribeCreateQcBatchesChanges(datasetForm, destroy$);
  }

  saveDataset(datasetForm: FormGroup<DatasetFormModel>): void {
    this.savingSubject.next(true);
    defer(() => this.datasetApiService.saveDataset(toCreateDatasetDto(datasetForm.getRawValue(), this.productService.username)))
      .pipe(finalize(() => this.savingSubject.next(false)))
      .subscribe({
        next: () => {
          this.toastService.showSuccess('Dataset created successfully');
          datasetForm.controls.samples.clear();
          datasetForm.reset(undefined, { emitEvent: true });
          this.optionsFacade.reset();
        },
        error: (errorResponse: HttpErrorResponse) => this.handleDatasetSaveError(datasetForm, errorResponse)
      });
  }

  private loadInitialOptions(): void {
    this.fetchingInitialDataSubject.next(true);
    forkJoin({
      sites: this.datasetSitesFacade.fetchSitesOptionsWithCache(),
      productTypes: this.datasetApiService.fetchProductTypes(),
      templates: this.datasetApiService.fetchSampleTemplates()
    }).pipe(
      finalize(() => this.fetchingInitialDataSubject.next(false))
    ).subscribe({
      next: ({ sites, productTypes, templates }) => {
        this.sitesSubject.next(this.toSelectItems(sites.result));
        this.productTypesSubject.next(this.toSelectItems(productTypes.batch_types));
        this.sampleTemplatesSubject.next(this.toSelectItems(templates.sample_templates));
      },
      error: () => {
        this.toastService.showError('Failed to fetch data for Dataset form');
      }
    });
  }


  private subscribeProductChanges(datasetForm: FormGroup<DatasetFormModel>, destroy$: Observable<void>): void {
    const productControl = datasetForm.controls.batch.controls.product;

    productControl.valueChanges.pipe(
      debounceTime(500),
      distinctUntilChanged(),
      tap((productId) => this.handleProductChange(datasetForm, productId)),
      filter((productId) => productId?.length === 8),
      switchMap((productId) => this.fetchProductVariants(productId)),
      takeUntil(destroy$)
    ).subscribe((response) => this.setProductVariantOptions(response));
  }

  private subscribeProductVariantChanges(datasetForm: FormGroup<DatasetFormModel>, destroy$: Observable<void>): void {
    const productVariantControl = datasetForm.controls.batch.controls.productVariant;

    productVariantControl.valueChanges.pipe(
      debounceTime(200),
      distinctUntilChanged(),
      tap((variantId) => this.handleVariantChange(datasetForm, variantId)),
      filter((variantId) => !!variantId),
      switchMap((variantId) => this.fetchMultipleOptions(variantId)),
      takeUntil(destroy$)
    ).subscribe((response) => this.setOptionsFromResponse(response));
  }

  private subscribeCreateQcBatchesChanges(datasetForm: FormGroup<DatasetFormModel>, destroy$: Observable<void>): void {
    const batchForm = datasetForm.controls.batch;

    batchForm.controls.createQcBatches.valueChanges
      .pipe(takeUntil(destroy$))
      .subscribe((createQcBatches) => {
        if (!createQcBatches) {
          batchForm.controls.groupQcMethods.disable();
          batchForm.controls.groupQcMethods.setValue(false);
          return;
        }

        batchForm.controls.groupQcMethods.enable();
      });
  }

  private handleProductChange(datasetForm: FormGroup<DatasetFormModel>, productId: string): void {
    this.optionsFacade.setValidProductProvided(productId?.length === 8);
    this.optionsFacade.clearProductVariants();
    datasetForm.controls.batch.controls.productVariant.reset();
    datasetForm.controls.batch.controls.productVariant.markAsPristine();
  }

  private handleVariantChange(datasetForm: FormGroup<DatasetFormModel>, variantId: string): void {
    this.optionsFacade.clearInspectionTypes();
    this.optionsFacade.clearLevels();
    this.optionsFacade.clearProcessStages();
    this.optionsFacade.clearSourceLabels();

    const inspectionTypeControl = datasetForm.controls.batch.controls.inspectionType;
    inspectionTypeControl.reset();
    inspectionTypeControl.markAsPristine();

    resetDependentSamplesControls(datasetForm.controls.samples);

    this.optionsFacade.setProductVariantSelected(!!variantId);
  }

  private fetchProductVariants(productId: string): Observable<ProductVariantsResponse> {
    this.optionsFacade.setLoadingPV(true);
    return this.datasetApiService.fetchProductVariants(productId).pipe(
      catchError(() => {
        this.toastService.showError(this.errMsgFetchOptions);
        return EMPTY;
      }),
      finalize(() => this.optionsFacade.setLoadingPV(false))
    );
  }

  private fetchMultipleOptions(variantId: string): Observable<MultipleOptionsResponse> {
    this.optionsFacade.setLoading(true);
    return this.datasetApiService.fetchMultipleOptionsOnVariantChange(variantId).pipe(
      catchError(() => {
        this.toastService.showError(this.errMsgFetchOptions);
        return EMPTY;
      }),
      finalize(() => this.optionsFacade.setLoading(false))
    );
  }

  private setProductVariantOptions(response: ProductVariantsResponse): void {
    this.optionsFacade.setProductVariants(this.toSelectItems(response.product_variants));
  }

  private setOptionsFromResponse(response: MultipleOptionsResponse): void {
    this.optionsFacade.setInspectionTypes(this.toSelectItems(response.inspection_types));
    this.optionsFacade.setLevels(this.toSelectItems(response.levels));
    this.optionsFacade.setProcessStages(this.toSelectItems(response.process_stages));
    this.optionsFacade.setSourceLabels(this.toSelectItems(response.source_labels));
  }


  private toSelectItems(items: string[]): SelectItem[] {
    return items.map((value: string) => ({ label: value, value }));
  }

  private handleDatasetSaveError(datasetForm: FormGroup<DatasetFormModel>, errorResponse: HttpErrorResponse): void {
    const listFields = ['samples'];
    if (errorResponse.status === 400 && this.errorService.isValidationErrorPayload(errorResponse.error, listFields)) {
      this.errorService.applyValidationErrors(datasetForm, errorResponse.error, this.datasetApplyErrorsConfig());
      this.toastService.showError('Please fix the errors in the form');
      return;
    }

    this.toastService.showError('Unexpected error: ' + (errorResponse.message ?? 'Unknown error'));
  }

  private datasetApplyErrorsConfig(): ApplyErrorsConfig {
    return {
      flatFieldToFormPath: {
        security_department_site: 'batch.site',
        title: 'batch.title',
        product: 'batch.product',
        product_type: 'batch.productType',
        product_variant: 'batch.productVariant',
        inspection_type: 'batch.inspectionType',
        receive_samples: 'batch.receiveSamples'
      },
      listFields: {
        samples: {
          formArrayPath: 'samples',
          itemFieldToControlName: {
            quantity: 'numOfAdditionalSamples',
            source_label: 'additionalSamplesSourceLabel',
            template: 'sampleTemplate',
            type: 'additionalSamplesProcessStage',
            level: 'level'
          }
        }
      }
    };
  }
}


