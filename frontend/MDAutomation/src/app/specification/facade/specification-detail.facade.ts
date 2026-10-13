import { Injectable, OnDestroy } from '@angular/core';
import { BehaviorSubject, EMPTY, merge, Subject } from 'rxjs';
import { catchError, finalize, map, switchMap, takeUntil, tap, timeout } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { SpecificationApiService } from '../api/specification-api.service';
import { SecurityDepartmentPageDto } from '../models/specification.dto';
import { mapSpecificationDetailResponseToDetail, mapSpecificationEditOptions } from '../models/specification.mapper';
import {
  SecurityDepartmentOption, SpecificationDetail, SpecificationEditableValue, SpecificationEditOptions,
  SpecificationSaveState, SpecificationVersionDialogState
} from '../models/specification.model';
import {
  buildSpecificationPatch, getSpecificationWriteError,
  mapSpecificationEditResponse, mapSpecificationVersionResponse
} from '../utils/specification-edit.utils';

interface SpecificationDetailRequest {
  specificationId: string;
  specificationVersion: string;
  refreshAfterSave?: boolean;
}

interface DepartmentRequest {
  search: string;
  offset: number;
}

const UNLOADED_DEPARTMENT_OPTION: SecurityDepartmentOption = {
  value: '',
  label: '',
  disabled: true
};

@Injectable()
export class SpecificationDetailFacade implements OnDestroy {
  private static readonly DEPARTMENT_PAGE_SIZE = 40;
  private readonly destroy$ = new Subject<void>();
  private readonly requestSubject = new Subject<SpecificationDetailRequest | null>();
  private readonly detailSubject = new BehaviorSubject<SpecificationDetail | null>(null);
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly editOptionsRequestSubject = new Subject<boolean>();
  private readonly editOptionsSubject = new BehaviorSubject<SpecificationEditOptions | null>(null);
  private readonly editOptionsLoadingSubject = new BehaviorSubject<boolean>(false);
  private readonly departmentRequestSubject = new Subject<DepartmentRequest | null>();
  private readonly departmentOptionsSubject = new BehaviorSubject<SecurityDepartmentOption[]>([]);
  private readonly departmentLoadingSubject = new BehaviorSubject<boolean>(false);
  private readonly departmentSearchLoadingSubject = new BehaviorSubject<boolean>(false);
  private readonly departmentReadySubject = new BehaviorSubject<boolean>(false);
  private departmentBuffer: (SecurityDepartmentOption | null)[] = [];
  private departmentSearch = '';
  private departmentSearchFailed = false;
  private pendingDepartmentRequest: DepartmentRequest | null = null;
  private queuedDepartmentOffset: number | null = null;
  private departmentTotal: number | null = null;
  private readonly loadedDepartmentOffsets = new Set<number>();
  private activeRequestId = 0;
  private activeEditOptionsRequestId = 0;
  private readonly mutationReset$ = new Subject<void>();
  private readonly versionDialogSubject = new BehaviorSubject<SpecificationVersionDialogState>({
    phase: 'closed', source: null, created: null, errorMessage: null
  });
  private readonly saveStateSubject = new BehaviorSubject<SpecificationSaveState>({
    saving: false, errorMessage: null, fieldErrors: {}
  });
  private readonly savedSubject = new Subject<void>();

  readonly detail$ = this.detailSubject.asObservable();
  readonly loading$ = this.loadingSubject.asObservable();
  readonly editOptions$ = this.editOptionsSubject.asObservable();
  readonly editOptionsLoading$ = this.editOptionsLoadingSubject.asObservable();
  readonly departmentOptions$ = this.departmentOptionsSubject.asObservable();
  readonly departmentLoading$ = this.departmentLoadingSubject.asObservable();
  readonly departmentSearchLoading$ = this.departmentSearchLoadingSubject.asObservable();
  readonly departmentReady$ = this.departmentReadySubject.asObservable();
  readonly versionDialog$ = this.versionDialogSubject.asObservable();
  readonly saveState$ = this.saveStateSubject.asObservable();
  readonly saved$ = this.savedSubject.asObservable();

  constructor(
    private readonly specificationApiService: SpecificationApiService,
    private readonly toastService: ToastService
  ) {
    this.bindRequestPipeline();
    this.bindEditOptionsPipeline();
    this.bindDepartmentPipeline();
  }

  openEditOptions(): void {
    this.editOptionsRequestSubject.next(true);
  }

