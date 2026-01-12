export interface SitesOptionsResponse {
  result: string[];
}

export interface ProductTypesResponse {
  batch_types: string[];
}
export interface SampleProcessStagesResponse {
  process_stages: string[];
}
export interface SampleSourceLabelsResponse {
  source_labels: string[];
}
export interface SampleTemplatesResponse {
  sample_templates: string[];
}
export interface InspectionTypesResponse {
  inspection_types: string[];
}

export interface CreateDatasetDto {
  title: string;
  product: number;
  product_type: string;
  product_variant: string;
  security_department_site: string;
  inspection_type: string;
  samples: SampleDto[];
}
export type SampleStatus = 'Received' | 'Initial';
export interface SampleDto {
  quantity: number;
  status: SampleStatus;
  source_label: string;
  template: string;
  type: string;
}
