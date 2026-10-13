import { ComponentFixture, TestBed } from '@angular/core/testing';

import { SpecificationSearchFormComponent } from './specification-search-form.component';

describe('SpecificationSearchFormComponent', () => {
  let fixture: ComponentFixture<SpecificationSearchFormComponent>;
  let component: SpecificationSearchFormComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SpecificationSearchFormComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(SpecificationSearchFormComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('renders optional shared labeled fields and an enabled Search button', () => {
    const labels = Array.from(fixture.nativeElement.querySelectorAll('label'))
      .map((label: HTMLLabelElement) => label.textContent?.replace(/\s+/g, ' ').trim());
    const button = fixture.nativeElement.querySelector('button[type="submit"]') as HTMLButtonElement;

    expect(labels).toContain('Specification ID');
    expect(labels).not.toContain('Specification ID *');
    expect(labels).toContain('Specification Version');
    expect(labels).toContain('Reference Key');
    expect(labels).not.toContain('Reference Key *');
    const referenceKeyInput = fixture.nativeElement.querySelector('input#reference-key') as HTMLInputElement;
    expect(referenceKeyInput.placeholder).toBe('Enter reference key');
    expect(button.textContent?.trim()).toBe('Search');
    expect(button.disabled).toBeFalse();
    expect(fixture.nativeElement.querySelector('.specification-search-actions button[type="submit"]')).not.toBeNull();
  });

  it('permits a blank form submission and emits the raw (unnormalized) values', () => {
    const searchSpy = jasmine.createSpy('search');
    component.search.subscribe(searchSpy);

    component.submit();

    expect(searchSpy).toHaveBeenCalledWith({
      spec_id: '',
      spec_version: '',
      reference_key: ''
    });
  });

  it('emits an untrimmed valid form submission for the facade to normalize', () => {
    const searchSpy = jasmine.createSpy('search');
    component.search.subscribe(searchSpy);

    component.form.setValue({
      spec_id: '  SPEC-123  ',
      spec_version: ' 2.0  ',
      reference_key: '  GCAS-123  '
    });
    component.submit();

    expect(searchSpy).toHaveBeenCalledWith({
      spec_id: '  SPEC-123  ',
      spec_version: ' 2.0  ',
      reference_key: '  GCAS-123  '
    });
  });

  it('disables fields and the Search button and announces busy state while loading', () => {
    fixture.componentRef.setInput('loading', true);
    fixture.detectChanges();

    const form = fixture.nativeElement.querySelector('form') as HTMLFormElement;
    const fields = fixture.nativeElement.querySelector('.specification-search-fields') as HTMLFieldSetElement;
    const button = fixture.nativeElement.querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(form.getAttribute('aria-busy')).toBe('true');
    expect(fields.disabled).toBeTrue();
    expect(button.disabled).toBeTrue();
  });

  it('does not render entries, result counts, empty feedback, or paginator controls', () => {
    expect(fixture.nativeElement.querySelector('[data-testid="specification-results"]')).toBeNull();
    expect(fixture.nativeElement.querySelector('[data-testid="specification-results-count"]')).toBeNull();
    expect(fixture.nativeElement.querySelector('[data-testid="specification-empty"]')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-paginator')).toBeNull();
    expect(fixture.nativeElement.querySelector('p-table')).toBeNull();
  });

  it('shows the reactive selection count beside Search and opens selections without submitting the form', () => {
    const opened = jasmine.createSpy('opened');
    const searched = jasmine.createSpy('searched');
    component.openSelections.subscribe(opened);
    component.search.subscribe(searched);
    fixture.componentRef.setInput('selectionCount', 3);
    fixture.detectChanges();
    const actions = fixture.nativeElement.querySelector('.specification-search-actions') as HTMLElement;
    const buttons = actions.querySelectorAll('button');
    expect(buttons[0].textContent).toContain('Search');
    expect(buttons[1].textContent).toContain('Selections (3)');
    expect(buttons[1].type).toBe('button');
    buttons[1].click();
    expect(opened).toHaveBeenCalledTimes(1);
    expect(searched).not.toHaveBeenCalled();
  });

  it('allows opening cached selections while search fields and Search are disabled', () => {
    fixture.componentRef.setInput('loading', true);
    fixture.detectChanges();
    const button = fixture.nativeElement.querySelector('[data-testid="open-selections"] button') as HTMLButtonElement;
    expect(button.disabled).toBeFalse();
    expect(button.closest('fieldset')).toBeNull();
    const opened = jasmine.createSpy('opened');
    component.openSelections.subscribe(opened);
    button.click();
    expect(opened).toHaveBeenCalledTimes(1);
  });
});
