import { AsyncPipe } from '@angular/common';
import { AnimationEvent } from '@angular/animations';
import {
  AfterViewChecked, ChangeDetectionStrategy, Component, ElementRef, OnDestroy, OnInit, ViewChild, signal
} from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { ButtonModule } from 'primeng/button';
import { AutoFocusModule } from 'primeng/autofocus';
import { CalendarModule } from 'primeng/calendar';
import { Dropdown, DropdownModule } from 'primeng/dropdown';
import { DialogModule } from 'primeng/dialog';
import { DomHandler } from 'primeng/dom';
import { ScrollerLazyLoadEvent } from 'primeng/scroller';
import { InputSwitchModule } from 'primeng/inputswitch';
import { InputTextareaModule } from 'primeng/inputtextarea';
import { InputTextModule } from 'primeng/inputtext';
import { TabViewModule } from 'primeng/tabview';
import { TagModule } from 'primeng/tag';
import { TooltipModule } from 'primeng/tooltip';
import { combineLatest, Observable, Subject } from 'rxjs';
import { debounceTime, map, startWith, takeUntil, withLatestFrom } from 'rxjs/operators';

import {
  SpecificationDetail, SpecificationEditOptions, SpecificationIdentity, SpecificationLookupValue, SpecificationVersionDialogState
} from '../models/specification.model';
import { SpecificationEditRequestDto } from '../models/specification.dto';
import { buildSpecificationPatch } from '../utils/specification-edit.utils';
import { ProductService } from '../../services/product.service';
import { SpecificationContainerComponent } from '../components/layout/specification-container/specification-container.component';
import { SpecificationDetailDatePipe } from '../components/search/pipes/specification-detail-date.pipe';
import { SpecificationStatusPipe } from '../components/search/pipes/specification-status.pipe';
import { SpecificationDetailFacade } from '../facade/specification-detail.facade';
import { OverflowTooltipDirective } from './overflow-tooltip.directive';
import { InputDescriptionDirective } from './input-description.directive';

type SpecificationDetailFormControls = {
  specDescription: FormControl<string>;
  oosGenerating: FormControl<boolean>;
  specUsage: FormControl<string | null>;
  ruleType: FormControl<string | null>;
  defaultCondition: FormControl<string | null>;
  effectiveDate: FormControl<Date | null>;
  securityDepartment: FormControl<string | null>;
  referenceSystem: FormControl<string | null>;
  referenceKey: FormControl<string>;
  restricted: FormControl<boolean>;
  atsNumber: FormControl<string>;
  atsExpirationDate: FormControl<Date | null>;
};

const EDIT_FIELD_CONTROLS = {
  spec_description: 'specDescription',
  oos_generating: 'oosGenerating',
  spec_usage: 'specUsage',
  rule_type: 'ruleType',
  default_condition: 'defaultCondition',
  security_department: 'securityDepartment',
  reference_system: 'referenceSystem',
  reference_key: 'referenceKey',
  ats_number: 'atsNumber'
} as const satisfies Record<keyof SpecificationEditRequestDto, keyof SpecificationDetailFormControls>;

@Component({
  selector: 'app-specification-detail-page',
  standalone: true,
  imports: [
    AsyncPipe,
    ReactiveFormsModule,
    AutoFocusModule,
    ButtonModule,
    CalendarModule,
    DialogModule,
    DropdownModule,
    InputSwitchModule,
    InputTextareaModule,
    InputTextModule,
    InputDescriptionDirective,
    OverflowTooltipDirective,
    TabViewModule,
    TagModule,
    TooltipModule,
    SpecificationContainerComponent,
    SpecificationDetailDatePipe,
    SpecificationStatusPipe
  ],
  providers: [SpecificationDetailFacade],
  templateUrl: './specification-detail-page.component.html',
  styleUrls: ['./specification-detail-page.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:beforeunload)': 'onBeforeUnload($event)' }
})
export class SpecificationDetailPageComponent implements OnInit, OnDestroy, AfterViewChecked {
  @ViewChild('versionDialog', { read: ElementRef })
  private versionDialog?: ElementRef<HTMLElement>;
  @ViewChild('versionOpener', { read: ElementRef })
  private versionOpener?: ElementRef<HTMLElement>;
  private versionPhase: SpecificationVersionDialogState['phase'] = 'closed';
  private focusedVersionPhase: SpecificationVersionDialogState['phase'] = 'closed';
  @ViewChild('departmentDropdown', { read: ElementRef })
  private departmentDropdown?: ElementRef<HTMLElement>;
  @ViewChild('departmentDropdown')
  private departmentDropdownComponent?: Dropdown;
  private readonly destroy$ = new Subject<void>();
  private readonly departmentSearch$ = new Subject<string>();
  private departmentPanelResizeObserver?: ResizeObserver;
  private departmentPanelWidth: number | null = null;
  private departmentResize: {
    pointerId: number;
    startX: number;
    startWidth: number;
    panel: HTMLElement;
    handle: HTMLElement;
  } | null = null;
  private currentDetail: SpecificationDetail | null = null;
  currentDepartmentSearch = '';

