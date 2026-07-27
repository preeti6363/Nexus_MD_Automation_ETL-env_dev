import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { BehaviorSubject, EMPTY, Observable, of } from 'rxjs';

import { ColumnManagerFacade } from '../../facade/column-manager.facade';
import { ColumnManagerVm } from '../../models/column-manager.models';
import { ColumnManagerListComponent } from '../column-manager-list/column-manager-list.component';
import { ColumnManagerDialogComponent } from './column-manager-dialog.component';

const INITIAL_VM: ColumnManagerVm = {
  tableId: 'home.previousRuns',
  tableLabel: 'Previous runs',
  columns: [
    { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
    { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
    { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
  ],
  loading: false,
  saving: false,
  dirty: false,
  errorMessage: null,
  canSave: false
};

describe('ColumnManagerDialogComponent', () => {
  let fixture: ComponentFixture<ColumnManagerDialogComponent>;
  let component: ColumnManagerDialogComponent;
  let facade: jasmine.SpyObj<ColumnManagerFacade>;
  let vmSubject: BehaviorSubject<ColumnManagerVm>;

  beforeEach(async () => {
    vmSubject = new BehaviorSubject<ColumnManagerVm>(INITIAL_VM);
    facade = jasmine.createSpyObj<ColumnManagerFacade>('ColumnManagerFacade', [
      'init',
      'reorder',
      'toggleVisibility',
      'save',
      'reset',
      'clearError'
    ], {
      vm$: vmSubject.asObservable()
    });
    facade.save.and.returnValue(of({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    }));
    facade.reset.and.returnValue(of({
      tableId: 'home.previousRuns',
      columns: INITIAL_VM.columns
    }));

    await TestBed.configureTestingModule({
      imports: [NoopAnimationsModule, ColumnManagerDialogComponent],
      providers: []
    })
      .overrideComponent(ColumnManagerDialogComponent, {
        set: {
          providers: [{ provide: ColumnManagerFacade, useValue: facade }]
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(ColumnManagerDialogComponent);
    component = fixture.componentInstance;
    fixture.componentRef.setInput('visible', true);
    fixture.componentRef.setInput('tableId', 'home.previousRuns');
    fixture.componentRef.setInput('tableLabel', 'Previous runs');
    fixture.componentRef.setInput('columns', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);
    fixture.componentRef.setInput('dialogMaxHeight', 'calc(100vh - 3rem)');
  });

  it('initializes facade with dialog data and renders a single columns list', () => {
    fixture.detectChanges();

    expect(facade.init).toHaveBeenCalledWith({
      tableId: 'home.previousRuns',
      tableLabel: 'Previous runs',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });

    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('.column-manager-dialog__title')?.textContent).toContain('Previous runs');
    expect(host.querySelector('.column-manager-dialog__subtitle')?.textContent).toContain('Manage column order and visibility.');
    expect(host.querySelectorAll('app-column-manager-list').length).toBe(1);
    expect(host.textContent).toContain('Columns');
    expect(host.textContent).not.toContain('Hidden columns');
    expect(host.textContent).not.toContain('Active columns');

    const listDebugElement = fixture.debugElement.query(By.directive(ColumnManagerListComponent));
    const listComponent = listDebugElement.componentInstance as ColumnManagerListComponent;
    expect(listComponent.columns).toBe(INITIAL_VM.columns);
    expect('listType' in listComponent).toBeFalse();
    expect('connectedListId' in listComponent).toBeFalse();
    expect('connectedListType' in listComponent).toBeFalse();
  });

  it('delegates drop reorder to facade using single-list indexes', () => {
    fixture.detectChanges();

    component.onDropRequested({
      previousIndex: 1,
      currentIndex: 0
    });

    expect(facade.reorder).toHaveBeenCalledWith(1, 0);
  });

  it('delegates drop indexes directly when a hidden item is in the middle of vm.columns', () => {
    fixture.detectChanges();

    component.onDropRequested({
      previousIndex: 2,
      currentIndex: 0
    });

    expect(facade.reorder).toHaveBeenCalledWith(2, 0);
  });

  it('delegates visibility toggle action to facade', () => {
    fixture.detectChanges();

    component.onVisibilityToggleRequested({ index: 0 });

    expect(facade.toggleVisibility).toHaveBeenCalledWith(0);
    expect('onMoveUpRequested' in component).toBeFalse();
    expect('onMoveDownRequested' in component).toBeFalse();
  });

  it('closes dialog with save result', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    component.saved.subscribe(savedSpy);
    component.visibleChange.subscribe(visibleChangeSpy);
    component.closed.subscribe(closedSpy);

    fixture.detectChanges();

    component.onSave();

    expect(facade.save).toHaveBeenCalled();
    expect(savedSpy).toHaveBeenCalledWith({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
    expect(visibleChangeSpy).toHaveBeenCalledWith(false);
    expect(closedSpy).toHaveBeenCalled();
  });

  it('closes after successful save even when facade is still reporting saving state', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    const saveResult = {
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    };
    facade.save.and.returnValue(new Observable((subscriber) => {
      vmSubject.next({
        ...INITIAL_VM,
        saving: true
      });
      subscriber.next(saveResult);
      subscriber.complete();
    }));
    component.saved.subscribe(savedSpy);
    component.visibleChange.subscribe(visibleChangeSpy);
    component.closed.subscribe(closedSpy);

    fixture.detectChanges();
    component.onSave();

    expect(savedSpy).toHaveBeenCalledWith(saveResult);
    expect(visibleChangeSpy).toHaveBeenCalledWith(false);
    expect(closedSpy).toHaveBeenCalled();
    expect(component.visible).toBe(false);
  });

  it('keeps dialog open when save does not emit a successful result', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    facade.save.and.returnValue(EMPTY);
    component.saved.subscribe(savedSpy);
    component.visibleChange.subscribe(visibleChangeSpy);
    component.closed.subscribe(closedSpy);

    fixture.detectChanges();
    component.onSave();

    expect(savedSpy).not.toHaveBeenCalled();
    expect(visibleChangeSpy).not.toHaveBeenCalledWith(false);
    expect(closedSpy).not.toHaveBeenCalled();
    expect(component.visible).toBe(true);
  });

  it('emits reset result through saved output before closing the dialog', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    const eventOrder: string[] = [];
    component.saved.subscribe((result) => {
      eventOrder.push('saved');
      savedSpy(result);
    });
    component.visibleChange.subscribe((visible) => {
      eventOrder.push(`visible:${visible}`);
      visibleChangeSpy(visible);
    });
    component.closed.subscribe(closedSpy);

    fixture.detectChanges();
    component.onReset();

    expect(facade.reset).toHaveBeenCalled();
    expect(savedSpy).toHaveBeenCalledWith({
      tableId: 'home.previousRuns',
      columns: INITIAL_VM.columns
    });
    expect(visibleChangeSpy).toHaveBeenCalledWith(false);
    expect(eventOrder).toEqual(['saved', 'visible:false']);
    expect(closedSpy).toHaveBeenCalled();
    expect(component.visible).toBe(false);
  });

  it('emits close events on cancel and direct visibility change', () => {
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    component.visibleChange.subscribe(visibleChangeSpy);
    component.closed.subscribe(closedSpy);

    fixture.detectChanges();
    component.onCancel();
    component.onVisibleChange(true);

    expect(visibleChangeSpy.calls.allArgs()).toEqual([[false], [true]]);
    expect(closedSpy).toHaveBeenCalledTimes(1);
    expect(component.visible).toBe(true);
  });

  it('blocks closing while save or load workflow is busy', () => {
    const visibleChangeSpy = jasmine.createSpy('visibleChangeSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    component.visibleChange.subscribe(visibleChangeSpy);
    component.closed.subscribe(closedSpy);

    vmSubject.next({
      ...INITIAL_VM,
      saving: true
    });
    fixture.detectChanges();

    component.onVisibleChange(false);

    expect(component.isBusy).toBe(true);
    expect(component.visible).toBe(true);
    expect(visibleChangeSpy).toHaveBeenCalledWith(true);
    expect(closedSpy).not.toHaveBeenCalled();

    vmSubject.next({
      ...INITIAL_VM,
      loading: true
    });
    fixture.detectChanges();

    expect(component.isBusy).toBe(true);
  });

  it('binds busy state to dialog close controls', () => {
    vmSubject.next({
      ...INITIAL_VM,
      saving: true
    });
    fixture.detectChanges();

    const dialog = fixture.nativeElement.querySelector('p-dialog');
    const cancelButton = Array.from(fixture.nativeElement.querySelectorAll('p-button'))
      .find((element: Element) => element.getAttribute('ng-reflect-label') === 'Cancel') as HTMLElement | undefined;

    expect(component.isBusy).toBe(true);
    expect(dialog?.getAttribute('ng-reflect-closable')).toBe('false');
    expect(dialog?.getAttribute('ng-reflect-close-on-escape')).toBe('false');
    expect(cancelButton?.getAttribute('ng-reflect-disabled')).toBe('true');
  });

  it('shows error message from vm and allows dismissing it', () => {
    vmSubject.next({
      ...INITIAL_VM,
      errorMessage: 'Failed to save column configuration',
      canSave: true
    });
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('.column-manager-dialog__error')?.textContent).toContain('Failed to save column configuration');

    component.onDismissError();
    expect(facade.clearError).toHaveBeenCalled();
  });

  it('passes configured max height to p-dialog style', () => {
    fixture.detectChanges();

    expect(component.dialogStyle['--column-manager-dialog-max-height']).toBe('calc(100vh - 3rem)');
    expect(component.dialogStyle.width).toBe('36rem');
  });
});
