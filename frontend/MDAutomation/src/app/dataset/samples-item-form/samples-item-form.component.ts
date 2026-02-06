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
import {AsyncPipe} from "@angular/common";
import {DatasetOptionsFacade} from "../dataset-options.facade";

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
export class SamplesItemFormComponent implements OnInit {

  @Input() samplesItemForm!: FormGroup<SamplesItemFormModel>;
  fetchingData = false;
  sampleTemplateOptions: SelectItem[] = [];

  constructor(private datasetService: DatasetService,
              private toastService: ToastService,
              public optionsFacade: DatasetOptionsFacade) {
  }

  ngOnInit() {
    this.fetchOptionsData();
  }

  fetchOptionsData() {
    this.fetchingData = true;
    forkJoin({
      templates: this.datasetService.fetchSampleTemplates()
    }).subscribe(({templates}) => {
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
