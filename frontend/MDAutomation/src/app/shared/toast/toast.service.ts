import {Injectable} from '@angular/core';
import {MessageService} from 'primeng/api';

@Injectable({
  providedIn: 'root'
})
export class ToastService {
  constructor(private msgService: MessageService) {
  }

  showSuccess(msg: string): void {
    this.msgService.add({
      severity: 'success',
      summary: 'Success',
      detail: msg
    });
  }

  showError(msg: string): void {
    this.msgService.add({
      severity: 'error',
      summary: 'Error',
      detail: msg
    });
  }

  showInfo(msg: string): void {
    this.msgService.add({
      severity: 'info',
      summary: 'Info',
      detail: msg
    });
  }

  showWarn(msg: string): void {
    this.msgService.add({
      severity: 'warn',
      summary: 'Warning',
      detail: msg
    });
  }
}
