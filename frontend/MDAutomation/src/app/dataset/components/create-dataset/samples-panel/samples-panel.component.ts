import { Component, Input, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { FormArray, FormBuilder, FormControl, FormGroup } from '@angular/forms';
import { SelectItem } from 'primeng/api';
import { PanelModule } from 'primeng/panel';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';

import { DatasetOptionsFacade } from '../../../facade/dataset-options.facade';
import { CreateDatasetWorkflowFacade } from '../../../facade/create-dataset-workflow.facade';
import { SamplesItemFormModel } from '../../../models/dataset-form.model';
import { buildSamplesItemForm } from '../../../utils/create-dataset-form.utils';
import { SamplesPanelHeaderComponent } from '../samples-panel-header/samples-panel-header.component';
import { SampleSidebarComponent } from '../samples-sidebar/samples-sidebar.component';
import { SamplesTableComponent } from '../samples-table/samples-table.component';

@Component({
  selector: 'app-samples-panel',
  standalone: true,
  imports: [SamplesPanelHeaderComponent, PanelModule, SamplesTableComponent, SampleSidebarComponent],
  templateUrl: './samples-panel.component.html',
  styleUrls: ['./samples-panel.component.scss']
})
export class SamplesPanelComponent implements OnInit, OnDestroy {
  @Input({ required: true }) switchControl!: FormControl<boolean | null>;
  @Input() smallSwitch = true;
  sampleTemplateOptions: SelectItem[] = [];
  fetchingData = false;

  @Input({ required: true }) samplesArray!: FormArray<FormGroup<SamplesItemFormModel>>;
  sidebarSamplesForm!: FormGroup<SamplesItemFormModel>;

  @ViewChild(SampleSidebarComponent)
  samplesSidebar!: SampleSidebarComponent;

  @ViewChild('panel') panel!: { collapsed: boolean; toggle: (event: MouseEvent) => void };

  private readonly destroy$ = new Subject<void>();

  constructor(
    private readonly fb: FormBuilder,
    private readonly optionsFacade: DatasetOptionsFacade,
    private readonly createWorkflowFacade: CreateDatasetWorkflowFacade
  ) {}

  ngOnInit(): void {
    this.sidebarSamplesForm = this.buildSamplesForm();
    this.subscribeTemplateOptions();
    this.subscribeSwitchChanges();
    this.subscribeDependantControlsEnabled();
  }

  private subscribeTemplateOptions(): void {
    this.createWorkflowFacade.sampleTemplates$
      .pipe(takeUntil(this.destroy$))
      .subscribe((items) => (this.sampleTemplateOptions = items));

    this.createWorkflowFacade.fetchingInitialData$
      .pipe(takeUntil(this.destroy$))
      .subscribe((loading) => (this.fetchingData = loading));
  }

  subscribeSwitchChanges(): void {
    this.switchControl.valueChanges
      .pipe(takeUntil(this.destroy$))
      .subscribe((checked: boolean) => {
        if (checked && this.panel.collapsed) {
          this.panel.toggle(new MouseEvent('click'));
        } else if (!checked && !this.panel.collapsed) {
          this.panel.toggle(new MouseEvent('click'));
        }

        if (checked) {
          this.openSamplesCreator();
        }
      });
  }

  subscribeDependantControlsEnabled(): void {
    this.optionsFacade.productVariantSelected$
      .pipe(takeUntil(this.destroy$))
      .subscribe((enabled) => {
        if (!enabled) {
          this.resetDependantSamplesControls();
        }
      });
  }

  resetDependantSamplesControls(): void {
    this.sidebarSamplesForm.controls.level.reset();
    this.sidebarSamplesForm.controls.additionalSamplesSourceLabel.reset();
    this.sidebarSamplesForm.controls.additionalSamplesProcessStage.reset();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  private buildSamplesForm(): FormGroup<SamplesItemFormModel> {
    return buildSamplesItemForm(this.fb);
  }

  openSamplesCreator(): void {
    this.samplesSidebar.openCreate();
    this.resetSidebarSamplesForm();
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

    this.resetSidebarSamplesForm();
  }

  onSidebarCancel(): void {}

  private buildSamplesFormFromValue(
    value: ReturnType<FormGroup<SamplesItemFormModel>['getRawValue']>
  ): FormGroup<SamplesItemFormModel> {
    const form = this.buildSamplesForm();
    form.setValue(value);
    return form;
  }

  private resetSidebarSamplesForm(): void {
    this.sidebarSamplesForm.reset({
      numOfAdditionalSamples: null,
      additionalSamplesProcessStage: null,
      additionalSamplesSourceLabel: null,
      receiveSamples: false,
      sampleTemplate: null,
      level: null
    });
    this.sidebarSamplesForm.markAsPristine();
  }

  private copyErrors(from: FormGroup, to: FormGroup): void {
    to.setErrors(from.errors);

    Object.keys(to.controls).forEach((controlName) => {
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
