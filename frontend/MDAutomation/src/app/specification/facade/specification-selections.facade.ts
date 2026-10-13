import { Inject, Injectable } from '@angular/core';
import { InMemoryStorageService, SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { BehaviorSubject, Observable } from 'rxjs';

import { ToastService } from '../../shared/toast/toast.service';
import {
  SpecificationSelection,
  SpecificationSelectionsState,
  specificationSelectionKey
} from '../models/specification-selection.model';

interface SpecificationSelectionsCache extends SpecificationSelectionsState {
  readonly schemaVersion: 1;
}

const STORAGE_KEY = 'specification_selections_v1';
const MEMORY_ONLY_MESSAGE = 'Selections are kept in memory only and will not survive a reload.';

@Injectable({
  providedIn: 'root'
})
export class SpecificationSelectionsFacade {
  private readonly stateSubject: BehaviorSubject<SpecificationSelectionsState>;
  readonly state$: Observable<SpecificationSelectionsState>;
  private memoryOnly = false;

  constructor(
    @Inject(SESSION_STORAGE) private readonly storage: StorageService<unknown>,
    private readonly toastService: ToastService
  ) {
    // The library's SESSION_STORAGE factory silently returns this service when browser storage is unavailable.
    if (storage instanceof InMemoryStorageService) {
      this.useMemoryOnly('Session storage is unavailable.');
    }
    this.stateSubject = new BehaviorSubject<SpecificationSelectionsState>(this.readCachedState());
    this.state$ = this.stateSubject.asObservable();
  }

  add(spec: SpecificationSelection): void {
    if (!isSelection(spec)) {
      this.toastService.showError(
        'Unable to select this specification: a valid specification ID, version, and status are required.'
      );
      return;
    }

    const current = this.stateSubject.value;
    const key = specificationSelectionKey(spec);
    if (current.specifications.some((selection) => specificationSelectionKey(selection) === key)) {
      return;
    }
    this.updateState([...current.specifications, spec], current.title);
  }

  remove(identity: { specificationId: string; specificationVersion: string }): void {
    if (!isIdentity(identity)) {
      this.toastService.showError(
        'Unable to remove this specification: a valid specification ID and version are required.'
      );
      return;
    }

    const current = this.stateSubject.value;
    const key = specificationSelectionKey(identity);
    const specifications = current.specifications.filter((selection) => specificationSelectionKey(selection) !== key);
    if (specifications.length === current.specifications.length) {
      return;
    }
    this.updateState(specifications, current.title);
  }

  setTitle(title: string): void {
    if (typeof title !== 'string') {
      this.toastService.showError('Unable to set the selection title: a text value is required.');
      return;
    }
    const current = this.stateSubject.value;
    if (title !== current.title) {
      this.updateState(current.specifications, title);
    }
  }

  createVersions(): void {
    const current = this.stateSubject.value;
    if (!current.title.trim()) {
      this.toastService.showInfo(
        'Enter a title for your specification set before creating versions. No specifications have been changed.'
      );
      return;
    }
    if (!current.specifications.length) {
      this.toastService.showInfo(
        'Select at least one specification before creating versions. No specifications have been changed.'
      );
      return;
    }
    this.toastService.showInfo(
      'Creating versions from selections is not available yet. No specifications have been changed.'
    );
  }

  private readCachedState(): SpecificationSelectionsState {
    let cached: unknown;
    try {
      cached = this.storage.get(STORAGE_KEY);
      // The library returns undefined for both a missing key and malformed JSON.
      if (cached === undefined) {
        if (this.storage.has(STORAGE_KEY)) {
          this.useMemoryOnly('Unable to decode the selected specifications cache. The selection list and title have been reset.');
        }
        return immutableState([], '');
      }
    } catch (error: unknown) {
      const message = error instanceof SyntaxError
        ? 'Unable to decode the selected specifications cache. The selection list and title have been reset.'
        : 'Unable to read selected specifications from session storage.';
      this.useMemoryOnly(message);
      return immutableState([], '');
    }

    const state = decodeCache(cached);
    if (state === null) {
      this.useMemoryOnly(
        'The selected specifications cache has an invalid or unsupported format. The selection list and title have been reset.'
      );
      return immutableState([], '');
    }
    return state;
  }

  private updateState(specifications: readonly SpecificationSelection[], title: string): void {
    const state = immutableState(specifications, title);
    if (!this.memoryOnly) {
      const cache: SpecificationSelectionsCache = { schemaVersion: 1, ...state };
      try {
        this.storage.set(STORAGE_KEY, cache);
      } catch {
        this.useMemoryOnly('Unable to save selected specifications to session storage.');
      }
    }
    this.stateSubject.next(state);
  }

  private useMemoryOnly(message: string): void {
    this.memoryOnly = true;
    this.toastService.showError(`${message} ${MEMORY_ONLY_MESSAGE}`);
  }
}

function decodeCache(value: unknown): SpecificationSelectionsState | null {
  if (
    !isObject(value) ||
    value.schemaVersion !== 1 ||
    typeof value.title !== 'string' ||
    !Array.isArray(value.specifications)
  ) {
    return null;
  }

  const candidates: readonly unknown[] = value.specifications;
  const specifications: SpecificationSelection[] = [];
  const keys = new Set<string>();
  for (const candidate of candidates) {
    if (!isSelection(candidate)) {
      return null;
    }
    const key = specificationSelectionKey(candidate);
    if (!keys.has(key)) {
      specifications.push(candidate);
      keys.add(key);
    }
  }
  return immutableState(specifications, value.title);
}

function immutableState(
  specifications: readonly SpecificationSelection[],
  title: string
): SpecificationSelectionsState {
  return Object.freeze({
    specifications: Object.freeze(specifications.map((selection) => Object.freeze({
      specificationId: selection.specificationId,
      specificationVersion: selection.specificationVersion,
      specVersionStatus: selection.specVersionStatus
    }))),
    title
  });
}

function isSelection(value: unknown): value is SpecificationSelection {
  return isObject(value) &&
    (value.specVersionStatus === null || typeof value.specVersionStatus === 'string') &&
    isIdentity(value);
}

function isIdentity(value: unknown): value is { specificationId: string; specificationVersion: string } {
  return isObject(value) && isCanonicalKey(value.specificationId) && isCanonicalKey(value.specificationVersion);
}

function isCanonicalKey(value: unknown): value is string {
  return typeof value === 'string' && value.length > 0 && value.trim() === value;
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
