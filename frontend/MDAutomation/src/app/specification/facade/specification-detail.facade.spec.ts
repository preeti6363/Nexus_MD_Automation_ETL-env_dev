import { fakeAsync, tick } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { ToastService } from '../../shared/toast/toast.service';
import { SpecificationApiService } from '../api/specification-api.service';
import {
  SpecificationDetailResponseDto, SpecificationEditOptionsResponseDto,
  SpecificationEditResponseDto, SpecificationVersionResponseDto
} from '../models/specification.dto';
import { SpecificationEditableValue } from '../models/specification.model';
import { SpecificationDetailFacade } from './specification-detail.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let value: T;
  const subscription = stream$.subscribe((nextValue) => {
    value = nextValue;
  });
  subscription.unsubscribe();
  return value as T;
}

const validResponse: SpecificationDetailResponseDto = {
  specification: {
    spec_id: 'SPEC-123',
    spec_version: '2.0',
    spec_description: 'Common specification',
    spec_version_status: { value: 'A', label: 'Active' },
    oos_generating: true,
    spec_purpose: null,
    spec_usage: { value: 'MFG', label: 'Manufacturing' },
    rule_type: { value: 'STANDARD', label: 'Standard' },
    default_condition: null,
    effective_date: '2026-01-01',
    approval_date: null,
    create_date: null,
    create_by: null,
    mod_date: null,
    mod_by: null,
    security_department: null,
    reference_system: null,
    reference_key: null,
    manufacturing_status: null,
    enovia_part_path_key: null,
    restricted: false,
    ats_number: null,
    ats_expiration_date: null
  }
};

