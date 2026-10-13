import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../../environments/environment';
import { SpecificationEditRequestDto, SpecificationEditResponseDto } from '../models/specification.dto';
import { SpecificationApiService } from './specification-api.service';

describe('SpecificationApiService', () => {
  let service: SpecificationApiService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [SpecificationApiService]
    });

    service = TestBed.inject(SpecificationApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('requests specifications with trimmed spec ID, version, and reference key', () => {
    service.searchSpecifications({
      spec_id: '  SPEC-123  ',
      spec_version: '  2.0  ',
      reference_key: '  GCAS-123  '
    }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('spec_id')).toBe('SPEC-123');
    expect(request.request.params.get('spec_version')).toBe('2.0');
    expect(request.request.params.get('reference_key')).toBe('GCAS-123');
    expect(request.request.params.has('specification_id')).toBeFalse();
    expect(request.request.params.has('specification_version')).toBeFalse();
    expect(request.request.params.get('page')).toBe('1');
    expect(request.request.params.get('page_size')).toBe('50');
    request.flush({ specifications: [], page: 1, page_size: 50, total: 0, total_pages: 0 });
  });

  it('omits blank filters including reference key and sends default pagination', () => {
    service.searchSpecifications({
      spec_id: '   ',
      spec_version: '   ',
      reference_key: '   '
    }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.params.has('spec_id')).toBeFalse();
    expect(request.request.params.has('spec_version')).toBeFalse();
    expect(request.request.params.has('reference_key')).toBeFalse();
    expect(request.request.params.get('page')).toBe('1');
    expect(request.request.params.get('page_size')).toBe('50');
    request.flush({ specifications: [], page: 1, page_size: 50, total: 0, total_pages: 0 });
  });

  it('omits a blank identifier while retaining a trimmed version filter', () => {
    service.searchSpecifications({
      spec_id: ' ',
      spec_version: '  2.0  '
    }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.params.has('spec_id')).toBeFalse();
    expect(request.request.params.get('spec_version')).toBe('2.0');
    request.flush({ specifications: [], page: 1, page_size: 50, total: 0, total_pages: 0 });
  });

  it('uses explicit valid pagination values', () => {
    service.searchSpecifications({}, 3, 25).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.params.get('page')).toBe('3');
    expect(request.request.params.get('page_size')).toBe('25');
    request.flush({ specifications: [], page: 3, page_size: 25, total: 0, total_pages: 0 });
  });

  it('falls back to pagination defaults for invalid explicit values', () => {
    service.searchSpecifications({}, 0, Number.NaN).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.params.get('page')).toBe('1');
    expect(request.request.params.get('page_size')).toBe('50');
    request.flush({ specifications: [], page: 1, page_size: 50, total: 0, total_pages: 0 });
  });

  it('falls back to the default page size when an explicit page size exceeds the backend maximum', () => {
    service.searchSpecifications({}, 2, 501).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    expect(request.request.params.get('page')).toBe('2');
    expect(request.request.params.get('page_size')).toBe('50');
    request.flush({ specifications: [], page: 2, page_size: 50, total: 0, total_pages: 0 });
  });

  it('propagates backend errors', (done) => {
    service.searchSpecifications({ spec_id: 'SPEC-123' }).subscribe({
      next: () => fail('Expected the request to error'),
      error: (error) => {
        expect(error.status).toBe(502);
        done();
      }
    });

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/specifications/`);
    request.flush(
      { detail: 'Unable to search specifications in Nexus.' },
      { status: 502, statusText: 'Bad Gateway' }
    );
  });

  it('requests a detail response using URL-encoded composite identifiers', () => {
    service.getSpecification('SPEC/123', '2.0 & beta').subscribe();

    const request = httpMock.expectOne(
      `${environment.apiUrl}api/specifications/SPEC%2F123/2.0%20%26%20beta/`
    );
    expect(request.request.method).toBe('GET');
    request.flush({ specification: {} });
  });

  it('propagates detail endpoint errors', (done) => {
    service.getSpecification('SPEC-123', '2.0').subscribe({
      next: () => fail('Expected the request to error'),
      error: (error) => {
        expect(error.status).toBe(404);
        done();
      }
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/specifications/SPEC-123/2.0/`);
    request.flush(
      { detail: 'Specification was not found.' },
      { status: 404, statusText: 'Not Found' }
    );
  });

  it('requests all editable lookup lists with one request', () => {
    service.getSpecificationEditOptions().subscribe((response) => {
      expect(response.rule_type).toEqual([]);
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/specifications/edit-options/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.keys()).toEqual([]);
    request.flush({ spec_version_status: [], rule_type: [], spec_usage: [], reference_system: [], default_condition: [] });
  });

  it('requests a security department page with literal search and backend offsets', () => {
    service.getSecurityDepartments(' 0007_% ', 80).subscribe();

    const request = httpMock.expectOne((req) =>
      req.url === `${environment.apiUrl}api/specifications/security-departments/`
    );
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('search')).toBe(' 0007_% ');
    expect(request.request.params.get('offset')).toBe('80');
    expect(request.request.params.get('limit')).toBe('40');
    request.flush({ items: [], total: 0, offset: 80, limit: 40 });
  });

  it('creates a version with encoded identifiers, an empty body, and the backend string identity', () => {
    const response = { specification: { spec_id: 'SPEC & beta', spec_version: 'release-candidate' } };
    service.createSpecificationVersion('SPEC & beta', '2.0 #1').subscribe(result => {
      expect(result).toEqual(response);
    });

    const request = httpMock.expectOne(
      `${environment.apiUrl}api/specifications/SPEC%20%26%20beta/2.0%20%231/versions/`
    );
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({});
    expect(request.request.headers.has('Authorization')).toBeFalse();
    expect(request.request.withCredentials).toBeFalse();
    expect(request.request.params.keys()).toEqual([]);
    request.flush(response, { status: 201, statusText: 'Created' });
  });

  it('patches only the supplied fields with encoded identifiers and unmodified values', () => {
    const patch: SpecificationEditRequestDto = {
      spec_description: ' Description; with whitespace ',
      oos_generating: false,
      spec_usage: null,
      rule_type: 'B',
      default_condition: '',
      security_department: '0007',
      reference_system: null,
      reference_key: ' Key ',
      ats_number: ''
    };
    const response: SpecificationEditResponseDto = {
      specification: { spec_id: 'SPEC/123', spec_version: '2.0 & beta' },
      updated_fields: [
        'spec_description', 'oos_generating', 'spec_usage', 'rule_type', 'default_condition',
        'security_department', 'reference_system', 'reference_key', 'ats_number'
      ]
    };
    service.updateSpecification('SPEC/123', '2.0 & beta', patch).subscribe(result => {
      expect(result).toEqual(response);
    });

    const request = httpMock.expectOne(
      `${environment.apiUrl}api/specifications/SPEC%2F123/2.0%20%26%20beta/`
    );
    expect(request.request.method).toBe('PATCH');
    expect(request.request.body).toEqual(patch);
    expect(request.request.headers.has('Authorization')).toBeFalse();
    expect(request.request.withCredentials).toBeFalse();
    expect(request.request.params.keys()).toEqual([]);
    request.flush(response);
  });

  it('does not add omitted fields to a sparse patch', () => {
    service.updateSpecification('SPEC-123', '2.0', { reference_key: '' }).subscribe();

    const request = httpMock.expectOne(`${environment.apiUrl}api/specifications/SPEC-123/2.0/`);
    expect(request.request.body).toEqual({ reference_key: '' });
    request.flush({
      specification: { spec_id: 'SPEC-123', spec_version: '2.0' },
      updated_fields: ['reference_key']
    });
  });

  for (const status of [400, 404, 409, 502]) {
    it(`propagates version errors (${status}) unchanged without a retry`, () => {
      const payload = { detail: 'Unable to create a new specification version in Nexus.' };
      let received: unknown;
      service.createSpecificationVersion('SPEC-123', '2.0').subscribe({
        next: () => fail('Expected a version error'),
        error: (error: unknown) => { received = error; }
      });

      const request = httpMock.expectOne(`${environment.apiUrl}api/specifications/SPEC-123/2.0/versions/`);
      request.flush(payload, { status, statusText: 'Write error' });
      expect(received).toEqual(jasmine.objectContaining({ status, error: payload }));
      httpMock.expectNone(`${environment.apiUrl}api/specifications/SPEC-123/2.0/versions/`);
    });

    it(`propagates patch errors (${status}) unchanged without a retry`, () => {
      const payload = { reference_key: ['Invalid reference key.'] };
      let received: unknown;
      service.updateSpecification('SPEC-123', '2.0', { reference_key: '' }).subscribe({
        next: () => fail('Expected a patch error'),
        error: (error: unknown) => { received = error; }
      });

      const request = httpMock.expectOne(`${environment.apiUrl}api/specifications/SPEC-123/2.0/`);
      request.flush(payload, { status, statusText: 'Write error' });
      expect(received).toEqual(jasmine.objectContaining({ status, error: payload }));
      httpMock.expectNone(`${environment.apiUrl}api/specifications/SPEC-123/2.0/`);
    });
  }
});
