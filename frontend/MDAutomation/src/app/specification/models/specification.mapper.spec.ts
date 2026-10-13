import {
  mapSpecificationDetailResponseToDetail,
  mapSpecificationEditOptions,
  mapSpecificationSearchResponseToResults
} from './specification.mapper';

describe('specification.mapper', () => {
  it('maps only editable lookup lists and uses the code when a display label is null', () => {
    expect(mapSpecificationEditOptions({
      spec_version_status: [{ value: 'A', label: 'Active' }],
      rule_type: [{ value: ' B ', label: ' Banded ' }],
      spec_usage: [{ value: 'Sample', label: null }],
      reference_system: [],
      default_condition: [{ value: ' Ambient ', label: null }]
    })).toEqual({
      ruleType: [{ value: 'B', label: 'Banded' }],
      specUsage: [{ value: 'Sample', label: 'Sample' }],
      referenceSystem: [],
      defaultCondition: [{ value: 'Ambient', label: 'Ambient' }]
    });
  });

  it('rejects malformed editable lookup lists rather than making an empty success state', () => {
    for (const response of [
      { rule_type: [], spec_usage: [], reference_system: null, default_condition: [] },
      { rule_type: [{ value: null, label: 'Invalid' }], spec_usage: [], reference_system: [], default_condition: [] },
      { rule_type: [], spec_usage: [{ value: 'Valid', label: 42 }], reference_system: [], default_condition: [] },
      { rule_type: [], spec_usage: [], reference_system: [], default_condition: null },
      { rule_type: [], spec_usage: [], reference_system: [], default_condition: [{ value: 'A', label: 42 }] }
    ]) {
      expect(() => mapSpecificationEditOptions(response)).toThrowError('Invalid specification edit options response.');
    }
  });

  it('maps valid expanded transport entries and every page metadata field', () => {
    const result = mapSpecificationSearchResponseToResults({
      specifications: [{
        spec_id: '  SPEC-123  ',
        spec_version: '  2.0  ',
        reference_key: '  GCAS-123  ',
        spec_description: ' Common specification ',
        security_department: ' Quality ',
        spec_version_status: ' A '
      }],
      page: 2,
      page_size: 25,
      total: 51,
      total_pages: 3
    });

    expect(result).toEqual({
      specifications: [{
        specificationId: 'SPEC-123',
        specificationVersion: '2.0',
        referenceKey: 'GCAS-123',
        specDescription: 'Common specification',
        securityDepartment: 'Quality',
        specVersionStatus: 'A'
      }],
      page: 2,
      pageSize: 25,
      total: 51,
      totalPages: 3
    });
  });

  it('preserves a successful empty first page with zero total', () => {
    expect(mapSpecificationSearchResponseToResults({
      specifications: [],
      page: 1,
      page_size: 50,
      total: 0,
      total_pages: 0
    })).toEqual({
      specifications: [],
      page: 1,
      pageSize: 50,
      total: 0,
      totalPages: 0
    });
  });

  it('preserves server metadata for an empty out-of-range page with a nonzero total', () => {
    expect(mapSpecificationSearchResponseToResults({
      specifications: [],
      page: 4,
      page_size: 50,
      total: 125,
      total_pages: 3
    })).toEqual({
      specifications: [],
      page: 4,
      pageSize: 50,
      total: 125,
      totalPages: 3
    });
  });

  it('discards records with malformed required or non-null nullable fields without changing page metadata', () => {
    expect(mapSpecificationSearchResponseToResults({
      specifications: [
        {
          spec_id: 'SPEC-123',
          spec_version: '1.0',
          reference_key: null,
          spec_description: null,
          security_department: null,
          spec_version_status: null
        },
        { spec_id: 'SPEC-456' },
        {
          spec_id: 10,
          spec_version: '1.0',
          reference_key: null,
          spec_description: null,
          security_department: null,
          spec_version_status: null
        },
        {
          spec_id: 'SPEC-789',
          spec_version: '1.0',
          reference_key: 123,
          spec_description: null,
          security_department: null,
          spec_version_status: null
        },
        {
          spec_id: 'SPEC-012',
          spec_version: '1.0',
          reference_key: null,
          spec_description: {},
          security_department: null,
          spec_version_status: null
        },
        {
          spec_id: 'SPEC-345',
          spec_version: '1.0',
          reference_key: null,
          spec_description: null,
          security_department: [],
          spec_version_status: null
        },
        {
          spec_id: 'SPEC-678',
          spec_version: '1.0',
          reference_key: null,
          spec_description: null,
          security_department: null,
          spec_version_status: false
        },
        null
      ],
      page: 1,
      page_size: 50,
      total: 7,
      total_pages: 1
    })).toEqual({
      specifications: [{
        specificationId: 'SPEC-123',
        specificationVersion: '1.0',
        referenceKey: null,
        specDescription: null,
        securityDepartment: null,
        specVersionStatus: null
      }],
      page: 1,
      pageSize: 50,
      total: 7,
      totalPages: 1
    });
  });

  it('returns a safe empty page result for an invalid response shape', () => {
    expect(mapSpecificationSearchResponseToResults({ specifications: 'invalid' })).toEqual({
      specifications: [],
      page: 1,
      pageSize: 50,
      total: 0,
      totalPages: 0
    });
  });

  it('normalizes blank nullable values to null', () => {
    expect(mapSpecificationSearchResponseToResults({
      specifications: [{
        spec_id: 'SPEC-123',
        spec_version: '1.0',
        reference_key: '   ',
        spec_description: '   ',
        security_department: '   ',
        spec_version_status: '   '
      }],
      page: 1,
      page_size: 50,
      total: 1,
      total_pages: 1
    }).specifications).toEqual([{
      specificationId: 'SPEC-123',
      specificationVersion: '1.0',
      referenceKey: null,
      specDescription: null,
      securityDepartment: null,
      specVersionStatus: null
    }]);
  });

  it('rejects a record whose composite identifier cannot be encoded for navigation', () => {
    expect(mapSpecificationSearchResponseToResults({
      specifications: [{
        spec_id: '\uD800',
        spec_version: '1.0',
        reference_key: null,
        spec_description: null,
        security_department: null,
        spec_version_status: null
      }],
      page: 1,
      page_size: 50,
      total: 1,
      total_pages: 1
    }).specifications).toEqual([]);
  });

  it('maps every validated detail field from the specification envelope', () => {
    expect(mapSpecificationDetailResponseToDetail({
      specification: {
        spec_id: ' SPEC-123 ',
        spec_version: ' 2.0 ',
        spec_description: ' Common specification ',
        spec_version_status: { value: ' A ', label: ' Active ' },
        oos_generating: true,
        spec_purpose: ' Product quality ',
        spec_usage: { value: ' MFG ', label: ' Manufacturing ' },
        rule_type: { value: ' STANDARD ', label: ' Standard ' },
        default_condition: ' Normal storage ',
        effective_date: '2026-01-02',
        approval_date: '2026-01-03',
        create_date: '2026-01-01T08:30:00+02:00',
        create_by: { value: ' USER1 ', label: ' User One ' },
        mod_date: '2026-01-04T10:00:00Z',
        mod_by: { value: ' USER2 ', label: ' User Two ' },
        security_department: ' Quality ',
        reference_system: ' ENOVIA ',
        reference_key: ' GCAS-123 ',
        manufacturing_status: ' Released ',
        enovia_part_path_key: ' PART/123 ',
        restricted: false,
        ats_number: ' ATS-123 ',
        ats_expiration_date: '2026-12-31T23:59:59Z'
      }
    })).toEqual({
      specificationId: 'SPEC-123',
      specificationVersion: '2.0',
      specDescription: ' Common specification ',
      specVersionStatus: { value: 'A', label: 'Active' },
      oosGenerating: true,
      specPurpose: 'Product quality',
      specUsage: { value: 'MFG', label: 'Manufacturing' },
      ruleType: { value: 'STANDARD', label: 'Standard' },
      defaultCondition: 'Normal storage',
      effectiveDate: '2026-01-02',
      approvalDate: '2026-01-03',
      createDate: '2026-01-01T08:30:00+02:00',
      createBy: { value: 'USER1', label: 'User One' },
      modDate: '2026-01-04T10:00:00Z',
      modBy: { value: 'USER2', label: 'User Two' },
      securityDepartment: 'Quality',
      referenceSystem: 'ENOVIA',
      referenceKey: ' GCAS-123 ',
      manufacturingStatus: 'Released',
      enoviaPartPathKey: 'PART/123',
      restricted: false,
      atsNumber: ' ATS-123 ',
      atsExpirationDate: '2026-12-31T23:59:59Z'
    });
  });

  it('preserves null detail strings, dates, and lookup fields', () => {
    expect(mapSpecificationDetailResponseToDetail({
      specification: {
        spec_id: 'SPEC-123',
        spec_version: '2.0',
        spec_description: null,
        security_department: null,
        spec_version_status: null,
        oos_generating: false,
        spec_purpose: null,
        spec_usage: null,
        rule_type: null,
        default_condition: null,
        effective_date: null,
        approval_date: null,
        create_date: null,
        create_by: null,
        mod_date: null,
        mod_by: null,
        reference_system: null,
        reference_key: null,
        manufacturing_status: null,
        enovia_part_path_key: null,
        restricted: true,
        ats_number: null,
        ats_expiration_date: null
      }
    })).toEqual({
      specificationId: 'SPEC-123',
      specificationVersion: '2.0',
      specDescription: null,
      specVersionStatus: null,
      oosGenerating: false,
      specPurpose: null,
      specUsage: null,
      ruleType: null,
      defaultCondition: null,
      effectiveDate: null,
      approvalDate: null,
      createDate: null,
      createBy: null,
      modDate: null,
      modBy: null,
      securityDepartment: null,
      referenceSystem: null,
      referenceKey: null,
      manufacturingStatus: null,
      enoviaPartPathKey: null,
      restricted: true,
      atsNumber: null,
      atsExpirationDate: null
    });
  });

  it('rejects malformed detail envelopes, booleans, dates, and nested lookups', () => {
    const validDetail = {
      spec_id: 'SPEC-123',
      spec_version: '2.0',
      spec_description: null,
      spec_version_status: { value: 'A', label: 'Active' },
      oos_generating: true,
      spec_purpose: null,
      spec_usage: { value: 'MFG', label: 'Manufacturing' },
      rule_type: { value: 'STANDARD', label: 'Standard' },
      default_condition: null,
      effective_date: null,
      approval_date: null,
      create_date: null,
      create_by: { value: 'USER1', label: 'User One' },
      mod_date: null,
      mod_by: { value: 'USER2', label: 'User Two' },
      security_department: null,
      reference_system: null,
      reference_key: null,
      manufacturing_status: null,
      enovia_part_path_key: null,
      restricted: false,
      ats_number: null,
      ats_expiration_date: null
    };

    expect(mapSpecificationDetailResponseToDetail({})).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, oos_generating: 'true' }
    })).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, effective_date: '01/02/2026' }
    })).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, effective_date: '2026-02-29' }
    })).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, create_date: '2026-01-01T24:00:00Z' }
    })).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, spec_usage: { value: 'MFG' } }
    })).toBeNull();
    expect(mapSpecificationDetailResponseToDetail({
      specification: { ...validDetail, spec_usage: { value: 'Sample', label: null } }
    })?.specUsage).toEqual({ value: 'Sample', label: 'Sample' });

    const whitespaceDetail = mapSpecificationDetailResponseToDetail({
      specification: {
        ...validDetail,
        spec_description: ' \t ',
        reference_key: '',
        ats_number: '  '
      }
    });
    expect(whitespaceDetail?.specDescription).toBe(' \t ');
    expect(whitespaceDetail?.referenceKey).toBe('');
    expect(whitespaceDetail?.atsNumber).toBe('  ');
    for (const field of ['spec_description', 'reference_key', 'ats_number']) {
      expect(mapSpecificationDetailResponseToDetail({
        specification: { ...validDetail, [field]: 42 }
      })).toBeNull();
    }
  });
});
