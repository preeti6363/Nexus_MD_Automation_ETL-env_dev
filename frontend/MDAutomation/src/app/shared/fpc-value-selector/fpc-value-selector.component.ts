import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DialogService } from 'primeng/dynamicdialog';
import { ButtonModule } from 'primeng/button';
import { TooltipModule } from 'primeng/tooltip';
import * as XLSX from 'xlsx';
import { FileImportConfig, FileImportResult } from './file-import-config.interface';
import { ColumnSelectorDialogComponent } from './column-selector-dialog/column-selector-dialog.component';
import { ValidationErrorDialogComponent } from '../validation-error-dialog';

@Component({
  selector: 'app-fpc-value-selector',
  standalone: true,
  imports: [CommonModule, FormsModule, ButtonModule, TooltipModule],
  templateUrl: './fpc-value-selector.component.html',
  styleUrls: ['./fpc-value-selector.component.css'],
  providers: [DialogService]
})
export class FpcValueSelectorComponent {
  @Input() config: FileImportConfig = {
    defaultColumnName: 'Finished Product Name',
    maxFileSize: 5 * 1024 * 1024, // 5MB
    maxItemCount: 100,
    itemValidatorPattern: /^\d{8}$/,
    acceptedFormats: ['.txt', '.csv', '.xlsx', '.xls']
  };

  @Input() disabled: boolean = false;
  @Input() itemCount: number = 0;

  @Output() valuesImported = new EventEmitter<string[]>();
  @Output() importError = new EventEmitter<string>();
  @Output() clearAll = new EventEmitter<void>();

  fileImportError: string = '';
  manualInputValue: string = '';
  isDragOver: boolean = false;

  constructor(private dialogService: DialogService) {}

  onClearAll(): void {
    this.clearAll.emit();
  }

  onFileSelect(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) {
      return;
    }

    const file = input.files[0];
    this.processFile(file);

