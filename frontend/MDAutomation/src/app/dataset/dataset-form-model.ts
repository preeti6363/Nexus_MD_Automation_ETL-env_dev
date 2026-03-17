import {FormArray, FormControl, FormGroup} from "@angular/forms";

export interface DatasetFormModel {
  batch: FormGroup<BatchFormModel>;
  createSamples: FormControl<boolean>;
  samples: FormArray<FormGroup<SamplesItemFormModel>>;
}

export interface BatchFormModel {
  title: FormControl<string>;
  product: FormControl<string>;
  productType: FormControl<string>;
  productVariant: FormControl<string>;
  inspectionType: FormControl<string>;
  site: FormControl<string>;
  receiveSamples: FormControl<boolean>;
  groupSamples: FormControl<boolean>;
  createQcBatches: FormControl<boolean>;
  createQcMethods: FormControl<boolean>;
}

export interface SamplesItemFormModel {
  numOfAdditionalSamples: FormControl<number>;
  additionalSamplesProcessStage: FormControl<string>;
  additionalSamplesSourceLabel: FormControl<string>;
  receiveSamples: FormControl<boolean>;
  sampleTemplate: FormControl<string>;
  level: FormControl<string>;
}

export type DatasetRawModel = ReturnType<FormGroup<DatasetFormModel>["getRawValue"]>;
