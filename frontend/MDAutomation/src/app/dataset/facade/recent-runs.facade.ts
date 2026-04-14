import { Injectable } from '@angular/core';
import { PaginatorState } from 'primeng/paginator';
import { BehaviorSubject, EMPTY, Observable, Subject } from 'rxjs';
import { catchError, finalize, map, switchMap, takeUntil, tap } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { DatasetApiService } from '../api/dataset-api.service';
import { mapBatchHistoryResponseToVm } from '../models/recent-runs.mapper';
import { RecentRunRowVm } from '../models/dataset.vm';

@Injectable()
export class RecentRunsFacade {
  private readonly runsSubject = new BehaviorSubject<RecentRunRowVm[]>([]);
  private readonly totalRecordsSubject = new BehaviorSubject<number>(0);
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly rowsSubject = new BehaviorSubject<number>(15);
  private readonly firstSubject = new BehaviorSubject<number>(0);
  private readonly reloadSubject = new Subject<void>();
  private activeRequestId = 0;

  readonly runs$ = this.runsSubject.asObservable();
  readonly totalRecords$ = this.totalRecordsSubject.asObservable();
  readonly loading$ = this.loadingSubject.asObservable();
  readonly rows$ = this.rowsSubject.asObservable();
  readonly first$ = this.firstSubject.asObservable();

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
    this.rowsSubject.next(event.rows ?? 15);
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

  private bindLoadPipeline(destroy$: Observable<void>): void {
    this.reloadSubject
      .pipe(
        tap(() => this.loadingSubject.next(true)),
        switchMap(() => {
          const page = Math.floor(this.firstSubject.value / this.rowsSubject.value) + 1;
          const pageSize = this.rowsSubject.value;
          const requestId = ++this.activeRequestId;

          return this.datasetApiService.fetchBatchHistory(page, pageSize).pipe(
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
}

