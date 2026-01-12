import {Component, Input, OnInit} from '@angular/core';
import {FormGroup, FormsModule, ReactiveFormsModule} from "@angular/forms";
import {SelectItem} from "primeng/api";
import {MdTextFieldComponent} from "../../shared/form/md-text-field/md-text-field.component";
import {MdDropdownComponent} from "../../shared/form/md-dropdown/md-dropdown.component";
import {BatchFormModel} from "../dataset-form-model";
import {forkJoin} from "rxjs";
import {ToastService} from "../../shared/toast/toast.service";
import {DatasetService} from "../dataset.service";

@Component({
  selector: 'app-batch-form',
  templateUrl: './batch-form.component.html',
  styleUrls: ['./batch-form.component.css'],
  imports: [
    FormsModule,
    ReactiveFormsModule,
    MdTextFieldComponent,
    MdDropdownComponent
  ],
  standalone: true
})
export class BatchFormComponent implements OnInit {
  @Input({required: true})
  batchForm!: FormGroup<BatchFormModel>;

  productTypes = [] as SelectItem[];
  inspectionTypes: SelectItem[];
  sites: SelectItem[] = [];

  sitesLoaded = false;
  fetchingData = false;

  constructor(private datasetService: DatasetService,
              private toastService: ToastService) {
  }

  ngOnInit() {
    this.fetchData();
  }

  private fetchData() {
    this.fetchingData = true;
    forkJoin({
      sites: this.datasetService.fetchSitesOptions(),
      productTypes: this.datasetService.fetchProductTypes(),
      inspectionTypes: this.datasetService.fetchInspectionTypes()
    }).subscribe(
      ({sites, productTypes, inspectionTypes}) => {
        this.sites = sites.result.map((s: string) => ({label: s, value: s}));
        this.productTypes = productTypes.batch_types.map((pt: string) => ({label: pt, value: pt}));
        this.inspectionTypes = inspectionTypes.inspection_types.map((it: string) => ({label: it, value: it}));
        this.fetchingData = false;
      },
      error => {
        console.error('Failed to fetch data', error);
        this.toastService.showError('Failed to fetch data for Dataset form');
        this.fetchingData = false;
      }
    );
  }

}
