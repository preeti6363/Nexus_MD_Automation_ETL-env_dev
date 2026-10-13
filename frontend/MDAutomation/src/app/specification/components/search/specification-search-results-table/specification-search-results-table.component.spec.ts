import { ComponentFixture, TestBed } from '@angular/core/testing';
import { RouterLink } from '@angular/router';
import { RouterTestingModule } from '@angular/router/testing';
import { By } from '@angular/platform-browser';

import { SpecificationSearchResult } from '../../../models/specification.model';
import { specificationSelectionKey } from '../../../models/specification-selection.model';
import { SpecificationSearchResultsTableComponent } from './specification-search-results-table.component';

describe('SpecificationSearchResultsTableComponent', () => {
  let fixture: ComponentFixture<SpecificationSearchResultsTableComponent>;
  let component: SpecificationSearchResultsTableComponent;

  const fullResult: SpecificationSearchResult = {
    specificationId: 'SPEC-123',
    specificationVersion: '2.0',
    referenceKey: 'GCAS-123',
    specDescription: 'Common specification',
    securityDepartment: 'Quality',
    specVersionStatus: 'A'
  };

  const nullableResult: SpecificationSearchResult = {
    specificationId: 'SPEC-456',
    specificationVersion: '1.0',
    referenceKey: null,
    specDescription: null,
    securityDepartment: null,
    specVersionStatus: null
  };

  function headerTexts(): string[] {
    return Array.from(fixture.nativeElement.querySelectorAll('th'))
      .map((th: HTMLTableCellElement) => th.textContent?.replace(/\s+/g, ' ').trim() ?? '');
  }

  function bodyRows(): HTMLTableRowElement[] {
    return Array.from(fixture.nativeElement.querySelectorAll('tbody tr'));
  }

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RouterTestingModule, SpecificationSearchResultsTableComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(SpecificationSearchResultsTableComponent);
    component = fixture.componentInstance;
  });

  it('renders the add-only selection column before the seven existing columns', () => {
    component.results = [fullResult];
    fixture.detectChanges();

    expect(headerTexts()).toEqual([
      'Select specification',
      'Specification',
      'Version',
      'Status',
      'Description',
      'Site',
      'Reference Key',
      'Actions'
    ]);
  });

  it('renders all six backend-derived fields for a full row', () => {
    component.results = [fullResult];
    fixture.detectChanges();

    const cells = Array.from(bodyRows()[0].querySelectorAll('td'))
      .map((td: HTMLTableCellElement) => td.textContent?.replace(/\s+/g, ' ').trim());

    expect(cells[1]).toBe('SPEC-123');
    expect(cells[2]).toBe('2.0');
    expect(cells[3]).toBe('Active');
    expect(cells[4]).toBe('Common specification');
    expect(cells[5]).toBe('Quality');
    expect(cells[6]).toBe('GCAS-123');
  });

  it('maps every nullable field to an em dash', () => {
    component.results = [nullableResult];
    fixture.detectChanges();

    const cells = Array.from(bodyRows()[0].querySelectorAll('td'))
      .map((td: HTMLTableCellElement) => td.textContent?.replace(/\s+/g, ' ').trim());

    expect(cells[3]).toBe('—');
    expect(cells[4]).toBe('—');
    expect(cells[5]).toBe('—');
    expect(cells[6]).toBe('—');
  });

  it('renders the mapped status as a pill instead of its backend code', () => {
    component.results = [{ ...fullResult, specVersionStatus: 'A' }];
    fixture.detectChanges();

    const statusBadge = bodyRows()[0].querySelector('.p-badge') as HTMLElement;
    expect(statusBadge.textContent?.trim()).toBe('Active');
    expect(statusBadge.classList).toContain('specification-status--active');
  });

  it('renders an unknown status as plain text without a pill', () => {
    component.results = [{ ...fullResult, specVersionStatus: 'X' }];
    fixture.detectChanges();

    const statusCell = bodyRows()[0].querySelectorAll('td')[3];
    expect(statusCell.textContent?.trim()).toBe('X');
    expect(statusCell.querySelector('.p-badge')).toBeNull();
  });

  it('renders the empty message when there are no results', () => {
    component.results = [];
    fixture.detectChanges();

    const emptyRow = fixture.nativeElement.querySelector('tbody tr td');
    expect(emptyRow?.getAttribute('colspan')).toBe('8');
    expect(emptyRow?.classList).toContain('specification-search-empty-state');
    expect(emptyRow?.textContent?.trim()).toBe('No specifications found.');
    const status = emptyRow?.querySelector('[role="status"]') as HTMLElement;
    expect(status.getAttribute('aria-live')).toBe('polite');
  });

  it('renders an enabled, keyboard-accessible pencil action for the row composite identifier', () => {
    component.results = [fullResult];
    fixture.detectChanges();

    const button = bodyRows()[0].querySelector('.edit-btn') as HTMLButtonElement;
    const routerLink = fixture.debugElement.query(By.directive(RouterLink));

    expect(button.disabled).toBeFalse();
    expect(button.getAttribute('aria-label')).toBe(
      'View details for specification SPEC-123, version 2.0'
    );
    expect(routerLink).not.toBeNull();
    expect(component.detailRoute(fullResult)).toEqual([
      '/home/specification/details',
      'SPEC-123',
      '2.0'
    ]);
  });

  it('never renders row expansion or sort/filter affordances', () => {
    component.results = [fullResult];
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.p-datatable-toggler')).toBeNull();
    expect(fixture.nativeElement.querySelector('[pSortableColumn]')).toBeNull();
    expect(fixture.nativeElement.querySelector('.p-column-filter')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).toBeNull();
  });

  it('shows skeleton placeholder rows sized to the page size while loading', () => {
    component.results = [];
    component.loading = true;
    component.rows = 3;
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelectorAll('p-skeleton').length).toBeGreaterThan(0);
    expect(bodyRows().length).toBe(3);
    expect(fixture.nativeElement.querySelector('.specification-select-btn')).toBeNull();
  });

  it('adds an unselected row and exposes its identity to assistive technology', () => {
    const added = jasmine.createSpy('added');
    component.selectSpecification.subscribe(added);
    fixture.componentRef.setInput('results', [fullResult]);
    fixture.detectChanges();
    const button = bodyRows()[0].querySelector('.specification-select-btn') as HTMLButtonElement;
    expect(button.querySelector('.pi-plus')).not.toBeNull();
    expect(button.getAttribute('aria-label')).toBe('Select specification SPEC-123, version 2.0');
    button.click();
    expect(added).toHaveBeenCalledOnceWith(fullResult);
  });

  it('shows a green check for selected pairs and does not emit deselection or a duplicate', () => {
    const added = jasmine.createSpy('added');
    component.selectSpecification.subscribe(added);
    fixture.componentRef.setInput('results', [fullResult, { ...fullResult, specificationVersion: '3.0' }]);
    fixture.componentRef.setInput('selectedKeys', new Set([specificationSelectionKey(fullResult)]));
    fixture.detectChanges();
    const selected = bodyRows()[0].querySelector('.specification-select-btn') as HTMLButtonElement;
    const unselected = bodyRows()[1].querySelector('.specification-select-btn') as HTMLButtonElement;
    expect(selected.querySelector('.pi-check')).not.toBeNull();
    expect(selected.classList).toContain('specification-select-btn--selected');
    expect(selected.getAttribute('aria-disabled')).toBe('true');
    selected.click();
    expect(added).not.toHaveBeenCalled();
    unselected.click();
    expect(added).toHaveBeenCalledOnceWith(jasmine.objectContaining({ specificationVersion: '3.0' }));
    fixture.componentRef.setInput('selectedKeys', new Set<string>());
    fixture.detectChanges();
    expect(selected.querySelector('.pi-plus')).not.toBeNull();
    expect(selected.getAttribute('aria-disabled')).toBe('false');
  });

  it('keeps focus on the selected action when the plus becomes a check', () => {
    fixture.componentRef.setInput('results', [fullResult]);
    fixture.detectChanges();
    const button = bodyRows()[0].querySelector('.specification-select-btn') as HTMLButtonElement;
    button.focus();
    fixture.componentRef.setInput('selectedKeys', new Set([specificationSelectionKey(fullResult)]));
    fixture.detectChanges();
    expect(document.activeElement).toBe(button);
    expect(button.querySelector('.pi-check')).not.toBeNull();
  });

  it('cannot emit selections during loading even from a stale event', () => {
    const added = jasmine.createSpy('added');
    component.selectSpecification.subscribe(added);
    component.loading = true;
    component.selectRow(fullResult);
    expect(added).not.toHaveBeenCalled();
  });
});
