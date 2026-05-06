import { Injectable } from '@angular/core';
import { PaginatorState } from 'primeng/paginator';
import { BehaviorSubject, EMPTY, merge, Observable, Subject } from 'rxjs';
import { catchError, debounceTime, distinctUntilChanged, finalize, map, switchMap, takeUntil, tap } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { BatchHistoryQueryParams } from '../models/dataset.dto';
import { mapBatchHistoryResponseToVm } from '../models/recent-runs.mapper';
import { RecentRunRowVm } from '../models/dataset.vm';

type RunsDateScope = 'recent' | 'all';

@Injectable()
export class RecentRunsFacade {
  private readonly runsSubject = new BehaviorSubject<RecentRunRowVm[]>([]);
  private readonly totalRecordsSubject = new BehaviorSubject<number>(0);
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly rowsSubject = new BehaviorSubject<number>(30);
  private readonly firstSubject = new BehaviorSubject<number>(0);
  private readonly titleFilterSubject = new BehaviorSubject<string>('');
  private readonly dateScopeSubject = new BehaviorSubject<RunsDateScope>('recent');
  private readonly titleFilterInputSubject = new Subject<string>();
  private readonly dateScopeInputSubject = new Subject<RunsDateScope>();
  private readonly reloadSubject = new Subject<void>();
  private activeRequestId = 0;

  readonly runs$ = this.runsSubject.asObservable();
  readonly totalRecords$ = this.totalRecordsSubject.asObservable();
  readonly loading$ = this.loadingSubject.asObservable();
  readonly rows$ = this.rowsSubject.asObservable();
  readonly first$ = this.firstSubject.asObservable();
  readonly titleFilter$ = this.titleFilterSubject.asObservable();
  readonly dateScope$ = this.dateScopeSubject.asObservable();

  constructor(
    private readonly datasetApiService: DatasetApiService,
    private readonly toastService: ToastService
  ) {}

  init(destroy$: Observable<void>): void {
    this.bindLoadPipeline(destroy$);
    this.reloadSubject.next();
  }

  onPageChange(event: PaginatorState): void {
    this.firstSubject.next(event.first ?? 0);
    this.rowsSubject.next(event.rows ?? 30);
    this.reloadSubject.next();
  }

  downloadRun(runId: number): void {
    this.datasetApiService.downloadBatchHistory(runId).subscribe({
      next: (blob: Blob) => {
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `create-batches-and-samples-recent-run-${runId}.csv`;
        link.click();
        window.URL.revokeObjectURL(url);
      },
      error: () => {
        this.toastService.showError('Failed to download file');
      }
    });
  }

  onTitleFilterChange(title: string): void {
    this.titleFilterInputSubject.next(title ?? '');
  }

  onDateScopeChange(scope: RunsDateScope): void {
    this.dateScopeInputSubject.next(scope ?? 'recent');
  }

  refresh(): void {
    this.reloadSubject.next();
  }

  private bindLoadPipeline(destroy$: Observable<void>): void {
    const titleFilterChange$ = this.titleFilterInputSubject.pipe(
      debounceTime(400),
      map((title) => title.trim()),
      distinctUntilChanged(),
      tap((title) => {
        this.titleFilterSubject.next(title);
        this.firstSubject.next(0);
      })
    );

    const dateScopeChange$ = this.dateScopeInputSubject.pipe(
      distinctUntilChanged(),
      tap((scope) => {
        this.dateScopeSubject.next(scope);
        this.firstSubject.next(0);
      })
    );

    merge(this.reloadSubject, titleFilterChange$, dateScopeChange$)
      .pipe(
        tap(() => this.loadingSubject.next(true)),
        switchMap(() => {
          const page = Math.floor(this.firstSubject.value / this.rowsSubject.value) + 1;
          const pageSize = this.rowsSubject.value;
          const queryParams: BatchHistoryQueryParams = {
            title: this.titleFilterSubject.value
          };

          if (this.dateScopeSubject.value === 'recent') {
            queryParams.date_from = this.getDateFromDaysAgo(90);
          }

          const requestId = ++this.activeRequestId;

          return this.datasetApiService.fetchBatchHistory(page, pageSize, queryParams).pipe(
            map(mapBatchHistoryResponseToVm),
            catchError((errorResponse) => {
              this.toastService.showError('Unexpected error: ' + (errorResponse?.message ?? 'Unknown error'));
              return EMPTY;
            }),
            finalize(() => {
              if (requestId === this.activeRequestId) {
                this.loadingSubject.next(false);
              }
            })
          );
        }),
        takeUntil(destroy$)
      )
      .subscribe((response) => {
        this.runsSubject.next(response.rows);
        this.totalRecordsSubject.next(response.totalRecords);
      });
  }

  private getDateFromDaysAgo(days: number): string {
    const date = new Date();
    date.setUTCDate(date.getUTCDate() - days);

    const year = date.getUTCFullYear();
    const month = String(date.getUTCMonth() + 1).padStart(2, '0');
    const day = String(date.getUTCDate()).padStart(2, '0');

    return `${year}-${month}-${day}`;
  }
}