    input.value = '';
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
    if (files && files.length > 0) {
      this.processFile(files[0]);
    }
  }

  onManualInputSubmit(): void {
    if (!this.manualInputValue || this.manualInputValue.trim().length === 0) {
      return;
    }

    this.processManualInput(this.manualInputValue);
  }

  onManualInputClear(): void {
    this.manualInputValue = '';
  }

  onEnterKeyPress(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.onManualInputSubmit();
    }
  }

  private processManualInput(input: string): void {
    const values = input
      .split(/[\s,;\r\n]+/)
      .map(v => v.trim())
      .filter(v => v.length > 0);

    if (values.length === 0) {
      this.showErrorDialog('Input Error', 'No values found in the input.');
      return;
    }

    if (!this.validateCount(values.length)) {
      return;
    }

    this.processValueList(values);
  }

  private processFile(file: File): void {
    const fileName = file.name.toLowerCase();
    this.fileImportError = '';

    const maxSize = this.config.maxFileSize || 5 * 1024 * 1024;
    if (file.size > maxSize) {
      const errorMsg = `File size exceeds the maximum limit of ${(maxSize / (1024 * 1024)).toFixed(0)}MB. Your file is ${(file.size / (1024 * 1024)).toFixed(2)}MB.`;
      this.showErrorDialog('File Size Error', errorMsg);
      this.importError.emit(errorMsg);
      return;
    }

    const acceptedFormats = this.config.acceptedFormats || ['.txt', '.csv', '.xlsx', '.xls'];
    const isValidFormat = acceptedFormats.some(format => fileName.endsWith(format));

    if (!isValidFormat) {
      this.fileImportError = `Unsupported file format. Please use ${acceptedFormats.join(', ')} files.`;
      this.importError.emit(this.fileImportError);
      return;
    }

    if (fileName.endsWith('.txt') || fileName.endsWith('.csv')) {
      this.readTextFile(file);
    } else if (fileName.endsWith('.xlsx') || fileName.endsWith('.xls')) {
      this.readExcelFile(file);
    }
  }

  private readTextFile(file: File): void {
    const reader = new FileReader();
    reader.onload = (e: ProgressEvent<FileReader>) => {
      const content = e.target?.result as string;
      if (content) {
        this.processTextContent(content);
      }
    };
    reader.onerror = () => {
      const errorMsg = 'Error reading file. Please try again.';
      this.fileImportError = errorMsg;
      this.importError.emit(errorMsg);
    };
    reader.readAsText(file);
  }

  private processTextContent(content: string): void {
    const lines = content.split(/[\r\n]+/).filter(line => line.trim().length > 0);

    if (lines.length === 0) {
      this.showErrorDialog('Import Error', 'No data found in the file.');
      return;
    }

    const firstLine = lines[0];
    const potentialHeaders = firstLine.split(/[,;\t]+/).map(h => h.trim());

    const headerIndex = this.findTargetHeader(potentialHeaders);

    if (headerIndex !== null) {
      this.processDelimitedFileWithHeader(lines, headerIndex);
    } else {
      const allValues: string[] = [];
      lines.forEach(line => {
        const values = line.split(/[,;\t]+/).map(v => v.trim()).filter(v => v.length > 0);
        allValues.push(...values);
      });

      const testValues = allValues.slice(0, Math.min(30, allValues.length));

      if (this.areAllValid(testValues)) {
        if (!this.validateCount(allValues.length)) {
          return;
        }
        this.processValueList(allValues);
      } else if (potentialHeaders.length > 1) {
        this.showColumnSelectorDialog(lines, potentialHeaders);
      } else {
        this.showErrorDialog('Import Error', `Unable to detect product numbers or headers in the file. Please ensure the file contains valid values or has a "${this.config.defaultColumnName}" column header.`);
      }
    }
  }

  private readExcelFile(file: File): void {
    const reader = new FileReader();
    reader.onload = (e: ProgressEvent<FileReader>) => {
      try {
        const data = e.target?.result;
        const workbook = XLSX.read(data, { type: 'array' });
        const firstSheetName = workbook.SheetNames[0];
        const worksheet = workbook.Sheets[firstSheetName];

        const jsonData: any[][] = XLSX.utils.sheet_to_json(worksheet, { header: 1, raw: false, defval: '' });

        if (jsonData.length === 0) {
          this.showErrorDialog('Import Error', 'No data found in the Excel file.');
          return;
        }

        const headers = jsonData[0].map((h: any) => String(h).trim());
        const headerIndex = this.findTargetHeader(headers);

        if (headerIndex !== null) {
          const values = jsonData
            .slice(1)
            .map(row => row[headerIndex])
            .filter(val => val !== null && val !== undefined && String(val).trim().length > 0)
            .map(val => String(val).trim());

          if (!this.validateCount(values.length)) {
            return;
          }

          this.processValueList(values);
        } else {
          const allValues: string[] = [];
          jsonData.forEach(row => {
            row.forEach(cell => {
              if (cell !== null && cell !== undefined) {
                const trimmed = String(cell).trim();
                if (trimmed.length > 0) {
                  allValues.push(trimmed);
                }
              }
            });
          });

          const testValues = allValues.slice(0, Math.min(30, allValues.length));

          if (this.areAllValid(testValues)) {
            if (!this.validateCount(allValues.length)) {
              return;
            }
            this.processValueList(allValues);
          } else if (headers.length > 1 && headers.some(h => h.length > 0)) {
            this.showColumnSelectorDialogForExcel(jsonData, headers);
          } else {
            this.showErrorDialog('Import Error', `Unable to detect values or headers in the Excel file. Please ensure the file contains valid values or has a "${this.config.defaultColumnName}" column header.`);
          }
        }
      } catch (error) {
        console.error('Error parsing Excel file:', error);
        this.showErrorDialog('Import Error', 'Error parsing Excel file. Please ensure the file is valid.');
      }
    };
    reader.onerror = () => {
      this.showErrorDialog('Import Error', 'Error reading file. Please try again.');
    };
    reader.readAsArrayBuffer(file);
  }

  private findTargetHeader(headers: string[]): number | null {
    const targetHeader = this.config.defaultColumnName.toLowerCase();
    for (let i = 0; i < headers.length; i++) {
      if (headers[i].toLowerCase().trim() === targetHeader) {
        return i;
      }
    }
    return null;
  }

  private isValidValue(value: string): boolean {
    const trimmed = value.trim();

    if (this.config.itemValidator) {
      return this.config.itemValidator(trimmed);
    }

    if (this.config.itemValidatorPattern) {
      return this.config.itemValidatorPattern.test(trimmed);
    }

    return /^\d{8}$/.test(trimmed);
  }

  private areAllValid(values: string[]): boolean {
    if (values.length === 0) return false;
    return values.every(v => this.isValidValue(v));
  }

  private validateCount(count: number): boolean {
    const maxCount = this.config.maxItemCount || 100;
    if (count > maxCount) {
      this.showErrorDialog(
        'Import Limit Exceeded',
        `The file contains ${count} items, but the maximum allowed is ${maxCount}. Please reduce the number of items in your file.`
      );
      return false;
    }
    return true;
  }

  private processValueList(valueList: string[]): void {
    const trimmedValues = valueList.map(v => v.trim());

    const validationErrors: string[] = [];
    const validValues: string[] = [];

    trimmedValues.forEach((value, index) => {
      if (!this.isValidValue(value)) {
        validationErrors.push(`Row ${index + 1}: "${value}" is not a valid value`);
      } else {
        validValues.push(value);
      }
    });

    if (validationErrors.length > 0) {
      this.showErrorDialog(
        'Validation Errors',
        'The following values are invalid:',
        validationErrors
      );
      return;
    }

    if (validValues.length === 0) {
      this.showErrorDialog('Import Error', 'No valid values found in the file.');
      return;
    }

    const uniqueValues = Array.from(new Set(validValues));
    this.valuesImported.emit(uniqueValues);
    this.fileImportError = '';
    this.manualInputValue = '';
  }

  private processDelimitedFileWithHeader(lines: string[], headerIndex: number): void {
    const values: string[] = [];

    for (let i = 1; i < lines.length; i++) {
      const columns = lines[i].split(/[,;\t]+/).map(c => c.trim());
      if (columns.length > headerIndex && columns[headerIndex].length > 0) {
        values.push(columns[headerIndex]);

        if (!this.validateCount(values.length)) {
          return;
        }
      }
    }

    this.processValueList(values);
  }

  private showColumnSelectorDialog(lines: string[], headers: string[]): void {
    const ref = this.dialogService.open(ColumnSelectorDialogComponent, {
      header: 'Select Column',
      width: '500px',
      data: {
        headers: headers,
        defaultColumnName: this.config.defaultColumnName
      }
    });

    ref.onClose.subscribe((result: string | null) => {
      if (result) {
        const selectedIndex = headers.indexOf(result);
        if (selectedIndex !== -1) {
          this.processDelimitedFileWithHeader(lines, selectedIndex);
        }
      }
    });
  }

  private showColumnSelectorDialogForExcel(data: any[][], headers: string[]): void {
    const ref = this.dialogService.open(ColumnSelectorDialogComponent, {
      header: 'Select Column',
      width: '500px',
      data: {
        headers: headers,
        defaultColumnName: this.config.defaultColumnName
      }
    });

    ref.onClose.subscribe((result: string | null) => {
      if (result) {
        const selectedIndex = headers.indexOf(result);
        if (selectedIndex !== -1) {
          const values = data
            .slice(1)
            .map(row => row[selectedIndex])
            .filter(val => val !== null && val !== undefined && String(val).trim().length > 0)
            .map(val => String(val).trim());

          if (!this.validateCount(values.length)) {
            return;
          }

          this.processValueList(values);
        }
      }
    });
  }

  private showErrorDialog(title: string, message: string, errors?: string[]): void {
    this.dialogService.open(ValidationErrorDialogComponent, {
      header: title,
      width: '500px',
      data: {
        title: title,
        message: message,
        errors: errors
      }
    });

    this.importError.emit(message);
  }
}
