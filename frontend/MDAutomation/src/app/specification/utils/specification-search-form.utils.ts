import { FormBuilder, FormGroup } from '@angular/forms';

import { SpecificationSearchFormModel } from '../models/specification.model';

export function buildSpecificationSearchForm(formBuilder: FormBuilder): FormGroup<SpecificationSearchFormModel> {
  return formBuilder.nonNullable.group<SpecificationSearchFormModel>({
    spec_id: formBuilder.nonNullable.control(''),
    spec_version: formBuilder.nonNullable.control(''),
    reference_key: formBuilder.nonNullable.control('')
  });
}
