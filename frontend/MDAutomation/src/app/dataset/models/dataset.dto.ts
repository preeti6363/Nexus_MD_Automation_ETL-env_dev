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
  user_id: string;
  title: string;
  product: number;
  product_type: string;
  product_variant: string;
  security_department_site: string;
  inspection_type: string;
  receive_samples: boolean;
  create_qc_batches: boolean;
  group_qc_methods: boolean;
  samples: SampleDto[];
}

export interface SampleDto {
  quantity: number;
  receive_samples: boolean;
  source_label: string;
  process_stage: string;
  template: string;
  type: string;
  level: string;
}

export interface BatchHistoryItem {
  id: number;
  title: string;
  created_at: string;
  batch: string;
  status: string;
  objects_created: ObjectsCreated[];
  details: string;
}

export interface ObjectsCreated {
  batch_id: string;
  samples: string[];
}

export interface BatchHistoryResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: BatchHistoryItem[];
}

export interface BatchHistoryQueryParams {
  title?: string;
  date_from?: string;
}

export interface UploadDatasetResponseDto {
  dataset_run_id: number;
  status: string;
  details: string;
}

