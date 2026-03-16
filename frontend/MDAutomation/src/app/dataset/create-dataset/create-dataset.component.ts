import {Component, OnDestroy, OnInit} from '@angular/core';
import {FormArray, FormBuilder, FormControl, FormGroup, ReactiveFormsModule, Validators} from "@angular/forms";
import {NgClass} from "@angular/common";
import {SamplesPanelComponent} from "../samples-panel/samples-panel.component";
import {BatchFormComponent} from "../batch-form/batch-form.component";
import {BatchFormModel, DatasetFormModel, SamplesItemFormModel} from "../dataset-form-model";
import {Button} from "primeng/button";
import {DatasetService} from "../dataset.service";
import {HttpErrorResponse} from "@angular/common/http";
import {ToastService} from "../../shared/toast/toast.service";
import {ApplyErrorsConfig, BackendValidationErrorService} from "../../shared/backend-validation-error.service";
import {BlockUIModule} from "primeng/blockui";
import {ProgressSpinnerModule} from "primeng/progressspinner";
import {DatasetOptionsFacade} from "../dataset-options.facade";
import {
  catchError,
  debounceTime,
  distinctUntilChanged,
  filter,
  finalize,
  switchMap,
  takeUntil,
  tap
} from "rxjs/operators";
import {EMPTY, Observable, Subject} from "rxjs";
import {SelectItem} from "primeng/api";
import {MultipleOptionsResponse, ProductVariantsResponse} from "../dataset-dtos";

@Component({
  selector: 'app-create-dataset',
  templateUrl: './create-dataset.component.html',
  styleUrls: ['./create-dataset.component.scss'],
  imports: [
    BatchFormComponent,
    ReactiveFormsModule,
    NgClass,
    SamplesPanelComponent,
    Button,
    BlockUIModule,
    ProgressSpinnerModule
  ],
  providers: [DatasetOptionsFacade],
  standalone: true
})
export class CreateDatasetComponent implements OnInit, OnDestroy {

  datasetForm!: FormGroup<DatasetFormModel>;
  batchFormClass = 'col-12 batch-half';
  samplesFormClass = 'col-12 samples-half';
  savingDataset = false;
  private readonly ERR_MSG_FETCH_OPTIONS = 'Error fetching options for Dataset form';
  private readonly destroy$ = new Subject<void>();

  constructor(public datasetService: DatasetService,
              private fb: FormBuilder,
              private toastService: ToastService,
              private errorService: BackendValidationErrorService,
              private optionsFacade: DatasetOptionsFacade) {
  }

  ngOnInit() {
    this.buildDatasetForm();
    this.optionsFacade.setProductVariantSelected(false);
    this.optionsFacade.setValidProductProvided(false);

    this.subscribeProductChanges();
    this.subscribeProductVariantChanges()

    this.subscribeCreateQcBatchesChanges();

    this.subscribeSamplesPanelChange();
  }

  private buildDatasetForm(): void {
    this.datasetForm = this.fb.nonNullable.group<DatasetFormModel>({
      batch: this.fb.nonNullable.group<BatchFormModel>({
        title: this.fb.nonNullable.control('', Validators.required),
        product: this.fb.nonNullable.control('', Validators.required),
        productType: this.fb.nonNullable.control(null, Validators.required),
        productVariant: this.fb.nonNullable.control(null, Validators.required),
        inspectionType: this.fb.nonNullable.control(null, []),
        site: this.fb.nonNullable.control(null, Validators.required),
        receiveSamples: this.fb.nonNullable.control(false, []),
        groupSamples: this.fb.nonNullable.control(null, []),
        createQcBatches: this.fb.nonNullable.control(false, []),
        createQcMethods: this.fb.nonNullable.control({value: false, disabled: true}, [])
      }),
      createSamples: this.fb.nonNullable.control(false),
      samples: this.fb.nonNullable.array<FormGroup<SamplesItemFormModel>>([])
    });
  }

