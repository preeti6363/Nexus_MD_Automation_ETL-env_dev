import {
  SpecificationDetail,
  SpecificationEditOptions,
  SpecificationLookupValue,
  SpecificationSearchPageResult,
  SpecificationSearchResult
} from './specification.model';

interface SpecificationSearchResultTransport {
  spec_id?: unknown;
  spec_version?: unknown;
  reference_key?: unknown;
  spec_description?: unknown;
  security_department?: unknown;
  spec_version_status?: unknown;
}

interface SpecificationSearchResponseTransport {
  specifications?: unknown;
  page?: unknown;
  page_size?: unknown;
  total?: unknown;
  total_pages?: unknown;
}

interface SpecificationLookupValueTransport {
  value?: unknown;
  label?: unknown;
}

interface SpecificationDetailTransport {
  spec_id?: unknown;
  spec_version?: unknown;
  spec_description?: unknown;
  spec_version_status?: unknown;
  oos_generating?: unknown;
  spec_purpose?: unknown;
  spec_usage?: unknown;
  rule_type?: unknown;
  default_condition?: unknown;
  effective_date?: unknown;
  approval_date?: unknown;
  create_date?: unknown;
  create_by?: unknown;
  mod_date?: unknown;
  mod_by?: unknown;
  security_department?: unknown;
  reference_system?: unknown;
  reference_key?: unknown;
  manufacturing_status?: unknown;
  enovia_part_path_key?: unknown;
  restricted?: unknown;
  ats_number?: unknown;
  ats_expiration_date?: unknown;
}

interface SpecificationDetailResponseTransport {
  specification?: unknown;
}

const EMPTY_PAGE_RESULT: SpecificationSearchPageResult = {
  specifications: [],
  page: 1,
  pageSize: 50,
  total: 0,
  totalPages: 0
};

export function mapSpecificationEditOptions(response: unknown): SpecificationEditOptions {
  if (!isObject(response)) {
    throw new Error('Invalid specification edit options response.');
  }

  const mapOptions = (value: unknown): SpecificationLookupValue[] => {
    if (!Array.isArray(value)) {
      throw new Error('Invalid specification edit options response.');
    }

    return value.map((option: unknown) => {
      if (!isObject(option)) {
        throw new Error('Invalid specification edit options response.');
      }
      const code = toRequiredString(option.value);
      const label = option.label;
      if (code === null || (label !== null && typeof label !== 'string')) {
        throw new Error('Invalid specification edit options response.');
      }
      return { value: code, label: typeof label === 'string' ? label.trim() || code : code };
    });
  };

  return {
    ruleType: mapOptions(response.rule_type),
    specUsage: mapOptions(response.spec_usage),
    referenceSystem: mapOptions(response.reference_system),
    defaultCondition: mapOptions(response.default_condition)
  };
}

export function mapSpecificationSearchResponseToPageResult(response: unknown): SpecificationSearchPageResult {
  if (!isSearchResponse(response) || !Array.isArray(response.specifications)) {
    return { ...EMPTY_PAGE_RESULT, specifications: [] };
  }

  const specifications = response.specifications
    .map(mapSearchResult)
    .filter((result): result is SpecificationSearchResult => result !== null);

  return {
    specifications,
    page: toPositiveInteger(response.page, EMPTY_PAGE_RESULT.page),
    pageSize: toPositiveInteger(response.page_size, EMPTY_PAGE_RESULT.pageSize),
    total: toNonNegativeInteger(response.total, EMPTY_PAGE_RESULT.total),
    totalPages: toNonNegativeInteger(response.total_pages, EMPTY_PAGE_RESULT.totalPages)
  };
}

export function mapSpecificationSearchResponseToResults(response: unknown): SpecificationSearchPageResult {
  return mapSpecificationSearchResponseToPageResult(response);
}

/**
 * Converts a details envelope into a presentation model. Unlike the paged
 * search mapper, a malformed detail response has no meaningful partial state,
 * so it is rejected as a whole.
 */
