import { HttpErrorResponse } from '@angular/common/http';
import { TimeoutError } from 'rxjs';

import { SpecificationEditRequestDto } from '../models/specification.dto';
import {
  SpecificationDetail,
  SpecificationEditableValue,
  SpecificationIdentity
} from '../models/specification.model';
import {
  buildSpecificationPatch,
  getSpecificationWriteError,
  mapSpecificationEditResponse,
  mapSpecificationVersionResponse
} from './specification-edit.utils';

function createDetail(): SpecificationDetail {
  return {
    specificationId: 'SPEC-123',
    specificationVersion: 'v1-beta',
    specDescription: ' Existing description ',
    specVersionStatus: { value: 'P', label: 'Provisional' },
    oosGenerating: true,
    specPurpose: null,
    specUsage: { value: 'Historical usage', label: 'Inactive usage' },
    ruleType: { value: 'Historical rule', label: 'Inactive rule' },
    defaultCondition: 'Historical condition',
    effectiveDate: null,
    approvalDate: null,
    createDate: null,
    createBy: null,
    modDate: null,
    modBy: null,
    securityDepartment: 'Historical department',
    referenceSystem: 'Historical system',
    referenceKey: ' Existing key ',
    manufacturingStatus: null,
    enoviaPartPathKey: null,
    restricted: false,
    atsNumber: ' Existing ATS ',
    atsExpirationDate: null
  };
}

function editableValue(detail: SpecificationDetail): SpecificationEditableValue {
  return {
    specDescription: detail.specDescription ?? '',
    oosGenerating: detail.oosGenerating,
    specUsage: detail.specUsage?.value ?? null,
    ruleType: detail.ruleType?.value ?? null,
    defaultCondition: detail.defaultCondition,
    securityDepartment: detail.securityDepartment ?? '',
    referenceSystem: detail.referenceSystem,
    referenceKey: detail.referenceKey ?? '',
    atsNumber: detail.atsNumber ?? ''
  };
}

