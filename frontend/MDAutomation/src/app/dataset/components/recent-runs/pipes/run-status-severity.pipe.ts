import { Pipe, PipeTransform } from '@angular/core';

export type BadgeSeverity = 'success' | 'info' | 'warning' | 'danger' | 'secondary' | 'contrast' | 'primary';

@Pipe({
  name: 'runStatusSeverity',
  standalone: true
})
export class RunStatusSeverityPipe implements PipeTransform {

  transform(status: string | null | undefined): BadgeSeverity {
    const normalizedStatus: string = (status ?? '').trim().toLowerCase();

    if (normalizedStatus === 'success') {
      return 'success';
    }
    if (normalizedStatus === 'error') {
      return 'danger';
    }
    if (normalizedStatus === 'pending') {
      return 'primary';
    }

    return 'secondary';
  }
}
