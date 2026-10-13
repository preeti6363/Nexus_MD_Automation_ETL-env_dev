import { FormBuilder } from '@angular/forms';

import { buildSpecificationSearchForm } from './specification-search-form.utils';

describe('specification-search-form.utils', () => {
  const formBuilder = new FormBuilder();

  it('builds a typed form with optional spec ID, version, and reference-key filters', () => {
    const form = buildSpecificationSearchForm(formBuilder);

    expect(form.controls.spec_id.value).toBe('');
    expect(form.controls.spec_version.value).toBe('');
    expect(form.controls.reference_key.value).toBe('');
    expect(form.controls.spec_id.valid).toBeTrue();
    expect(form.controls.spec_version.valid).toBeTrue();
    expect(form.controls.reference_key.valid).toBeTrue();
  });

  it('accepts a whitespace-only specification identifier', () => {
    const form = buildSpecificationSearchForm(formBuilder);

    form.controls.spec_id.setValue('   ');

    expect(form.controls.spec_id.valid).toBeTrue();
  });

  it('accepts a whitespace-only reference key', () => {
    const form = buildSpecificationSearchForm(formBuilder);

    form.controls.reference_key.setValue('   ');

    expect(form.controls.reference_key.valid).toBeTrue();
  });
});