  closeEditOptions(): void {
    this.editOptionsRequestSubject.next(false);
  }

  openVersionDialog(): void {
    const detail = this.detailSubject.value;
    if (!detail || this.saveStateSubject.value.saving || this.versionDialogSubject.value.phase === 'loading') {
      return;
    }
    this.versionDialogSubject.next({
      phase: 'confirmation',
      source: { specificationId: detail.specificationId, specificationVersion: detail.specificationVersion },
      created: null,
      errorMessage: null
    });
  }

  closeVersionDialog(): void {
    if (this.versionDialogSubject.value.phase !== 'loading') {
      this.versionDialogSubject.next({ phase: 'closed', source: null, created: null, errorMessage: null });
    }
  }

  canLeave(): boolean {
    if (this.saveStateSubject.value.saving || this.versionDialogSubject.value.phase === 'loading') {
      this.toastService.showWarn('Please wait for the specification operation to finish before leaving this page.');
      return false;
    }
    return true;
  }

  createVersion(): void {
    const state = this.versionDialogSubject.value;
    if (state.phase !== 'confirmation' || !state.source || this.saveStateSubject.value.saving) {
      return;
    }
    const source = state.source;
    this.versionDialogSubject.next({ ...state, phase: 'loading' });
    this.specificationApiService.createSpecificationVersion(source.specificationId, source.specificationVersion).pipe(
      timeout(30_000),
      map((response) => mapSpecificationVersionResponse(response, source)),
      catchError((error: unknown) => {
        const failure = getSpecificationWriteError(
          error,
          'Unable to create a new specification version.',
          'A new version may already have been created. Check the specification versions in Nexus before trying again.'
        );
        this.versionDialogSubject.next({ ...state, phase: 'error', errorMessage: failure.message });
        return EMPTY;
      }),
      takeUntil(merge(this.destroy$, this.mutationReset$))
    ).subscribe((created) => {
      this.versionDialogSubject.next({ ...state, phase: 'success', created });
    });
  }

  save(value: SpecificationEditableValue): void {
    const detail = this.detailSubject.value;
    if (this.saveStateSubject.value.saving || this.versionDialogSubject.value.phase === 'loading') {
      return;
    }
    if (!detail || detail.specVersionStatus?.value !== 'P') {
      this.toastService.showError('Only Provisional specifications can be edited.');
      return;
    }
    const patch = buildSpecificationPatch(detail, value);
    if (!Object.keys(patch).length) {
      this.toastService.showInfo('There are no changes to save. Local-only fields are not sent to Nexus.');
      return;
    }
    const source = { specificationId: detail.specificationId, specificationVersion: detail.specificationVersion };
    this.saveStateSubject.next({ saving: true, errorMessage: null, fieldErrors: {} });
    this.specificationApiService.updateSpecification(source.specificationId, source.specificationVersion, patch).pipe(
      timeout(30_000),
      map((response) => mapSpecificationEditResponse(response, source, patch)),
      catchError((error: unknown) => {
        const failure = getSpecificationWriteError(
          error,
          'Unable to save specification changes.',
          'Changes may already have been saved. Verify the specification in Nexus before trying again.'
        );
        this.saveStateSubject.next({ saving: false, errorMessage: failure.message, fieldErrors: failure.fieldErrors });
        this.toastService.showError(failure.message);
        return EMPTY;
      }),
      finalize(() => {
        this.saveStateSubject.next({ ...this.saveStateSubject.value, saving: false });
      }),
      takeUntil(merge(this.destroy$, this.mutationReset$))
    ).subscribe(() => {
      this.saveStateSubject.next({ saving: false, errorMessage: null, fieldErrors: {} });
      this.toastService.showSuccess('Specification changes have been saved.');
      this.savedSubject.next();
      this.requestSubject.next({ ...source, refreshAfterSave: true });
    });
  }

  openDepartments(): void {
    this.departmentRequestSubject.next(null);
    this.queuedDepartmentOffset = null;
    this.departmentSearch = '';
    this.departmentSearchFailed = false;
    this.departmentSearchLoadingSubject.next(false);
    this.departmentBuffer = [];
    this.departmentTotal = null;
    this.loadedDepartmentOffsets.clear();
    this.departmentReadySubject.next(false);
    this.publishDepartments();
    this.loadDepartments(0);
  }

