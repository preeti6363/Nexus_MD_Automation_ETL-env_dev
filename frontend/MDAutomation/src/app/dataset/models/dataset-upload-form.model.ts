import { FormControl } from '@angular/forms';

export interface UploadDatasetFormModel {
  title: FormControl<string>;
  file: FormControl<File | null>;
}

