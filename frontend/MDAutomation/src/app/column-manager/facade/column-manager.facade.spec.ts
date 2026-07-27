import { TestBed } from '@angular/core/testing';
import { of, Subject, throwError } from 'rxjs';

import { ToastService } from '../../shared/toast/toast.service';
import { ColumnManagerApiService } from '../api/column-manager-api.service';
import { ColumnManagerConfig, ColumnManagerSaveResult } from '../models/column-manager.models';
import { ColumnManagerFacade } from './column-manager.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let captured: T;
  const subscription = stream$.subscribe((value: T) => {
    captured = value;
  });
  subscription.unsubscribe();
  return captured as T;
}

describe('ColumnManagerFacade', () => {
  let facade: ColumnManagerFacade;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;
  let toastService: jasmine.SpyObj<ToastService>;

  beforeEach(() => {
    columnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', [
      'loadColumnConfig',
      'saveColumnConfig',
      'resetColumnConfig'
    ]);
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError']);

    TestBed.configureTestingModule({
      providers: [
        ColumnManagerFacade,
        { provide: ColumnManagerApiService, useValue: columnManagerApiService },
        { provide: ToastService, useValue: toastService }
      ]
    });

    facade = TestBed.inject(ColumnManagerFacade);
  });

  it('exposes loaded single-list state through vm$', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'home.previousRuns',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    }));

    facade.init({
      tableId: ' home.previousRuns ',
      tableLabel: ' Previous runs ',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });

    expect(columnManagerApiService.loadColumnConfig).toHaveBeenCalledWith(' home.previousRuns ', [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 }
    ]);
    expect(latestValue(facade.vm$)).toEqual({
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
    });
  });

  it('sets error state and shows toast when init fails', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(throwError({ message: 'Network error' }));

    facade.init({
      tableId: 'table.runs',
      tableLabel: 'Runs',
      columns: []
    });

    expect(toastService.showError).toHaveBeenCalledWith('Failed to load column configuration: Network error');
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.runs',
      tableLabel: 'Runs',
      columns: [],
      loading: false,
      saving: false,
      dirty: false,
      errorMessage: 'Failed to load column configuration: Network error',
      canSave: false
    });
  });

  it('toggles hidden flag without changing column order', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.visibility',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    }));

    facade.init({ tableId: 'table.visibility', columns: [] });
    facade.toggleVisibility(1);

    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.visibility',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ],
      loading: false,
      saving: false,
      dirty: true,
      errorMessage: null,
      canSave: true
    });
  });

  it('reorders the full list including hidden items', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.reorder',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    }));

    facade.init({ tableId: 'table.reorder', columns: [] });
    facade.reorder(2, 0);

    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.reorder',
      tableLabel: undefined,
      columns: [
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 2 }
      ],
      loading: false,
      saving: false,
      dirty: true,
      errorMessage: null,
      canSave: true
    });
  });

  it('allows reorder for columns with canHide false', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.can-hide-reorder',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0, canHide: false },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));

    facade.init({ tableId: 'table.can-hide-reorder', columns: [] });
    facade.reorder(0, 1);

    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.can-hide-reorder',
      tableLabel: undefined,
      columns: [
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 0 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 1, canHide: false }
      ],
      loading: false,
      saving: false,
      dirty: true,
      errorMessage: null,
      canSave: true
    });
  });

  it('blocks hiding canHide false column', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.guards',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0, canHide: false },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));

    facade.init({ tableId: 'table.guards', columns: [] });
    facade.toggleVisibility(0);

    expect(toastService.showError).toHaveBeenCalledWith('Failed to update column visibility: Column cannot be hidden: status');
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.guards',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0, canHide: false },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ],
      loading: false,
      saving: false,
      dirty: false,
      errorMessage: 'Failed to update column visibility: Column cannot be hidden: status',
      canSave: false
    });
  });

  it('saves current ordered draft, resets dirty flag and returns save result', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.save',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));
    columnManagerApiService.saveColumnConfig.and.returnValue(of({
      tableId: 'table.save',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ]
    }));

    facade.init({ tableId: 'table.save', columns: [] });
    facade.setHidden(1, true);

    let saveResult: ColumnManagerSaveResult | undefined;
    facade.save().subscribe((result) => {
      saveResult = result;
    });

    expect(columnManagerApiService.saveColumnConfig).toHaveBeenCalledWith('table.save', [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
    ]);
    expect(saveResult).toEqual({
      tableId: 'table.save',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ]
    });
    expect(toastService.showSuccess).toHaveBeenCalledWith('Column configuration saved');
    expect(latestValue(facade.vm$).dirty).toBeFalse();
  });

  it('saves reordered draft preserving visual column order', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.reorder-save',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    }));
    columnManagerApiService.saveColumnConfig.and.returnValue(of({
      tableId: 'table.reorder-save',
      columns: [
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 2 }
      ]
    }));

    facade.init({ tableId: 'table.reorder-save', columns: [] });
    facade.reorder(2, 0);
    facade.save().subscribe();

    expect(columnManagerApiService.saveColumnConfig).toHaveBeenCalledWith('table.reorder-save', [
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 2 }
    ]);
  });

  it('keeps dirty state and exposes error when save fails', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.save-error',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));
    columnManagerApiService.saveColumnConfig.and.returnValue(throwError({ message: 'Save failed' }));

    facade.init({ tableId: 'table.save-error', columns: [] });
    facade.toggleVisibility(1);

    let emitted = false;
    facade.save().subscribe(() => {
      emitted = true;
    });

    expect(emitted).toBe(false);
    expect(toastService.showError).toHaveBeenCalledWith('Failed to save column configuration: Save failed');
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.save-error',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ],
      loading: false,
      saving: false,
      dirty: true,
      errorMessage: 'Failed to save column configuration: Save failed',
      canSave: true
    });
  });

  it('resets persisted draft back to api defaults', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.reset',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));
    columnManagerApiService.resetColumnConfig.and.returnValue(of({
      tableId: 'table.reset',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));

    facade.init({ tableId: 'table.reset', columns: [] });
    facade.setHidden(1, true);

    let resetResult: ColumnManagerSaveResult | undefined;
    facade.reset().subscribe((result) => {
      resetResult = result;
    });

    expect(columnManagerApiService.resetColumnConfig).toHaveBeenCalledWith('table.reset');
    expect(toastService.showSuccess).toHaveBeenCalledWith('Column configuration reset');
    expect(resetResult).toEqual({
      tableId: 'table.reset',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    });
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.reset',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ],
      loading: false,
      saving: false,
      dirty: false,
      errorMessage: null,
      canSave: false
    });
  });

  it('keeps dirty draft and exposes error when reset fails', () => {
    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.reset-error',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));
    columnManagerApiService.resetColumnConfig.and.returnValue(throwError({ message: 'Reset failed' }));

    facade.init({ tableId: 'table.reset-error', columns: [] });
    facade.setHidden(1, true);

    let emitted = false;
    facade.reset().subscribe(() => {
      emitted = true;
    });

    expect(emitted).toBe(false);
    expect(toastService.showError).toHaveBeenCalledWith('Failed to reset column configuration: Reset failed');
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.reset-error',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ],
      loading: false,
      saving: false,
      dirty: true,
      errorMessage: 'Failed to reset column configuration: Reset failed',
      canSave: true
    });
  });

  it('ignores reorder, toggle and save requests while busy', () => {
    const saveSubject = new Subject<ColumnManagerConfig>();

    columnManagerApiService.loadColumnConfig.and.returnValue(of({
      tableId: 'table.busy',
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
      ]
    }));
    columnManagerApiService.saveColumnConfig.and.returnValue(saveSubject.asObservable());

    facade.init({ tableId: 'table.busy', columns: [] });
    facade.toggleVisibility(1);
    facade.save().subscribe();
    facade.reorder(1, 0);
    facade.toggleVisibility(0);
    facade.save().subscribe();

    expect(columnManagerApiService.saveColumnConfig).toHaveBeenCalledTimes(1);
    expect(latestValue(facade.vm$)).toEqual({
      tableId: 'table.busy',
      tableLabel: undefined,
      columns: [
        { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 }
      ],
      loading: false,
      saving: true,
      dirty: true,
      errorMessage: null,
      canSave: false
    });
  });
});