  closeDepartments(): void {
    this.departmentRequestSubject.next(null);
    this.departmentSearchLoadingSubject.next(false);
    this.queuedDepartmentOffset = null;
    this.departmentSearchFailed = false;
    this.departmentBuffer = [];
    this.departmentTotal = null;
    this.loadedDepartmentOffsets.clear();
    this.departmentReadySubject.next(false);
    this.publishDepartments();
  }

  searchDepartments(search: string): void {
    this.departmentRequestSubject.next(null);
    this.queuedDepartmentOffset = null;
    this.departmentSearch = search.trim();
    this.departmentSearchFailed = false;
    this.departmentSearchLoadingSubject.next(true);
    this.departmentTotal = null;
    this.loadedDepartmentOffsets.clear();
  }

  loadDepartments(offset: number): void {
    if (!Number.isInteger(offset) || offset < 0) {
      return;
    }
    offset = Math.floor(offset / SpecificationDetailFacade.DEPARTMENT_PAGE_SIZE)
      * SpecificationDetailFacade.DEPARTMENT_PAGE_SIZE;
    if ((this.departmentSearchLoadingSubject.value || this.departmentSearchFailed) && offset !== 0) {
      return;
    }
    if (this.loadedDepartmentOffsets.has(offset) ||
      (this.departmentTotal !== null && offset >= this.departmentTotal)) {
      return;
    }
    if (this.pendingDepartmentRequest) {
      if (this.pendingDepartmentRequest.offset !== offset) {
        this.queuedDepartmentOffset = offset;
      }
      return;
    }
    this.departmentRequestSubject.next({ search: this.departmentSearch, offset });
  }