  readonly isEditing = signal(false);
  readonly isSaving = signal(false);
  readonly isCompact = signal(false);
  readonly departmentSearchPending = signal(false);
  readonly departmentVirtualScrollItemSize = 42;
  readonly departmentPanelStyle = { '--department-item-size': `${this.departmentVirtualScrollItemSize}px` };
  readonly departmentVirtualScrollOptions = {
    lazy: true,
    onLazyLoad: (event: ScrollerLazyLoadEvent) => this.onDepartmentsLazyLoad(event)
  };

  readonly form = new FormGroup<SpecificationDetailFormControls>({
    specDescription: new FormControl('', { nonNullable: true, validators: Validators.maxLength(255) }),
    oosGenerating: new FormControl(false, { nonNullable: true }),
    specUsage: new FormControl<string | null>(null),
    ruleType: new FormControl<string | null>(null, Validators.required),
    defaultCondition: new FormControl<string | null>(null),
    effectiveDate: new FormControl<Date | null>(null),
    securityDepartment: new FormControl<string | null>('', Validators.maxLength(40)),
    referenceSystem: new FormControl<string | null>(null),
    referenceKey: new FormControl('', { nonNullable: true, validators: Validators.maxLength(80) }),
    restricted: new FormControl(false, { nonNullable: true }),
    atsNumber: new FormControl('', { nonNullable: true, validators: Validators.maxLength(40) }),
    atsExpirationDate: new FormControl<Date | null>(null)
  });

  readonly vm$ = combineLatest([
    this.specificationDetailFacade.detail$,
    this.specificationDetailFacade.loading$,
    this.specificationDetailFacade.departmentOptions$,
    this.specificationDetailFacade.departmentLoading$,
    this.specificationDetailFacade.departmentSearchLoading$,
    combineLatest([
      this.specificationDetailFacade.editOptions$,
      this.specificationDetailFacade.editOptionsLoading$,
      this.specificationDetailFacade.versionDialog$,
      this.specificationDetailFacade.saveState$,
      this.form.valueChanges.pipe(startWith(null))
    ])
  ]).pipe(
    map(([detail, loading, departmentOptions, departmentLoading, departmentSearchLoading,
      [editOptions, editOptionsLoading, versionDialog, saveState]]) =>
      ({ detail, loading, departmentOptions, departmentLoading, departmentSearchLoading,
        editOptions, editOptionsLoading, versionDialog, saveState }))
  );

  constructor(
    private readonly productService: ProductService,
    private readonly router: Router,
    private readonly route: ActivatedRoute,
    private readonly specificationDetailFacade: SpecificationDetailFacade
  ) {}

