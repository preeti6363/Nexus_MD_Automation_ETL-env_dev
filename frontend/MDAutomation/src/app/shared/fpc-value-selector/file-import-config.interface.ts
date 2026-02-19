export interface FileImportConfig {
  defaultColumnName: string;
  maxFileSize?: number; // in bytes, default 5MB
  maxItemCount?: number; // default 100
  itemValidator?: (value: string) => boolean; // custom validator
  itemValidatorPattern?: RegExp; // regex pattern for validation
  acceptedFormats?: string[]; // default: ['.txt', '.csv', '.xlsx', '.xls']
}

export interface FileImportResult {
  values: string[];
  error?: string;
}
