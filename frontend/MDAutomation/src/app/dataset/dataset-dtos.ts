export interface SitesOptionsResponse {
  result: string[];
}

export interface ProductTypesResponse {
  batch_types: string[];
}
export interface SampleTemplatesResponse {
  sample_templates: string[];
}
export interface ProductVariantsResponse {
  product_variants: string[];
}
export interface MultipleOptionsResponse {
  process_stages: string[];
  inspection_types: string[];
  source_labels: string[];
  levels: string[];
}

export interface CreateDatasetDto {
  title: string;
  product: number;
  product_type: string;
  product_variant: string;
  security_department_site: string;
  inspection_type: string;
  level: string;
  receive_samples: boolean;
  samples: SampleDto[];
}

export interface SampleDto {
  quantity: number;
  receive_samples: boolean;
  source_label: string;
  template: string;
  type: string;
  level: string;
}
