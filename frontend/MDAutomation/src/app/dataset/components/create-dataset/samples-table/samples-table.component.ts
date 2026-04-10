import {Component, EventEmitter, Input, Output} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormArray, FormGroup} from '@angular/forms';
import {TableModule} from 'primeng/table';
import {Button} from 'primeng/button';
import { SamplesItemFormModel } from '../../../models/dataset-form.model';

@Component({
  selector: 'app-samples-table',
  standalone: true,
  imports: [
    CommonModule,
    TableModule,
    Button
  ],
  templateUrl: './samples-table.component.html',
  styleUrls: ['./samples-table.component.scss']
})
export class SamplesTableComponent {

  @Input({required: true})
  samples!: FormArray<FormGroup<SamplesItemFormModel>>;

  @Output()
  editSample = new EventEmitter<FormGroup<SamplesItemFormModel>>();

  @Output()
  removeSample = new EventEmitter<FormGroup<SamplesItemFormModel>>();

  onEditClick(sampleForm: FormGroup<SamplesItemFormModel>): void {
    this.editSample.emit(sampleForm);
  }

  onRemoveClick(sampleForm: FormGroup<SamplesItemFormModel>): void {
    this.removeSample.emit(sampleForm);
  }
}
