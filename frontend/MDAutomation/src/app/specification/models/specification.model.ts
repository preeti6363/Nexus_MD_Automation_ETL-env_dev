import { FormControl } from '@angular/forms';

import { SpecificationEditRequestDto } from './specification.dto';

export interface SpecificationIdentity {
  specificationId: string;
  specificationVersion: string;
}

export interface SpecificationEditableValue {
  specDescription: string;
  oosGenerating: boolean;
  specUsage: string | null;
  ruleType: string | null;
  defaultCondition: string | null;
  securityDepartment: string | null;
  referenceSystem: string | null;
  referenceKey: string;
  atsNumber: string;
}

export interface SpecificationVersionDialogState {
  phase: 'closed' | 'confirmation' | 'loading' | 'success' | 'error';
  source: SpecificationIdentity | null;
  created: SpecificationIdentity | null;
  errorMessage: string | null;
}

export interface SpecificationSaveState {
  saving: boolean;
  errorMessage: string | null;
  fieldErrors: Partial<Record<keyof SpecificationEditRequestDto, string>>;
}

export interface SpecificationSearchResult {
  specificationId: string;
  specificationVersion: string;
  referenceKey: string | null;
  specDescription: string | null;
  securityDepartment: string | null;
  specVersionStatus: string | null;
}

export interface SpecificationSearchPageResult {
  specifications: SpecificationSearchResult[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
}

export interface SpecificationLookupValue {
  value: string;
  label: string;
}

export interface SpecificationEditOptions {
  ruleType: SpecificationLookupValue[];
  specUsage: SpecificationLookupValue[];
  referenceSystem: SpecificationLookupValue[];
  defaultCondition: SpecificationLookupValue[];
}

export interface SecurityDepartmentOption {
  value: string;
  label: string;
  description?: string | null;
  // Unloaded virtual-scroll slots use disabled placeholders to preserve the total count without allowing selection.
  disabled?: boolean;
}

/**
 * Presentation-safe model for the details page. This model is deliberately
 * distinct from the transport DTO and is the only object the page serializes.
 */
export interface SpecificationDetail {
  specificationId: string;
  specificationVersion: string;
  specDescription: string | null;
  specVersionStatus: SpecificationLookupValue | null;
  oosGenerating: boolean;
  specPurpose: string | null;
  specUsage: SpecificationLookupValue | null;
  ruleType: SpecificationLookupValue | null;
  defaultCondition: string | null;
  effectiveDate: string | null;
  approvalDate: string | null;
  createDate: string | null;
  createBy: SpecificationLookupValue | null;
  modDate: string | null;
  modBy: SpecificationLookupValue | null;
  securityDepartment: string | null;
  referenceSystem: string | null;
  referenceKey: string | null;
  manufacturingStatus: string | null;
  enoviaPartPathKey: string | null;
  restricted: boolean;
  atsNumber: string | null;
  atsExpirationDate: string | null;
}

export interface SpecificationSearchFormModel {
  spec_id: FormControl<string>;
  spec_version: FormControl<string>;
  reference_key: FormControl<string>;
}

/**
 * Raw (unnormalized) filters emitted by the search form's Search event and
 * consumed by the facade, which owns trimming/normalization.
 */
export interface SpecificationSearchFormValue {
  spec_id: string;
  spec_version: string;
  reference_key: string;
}
