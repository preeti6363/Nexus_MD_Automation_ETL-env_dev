import { CdkDrag, CdkDragDrop } from '@angular/cdk/drag-drop';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';

import { ColumnManagerColumn } from '../../models/column-manager.models';
import {
  ColumnManagerDropEvent,
  ColumnManagerListComponent,
  ColumnManagerListItemAction
} from './column-manager-list.component';

function createDropEvent(
  previousIndex: number,
  currentIndex: number
): CdkDragDrop<readonly ColumnManagerColumn[]> {
  const container = { id: 'columns-list' };

  return {
    previousIndex,
    currentIndex,
    item: {} as never,
    container: container as never,
    previousContainer: container as never,
    isPointerOverContainer: true,
    distance: { x: 0, y: 0 },
    dropPoint: { x: 0, y: 0 },
    event: {} as MouseEvent
  } as CdkDragDrop<readonly ColumnManagerColumn[]>;
}

const COLUMNS: readonly ColumnManagerColumn[] = [
  { name: 'technical_status', label: 'Status', hidden: false, orderNum: 0 },
  { name: 'technical_owner', label: 'Owner', hidden: true, orderNum: 1 },
  { name: 'technical_batch_id', label: 'Batch ID', hidden: false, orderNum: 2, canHide: false }
];

describe('ColumnManagerListComponent', () => {
  let fixture: ComponentFixture<ColumnManagerListComponent>;
  let component: ColumnManagerListComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ColumnManagerListComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(ColumnManagerListComponent);
    component = fixture.componentInstance;
    fixture.componentRef.setInput('listId', 'columns-list');
    fixture.componentRef.setInput('listTitle', 'Columns');
  });

  it('renders empty state when there are no columns', () => {
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('.column-manager-list__empty-state')?.textContent).toContain('No columns available.');
  });

  it('renders columns and tracks by column name', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const labels = Array.from(host.querySelectorAll('.column-manager-list__label')).map((element) => element.textContent?.trim());

    expect(labels).toEqual(['Status', 'Owner', 'Batch ID']);
    expect(component.trackByColumnName(0, { name: 'status', label: 'Status', hidden: false, orderNum: 0 })).toBe('status');
  });

  it('does not render technical column names', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;

    expect(host.querySelector('.column-manager-list__name')).toBeNull();
    expect(host.textContent).not.toContain('technical_status');
    expect(host.textContent).not.toContain('technical_owner');
  });

  it('exposes accessible list labelling from the configured title', () => {
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const heading = host.querySelector('.column-manager-list__title');
    const dropzone = host.querySelector('.column-manager-list__dropzone');

    expect(heading?.getAttribute('id')).toBe('columns-list-heading');
    expect(dropzone?.getAttribute('aria-label')).toBe('Columns');
    expect(dropzone?.getAttribute('role')).toBe('list');
  });

  it('emits reorder event when dropped within the same list', () => {
    const dropSpy = jasmine.createSpy<(event: ColumnManagerDropEvent) => void>('dropSpy');
    component.dropRequested.subscribe(dropSpy);

    component.onDrop(createDropEvent(1, 0));

    expect(dropSpy).toHaveBeenCalledWith({
      previousIndex: 1,
      currentIndex: 0
    });
  });

  it('emits visibility toggle events without list type metadata', () => {
    const toggleSpy = jasmine.createSpy<(event: ColumnManagerListItemAction) => void>('toggleSpy');

    component.visibilityToggleRequested.subscribe(toggleSpy);

    component.onToggleVisibility(0);

    expect(toggleSpy).toHaveBeenCalledWith({ index: 0 });
    expect('moveUpRequested' in component).toBeFalse();
    expect('moveDownRequested' in component).toBeFalse();
  });

  it('disables hide action for canHide false shown column', () => {
    expect(component.isVisibilityToggleDisabled({
      name: 'status',
      label: 'Status',
      hidden: false,
      orderNum: 0,
      canHide: false
    })).toBe(true);
  });

  it('does not disable drag for canHide false columns but disables actions in disabled state', () => {
    const canHideFalseColumn: ColumnManagerColumn = {
      name: 'status',
      label: 'Status',
      hidden: false,
      orderNum: 0,
      canHide: false
    };

    fixture.componentRef.setInput('columns', [canHideFalseColumn]);
    fixture.componentRef.setInput('disabled', true);
    fixture.detectChanges();

    expect(component.isDragDisabled()).toBe(true);
    expect(component.isVisibilityToggleDisabled(canHideFalseColumn)).toBe(true);
  });

  it('does not render arrow buttons', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;

    expect(host.querySelector('p-button[ng-reflect-icon="pi pi-arrow-up"]')).toBeNull();
    expect(host.querySelector('p-button[ng-reflect-icon="pi pi-arrow-down"]')).toBeNull();
    expect(host.textContent).not.toContain('Move column up');
    expect(host.textContent).not.toContain('Move column down');
  });

  it('applies hidden item class and visibility icon state without dimming actions', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const items = Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('.column-manager-list__item'));

    expect(items[1].classList).toContain('column-manager-list__item--hidden');
    expect(items[1].querySelector('.column-manager-list__item-main')).not.toBeNull();
    expect(items[1].querySelector('.column-manager-list__actions')).not.toBeNull();
    expect(component.getVisibilityToggleIcon(COLUMNS[0])).toBe('pi pi-eye');
    expect(component.getVisibilityToggleSeverity(COLUMNS[0])).toBe('primary');
    expect(component.getVisibilityToggleAriaLabel(COLUMNS[0])).toBe('Hide column Status');
    expect(component.getVisibilityToggleIcon(COLUMNS[1])).toBe('pi pi-eye-slash');
    expect(component.getVisibilityToggleSeverity(COLUMNS[1])).toBe('secondary');
    expect(component.getVisibilityToggleAriaLabel(COLUMNS[1])).toBe('Show column Owner');
  });

  it('renders drag handle for all managed columns regardless of canHide', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const items = Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('.column-manager-list__item'));

    expect(items[2].querySelector('.column-manager-list__drag-handle')).not.toBeNull();
    expect(component.isDragDisabled()).toBe(false);
  });

  it('locks cdk drag to the vertical axis', () => {
    fixture.componentRef.setInput('columns', COLUMNS);
    fixture.detectChanges();

    const drags = fixture.debugElement.queryAll(By.directive(CdkDrag));

    expect(drags.length).toBe(3);
    expect(drags.every((drag) => drag.injector.get(CdkDrag).lockAxis === 'y')).toBe(true);
  });
});