export function mapSpecificationDetailResponseToDetail(response: unknown): SpecificationDetail | null {
  if (!isObject(response)) {
    return null;
  }

  const envelope = response as SpecificationDetailResponseTransport;
  if (!isObject(envelope.specification)) {
    return null;
  }

  const detail = envelope.specification as SpecificationDetailTransport;
  const specificationId = toRequiredString(detail.spec_id);
  const specificationVersion = toRequiredString(detail.spec_version);
  const specDescription = toNullableEditableText(detail.spec_description);
  const specVersionStatus = toNullableLookupValue(detail.spec_version_status);
  const specPurpose = toNullableString(detail.spec_purpose);
  const specUsage = toNullableLookupValue(detail.spec_usage);
  const ruleType = toNullableLookupValue(detail.rule_type);
  const defaultCondition = toNullableString(detail.default_condition);
  const effectiveDate = toNullableIsoDateString(detail.effective_date);
  const approvalDate = toNullableIsoDateString(detail.approval_date);
  const createDate = toNullableIsoDateString(detail.create_date);
  const createBy = toNullableLookupValue(detail.create_by);
  const modDate = toNullableIsoDateString(detail.mod_date);
  const modBy = toNullableLookupValue(detail.mod_by);
  const securityDepartment = toNullableString(detail.security_department);
  const referenceSystem = toNullableString(detail.reference_system);
  const referenceKey = toNullableEditableText(detail.reference_key);
  const manufacturingStatus = toNullableString(detail.manufacturing_status);
  const enoviaPartPathKey = toNullableString(detail.enovia_part_path_key);
  const atsNumber = toNullableEditableText(detail.ats_number);
  const atsExpirationDate = toNullableIsoDateString(detail.ats_expiration_date);

  if (
    specificationId === null ||
    specificationVersion === null ||
    specDescription === undefined ||
    specVersionStatus === undefined ||
    typeof detail.oos_generating !== 'boolean' ||
    specPurpose === undefined ||
    specUsage === undefined ||
    ruleType === undefined ||
    defaultCondition === undefined ||
    effectiveDate === undefined ||
    approvalDate === undefined ||
    createDate === undefined ||
    createBy === undefined ||
    modDate === undefined ||
    modBy === undefined ||
    securityDepartment === undefined ||
    referenceSystem === undefined ||
    referenceKey === undefined ||
    manufacturingStatus === undefined ||
    enoviaPartPathKey === undefined ||
    typeof detail.restricted !== 'boolean' ||
    atsNumber === undefined ||
    atsExpirationDate === undefined
  ) {
    return null;
  }

  return {
    specificationId,
    specificationVersion,
    specDescription,
    specVersionStatus,
    oosGenerating: detail.oos_generating,
    specPurpose,
    specUsage,
    ruleType,
    defaultCondition,
    effectiveDate,
    approvalDate,
    createDate,
    createBy,
    modDate,
    modBy,
    securityDepartment,
    referenceSystem,
    referenceKey,
    manufacturingStatus,
    enoviaPartPathKey,
    restricted: detail.restricted,
    atsNumber,
    atsExpirationDate
  };
}

function isSearchResponse(value: unknown): value is SpecificationSearchResponseTransport {
  return isObject(value);
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function mapSearchResult(value: unknown): SpecificationSearchResult | null {
  if (!isSearchResponse(value)) {
    return null;
  }

  const result = value as SpecificationSearchResultTransport;
  if (typeof result.spec_id !== 'string' || typeof result.spec_version !== 'string') {
    return null;
  }

  const specificationId = toRequiredString(result.spec_id);
  const specificationVersion = toRequiredString(result.spec_version);
  if (specificationId === null || specificationVersion === null) {
    return null;
  }

  const referenceKey = toNullableString(result.reference_key);
  const specDescription = toNullableString(result.spec_description);
  const securityDepartment = toNullableString(result.security_department);
  const specVersionStatus = toNullableString(result.spec_version_status);
  if (
    referenceKey === undefined ||
    specDescription === undefined ||
    securityDepartment === undefined ||
    specVersionStatus === undefined
  ) {
    return null;
  }

  return {
    specificationId,
    specificationVersion,
    referenceKey,
    specDescription,
    securityDepartment,
    specVersionStatus
  };
}

function toNullableString(value: unknown): string | null | undefined {
  if (value === null) {
    return null;
  }

  if (typeof value !== 'string') {
    return undefined;
  }

  return value.trim() || null;
}

function toNullableEditableText(value: unknown): string | null | undefined {
  if (value === null) {
    return null;
  }
  return typeof value === 'string' ? value : undefined;
}

function toRequiredString(value: unknown): string | null {
  if (typeof value !== 'string') {
    return null;
  }

  const normalized = value.trim();
  return normalized && isUriComponentEncodable(normalized) ? normalized : null;
}

function isUriComponentEncodable(value: string): boolean {
  try {
    encodeURIComponent(value);
    return true;
  } catch (error: unknown) {
    if (error instanceof URIError) {
      return false;
    }
    throw error;
  }
}

function toNullableLookupValue(value: unknown): SpecificationLookupValue | null | undefined {
  if (value === null) {
    return null;
  }
  if (!isObject(value)) {
    return undefined;
  }

  const lookup = value as SpecificationLookupValueTransport;
  const lookupValue = toRequiredString(lookup.value);
  const label = lookup.label === null ? lookupValue : toRequiredString(lookup.label);
  return lookupValue !== null && label !== null ? { value: lookupValue, label } : undefined;
}

function toNullableIsoDateString(value: unknown): string | null | undefined {
  const normalized = toNullableString(value);
  if (normalized === null || normalized === undefined) {
    return normalized;
  }

  return isIsoDateString(normalized) ? normalized : undefined;
}

function isIsoDateString(value: string): boolean {
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-](\d{2}):(\d{2})))?$/.exec(value);
  if (match === null) {
    return false;
  }

  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (month < 1 || month > 12 || day < 1 || day > daysInMonth(year, month)) {
    return false;
  }

  if (match[4] === undefined) {
    return true;
  }

  const hour = Number(match[4]);
  const minute = Number(match[5]);
  const second = Number(match[6]);
  if (hour > 23 || minute > 59 || second > 59) {
    return false;
  }

  if (match[7] === 'Z') {
    return true;
  }

  const offsetHour = Number(match[8]);
  const offsetMinute = Number(match[9]);
  return offsetHour <= 23 && offsetMinute <= 59;
}

function daysInMonth(year: number, month: number): number {
  if (month === 2) {
    return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0) ? 29 : 28;
  }

  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

function toPositiveInteger(value: unknown, fallback: number): number {
  return typeof value === 'number' && Number.isInteger(value) && value > 0 ? value : fallback;
}

function toNonNegativeInteger(value: unknown, fallback: number): number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 0 ? value : fallback;
}
