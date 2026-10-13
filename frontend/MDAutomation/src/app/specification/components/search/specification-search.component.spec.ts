import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { RouterTestingModule } from '@angular/router/testing';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { BehaviorSubject } from 'rxjs';

import { SpecificationSearchFacade } from '../../facade/specification-search.facade';
import { SpecificationSelectionsFacade } from '../../facade/specification-selections.facade';
import { ToastService } from '../../../shared/toast/toast.service';
import { SpecificationSearchPageResult } from '../../models/specification.model';
import { SpecificationSearchComponent } from './specification-search.component';

describe('SpecificationSearchComponent', () => {
  let fixture: ComponentFixture<SpecificationSearchComponent>;
  let facade: jasmine.SpyObj<SpecificationSearchFacade>;
  let results$: BehaviorSubject<SpecificationSearchPageResult | null>;
  let loading$: BehaviorSubject<boolean>;
  let first$: BehaviorSubject<number>;
  let rows$: BehaviorSubject<number>;
  let selections: SpecificationSelectionsFacade;
  let toast: jasmine.SpyObj<ToastService>;
  let storage: jasmine.SpyObj<StorageService<unknown>>;

  const pageResult: SpecificationSearchPageResult = {
    specifications: [{
      specificationId: 'SPEC-123',
      specificationVersion: '2.0',
      referenceKey: 'GCAS-123',
      specDescription: 'Common specification',
      securityDepartment: 'Quality',
      specVersionStatus: 'Approved'
    }],
    page: 1,
    pageSize: 50,
    total: 1,
    totalPages: 1
  };

  beforeEach(async () => {
    results$ = new BehaviorSubject<SpecificationSearchPageResult | null>(null);
    loading$ = new BehaviorSubject<boolean>(false);
    first$ = new BehaviorSubject<number>(0);
    rows$ = new BehaviorSubject<number>(50);

    facade = jasmine.createSpyObj<SpecificationSearchFacade>(
      'SpecificationSearchFacade',
      ['search', 'onPageChange'],
      {
        results$: results$.asObservable(),
        loading$: loading$.asObservable(),
        first$: first$.asObservable(),
        rows$: rows$.asObservable()
      }
    );
    storage = jasmine.createSpyObj<StorageService<unknown>>('StorageService', ['get', 'has', 'set']);
    storage.get.and.returnValue(undefined);
    storage.has.and.returnValue(false);
    toast = jasmine.createSpyObj<ToastService>('ToastService', ['showError', 'showInfo']);

    await TestBed.configureTestingModule({
      imports: [SpecificationSearchComponent, RouterTestingModule, NoopAnimationsModule],
      providers: [
        { provide: SESSION_STORAGE, useValue: storage },
        { provide: ToastService, useValue: toast }
      ]
    })
      .overrideComponent(SpecificationSearchComponent, {
        set: {
          providers: [{ provide: SpecificationSearchFacade, useValue: facade }]
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationSearchComponent);
    selections = TestBed.inject(SpecificationSelectionsFacade);
    fixture.detectChanges();
  });

  it('renders the search form', () => {
    expect(fixture.nativeElement.querySelector('app-specification-search-form')).not.toBeNull();
  });

  it('persists selections and the raw title without entering the storage error fallback', () => {
    results$.next(pageResult);
    fixture.detectChanges();
    (fixture.nativeElement.querySelector('.specification-select-btn') as HTMLButtonElement).click();
    fixture.componentInstance.setTitle(' Working set ');

    expect(storage.has).toHaveBeenCalledWith('specification_selections_v1');
    expect(storage.set).toHaveBeenCalledTimes(2);
    expect(storage.set.calls.mostRecent().args[0]).toBe('specification_selections_v1');
    expect(storage.set.calls.mostRecent().args[1]).toEqual({
      schemaVersion: 1,
      specifications: [{
        specificationId: 'SPEC-123',
        specificationVersion: '2.0',
        specVersionStatus: 'Approved'
      }],
      title: ' Working set '
    });
    expect(toast.showError).not.toHaveBeenCalled();
  });

  it('delegates a submitted search to the facade', () => {
    const form = fixture.debugElement.query((debugEl) => debugEl.name === 'app-specification-search-form');
    form.triggerEventHandler('search', { spec_id: 'SPEC-123', spec_version: '', reference_key: '' });

    expect(facade.search).toHaveBeenCalledWith({ spec_id: 'SPEC-123', spec_version: '', reference_key: '' });
  });

  it('hides the results table and paginator before the first successful search', () => {
    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).toBeNull();
  });

  it('shows the results table and paginator once a search completes successfully', () => {
    results$.next(pageResult);
    fixture.detectChanges();

    const table = fixture.nativeElement.querySelector('app-specification-search-results-table');
    const paginator = fixture.nativeElement.querySelector('p-paginator');
    expect(table).not.toBeNull();
    expect(paginator).not.toBeNull();
  });

  it('shows the table and paginator for a successful empty response', () => {
    results$.next({ specifications: [], page: 1, pageSize: 50, total: 0, totalPages: 0 });
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).not.toBeNull();
  });

  it('shows the table and paginator for a successful out-of-range page with a nonzero total', () => {
    results$.next({ specifications: [], page: 4, pageSize: 50, total: 125, totalPages: 3 });
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).not.toBeNull();
  });

  it('hides the results table and paginator again after a failed request clears results', () => {
    results$.next(pageResult);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).not.toBeNull();

    results$.next(null);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).toBeNull();
  });

  it('announces result loading and hides stale results while a newer request is pending', () => {
    results$.next(pageResult);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).not.toBeNull();

    results$.next(null);
    loading$.next(true);
    fixture.detectChanges();

    const status = fixture.nativeElement.querySelector('.specification-search-status') as HTMLElement;
    expect(status.getAttribute('role')).toBe('status');
    expect(status.getAttribute('aria-live')).toBe('polite');
    expect(status.textContent?.trim()).toBe('Loading specifications...');
    expect(fixture.nativeElement.querySelector('app-specification-search-results-table')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).toBeNull();
  });

  it('delegates paginator page-change events to the facade', () => {
    results$.next(pageResult);
    fixture.detectChanges();

    const paginator = fixture.debugElement.query((debugEl) => debugEl.name === 'p-paginator');
    paginator.triggerEventHandler('onPageChange', { first: 50, rows: 50 });

    expect(facade.onPageChange).toHaveBeenCalledWith({ first: 50, rows: 50 });
  });

  it('keeps selections across searches, pages and component recreation, keyed by both identity fields', () => {
    results$.next(pageResult);
    fixture.detectChanges();
    const selectButton = fixture.nativeElement.querySelector('.specification-select-btn') as HTMLButtonElement;
    selectButton.click();
    fixture.detectChanges();
    expect(selectButton.querySelector('.pi-check')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('[data-testid="open-selections"]')?.textContent).toContain('Selections (1)');
    results$.next({
      ...pageResult,
      specifications: [{ ...pageResult.specifications[0], specificationVersion: '3.0' }]
    });
    fixture.detectChanges();
    (fixture.nativeElement.querySelector('.specification-select-btn') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="open-selections"]')?.textContent).toContain('Selections (2)');
    fixture.componentInstance.onSearch({ spec_id: '', spec_version: '', reference_key: '' });
    results$.next(null);
    loading$.next(true);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="open-selections"]')?.textContent).toContain('Selections (2)');
    fixture.destroy();
    fixture = TestBed.createComponent(SpecificationSearchComponent);
    loading$.next(false);
    results$.next(pageResult);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="open-selections"]')?.textContent).toContain('Selections (2)');
    expect(fixture.nativeElement.querySelector('.specification-select-btn .pi-check')).not.toBeNull();
  });

  it('opens the cached list, removes one version and updates the row and count immediately', fakeAsync(() => {
    results$.next(pageResult);
    selections.add(pageResult.specifications[0]);
    fixture.detectChanges();
    const opener = fixture.nativeElement.querySelector('[data-testid="open-selections"] button') as HTMLButtonElement;
    opener.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.p-dialog-header h2')?.textContent).toBe('Selected specifications');
    (fixture.nativeElement.querySelector('[data-testid="remove-selection"] button') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(opener.textContent).toContain('Selections (0)');
    expect(fixture.nativeElement.querySelector('.specification-select-btn .pi-plus')).not.toBeNull();
    expect(fixture.nativeElement.textContent).toContain('No specifications selected.');
    (fixture.nativeElement.querySelector('.p-dialog-header-close') as HTMLButtonElement).click();
    fixture.detectChanges();
    tick(200);
    expect(document.activeElement).toBe(opener);
  }));

  it('keeps the cached title on reopen and reports the UI-only create action without claiming success', fakeAsync(() => {
    selections.add(pageResult.specifications[0]);
    fixture.detectChanges();
    (fixture.nativeElement.querySelector('[data-testid="open-selections"] button') as HTMLButtonElement).click();
    fixture.detectChanges();
    tick(200);
    const title = fixture.nativeElement.querySelector('#specification-set-title') as HTMLInputElement;
    title.value = 'Named set';
    title.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    const create = fixture.nativeElement.querySelector('[data-testid="create-selected-versions"] button') as HTMLButtonElement;
    expect(create.disabled).toBeFalse();
    create.click();
    expect(toast.showInfo).toHaveBeenCalledWith(
      'Creating versions from selections is not available yet. No specifications have been changed.'
    );
    expect(fixture.componentInstance.selectionsVisible()).toBeTrue();
    (fixture.nativeElement.querySelector('.p-dialog-header-close') as HTMLButtonElement).click();
    fixture.detectChanges();
    tick(200);
    (fixture.nativeElement.querySelector('[data-testid="open-selections"] button') as HTMLButtonElement).click();
    fixture.detectChanges();
    tick(200);
    expect((fixture.nativeElement.querySelector('#specification-set-title') as HTMLInputElement).value).toBe('Named set');
  }));
});
