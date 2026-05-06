import { AsyncPipe, NgClass } from '@angular/common';
import { Component, Input } from '@angular/core';
import { FormControl, FormGroup, FormsModule, ReactiveFormsModule } from '@angular/forms';
import { SelectItem } from 'primeng/api';
import { CheckboxModule } from 'primeng/checkbox';
import { TooltipModule } from 'primeng/tooltip';

import { MdDropdownComponent } from '../../../../shared/form/md-dropdown/md-dropdown.component';
import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { DatasetOptionsFacade } from '../../../facade/dataset-options.facade';
import { BatchFormModel } from '../../../models/dataset-form.model';

@Component({
  selector: 'app-batch-form',
  templateUrl: './batch-form.component.html',
  styleUrls: ['./batch-form.component.scss'],
  imports: [
    FormsModule,
    ReactiveFormsModule,
    MdTextFieldComponent,
    MdDropdownComponent,
    AsyncPipe,
    CheckboxModule,
    TooltipModule,
    NgClass
  ],
  standalone: true
})
export class BatchFormComponent {
  @Input({ required: true })
  batchForm!: FormGroup<BatchFormModel>;

  @Input() productTypes: SelectItem[] = [];
  @Input() sites: SelectItem[] = [];
  @Input() fetchingData = false;

  constructor(public optionsFacade: DatasetOptionsFacade) {}

  get groupQcMethodsControl(): FormControl<boolean> {
    return this.batchForm.controls.groupQcMethods;
  }
}
