import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { Button } from 'primeng/button';
import { BadgeModule } from 'primeng/badge';
import { ChipModule } from 'primeng/chip';
import { InputTextModule } from 'primeng/inputtext';
import { OverlayPanelModule } from 'primeng/overlaypanel';
import { Ripple } from 'primeng/ripple';
import { SkeletonModule } from 'primeng/skeleton';
import { TableModule } from 'primeng/table';
import { TooltipModule } from 'primeng/tooltip';

import { RecentRunRowVm } from '../../../models/dataset.vm';
import { ObjectsLikePipe } from '../pipes/objects-like.pipe';
import { RunStatusSeverityPipe } from '../pipes/run-status-severity.pipe';

@Component({
  selector: 'app-recent-runs-table',
  standalone: true,
  imports: [
    CommonModule,
    TableModule,
    Button,
    Ripple,
    ChipModule,
    InputTextModule,
    ObjectsLikePipe,
    BadgeModule,
    RunStatusSeverityPipe,
    SkeletonModule,
    TooltipModule,
    OverlayPanelModule
  ],
  templateUrl: './recent-runs-table.component.html',
  styleUrls: ['./recent-runs-table.component.scss']
})
export class RecentRunsTableComponent {
  readonly downloadDisabledTooltip = 'Run failed. Expand the row to see more details.';

  @Input({ required: true })
  runs: RecentRunRowVm[] = [];

  @Input({ required: true })
  totalRecords = 0;

  @Input()
  rows = 30;

  @Input()
  loading = false;

  @Output() downloadRequested = new EventEmitter<number>();

  private readonly selectedBatchByRunId = new Map<number, string | null>();
  private readonly objectsFilterByRunId = new Map<number, string>();

  expandedRows: { [key: number]: boolean } = {};

  get tableValue(): Array<RecentRunRowVm | Record<string, never>> {
    if (this.loading) {
      return Array.from({ length: this.rows }, () => ({}));
    }
    return this.runs;
  }

  onBatchChipClick(run: RecentRunRowVm, batchId: string): void {
    const selectedBatch = this.selectedBatchByRunId.get(run.id) ?? null;
    this.selectedBatchByRunId.set(run.id, selectedBatch === batchId ? null : batchId);
  }

  isBatchSelected(run: RecentRunRowVm, batchId: string): boolean {
    return (this.selectedBatchByRunId.get(run.id) ?? null) === batchId;
  }

  getSelectedBatch(run: RecentRunRowVm): string | null {
    return this.selectedBatchByRunId.get(run.id) ?? null;
  }

  getObjectsFilter(run: RecentRunRowVm): string {
    return this.objectsFilterByRunId.get(run.id) ?? '';
  }

  setObjectsFilter(run: RecentRunRowVm, value: string): void {
    this.objectsFilterByRunId.set(run.id, value.trim());
  }

  onObjectsFilterInput(run: RecentRunRowVm, event: Event): void {
    const input = event.target as HTMLInputElement | null;
    this.setObjectsFilter(run, input?.value ?? '');
  }

  isDownloadDisabled(run: RecentRunRowVm): boolean {
    return (run.status ?? '').toLowerCase() === 'error';
  }

  downloadRun(run: RecentRunRowVm): void {
    if (this.isDownloadDisabled(run)) {
      return;
    }
    this.downloadRequested.emit(run.id);
  }
}
