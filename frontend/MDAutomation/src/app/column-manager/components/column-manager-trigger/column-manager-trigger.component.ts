import { DOCUMENT } from '@angular/common';
import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  ElementRef,
  EventEmitter,
  Input,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  ViewChild,
  inject
} from '@angular/core';
import { ButtonModule } from 'primeng/button';
import { Subscription } from 'rxjs';

import { ColumnManagerApiService } from '../../api/column-manager-api.service';
import { ColumnManagerDialogComponent } from '../column-manager-dialog/column-manager-dialog.component';
import { ColumnManagerColumn, ColumnManagerSaveResult } from '../../models/column-manager.models';

@Component({
  selector: 'app-column-manager-trigger',
  standalone: true,
  imports: [ButtonModule, ColumnManagerDialogComponent],
  templateUrl: './column-manager-trigger.component.html',
  styleUrls: ['./column-manager-trigger.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ColumnManagerTriggerComponent implements OnChanges, OnDestroy {
  private readonly document = inject(DOCUMENT);
  private readonly changeDetectorRef = inject(ChangeDetectorRef);
  private readonly columnManagerApiService = inject(ColumnManagerApiService);
  private lastFocusedElement: HTMLElement | null = null;
  private loadColumnsSubscription?: Subscription;

  visible = false;
  effectiveColumns: readonly ColumnManagerColumn[] = [];

  @ViewChild('triggerButton', { read: ElementRef })
  private triggerButtonRef?: ElementRef<HTMLButtonElement>;

  @Input({ required: true }) tableId = '';
  @Input() tableLabel: string | undefined;
  @Input() columns: readonly ColumnManagerColumn[] = [];
  @Input() dialogMaxHeight = 'calc(100vh - 2rem)';
  @Input() buttonLabel = 'Manage columns';
  @Input() buttonIcon = 'pi pi-table';
  @Input() disabled = false;

  @Output() readonly configSaved = new EventEmitter<ColumnManagerSaveResult>();
  @Output() readonly dialogClosed = new EventEmitter<void>();

  get hiddenColumnsCount(): number {
    return this.effectiveColumns.filter(column => column.hidden).length;
  }

  get hiddenColumnsText(): string {
    return `(${this.hiddenColumnsCount} hidden columns)`;
  }

  get buttonAccessibleLabel(): string {
    return `${this.buttonLabel}, ${this.hiddenColumnsText}`;
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes.tableId || changes.columns) {
      this.refreshEffectiveColumns();
    }
  }

  ngOnDestroy(): void {
    this.loadColumnsSubscription?.unsubscribe();
  }

  openDialog(): void {
    this.lastFocusedElement = this.resolveFocusRestoreTarget();
    this.visible = true;
  }

  onDialogVisibleChange(nextVisible: boolean): void {
    const wasVisible = this.visible;
    this.visible = nextVisible;

    if (wasVisible && !nextVisible) {
      this.dialogClosed.emit();
      this.restoreFocus();
    }
  }

  onDialogSaved(result: ColumnManagerSaveResult): void {
    this.effectiveColumns = result.columns;
    this.configSaved.emit(result);
    this.changeDetectorRef.markForCheck();
  }

  private refreshEffectiveColumns(): void {
    this.loadColumnsSubscription?.unsubscribe();
    this.effectiveColumns = this.columns;

    const normalizedTableId = this.tableId.trim();

    if (!normalizedTableId) {
      this.changeDetectorRef.markForCheck();
      return;
    }

    this.loadColumnsSubscription = this.columnManagerApiService
      .loadColumnConfig(normalizedTableId, this.columns)
      .subscribe(config => {
        this.effectiveColumns = config.columns;
        this.changeDetectorRef.markForCheck();
      });
  }

  private resolveFocusRestoreTarget(): HTMLElement | null {
    const activeElement = this.document.activeElement;

    if (activeElement instanceof HTMLElement) {
      return activeElement;
    }

    return this.triggerButtonRef?.nativeElement || null;
  }

  private restoreFocus(): void {
    const focusTarget = this.lastFocusedElement?.isConnected
      ? this.lastFocusedElement
      : this.triggerButtonRef?.nativeElement;

    if (!focusTarget) {
      return;
    }

    setTimeout(() => {
      focusTarget.focus();
    });
  }
}
