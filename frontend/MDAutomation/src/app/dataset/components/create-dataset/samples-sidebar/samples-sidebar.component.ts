import {SidebarModule} from "primeng/sidebar";
import {SamplesItemFormComponent} from "../samples-item-form/samples-item-form.component";
import {Button} from "primeng/button";
import {Component, EventEmitter, Input, Output} from "@angular/core";
import {FormGroup} from "@angular/forms";
import { SamplesItemFormModel } from '../../../models/dataset-form.model';
import { SelectItem } from 'primeng/api';

@Component({
  selector: 'app-samples-sidebar',
  templateUrl: './samples-sidebar.component.html',
  standalone: true,
  imports: [SidebarModule, SamplesItemFormComponent, Button]
})
export class SampleSidebarComponent {
  @Input() form!: FormGroup<SamplesItemFormModel>;
  @Input() sampleTemplateOptions: SelectItem[] = [];
  @Input() fetchingData = false;
  @Output() save = new EventEmitter<FormGroup<SamplesItemFormModel> | null>();
  @Output() cancel = new EventEmitter<void>();

  visible: boolean = false;
  editingSamplesForm: FormGroup<SamplesItemFormModel> | null = null;
  mode: 'create' | 'edit' = 'create';

  openCreate(): void {
    this.editingSamplesForm = null;
    this.mode = 'create';
    this.visible = true;
  }

  openEdit(formToEdit: FormGroup<SamplesItemFormModel>): void {
    this.editingSamplesForm = formToEdit;
    this.form.markAllAsTouched();
    this.mode = 'edit';
    this.visible = true;
  }

  onCancel(): void {
    this.editingSamplesForm = null;
    this.cancel.emit();
    this.visible = false;
  }

  onSave(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.save.emit(this.editingSamplesForm);
    this.visible = false;
  }
}
