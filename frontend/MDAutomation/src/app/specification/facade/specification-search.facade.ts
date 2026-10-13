import { Injectable, OnDestroy } from '@angular/core';
import { PaginatorState } from 'primeng/paginator';
import { BehaviorSubject, EMPTY, Subject } from 'rxjs';
import { catchError, finalize, map, switchMap, takeUntil, tap, timeout } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { SpecificationApiService } from '../api/specification-api.service';
import { SpecificationSearchQueryParams } from '../models/specification.dto';
import { mapSpecificationSearchResponseToPageResult } from '../models/specification.mapper';
import { SpecificationSearchPageResult } from '../models/specification.model';

@Injectable()
export class SpecificationSearchFacade implements OnDestroy {
  private static readonly DEFAULT_PAGE = 1;
  static readonly DEFAULT_ROWS = 50;

  private readonly destroy$ = new Subject<void>();
  private readonly resultsSubject = new BehaviorSubject<SpecificationSearchPageResult | null>(null);
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly firstSubject = new BehaviorSubject<number>(0);
  private readonly rowsSubject = new BehaviorSubject<number>(SpecificationSearchFacade.DEFAULT_ROWS);
  private readonly requestSubject = new Subject<void>();

  /** Normalized filters from the last successful search submission, retained across page/size navigation. */
  private activeQuery: SpecificationSearchQueryParams = {};
  /** Identifies the most recently dispatched request so a superseded (cancelled) request cannot flip loading back off. */
  private activeRequestId = 0;

  readonly results$ = this.resultsSubject.asObservable();
  readonly loading$ = this.loadingSubject.asObservable();
  readonly first$ = this.firstSubject.asObservable();
  readonly rows$ = this.rowsSubject.asObservable();

  constructor(
    private readonly specificationApiService: SpecificationApiService,
    private readonly toastService: ToastService
  ) {
    this.bindRequestPipeline();
  }

  /** A new search: normalizes filters, resets to page 1, and preserves the current page size. */
  search(queryParams: SpecificationSearchQueryParams): void {
    this.activeQuery = this.normalizeQuery(queryParams);
    this.firstSubject.next(0);
    this.resultsSubject.next(null);
    this.requestSubject.next();
  }

  /** Paginator page or page-size change: retains the active filters. A page-size change resets to page 1. */
  onPageChange(event: PaginatorState): void {
    const requestedRows = this.isPositiveInteger(event.rows) ? event.rows! : this.rowsSubject.value;
    const sizeChanged = requestedRows !== this.rowsSubject.value;

    this.rowsSubject.next(requestedRows);
    this.firstSubject.next(sizeChanged ? 0 : (event.first ?? 0));
    this.resultsSubject.next(null);
    this.requestSubject.next();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  private bindRequestPipeline(): void {
    this.requestSubject
      .pipe(
        map(() => ++this.activeRequestId),
        tap(() => this.loadingSubject.next(true)),
        switchMap((requestId) => {
          const rows = this.rowsSubject.value;
          const page = Math.floor(this.firstSubject.value / rows) + SpecificationSearchFacade.DEFAULT_PAGE;

          return this.specificationApiService.searchSpecifications(this.activeQuery, page, rows).pipe(
            timeout(30_000),
            map(mapSpecificationSearchResponseToPageResult),
            catchError((error: unknown) => {
              this.resultsSubject.next(null);
              this.toastService.showError(this.getErrorMessage(error));
              return EMPTY;
            }),
            finalize(() => {
              // A cancelled (switched-away-from) request is unsubscribed here too; only the
              // still-active request may clear the loading flag, so latest-request-wins holds.
              if (requestId === this.activeRequestId) {
                this.loadingSubject.next(false);
              }
            })
          );
        }),
        takeUntil(this.destroy$)
      )
      .subscribe((result) => this.resultsSubject.next(result));
  }

  private normalizeQuery(queryParams: SpecificationSearchQueryParams): SpecificationSearchQueryParams {
    const specId = queryParams.spec_id?.trim();
    const specVersion = queryParams.spec_version?.trim();
    const referenceKey = queryParams.reference_key?.trim();

    return {
      ...(specId ? { spec_id: specId } : {}),
      ...(specVersion ? { spec_version: specVersion } : {}),
      ...(referenceKey ? { reference_key: referenceKey } : {})
    };
  }

  private isPositiveInteger(value: number | undefined): value is number {
    return typeof value === 'number' && Number.isInteger(value) && value > 0;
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

    return 'Unable to search specifications.';
  }
}