describe('buildSpecificationPatch', () => {
  let detail: SpecificationDetail;
  let value: SpecificationEditableValue;

  beforeEach(() => {
    detail = createDetail();
    value = editableValue(detail);
  });

  it('omits unchanged historical lookup codes without revalidating them', () => {
    expect(buildSpecificationPatch(detail, value)).toEqual({});
  });

  it('diffs all nine editable fields while preserving whitespace, lookup codes, and false', () => {
    expect(buildSpecificationPatch(detail, {
      specDescription: ' New description; ',
      oosGenerating: false,
      specUsage: 'Product',
      ruleType: 'B',
      defaultCondition: 'Ambient',
      securityDepartment: '0007',
      referenceSystem: 'ENOVIA',
      referenceKey: ' New key ',
      atsNumber: ' New ATS '
    })).toEqual({
      spec_description: ' New description; ',
      oos_generating: false,
      spec_usage: 'Product',
      rule_type: 'B',
      default_condition: 'Ambient',
      security_department: '0007',
      reference_system: 'ENOVIA',
      reference_key: ' New key ',
      ats_number: ' New ATS '
    });
  });

  const fields: readonly [keyof SpecificationEditableValue, keyof SpecificationEditRequestDto, string | boolean][] = [
    ['specDescription', 'spec_description', 'Description'],
    ['oosGenerating', 'oos_generating', false],
    ['specUsage', 'spec_usage', 'Product'],
    ['ruleType', 'rule_type', 'S'],
    ['defaultCondition', 'default_condition', 'Ambient'],
    ['securityDepartment', 'security_department', '0007'],
    ['referenceSystem', 'reference_system', 'SAP'],
    ['referenceKey', 'reference_key', 'Reference'],
    ['atsNumber', 'ats_number', 'ATS']
  ];
  for (const [modelField, transportField, updatedValue] of fields) {
    it(`includes only changed ${transportField} and drops a reverted edit`, () => {
      const changed = { ...value, [modelField]: updatedValue };
      expect(buildSpecificationPatch(detail, changed)).toEqual({ [transportField]: updatedValue });
      const reverted = { ...changed, [modelField]: value[modelField] };
      expect(buildSpecificationPatch(detail, reverted)).toEqual({});
    });
  }

  it('clears every nullable field with empty strings or null without dropping them', () => {
    expect(buildSpecificationPatch(detail, {
      ...value,
      specDescription: '',
      specUsage: null,
      defaultCondition: null,
      securityDepartment: '',
      referenceSystem: '',
      referenceKey: '',
      atsNumber: ''
    })).toEqual({
      spec_description: '',
      spec_usage: null,
      default_condition: null,
      security_department: '',
      reference_system: '',
      reference_key: '',
      ats_number: ''
    });
    expect(buildSpecificationPatch(detail, {
      ...value, specUsage: '', defaultCondition: '', referenceSystem: null
    })).toEqual({ spec_usage: '', default_condition: '', reference_system: null });
    expect(buildSpecificationPatch(detail, {
      ...value, securityDepartment: null
    })).toEqual({ security_department: null });
  });

  it('treats null and empty nullable values as equivalent, including an unchanged null rule type', () => {
    const emptyDetail: SpecificationDetail = {
      ...detail,
      specDescription: null,
      specUsage: null,
      ruleType: null,
      defaultCondition: null,
      securityDepartment: null,
      referenceSystem: null,
      referenceKey: null,
      atsNumber: null
    };
    const emptyValue = editableValue(emptyDetail);
    expect(buildSpecificationPatch(emptyDetail, emptyValue)).toEqual({});
    expect(buildSpecificationPatch(emptyDetail, {
      ...emptyValue, specUsage: '', defaultCondition: '', referenceSystem: ''
    })).toEqual({});
    expect(buildSpecificationPatch({
      ...emptyDetail, defaultCondition: '', referenceSystem: ''
    }, emptyValue)).toEqual({});
  });

  it('preserves whitespace-only text and distinguishes it from an empty string', () => {
    expect(buildSpecificationPatch(detail, {
      ...value,
      specDescription: detail.specDescription?.trim() ?? '',
      referenceKey: '\t ',
      atsNumber: '  '
    })).toEqual({
      spec_description: 'Existing description',
      reference_key: '\t ',
      ats_number: '  '
    });
    expect(buildSpecificationPatch({ ...detail, referenceKey: null }, {
      ...value, referenceKey: ' '
    })).toEqual({ reference_key: ' ' });
  });

  it('preserves both boolean transitions and omits an unchanged false value', () => {
    const falseDetail = { ...detail, oosGenerating: false };
    expect(buildSpecificationPatch(falseDetail, { ...value, oosGenerating: false })).toEqual({});
    expect(buildSpecificationPatch(falseDetail, value)).toEqual({ oos_generating: true });
  });

  it('rejects a changed missing rule type instead of serializing null or an empty code', () => {
    for (const ruleType of [null, '', '  ']) {
      expect(() => buildSpecificationPatch(detail, { ...value, ruleType }))
        .toThrowError('Rule type is required.');
    }
  });

  it('never serializes extra local or read-only raw-form fields and does not mutate its inputs', () => {
    const rawValue = {
      ...value,
      specDescription: 'Changed',
      effectiveDate: '2026-10-08',
      atsExpirationDate: '2026-12-31',
      restricted: true,
      specificationId: 'OTHER',
      auditReason: 'Must not send',
      audit_reason: 'Must not send',
      create_by: 'Must not send'
    };
    Object.freeze(detail);
    Object.freeze(rawValue);
    expect(buildSpecificationPatch(detail, rawValue)).toEqual({ spec_description: 'Changed' });
    expect(detail.specDescription).toBe(' Existing description ');
    expect(rawValue.referenceKey).toBe(' Existing key ');
    expect(buildSpecificationPatch(detail, { ...rawValue, specDescription: value.specDescription })).toEqual({});
  });
});

