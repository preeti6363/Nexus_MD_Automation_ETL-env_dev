import {Component, ContentChild, Input, TemplateRef} from '@angular/core';
import {CommonModule} from '@angular/common';
import {ReactiveFormsModule, FormControl} from '@angular/forms';
import {InputTextModule} from 'primeng/inputtext';
import {TooltipModule} from 'primeng/tooltip';
import {ValidationErrorConfig} from "../validation-error-config";
import {InputMaskModule} from "primeng/inputmask";

@Component({
  selector: 'app-md-text-field',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    InputTextModule,
    TooltipModule,
    InputMaskModule
  ],
  templateUrl: './md-text-field.component.html',
  styleUrls: ['./md-text-field.component.css']
})
export class MdTextFieldComponent {

  @Input() control!: FormControl;
  @Input() controlName!: string;
  @Input() label: string = '';
  @Input() placeholder: string = '';
  @Input() disableAsterisk: boolean = false;
  @Input() tooltipText?: string;
  @Input() validationErrors: ValidationErrorConfig[] = [];

  @Input() digitsOnly: boolean = false;
  @Input() maxLength?: number;

  @Input() withInputMask: boolean = false;

  @ContentChild('tooltipTemplate') tooltipTemplate?: TemplateRef<any>;


  onInput(event: Event): void {
    if (!this.digitsOnly) {
      return;
    }
    const input = event.target as HTMLInputElement;
    let value = input.value.replace(/\D/g, '');
    if (this.maxLength) {
      value = value.slice(0, this.maxLength);
    }
    input.value = value;
    if (this.control) {
      this.control.setValue(value, { emitEvent: true });
    }
  }

  get showErrors(): boolean {
    const ctrl = this.control;
    return !!ctrl && ctrl.invalid && (ctrl.dirty || ctrl.touched);
  }

  get showBackendErrors(): boolean {
    return !!this.control?.errors?.['backend'];
  }

  get hasVisibleErrors(): boolean {
    return this.showErrors || this.showBackendErrors;
  }

  get errorMessageId(): string {
    return `${this.controlName}-errors`;
  }
}
