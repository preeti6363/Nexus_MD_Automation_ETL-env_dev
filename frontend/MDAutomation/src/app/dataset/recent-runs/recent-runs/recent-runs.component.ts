import {Component, OnDestroy, OnInit} from '@angular/core';
import {CommonModule} from '@angular/common';
import {Subject} from 'rxjs';
import {takeUntil} from 'rxjs/operators';
import {DatasetService} from '../../dataset.service';
import {BatchHistoryItem} from '../../dataset-dtos';
import {RecentRunsTableComponent} from '../recent-runs-table/recent-runs-table.component';
import {RecentRunsFilterComponent} from '../recent-runs-filter/recent-runs-filter.component';
import {PaginatorModule, PaginatorState} from 'primeng/paginator';
import {DatasetContainerComponent} from "../../dataset-container/dataset-container.component";
import {ToastService} from "../../../shared/toast/toast.service";

export interface SampleWithBatch {
  sample: string;
  batch_id: string;
}

@Component({
  selector: 'app-recent-runs',
  standalone: true,
  imports: [
    CommonModule,
    RecentRunsTableComponent,
    RecentRunsFilterComponent,
    PaginatorModule,
    DatasetContainerComponent
  ],
  templateUrl: './recent-runs.component.html',
  styleUrls: ['./recent-runs.component.scss']
})
export class RecentRunsComponent implements OnInit, OnDestroy {

  runs: BatchHistoryItem[] = [];
  totalRecords: number = 0;
  loading: boolean = false;
  rows: number = 15;
  first: number = 0;

  private readonly destroy$ = new Subject<void>();

  constructor(private datasetService: DatasetService,
              private toastService: ToastService) {
  }

  ngOnInit(): void {
    this.loadRuns();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  loadRuns(): void {
    this.loading = true;
    const page = Math.floor(this.first / this.rows) + 1;

    this.datasetService.fetchBatchHistory(page, this.rows)
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (response) => {
          this.runs = response.results;
          this.totalRecords = response.count;
          this.loading = false;
        },
        error: (errorResponse) => {
          this.toastService.showError('Unexpected error: ' + errorResponse?.message ?? 'Unknown error');
          this.loading = false;
        }
      });
  }

  onPageChange(event: PaginatorState): void {
    this.first = event.first ?? 0;
    this.rows = event.rows ?? 15;
    this.loadRuns();
  }


}