  saveDataset(): void {
    this.savingDataset = true;
    this.datasetService.saveDataset(this.datasetForm.getRawValue())
      .pipe(finalize(() => this.savingDataset = false))
      .subscribe({
        next: () => {
          this.toastService.showSuccess('Dataset created successfully')
          this.datasetForm.controls.samples.clear();
          this.datasetForm.reset(undefined, { emitEvent: true });
          this.optionsFacade.reset();
          /// this.datasetForm.markAsPristine();
        },
        error: (res: HttpErrorResponse) => this.handleDatasetSaveError(res)
      });
  }

  private handleDatasetSaveError(errorResponse: HttpErrorResponse): void {
    const listFields = ['samples'];
    if (errorResponse.status === 400 && this.errorService.isValidationErrorPayload(errorResponse.error, listFields)) {
      this.errorService.applyValidationErrors(this.datasetForm, errorResponse.error, this.datasetApplyErrorsConfig());
      this.toastService.showError('Please fix the errors in the form');
    } else {
      console.error('Unexpected error', errorResponse);
      this.toastService.showError('Unexpected error: ' + errorResponse.message);
    }
  }

  private datasetApplyErrorsConfig(): ApplyErrorsConfig {
    return {
      flatFieldToFormPath: this.backendToFormPath,
      listFields: {
        samples: {
          formArrayPath: 'samples',
          itemFieldToControlName: this.backendSampleFieldToControlName
        }
      }
    }
  }

  private readonly backendToFormPath: Record<string, string> = {
    security_department_site: 'batch.site',
    title: 'batch.title',
    product: 'batch.product',
    product_type: 'batch.productType',
    product_variant: 'batch.productVariant',
    inspection_type: 'batch.inspectionType',
    receive_samples: 'batch.receiveSamples',
    group_samples: 'batch.groupSamples'
  };

  private readonly backendSampleFieldToControlName: Record<string, string> = {
    quantity: 'numOfAdditionalSamples',
    source_label: 'additionalSamplesSourceLabel',
    template: 'sampleTemplate',
    type: 'additionalSamplesProcessStage',
    level: 'level',
  };

  private subscribeSamplesPanelChange(): void {
    this.datasetForm.controls.createSamples.valueChanges
      .pipe(takeUntil(this.destroy$))
      .subscribe(val => {
        if (val) {
          this.batchFormClass = 'col-12 batch-narrow';
          this.samplesFormClass = 'col-12 samples-wide';
        } else {
          this.batchFormClass = 'col-12 batch-half';
          this.samplesFormClass = 'col-12 samples-half';
        }
      });
  }

  private subscribeCreateQcBatchesChanges(): void {
    this.batchFormGroup.controls.createQcBatches.valueChanges
      .pipe(takeUntil(this.destroy$))
      .subscribe(createQcBatches => {
        if (!createQcBatches) {
          this.batchFormGroup.controls.createQcMethods.disable();
          this.batchFormGroup.controls.createQcMethods.setValue(false);
        } else {
          this.batchFormGroup.controls.createQcMethods.enable();
        }
      });
  }

  private subscribeProductChanges(): void {
    this.productControl.valueChanges.pipe(
      debounceTime(500),
      distinctUntilChanged(),
      tap((productId) => this.handleProductChange(productId)),
      filter(productId => productId?.length === 8),
      switchMap(productId => this.fetchProductVariants(productId)),
      takeUntil(this.destroy$)
    ).subscribe(response => this.setPVOptionsFromResponse(response));
  }

  private subscribeProductVariantChanges(): void {
    this.productVariantControl.valueChanges.pipe(
      debounceTime(200),
      distinctUntilChanged(),
      tap((variantId) => this.handleVariantChange(variantId)),
      filter(variantId => !!variantId),
      switchMap(variantId => this.fetchMultipleOptions(variantId)),
      takeUntil(this.destroy$)
    ).subscribe(response => this.setOptionsFromResponse(response));
  }

