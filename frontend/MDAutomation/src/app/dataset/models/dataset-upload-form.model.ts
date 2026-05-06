import { FormControl } from '@angular/forms';

export interface UploadDatasetFormModel {
  title: FormControl<string>;
  site: FormControl<string | null>;
  file: FormControl<File | null>;
}

