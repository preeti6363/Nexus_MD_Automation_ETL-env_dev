import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, OnDestroy, OnInit } from '@angular/core';
import { PaginatorModule, PaginatorState } from 'primeng/paginator';
import { Subject } from 'rxjs';

import { RecentRunsFacade } from '../../../facade/recent-runs.facade';
import { DatasetContainerComponent } from '../../layout/dataset-container/dataset-container.component';
import { RecentRunsFilterComponent } from '../recent-runs-filter/recent-runs-filter.component';
import { RecentRunsTableComponent } from '../recent-runs-table/recent-runs-table.component';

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
  providers: [RecentRunsFacade],
  templateUrl: './recent-runs.component.html',
  styleUrls: ['./recent-runs.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class RecentRunsComponent implements OnInit, OnDestroy {
  private readonly destroy$ = new Subject<void>();

  readonly runs$ = this.recentRunsFacade.runs$;
  readonly totalRecords$ = this.recentRunsFacade.totalRecords$;
  readonly loading$ = this.recentRunsFacade.loading$;
  readonly rows$ = this.recentRunsFacade.rows$;
  readonly first$ = this.recentRunsFacade.first$;
  readonly titleFilter$ = this.recentRunsFacade.titleFilter$;
  readonly dateScope$ = this.recentRunsFacade.dateScope$;

  constructor(private readonly recentRunsFacade: RecentRunsFacade) {}

  ngOnInit(): void {
    this.recentRunsFacade.init(this.destroy$);
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  onPageChange(event: PaginatorState): void {
    this.recentRunsFacade.onPageChange(event);
  }

  onDownloadRequested(runId: number): void {
    this.recentRunsFacade.downloadRun(runId);
  }

  onTitleFilterChange(title: string): void {
    this.recentRunsFacade.onTitleFilterChange(title);
  }

  onDateScopeChange(scope: 'recent' | 'all'): void {
    this.recentRunsFacade.onDateScopeChange(scope);
  }

  onRefreshRequested(): void {
    this.recentRunsFacade.refresh();
  }
}
