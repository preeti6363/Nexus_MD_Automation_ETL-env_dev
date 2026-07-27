import { Injectable, OnDestroy } from '@angular/core';
import { BehaviorSubject, EMPTY, Observable, Subject, defer } from 'rxjs';
import { catchError, finalize, map, takeUntil, tap } from 'rxjs/operators';

import { ToastService } from '../../shared/toast/toast.service';
import { ColumnManagerApiService } from '../api/column-manager-api.service';
import {
  ColumnManagerColumn,
  ColumnManagerDialogData,
  ColumnManagerSaveResult,
  ColumnManagerState,
  ColumnManagerVm
} from '../models/column-manager.models';
import { reorderColumn } from '../utils/column-manager-dnd.utils';
import { buildOrderedSavePayload } from '../utils/column-manager.mapper';
import { setColumnHidden, toggleColumnVisibility } from '../utils/column-manager-visibility.utils';

const LOAD_ERROR_MESSAGE = 'Failed to load column configuration';
const SAVE_ERROR_MESSAGE = 'Failed to save column configuration';
const RESET_ERROR_MESSAGE = 'Failed to reset column configuration';
const REORDER_ERROR_MESSAGE = 'Failed to reorder columns';
const VISIBILITY_ERROR_MESSAGE = 'Failed to update column visibility';
const SAVE_SUCCESS_MESSAGE = 'Column configuration saved';
const RESET_SUCCESS_MESSAGE = 'Column configuration reset';

const INITIAL_STATE: ColumnManagerState = {
  initialized: false,
  tableId: '',
  tableLabel: undefined,
  columns: [],
  loading: false,
  saving: false,
  dirty: false,
  errorMessage: null,
  canSave: false,
  initialColumns: []
};

@Injectable()
export class ColumnManagerFacade implements OnDestroy {
  private readonly stateSubject = new BehaviorSubject<ColumnManagerState>(INITIAL_STATE);
  private readonly destroySubject = new Subject<void>();

  readonly vm$: Observable<ColumnManagerVm> = this.stateSubject.asObservable().pipe(
    map((state) => this.toVm(state))
  );

  constructor(
    private readonly columnManagerApiService: ColumnManagerApiService,
    private readonly toastService: ToastService
  ) {}

  ngOnDestroy(): void {
    this.destroySubject.next();
    this.destroySubject.complete();
  }

  init(data: ColumnManagerDialogData): void {
    this.patchState({
      tableId: data.tableId?.trim() || '',
      tableLabel: data.tableLabel?.trim() || undefined,
      columns: [],
      initialColumns: [],
      initialized: false,
      loading: true,
      saving: false,
      errorMessage: null
    });

    this.columnManagerApiService.loadColumnConfig(data.tableId, data.columns)
      .pipe(
        tap((config) => {
          this.patchState({
            tableId: config.tableId,
            columns: config.columns,
            initialColumns: config.columns,
            initialized: true,
            errorMessage: null
          });
        }),
        catchError((error) => {
          this.handleAsyncError(LOAD_ERROR_MESSAGE, error, {
            initialized: false,
            columns: [],
            initialColumns: []
          });
          return EMPTY;
        }),
        finalize(() => this.patchState({ loading: false })),
        takeUntil(this.destroySubject)
      )
      .subscribe();
  }

  reorder(previousIndex: number, currentIndex: number): void {
    if (this.isBusy()) {
      return;
    }

    try {
      const nextColumns = reorderColumn(this.stateSubject.value.columns, previousIndex, currentIndex);
      this.patchState({ columns: nextColumns });
      this.clearError();
    } catch (error) {
      this.handleSyncError(REORDER_ERROR_MESSAGE, error);
    }
  }

  toggleVisibility(index: number): void {
    if (this.isBusy()) {
      return;
    }

    try {
      const nextColumns = toggleColumnVisibility(this.stateSubject.value.columns, index);
      this.patchState({ columns: nextColumns });
      this.clearError();
    } catch (error) {
      this.handleSyncError(VISIBILITY_ERROR_MESSAGE, error);
    }
  }

  setHidden(index: number, hidden: boolean): void {
    if (this.isBusy()) {
      return;
    }

    try {
      const nextColumns = setColumnHidden(this.stateSubject.value.columns, index, hidden);
      this.patchState({ columns: nextColumns });
      this.clearError();
    } catch (error) {
      this.handleSyncError(VISIBILITY_ERROR_MESSAGE, error);
    }
  }

