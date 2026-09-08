import { FormBuilder, FormGroup, Validators } from '@angular/forms';

import { UploadDatasetFormModel } from '../models/dataset-upload-form.model';

export function buildUploadDatasetForm(fb: FormBuilder): FormGroup<UploadDatasetFormModel> {
  return fb.group<UploadDatasetFormModel>({
    title: fb.nonNullable.control('', Validators.required),
    file: fb.control<File | null>(null, Validators.required)
  });
}

