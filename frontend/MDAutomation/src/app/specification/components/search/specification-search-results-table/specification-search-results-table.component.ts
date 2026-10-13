import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { RouterLink } from '@angular/router';
import { BadgeModule } from 'primeng/badge';
import { ButtonModule } from 'primeng/button';
import { SkeletonModule } from 'primeng/skeleton';
import { TableModule } from 'primeng/table';
import { TooltipModule } from 'primeng/tooltip';

import { SpecificationSearchResult } from '../../../models/specification.model';
import { specificationSelectionKey } from '../../../models/specification-selection.model';
import { SpecificationStatusPipe } from '../pipes/specification-status.pipe';

type SpecificationSearchResultRow = SpecificationSearchResult | Record<string, never>;

/**
 * Presentation-only, standalone PrimeNG results table for Specification
 * Search. Renders an add-only selection column, six backend-derived fields and an Actions
 * column that opens the selected detail route. No expansion, sorting, client-side filtering,
 * or client-side pagination: the paginator lives outside this component and
 * server-driven paging/filters are owned by the facade.
 */
@Component({
  selector: 'app-specification-search-results-table',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    TableModule,
    BadgeModule,
    ButtonModule,
    SkeletonModule,
    TooltipModule,
    SpecificationStatusPipe
  ],
  templateUrl: './specification-search-results-table.component.html',
  styleUrls: ['./specification-search-results-table.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationSearchResultsTableComponent {
  @Input({ required: true })
  results: SpecificationSearchResult[] = [];

  @Input()
  loading = false;

  @Input()
  rows = 50;

  @Input()
  selectedKeys: ReadonlySet<string> = new Set<string>();

  @Output()
  readonly selectSpecification = new EventEmitter<SpecificationSearchResult>();

  get tableValue(): SpecificationSearchResultRow[] {
    if (this.loading) {
      return Array.from({ length: this.rows }, () => ({}));
    }
    return this.results;
  }

  trackByRow = (index: number, row: SpecificationSearchResultRow): unknown => {
    if (this.loading) {
      return index;
    }

    const specification = row as SpecificationSearchResult;
    return specificationSelectionKey(specification);
  };

  isSelected(row: SpecificationSearchResult): boolean {
    return this.selectedKeys.has(specificationSelectionKey(row));
  }

  selectRow(row: SpecificationSearchResult): void {
    if (!this.loading && !this.isSelected(row)) {
      this.selectSpecification.emit(row);
    }
  }

  selectionAriaLabel(row: SpecificationSearchResult): string {
    return this.isSelected(row)
      ? `Specification ${row.specificationId}, version ${row.specificationVersion} is selected. Remove it in Selections.`
      : `Select specification ${row.specificationId}, version ${row.specificationVersion}`;
  }

  detailRoute(row: SpecificationSearchResult): string[] {
    return ['/home/specification/details', row.specificationId, row.specificationVersion];
  }

  detailsAriaLabel(row: SpecificationSearchResult): string {
    return `View details for specification ${row.specificationId}, version ${row.specificationVersion}`;
  }
}
