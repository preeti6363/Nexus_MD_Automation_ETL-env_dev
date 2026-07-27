import { CdkDragDrop, DragDropModule } from '@angular/cdk/drag-drop';
import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { ButtonModule } from 'primeng/button';

import { ColumnManagerColumn } from '../../models/column-manager.models';

export interface ColumnManagerDropEvent {
  readonly previousIndex: number;
  readonly currentIndex: number;
}

export interface ColumnManagerListItemAction {
  readonly index: number;
}

type ColumnManagerVisibilitySeverity = 'primary' | 'secondary';

@Component({
  selector: 'app-column-manager-list',
  standalone: true,
  imports: [CommonModule, DragDropModule, ButtonModule],
  templateUrl: './column-manager-list.component.html',
  styleUrls: ['./column-manager-list.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {
    class: 'column-manager-list-host'
  }
})
export class ColumnManagerListComponent {
  @Input({ required: true }) listId = '';
  @Input({ required: true }) listTitle = '';
  @Input() columns: readonly ColumnManagerColumn[] = [];
  @Input() disabled = false;
  @Input() emptyStateLabel = 'No columns available.';

  @Output() readonly dropRequested = new EventEmitter<ColumnManagerDropEvent>();
  @Output() readonly visibilityToggleRequested = new EventEmitter<ColumnManagerListItemAction>();

  readonly trackByColumnName = (_index: number, column: ColumnManagerColumn): string => column.name;

  onDrop(event: CdkDragDrop<readonly ColumnManagerColumn[]>): void {
    this.dropRequested.emit({
      previousIndex: event.previousIndex,
      currentIndex: event.currentIndex
    });
  }

  onToggleVisibility(index: number): void {
    this.visibilityToggleRequested.emit({
      index
    });
  }

  get headingId(): string {
    return `${this.listId}-heading`;
  }

  get listAriaLabel(): string {
    return this.listTitle;
  }

  isDragDisabled(): boolean {
    return this.disabled;
  }

  getVisibilityToggleIcon(column: ColumnManagerColumn): string {
    return column.hidden ? 'pi pi-eye-slash' : 'pi pi-eye';
  }

  getVisibilityToggleLabel(column: ColumnManagerColumn): string {
    return column.hidden ? 'Show column' : 'Hide column';
  }

  getVisibilityToggleAriaLabel(column: ColumnManagerColumn): string {
    return `${this.getVisibilityToggleLabel(column)} ${column.label}`;
  }

  getVisibilityToggleSeverity(column: ColumnManagerColumn): ColumnManagerVisibilitySeverity {
    return column.hidden ? 'secondary' : 'primary';
  }

  isVisibilityToggleDisabled(column: ColumnManagerColumn): boolean {
    return this.disabled
      || (column.hidden !== true && column.canHide === false);
  }
}
