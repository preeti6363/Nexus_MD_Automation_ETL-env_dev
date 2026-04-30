import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Button } from 'primeng/button';
import { InputTextModule } from 'primeng/inputtext';
import { SelectButtonModule } from 'primeng/selectbutton';

type RunsDateScope = 'recent' | 'all';

@Component({
  selector: 'app-recent-runs-filter',
  standalone: true,
  imports: [
    CommonModule,
    InputTextModule,
    SelectButtonModule,
    FormsModule,
    Button
  ],
  templateUrl: './recent-runs-filter.component.html',
  styleUrls: ['./recent-runs-filter.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class RecentRunsFilterComponent {
  readonly scopeOptions: Array<{ label: string; value: RunsDateScope }> = [
    { label: 'Recent Runs', value: 'recent' },
    { label: 'Show All', value: 'all' }
  ];

  @Input()
  titleFilter = '';

  @Input()
  dateScope: RunsDateScope = 'recent';

  @Output()
  titleFilterChange = new EventEmitter<string>();

  @Output()
  dateScopeChange = new EventEmitter<RunsDateScope>();

  @Output()
  refreshRequested = new EventEmitter<void>();

  onTitleFilterInput(value: string): void {
    this.titleFilterChange.emit(value ?? '');
  }

  clearTitleFilter(inputElement?: HTMLInputElement): void {
    if (inputElement) {
      inputElement.value = '';
    }
    this.titleFilterChange.emit('');
  }

  onDateScopeChange(value: RunsDateScope): void {
    this.dateScopeChange.emit(value);
  }

  onRefreshClick(): void {
    this.refreshRequested.emit();
  }

}