  private fetchProductVariants(productId: string): Observable<ProductVariantsResponse> {
    this.optionsFacade.setLoadingPV(true);
    return this.datasetService.fetchProductVariants(productId).pipe(
      catchError((error: unknown) => this.handleFetchOptionsError(error)),
      finalize(() => this.optionsFacade.setLoadingPV(false))
    );
  }

  private fetchMultipleOptions(variantId: string): Observable<MultipleOptionsResponse> {
    this.optionsFacade.setLoading(true);
    return this.datasetService.fetchMultipleOptionsOnVariantChange(variantId).pipe(
      catchError((error: unknown) => this.handleFetchOptionsError(error)),
      finalize(() => this.optionsFacade.setLoading(false))
    );
  }

  private handleFetchOptionsError(error: unknown): Observable<never> {
    console.error(this.ERR_MSG_FETCH_OPTIONS, error);
    this.toastService.showError(this.ERR_MSG_FETCH_OPTIONS);
    return EMPTY;
  }

  private toSelectItems(items: string[]): SelectItem[] {
    return items.map((v: string) => ({label: v, value: v}));
  }

  private setPVOptionsFromResponse(response: ProductVariantsResponse): void {
    this.optionsFacade.setProductVariants(this.toSelectItems(response.product_variants));
  }

  private setOptionsFromResponse(response: MultipleOptionsResponse): void {
    this.optionsFacade.setInspectionTypes(this.toSelectItems(response.inspection_types));
    this.optionsFacade.setLevels(this.toSelectItems(response.levels));
    this.optionsFacade.setProcessStages(this.toSelectItems(response.process_stages));
    this.optionsFacade.setSourceLabels(this.toSelectItems(response.source_labels));
  }

  private handleProductChange(productId: string): void {
    this.optionsFacade.setValidProductProvided(productId?.length === 8);
    this.optionsFacade.clearProductVariants();
    this.datasetForm.controls.batch.controls.productVariant.reset();
    this.datasetForm.controls.batch.controls.productVariant.markAsPristine();
  }

  private handleVariantChange(variantId: string ): void {
    this.clearOptionsOnVariantChange();
    this.resetDependantBatchControls()
    this.resetDependantSamplesControls();
    this.optionsFacade.setProductVariantSelected(!!variantId);
  }

  private clearOptionsOnVariantChange(): void {
    this.optionsFacade.clearInspectionTypes();
    this.optionsFacade.clearLevels();
    this.optionsFacade.clearProcessStages();
    this.optionsFacade.clearSourceLabels();
  }

  private resetDependantBatchControls(): void {
    this.batchFormGroup.controls.inspectionType.reset();
    this.batchFormGroup.controls.inspectionType.markAsPristine();
  }

  private resetDependantSamplesControls(): void {
    this.samplesFormArray.controls.forEach(sampleGroup => {
      sampleGroup.controls.level.reset();
      sampleGroup.controls.level.markAsPristine();
      sampleGroup.controls.additionalSamplesProcessStage.reset();
      sampleGroup.controls.additionalSamplesProcessStage.markAsPristine();
      sampleGroup.controls.additionalSamplesSourceLabel.reset();
      sampleGroup.controls.additionalSamplesSourceLabel.markAsPristine();
    });
  }

  private get productControl(): FormControl<string> {
    return this.datasetForm.controls.batch.controls.product;
  }

  private get productVariantControl(): FormControl<string | null> {
    return this.datasetForm.controls.batch.controls.productVariant;
  }

  private get samplesFormArray(): FormArray<FormGroup<SamplesItemFormModel>> {
    return this.datasetForm.controls.samples;
  }

  private get batchFormGroup(): FormGroup<BatchFormModel> {
    return this.datasetForm.controls.batch;
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

}
