import {Component, Input, OnDestroy, OnInit} from '@angular/core';
import {FormControl, FormGroup, FormsModule, ReactiveFormsModule} from "@angular/forms";
import {SelectItem} from "primeng/api";
import {MdTextFieldComponent} from "../../shared/form/md-text-field/md-text-field.component";
import {MdDropdownComponent} from "../../shared/form/md-dropdown/md-dropdown.component";
import {BatchFormModel} from "../dataset-form-model";
import {forkJoin, Subject} from "rxjs";
import {ToastService} from "../../shared/toast/toast.service";
import {DatasetService} from "../dataset.service";
import {DatasetOptionsFacade} from "../dataset-options.facade";
import {AsyncPipe, NgClass} from "@angular/common";
import {CheckboxModule} from "primeng/checkbox";
import {TooltipModule} from "primeng/tooltip";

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
export class BatchFormComponent implements OnInit, OnDestroy {
  @Input({required: true})
  batchForm!: FormGroup<BatchFormModel>;

  productTypes: SelectItem[] = [];
  sites: SelectItem[] = [];
  fetchingData = false;

  private readonly destroy$ = new Subject<void>();

  constructor(private datasetService: DatasetService,
              private toastService: ToastService,
              public optionsFacade: DatasetOptionsFacade) {
  }

  ngOnInit() {
    this.fetchData();
  }

  private fetchData() {
    this.fetchingData = true;
    forkJoin({
      sites: this.datasetService.fetchSitesOptions(),
      productTypes: this.datasetService.fetchProductTypes()
    }).subscribe(
      ({sites, productTypes}) => {
        this.sites = sites.result.map((s: string) => ({label: s, value: s}));
        this.productTypes = productTypes.batch_types.map((pt: string) => ({label: pt, value: pt}));
        this.fetchingData = false;
      },
      error => {
        console.error('Failed to fetch data', error);
        this.toastService.showError('Failed to fetch data for Dataset form');
        this.fetchingData = false;
      }
    );
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  get createQcMethodsControl(): FormControl<boolean> {
    return this.batchForm.controls.createQcMethods;
  }

}
