import {AbstractControl, ValidationErrors, ValidatorFn} from "@angular/forms";

export function noLeadingZeroValidator(): ValidatorFn {
  return (control: AbstractControl): ValidationErrors | null => {
    const value = control.value;
    if (value === null || value === undefined || value === '') {
      return null;
    }

    const textValue = String(value);
    if (textValue === '0') {
      return {leadingZero: true};
    }

    if (textValue.length > 1 && textValue.startsWith('0')) {
      return {leadingZero: true};
    }

    return null;
  };
}
