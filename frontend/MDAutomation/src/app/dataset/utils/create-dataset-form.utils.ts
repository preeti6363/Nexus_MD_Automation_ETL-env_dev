import { FormArray, FormBuilder, FormGroup, Validators } from '@angular/forms';

import { noLeadingZeroValidator } from '../../shared/form/validators';
import { BatchFormModel, DatasetFormModel, SamplesItemFormModel } from '../models/dataset-form.model';

export function buildSamplesItemForm(fb: FormBuilder): FormGroup<SamplesItemFormModel> {
  return fb.nonNullable.group<SamplesItemFormModel>({
    numOfAdditionalSamples: fb.nonNullable.control(null, {
      validators: [Validators.required, Validators.min(1), noLeadingZeroValidator()]
    }),
    additionalSamplesProcessStage: fb.nonNullable.control(null, { validators: [Validators.required] }),
    additionalSamplesSourceLabel: fb.nonNullable.control(null, { validators: [Validators.required] }),
    receiveSamples: fb.nonNullable.control(false),
    sampleTemplate: fb.nonNullable.control(null, { validators: [Validators.required] }),
    level: fb.nonNullable.control(null, { validators: [Validators.required] })
  });
}

export function buildDatasetForm(fb: FormBuilder): FormGroup<DatasetFormModel> {
  return fb.nonNullable.group<DatasetFormModel>({
    batch: fb.nonNullable.group<BatchFormModel>({
      title: fb.nonNullable.control('', Validators.required),
      product: fb.nonNullable.control('', Validators.required),
      productType: fb.nonNullable.control(null, Validators.required),
      productVariant: fb.nonNullable.control(null, Validators.required),
      inspectionType: fb.nonNullable.control(null),
      site: fb.nonNullable.control(null, Validators.required),
      receiveSamples: fb.nonNullable.control(false),
      createQcBatches: fb.nonNullable.control(false),
      groupQcMethods: fb.nonNullable.control({ value: false, disabled: true })
    }),
    createSamples: fb.nonNullable.control(false),
    samples: fb.nonNullable.array<FormGroup<SamplesItemFormModel>>([])
  });
}

export function resetDependentSamplesControls(samplesFormArray: FormArray<FormGroup<SamplesItemFormModel>>): void {
  samplesFormArray.controls.forEach((sampleGroup) => {
    sampleGroup.controls.level.reset();
    sampleGroup.controls.level.markAsPristine();
    sampleGroup.controls.additionalSamplesProcessStage.reset();
    sampleGroup.controls.additionalSamplesProcessStage.markAsPristine();
    sampleGroup.controls.additionalSamplesSourceLabel.reset();
    sampleGroup.controls.additionalSamplesSourceLabel.markAsPristine();
  });
}