  load(specificationId: string | null | undefined, specificationVersion: string | null | undefined): void {
    const normalizedSpecificationId = specificationId?.trim();
    const normalizedSpecificationVersion = specificationVersion?.trim();

    this.mutationReset$.next();
    this.versionDialogSubject.next({ phase: 'closed', source: null, created: null, errorMessage: null });
    this.saveStateSubject.next({ saving: false, errorMessage: null, fieldErrors: {} });
    this.detailSubject.next(null);
    this.closeEditOptions();
    this.closeDepartments();
    if (!normalizedSpecificationId || !normalizedSpecificationVersion) {
      this.requestSubject.next(null);
      return;
    }

    this.requestSubject.next({
      specificationId: normalizedSpecificationId,
      specificationVersion: normalizedSpecificationVersion
    });
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  private bindRequestPipeline(): void {
    this.requestSubject
      .pipe(
        map((request) => ({ request, requestId: ++this.activeRequestId })),
        tap(({ request }) => this.loadingSubject.next(request !== null)),
        switchMap(({ request, requestId }) => {
          if (request === null) {
            return EMPTY;
          }

          return this.specificationApiService
            .getSpecification(request.specificationId, request.specificationVersion)
            .pipe(
              timeout(30_000),
              map((response) => {
                const detail = mapSpecificationDetailResponseToDetail(response);
                if (
                  detail === null ||
                  detail.specificationId !== request.specificationId ||
                  detail.specificationVersion !== request.specificationVersion
                ) {
                  throw new Error('Invalid specification details response.');
                }
                return detail;
              }),
              catchError((error: unknown) => {
                if (request.refreshAfterSave) {
                  this.detailSubject.next(null);
                  this.toastService.showError(
                    `Changes were saved, but details could not be refreshed. ${this.getErrorMessage(error)}`
                  );
                } else {
                  this.detailSubject.next(null);
                  this.toastService.showError(this.getErrorMessage(error));
                }
                return EMPTY;
              }),
              finalize(() => {
                if (requestId === this.activeRequestId) {
                  this.loadingSubject.next(false);
                }
              })
            );
        }),
        takeUntil(this.destroy$)
      )
      .subscribe((detail) => this.detailSubject.next(detail));
  }

  private bindEditOptionsPipeline(): void {
    this.editOptionsRequestSubject.pipe(
      map((load) => ({ load, requestId: ++this.activeEditOptionsRequestId })),
      tap(({ load }) => {
        this.editOptionsSubject.next(null);
        this.editOptionsLoadingSubject.next(load);
      }),
      switchMap(({ load, requestId }) => {
        if (!load) {
          return EMPTY;
        }
        return this.specificationApiService.getSpecificationEditOptions().pipe(
          timeout(30_000),
          map(mapSpecificationEditOptions),
          catchError((error: unknown) => {
            this.toastService.showError(this.getEditOptionsErrorMessage(error));
            return EMPTY;
          }),
          finalize(() => {
            if (requestId === this.activeEditOptionsRequestId) {
              this.editOptionsLoadingSubject.next(false);
            }
          })
        );
      }),
      takeUntil(this.destroy$)
    ).subscribe((options) => this.editOptionsSubject.next(options));
  }

  private bindDepartmentPipeline(): void {
    this.departmentRequestSubject.pipe(
      tap((request) => {
        this.pendingDepartmentRequest = request;
        this.departmentLoadingSubject.next(request !== null);
      }),
      switchMap((request) => {
        if (!request) {
          return EMPTY;
        }
        return this.specificationApiService
          .getSecurityDepartments(request.search, request.offset, SpecificationDetailFacade.DEPARTMENT_PAGE_SIZE)
          .pipe(
            timeout(30_000),
            map((response) => this.mapDepartmentPage(response, request.offset)),
            catchError((error: unknown) => {
              if (request.offset === 0 && this.departmentSearchLoadingSubject.value) {
                this.departmentSearchFailed = true;
              }
              this.toastService.showError(this.getDepartmentErrorMessage(error));
              return EMPTY;
            }),
            finalize(() => {
              if (this.pendingDepartmentRequest === request) {
                this.pendingDepartmentRequest = null;
                this.departmentLoadingSubject.next(false);
                if (request.offset === 0) {
                  this.departmentSearchLoadingSubject.next(false);
                }
                if (this.queuedDepartmentOffset !== null) {
                  const offset = this.queuedDepartmentOffset;
                  this.queuedDepartmentOffset = null;
                  this.loadDepartments(offset);
                }
              }
            })
          );
      }),
      takeUntil(this.destroy$)
    ).subscribe(({ options, offset, total }) => {
      this.departmentTotal = total;
      if (offset === 0) {
        this.departmentSearchFailed = false;
      }
      this.loadedDepartmentOffsets.add(offset);
      if (offset === 0 || this.departmentBuffer.length !== total) {
        this.departmentBuffer = Array<SecurityDepartmentOption | null>(total).fill(null);
      }
      this.departmentBuffer.splice(offset, options.length, ...options);
      this.publishDepartments();
      if (offset === 0) {
        this.departmentReadySubject.next(true);
      }
    });
  }

  private mapDepartmentPage(response: SecurityDepartmentPageDto, offset: number): {
    options: SecurityDepartmentOption[]; offset: number; total: number
  } {
    if (
      !response || !Array.isArray(response.items) ||
      !Number.isInteger(response.total) || response.total < 0 ||
      response.offset !== offset || response.limit !== SpecificationDetailFacade.DEPARTMENT_PAGE_SIZE ||
      response.items.length > response.limit || offset + response.items.length > response.total ||
      (offset < response.total && response.items.length === 0) ||
      response.items.some((item) =>
        !item || typeof item.department_id !== 'string' || !item.department_id.trim() ||
        (item.department_description !== null && typeof item.department_description !== 'string'))
    ) {
      throw new Error('Invalid security departments response.');
    }
    return {
      options: response.items.map((item) => ({
        value: item.department_id,
        label: item.department_id,
        description: item.department_description
      })),
      offset,
      total: response.total
    };
  }

  private publishDepartments(): void {
    this.departmentOptionsSubject.next(
      this.departmentBuffer.map((option) => option ?? UNLOADED_DEPARTMENT_OPTION)
    );
  }

  private getDepartmentErrorMessage(error: unknown): string {
    const backendMessage = this.getErrorMessage(error);
    return backendMessage === 'Unable to retrieve specification details.'
      ? 'Unable to retrieve security departments.'
      : backendMessage;
  }

  private getEditOptionsErrorMessage(error: unknown): string {
    const backendMessage = this.getErrorMessage(error);
    return backendMessage === 'Unable to retrieve specification details.'
      ? 'Unable to retrieve specification edit options.'
      : backendMessage;
  }

  private getErrorMessage(error: unknown): string {
    if (
      typeof error === 'object' &&
      error !== null &&
      'error' in error &&
      typeof error.error === 'object' &&
      error.error !== null &&
      'detail' in error.error &&
      typeof error.error.detail === 'string' &&
      error.error.detail.trim()
    ) {
      return error.error.detail.trim();
    }

    return 'Unable to retrieve specification details.';
  }

}