  ngOnInit(): void {
    if (!this.productService.token) {
      this.productService.logout();
      this.router.navigate(['/']);
      return;
    }

    this.specificationDetailFacade.detail$
      .pipe(takeUntil(this.destroy$))
      .subscribe((detail) => {
        this.currentDetail = detail;
        this.form.controls.securityDepartment.enable({ emitEvent: false });
        this.setEditOptionControls(null, true);
        this.resetForm(detail);
        this.isEditing.set(false);
      });

    this.specificationDetailFacade.editOptions$
      .pipe(takeUntil(this.destroy$))
      .subscribe((options) => {
        if (this.isEditing()) {
          this.setEditOptionControls(options);
        }
      });

    for (const controlName of Object.values(EDIT_FIELD_CONTROLS)) {
      const control = this.form.controls[controlName];
      const valueChanges: Observable<unknown> = control.valueChanges;
      valueChanges.pipe(takeUntil(this.destroy$)).subscribe(() => {
        if (control.hasError('backend')) {
          const errors = { ...control.errors };
          delete errors['backend'];
          control.setErrors(Object.keys(errors).length ? errors : null);
        }
      });
    }

    this.specificationDetailFacade.saveState$
      .pipe(takeUntil(this.destroy$))
      .subscribe((state) => {
        this.isSaving.set(state.saving);
        for (const field of Object.keys(EDIT_FIELD_CONTROLS) as (keyof SpecificationEditRequestDto)[]) {
          const control = this.form.controls[EDIT_FIELD_CONTROLS[field]];
          if (state.fieldErrors[field]) {
            control.setErrors({ ...control.errors, backend: state.fieldErrors[field] });
            control.markAsTouched();
          }
        }
      });
    this.specificationDetailFacade.saved$
      .pipe(takeUntil(this.destroy$))
      .subscribe(() => this.cancelEditing());

    this.specificationDetailFacade.versionDialog$
      .pipe(takeUntil(this.destroy$))
      .subscribe((state) => this.versionPhase = state.phase);

    this.specificationDetailFacade.departmentReady$
      .pipe(takeUntil(this.destroy$))
      .subscribe((ready) => {
        if (this.isEditing()) {
          if (ready) {
            this.form.controls.securityDepartment.enable({ emitEvent: false });
          } else {
            this.form.controls.securityDepartment.disable({ emitEvent: false });
          }
        }
      });

    this.specificationDetailFacade.departmentOptions$
      .pipe(
        withLatestFrom(this.specificationDetailFacade.departmentSearchLoading$),
        takeUntil(this.destroy$)
      )
      .subscribe(([, searchLoading]) => {
        if (searchLoading && this.isEditing()) {
          this.departmentDropdownComponent?.scroller?.scrollToIndex(0);
        }
      });

    this.departmentSearch$.pipe(
      debounceTime(450),
      takeUntil(this.destroy$)
    ).subscribe((search) => {
      if (this.isEditing() && search === this.currentDepartmentSearch) {
        this.departmentSearchPending.set(false);
        this.specificationDetailFacade.loadDepartments(0);
      }
    });

    this.route.paramMap
      .pipe(takeUntil(this.destroy$))
      .subscribe((params) => {
        this.specificationDetailFacade.load(
          params.get('specificationId'),
          params.get('specificationVersion')
        );
      });
  }

  startEditing(): void {
    if (!this.currentDetail || !this.isProvisional || this.isSaving()) {
      return;
    }

    this.currentDepartmentSearch = '';
    this.departmentSearchPending.set(false);
    this.form.controls.securityDepartment.disable({ emitEvent: false });
    this.setEditOptionControls(null);
    this.isEditing.set(true);
    this.specificationDetailFacade.openEditOptions();
    this.specificationDetailFacade.openDepartments();
  }

  cancelEditing(): void {
    if (this.isSaving()) {
      return;
    }
    this.disconnectDepartmentPanelResizeObserver();
    this.departmentSearchPending.set(false);
    this.isEditing.set(false);
    this.specificationDetailFacade.closeEditOptions();
    this.specificationDetailFacade.closeDepartments();
    this.form.controls.securityDepartment.enable({ emitEvent: false });
    this.setEditOptionControls(null, true);
    this.resetForm(this.currentDetail);
  }

  get isProvisional(): boolean {
    return this.currentDetail?.specVersionStatus?.value === 'P';
  }

  get canSave(): boolean {
    return !!this.currentDetail && this.isProvisional && this.isEditing() && this.form.valid &&
      !this.isSaving() && Object.keys(buildSpecificationPatch(this.currentDetail, this.form.getRawValue())).length > 0;
  }

  saveEditing(): void {
    this.form.markAllAsTouched();
    if (this.canSave) {
      this.disconnectDepartmentPanelResizeObserver();
      this.specificationDetailFacade.save(this.form.getRawValue());
    }
  }

  fieldError(field: keyof SpecificationEditRequestDto): string | null {
    const control = this.form.controls[EDIT_FIELD_CONTROLS[field]];
    if (!control.touched) {
      return null;
    }
    if (control.hasError('backend')) {
      return control.getError('backend');
    }
    if (control.hasError('required')) {
      return 'This field is required.';
    }
    if (control.hasError('maxlength')) {
      return `Use at most ${control.getError('maxlength').requiredLength} characters.`;
    }
    return null;
  }

  openVersionDialog(): void {
    if (!this.isEditing()) {
      this.specificationDetailFacade.openVersionDialog();
    }
  }

  closeVersionDialog(): void {
    this.specificationDetailFacade.closeVersionDialog();
  }

  confirmCreateVersion(): void {
    this.specificationDetailFacade.createVersion();
  }

  goToCreatedSpecification(created: SpecificationIdentity): void {
    this.router.navigate(['/home/specification/details', created.specificationId, created.specificationVersion]);
  }

