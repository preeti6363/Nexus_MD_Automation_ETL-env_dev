import { AsyncPipe, NgIf } from '@angular/common';
import { ChangeDetectionStrategy, Component, ElementRef, ViewChild, signal } from '@angular/core';
import { PaginatorModule, PaginatorState } from 'primeng/paginator';
import { combineLatest } from 'rxjs';
import { map } from 'rxjs/operators';

import { SpecificationSearchFacade } from '../../facade/specification-search.facade';
import { SpecificationSelectionsFacade } from '../../facade/specification-selections.facade';
import { SpecificationSelection, specificationSelectionKey } from '../../models/specification-selection.model';
import {
  SpecificationSearchFormValue,
  SpecificationSearchPageResult
} from '../../models/specification.model';
import { SpecificationSearchFormComponent } from './specification-search-form/specification-search-form.component';
import { SpecificationSearchResultsTableComponent } from './specification-search-results-table/specification-search-results-table.component';
import { SpecificationSelectionsDialogComponent } from './specification-selections-dialog/specification-selections-dialog.component';

/**
 * Feature container for Specification Search: hosts the presentation-only
 * form and results table, binds facade state to a view model, and delegates
 * user events (submit/page change) to the facade. Table and paginator are
 * only rendered once a search has completed successfully at least once;
 * they stay hidden before that point and after a failed request.
 */
@Component({
  selector: 'app-specification-search',
  standalone: true,
  imports: [
    AsyncPipe,
    NgIf,
    PaginatorModule,
    SpecificationSearchFormComponent,
    SpecificationSearchResultsTableComponent,
    SpecificationSelectionsDialogComponent
  ],
  providers: [SpecificationSearchFacade],
  templateUrl: './specification-search.component.html',
  styleUrls: ['./specification-search.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationSearchComponent {
  @ViewChild(SpecificationSearchFormComponent, { read: ElementRef })
  private searchForm?: ElementRef<HTMLElement>;
  readonly rowsPerPageOptions = [25, 50, 100];
  readonly selectionsVisible = signal(false);

  readonly vm$ = combineLatest([
    this.specificationSearchFacade.results$,
    this.specificationSearchFacade.loading$,
    this.specificationSearchFacade.first$,
    this.specificationSearchFacade.rows$,
    this.specificationSelectionsFacade.state$
  ]).pipe(
    map(([results, loading, first, rows, selections]): SpecificationSearchViewModel => ({
      results,
      loading,
      first,
      rows,
      selections: selections.specifications,
      title: selections.title,
      selectedKeys: new Set(selections.specifications.map(specificationSelectionKey))
    }))
  );

  constructor(
    private readonly specificationSearchFacade: SpecificationSearchFacade,
    private readonly specificationSelectionsFacade: SpecificationSelectionsFacade
  ) {}

  onSearch(filters: SpecificationSearchFormValue): void {
    this.specificationSearchFacade.search(filters);
  }

  onPageChange(event: PaginatorState): void {
    this.specificationSearchFacade.onPageChange(event);
  }

  selectSpecification(specification: SpecificationSelection): void {
    this.specificationSelectionsFacade.add(specification);
  }

  removeSpecification(specification: SpecificationSelection): void {
    this.specificationSelectionsFacade.remove(specification);
  }

  setTitle(title: string): void {
    this.specificationSelectionsFacade.setTitle(title);
  }

  createVersions(): void {
    this.specificationSelectionsFacade.createVersions();
  }

  restoreSelectionsFocus(): void {
    this.searchForm?.nativeElement.querySelector<HTMLButtonElement>('[data-testid="open-selections"] button')?.focus();
  }
}

interface SpecificationSearchViewModel {
  results: SpecificationSearchPageResult | null;
  loading: boolean;
  first: number;
  rows: number;
  selections: readonly SpecificationSelection[];
  title: string;
  selectedKeys: ReadonlySet<string>;
}
