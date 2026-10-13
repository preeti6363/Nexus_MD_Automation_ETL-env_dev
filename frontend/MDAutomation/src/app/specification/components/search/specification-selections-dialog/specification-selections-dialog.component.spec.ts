import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';

import { SpecificationSelection } from '../../../models/specification-selection.model';
import { SpecificationSelectionsDialogComponent } from './specification-selections-dialog.component';

describe('SpecificationSelectionsDialogComponent', () => {
  let fixture: ComponentFixture<SpecificationSelectionsDialogComponent>;
  let component: SpecificationSelectionsDialogComponent;
  const specifications: readonly SpecificationSelection[] = [
    { specificationId: 'SPEC-123', specificationVersion: '1', specVersionStatus: 'A' },
    { specificationId: 'SPEC-123', specificationVersion: '2', specVersionStatus: 'P' }
  ];

  const createButton = (): HTMLButtonElement =>
    fixture.nativeElement.querySelector('[data-testid="create-selected-versions"] button');
  const titleInput = (): HTMLInputElement =>
    fixture.nativeElement.querySelector('#specification-set-title');

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SpecificationSelectionsDialogComponent, NoopAnimationsModule]
    }).compileComponents();
    fixture = TestBed.createComponent(SpecificationSelectionsDialogComponent);
    component = fixture.componentInstance;
    fixture.componentRef.setInput('visible', true);
    fixture.componentRef.setInput('specifications', specifications);
    fixture.detectChanges();
  });

  it('renders the project-standard header and footer around the required selected columns', () => {
    const root = fixture.nativeElement as HTMLElement;
    expect(root.querySelector('.p-dialog-header h2')?.textContent).toBe('Selected specifications');
    expect(root.querySelector('.p-dialog-footer label')?.textContent).toContain('Set Title');
    expect(root.querySelector('.p-dialog-footer #specification-set-title')).not.toBeNull();
    expect(root.querySelector('.p-dialog-footer [data-testid="create-selected-versions"]')).not.toBeNull();
    expect(Array.from(root.querySelectorAll('th')).map((th) => th.textContent?.trim()))
      .toEqual(['ID', 'Version', 'Status', 'Action']);
    expect(root.querySelector('tbody')?.textContent).toContain('Active');
    expect(root.querySelector('tbody')?.textContent).toContain('Provisional');
    expect(createButton().textContent).toContain('Create new versions');
  });

  it('uses the singular action for one specification and the plural for multiple versions', () => {
    fixture.componentRef.setInput('specifications', [specifications[0]]);
    fixture.detectChanges();
    expect(createButton().textContent?.trim()).toBe('Create new version');
    fixture.componentRef.setInput('specifications', specifications);
    fixture.detectChanges();
    expect(createButton().textContent?.trim()).toBe('Create new versions');
  });

  it('disables creating without a non-whitespace title or without any selections', () => {
    const requested = jasmine.createSpy('create');
    component.createVersions.subscribe(requested);
    expect(createButton().disabled).toBeTrue();
    component.requestCreate();
    fixture.componentRef.setInput('title', '   ');
    fixture.detectChanges();
    expect(createButton().disabled).toBeTrue();
    component.requestCreate();
    fixture.componentRef.setInput('title', 'Working set');
    fixture.detectChanges();
    expect(createButton().disabled).toBeFalse();
    createButton().click();
    expect(requested).toHaveBeenCalledTimes(1);
    fixture.componentRef.setInput('specifications', []);
    fixture.detectChanges();
    expect(createButton().disabled).toBeTrue();
    expect(fixture.nativeElement.textContent).toContain('No specifications selected.');
    expect(component.createDisabledTooltip).toBe('Select at least one specification.');
    component.requestCreate();
    expect(requested).toHaveBeenCalledTimes(1);
  });

  it('reuses the Batches and Samples label tooltip with corrected wording', fakeAsync(() => {
    tick(200);
    fixture.detectChanges();
    const label = fixture.nativeElement.querySelector('label[for="specification-set-title"]') as HTMLElement;
    label.dispatchEvent(new Event('mouseenter'));
    tick(200);
    expect(document.body.querySelector('.p-tooltip')?.textContent)
      .toContain('Give your specification set a name so you can work on it later.');
    label.dispatchEvent(new Event('mouseleave'));
    tick(200);
  }));

  it('shows the disabled title tooltip on mouse hover and keyboard focus', fakeAsync(() => {
    tick(200);
    fixture.detectChanges();
    const wrapper = fixture.nativeElement.querySelector('[data-testid="create-versions-tooltip"]') as HTMLElement;
    expect(wrapper.getAttribute('tabindex')).toBe('0');
    expect(wrapper.getAttribute('aria-label')).toBe('Enter a title for your specification set.');
    expect(getComputedStyle(createButton().parentElement!).pointerEvents).toBe('none');
    wrapper.dispatchEvent(new Event('mouseenter'));
    tick(200);
    expect(document.body.querySelector('.p-tooltip')?.textContent).toContain('Enter a title for your specification set.');
    wrapper.dispatchEvent(new Event('mouseleave'));
    tick(200);
    wrapper.dispatchEvent(new Event('focus'));
    tick(200);
    expect(document.body.querySelector('.p-tooltip')?.textContent).toContain('Enter a title for your specification set.');
    wrapper.dispatchEvent(new Event('blur'));
    tick(200);
  }));

  it('emits raw title edits but does not echo a title supplied from the cache', () => {
    const changed = jasmine.createSpy('title');
    component.titleChange.subscribe(changed);
    fixture.componentRef.setInput('title', 'Cached title');
    fixture.detectChanges();
    expect(titleInput().value).toBe('Cached title');
    expect(changed).not.toHaveBeenCalled();
    titleInput().value = ' New title ';
    titleInput().dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    expect(changed).toHaveBeenCalledOnceWith(' New title ');
  });

  it('removes exactly the requested version using a red x and preserves keyboard focus', fakeAsync(() => {
    tick(200);
    fixture.detectChanges();
    const removed = jasmine.createSpy('removed');
    component.removeSpecification.subscribe(removed);
    const buttons = fixture.nativeElement.querySelectorAll('[data-testid="remove-selection"] button');
    const button = buttons[1] as HTMLButtonElement;
    expect(button.classList).toContain('p-button-danger');
    expect(button.querySelector('.pi-times')).not.toBeNull();
    expect(button.getAttribute('aria-label')).toContain('version 2');
    button.focus();
    button.click();
    expect(removed).toHaveBeenCalledOnceWith(specifications[1]);
    expect(document.activeElement).toBe(titleInput());
  }));

  it('focuses the title after opening and emits closing through the standard dialog close action', fakeAsync(() => {
    tick(200);
    fixture.detectChanges();
    expect(document.activeElement).toBe(titleInput());
    const closed = jasmine.createSpy('visibleChange');
    component.visibleChange.subscribe(closed);
    (fixture.nativeElement.querySelector('.p-dialog-header-close') as HTMLButtonElement).click();
    expect(closed).toHaveBeenCalledOnceWith(false);
  }));

  it('retains plain-text unknown and null status handling', () => {
    fixture.componentRef.setInput('specifications', [
      { ...specifications[0], specVersionStatus: null },
      { ...specifications[1], specVersionStatus: 'UnknownStatus' }
    ]);
    fixture.detectChanges();
    const rows = fixture.nativeElement.querySelectorAll('tbody tr');
    expect(rows[0].querySelectorAll('td')[2].textContent.trim()).toBe('—');
    expect(rows[1].querySelectorAll('td')[2].textContent.trim()).toBe('UnknownStatus');
  });

  it('labels the modal with its custom header for screen readers', () => {
    const modal = fixture.nativeElement.querySelector('[role="dialog"]') as HTMLElement;
    const header = fixture.nativeElement.querySelector('h2') as HTMLElement;
    expect(header.id).toBeTruthy();
    expect(modal.getAttribute('aria-labelledby')).toBe(header.id);
    expect(header.textContent).toBe('Selected specifications');
  });
});