  canLeave(): boolean {
    return this.specificationDetailFacade.canLeave();
  }

  onBeforeUnload(event: BeforeUnloadEvent): void {
    if (this.isSaving() || this.versionPhase === 'loading') {
      event.preventDefault();
      event.returnValue = '';
    }
  }

  ngAfterViewChecked(): void {
    if (this.versionPhase !== this.focusedVersionPhase) {
      this.focusVersionDialog();
    }
  }

  focusVersionDialog(): void {
    if (this.versionPhase === 'closed') {
      this.focusedVersionPhase = 'closed';
      return;
    }
    const selector = {
      confirmation: '[data-testid="confirm-create-version"] button',
      loading: '[data-testid="version-operation-status"]',
      success: '[data-testid="go-to-new-specification"] button',
      error: '[data-testid="close-version-error"] button'
    }[this.versionPhase];
    const target = this.versionDialog?.nativeElement.querySelector<HTMLElement>(selector);
    if (target) {
      target.focus();
      this.focusedVersionPhase = this.versionPhase;
    }
  }

  restoreVersionDialogFocus(): void {
    this.versionOpener?.nativeElement.querySelector<HTMLButtonElement>('button')?.focus();
  }

  onLookupDropdownShow(event: AnimationEvent): void {
    const panel = (event.element as HTMLElement).querySelector<HTMLElement>('.specification-detail-page__dropdown-panel');
    const overlay = panel?.closest<HTMLElement>('.p-overlay');
    if (!panel || !overlay) {
      throw new Error('Unable to position the specification dropdown panel.');
    }
    this.updateDropdownPanelSide(panel, overlay);
  }

  onDepartmentSearch(search: string): void {
    this.currentDepartmentSearch = search.trim();
    this.departmentSearchPending.set(true);
    this.specificationDetailFacade.searchDepartments(search);
    this.departmentSearch$.next(this.currentDepartmentSearch);
  }

  clearDepartmentSearch(input: HTMLInputElement): void {
    input.value = '';
    this.onDepartmentSearch('');
    input.focus();
  }

  onDepartmentsLazyLoad(event: ScrollerLazyLoadEvent): void {
    if (!this.isEditing() || this.departmentSearchPending()) {
      return;
    }
    this.specificationDetailFacade.loadDepartments(Math.max(event.first ?? 0, (event.last ?? 1) - 1));
  }

  onDepartmentDropdownShow(event: AnimationEvent): void {
    this.disconnectDepartmentPanelResizeObserver();
    const panel = (event.element as HTMLElement).querySelector<HTMLElement>('.specification-detail-page__department-panel');
    const overlay = panel?.closest<HTMLElement>('.p-overlay');
    const control = this.departmentDropdown?.nativeElement.querySelector<HTMLElement>('.p-dropdown');
    if (!panel || !overlay || !control) {
      throw new Error('Unable to observe the security department dropdown panel.');
    }

    if (this.departmentPanelWidth !== null) {
      this.resizeDepartmentPanel(panel, this.departmentPanelWidth);
    }
    this.updateDropdownPanelSide(panel, overlay);
    this.departmentPanelResizeObserver = new ResizeObserver(() => {
      if (overlay.isConnected) {
        DomHandler.alignOverlay(overlay, control, 'body');
        this.updateDropdownPanelSide(panel, overlay);
      }
    });
    this.departmentPanelResizeObserver.observe(panel);
  }

  disconnectDepartmentPanelResizeObserver(): void {
    this.stopDepartmentResize();
    this.departmentPanelResizeObserver?.disconnect();
    this.departmentPanelResizeObserver = undefined;
  }

