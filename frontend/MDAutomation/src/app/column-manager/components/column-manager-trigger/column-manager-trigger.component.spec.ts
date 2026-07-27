import { fakeAsync, ComponentFixture, TestBed, tick } from '@angular/core/testing';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { of } from 'rxjs';

import { ColumnManagerApiService } from '../../api/column-manager-api.service';
import { ToastService } from '../../../shared/toast/toast.service';
import { ColumnManagerTriggerComponent } from './column-manager-trigger.component';

describe('ColumnManagerTriggerComponent', () => {
  let fixture: ComponentFixture<ColumnManagerTriggerComponent>;
  let component: ColumnManagerTriggerComponent;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;

  beforeEach(async () => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', [
      'loadColumnConfig',
      'saveColumnConfig',
      'resetColumnConfig'
    ]);
    columnManagerApiService.loadColumnConfig.and.callFake((tableId, columns) => of({ tableId, columns }));
    columnManagerApiService.saveColumnConfig.and.returnValue(of({ tableId: 'home.previousRuns', columns: [] }));
    columnManagerApiService.resetColumnConfig.and.returnValue(of({ tableId: 'home.previousRuns', columns: [] }));

    await TestBed.configureTestingModule({
      imports: [NoopAnimationsModule, ColumnManagerTriggerComponent],
      providers: [
        {
          provide: ColumnManagerApiService,
          useValue: columnManagerApiService
        },
        {
          provide: ToastService,
          useValue: jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError'])
        }
      ]
    }).compileComponents();

    fixture = TestBed.createComponent(ColumnManagerTriggerComponent);
    component = fixture.componentInstance;
    fixture.componentRef.setInput('tableId', 'home.previousRuns');
    fixture.componentRef.setInput('tableLabel', 'Previous runs');
    fixture.componentRef.setInput('columns', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);
    fixture.componentRef.setInput('dialogMaxHeight', 'calc(100vh - 3rem)');
    fixture.detectChanges();
  });

  it('opens embedded column manager dialog with passed data', () => {
    component.openDialog();
    fixture.detectChanges();

    expect(component.visible).toBe(true);

    const dialog = fixture.nativeElement.querySelector('app-column-manager-dialog') as HTMLElement;
    expect(dialog).not.toBeNull();
    expect(component.dialogMaxHeight).toBe('calc(100vh - 3rem)');
  });

  it('shows hidden columns info when no columns are hidden', () => {
    fixture.componentRef.setInput('columns', [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
    ]);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const triggerButton = host.querySelector('button') as HTMLButtonElement;
    const hiddenCount = host.querySelector('.column-manager-trigger__hidden-count') as HTMLElement;

    expect(host.textContent).toContain('Manage columns');
    expect(hiddenCount).not.toBeNull();
    expect(hiddenCount.textContent?.trim()).toBe('(0 hidden columns)');
    expect(triggerButton.getAttribute('aria-label')).toBe('Manage columns, (0 hidden columns)');
    expect(component.hiddenColumnsCount).toBe(0);
  });

  it('shows hidden columns info with small text when one column is hidden', () => {
    fixture.componentRef.setInput('columns', [
      { name: 'status', label: 'Status', hidden: true, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
    ]);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const hiddenCount = host.querySelector('.column-manager-trigger__hidden-count') as HTMLElement;
    const mainRow = host.querySelector('.column-manager-trigger__main-row') as HTMLElement;

    expect(hiddenCount).not.toBeNull();
    expect(hiddenCount.textContent?.trim()).toBe('(1 hidden columns)');
    expect(mainRow.textContent).toContain('Manage columns');
    expect(mainRow.contains(hiddenCount)).toBeFalse();
    expect(component.hiddenColumnsCount).toBe(1);
  });

  it('shows hidden columns info for multiple hidden columns loaded from the API', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'home.previousRuns',
      columns: [
        { name: 'status', label: 'Status', hidden: true, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'createdAt', label: 'Created at', hidden: false, orderNum: 2 }
      ]
    }));

    fixture.componentRef.setInput('columns', [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 },
      { name: 'createdAt', label: 'Created at', hidden: false, orderNum: 2 }
    ]);
    fixture.detectChanges();

    const hiddenCount = (fixture.nativeElement as HTMLElement)
      .querySelector('.column-manager-trigger__hidden-count') as HTMLElement;

    expect(hiddenCount.textContent?.trim()).toBe('(2 hidden columns)');
    expect(component.hiddenColumnsCount).toBe(2);
  });

  it('updates hidden columns info after saved config is emitted from the dialog', () => {
    component.onDialogSaved({
      tableId: 'home.previousRuns',
      columns: [
        { name: 'status', label: 'Status', hidden: true, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ]
    });
    fixture.detectChanges();

    const hiddenCount = (fixture.nativeElement as HTMLElement)
      .querySelector('.column-manager-trigger__hidden-count') as HTMLElement;

    expect(hiddenCount.textContent?.trim()).toBe('(2 hidden columns)');
    expect(component.buttonAccessibleLabel).toBe('Manage columns, (2 hidden columns)');
  });

  it('emits saved config and closed event from embedded dialog callbacks', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    component.configSaved.subscribe(savedSpy);
    component.dialogClosed.subscribe(closedSpy);

    component.openDialog();
    component.onDialogSaved({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
    component.onDialogVisibleChange(false);

    expect(savedSpy).toHaveBeenCalledWith({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
    expect(closedSpy).toHaveBeenCalled();
    expect(component.visible).toBe(false);
  });

  it('emits reset result from embedded dialog through configSaved before close', () => {
    const savedSpy = jasmine.createSpy('savedSpy');
    const closedSpy = jasmine.createSpy('closedSpy');
    const eventOrder: string[] = [];
    component.configSaved.subscribe((result) => {
      eventOrder.push('saved');
      savedSpy(result);
    });
    component.dialogClosed.subscribe(() => {
      eventOrder.push('closed');
      closedSpy();
    });

    component.openDialog();
    component.onDialogSaved({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
    component.onDialogVisibleChange(false);

    expect(savedSpy).toHaveBeenCalledWith({
      tableId: 'home.previousRuns',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
    expect(closedSpy).toHaveBeenCalled();
    expect(eventOrder).toEqual(['saved', 'closed']);
    expect(component.visible).toBe(false);
  });

  it('restores focus to the trigger button after dialog close', fakeAsync(() => {
    const host = fixture.nativeElement as HTMLElement;
    const triggerButton = host.querySelector('button') as HTMLButtonElement;

    triggerButton.focus();
    expect(document.activeElement).toBe(triggerButton);

    component.openDialog();
    component.onDialogVisibleChange(false);
    tick();
    fixture.detectChanges();

    expect(document.activeElement).toBe(triggerButton);
  }));
});
