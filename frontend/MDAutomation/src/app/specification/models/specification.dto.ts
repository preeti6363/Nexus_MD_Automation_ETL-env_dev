export interface SpecificationSearchQueryParams {
  spec_id?: string;
  spec_version?: string;
  reference_key?: string;
}

export interface SpecificationSearchResultDto {
  spec_id: string;
  spec_version: string;
  reference_key: string | null;
  spec_description: string | null;
  security_department: string | null;
  spec_version_status: string | null;
}

export interface SpecificationSearchResponseDto {
  specifications: SpecificationSearchResultDto[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface SpecificationLookupValueDto {
  value: string;
  label: string | null;
}

export interface SpecificationEditOptionsResponseDto {
  rule_type: { value: string | null; label: string | null }[];
  spec_usage: { value: string | null; label: string | null }[];
  reference_system: { value: string | null; label: string | null }[];
  default_condition: { value: string | null; label: string | null }[];
}

export interface SecurityDepartmentPageDto {
  items: { department_id: string; department_description: string | null }[];
  total: number;
  offset: number;
  limit: number;
}

/**
 * Complete transport contract returned inside the details endpoint's
 * `specification` envelope. Strings which the API may omit are explicitly
 * nullable; identifiers and workflow flags are required.
 */
export interface SpecificationDetailDto {
  spec_id: string;
  spec_version: string;
  spec_description: string | null;
  spec_version_status: SpecificationLookupValueDto | null;
  oos_generating: boolean;
  spec_purpose: string | null;
  spec_usage: SpecificationLookupValueDto | null;
  rule_type: SpecificationLookupValueDto | null;
  default_condition: string | null;
  effective_date: string | null;
  approval_date: string | null;
  create_date: string | null;
  create_by: SpecificationLookupValueDto | null;
  mod_date: string | null;
  mod_by: SpecificationLookupValueDto | null;
  security_department: string | null;
  reference_system: string | null;
  reference_key: string | null;
  manufacturing_status: string | null;
  enovia_part_path_key: string | null;
  restricted: boolean;
  ats_number: string | null;
  ats_expiration_date: string | null;
}

export interface SpecificationDetailResponseDto {
  specification: SpecificationDetailDto;
}

export interface SpecificationIdentityDto {
  spec_id: string;
  spec_version: string;
}

export interface SpecificationVersionResponseDto {
  specification: SpecificationIdentityDto;
}

export interface SpecificationEditRequestDto {
  spec_description?: string | null;
  oos_generating?: boolean;
  spec_usage?: string | null;
  rule_type?: string;
  default_condition?: string | null;
  security_department?: string | null;
  reference_system?: string | null;
  reference_key?: string | null;
  ats_number?: string | null;
}

export interface SpecificationEditResponseDto extends SpecificationVersionResponseDto {
  updated_fields: (keyof SpecificationEditRequestDto)[];
}
