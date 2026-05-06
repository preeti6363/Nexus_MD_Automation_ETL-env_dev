import { Component, OnDestroy, OnInit } from '@angular/core';
import { NgClass } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { SelectItem } from 'primeng/api';
import { Button } from 'primeng/button';
import { BlockUIModule } from 'primeng/blockui';
import { ProgressSpinnerModule } from 'primeng/progressspinner';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';

import { BatchFormComponent } from '../batch-form/batch-form.component';
import { SamplesPanelComponent } from '../samples-panel/samples-panel.component';
import { CreateDatasetWorkflowFacade } from '../../../facade/create-dataset-workflow.facade';
import { DatasetOptionsFacade } from '../../../facade/dataset-options.facade';
import { DatasetFormModel } from '../../../models/dataset-form.model';
import { buildDatasetForm } from '../../../utils/create-dataset-form.utils';

@Component({
  selector: 'app-create-dataset',
  templateUrl: './create-dataset.component.html',
  styleUrls: ['./create-dataset.component.scss'],
  imports: [
    BatchFormComponent,
    ReactiveFormsModule,
    NgClass,
    SamplesPanelComponent,
    Button,
    BlockUIModule,
    ProgressSpinnerModule
  ],
  providers: [DatasetOptionsFacade, CreateDatasetWorkflowFacade],
  standalone: true
})
export class CreateDatasetComponent implements OnInit, OnDestroy {
  datasetForm!: FormGroup<DatasetFormModel>;
  productTypes: SelectItem[] = [];
  sites: SelectItem[] = [];
  fetchingData = false;
  batchFormClass = 'col-12 batch-half';
  samplesFormClass = 'col-12 samples-half';
  savingDataset = false;
  private readonly destroy$ = new Subject<void>();

  constructor(
    private readonly fb: FormBuilder,
    private readonly workflowFacade: CreateDatasetWorkflowFacade,
    private readonly router: Router
  ) {}

  ngOnInit() {
    this.datasetForm = buildDatasetForm(this.fb);
    this.subscribeWorkflowState();
    this.workflowFacade.init(this.datasetForm, this.destroy$);
    this.subscribeSamplesPanelChange();
  }

  saveDataset(): void {
    this.workflowFacade.saveDataset(this.datasetForm);
  }

  onCancel(): void {
    this.router.navigate(['/home/dataset']);
  }

  private subscribeWorkflowState(): void {
    this.workflowFacade.productTypes$
      .pipe(takeUntil(this.destroy$))
      .subscribe((items) => (this.productTypes = items));

    this.workflowFacade.sites$
      .pipe(takeUntil(this.destroy$))
      .subscribe((items) => (this.sites = items));

    this.workflowFacade.fetchingInitialData$
      .pipe(takeUntil(this.destroy$))
      .subscribe((loading) => (this.fetchingData = loading));

    this.workflowFacade.saving$
      .pipe(takeUntil(this.destroy$))
      .subscribe((saving) => (this.savingDataset = saving));
  }

  private subscribeSamplesPanelChange(): void {
    this.datasetForm.controls.createSamples.valueChanges
      .pipe(takeUntil(this.destroy$))
      .subscribe((val) => {
        if (val) {
          this.batchFormClass = 'col-12 batch-narrow';
          this.samplesFormClass = 'col-12 samples-wide';
        } else {
          this.batchFormClass = 'col-12 batch-half';
          this.samplesFormClass = 'col-12 samples-half';
        }
      });
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
