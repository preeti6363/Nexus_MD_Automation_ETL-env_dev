import {Component, Input} from '@angular/core';
import {CommonModule} from '@angular/common';
import {TableModule} from 'primeng/table';
import {BatchHistoryItem} from '../../dataset-dtos';
import {Button} from 'primeng/button';
import {Ripple} from "primeng/ripple";
import {ChipModule} from "primeng/chip";
import {InputTextModule} from "primeng/inputtext";
import {ObjectsLikePipe} from "../objects-like.pipe";
import {BadgeModule} from "primeng/badge";
import {RunStatusSeverityPipe} from "../run-status-severity.pipe";
import {SkeletonModule} from "primeng/skeleton";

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
    SkeletonModule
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

  get tableValue(): any[] {
    if (this.loading) {
      return Array.from({ length: this.rows }, () => ({}));
    }
    return this.runs;
  }
}