describe('specification write response validation', () => {
  const source: SpecificationIdentity = { specificationId: 'SPEC-123', specificationVersion: 'v1-beta' };
  const patch: SpecificationEditRequestDto = { reference_key: '', oos_generating: false };
  const versionResponse = (id: unknown, version: unknown): unknown => ({
    specification: { spec_id: id, spec_version: version }
  });
  const editResponse = (updatedFields: unknown): unknown => ({
    specification: { spec_id: source.specificationId, spec_version: source.specificationVersion },
    updated_fields: updatedFields
  });

  it('accepts the same ID with an arbitrary different non-numeric version without incrementing it', () => {
    expect(mapSpecificationVersionResponse(versionResponse('SPEC-123', 'release-candidate'), source)).toEqual({
      specificationId: 'SPEC-123', specificationVersion: 'release-candidate'
    });
    expect(mapSpecificationVersionResponse(versionResponse('SPEC-123', '001'), source).specificationVersion).toBe('001');
  });

  it('accepts canonical Unicode and URI-encodable reserved characters', () => {
    const unicodeSource = { specificationId: 'Żółć #&?', specificationVersion: 'v1-beta' };
    expect(mapSpecificationVersionResponse(versionResponse('Żółć #&?', 'β 2'), unicodeSource)).toEqual({
      specificationId: 'Żółć #&?', specificationVersion: 'β 2'
    });
  });

  it('accepts the 40-character boundary but not 41 characters', () => {
    const id = 'I'.repeat(40);
    expect(mapSpecificationVersionResponse(versionResponse(id, 'V'.repeat(40)), {
      ...source, specificationId: id
    }).specificationVersion).toBe('V'.repeat(40));
    expect(() => mapSpecificationVersionResponse(versionResponse('SPEC-123', 'V'.repeat(41)), source)).toThrow();
  });

  const invalidKeys: unknown[] = [
    null, undefined, 2, true, [], ['single'], {}, '', ' ', ' leading', 'trailing ',
    'a;b', 'a/b', 'a\nb', 'a\tb', 'a\u0000b', 'a\u007Fb', 'a\u0085b',
    'a\u200Bb', 'a\u202Eb', '\uD800', '\uDFFF', 'a'.repeat(41)
  ];
  for (const invalidKey of invalidKeys) {
    it(`rejects invalid identity key ${JSON.stringify(invalidKey)}`, () => {
      expect(() => mapSpecificationVersionResponse(versionResponse('SPEC-123', invalidKey), source)).toThrow();
      expect(() => mapSpecificationVersionResponse(versionResponse(invalidKey, 'new'), source)).toThrow();
      expect(() => mapSpecificationEditResponse({
        specification: { spec_id: 'SPEC-123', spec_version: invalidKey },
        updated_fields: Object.keys(patch)
      }, source, patch)).toThrow();
    });
  }

  it('rejects malformed envelopes, missing keys, a foreign ID, and the original version', () => {
    for (const response of [
      null, [], {}, { specification: null }, { specification: [] },
      { specification: { spec_id: 'SPEC-123' } },
      versionResponse('OTHER', 'new'),
      versionResponse('SPEC-123', 'v1-beta')
    ]) {
      expect(() => mapSpecificationVersionResponse(response, source)).toThrow();
    }
  });

  it('accepts exactly the patch keys once each regardless of acknowledgement order', () => {
    expect(mapSpecificationEditResponse(editResponse(['oos_generating', 'reference_key']), source, patch)).toEqual(source);
    expect(mapSpecificationEditResponse(editResponse([]), source, {})).toEqual(source);
  });

  it('rejects changed or foreign identities in an edit acknowledgement', () => {
    for (const response of [
      { specification: { spec_id: 'OTHER', spec_version: 'v1-beta' }, updated_fields: Object.keys(patch) },
      { specification: { spec_id: 'SPEC-123', spec_version: 'new' }, updated_fields: Object.keys(patch) }
    ]) {
      expect(() => mapSpecificationEditResponse(response, source, patch)).toThrow();
    }
  });

  it('rejects missing, duplicate, unexpected, unknown, or malformed acknowledged fields', () => {
    for (const updatedFields of [
      undefined, null, {}, 'reference_key', [],
      ['reference_key'], ['reference_key', 'reference_key'],
      ['reference_key', 'oos_generating', 'ats_number'],
      ['reference_key', 'spec_description'],
      ['reference_key', 'restricted'], ['reference_key', 42]
    ]) {
      expect(() => mapSpecificationEditResponse(editResponse(updatedFields), source, patch)).toThrow();
    }
    expect(() => mapSpecificationEditResponse(editResponse(new Array(1)), source, { reference_key: '' })).toThrow();
  });
});