describe('SpecificationDetailFacade', () => {
  let apiService: jasmine.SpyObj<SpecificationApiService>;
  let toastService: jasmine.SpyObj<ToastService>;
  let facade: SpecificationDetailFacade;

  beforeEach(() => {
    apiService = jasmine.createSpyObj<SpecificationApiService>(
      'SpecificationApiService', [
        'getSpecification', 'getSpecificationEditOptions', 'getSecurityDepartments',
        'createSpecificationVersion', 'updateSpecification'
      ]
    );
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showError', 'showSuccess', 'showInfo', 'showWarn']);
    facade = new SpecificationDetailFacade(apiService, toastService);
  });

  it('starts without detail data or loading state', () => {
    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  describe('write operations', () => {
    const value: SpecificationEditableValue = {
      specDescription: 'Common specification', oosGenerating: true, specUsage: 'MFG',
      ruleType: 'STANDARD', defaultCondition: null, securityDepartment: '',
      referenceSystem: null, referenceKey: '', atsNumber: ''
    };
    const identity = { spec_id: 'SPEC-123', spec_version: '2.0' };

    function loadProvisional(): void {
      apiService.getSpecification.and.returnValue(of({
        ...validResponse,
        specification: { ...validResponse.specification, spec_version_status: { value: 'P', label: 'Provisional' } }
      }));
      facade.load('SPEC-123', '2.0');
    }

    it('requires confirmation and keeps one pending request in the dialog, including for Provisional', () => {
      loadProvisional();
      const pending$ = new Subject<SpecificationVersionResponseDto>();
      apiService.createSpecificationVersion.and.returnValue(pending$);
      facade.createVersion();
      expect(apiService.createSpecificationVersion).not.toHaveBeenCalled();
      facade.openVersionDialog();
      expect(latestValue(facade.versionDialog$).phase).toBe('confirmation');
      facade.createVersion();
      facade.createVersion();
      facade.closeVersionDialog();
      facade.openVersionDialog();
      expect(apiService.createSpecificationVersion).toHaveBeenCalledOnceWith('SPEC-123', '2.0');
      expect(latestValue(facade.versionDialog$).phase).toBe('loading');

      pending$.next({ specification: { ...identity, spec_version: '3.beta' } });
      pending$.complete();
      expect(latestValue(facade.versionDialog$)).toEqual({
        phase: 'success', source: { specificationId: 'SPEC-123', specificationVersion: '2.0' },
        created: { specificationId: 'SPEC-123', specificationVersion: '3.beta' }, errorMessage: null
      });
      expect(latestValue(facade.detail$)?.specificationVersion).toBe('2.0');
      facade.closeVersionDialog();
      expect(latestValue(facade.versionDialog$).phase).toBe('closed');
    });

    it('also creates versions from Active specifications', () => {
      apiService.getSpecification.and.returnValue(of(validResponse));
      apiService.createSpecificationVersion.and.returnValue(of({ specification: { ...identity, spec_version: '3' } }));
      facade.load('SPEC-123', '2.0');
      facade.openVersionDialog();
      facade.createVersion();
      expect(latestValue(facade.versionDialog$).phase).toBe('success');
    });

    it('shows backend errors in the same dialog without toasts or automatic retry', () => {
      loadProvisional();
      apiService.createSpecificationVersion.and.returnValue(throwError({
        status: 502, error: { detail: 'Unable to create a new specification version in Nexus.' }
      }));
      facade.openVersionDialog();
      facade.createVersion();
      facade.createVersion();
      expect(latestValue(facade.versionDialog$).phase).toBe('error');
      expect(latestValue(facade.versionDialog$).errorMessage).toContain('Unable to create');
      expect(latestValue(facade.versionDialog$).errorMessage).toContain('may already have been created');
      expect(apiService.createSpecificationVersion).toHaveBeenCalledTimes(1);
      expect(toastService.showError).not.toHaveBeenCalled();
    });

    it('ends a timed-out version request with an uncertain-result warning', fakeAsync(() => {
      loadProvisional();
      apiService.createSpecificationVersion.and.returnValue(new Subject<SpecificationVersionResponseDto>());
      facade.openVersionDialog();
      facade.createVersion();
      tick(30_000);
      expect(latestValue(facade.versionDialog$).phase).toBe('error');
      expect(latestValue(facade.versionDialog$).errorMessage).toContain('Check the specification versions');
      expect(apiService.createSpecificationVersion).toHaveBeenCalledTimes(1);
    }));

    it('does not publish a version result after route change or destruction', () => {
      loadProvisional();
      const pending$ = new Subject<SpecificationVersionResponseDto>();
      apiService.createSpecificationVersion.and.returnValue(pending$);
      facade.openVersionDialog();
      facade.createVersion();
      facade.load('SPEC-123', null);
      pending$.next({ specification: { ...identity, spec_version: '3' } });
      expect(latestValue(facade.versionDialog$).phase).toBe('closed');
      expect(pending$.observers.length).toBe(0);
      facade.ngOnDestroy();
    });

    it('rejects malformed successful creation instead of inventing a version', () => {
      loadProvisional();
      apiService.createSpecificationVersion.and.returnValue(of({ specification: identity }));
      facade.openVersionDialog();
      facade.createVersion();
      expect(latestValue(facade.versionDialog$).phase).toBe('error');
      expect(latestValue(facade.versionDialog$).created).toBeNull();
    });

    it('sends only changed fields, prevents duplicate saves and refreshes details after acknowledgment', () => {
      loadProvisional();
      const pending$ = new Subject<SpecificationEditResponseDto>();
      apiService.updateSpecification.and.returnValue(pending$);
      const saved = jasmine.createSpy('saved');
      facade.saved$.subscribe(saved);
      facade.save({ ...value, referenceKey: 'NEW' });
      facade.save({ ...value, referenceKey: 'NEW' });
      facade.openVersionDialog();
      expect(latestValue(facade.saveState$).saving).toBeTrue();
      expect(latestValue(facade.versionDialog$).phase).toBe('closed');
      expect(apiService.updateSpecification).toHaveBeenCalledOnceWith('SPEC-123', '2.0', { reference_key: 'NEW' });
      apiService.getSpecification.and.returnValue(of({
        ...validResponse, specification: { ...validResponse.specification, reference_key: 'NEW' }
      }));
      pending$.next({ specification: identity, updated_fields: ['reference_key'] });
      pending$.complete();
      expect(saved).toHaveBeenCalledTimes(1);
      expect(toastService.showSuccess).toHaveBeenCalled();
      expect(latestValue(facade.saveState$).saving).toBeFalse();
      expect(latestValue(facade.detail$)?.referenceKey).toBe('NEW');
    });

    it('does not send a no-op PATCH or allow saving a non-Provisional specification', () => {
      loadProvisional();
      facade.save(value);
      expect(apiService.updateSpecification).not.toHaveBeenCalled();
      expect(toastService.showInfo).toHaveBeenCalled();
      apiService.getSpecification.and.returnValue(of(validResponse));
      facade.load('SPEC-123', '2.0');
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(apiService.updateSpecification).not.toHaveBeenCalled();
      expect(toastService.showError).toHaveBeenCalledWith('Only Provisional specifications can be edited.');
    });

    it('retains details and reports field validation errors without refreshing or discarding edits', () => {
      loadProvisional();
      apiService.updateSpecification.and.returnValue(throwError({
        status: 400, error: { reference_key: ['Invalid reference key.'] }
      }));
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(latestValue(facade.saveState$).fieldErrors.reference_key).toBe('Invalid reference key.');
      expect(latestValue(facade.saveState$).saving).toBeFalse();
      expect(latestValue(facade.detail$)).not.toBeNull();
      expect(apiService.getSpecification).toHaveBeenCalledTimes(1);
      expect(toastService.showSuccess).not.toHaveBeenCalled();
    });

    it('keeps a backend status conflict visible and does not claim success', () => {
      loadProvisional();
      apiService.updateSpecification.and.returnValue(throwError({
        status: 409, error: { detail: 'Only Provisional specifications can be edited.' }
      }));
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(latestValue(facade.saveState$).errorMessage).toBe('Only Provisional specifications can be edited.');
      expect(toastService.showSuccess).not.toHaveBeenCalled();
      expect(apiService.updateSpecification).toHaveBeenCalledTimes(1);
    });

    it('rejects a malformed save acknowledgment without claiming success or refreshing', () => {
      loadProvisional();
      apiService.updateSpecification.and.returnValue(of({ specification: identity, updated_fields: [] }));
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(latestValue(facade.saveState$).errorMessage).toContain('may already have been saved');
      expect(latestValue(facade.saveState$).saving).toBeFalse();
      expect(apiService.getSpecification).toHaveBeenCalledTimes(1);
      expect(toastService.showSuccess).not.toHaveBeenCalled();
    });

    it('times out saving without retry and keeps a warning to verify the persisted state', fakeAsync(() => {
      loadProvisional();
      apiService.updateSpecification.and.returnValue(new Subject<SpecificationEditResponseDto>());
      facade.save({ ...value, referenceKey: 'NEW' });
      tick(30_000);
      expect(latestValue(facade.saveState$).saving).toBeFalse();
      expect(latestValue(facade.saveState$).errorMessage).toContain('Verify the specification in Nexus');
      expect(apiService.updateSpecification).toHaveBeenCalledTimes(1);
      expect(latestValue(facade.detail$)).not.toBeNull();
    }));

    it('does not save while version creation is pending', () => {
      loadProvisional();
      apiService.createSpecificationVersion.and.returnValue(new Subject<SpecificationVersionResponseDto>());
      facade.openVersionDialog();
      facade.createVersion();
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(apiService.updateSpecification).not.toHaveBeenCalled();
      facade.ngOnDestroy();
    });

    it('blocks navigation with a warning only while a write is pending', () => {
      loadProvisional();
      expect(facade.canLeave()).toBeTrue();
      const version$ = new Subject<SpecificationVersionResponseDto>();
      apiService.createSpecificationVersion.and.returnValue(version$);
      facade.openVersionDialog();
      expect(facade.canLeave()).toBeTrue();
      facade.createVersion();
      expect(facade.canLeave()).toBeFalse();
      expect(toastService.showWarn).toHaveBeenCalledWith(
        'Please wait for the specification operation to finish before leaving this page.'
      );
      version$.next({ specification: { ...identity, spec_version: '3' } });
      version$.complete();
      expect(facade.canLeave()).toBeTrue();
      facade.closeVersionDialog();
      const save$ = new Subject<SpecificationEditResponseDto>();
      apiService.updateSpecification.and.returnValue(save$);
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(facade.canLeave()).toBeFalse();
      save$.error({ status: 400, error: { detail: 'Invalid changes.' } });
      expect(facade.canLeave()).toBeTrue();
    });

    it('distinguishes a failed refresh from a confirmed save and removes the stale baseline', () => {
      loadProvisional();
      apiService.updateSpecification.and.returnValue(of({ specification: identity, updated_fields: ['reference_key'] }));
      apiService.getSpecification.and.returnValue(throwError({ status: 502, error: { detail: 'Read unavailable.' } }));
      facade.save({ ...value, referenceKey: 'NEW' });
      expect(toastService.showSuccess).toHaveBeenCalled();
      expect(toastService.showError).toHaveBeenCalledWith(
        'Changes were saved, but details could not be refreshed. Read unavailable.'
      );
      expect(latestValue(facade.detail$)).toBeNull();
      expect(latestValue(facade.saveState$).errorMessage).toBeNull();
      expect(latestValue(facade.saveState$).saving).toBeFalse();
    });

    it('cancels a pending save on route change without stale notifications or refresh', () => {
      loadProvisional();
      const pending$ = new Subject<SpecificationEditResponseDto>();
      apiService.updateSpecification.and.returnValue(pending$);
      facade.save({ ...value, referenceKey: 'NEW' });
      facade.load(null, null);
      pending$.next({ specification: identity, updated_fields: ['reference_key'] });
      expect(pending$.observers.length).toBe(0);
      expect(toastService.showSuccess).not.toHaveBeenCalled();
      expect(latestValue(facade.saveState$).saving).toBeFalse();
      expect(latestValue(facade.detail$)).toBeNull();
    });
  });

  it('retrieves a normalized route selection and exposes only the mapped model', () => {
    apiService.getSpecification.and.returnValue(of(validResponse));

    facade.load(' SPEC-123 ', ' 2.0 ');

    expect(apiService.getSpecification).toHaveBeenCalledWith('SPEC-123', '2.0');
    expect(latestValue(facade.detail$)).toEqual(jasmine.objectContaining({
      specificationId: 'SPEC-123',
      specificationVersion: '2.0',
      specUsage: { value: 'MFG', label: 'Manufacturing' }
    }));
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('does not request details before both route parameters are available', () => {
    facade.load('SPEC-123', null);

    expect(apiService.getSpecification).not.toHaveBeenCalled();
    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('cancels a pending request when a later route has missing parameters', () => {
    const pendingRequest$ = new Subject<SpecificationDetailResponseDto>();
    apiService.getSpecification.and.returnValue(pendingRequest$);

    facade.load('SPEC-123', '1.0');
    facade.load('SPEC-123', null);
    pendingRequest$.next(validResponse);
    pendingRequest$.complete();

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('clears data, closes loading, and reports a malformed response', () => {
    apiService.getSpecification.and.returnValue(of({ specification: {} } as SpecificationDetailResponseDto));

    facade.load('SPEC-123', '2.0');

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve specification details.');
  });

  it('surfaces a backend error detail and clears the state', () => {
    apiService.getSpecification.and.returnValue(throwError({
      status: 404,
      error: { detail: 'Specification was not found.' }
    }));

    facade.load('SPEC-123', '2.0');

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Specification was not found.');
  });

  it('rejects a response whose composite identifier does not match the route', () => {
    apiService.getSpecification.and.returnValue(of({
      ...validResponse,
      specification: { ...validResponse.specification, spec_id: 'SPEC-456' }
    }));

    facade.load('SPEC-123', '2.0');

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve specification details.');
  });

  it('times out a stalled request and cleans up loading', fakeAsync(() => {
    apiService.getSpecification.and.returnValue(new Subject<SpecificationDetailResponseDto>());

    facade.load('SPEC-123', '2.0');
    tick(30_000);

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve specification details.');
  }));

  it('cancels a previous request so its completion cannot replace the newest detail', () => {
    const first$ = new Subject<SpecificationDetailResponseDto>();
    const second$ = new Subject<SpecificationDetailResponseDto>();
    apiService.getSpecification.and.returnValues(first$, second$);

    facade.load('SPEC-123', '1.0');
    facade.load('SPEC-456', '2.0');
    first$.next(validResponse);
    first$.complete();

    expect(latestValue(facade.detail$)).toBeNull();
    expect(latestValue(facade.loading$)).toBeTrue();

    second$.next({
      ...validResponse,
      specification: { ...validResponse.specification, spec_id: 'SPEC-456' }
    });
    second$.complete();

    expect(latestValue(facade.detail$)?.specificationId).toBe('SPEC-456');
    expect(latestValue(facade.loading$)).toBeFalse();
  });

  it('loads editable options on entering edit mode and ignores status options', () => {
    apiService.getSpecificationEditOptions.and.returnValue(of({
      spec_version_status: [{ value: 'A', label: 'Active' }],
      rule_type: [{ value: 'RULE', label: 'Standard' }],
      spec_usage: [{ value: 'USE', label: null }],
      reference_system: [{ value: 'ENOVIA', label: 'Enovia' }],
      default_condition: [{ value: 'Ambient', label: 'Room temperature' }]
    }));

    facade.openEditOptions();

    expect(apiService.getSpecificationEditOptions).toHaveBeenCalledTimes(1);
    expect(latestValue(facade.editOptions$)).toEqual({
      ruleType: [{ value: 'RULE', label: 'Standard' }],
      specUsage: [{ value: 'USE', label: 'USE' }],
      referenceSystem: [{ value: 'ENOVIA', label: 'Enovia' }],
      defaultCondition: [{ value: 'Ambient', label: 'Room temperature' }]
    });
    expect(latestValue(facade.editOptionsLoading$)).toBeFalse();
  });

  it('cancels pending edit options on exit and route change without publishing stale results', () => {
    const pending$ = new Subject<SpecificationEditOptionsResponseDto>();
    apiService.getSpecificationEditOptions.and.returnValue(pending$);
    facade.openEditOptions();
    expect(latestValue(facade.editOptionsLoading$)).toBeTrue();
    facade.closeEditOptions();
    pending$.next({ rule_type: [{ value: 'OLD', label: 'Old' }], spec_usage: [], reference_system: [], default_condition: [] });
    expect(latestValue(facade.editOptions$)).toBeNull();
    expect(latestValue(facade.editOptionsLoading$)).toBeFalse();

    const nextPending$ = new Subject<SpecificationEditOptionsResponseDto>();
    apiService.getSpecificationEditOptions.and.returnValue(nextPending$);
    apiService.getSpecification.and.returnValue(of({
      ...validResponse,
      specification: { ...validResponse.specification, spec_id: 'DIFFERENT' }
    }));
    facade.openEditOptions();
    facade.load('DIFFERENT', '2.0');
    nextPending$.next({ rule_type: [{ value: 'STALE', label: 'Stale' }], spec_usage: [], reference_system: [], default_condition: [] });
    expect(latestValue(facade.editOptions$)).toBeNull();
    expect(latestValue(facade.editOptionsLoading$)).toBeFalse();
  });

  it('surfaces edit-options failures and clears the loading state', () => {
    apiService.getSpecificationEditOptions.and.returnValue(throwError({
      status: 502, error: { detail: 'Unable to retrieve edit options.' }
    }));

    facade.openEditOptions();

    expect(latestValue(facade.editOptions$)).toBeNull();
    expect(latestValue(facade.editOptionsLoading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve edit options.');
  });

  it('keeps only backend results in the virtual list and fills pages at backend offsets', () => {
    apiService.getSecurityDepartments.and.returnValue(of({
      items: Array.from({ length: 40 }, (_, index) => ({
        department_id: String(index).padStart(4, '0'),
        department_description: 'Description'
      })),
      total: 90, offset: 0, limit: 40
    }));
    facade.openDepartments();

    expect(apiService.getSecurityDepartments).toHaveBeenCalledWith('', 0, 40);
    expect(latestValue(facade.departmentOptions$).length).toBe(90);
    expect(latestValue(facade.departmentReady$)).toBeTrue();
    expect(latestValue(facade.departmentOptions$)[89]).toEqual({
      value: '', label: '', disabled: true
    });
    expect(latestValue(facade.departmentOptions$).slice(40).every((option) => option.disabled)).toBeTrue();

    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: '0080', department_description: null }],
      total: 90, offset: 80, limit: 40
    }));
    facade.loadDepartments(85);
    expect(apiService.getSecurityDepartments).toHaveBeenCalledWith('', 80, 40);
    expect(latestValue(facade.departmentOptions$)[80]).toEqual({ value: '0080', label: '0080', description: null });
    expect(latestValue(facade.departmentOptions$)[0]).toEqual({
      value: '0000', label: '0000', description: 'Description'
    });
    expect(latestValue(facade.departmentOptions$)[79].disabled).toBeTrue();
  });

  it('cancels stale lookup and searches again from zero without a synthetic option', () => {
    const pending$ = new Subject<{ items: { department_id: string; department_description: string | null }[];
      total: number; offset: number; limit: number }>();
    apiService.getSecurityDepartments.and.returnValue(pending$);
    facade.openDepartments();
    facade.searchDepartments(' prague ');
    pending$.next({ items: [{ department_id: 'OLD', department_description: null }],
      total: 1, offset: 0, limit: 40 });
    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: 'B680', department_description: null }],
      total: 1, offset: 0, limit: 40
    }));
    facade.loadDepartments(0);

    expect(apiService.getSecurityDepartments).toHaveBeenCalledWith('prague', 0, 40);
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: 'B680', label: 'B680', description: null }]);
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('retains old results during search, replaces equally sized pages, and keeps results after a failed search', () => {
    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: 'OLD', department_description: null }],
      total: 1, offset: 0, limit: 40
    }));
    facade.openDepartments();
    const pending$ = new Subject<{ items: { department_id: string; department_description: string | null }[];
      total: number; offset: number; limit: number }>();
    apiService.getSecurityDepartments.and.returnValue(pending$);

    facade.searchDepartments('111');
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: 'OLD', label: 'OLD', description: null }]);
    expect(latestValue(facade.departmentSearchLoading$)).toBeTrue();
    facade.loadDepartments(80);
    expect(apiService.getSecurityDepartments).toHaveBeenCalledTimes(1);
    facade.loadDepartments(0);
    expect(apiService.getSecurityDepartments).toHaveBeenCalledWith('111', 0, 40);
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: 'OLD', label: 'OLD', description: null }]);

    let loadingWhenResultsPublished: boolean | undefined;
    const replacementSubscription = facade.departmentOptions$.subscribe((options) => {
      if (options[0]?.value === '111') {
        loadingWhenResultsPublished = latestValue(facade.departmentSearchLoading$);
      }
    });
    pending$.next({ items: [{ department_id: '111', department_description: null }],
      total: 1, offset: 0, limit: 40 });
    pending$.complete();
    replacementSubscription.unsubscribe();
    expect(loadingWhenResultsPublished).toBeTrue();
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: '111', label: '111', description: null }]);
    expect(latestValue(facade.departmentSearchLoading$)).toBeFalse();

    apiService.getSecurityDepartments.and.returnValue(throwError({ status: 503 }));
    facade.searchDepartments('invalid');
    facade.loadDepartments(0);
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: '111', label: '111', description: null }]);
    expect(latestValue(facade.departmentSearchLoading$)).toBeFalse();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve security departments.');
    facade.loadDepartments(40);
    expect(apiService.getSecurityDepartments).not.toHaveBeenCalledWith('invalid', 40, 40);

    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: 'RECOVERED', department_description: null }],
      total: 41, offset: 0, limit: 40
    }));
    facade.loadDepartments(0);
    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: '0040', department_description: null }],
      total: 41, offset: 40, limit: 40
    }));
    facade.loadDepartments(40);
    expect(latestValue(facade.departmentOptions$)[40]).toEqual({ value: '0040', label: '0040', description: null });
  });

  it('replaces the previous result with a confirmed empty response and ignores a cancelled search', () => {
    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: 'OLD', department_description: null }],
      total: 1, offset: 0, limit: 40
    }));
    facade.openDepartments();
    const cancelled$ = new Subject<{ items: { department_id: string; department_description: string | null }[];
      total: number; offset: number; limit: number }>();
    const current$ = new Subject<{ items: { department_id: string; department_description: string | null }[];
      total: number; offset: number; limit: number }>();
    apiService.getSecurityDepartments.and.returnValues(cancelled$, current$);
    facade.searchDepartments('first');
    facade.loadDepartments(0);
    facade.searchDepartments('second');
    facade.loadDepartments(0);
    cancelled$.next({ items: [{ department_id: 'STALE', department_description: null }],
      total: 1, offset: 0, limit: 40 });
    cancelled$.complete();
    expect(latestValue(facade.departmentOptions$)).toEqual([{ value: 'OLD', label: 'OLD', description: null }]);
    expect(latestValue(facade.departmentSearchLoading$)).toBeTrue();

    current$.next({ items: [], total: 0, offset: 0, limit: 40 });
    current$.complete();
    expect(latestValue(facade.departmentOptions$)).toEqual([]);
    expect(latestValue(facade.departmentSearchLoading$)).toBeFalse();
  });

  it('queues a later page until the initial lookup completes', () => {
    const first$ = new Subject<{
      items: { department_id: string; department_description: string | null }[];
      total: number; offset: number; limit: number
    }>();
    apiService.getSecurityDepartments.and.returnValues(first$, of({
      items: [{ department_id: '0040', department_description: null }],
      total: 41, offset: 40, limit: 40
    }));
    facade.openDepartments();
    expect(latestValue(facade.departmentReady$)).toBeFalse();
    facade.loadDepartments(40);
    expect(apiService.getSecurityDepartments).toHaveBeenCalledTimes(1);

    first$.next({
      items: [{ department_id: '0007', department_description: null }],
      total: 41, offset: 0, limit: 40
    });
    first$.complete();

    expect(apiService.getSecurityDepartments).toHaveBeenCalledWith('', 40, 40);
    expect(latestValue(facade.departmentOptions$)[0]).toEqual({ value: '0007', label: '0007', description: null });
    expect(latestValue(facade.departmentOptions$)[40]).toEqual({ value: '0040', label: '0040', description: null });
  });

  it('reports malformed lookup and backend errors without enabling an empty initial panel', () => {
    apiService.getSecurityDepartments.and.returnValue(of({
      items: [{ department_id: '0007', department_description: null }],
      total: 0, offset: 0, limit: 40
    }));
    facade.openDepartments();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve security departments.');
    expect(latestValue(facade.departmentOptions$)).toEqual([]);
    expect(latestValue(facade.departmentReady$)).toBeFalse();

    apiService.getSecurityDepartments.and.returnValue(throwError({
      error: { detail: 'Unable to retrieve security departments from Nexus.' }
    }));
    facade.loadDepartments(0);
    expect(toastService.showError).toHaveBeenCalledWith('Unable to retrieve security departments from Nexus.');
    expect(latestValue(facade.departmentLoading$)).toBeFalse();
  });

});
