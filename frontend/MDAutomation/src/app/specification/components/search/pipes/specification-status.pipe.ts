import { Pipe, PipeTransform } from '@angular/core';

export type SpecificationStatusSeverity = 'success' | 'info' | 'secondary';

export interface SpecificationStatusPresentation {
  label: string;
  severity?: SpecificationStatusSeverity;
  styleClass?: string;
  isPill: boolean;
}

const UNKNOWN_STATUS: SpecificationStatusPresentation = {
  label: '—',
  isPill: false
};

@Pipe({
  name: 'specificationStatus',
  standalone: true
})
export class SpecificationStatusPipe implements PipeTransform {
  transform(status: string | null | undefined): SpecificationStatusPresentation {
    switch (status) {
      case 'A':
        return {
          label: 'Active',
          severity: 'success',
          styleClass: 'specification-status--active',
          isPill: true
        };
      case 'C':
        return {
          label: 'Current',
          severity: 'success',
          isPill: true
        };
      case 'E':
        return {
          label: 'Expired',
          severity: 'secondary',
          isPill: true
        };
      case 'P':
        return {
          label: 'Provisional',
          severity: 'info',
          isPill: true
        };
      default:
        return status === null || status === undefined ? UNKNOWN_STATUS : {
          label: status,
          isPill: false
        };
    }
  }
}
