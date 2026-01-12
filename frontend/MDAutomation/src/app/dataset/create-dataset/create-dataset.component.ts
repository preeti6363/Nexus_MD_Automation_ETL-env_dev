import {Component, Inject, OnInit} from '@angular/core';
import {FormBuilder, FormGroup, ReactiveFormsModule, Validators} from "@angular/forms";
import {NgClass} from "@angular/common";
import {SESSION_STORAGE, StorageService} from "ngx-webstorage-service";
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

@Component({
  selector: 'app-create-dataset',
  templateUrl: './create-dataset.component.html',
  styleUrls: ['./create-dataset.component.css'],
  imports: [
    BatchFormComponent,
    ReactiveFormsModule,
    NgClass,
    SamplesPanelComponent,
    Button,
    BlockUIModule,
    ProgressSpinnerModule
  ],
  standalone: true
})
export class CreateDatasetComponent implements OnInit {

  datasetForm!: FormGroup<DatasetFormModel>;
  batchFormClass = 'col-6';
  savingDataset = false;

  constructor(@Inject(SESSION_STORAGE) private storage: StorageService,
              public datasetService: DatasetService,
              private fb: FormBuilder,
              private toastService: ToastService,
              private errorService: BackendValidationErrorService) {
  }

  ngOnInit() {
    this.buildDatasetForm();
    this.handleSamplesPanelChange();
  }

  private buildDatasetForm(): void {
    this.datasetForm = this.fb.nonNullable.group<DatasetFormModel>({
      batch: this.fb.nonNullable.group<BatchFormModel>({
        title: this.fb.nonNullable.control('', Validators.required),
        product: this.fb.nonNullable.control('', Validators.required),
        productType: this.fb.nonNullable.control(null, Validators.required),
        productVariant: this.fb.nonNullable.control('', Validators.required),
        inspectionType: this.fb.nonNullable.control(null, Validators.required),
        site: this.fb.nonNullable.control(null, Validators.required),
      }),
      createSamples: this.fb.nonNullable.control(false),
      samples: this.fb.nonNullable.array<FormGroup<SamplesItemFormModel>>([])
    });
  }

  saveDataset(): void {
    this.savingDataset = true;
    this.datasetService.saveDataset(this.datasetForm.getRawValue()).subscribe({
      next: () => {
        this.toastService.showSuccess('Dataset created successfully')
        this.datasetForm.controls.samples.clear();
        this.datasetForm.reset();
      },
      error: (res: HttpErrorResponse) => this.handleDatasetSaveError(res),
      complete: () => this.savingDataset = false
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
    inspection_type: 'batch.inspectionType'
  };

  private readonly backendSampleFieldToControlName: Record<string, string> = {
    quantity: 'numOfAdditionalSamples',
    source_label: 'additionalSamplesSourceLabel',
    template: 'sampleTemplate',
    type: 'additionalSamplesProcessStage'
  };

  private handleSamplesPanelChange(): void {
    this.datasetForm.controls.createSamples.valueChanges
      .subscribe(val => {
        if (val) {
          this.batchFormClass = 'col-4';
        } else {
          this.batchFormClass = 'col-6';
        }
      });
  }
}