  save(): Observable<ColumnManagerSaveResult> {
    return defer(() => {
      const state = this.stateSubject.value;

      if (this.isBusy() || !state.canSave) {
        return EMPTY;
      }

      const payload = buildOrderedSavePayload(state.tableId, state.columns);
      this.patchState({ saving: true, errorMessage: null });

      return this.columnManagerApiService.saveColumnConfig(payload.tableId, payload.columns)
        .pipe(
          tap((config) => {
            this.patchState({
              tableId: config.tableId,
              columns: config.columns,
              initialColumns: config.columns,
              initialized: true,
              errorMessage: null
            });
            this.toastService.showSuccess(SAVE_SUCCESS_MESSAGE);
          }),
          map((config) => ({
            tableId: config.tableId,
            columns: config.columns
          })),
          catchError((error) => {
            this.handleAsyncError(SAVE_ERROR_MESSAGE, error);
            return EMPTY;
          }),
          finalize(() => this.patchState({ saving: false })),
          takeUntil(this.destroySubject)
        );
    });
  }

  reset(): Observable<ColumnManagerSaveResult> {
    return defer(() => {
      const state = this.stateSubject.value;

      if (this.isBusy() || !state.tableId) {
        return EMPTY;
      }

      this.patchState({ loading: true, errorMessage: null });

      return this.columnManagerApiService.resetColumnConfig(state.tableId)
        .pipe(
          tap((config) => {
            this.patchState({
              tableId: config.tableId,
              columns: config.columns,
              initialColumns: config.columns,
              initialized: true,
              errorMessage: null
            });
            this.toastService.showSuccess(RESET_SUCCESS_MESSAGE);
          }),
          map((config) => ({
            tableId: config.tableId,
            columns: config.columns
          })),
          catchError((error) => {
            this.handleAsyncError(RESET_ERROR_MESSAGE, error);
            return EMPTY;
          }),
          finalize(() => this.patchState({ loading: false })),
          takeUntil(this.destroySubject)
        );
    });
  }

  clearError(): void {
    if (!this.stateSubject.value.errorMessage) {
      return;
    }

    this.patchState({ errorMessage: null });
  }


  private isBusy(): boolean {
    const state = this.stateSubject.value;

    return state.loading || state.saving;
  }

  private handleSyncError(defaultMessage: string, error: unknown): void {
    const errorMessage = this.resolveErrorMessage(defaultMessage, error);
    this.patchState({ errorMessage });
    this.toastService.showError(errorMessage);
  }

  private handleAsyncError(defaultMessage: string, error: unknown, patch: Partial<ColumnManagerState> = {}): void {
    const errorMessage = this.resolveErrorMessage(defaultMessage, error);
    this.patchState({
      ...patch,
      errorMessage
    });
    this.toastService.showError(errorMessage);
  }

  private patchState(patch: Partial<ColumnManagerState>): void {
    const currentState = this.stateSubject.value;
    const nextState = {
      ...currentState,
      ...patch
    } as ColumnManagerState;
    const columns = nextState.tableId
      ? buildOrderedSavePayload(nextState.tableId, nextState.columns).columns
      : [];
    const dirty = !this.areColumnsEqual(nextState.initialColumns, columns);
    const canSave = nextState.initialized && !nextState.loading && !nextState.saving && dirty;

    this.stateSubject.next({
      ...nextState,
      columns,
      dirty,
      canSave
    });
  }

  private areColumnsEqual(
    left: readonly ColumnManagerColumn[],
    right: readonly ColumnManagerColumn[]
  ): boolean {
    if (left.length !== right.length) {
      return false;
    }

    return left.every((column, index) => this.areColumnsEquivalent(column, right[index]));
  }

  private areColumnsEquivalent(left: ColumnManagerColumn, right: ColumnManagerColumn | undefined): boolean {
    if (!right) {
      return false;
    }

    return left.name === right.name
      && left.label === right.label
      && left.hidden === right.hidden
      && left.orderNum === right.orderNum
      && left.canHide === right.canHide
      && JSON.stringify(left.metadata || null) === JSON.stringify(right.metadata || null);
  }

  private resolveErrorMessage(defaultMessage: string, error: unknown): string {
    const errorMessage = error && typeof error === 'object' && 'message' in error
      ? String((error as { message?: unknown }).message || '')
      : '';

    return errorMessage ? `${defaultMessage}: ${errorMessage}` : defaultMessage;
  }

  private toVm(state: ColumnManagerState): ColumnManagerVm {
    return {
      tableId: state.tableId,
      tableLabel: state.tableLabel,
      columns: state.columns,
      loading: state.loading,
      saving: state.saving,
      dirty: state.dirty,
      errorMessage: state.errorMessage,
      canSave: state.canSave
    };
  }
}
