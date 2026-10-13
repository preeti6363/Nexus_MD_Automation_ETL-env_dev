import { SpecificationEditRequestDto } from '../models/specification.dto';
import {
  SpecificationDetail,
  SpecificationEditableValue,
  SpecificationIdentity,
  SpecificationSaveState
} from '../models/specification.model';

const EDITABLE_FIELDS: readonly (keyof SpecificationEditRequestDto)[] = [
  'spec_description',
  'oos_generating',
  'spec_usage',
  'rule_type',
  'default_condition',
  'security_department',
  'reference_system',
  'reference_key',
  'ats_number'
];

export function buildSpecificationPatch(
  detail: SpecificationDetail,
  value: SpecificationEditableValue
): SpecificationEditRequestDto {
  const patch: SpecificationEditRequestDto = {};
  if (!sameNullableValue(detail.specDescription, value.specDescription)) {
    patch.spec_description = value.specDescription;
  }
  if (detail.oosGenerating !== value.oosGenerating) {
    patch.oos_generating = value.oosGenerating;
  }
  if (!sameNullableValue(detail.specUsage?.value ?? null, value.specUsage)) {
    patch.spec_usage = value.specUsage;
  }
  if (!sameNullableValue(detail.ruleType?.value ?? null, value.ruleType)) {
    if (value.ruleType === null || value.ruleType.trim() === '') {
      throw new Error('Rule type is required.');
    }
    patch.rule_type = value.ruleType;
  }
  if (!sameNullableValue(detail.defaultCondition, value.defaultCondition)) {
    patch.default_condition = value.defaultCondition;
  }
  if (!sameNullableValue(detail.securityDepartment, value.securityDepartment)) {
    patch.security_department = value.securityDepartment;
  }
  if (!sameNullableValue(detail.referenceSystem, value.referenceSystem)) {
    patch.reference_system = value.referenceSystem;
  }
  if (!sameNullableValue(detail.referenceKey, value.referenceKey)) {
    patch.reference_key = value.referenceKey;
  }
  if (!sameNullableValue(detail.atsNumber, value.atsNumber)) {
    patch.ats_number = value.atsNumber;
  }
  return patch;
}

export function mapSpecificationVersionResponse(
  response: unknown,
  source: SpecificationIdentity
): SpecificationIdentity {
  const identity = readIdentity(response);
  if (
    identity.specificationId !== source.specificationId ||
    identity.specificationVersion === source.specificationVersion
  ) {
    throw new Error('Invalid specification version response.');
  }
  return identity;
}

export function mapSpecificationEditResponse(
  response: unknown,
  source: SpecificationIdentity,
  patch: SpecificationEditRequestDto
): SpecificationIdentity {
  const identity = readIdentity(response);
  if (
    identity.specificationId !== source.specificationId ||
    identity.specificationVersion !== source.specificationVersion ||
    !isRecord(response) ||
    !Array.isArray(response.updated_fields)
  ) {
    throw new Error('Invalid specification edit response.');
  }

  const expectedFields = Object.keys(patch);
  const updatedFields: unknown[] = Array.from(response.updated_fields);
  const uniqueFields = new Set(updatedFields);
  if (
    uniqueFields.size !== updatedFields.length ||
    updatedFields.length !== expectedFields.length ||
    !updatedFields.every(field =>
      typeof field === 'string' &&
      isEditableField(field) &&
      expectedFields.includes(field)
    )
  ) {
    throw new Error('Invalid specification edit response.');
  }
  return identity;
}

export function getSpecificationWriteError(
  error: unknown,
  fallback: string,
  uncertainMessage: string
): Pick<SpecificationSaveState, 'fieldErrors'> & { message: string } {
  const fieldErrors: SpecificationSaveState['fieldErrors'] = {};
  const payload = isRecord(error) && isRecord(error.error) ? error.error : null;
  let message = fallback;
  if (payload !== null) {
    for (const field of EDITABLE_FIELDS) {
      const fieldMessage = readErrorMessage(payload[field]);
      if (fieldMessage !== null) {
        fieldErrors[field] = fieldMessage;
      }
    }
    const detailMessage = typeof payload.detail === 'string' ? readErrorMessage(payload.detail) : null;
    message = detailMessage ??
      readErrorMessage(payload.non_field_errors) ??
      (Object.values(fieldErrors).join(' ') || fallback);
  }

  const status = isRecord(error) && typeof error.status === 'number' ? error.status : null;
  const isHttpClientError = status !== null && status >= 400 && status < 500;
  const isTimeout = isRecord(error) && error.name === 'TimeoutError';
  const uncertain = status === 0 ||
    (status !== null && status >= 500 && status < 600) ||
    (status !== null && status >= 200 && status < 300) ||
    isTimeout ||
    (error instanceof Error && !isHttpClientError);

  return { message: uncertain ? `${message} ${uncertainMessage}` : message, fieldErrors };
}

function sameNullableValue(baseline: string | null, value: string | null): boolean {
  return (baseline ?? '') === (value ?? '');
}

function readIdentity(response: unknown): SpecificationIdentity {
  if (
    !isRecord(response) ||
    !isRecord(response.specification) ||
    !isCanonicalKey(response.specification.spec_id) ||
    !isCanonicalKey(response.specification.spec_version)
  ) {
    throw new Error('Invalid specification write response.');
  }
  return {
    specificationId: response.specification.spec_id,
    specificationVersion: response.specification.spec_version
  };
}

function isCanonicalKey(value: unknown): value is string {
  if (
    typeof value !== 'string' ||
    value.length === 0 ||
    Array.from(value).length > 40 ||
    value.trim() !== value ||
    /[;/\p{Cc}\p{Cf}\p{Cs}]/u.test(value)
  ) {
    return false;
  }
  try {
    encodeURIComponent(value);
    return true;
  } catch {
    return false;
  }
}

function isEditableField(field: string): field is keyof SpecificationEditRequestDto {
  return EDITABLE_FIELDS.some(knownField => knownField === field);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function readErrorMessage(value: unknown): string | null {
  if (typeof value === 'string') {
    return value.trim() || null;
  }
  if (Array.isArray(value) && value.every(item => typeof item === 'string')) {
    return value.map(item => item.trim()).filter(Boolean).join(' ') || null;
  }
  return null;
}
