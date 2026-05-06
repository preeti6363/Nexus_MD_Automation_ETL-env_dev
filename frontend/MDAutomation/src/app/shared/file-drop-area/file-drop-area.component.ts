import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnDestroy, Output } from '@angular/core';

@Component({
  selector: 'app-file-drop-area',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './file-drop-area.component.html',
  styleUrls: ['./file-drop-area.component.scss']
})
export class FileDropAreaComponent implements OnDestroy {
  @Input() acceptedFormats: string[] = ['.xlsx', '.xls', '.csv'];
  @Input() maxFileSizeBytes = 25 * 1024 * 1024;
  @Input() minHeightPx: number | null = null;
  @Input() disabled = false;
  @Input() selectedFileName: string | null | undefined = undefined;
  @Input() set externalErrorMessage(value: string | null) {
    this._externalErrorMessage = value;
    if (value) {
      this.triggerErrorAnimation();
    }
  }
  @Input() mainText = 'Drag & drop file here';
  @Input() subText = 'or click to browse';
  @Input() ariaLabel = 'File upload area';

  @Output() fileSelected = new EventEmitter<File>();
  @Output() validationError = new EventEmitter<string | null>();

  isDragOver = false;
  errorMessage: string | null = null;
  fileInfoAnimate = false;
  errorAnimate = false;
  private internalSelectedFileName: string | null = null;
  private _externalErrorMessage: string | null = null;
  private fileInfoRestartTimeoutId: ReturnType<typeof setTimeout> | null = null;
  private errorRestartTimeoutId: ReturnType<typeof setTimeout> | null = null;

  get displayedFileName(): string | null {
    return this.selectedFileName !== undefined ? this.selectedFileName : this.internalSelectedFileName;
  }

  get displayedErrorMessage(): string | null {
    return this._externalErrorMessage ?? this.errorMessage;
  }

  ngOnDestroy(): void {
    this.clearTimers();
  }

  onFileInfoAnimationEnd(): void {
    this.fileInfoAnimate = false;
  }

  onErrorAnimationEnd(): void {
    this.errorAnimate = false;
  }

  get acceptAttribute(): string {
    return this.normalizedFormats.join(',');
  }

  get formatHint(): string {
    return this.normalizedFormats.join(', ');
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();

    if (!this.disabled) {
      this.isDragOver = true;
    }
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver = false;
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver = false;

    if (this.disabled) {
      return;
    }

    const files = event.dataTransfer?.files;
    if (!files || files.length === 0) {
      return;
    }

    this.processFile(files[0]);
  }

  onFileSelect(event: Event): void {
    const input = event.target as HTMLInputElement;

    if (this.disabled) {
      input.value = '';
      return;
    }

    if (!input.files || input.files.length === 0) {
      return;
    }

    this.processFile(input.files[0]);
    input.value = '';
  }

  openFilePicker(fileInput: HTMLInputElement): void {
    if (this.disabled) {
      return;
    }

    fileInput.click();
  }

  onDropAreaKeydown(event: KeyboardEvent, fileInput: HTMLInputElement): void {
    if (this.disabled) {
      return;
    }

    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      this.openFilePicker(fileInput);
    }
  }

  private processFile(file: File): void {
    const formatError = this.validateFormat(file);
    if (formatError) {
      this.emitValidationError(formatError);
      return;
    }

    const sizeError = this.validateSize(file);
    if (sizeError) {
      this.emitValidationError(sizeError);
      return;
    }

    this.errorMessage = null;
    this.internalSelectedFileName = file.name;
    this.triggerFileInfoAnimation();
    this.validationError.emit(null);
    this.fileSelected.emit(file);
  }

  private validateFormat(file: File): string | null {
    const fileName = file.name.toLowerCase();
    const isAllowed = this.normalizedFormats.some((format) => fileName.endsWith(format));

    if (!isAllowed) {
      return `Unsupported file format. Allowed formats: ${this.formatHint}`;
    }

    return null;
  }

  private validateSize(file: File): string | null {
    if (file.size > this.maxFileSizeBytes) {
      return `File is too large. Maximum allowed size is ${this.formatMaxSizeForMessage()}MB.`;
    }

    return null;
  }

  private formatMaxSizeForMessage(): string {
    const mb = this.maxFileSizeBytes / (1024 * 1024);
    const normalized = Math.max(0.1, Math.round(mb * 10) / 10);
    return Number.isInteger(normalized) ? `${normalized}` : normalized.toFixed(1);
  }

  private emitValidationError(message: string): void {
    this.internalSelectedFileName = null;
    this.errorMessage = message;
    this.triggerErrorAnimation();
    this.validationError.emit(message);
  }

  private triggerFileInfoAnimation(): void {
    this.fileInfoAnimate = false;
    if (this.fileInfoRestartTimeoutId) {
      clearTimeout(this.fileInfoRestartTimeoutId);
    }

    this.fileInfoRestartTimeoutId = setTimeout(() => {
      this.fileInfoAnimate = true;
    }, 0);
  }

  private triggerErrorAnimation(): void {
    this.errorAnimate = false;
    if (this.errorRestartTimeoutId) {
      clearTimeout(this.errorRestartTimeoutId);
    }

    this.errorRestartTimeoutId = setTimeout(() => {
      this.errorAnimate = true;
    }, 0);
  }

  private clearTimers(): void {
    if (this.fileInfoRestartTimeoutId) {
      clearTimeout(this.fileInfoRestartTimeoutId);
      this.fileInfoRestartTimeoutId = null;
    }

    if (this.errorRestartTimeoutId) {
      clearTimeout(this.errorRestartTimeoutId);
      this.errorRestartTimeoutId = null;
    }
  }

  private get normalizedFormats(): string[] {
    if (!this.acceptedFormats || this.acceptedFormats.length === 0) {
      return ['.xlsx', '.xls', '.csv'];
    }

    return this.acceptedFormats.map((format) => {
      const normalized = format.trim().toLowerCase();
      return normalized.startsWith('.') ? normalized : `.${normalized}`;
    });
  }
}

