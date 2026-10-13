import { fakeAsync, tick } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { SpecificationApiService } from '../api/specification-api.service';
import { SpecificationSearchResponseDto } from '../models/specification.dto';
import { ToastService } from '../../shared/toast/toast.service';
import { SpecificationSearchFacade } from './specification-search.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let value: T;
  const subscription = stream$.subscribe((nextValue) => {
    value = nextValue;
  });
  subscription.unsubscribe();
  return value as T;
}

describe('SpecificationSearchFacade', () => {
  let apiService: jasmine.SpyObj<SpecificationApiService>;
  let toastService: jasmine.SpyObj<ToastService>;
  let facade: SpecificationSearchFacade;

  beforeEach(() => {
    apiService = jasmine.createSpyObj<SpecificationApiService>('SpecificationApiService', ['searchSpecifications']);
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showError']);
    facade = new SpecificationSearchFacade(apiService, toastService);
  });

  it('starts with no page result, loading disabled, first page, and default page size', () => {
    expect(latestValue(facade.results$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(latestValue(facade.first$)).toBe(0);
    expect(latestValue(facade.rows$)).toBe(50);
  });

  it('normalizes a search, stores expanded mapped results, and closes loading', () => {
    const response: SpecificationSearchResponseDto = {
      specifications: [{
        spec_id: 'SPEC-123',
        spec_version: '2.0',
        reference_key: ' GCAS-123 ',
        spec_description: ' Common specification ',
        security_department: ' Quality ',
        spec_version_status: ' A '
      }],
      page: 1,
      page_size: 50,
      total: 1,
      total_pages: 1
    };
    apiService.searchSpecifications.and.returnValue(of(response));

    facade.search({
      spec_id: '  SPEC-123  ',
      spec_version: ' 2.0 ',
      reference_key: '  GCAS-123  '
    });

    expect(apiService.searchSpecifications).toHaveBeenCalledWith({
      spec_id: 'SPEC-123',
      spec_version: '2.0',
      reference_key: 'GCAS-123'
    }, 1, 50);
    expect(latestValue(facade.results$)).toEqual({
      specifications: [{
        specificationId: 'SPEC-123',
        specificationVersion: '2.0',
        referenceKey: 'GCAS-123',
        specDescription: 'Common specification',
        securityDepartment: 'Quality',
        specVersionStatus: 'A'
      }],
      page: 1,
      pageSize: 50,
      total: 1,
      totalPages: 1
    });
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('retains a successful empty out-of-range page and its server metadata', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [],
      page: 4,
      page_size: 50,
      total: 125,
      total_pages: 3
    }));

    facade.search({});

    expect(latestValue(facade.results$)).toEqual({
      specifications: [],
      page: 4,
      pageSize: 50,
      total: 125,
      totalPages: 3
    });
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('retains null values for all nullable fields in mapped facade state', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [{
        spec_id: 'SPEC-123',
        spec_version: '2.0',
        reference_key: null,
        spec_description: null,
        security_department: null,
        spec_version_status: null
      }],
      page: 1,
      page_size: 50,
      total: 1,
      total_pages: 1
    }));

    facade.search({ reference_key: 'GCAS-123' });

    expect(latestValue(facade.results$)?.specifications).toEqual([{
      specificationId: 'SPEC-123',
      specificationVersion: '2.0',
      referenceKey: null,
      specDescription: null,
      securityDepartment: null,
      specVersionStatus: null
    }]);
  });

  it('omits all blank filters including reference key before delegating to the API', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [],
      page: 1,
      page_size: 50,
      total: 0,
      total_pages: 0
    }));

    facade.search({
      spec_id: '  ',
      spec_version: '  ',
      reference_key: '  '
    });

    expect(apiService.searchSpecifications).toHaveBeenCalledWith({}, 1, 50);
  });

  it('shows the 502 backend detail and closes loading', () => {
    apiService.searchSpecifications.and.returnValue(throwError({
      status: 502,
      error: { detail: 'Unable to search specifications in Nexus.' }
    }));

    facade.search({ spec_id: 'SPEC-123' });

    expect(toastService.showError).toHaveBeenCalledWith('Unable to search specifications in Nexus.');
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('clears stale page state before a new request', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [{
        spec_id: 'SPEC-123',
        spec_version: '2.0',
        reference_key: null,
        spec_description: null,
        security_department: null,
        spec_version_status: null
      }],
      page: 1,
      page_size: 50,
      total: 1,
      total_pages: 1
    }));
    facade.search({ spec_id: 'SPEC-123' });
    const response$ = new Subject<SpecificationSearchResponseDto>();
    apiService.searchSpecifications.and.returnValue(response$);

    facade.search({ spec_id: 'SPEC-456' });

    expect(latestValue(facade.results$)).toBeNull();
  });

  it('clears stale page state, shows detail, and closes loading on a 400 failure', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [],
      page: 1,
      page_size: 50,
      total: 0,
      total_pages: 0
    }));
    facade.search({ spec_id: 'SPEC-123' });
    apiService.searchSpecifications.and.returnValue(throwError({
      status: 400,
      error: { detail: 'Invalid search filters.' }
    }));

    facade.search({});

    expect(latestValue(facade.results$)).toBeNull();
    expect(toastService.showError).toHaveBeenCalledWith('Invalid search filters.');
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('uses a safe fallback for an unknown failure shape', () => {
    apiService.searchSpecifications.and.returnValue(throwError(new Error('Unexpected')));

    facade.search({ spec_id: 'SPEC-123' });

    expect(toastService.showError).toHaveBeenCalledWith('Unable to search specifications.');
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('times out a stalled request and clears loading', fakeAsync(() => {
    apiService.searchSpecifications.and.returnValue(new Subject<SpecificationSearchResponseDto>());

    facade.search({});
    tick(30_000);

    expect(toastService.showError).toHaveBeenCalledWith('Unable to search specifications.');
    expect(latestValue(facade.loading$)).toBeFalse();
  }));

  it('cancels an earlier in-flight search so only the latest response controls results and loading', () => {
    const first$ = new Subject<SpecificationSearchResponseDto>();
    const second$ = new Subject<SpecificationSearchResponseDto>();
    apiService.searchSpecifications.and.returnValues(first$, second$);

    facade.search({ spec_id: 'SPEC-123' });
    facade.search({ spec_id: 'SPEC-456' });

    expect(apiService.searchSpecifications).toHaveBeenCalledTimes(2);
    expect(latestValue(facade.loading$)).toBeTrue();

    first$.next({
      specifications: [{
        spec_id: 'STALE', spec_version: '1.0', reference_key: null,
        spec_description: null, security_department: null, spec_version_status: null
      }],
      page: 1, page_size: 50, total: 1, total_pages: 1
    });
    first$.complete();

    expect(latestValue(facade.results$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeTrue();

    second$.next({
      specifications: [{
        spec_id: 'FRESH', spec_version: '2.0', reference_key: null,
        spec_description: null, security_department: null, spec_version_status: null
      }],
      page: 1, page_size: 50, total: 1, total_pages: 1
    });
    second$.complete();

    expect(latestValue(facade.results$)?.specifications[0].specificationId).toBe('FRESH');
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('retains normalized filters across a page-change request', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 50, total: 100, total_pages: 2
    }));
    facade.search({ spec_id: '  SPEC-123  ' });
    apiService.searchSpecifications.calls.reset();
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 2, page_size: 50, total: 100, total_pages: 2
    }));

    facade.onPageChange({ first: 50, rows: 50 });

    expect(apiService.searchSpecifications).toHaveBeenCalledWith({ spec_id: 'SPEC-123' }, 2, 50);
    expect(latestValue(facade.first$)).toBe(50);
    expect(latestValue(facade.rows$)).toBe(50);
  });

  it('clears the previous result while loading a requested page', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 50, total: 100, total_pages: 2
    }));
    facade.search({ spec_id: 'SPEC-123' });

    const pageResponse$ = new Subject<SpecificationSearchResponseDto>();
    apiService.searchSpecifications.and.returnValue(pageResponse$);
    facade.onPageChange({ first: 50, rows: 50 });

    expect(latestValue(facade.results$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeTrue();
  });

  it('resets to page 1 when the paginator page size changes', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 50, total: 125, total_pages: 3
    }));
    facade.search({});
    facade.onPageChange({ first: 100, rows: 50 });
    apiService.searchSpecifications.calls.reset();
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 25, total: 125, total_pages: 5
    }));

    facade.onPageChange({ first: 100, rows: 25 });

    expect(apiService.searchSpecifications).toHaveBeenCalledWith({}, 1, 25);
    expect(latestValue(facade.first$)).toBe(0);
    expect(latestValue(facade.rows$)).toBe(25);
  });

  it('resets to page 1 and preserves the current page size on a new search', () => {
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 25, total: 60, total_pages: 3
    }));
    facade.search({});
    facade.onPageChange({ first: 25, rows: 25 });
    apiService.searchSpecifications.calls.reset();
    apiService.searchSpecifications.and.returnValue(of({
      specifications: [], page: 1, page_size: 25, total: 5, total_pages: 1
    }));

    facade.search({ spec_id: 'SPEC-999' });

    expect(apiService.searchSpecifications).toHaveBeenCalledWith({ spec_id: 'SPEC-999' }, 1, 25);
    expect(latestValue(facade.first$)).toBe(0);
    expect(latestValue(facade.rows$)).toBe(25);
  });

  it('cancels an in-flight request when the facade is destroyed', () => {
    const response$ = new Subject<SpecificationSearchResponseDto>();
    apiService.searchSpecifications.and.returnValue(response$);

    facade.search({ spec_id: 'SPEC-123' });
    facade.ngOnDestroy();
    response$.error({ error: { detail: 'Unable to search specifications in Nexus.' } });

    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).not.toHaveBeenCalled();
  });
});
