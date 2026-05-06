import { Injectable } from '@angular/core';
import { AbstractControl, FormArray, FormGroup } from '@angular/forms';

export type FieldErrorsResponse = Record<string, string[]>;

export interface ListErrorConfig {
  formArrayPath: string;
  itemFieldToControlName: Record<string, string>;
}

export interface ApplyErrorsConfig {
  flatFieldToFormPath: Record<string, string>;
  listFields?: Record<string, ListErrorConfig>;
  errorKey?: string; // default: 'backend'
}

@Injectable({ providedIn: 'root' })
export class BackendValidationErrorService {

  public isValidationErrorPayload(value: unknown, listFields: string[] = []): value is FieldErrorsResponse & Record<string, unknown> {
    if (!this.isObjectRecord(value)) {
      return false;
    }

    if (!this.hasOnlyStringArrayValuesExceptLists(value, listFields)) {
      return false;
    }

    return this.hasValidListFieldErrors(value, listFields);
  }

  public applyValidationErrors(form: FormGroup, payload: unknown, config: ApplyErrorsConfig): void {
    if (!this.isObjectRecord(payload)) {
      return;
    }

    const errorKey = config.errorKey ?? 'backend';

    this.applyFlatFieldErrors(form, payload, config.flatFieldToFormPath, config.listFields, errorKey);

    if (config.listFields) {
      this.applyListFieldErrors(form, payload, config.listFields, errorKey);
    }
  }

  // -----------------------
  // Validation helpers
  // -----------------------

  private isObjectRecord(value: unknown): value is Record<string, unknown> {
    return !!value && typeof value === 'object';
  }

  private isStringArray(value: unknown): value is string[] {
    return Array.isArray(value) && value.every(x => typeof x === 'string');
  }

  private hasOnlyStringArrayValuesExceptLists(obj: Record<string, unknown>, listFields: string[]): boolean {
    for (const [key, val] of Object.entries(obj)) {
      if (listFields.includes(key)) {
        continue;
      }
      if (!this.isStringArray(val)) {
        return false;
      }
    }
    return true;
  }

  private hasValidListFieldErrors(obj: Record<string, unknown>, listFields: string[]): boolean {
    for (const listField of listFields) {
      const listVal = obj[listField];
      if (listVal === undefined) {
        continue;
      }
      if (!Array.isArray(listVal)) {
        return false;
      }
      if (!this.isListOfFieldErrorObjects(listVal)) {
        return false;
      }
    }
    return true;
  }

  private isListOfFieldErrorObjects(value: unknown[]): boolean {
    for (const item of value) {
      if (!this.isObjectRecord(item)) {
        return false;
      }
      for (const v of Object.values(item)) {
        if (!this.isStringArray(v)) {
          return false;
        }
      }
    }
    return true;
  }

  // -----------------------
  // Apply helpers
  // -----------------------

  private applyFlatFieldErrors(
    form: FormGroup,
    errorObject: Record<string, unknown>,
    flatFieldToFormPath: Record<string, string>,
    listFields: Record<string, ListErrorConfig> | undefined,
    errorKey: string
  ): void {
    for (const [backendField, value] of Object.entries(errorObject)) {
      if (listFields && backendField in listFields) {
        continue;
      }
      if (!this.isStringArray(value)) {
        continue;
      }

      const formPath = flatFieldToFormPath[backendField];
      if (!formPath) {
        continue;
      }

      const control = form.get(formPath);
      if (!control) {
        continue;
      }

      this.setControlBackendError(control, errorKey, value.join(' '));
    }
  }

  private applyListFieldErrors(
    form: FormGroup,
    errorObject: Record<string, unknown>,
    listFields: Record<string, ListErrorConfig>,
    errorKey: string
  ): void {
    for (const [backendListField, listConfig] of Object.entries(listFields)) {
      const listValue = errorObject[backendListField];
      if (!Array.isArray(listValue)) {
        continue;
      }

      const arrayControl = form.get(listConfig.formArrayPath);
      if (!(arrayControl instanceof FormArray)) {
        continue;
      }

      this.applyErrorsToFormArray(arrayControl, listValue, listConfig, errorKey);
    }
  }

  private applyErrorsToFormArray(
    formArray: FormArray,
    listValue: unknown[],
    listConfig: ListErrorConfig,
    errorKey: string
  ): void {
    listValue.forEach((itemErrors, index) => {
      if (!this.isObjectRecord(itemErrors)) {
        return;
      }

      const groupControl = formArray.at(index);
      if (!(groupControl instanceof FormGroup)) {
        return;
      }

      this.applyErrorsToFormGroup(groupControl, itemErrors, listConfig.itemFieldToControlName, errorKey);
    });
  }

  private applyErrorsToFormGroup(
    group: FormGroup,
    itemErrors: Record<string, unknown>,
    backendFieldToControlName: Record<string, string>,
    errorKey: string
  ): void {
    for (const [backendField, value] of Object.entries(itemErrors)) {
      if (!this.isStringArray(value)) {
        continue;
      }

      const message = value.join(' ');
      const controlName = backendFieldToControlName[backendField];

      if (!controlName) {
        this.setControlBackendError(group, errorKey, message);
        continue;
      }

      const control = group.get(controlName);
      if (!control) {
        this.setControlBackendError(group, errorKey, message);
        continue;
      }

      this.setControlBackendError(control, errorKey, message);
    }
  }

  private setControlBackendError(control: AbstractControl, errorKey: string, message: string): void {
    control.setErrors({
      ...control.errors,
      [errorKey]: message
    });
    control.markAsTouched();
  }
}
