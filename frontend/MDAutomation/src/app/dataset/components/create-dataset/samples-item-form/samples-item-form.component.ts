import { AsyncPipe } from '@angular/common';
import { Component, Input } from '@angular/core';
import { FormGroup, ReactiveFormsModule } from '@angular/forms';
import { SelectItem } from 'primeng/api';
import { CheckboxModule } from 'primeng/checkbox';

import { MdDropdownComponent } from '../../../../shared/form/md-dropdown/md-dropdown.component';
import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { DatasetOptionsFacade } from '../../../facade/dataset-options.facade';
import { SamplesItemFormModel } from '../../../models/dataset-form.model';

@Component({
  selector: 'app-samples-item-form',
  templateUrl: './samples-item-form.component.html',
  styleUrls: ['./samples-item-form.component.scss'],
  imports: [
    MdTextFieldComponent,
    MdDropdownComponent,
    CheckboxModule,
    ReactiveFormsModule,
    AsyncPipe
  ],
  standalone: true
})
export class SamplesItemFormComponent {
  @Input() samplesItemForm!: FormGroup<SamplesItemFormModel>;
  @Input() sampleTemplateOptions: SelectItem[] = [];
  @Input() fetchingData = false;

  constructor(public optionsFacade: DatasetOptionsFacade) {}
}