  onDepartmentResizeStart(event: PointerEvent): void {
    if (event.button !== 0) {
      return;
    }
    const handle = event.currentTarget as HTMLElement;
    const panel = handle.closest<HTMLElement>('.specification-detail-page__department-panel');
    if (!panel) {
      throw new Error('Unable to resize the security department dropdown panel.');
    }
    this.departmentResize = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startWidth: panel.getBoundingClientRect().width,
      panel,
      handle
    };
    handle.setPointerCapture(event.pointerId);
    event.preventDefault();
    event.stopPropagation();
  }

  onDepartmentResizeMove(event: PointerEvent): void {
    const resize = this.departmentResize;
    if (!resize || resize.pointerId !== event.pointerId) {
      return;
    }
    this.resizeDepartmentPanel(resize.panel, resize.startWidth + event.clientX - resize.startX);
    event.stopPropagation();
  }

  onDepartmentResizeEnd(event: PointerEvent): void {
    if (this.departmentResize?.pointerId === event.pointerId) {
      this.stopDepartmentResize();
      event.stopPropagation();
    }
  }

  onDepartmentResizeKeydown(event: KeyboardEvent): void {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') {
      return;
    }
    const panel = (event.currentTarget as HTMLElement)
      .closest<HTMLElement>('.specification-detail-page__department-panel');
    if (!panel) {
      throw new Error('Unable to resize the security department dropdown panel.');
    }
    const direction = event.key === 'ArrowRight' ? 1 : -1;
    this.resizeDepartmentPanel(panel, panel.getBoundingClientRect().width + direction * 24);
    event.preventDefault();
    event.stopPropagation();
  }

  toggleDensity(): void {
    this.isCompact.update((isCompact) => !isCompact);
  }

  displayText(value: string | null | undefined): string {
    return value ?? '—';
  }

  displayLookup(value: SpecificationLookupValue | null | undefined): string {
    return value?.label ?? '—';
  }

  displayBoolean(value: boolean | null | undefined): string {
    if (value === null || value === undefined) {
      return '—';
    }

    return value ? 'Yes' : 'No';
  }

  ngOnDestroy(): void {
    this.disconnectDepartmentPanelResizeObserver();
    this.destroy$.next();
    this.destroy$.complete();
  }

  private updateDropdownPanelSide(panel: HTMLElement, overlay: HTMLElement): void {
    panel.classList.toggle(
      'specification-detail-page__dropdown-panel--above',
      overlay.style.transformOrigin.endsWith('bottom')
    );
  }

  private resizeDepartmentPanel(panel: HTMLElement, width: number): void {
    const overlay = panel.closest<HTMLElement>('.p-overlay');
    const control = this.departmentDropdown?.nativeElement.querySelector<HTMLElement>('.p-dropdown');
    if (!overlay || !control) {
      throw new Error('Unable to position the resized security department dropdown panel.');
    }
    const minimumWidth = Math.max(parseFloat(getComputedStyle(panel).minWidth), control.getBoundingClientRect().width);
    const maximumWidth = Math.max(minimumWidth, window.innerWidth - 16);
    this.departmentPanelWidth = Math.min(maximumWidth, Math.max(minimumWidth, width));
    panel.style.width = `${this.departmentPanelWidth}px`;
    DomHandler.alignOverlay(overlay, control, 'body');
    this.updateDropdownPanelSide(panel, overlay);
  }

  private stopDepartmentResize(): void {
    const resize = this.departmentResize;
    this.departmentResize = null;
    if (resize?.handle.hasPointerCapture(resize.pointerId)) {
      resize.handle.releasePointerCapture(resize.pointerId);
    }
  }

  private setEditOptionControls(options: SpecificationEditOptions | null, enableAll = false): void {
    for (const [control, available] of [
      [this.form.controls.specUsage, options?.specUsage.length],
      [this.form.controls.ruleType, options?.ruleType.length],
      [this.form.controls.referenceSystem, options?.referenceSystem.length],
      [this.form.controls.defaultCondition, options?.defaultCondition.length]
    ] as const) {
      if (enableAll || available) {
        control.enable({ emitEvent: false });
      } else {
        control.disable({ emitEvent: false });
      }
    }
  }

  private resetForm(detail: SpecificationDetail | null): void {
    this.form.reset({
      specDescription: detail?.specDescription ?? '',
      oosGenerating: detail?.oosGenerating ?? false,
      specUsage: detail?.specUsage?.value ?? null,
      ruleType: detail?.ruleType?.value ?? null,
      defaultCondition: detail?.defaultCondition ?? null,
      effectiveDate: this.toDate(detail?.effectiveDate),
      securityDepartment: detail?.securityDepartment ?? '',
      referenceSystem: detail?.referenceSystem ?? null,
      referenceKey: detail?.referenceKey ?? '',
      restricted: detail?.restricted ?? false,
      atsNumber: detail?.atsNumber ?? '',
      atsExpirationDate: this.toDate(detail?.atsExpirationDate)
    });
  }

  private toDate(value: string | null | undefined): Date | null {
    if (!value) {
      return null;
    }

    const [year, month, day] = value.slice(0, 10).split('-').map(Number);
    const date = new Date(year, month - 1, day);

    return Number.isNaN(date.getTime())
      || date.getFullYear() !== year
      || date.getMonth() !== month - 1
      || date.getDate() !== day
      ? null
      : date;
  }
}
