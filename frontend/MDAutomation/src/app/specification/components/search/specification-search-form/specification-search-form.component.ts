import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Button } from 'primeng/button';

import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { SpecificationSearchFormModel, SpecificationSearchFormValue } from '../../../models/specification.model';
import { buildSpecificationSearchForm } from '../../../utils/specification-search-form.utils';

/**
 * Presentation-only, standalone typed reactive form. Owns no workflow state:
 * it renders the search filters and emits the raw (unnormalized) values on
 * submit via the `search` output. Normalization/trimming is the facade's job.
 */
@Component({
  selector: 'app-specification-search-form',
  standalone: true,
  imports: [ReactiveFormsModule, MdTextFieldComponent, Button],
  templateUrl: './specification-search-form.component.html',
  styleUrls: ['./specification-search-form.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationSearchFormComponent {
  @Input()
  loading = false;

  @Input()
  selectionCount = 0;

  @Output()
  readonly search = new EventEmitter<SpecificationSearchFormValue>();

  @Output()
  readonly openSelections = new EventEmitter<void>();

  readonly form: FormGroup<SpecificationSearchFormModel>;

  constructor(formBuilder: FormBuilder) {
    this.form = buildSpecificationSearchForm(formBuilder);
  }

  submit(): void {
    this.search.emit(this.form.getRawValue());
  }
}
