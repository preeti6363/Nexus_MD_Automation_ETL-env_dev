import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { Button } from 'primeng/button';
import { DialogModule } from 'primeng/dialog';

@Component({
  selector: 'app-upload-error-dialog',
  standalone: true,
  imports: [CommonModule, DialogModule, Button],
  templateUrl: './upload-error-dialog.component.html',
  styleUrls: ['./upload-error-dialog.component.scss']
})
export class UploadErrorDialogComponent {
  @Input() visible = false;
  @Input() title = 'Upload error';
  @Input() message = '';
  @Input() okLabel = 'Ok';

  @Output() visibleChange = new EventEmitter<boolean>();
  @Output() closed = new EventEmitter<void>();

  onVisibleChange(nextVisible: boolean): void {
    this.visible = nextVisible;
    this.visibleChange.emit(nextVisible);

    if (!nextVisible) {
      this.closed.emit();
    }
  }

  close(): void {
    this.onVisibleChange(false);
  }
}

