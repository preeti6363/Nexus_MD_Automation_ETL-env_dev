import {Component, Input, OnInit} from '@angular/core';
import {FormGroup, ReactiveFormsModule} from "@angular/forms";
import {SelectItem} from "primeng/api";
import {MdTextFieldComponent} from "../../shared/form/md-text-field/md-text-field.component";
import {MdDropdownComponent} from "../../shared/form/md-dropdown/md-dropdown.component";
import {CheckboxModule} from "primeng/checkbox";
import {SamplesItemFormModel} from "../dataset-form-model";
import {forkJoin} from "rxjs";
import {ToastService} from "../../shared/toast/toast.service";
import {DatasetService} from "../dataset.service";

@Component({
  selector: 'app-samples-item-form',
  templateUrl: './samples-item-form.component.html',
  styleUrls: ['./samples-item-form.component.css'],
  imports: [
    MdTextFieldComponent,
    MdDropdownComponent,
    CheckboxModule,
    ReactiveFormsModule
  ],
  standalone: true
})
export class SamplesItemFormComponent implements OnInit {

  @Input() samplesItemForm!: FormGroup<SamplesItemFormModel>;
  fetchingData = false;

  additionalSamplesProcessStageOptions: SelectItem[] = [];
  sourceLabelOptions: SelectItem[] = [];
  sampleTemplateOptions: SelectItem[] = [];

  constructor(private datasetService: DatasetService,
              private toastService: ToastService) {
  }

  ngOnInit() {
    this.fetchOptionsData();
  }

  fetchOptionsData() {
    this.fetchingData = true;
    forkJoin({
      processStages: this.datasetService.fetchSampleProcessStages(),
      sourceLabels: this.datasetService.fetchSampleSourceLabels(),
      templates: this.datasetService.fetchSampleTemplates()
    }).subscribe(({processStages, sourceLabels, templates}) => {
        this.additionalSamplesProcessStageOptions = processStages.process_stages.map((v: string) => ({label: v, value: v}));
        this.sourceLabelOptions = sourceLabels.source_labels.map((v: string) => ({label: v, value: v}));
        this.sampleTemplateOptions = templates.sample_templates.map((v: string) => ({label: v, value: v}));
        this.fetchingData = false;
      },
      error => {
        console.error('Error fetching sample options data', error);
        this.toastService.showError('Error fetching sample options data');
        this.fetchingData = false;
      })
  }
}