describe('getSpecificationWriteError', () => {
  const fallback = 'Unable to save specification.';
  const uncertainty = 'The write may have succeeded. Check the current state before retrying.';
  const mapError = (error: unknown) => getSpecificationWriteError(error, fallback, uncertainty);

  it('uses a DRF detail string for known client errors without uncertainty advice', () => {
    for (const status of [400, 401, 403, 404, 409, 422, 499]) {
      expect(mapError(new HttpErrorResponse({
        status, error: { detail: ' Specification must be provisional. ' }
      }))).toEqual({ message: 'Specification must be provisional.', fieldErrors: {} });
    }
  });

  it('joins DRF non_field_errors and maps only the nine known field names', () => {
    expect(mapError(new HttpErrorResponse({
      status: 400,
      error: {
        non_field_errors: ['Invalid request.', 'Check your values.'],
        spec_description: 'Too long.',
        oos_generating: ['Expected boolean.'],
        spec_usage: ['Unknown code.', 'Select an active value.'],
        rule_type: 'Required.',
        default_condition: ['Inactive.'],
        security_department: 'Unknown department.',
        reference_system: 'Unknown system.',
        reference_key: ['Too long.'],
        ats_number: 'Too long.',
        restricted: 'Ignored.',
        audit_reason: 'Ignored.'
      }
    }))).toEqual({
      message: 'Invalid request. Check your values.',
      fieldErrors: {
        spec_description: 'Too long.',
        oos_generating: 'Expected boolean.',
        spec_usage: 'Unknown code. Select an active value.',
        rule_type: 'Required.',
        default_condition: 'Inactive.',
        security_department: 'Unknown department.',
        reference_system: 'Unknown system.',
        reference_key: 'Too long.',
        ats_number: 'Too long.'
      }
    });
  });

  it('uses field errors as readable messages when no detail or non-field error is present', () => {
    expect(mapError(new HttpErrorResponse({
      status: 400, error: { reference_key: [' Too long. ', ' Invalid. '], ats_number: 'Required.' }
    }))).toEqual({
      message: 'Too long. Invalid. Required.',
      fieldErrors: { reference_key: 'Too long. Invalid.', ats_number: 'Required.' }
    });
    expect(mapError({ status: 400, error: { non_field_errors: 'Invalid request.' } }).message).toBe('Invalid request.');
  });

  it('prefers detail while retaining field errors', () => {
    expect(mapError({
      status: 400, error: { detail: 'Request rejected.', reference_key: 'Too long.' }
    })).toEqual({ message: 'Request rejected.', fieldErrors: { reference_key: 'Too long.' } });
  });

  it('uses the fallback for missing, unknown, or malformed payloads', () => {
    for (const error of [
      null, undefined, 'Failure', {}, { status: 400 }, { status: 400, error: 'raw upstream text' },
      { status: 400, error: [] },
      { status: 400, error: { unknown_field: 'Unknown.' } },
      { status: 400, error: { detail: {}, non_field_errors: [], reference_key: [42], ats_number: ' ' } }
    ]) {
      expect(mapError(error)).toEqual({ message: fallback, fieldErrors: {} });
    }
  });

  it('adds uncertainty advice to network and all server errors including 502 without implying rollback', () => {
    for (const status of [0, 500, 502, 503, 504, 599]) {
      expect(mapError(new HttpErrorResponse({ status, error: { detail: 'Write unconfirmed.' } })))
        .toEqual({ message: `Write unconfirmed. ${uncertainty}`, fieldErrors: {} });
    }
    expect(mapError(new HttpErrorResponse({ status: 0 })).message).toBe(`${fallback} ${uncertainty}`);
  });

  it('adds uncertainty advice to timeouts and malformed successful response errors without exposing internal messages', () => {
    for (const error of [
      new TimeoutError(),
      { name: 'TimeoutError' },
      new Error('Internal response validation failed'),
      new HttpErrorResponse({ status: 200, error: { detail: 'Malformed success.' } })
    ]) {
      const message = mapError(error).message;
      expect(message.endsWith(uncertainty)).toBeTrue();
      expect(message).not.toContain('Internal response validation failed');
    }
  });
});
