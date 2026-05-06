import {Component, ContentChild, HostBinding, Input, OnInit, TemplateRef} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormControl, ReactiveFormsModule} from '@angular/forms';
import {DropdownModule} from 'primeng/dropdown';
import {AutoCompleteModule} from 'primeng/autocomplete';
import {TooltipModule} from 'primeng/tooltip';
import {ValidationErrorConfig} from "../validation-error-config";
import {SelectItem} from "primeng/api";

enum FilterType {
  EDIT = 'edit',
  SEARCH = 'search',
  NONE = 'none'
}

@Component({
  selector: 'app-md-dropdown',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    DropdownModule,
    AutoCompleteModule,
    TooltipModule
  ],
  templateUrl: './md-dropdown.component.html',
  styleUrls: ['./md-dropdown.component.css']
})
export class MdDropdownComponent implements OnInit {

  @Input() control!: FormControl;
  @Input() controlName!: string;

  @Input() options: SelectItem[] = [];

  @Input() disableAsterisk: boolean = false;
  @Input() label: string = '';
  @Input() controlDisabledText: string = '';
  @Input() placeholder: string = '';
  @Input() tooltipText?: string;
  @Input() loading = false;
  @Input() disabled: boolean = false;
  @Input() showClear = false;

  @Input() filterType?: FilterType | string = FilterType.NONE;

  @HostBinding('class.full-width')
  @Input() fullWidth: boolean = true;

  isEditable = false;
  isSearchable = false;

  @Input() validationErrors: ValidationErrorConfig[] = [];

  @ContentChild('tooltipTemplate') tooltipTemplate?: TemplateRef<any>;

  ngOnInit() {
    this.isSearchable = this.filterType === FilterType.SEARCH;
    this.isEditable = this.filterType === FilterType.EDIT;
  }

  get showErrors(): boolean {
    return !!this.control && this.control.invalid
      && (this.control.dirty || this.control.touched);
  }

  get showBackendErrors(): boolean {
    return !!this.control?.errors?.['backend'];
  }
}
