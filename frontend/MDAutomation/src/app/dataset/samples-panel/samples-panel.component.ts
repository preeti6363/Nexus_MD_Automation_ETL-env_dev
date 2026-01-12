import {Component, Input, OnDestroy, OnInit, ViewChild,} from '@angular/core';
import {
  FormArray,
  FormBuilder,
  FormControl,
  FormGroup,
  Validators
} from '@angular/forms';
import {PanelModule} from 'primeng/panel';
import {Subscription} from 'rxjs';
import {SamplesPanelHeaderComponent} from "../samples-panel-header/samples-panel-header.component";
import {SamplesTableComponent} from "../samples-table/samples-table.component";
import {SampleSidebarComponent} from "../samples-sidebar/samples-sidebar.component";
import {SamplesItemFormModel} from "../dataset-form-model";
import {noLeadingZeroValidator} from "../../shared/form/validators";

@Component({
  selector: 'app-samples-panel',
  standalone: true,
  imports: [
    SamplesPanelHeaderComponent,
    PanelModule,
    SamplesTableComponent,
    SampleSidebarComponent
  ],
  templateUrl: './samples-panel.component.html',
  styleUrls: ['./samples-panel.component.css']
})
export class SamplesPanelComponent implements OnInit, OnDestroy {
  @Input({required: true}) switchControl!: FormControl<boolean | null>;
  @Input() smallSwitch: boolean = true;

  @Input({required: true}) samplesArray!: FormArray<FormGroup<SamplesItemFormModel>>;
  sidebarSamplesForm!: FormGroup<SamplesItemFormModel>;
  @ViewChild(SampleSidebarComponent)
  samplesSidebar!: SampleSidebarComponent;

  @ViewChild('panel') panel: any;

  private valueChangesSub?: Subscription;

  constructor(private fb: FormBuilder) {
  }

  ngOnInit(): void {
    this.sidebarSamplesForm = this.buildSamplesForm();
    this.handleSwitchChanges();
  }

  handleSwitchChanges() {
    this.valueChangesSub = this.switchControl.valueChanges.subscribe((checked: boolean) => {
      if (checked && this.panel.collapsed) {
        this.panel.toggle(new MouseEvent('click'));
      } else if (!checked && !this.panel.collapsed) {
        this.panel.toggle(new MouseEvent('click'));
      }

      if (checked) {
        this.openSamplesCreator()
      }
    });
  }

  ngOnDestroy(): void {
    if (this.valueChangesSub) {
      this.valueChangesSub.unsubscribe();
    }
  }

  private buildSamplesForm(): FormGroup<SamplesItemFormModel> {
    return this.fb.nonNullable.group<SamplesItemFormModel>({
      numOfAdditionalSamples: this.fb.nonNullable.control(null, {validators: [Validators.required, Validators.min(1), noLeadingZeroValidator()]}),
      additionalSamplesProcessStage: this.fb.nonNullable.control(null, {validators: [Validators.required]}),
      additionalSamplesSourceLabel: this.fb.nonNullable.control(null, {validators: [Validators.required]}),
      receiveSamples: this.fb.nonNullable.control(false, []),
      sampleTemplate: this.fb.nonNullable.control(null, {validators: [Validators.required]}),
    });
  }

  openSamplesCreator(): void {
    this.resetNewSampleForm();
    this.samplesSidebar.openCreate();
  }

  openSamplesEditor(sampleForm: FormGroup<SamplesItemFormModel>): void {
    this.sidebarSamplesForm.reset(sampleForm.getRawValue());
    this.copyErrors(sampleForm, this.sidebarSamplesForm);
    this.samplesSidebar.openEdit(sampleForm);
  }

  removeSample(sampleForm: FormGroup<SamplesItemFormModel>): void {
    this.samplesArray.removeAt(this.samplesArray.controls.indexOf(sampleForm));
  }

  onSidebarSave(formToEdit: FormGroup<SamplesItemFormModel> | null): void {
    const value = this.sidebarSamplesForm.getRawValue();

    if (formToEdit) {
      formToEdit.setValue(value);
    } else {
      const sampleGroup = this.buildSamplesFormFromValue(value);
      this.samplesArray.push(sampleGroup);
    }

    this.resetNewSampleForm();
  }

  onSidebarCancel(): void {

  }

  private buildSamplesFormFromValue(value: any): FormGroup<SamplesItemFormModel> {
    const form = this.buildSamplesForm();
    form.setValue(value);
    return form;
  }

  private resetNewSampleForm(): void {
    this.sidebarSamplesForm.reset({
      numOfAdditionalSamples: null,
      additionalSamplesProcessStage: null,
      additionalSamplesSourceLabel: null,
      receiveSamples: false,
      sampleTemplate: null
    });
  }

  private copyErrors(from: FormGroup, to: FormGroup): void {
    to.setErrors(from.errors);

    Object.keys(to.controls).forEach(controlName => {
      const fromControl = from.get(controlName);
      const toControl = to.get(controlName);

      if (!fromControl || !toControl) {
        return;
      }

      toControl.setErrors(fromControl.errors);
      if (fromControl.touched) {
        toControl.markAsTouched();
      }
      if (fromControl.dirty) {
        toControl.markAsDirty();
      }
    });
  }

}
