import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { ActivatedRoute, Router, convertToParamMap } from '@angular/router';
import { Dropdown } from 'primeng/dropdown';
import { BehaviorSubject, Subject } from 'rxjs';

import {
  SecurityDepartmentOption, SpecificationDetail, SpecificationEditOptions,
  SpecificationSaveState, SpecificationVersionDialogState
} from '../models/specification.model';
import { ProductService } from '../../services/product.service';
import { SpecificationDetailFacade } from '../facade/specification-detail.facade';
import { SpecificationDetailPageComponent } from './specification-detail-page.component';

describe('SpecificationDetailPageComponent', () => {
  let fixture: ComponentFixture<SpecificationDetailPageComponent>;
  let component: SpecificationDetailPageComponent;
  let router: jasmine.SpyObj<Router>;
  let productService: jasmine.SpyObj<ProductService>;
  let facade: jasmine.SpyObj<SpecificationDetailFacade>;
  let detailSubject: BehaviorSubject<SpecificationDetail | null>;
  let loadingSubject: BehaviorSubject<boolean>;
  let departmentOptionsSubject: BehaviorSubject<SecurityDepartmentOption[]>;
  let departmentLoadingSubject: BehaviorSubject<boolean>;
  let departmentSearchLoadingSubject: BehaviorSubject<boolean>;
  let departmentReadySubject: BehaviorSubject<boolean>;
  let editOptionsSubject: BehaviorSubject<SpecificationEditOptions | null>;
  let editOptionsLoadingSubject: BehaviorSubject<boolean>;
  let versionDialogSubject: BehaviorSubject<SpecificationVersionDialogState>;
  let saveStateSubject: BehaviorSubject<SpecificationSaveState>;
  let savedSubject: Subject<void>;

  const detail: SpecificationDetail = {
    specificationId: 'SPEC-123',
    specificationVersion: '2.0',
    specDescription: 'Chocolate flavour specification',
    specVersionStatus: { value: 'P', label: 'Provisional' },
    oosGenerating: true,
    specPurpose: 'Product formulation',
    specUsage: { value: 'USE', label: 'Production' },
    ruleType: { value: 'RULE', label: 'Standard' },
    defaultCondition: 'Ambient',
    effectiveDate: '2026-09-01T10:30:00Z',
    approvalDate: '2026-08-28T10:30:00Z',
    createDate: '2026-08-01T10:30:00Z',
    createBy: { value: 'creator', label: 'Creator User' },
    modDate: '2026-09-10T10:30:00Z',
    modBy: { value: 'modifier', label: 'Modifier User' },
    securityDepartment: 'R&D',
    referenceSystem: 'ENOVIA',
    referenceKey: 'REF-1',
    manufacturingStatus: 'Released',
    enoviaPartPathKey: 'PART-1',
    restricted: false,
    atsNumber: 'ATS-1',
    atsExpirationDate: '2027-09-01T10:30:00Z'
  };

  beforeEach(async () => {
    router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout']);
    productService.token = 'TestUser';
    detailSubject = new BehaviorSubject<SpecificationDetail | null>(detail);
    loadingSubject = new BehaviorSubject(false);
    departmentOptionsSubject = new BehaviorSubject<SecurityDepartmentOption[]>([]);
    departmentLoadingSubject = new BehaviorSubject(false);
    departmentSearchLoadingSubject = new BehaviorSubject(false);
    departmentReadySubject = new BehaviorSubject(false);
    editOptionsSubject = new BehaviorSubject<SpecificationEditOptions | null>(null);
    editOptionsLoadingSubject = new BehaviorSubject(false);
    versionDialogSubject = new BehaviorSubject<SpecificationVersionDialogState>({
      phase: 'closed', source: null, created: null, errorMessage: null
    });
    saveStateSubject = new BehaviorSubject<SpecificationSaveState>({
      saving: false, errorMessage: null, fieldErrors: {}
    });
    savedSubject = new Subject<void>();
    facade = jasmine.createSpyObj<SpecificationDetailFacade>(
      'SpecificationDetailFacade',
      [
        'load', 'openEditOptions', 'closeEditOptions', 'openDepartments', 'closeDepartments',
        'searchDepartments', 'loadDepartments', 'save', 'openVersionDialog', 'closeVersionDialog', 'createVersion', 'canLeave'
      ], {
      detail$: detailSubject.asObservable(),
      loading$: loadingSubject.asObservable(),
      editOptions$: editOptionsSubject.asObservable(),
      editOptionsLoading$: editOptionsLoadingSubject.asObservable(),
      departmentOptions$: departmentOptionsSubject.asObservable(),
      departmentLoading$: departmentLoadingSubject.asObservable(),
      departmentSearchLoading$: departmentSearchLoadingSubject.asObservable(),
      departmentReady$: departmentReadySubject.asObservable(),
      versionDialog$: versionDialogSubject.asObservable(),
      saveState$: saveStateSubject.asObservable(),
      saved$: savedSubject.asObservable()
    });

    await TestBed.configureTestingModule({
      imports: [SpecificationDetailPageComponent, NoopAnimationsModule],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService },
        {
          provide: ActivatedRoute,
          useValue: { paramMap: new BehaviorSubject(convertToParamMap({ specificationId: 'SPEC-123', specificationVersion: '2.0' })) }
        }
      ]
    })
      .overrideComponent(SpecificationDetailPageComponent, {
        set: { providers: [{ provide: SpecificationDetailFacade, useValue: facade }] }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationDetailPageComponent);
    component = fixture.componentInstance;
  });

  it('loads both route identifiers and renders the semantic Overview workspace', () => {
    fixture.detectChanges();

    const detailPage = fixture.nativeElement.querySelector('main') as HTMLElement;
    const pageText = fixture.nativeElement.textContent;

    expect(facade.load).toHaveBeenCalledWith('SPEC-123', '2.0');
    expect(detailPage.hasAttribute('tabindex')).toBeFalse();
    expect(pageText).toContain('SPEC-123');
    expect(pageText).toContain('Chocolate flavour specification');
    expect(pageText).toContain('Version 2.0');
    expect(pageText).toContain('Provisional');
    expect(pageText).toContain('Overview');
    expect(pageText).toContain('Parameters & Limits');
    expect(pageText).toContain('Rules & Requirements');
    expect(pageText).toContain('Applicability');
    expect(pageText).toContain('General Information');
    expect(pageText).toContain('Status & Dates');
    expect(pageText).toContain('Restrictions');
    expect(pageText).toContain('System & Reference');
    expect(pageText).toContain('Audit');
    const header = fixture.nativeElement.querySelector('.specification-detail-page__header') as HTMLElement;

    expect(header).not.toBeNull();
    expect(header.textContent).not.toContain('Specification ID');
    expect(fixture.nativeElement.querySelector('[data-testid="version-tag"] + [data-testid="status-tag"]')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.specification-detail-page__identity-icon')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.specification-detail-page__eyebrow')).toBeNull();
    expect(
      fixture.nativeElement.querySelector('.specification-detail-page__identity [data-testid="version-tag"]')
    ).not.toBeNull();
    expect(
      fixture.nativeElement.querySelector('.specification-detail-page__actions [data-testid="version-tag"]')
    ).toBeNull();
    expect(fixture.nativeElement.querySelector('pre')).toBeNull();
  });

  it('places fields in the reference card groups and order', () => {
    fixture.detectChanges();

    const fieldLabels = (headingId: string): string[] => Array.from(
      (fixture.nativeElement.querySelector(`#${headingId}`) as HTMLElement)
        .closest('section')!
        .querySelectorAll('dt')
    ).map((field) => field.textContent!.trim());

    expect(fieldLabels('general-information-heading')).toEqual([
      'Specification ID',
      'Description',
      'Spec Usage',
      'Rule Type',
      'Default Condition',
      'Specification Purpose'
    ]);
    expect(fieldLabels('status-dates-heading')).toEqual([
      'Version',
      'Version Status',
      'OOS Generating',
      'Effective Date'
    ]);
    expect(fieldLabels('restrictions-heading')).toEqual([
      'Restricted',
      'ATS Number',
      'ATS Expiration Date'
    ]);
    expect(fieldLabels('system-reference-heading')).toEqual([
      'Security Department',
      'Reference System',
      'Reference Key',
      'Manufacturing Status',
      'Enovia Part Path Key'
    ]);
    expect(fieldLabels('audit-heading')).toEqual([
      'Create Date',
      'Create By',
      'Mod Date',
      'Mod By',
      'Approval Date'
    ]);
    expect(fixture.nativeElement.querySelector('.detail-card--general')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.detail-card--status-dates')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.detail-card--restrictions')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.detail-card--system-reference')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.detail-card--audit')).not.toBeNull();
  });

  it('formats every read-only timestamp without raw ISO syntax', () => {
    fixture.detectChanges();

    const dateValue = (label: string): string => {
      const labelElement = Array.from(
        (fixture.nativeElement as HTMLElement).querySelectorAll('dt')
      ).find((element) => element.textContent?.trim() === label);
      const value = labelElement?.parentElement?.querySelector('dd')?.textContent?.trim();

      if (!value) {
        throw new Error(`Missing rendered date value for ${label}.`);
      }

      return value;
    };

    [
      'Effective Date',
      'Approval Date',
      'ATS Expiration Date',
      'Create Date',
      'Mod Date'
    ].forEach((label) => {
      expect(dateValue(label)).toMatch(/^\d{2} [A-Z][a-z]+ \d{4} \d{2}:\d{2} (?:[A-Z]{2,5}|GMT[+-]\d{1,2}(?::\d{2})?)$/);
    });
    expect(fixture.nativeElement.textContent).not.toContain('2026-09-01T10:30:00Z');
    expect(fixture.nativeElement.textContent).not.toContain('2026-08-28T10:30:00Z');
    expect(fixture.nativeElement.textContent).not.toContain('2026-08-01T10:30:00Z');
    expect(fixture.nativeElement.textContent).not.toContain('2026-09-10T10:30:00Z');
    expect(fixture.nativeElement.textContent).not.toContain('2027-09-01T10:30:00Z');
  });

  it('shows only the 12 active local controls in edit mode and keeps unavailable fields read-only', () => {
    fixture.detectChanges();

    (fixture.nativeElement.querySelector('[data-testid="edit-details"] button') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(Object.keys(component.form.controls)).toEqual([
      'specDescription',
      'oosGenerating',
      'specUsage',
      'ruleType',
      'defaultCondition',
      'effectiveDate',
      'securityDepartment',
      'referenceSystem',
      'referenceKey',
      'restricted',
      'atsNumber',
      'atsExpirationDate'
    ]);
    expect(fixture.nativeElement.querySelector('#specification-id input')).toBeNull();
    expect(fixture.nativeElement.querySelector('#specification-version input')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain('Creator User');
    expect(fixture.nativeElement.textContent).toContain('Modifier User');
    expect(fixture.nativeElement.querySelector('textarea[formControlName="specDescription"]')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('[formControlName="specPurpose"]')).toBeNull();
    expect(fixture.nativeElement.querySelector('[formControlName="specVersionStatus"]')).toBeNull();
    const ruleTypeLabel = fixture.nativeElement.querySelector('label[for="rule-type"]') as HTMLElement;
    expect(ruleTypeLabel.textContent).toContain('*');
    expect(ruleTypeLabel.querySelector('.detail-field__required')?.getAttribute('aria-hidden')).toBe('true');
    expect(fixture.nativeElement.querySelector('label[for="specification-id"] .detail-field__required')).toBeNull();
    expect(fixture.nativeElement.querySelector('[formControlName="manufacturingStatus"]')).toBeNull();
    expect(fixture.nativeElement.querySelector('[formControlName="enoviaPartPathKey"]')).toBeNull();
    expect((fixture.nativeElement.querySelector('#system-reference-heading') as HTMLElement)
      .closest('section')?.textContent).toContain('Released');
    expect((fixture.nativeElement.querySelector('#system-reference-heading') as HTMLElement)
      .closest('section')?.textContent).toContain('PART-1');
    expect(fixture.nativeElement.querySelector('p-dropdown[formControlName="securityDepartment"]')).not.toBeNull();
    for (const name of ['specUsage', 'ruleType', 'referenceSystem', 'defaultCondition']) {
      expect(fixture.nativeElement.querySelector(`p-dropdown[formControlName="${name}"]`)).not.toBeNull();
    }
    expect(facade.openEditOptions).toHaveBeenCalled();
    expect(facade.openDepartments).toHaveBeenCalled();
    expect(fixture.nativeElement.querySelectorAll('p-calendar').length).toBe(2);
    expect(fixture.nativeElement.querySelectorAll('p-inputswitch').length).toBe(2);
    expect(fixture.nativeElement.querySelector('[formControlName="approvalDate"]')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain('local only and are not saved');
    expect(fixture.nativeElement.querySelectorAll('.specification-detail-page__local-hint').length).toBe(3);
    expect(fixture.nativeElement.querySelector('#effective-date')?.getAttribute('aria-describedby'))
      .toBe('effective-date-local-hint');
    expect(fixture.nativeElement.querySelector('#restricted')?.getAttribute('aria-describedby'))
      .toBe('restricted-local-hint');

    (fixture.nativeElement.querySelector('[data-testid="cancel-editing"] button') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(component.isEditing()).toBeFalse();
    expect(facade.closeDepartments).toHaveBeenCalled();
    expect(facade.closeEditOptions).toHaveBeenCalled();
    expect(fixture.nativeElement.querySelector('[data-testid="edit-details"]')).not.toBeNull();
  });

  it('shows the Gen2 hint inside the disabled Specification Purpose dropdown when the value is empty', () => {
    fixture.detectChanges();
    component.startEditing();
    fixture.detectChanges();

    const purpose = fixture.nativeElement.querySelector('p-dropdown[inputId="spec-purpose"]') as HTMLElement;
    expect(purpose.querySelector('.p-dropdown')?.classList).toContain('p-disabled');
    expect(purpose.textContent).toContain('Product formulation');
    expect(fixture.nativeElement.querySelector('#spec-purpose-hint')).toBeNull();
    expect((fixture.debugElement.query(By.css('p-dropdown[inputId="spec-purpose"]'))
      .componentInstance as Dropdown).options).toEqual([]);

    detailSubject.next({ ...detail, specPurpose: null });
    fixture.detectChanges();
    component.startEditing();
    fixture.detectChanges();
    const emptyPurpose = fixture.nativeElement.querySelector('p-dropdown[inputId="spec-purpose"]') as HTMLElement;
    expect(emptyPurpose.querySelector('.p-dropdown')?.classList).toContain('p-disabled');
    expect(emptyPurpose.querySelector('.p-dropdown-label')?.textContent).toContain('Available in Gen2');
    expect(emptyPurpose.textContent).not.toContain('Select Specification Purpose');
  });

  it('requires Rule Type and does not offer clearing the selected value', () => {
    detailSubject.next({ ...detail, ruleType: null });
    fixture.detectChanges();
    component.startEditing();
    editOptionsSubject.next({
      ruleType: [{ value: 'RULE', label: 'Standard' }],
      specUsage: [],
      referenceSystem: [],
      defaultCondition: []
    });
    fixture.detectChanges();

    const control = component.form.controls.ruleType;
    const dropdown = fixture.nativeElement.querySelector('p-dropdown[formControlName="ruleType"]') as HTMLElement;
    expect(control.enabled).toBeTrue();
    expect(control.hasError('required')).toBeTrue();
    expect(dropdown.querySelector('.p-dropdown-clear-icon')).toBeNull();
    expect(dropdown.querySelector('[role="combobox"]')?.getAttribute('aria-required')).toBe('true');

    control.setValue('RULE');
    fixture.detectChanges();
    expect(control.valid).toBeTrue();
    expect(dropdown.querySelector('.p-dropdown-clear-icon')).toBeNull();
  });

  it('keeps selection codes while showing labels, and retains missing historical values', () => {
    fixture.detectChanges();
    component.startEditing();
    fixture.detectChanges();
    const dropdown = (name: string) =>
      fixture.nativeElement.querySelector(`p-dropdown[formControlName="${name}"]`) as HTMLElement;

    expect(component.form.controls.specUsage.value).toBe('USE');
    expect(component.form.controls.ruleType.value).toBe('RULE');
    expect(component.form.controls.referenceSystem.value).toBe('ENOVIA');
    expect(component.form.controls.defaultCondition.value).toBe('Ambient');
    expect(dropdown('specUsage').textContent).toContain('Production');
    expect(dropdown('ruleType').textContent).toContain('Standard');
    expect(dropdown('defaultCondition').textContent).toContain('Ambient');
    expect(dropdown('specUsage').querySelector('.p-dropdown')?.classList).toContain('p-disabled');
    expect(dropdown('defaultCondition').querySelector('.p-dropdown')?.classList).toContain('p-disabled');

    editOptionsSubject.next({
      specUsage: [{ value: 'OTHER', label: 'Other usage' }],
      ruleType: [{ value: 'RULE', label: 'Standard' }, { value: 'NEW', label: 'New rule' }],
      referenceSystem: [{ value: 'ENOVIA', label: 'Enovia' }],
      defaultCondition: [{ value: 'Cold', label: 'Refrigerated' }, { value: 'Hot', label: 'Heated' }]
    });
    fixture.detectChanges();

    expect(dropdown('specUsage').textContent).toContain('Production');
    expect(dropdown('ruleType').querySelector('.p-dropdown')?.classList).not.toContain('p-disabled');
    expect(dropdown('defaultCondition').textContent).toContain('Ambient');
    expect(dropdown('defaultCondition').querySelector('.p-dropdown')?.classList).not.toContain('p-disabled');
    for (const name of ['specUsage', 'ruleType', 'referenceSystem', 'defaultCondition']) {
      expect(dropdown(name).getAttribute('panelStyleClass')).toBe('specification-detail-page__dropdown-panel');
    }

    component.form.controls.ruleType.setValue('NEW');
    fixture.detectChanges();
    expect(dropdown('ruleType').textContent).toContain('New rule');
    expect(component.form.controls.ruleType.value).toBe('NEW');
    component.form.controls.defaultCondition.setValue('Cold');
    fixture.detectChanges();
    expect(dropdown('defaultCondition').textContent).toContain('Refrigerated');
    expect(component.form.controls.defaultCondition.value).toBe('Cold');

    component.form.controls.specUsage.setValue(null);
    component.form.controls.defaultCondition.setValue(null);
    fixture.detectChanges();
    expect(component.form.controls.specUsage.value).toBeNull();
    expect(component.form.controls.defaultCondition.value).toBeNull();
    component.cancelEditing();
    expect(component.form.controls.specUsage.value).toBe('USE');
    expect(component.form.controls.defaultCondition.value).toBe('Ambient');
  });

  it('disables lookup controls while loading or after failure, without clearing their codes', () => {
    fixture.detectChanges();
    component.startEditing();
    editOptionsLoadingSubject.next(true);
    fixture.detectChanges();
    expect(component.form.controls.specUsage.disabled).toBeTrue();
    expect(component.form.controls.ruleType.disabled).toBeTrue();
    expect(component.form.controls.referenceSystem.disabled).toBeTrue();
    expect(component.form.controls.defaultCondition.disabled).toBeTrue();

    editOptionsLoadingSubject.next(false);
    fixture.detectChanges();
    expect(component.form.controls.specUsage.value).toBe('USE');
    expect(component.form.controls.specUsage.disabled).toBeTrue();
    expect(component.form.controls.defaultCondition.value).toBe('Ambient');
    expect(component.form.controls.defaultCondition.disabled).toBeTrue();
  });

  it('spaces nonvirtual lookup rows with the same panel border and rounded selections', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    editOptionsSubject.next({
      specUsage: [],
      ruleType: [{ value: 'RULE', label: 'Standard' }, { value: 'NEW', label: 'New rule' }],
      referenceSystem: [],
      defaultCondition: []
    });
    fixture.detectChanges();
    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="ruleType"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.body.querySelector('.p-dropdown-panel.specification-detail-page__dropdown-panel') as HTMLElement;
    expect(panel).not.toBeNull();
    panel.style.setProperty('--gray-300', '#d1d5db');
    panel.style.setProperty('--border-radius', '6px');
    const items = panel.querySelector<HTMLElement>('.p-dropdown-items')!;
    const options = items.querySelectorAll<HTMLElement>('.p-dropdown-item');
    expect(panel.querySelector('.p-dropdown-header')).toBeNull();
    expect(options.length).toBe(2);
    expect(getComputedStyle(panel).borderTopWidth).toBe('1px');
    expect(getComputedStyle(items).paddingLeft).toBe('6px');
    expect(getComputedStyle(options[0]).marginBottom).toBe('2px');
    expect(getComputedStyle(options[0]).borderRadius).toBe('6px');
    expect(options[1].getBoundingClientRect().top - options[0].getBoundingClientRect().bottom).toBeCloseTo(4, 0);
  }));

  it('shows the current ID without inserting it in results and enables the dropdown after the first page', () => {
    fixture.detectChanges();
    component.startEditing();
    fixture.detectChanges();

    const dropdown = fixture.nativeElement.querySelector('p-dropdown[formControlName="securityDepartment"]') as HTMLElement;
    expect(dropdown.textContent).toContain('R&D');
    expect(component.form.controls.securityDepartment.value).toBe('R&D');
    expect(dropdown.querySelector('.p-dropdown')?.classList).toContain('p-disabled');

    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    expect(dropdown.querySelector('.p-dropdown')?.classList).not.toContain('p-disabled');
    expect(dropdown.textContent).toContain('R&D');
    expect(dropdown.textContent).not.toContain('0007');
    component.onDepartmentsLazyLoad({ first: 80, last: 120 });
    expect(facade.loadDepartments).toHaveBeenCalledWith(119);
    component.form.controls.securityDepartment.setValue('0007');
    fixture.detectChanges();
    expect(dropdown.textContent).toContain('0007');
  });

  it('shows fetched options on the first opening at the full control width', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const dropdown = fixture.debugElement.query(
      By.css('p-dropdown[formControlName="securityDepartment"]')
    ).componentInstance as Dropdown;
    expect(dropdown.disabled).toBeFalse();
    expect(dropdown.loading).toBeFalse();
    expect(dropdown.overlayVisible).toBeTrue();
    const panel = (fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.p-dropdown-panel')
      ?? document.body.querySelector<HTMLElement>('.p-dropdown-panel');
    expect(panel).not.toBeNull();
    expect(panel?.textContent).toContain('0007');
    panel!.style.setProperty('--gray-300', '#d1d5db');
    expect(getComputedStyle(panel!).borderTopWidth).toBe('1px');
    expect(getComputedStyle(panel!).borderTopColor).toBe('rgb(209, 213, 219)');
    expect(panel?.getBoundingClientRect().width).toBeGreaterThanOrEqual(
      control.getBoundingClientRect().width - 1
    );
  }));

  it('resizes only the department panel by dragging or arrow keys and retains the width on reopen', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007', description: 'A long description' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();
    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    const handle = panel.querySelector('.specification-detail-page__department-resize-handle') as HTMLButtonElement;
    const scroller = panel.querySelector('.p-scroller') as HTMLElement;
    const initialWidth = panel.getBoundingClientRect().width;
    const initialHeight = scroller.clientHeight;
    spyOn(handle, 'setPointerCapture');
    spyOn(handle, 'hasPointerCapture').and.returnValue(false);
    expect(handle.getAttribute('aria-label')).toContain('arrow keys');
    expect(getComputedStyle(handle).touchAction).toBe('none');

    handle.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerId: 2, clientX: 100 }));
    handle.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerId: 2, clientX: 180 }));
    const draggedWidth = Math.min(initialWidth + 80, window.innerWidth - 16);
    expect(panel.getBoundingClientRect().width).toBeCloseTo(draggedWidth, 0);
    expect(scroller.clientHeight).toBe(initialHeight);
    handle.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 2 }));
    handle.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerId: 2, clientX: 250 }));
    expect(panel.getBoundingClientRect().width).toBeCloseTo(draggedWidth, 0);

    handle.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true, cancelable: true }));
    expect(panel.getBoundingClientRect().width).toBeCloseTo(draggedWidth - 24, 0);
    handle.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true }));
    expect(panel.getBoundingClientRect().width).toBeCloseTo(draggedWidth, 0);

    handle.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerId: 3, clientX: 100 }));
    handle.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerId: 3, clientX: 4000 }));
    handle.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 3 }));
    const cappedWidth = panel.getBoundingClientRect().width;
    expect(cappedWidth).toBeLessThanOrEqual(window.innerWidth - 15);
    expect(panel.getBoundingClientRect().right).toBeLessThanOrEqual(window.innerWidth + 1);
    expect(scroller.clientHeight).toBe(initialHeight);

    control.click();
    fixture.detectChanges();
    tick(200);
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();
    const reopened = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    expect(reopened.getBoundingClientRect().width).toBeCloseTo(cappedWidth, 0);
  }));

  it('shows tooltips only for truncated IDs and descriptions in fixed-height columns', fakeAsync(() => {
    const longId = '0007-12345678901234567890';
    const fullDescription = 'Quality assurance department responsible for reviewing products and approving long specifications';
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([
      { value: longId, label: longId, description: fullDescription },
      { value: '0008', label: '0008', description: 'QA' }
    ]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    const rows = panel.querySelectorAll<HTMLElement>('.p-dropdown-item');
    const id = rows[0].querySelector<HTMLElement>('.specification-detail-page__department-id')!;
    const description = rows[0].querySelector<HTMLElement>('.specification-detail-page__department-description')!;
    expect(id.textContent?.trim()).toBe(longId);
    expect(id.clientWidth).toBeGreaterThanOrEqual(150);
    expect(id.scrollWidth).toBeGreaterThan(id.clientWidth);
    expect(description.textContent?.trim()).toBe(fullDescription);
    expect(getComputedStyle(description).whiteSpace).toBe('nowrap');
    expect(getComputedStyle(description).textOverflow).toBe('ellipsis');
    expect(description.scrollWidth).toBeGreaterThan(description.clientWidth);
    const shortId = rows[1].querySelector<HTMLElement>('.specification-detail-page__department-id')!;
    const shortDescription = rows[1].querySelector<HTMLElement>('.specification-detail-page__department-description')!;
    expect(shortId.scrollWidth).toBeLessThanOrEqual(shortId.clientWidth);
    expect(shortDescription.scrollWidth).toBeLessThanOrEqual(shortDescription.clientWidth);
    expect(rows[1].getBoundingClientRect().top - rows[0].getBoundingClientRect().top).toBeCloseTo(42, 0);

    shortId.dispatchEvent(new Event('mouseenter'));
    shortDescription.dispatchEvent(new Event('mouseenter'));
    tick(350);
    expect(document.body.querySelector('.p-tooltip')).toBeNull();

    id.dispatchEvent(new Event('mouseenter'));
    tick(350);
    expect(document.body.querySelector('.p-tooltip')?.textContent).toContain(longId);
    id.dispatchEvent(new Event('mouseleave'));
    expect(document.body.querySelector('.p-tooltip')).toBeNull();

    description.dispatchEvent(new Event('mouseenter'));
    tick(350);
    fixture.detectChanges();
    expect(document.body.querySelector('.p-tooltip')?.textContent).toContain(fullDescription);
    description.dispatchEvent(new Event('mouseleave'));
    shortDescription.dispatchEvent(new Event('mouseenter'));
    tick(350);
    expect(document.body.querySelector('.p-tooltip')).toBeNull();

    component.form.controls.securityDepartment.setValue(longId);
    fixture.detectChanges();
    expect(control.textContent).toContain(longId);
    expect(control.textContent).not.toContain(fullDescription);
  }));

  it('renders the initial unfiltered page in a sparse virtual list', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    const options = Array<{ value: string; label: string; disabled?: boolean }>(5000)
      .fill({ value: '', label: '', disabled: true });
    for (let index = 0; index < 40; index++) {
      const id = String(index).padStart(4, '0');
      options[index] = { value: id, label: id };
    }
    departmentOptionsSubject.next(options);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.querySelector('.p-dropdown-panel') as HTMLElement;
    expect(panel).not.toBeNull();
    expect(panel.textContent).toContain('0000');
    expect(panel.textContent).toContain('0001');
    expect(panel.getBoundingClientRect().width).toBeGreaterThanOrEqual(
      control.getBoundingClientRect().width - 1
    );
    panel.style.setProperty('--border-radius', '6px');
    const items = panel.querySelector<HTMLElement>('.p-dropdown-items')!;
    const firstOption = items.querySelector<HTMLElement>('.p-dropdown-item')!;
    const secondOption = items.querySelectorAll<HTMLElement>('.p-dropdown-item')[1];
    expect(getComputedStyle(items).paddingLeft).toBe('6px');
    expect(getComputedStyle(items).paddingTop).toBe('6px');
    expect(getComputedStyle(firstOption.parentElement!).height).toBe('42px');
    expect(getComputedStyle(firstOption).height).toBe('38px');
    expect(secondOption.getBoundingClientRect().top - firstOption.getBoundingClientRect().bottom).toBeCloseTo(4, 0);
    expect(secondOption.getBoundingClientRect().top - firstOption.getBoundingClientRect().top).toBeCloseTo(42, 0);
    expect(getComputedStyle(firstOption).borderRadius).toBe('6px');
    expect(getComputedStyle(firstOption).marginTop).toBe('2px');
    expect(getComputedStyle(firstOption).marginBottom).toBe('2px');
    expect(getComputedStyle(firstOption).boxShadow).toBe('none');
    firstOption.classList.add('p-highlight', 'p-focus');
    expect(getComputedStyle(firstOption).borderRadius).toBe('6px');
    expect(getComputedStyle(firstOption).boxShadow).toBe('none');
    const dropdown = fixture.debugElement.query(
      By.css('p-dropdown[formControlName="securityDepartment"]')
    ).componentInstance as Dropdown;
    expect(dropdown.virtualScrollItemSize).toBe(42);
  }));

  it('resets a scrolled list only when replacement search results arrive', async () => {
    fixture.detectChanges();
    component.startEditing();
    const initialOptions = Array.from({ length: 5000 }, (_, index) => ({
      value: `ITEM-${index}`, label: `ITEM-${index}`
    }));
    departmentOptionsSubject.next(initialOptions);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    const panel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    const scroller = panel.querySelector<HTMLElement>('.p-scroller')!;
    const initialHeight = panel.getBoundingClientRect().height;
    scroller.scrollTop = 420;
    scroller.dispatchEvent(new Event('scroll'));
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 50));
    expect(scroller.scrollTop).toBe(420);
    departmentOptionsSubject.next([...initialOptions]);
    fixture.detectChanges();
    expect(scroller.scrollTop).toBe(420);

    const filter = panel.querySelector('input[aria-label="Search Security Departments"]') as HTMLInputElement;
    filter.value = 'ITEM';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    departmentSearchLoadingSubject.next(true);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 475));
    expect(scroller.scrollTop).toBe(420);
    expect(panel.textContent).toContain('ITEM-6');

    departmentOptionsSubject.next(Array.from({ length: 15 }, (_, index) => ({
      value: `ITEM-${index}`, label: `ITEM-${index}`
    })));
    departmentSearchLoadingSubject.next(false);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    expect(scroller.scrollTop).toBeLessThanOrEqual(6);
    expect(scroller.clientHeight).toBe(200);
    expect(panel.getBoundingClientRect().height).toBeCloseTo(initialHeight, 0);

    scroller.scrollTop = 84;
    scroller.dispatchEvent(new Event('scroll'));
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 50));
    filter.value = 'NEW';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    departmentSearchLoadingSubject.next(true);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 475));
    expect(scroller.scrollTop).toBe(84);
    departmentOptionsSubject.next(Array.from({ length: 15 }, (_, index) => ({
      value: `NEW-${index}`, label: `NEW-${index}`
    })));
    departmentSearchLoadingSubject.next(false);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    expect(scroller.scrollTop).toBeLessThanOrEqual(6);
    expect(scroller.clientHeight).toBe(200);
    expect(panel.textContent).toContain('NEW-0');
  });

  it('caps the department list height when searching and clearing without scrolling', async () => {
    fixture.detectChanges();
    component.startEditing();
    const initialOptions = Array.from({ length: 5000 }, (_, index) => ({
      value: `ITEM-${index}`, label: `ITEM-${index}`
    }));
    departmentOptionsSubject.next(initialOptions);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    const panel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    const scroller = panel.querySelector<HTMLElement>('.p-scroller')!;
    const initialHeight = panel.getBoundingClientRect().height;
    expect(scroller.clientHeight).toBe(200);

    const filter = panel.querySelector('input[aria-label="Search Security Departments"]') as HTMLInputElement;
    filter.value = 'adv';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    departmentSearchLoadingSubject.next(true);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 475));
    departmentOptionsSubject.next(Array.from({ length: 6 }, (_, index) => ({
      value: `ADV-${index}`, label: `ADV-${index}`
    })));
    departmentSearchLoadingSubject.next(false);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    expect(scroller.clientHeight).toBeLessThanOrEqual(200);
    expect(panel.getBoundingClientRect().height).toBeLessThanOrEqual(initialHeight + 1);

    const clear = panel.querySelector<HTMLButtonElement>('.specification-detail-page__department-clear')!;
    clear.click();
    departmentSearchLoadingSubject.next(true);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 475));
    departmentOptionsSubject.next(initialOptions);
    departmentSearchLoadingSubject.next(false);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    expect(filter.value).toBe('');
    expect(scroller.clientHeight).toBeLessThanOrEqual(200);
    expect(panel.getBoundingClientRect().height).toBeLessThanOrEqual(initialHeight + 1);
    expect(scroller.scrollHeight).toBeGreaterThan(scroller.clientHeight);
    scroller.scrollTop = 420;
    scroller.dispatchEvent(new Event('scroll'));
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 50));
    expect(scroller.scrollTop).toBe(420);
  });

  it('keeps an upward-opening panel adjacent to its control as remote results shrink and grow', async () => {
    fixture.detectChanges();
    component.startEditing();
    const initialOptions = Array.from({ length: 6 }, (_, index) => ({
      value: `ITEM-${index}`, label: `ITEM-${index}`
    }));
    departmentOptionsSubject.next(initialOptions);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const host = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"]'
    ) as HTMLElement;
    host.style.position = 'fixed';
    host.style.top = `${window.innerHeight - 55}px`;
    host.style.left = '20px';
    host.style.width = '320px';
    fixture.detectChanges();

    const control = host.querySelector('.p-dropdown') as HTMLElement;
    control.click();
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    fixture.detectChanges();
    const panel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    const initialHeight = panel.getBoundingClientRect().height;
    expect(initialHeight).toBeGreaterThan(0);
    const gap = 4;
    expect(panel.classList).toContain('specification-detail-page__dropdown-panel--above');
    expect(control.getBoundingClientRect().top - panel.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);

    const filter = panel.querySelector('input[aria-label="Search Security Departments"]') as HTMLInputElement;
    filter.value = 'ITEM-1';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 475));
    departmentOptionsSubject.next([{ value: 'ITEM-1', label: 'ITEM-1' }]);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 100));
    const shortHeight = panel.getBoundingClientRect().height;
    expect(shortHeight).toBeLessThan(initialHeight);
    expect(control.getBoundingClientRect().top - panel.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);

    departmentOptionsSubject.next(initialOptions);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 100));
    expect(panel.getBoundingClientRect().height).toBeGreaterThan(shortHeight);
    expect(control.getBoundingClientRect().top - panel.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);

    departmentOptionsSubject.next([]);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 100));
    expect(panel.textContent).toContain('No results found');
    expect(control.getBoundingClientRect().top - panel.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);

    control.click();
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    host.style.top = '20px';
    departmentOptionsSubject.next(initialOptions);
    fixture.detectChanges();
    control.click();
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 200));
    fixture.detectChanges();
    const downwardPanel = document.body.querySelector('.specification-detail-page__department-panel') as HTMLElement;
    expect(downwardPanel.classList).not.toContain('specification-detail-page__dropdown-panel--above');
    expect(downwardPanel.getBoundingClientRect().top - control.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);
    departmentOptionsSubject.next([{ value: 'ITEM-1', label: 'ITEM-1' }]);
    fixture.detectChanges();
    await new Promise<void>((resolve) => setTimeout(resolve, 100));
    expect(downwardPanel.getBoundingClientRect().top - control.getBoundingClientRect().bottom).toBeCloseTo(gap, 0);
  });

  it('shows a full-width search with an icon and clears the server-side filter without closing the panel', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.body.querySelector('.p-dropdown-panel') as HTMLElement;
    const filter = panel.querySelector('input[aria-label="Search Security Departments"]') as HTMLInputElement;
    const clear = panel.querySelector('button[aria-label="Clear Security Department search"]') as HTMLButtonElement;
    expect(panel.classList).toContain('specification-detail-page__department-panel');
    expect(getComputedStyle(panel.querySelector('.p-dropdown-header')!).backgroundColor)
      .toBe(getComputedStyle(panel).backgroundColor);
    expect(getComputedStyle(panel.querySelector('.p-inputgroup-addon')!).backgroundColor)
      .toBe(getComputedStyle(panel).backgroundColor);
    expect(filter.closest('.p-inputgroup')).not.toBeNull();
    expect(filter.closest('.p-inputgroup')?.querySelector('.pi-search')).not.toBeNull();
    expect(clear.querySelector('.pi-times')).not.toBeNull();
    expect(clear.parentElement).toBe(filter.closest<HTMLElement>('.p-inputgroup.w-full'));
    expect(clear.previousElementSibling).toBe(filter);
    expect(clear.getBoundingClientRect().left).toBeCloseTo(filter.getBoundingClientRect().right, 0);
    panel.style.setProperty('--surface-100', '#f3f4f6');
    expect(getComputedStyle(clear).backgroundColor).toBe('rgb(243, 244, 246)');
    expect(getComputedStyle(clear).borderLeftWidth).toBe('0px');

    filter.value = 'prague';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    facade.loadDepartments.calls.reset();
    clear.click();
    fixture.detectChanges();
    tick(450);
    fixture.detectChanges();

    expect(filter.value).toBe('');
    expect(facade.searchDepartments).toHaveBeenCalledWith('prague');
    expect(facade.searchDepartments).toHaveBeenCalledWith('');
    expect(facade.loadDepartments).toHaveBeenCalledOnceWith(0);
    expect((fixture.debugElement.query(By.css('p-dropdown[formControlName="securityDepartment"]'))
      .componentInstance as Dropdown).overlayVisible).toBeTrue();
    expect(document.activeElement).toBe(filter);
  }));

  it('focuses the search input whenever the dropdown opens', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const firstFilter = document.body.querySelector(
      'input[aria-label="Search Security Departments"]'
    ) as HTMLInputElement;
    expect(document.activeElement).toBe(firstFilter);

    control.click();
    fixture.detectChanges();
    tick(200);
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const reopenedFilter = document.body.querySelector(
      'input[aria-label="Search Security Departments"]'
    ) as HTMLInputElement;
    expect(document.activeElement).toBe(reopenedFilter);
  }));

  it('restores the active server-side search in the filter after reopening the dropdown', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const filter = document.body.querySelector(
      'input[aria-label="Search Security Departments"]'
    ) as HTMLInputElement;
    filter.value = '111';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    tick(450);
    departmentOptionsSubject.next([{ value: '111', label: '111' }]);
    fixture.detectChanges();

    control.click();
    fixture.detectChanges();
    tick(200);
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const reopenedFilter = document.body.querySelector(
      'input[aria-label="Search Security Departments"]'
    ) as HTMLInputElement;
    expect(reopenedFilter).not.toBe(filter);
    expect(reopenedFilter.value).toBe('111');
    expect(document.body.querySelector('.p-dropdown-panel')?.textContent).toContain('111');
    expect(facade.searchDepartments).toHaveBeenCalledWith('111');
    expect(facade.searchDepartments).not.toHaveBeenCalledWith('');

    (document.body.querySelector(
      'button[aria-label="Clear Security Department search"]'
    ) as HTMLButtonElement).click();
    fixture.detectChanges();
    tick(450);
    control.click();
    fixture.detectChanges();
    tick(200);
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    expect((document.body.querySelector(
      'input[aria-label="Search Security Departments"]'
    ) as HTMLInputElement).value).toBe('');
  }));

  it('keeps previous results visible beneath a loading mask until the new search completes', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    departmentOptionsSubject.next([{ value: '0007', label: '0007' }]);
    departmentReadySubject.next(true);
    fixture.detectChanges();

    const control = fixture.nativeElement.querySelector(
      'p-dropdown[formControlName="securityDepartment"] .p-dropdown'
    ) as HTMLElement;
    control.click();
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();

    const panel = document.body.querySelector('.p-dropdown-panel') as HTMLElement;
    const filter = panel.querySelector('input[aria-label="Search Security Departments"]') as HTMLInputElement;
    facade.loadDepartments.calls.reset();
    filter.value = '111';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();

    expect(panel.textContent).toContain('0007');
    expect(panel.classList).toContain('specification-detail-page__department-panel--searching');
    expect(panel.querySelector('.p-dropdown-empty-message')).toBeNull();
    expect(panel.querySelector('[role="status"]')?.textContent).toContain('Loading departments...');
    const listWrapper = panel.querySelector('.p-dropdown-items-wrapper') as HTMLElement;
    expect(getComputedStyle(listWrapper, '::before').opacity).toBe('0.7');
    expect(getComputedStyle(listWrapper, '::after').animationName).toContain('specification-department-spin');
    tick(449);
    expect(facade.loadDepartments).not.toHaveBeenCalled();

    tick(1);
    departmentSearchLoadingSubject.next(true);
    departmentLoadingSubject.next(true);
    fixture.detectChanges();
    expect(facade.loadDepartments).toHaveBeenCalledOnceWith(0);
    expect(panel.textContent).toContain('0007');
    expect(panel.classList).toContain('specification-detail-page__department-panel--searching');

    departmentOptionsSubject.next([{ value: '111', label: '111' }]);
    departmentSearchLoadingSubject.next(false);
    departmentLoadingSubject.next(false);
    fixture.detectChanges();
    expect(panel.textContent).toContain('111');
    expect(panel.textContent).not.toContain('0007');
    expect(panel.classList).not.toContain('specification-detail-page__department-panel--searching');
    expect(panel.querySelector('.p-dropdown-empty-message')).toBeNull();

    filter.value = 'missing';
    filter.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    expect(panel.textContent).toContain('111');
    expect(panel.textContent).not.toContain('No results found');
    tick(450);
    departmentSearchLoadingSubject.next(true);
    departmentOptionsSubject.next([]);
    departmentSearchLoadingSubject.next(false);
    fixture.detectChanges();
    expect(panel.textContent).toContain('No results found');
    expect(panel.textContent).not.toContain('Loading departments...');
  }));

  it('debounces search, blocks lazy requests while typing, and resets the backend offset', fakeAsync(() => {
    fixture.detectChanges();
    component.startEditing();
    component.onDepartmentSearch('Pra');
    component.onDepartmentsLazyLoad({ first: 80, last: 120 });
    component.onDepartmentSearch('Prague');
    tick(449);
    expect(facade.loadDepartments).not.toHaveBeenCalled();
    expect(facade.searchDepartments).toHaveBeenCalledWith('Prague');
    tick(1);
    expect(facade.loadDepartments).toHaveBeenCalledOnceWith(0);
  }));

  it('toggles the local view density between Standard and Compact', () => {
    fixture.detectChanges();

    const detailPage = fixture.nativeElement.querySelector('main') as HTMLElement;
    const densityButton = fixture.nativeElement.querySelector(
      '[data-testid="toggle-density"]'
    ) as HTMLButtonElement;

    expect(component.isCompact()).toBeFalse();
    expect(detailPage.classList).not.toContain('specification-detail-page--compact');
    expect(densityButton.textContent).toContain('Compact');
    expect(densityButton.getAttribute('aria-pressed')).toBe('false');

    densityButton.click();
    fixture.detectChanges();

    expect(component.isCompact()).toBeTrue();
    expect(detailPage.classList).toContain('specification-detail-page--compact');
    expect(densityButton.textContent).toContain('Standard');
    expect(densityButton.getAttribute('aria-pressed')).toBe('true');

    densityButton.click();
    fixture.detectChanges();

    expect(component.isCompact()).toBeFalse();
    expect(detailPage.classList).not.toContain('specification-detail-page--compact');
  });

  it('uses the status map in the header and renders null values safely', () => {
    detailSubject.next({
      ...detail,
      specDescription: null,
      specVersionStatus: null,
      specUsage: null,
      createBy: null,
      modBy: null
    });
    fixture.detectChanges();

    const versionTag = fixture.nativeElement.querySelector('[data-testid="version-tag"]') as HTMLElement;
    const statusTag = fixture.nativeElement.querySelector('[data-testid="status-tag"]') as HTMLElement;

    expect(versionTag.textContent).toContain('Version 2.0');
    expect(statusTag.textContent).toContain('—');
    expect(fixture.nativeElement.textContent).toContain('—');
  });

  it('renders the backend status label rather than its technical value in the header', () => {
    detailSubject.next({
      ...detail,
      specVersionStatus: { value: 'B', label: 'Blocked' }
    });
    fixture.detectChanges();

    const statusTag = fixture.nativeElement.querySelector('[data-testid="status-tag"]') as HTMLElement;

    expect(statusTag.textContent).toContain('Blocked');
    expect(statusTag.textContent?.trim()).not.toBe('B');
  });

  it('cancels local editing and resets the form and edit state for a new detail result without persistence', () => {
    fixture.detectChanges();
    component.startEditing();
    component.form.controls.specDescription.setValue('Unpersisted local edit');
    component.cancelEditing();

    expect(component.isEditing()).toBeFalse();
    expect(component.form.controls.specDescription.value).toBe('Chocolate flavour specification');

    component.startEditing();
    component.form.controls.specDescription.setValue('Unpersisted local edit');

    detailSubject.next({ ...detail, specDescription: 'Replacement specification' });
    fixture.detectChanges();

    expect(component.isEditing()).toBeFalse();
    expect(component.form.controls.specDescription.value).toBe('Replacement specification');
    expect(facade.load).toHaveBeenCalledTimes(1);
    expect(fixture.nativeElement.textContent).not.toContain('Save');
    expect(fixture.nativeElement.textContent).not.toContain('Copy');
  });

  it('retains loading and no-data statuses', () => {
    detailSubject.next(null);
    loadingSubject.next(true);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Loading specification details...');

    loadingSubject.next(false);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('No specification details are available.');
  });

  it('logs out and returns early without reading route parameters when unauthenticated', () => {
    productService.token = null;
    fixture = TestBed.createComponent(SpecificationDetailPageComponent);
    fixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(router.navigate).toHaveBeenCalledWith(['/']);
    expect(facade.load).not.toHaveBeenCalled();
  });

  it('offers Edit only for P while allowing version creation for every status', () => {
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="edit-details"]')).not.toBeNull();
    for (const status of ['A', 'C', 'E', 'X', '', 'p', null]) {
      detailSubject.next({ ...detail, specVersionStatus: status === null ? null : { value: status, label: 'Provisional' } });
      fixture.detectChanges();
      expect(fixture.nativeElement.querySelector('[data-testid="edit-details"]')).toBeNull();
      expect(fixture.nativeElement.querySelector('[data-testid="create-new-version"]')).not.toBeNull();
      component.startEditing();
      expect(component.isEditing()).toBeFalse();
      component.saveEditing();
      expect(facade.save).not.toHaveBeenCalled();
    }
  });

  it('saves raw form values only when persisted fields changed and preserves local-only controls', () => {
    fixture.detectChanges();
    component.startEditing();
    fixture.detectChanges();
    const button = fixture.nativeElement.querySelector('[data-testid="save-details"] button') as HTMLButtonElement;
    expect(button.disabled).toBeTrue();
    component.form.controls.restricted.setValue(true);
    component.form.controls.effectiveDate.setValue(new Date(2030, 0, 1));
    component.form.controls.atsExpirationDate.setValue(new Date(2031, 0, 1));
    fixture.detectChanges();
    expect(button.disabled).toBeTrue();
    component.saveEditing();
    expect(facade.save).not.toHaveBeenCalled();
    component.form.controls.specDescription.setValue('Changed description');
    fixture.changeDetectorRef.markForCheck();
    fixture.detectChanges();
    expect(component.form.valid).toBeTrue();
    expect(component.canSave).toBeTrue();
    expect(button.disabled).toBeFalse();
    button.click();
    expect(facade.save).toHaveBeenCalledOnceWith(component.form.getRawValue());
    expect(component.isEditing()).toBeTrue();
    expect(fixture.nativeElement.querySelector('[data-testid="create-new-version"]')).toBeNull();
  });

  it('locks the form and cancel during saving, then returns to view mode after success', () => {
    fixture.detectChanges();
    component.startEditing();
    component.form.controls.specDescription.setValue('Changed');
    saveStateSubject.next({ saving: true, errorMessage: null, fieldErrors: {} });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('form')?.hasAttribute('inert')).toBeTrue();
    expect((fixture.nativeElement.querySelector('[data-testid="cancel-editing"] button') as HTMLButtonElement).disabled).toBeTrue();
    component.cancelEditing();
    expect(component.isEditing()).toBeTrue();
    component.saveEditing();
    expect(facade.save).not.toHaveBeenCalled();
    saveStateSubject.next({ saving: false, errorMessage: null, fieldErrors: {} });
    savedSubject.next();
    fixture.detectChanges();
    expect(component.isEditing()).toBeFalse();
  });

  it('retains edits on errors and connects server validation errors to the control', () => {
    fixture.detectChanges();
    component.startEditing();
    editOptionsSubject.next({ specUsage: [], ruleType: [], referenceSystem: [], defaultCondition: [{ value: 'Cold', label: 'Cold' }] });
    fixture.detectChanges();
    component.form.controls.defaultCondition.setValue('Unknown');
    component.form.controls.referenceKey.setValue('Changed');
    saveStateSubject.next({
      saving: false, errorMessage: 'Unknown or inactive option.', fieldErrors: { default_condition: 'Unknown or inactive option.' }
    });
    fixture.detectChanges();
    expect(component.isEditing()).toBeTrue();
    expect(component.form.controls.referenceKey.value).toBe('Changed');
    const input = fixture.nativeElement.querySelector('#default-condition') as HTMLInputElement;
    expect(input.getAttribute('aria-describedby')).toBe('default-condition-error');
    expect(input.getAttribute('aria-invalid')).toBe('true');
    expect(fixture.nativeElement.querySelector('#default-condition-error')?.textContent).toContain('Unknown or inactive');
    component.form.controls.defaultCondition.setValue('Cold');
    fixture.changeDetectorRef.markForCheck();
    fixture.detectChanges();
    expect(component.form.controls.defaultCondition.hasError('backend')).toBeFalse();
    expect(input.getAttribute('aria-invalid')).toBe('false');
  });

  it('shows length validation and does not save invalid changes', () => {
    fixture.detectChanges();
    component.startEditing();
    component.form.controls.specDescription.setValue('x'.repeat(256));
    component.saveEditing();
    fixture.detectChanges();
    expect(facade.save).not.toHaveBeenCalled();
    expect(fixture.nativeElement.querySelector('#spec-description-error')?.textContent).toContain('255 characters');
  });

  it('keeps confirmation, loading, error and success in the same version dialog with both success actions', fakeAsync(() => {
    fixture.detectChanges();
    (fixture.nativeElement.querySelector('[data-testid="create-new-version"] button') as HTMLButtonElement).click();
    expect(facade.openVersionDialog).toHaveBeenCalledTimes(1);
    const source = { specificationId: 'SPEC-123', specificationVersion: '2.0' };
    const created = { specificationId: 'SPEC-123', specificationVersion: 'new-beta' };
    versionDialogSubject.next({ phase: 'confirmation', source, created: null, errorMessage: null });
    fixture.detectChanges();
    tick(200);
    fixture.detectChanges();
    const dialog = fixture.nativeElement.querySelector('[data-testid="new-version-dialog"]') as HTMLElement;
    expect(document.activeElement).toBe(dialog.querySelector('[data-testid="confirm-create-version"] button'));
    expect(dialog.textContent).toContain('SPEC-123');
    expect(dialog.textContent).toContain('2.0');
    (dialog.querySelector('[data-testid="confirm-create-version"] button') as HTMLButtonElement).click();
    expect(facade.createVersion).toHaveBeenCalledTimes(1);
    versionDialogSubject.next({ phase: 'loading', source, created: null, errorMessage: null });
    fixture.detectChanges();
    expect(dialog.textContent).toContain('Creating the new version...');
    expect(document.activeElement).toBe(dialog.querySelector('[data-testid="version-operation-status"]'));
    expect((dialog.querySelector('[data-testid="confirm-create-version"] button') as HTMLButtonElement).disabled).toBeTrue();
    expect(dialog.querySelector('.p-dialog-header-close')).toBeNull();
    versionDialogSubject.next({ phase: 'error', source, created: null, errorMessage: 'Backend unavailable.' });
    fixture.detectChanges();
    expect(dialog.querySelector('[role="alert"]')?.textContent).toContain('Backend unavailable.');
    expect(document.activeElement).toBe(dialog.querySelector('[data-testid="close-version-error"] button'));
    versionDialogSubject.next({ phase: 'success', source, created, errorMessage: null });
    fixture.detectChanges();
    expect(dialog.textContent).toContain('new-beta');
    expect(dialog.textContent).toContain('has been created');
    expect(document.activeElement).toBe(dialog.querySelector('[data-testid="go-to-new-specification"] button'));
    (dialog.querySelector('[data-testid="stay-on-specification"] button') as HTMLButtonElement).click();
    expect(facade.closeVersionDialog).toHaveBeenCalled();
    expect(router.navigate).not.toHaveBeenCalled();
    (dialog.querySelector('[data-testid="go-to-new-specification"] button') as HTMLButtonElement).click();
    expect(router.navigate).toHaveBeenCalledWith(['/home/specification/details', 'SPEC-123', 'new-beta']);
    versionDialogSubject.next({ phase: 'closed', source: null, created: null, errorMessage: null });
    fixture.detectChanges();
    tick(200);
    expect(document.activeElement).toBe(fixture.nativeElement.querySelector('[data-testid="create-new-version"] button'));
  }));

  it('delegates route departure and warns the browser before abandoning a pending write', () => {
    fixture.detectChanges();
    facade.canLeave.and.returnValue(false);
    expect(component.canLeave()).toBeFalse();
    facade.canLeave.and.returnValue(true);
    expect(component.canLeave()).toBeTrue();
    const event = jasmine.createSpyObj<BeforeUnloadEvent>('BeforeUnloadEvent', ['preventDefault']);
    component.onBeforeUnload(event);
    expect(event.preventDefault).not.toHaveBeenCalled();
    saveStateSubject.next({ saving: true, errorMessage: null, fieldErrors: {} });
    component.onBeforeUnload(event);
    expect(event.preventDefault).toHaveBeenCalledTimes(1);
    saveStateSubject.next({ saving: false, errorMessage: null, fieldErrors: {} });
    versionDialogSubject.next({
      phase: 'loading', source: { specificationId: 'SPEC-123', specificationVersion: '2.0' },
      created: null, errorMessage: null
    });
    component.onBeforeUnload(event);
    expect(event.preventDefault).toHaveBeenCalledTimes(2);
    versionDialogSubject.next({ phase: 'closed', source: null, created: null, errorMessage: null });
    component.onBeforeUnload(event);
    expect(event.preventDefault).toHaveBeenCalledTimes(2);
  });
});
