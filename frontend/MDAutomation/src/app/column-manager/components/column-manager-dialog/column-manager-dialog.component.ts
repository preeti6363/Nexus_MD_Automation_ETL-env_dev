import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, EventEmitter, Input, OnChanges, OnDestroy, Output, SimpleChanges, inject } from '@angular/core';
import { ButtonModule } from 'primeng/button';
import { DialogModule } from 'primeng/dialog';
import { ProgressSpinnerModule } from 'primeng/progressspinner';
import { Subject, merge } from 'rxjs';
import { takeUntil, tap } from 'rxjs/operators';

import { ColumnManagerFacade } from '../../facade/column-manager.facade';
import { ColumnManagerColumn, ColumnManagerDialogData, ColumnManagerSaveResult, ColumnManagerVm } from '../../models/column-manager.models';
import {
  ColumnManagerDropEvent,
  ColumnManagerListComponent,
  ColumnManagerListItemAction
} from '../column-manager-list/column-manager-list.component';

@Component({
  selector: 'app-column-manager-dialog',
  standalone: true,
  imports: [CommonModule, DialogModule, ButtonModule, ProgressSpinnerModule, ColumnManagerListComponent],
  templateUrl: './column-manager-dialog.component.html',
  styleUrls: ['./column-manager-dialog.component.scss'],
  providers: [ColumnManagerFacade],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ColumnManagerDialogComponent implements OnChanges, OnDestroy {
  private readonly columnManagerFacade = inject(ColumnManagerFacade);
  private readonly destroySubject = new Subject<void>();
  private readonly closeSubject = new Subject<void>();
  private currentVm: ColumnManagerVm = {
    tableId: '',
    tableLabel: undefined,
    columns: [],
    loading: false,
    saving: false,
    dirty: false,
    errorMessage: null,
    canSave: false
  };

  @Input() visible = false;
  @Input({ required: true }) tableId = '';
  @Input() tableLabel: string | undefined;
  @Input() columns: readonly ColumnManagerColumn[] = [];
  @Input() dialogMaxHeight = 'calc(100vh - 2rem)';

  @Output() readonly visibleChange = new EventEmitter<boolean>();
  @Output() readonly saved = new EventEmitter<ColumnManagerSaveResult>();
  @Output() readonly closed = new EventEmitter<void>();

  readonly vm$ = this.columnManagerFacade.vm$.pipe(
    tap((vm) => {
      this.currentVm = vm;
    })
  );
  readonly columnsListId = 'column-manager-columns-list';
  readonly errorMessageId = 'column-manager-dialog-error-message';

  ngOnChanges(changes: SimpleChanges): void {
    if (!this.visible) {
      return;
    }

    if (changes.visible || changes.tableId || changes.tableLabel || changes.columns) {
      this.columnManagerFacade.init(this.dialogData);
    }
  }

  ngOnDestroy(): void {
    this.closeSubject.next();
    this.closeSubject.complete();
    this.destroySubject.next();
    this.destroySubject.complete();
  }

  onDropRequested(event: ColumnManagerDropEvent): void {
    this.columnManagerFacade.reorder(event.previousIndex, event.currentIndex);
  }


  onVisibilityToggleRequested(event: ColumnManagerListItemAction): void {
    this.columnManagerFacade.toggleVisibility(event.index);
  }

  onSave(): void {
    if (this.isBusy || !this.visible) {
      return;
    }

    this.columnManagerFacade.save()
      .pipe(takeUntil(merge(this.destroySubject, this.closeSubject)))
      .subscribe((result) => {
        this.saved.emit(result);
        this.closeAfterSuccessfulResult();
      });
  }

  onReset(): void {
    if (this.isBusy || !this.visible) {
      return;
    }

    this.columnManagerFacade.reset()
      .pipe(takeUntil(merge(this.destroySubject, this.closeSubject)))
      .subscribe((result) => {
        this.saved.emit(result);
        this.closeAfterSuccessfulResult();
      });
  }

  onCancel(): void {
    if (this.isBusy) {
      return;
    }

    this.close();
  }

  onVisibleChange(nextVisible: boolean): void {
    if (!nextVisible && this.isBusy) {
      this.visible = true;
      this.visibleChange.emit(true);
      return;
    }

    const wasVisible = this.visible;
    this.visible = nextVisible;
    this.visibleChange.emit(nextVisible);

    if (wasVisible && !nextVisible) {
      this.closeSubject.next();
      this.closed.emit();
    }
  }

  onDismissError(): void {
    this.columnManagerFacade.clearError();
  }

  get dialogTitle(): string {
    return this.dialogData.tableLabel || this.dialogData.tableId || 'Manage columns';
  }

  get dialogStyle(): Record<string, string> {
    return {
      width: '36rem',
      maxWidth: '95vw',
      '--column-manager-dialog-max-height': this.dialogMaxHeight
    };
  }

  get isBusy(): boolean {
    return this.currentVm.loading || this.currentVm.saving;
  }

  private get dialogData(): ColumnManagerDialogData {
    return {
      tableId: typeof this.tableId === 'string' ? this.tableId : '',
      tableLabel: typeof this.tableLabel === 'string' ? this.tableLabel.trim() || undefined : undefined,
      columns: Array.isArray(this.columns) ? this.columns : []
    };
  }

  private close(): void {
    this.onVisibleChange(false);
  }

  private closeAfterSuccessfulResult(): void {
    const wasVisible = this.visible;
    this.visible = false;
    this.visibleChange.emit(false);

    if (wasVisible) {
      this.closeSubject.next();
      this.closed.emit();
    }
  }
}
