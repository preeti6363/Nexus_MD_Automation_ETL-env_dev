import {Component, Input} from '@angular/core';
import {CommonModule} from '@angular/common';
import {TableModule} from 'primeng/table';
import {BatchHistoryItem, ObjectsCreated} from '../../dataset-dtos';
import {Button} from 'primeng/button';
import {Ripple} from "primeng/ripple";
import {ChipModule} from "primeng/chip";
import {InputTextModule} from "primeng/inputtext";
import {ObjectsLikePipe} from "../objects-like.pipe";
import {BadgeModule} from "primeng/badge";
import {RunStatusSeverityPipe} from "../run-status-severity.pipe";
import {SkeletonModule} from "primeng/skeleton";
import {TooltipModule} from "primeng/tooltip";
import {OverlayPanelModule} from "primeng/overlaypanel";
import {SampleWithBatch} from "../recent-runs/recent-runs.component";
import {DatasetService} from "../../dataset.service";
import {ToastService} from "../../../shared/toast/toast.service";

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

  @Input({required: true})
  runs: BatchHistoryItem[] = [];

  @Input({required: true})
  totalRecords: number = 0;

  @Input()
  rows: number = 10;

  @Input()
  loading: boolean = false;

  expandedRows: { [key: number]: boolean } = {};

  constructor(private datasetService: DatasetService,
              private toastService: ToastService) {
  }

  get tableValue(): any[] {
    if (this.loading) {
      return Array.from({ length: this.rows }, () => ({}));
    }
    return this.runs;
  }

  getAllSamplesWithBatch(objectsCreated: ObjectsCreated[]): SampleWithBatch[] {
    if (!objectsCreated) return [];
    return objectsCreated.reduce<SampleWithBatch[]>((acc, obj) => {
      const samplesWithBatch = obj.samples.map(sample => ({
        sample,
        batch_id: obj.batch_id
      }));
      return acc.concat(samplesWithBatch);
    }, []);
  }

  getAllBatches(objectsCreated: ObjectsCreated[]): string[] {
    if (!objectsCreated) return [];
    return objectsCreated.map(obj => obj.batch_id);
  }

  getTotalSamplesCount(objectsCreated: ObjectsCreated[]): number {
    if (!objectsCreated) return 0;
    return objectsCreated.reduce((acc, obj) => acc + obj.samples.length, 0);
  }

  onBatchChipClick(run: any, batchId: string): void {
    if (run._selectedBatch === batchId) {
      run._selectedBatch = null;
    } else {
      run._selectedBatch = batchId;
    }
  }

  isBatchSelected(run: any, batchId: string): boolean {
    return run._selectedBatch === batchId;
  }

  downloadRun(run: BatchHistoryItem): void {
    this.datasetService.downloadBatchHistory(run.id).subscribe({
      next: (blob: Blob) => {
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `create-batches-and-samples-recent-run-${run.id}.csv`;
        link.click();
        window.URL.revokeObjectURL(url);
      },
      error: () => {
        this.toastService.showError('Failed to download file');
      }
    });
  }
}
