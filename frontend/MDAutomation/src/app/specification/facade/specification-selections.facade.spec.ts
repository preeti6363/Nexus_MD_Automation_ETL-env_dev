import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { InMemoryStorageService, SESSION_STORAGE, StorageService, WebStorageService } from 'ngx-webstorage-service';
import { Observable } from 'rxjs';

import { ToastService } from '../../shared/toast/toast.service';
import { SpecificationSearchResult } from '../models/specification.model';
import { SpecificationSelection, SpecificationSelectionsState } from '../models/specification-selection.model';
import { SpecificationSelectionsFacade } from './specification-selections.facade';

const STORAGE_KEY = 'specification_selections_v1';
const MEMORY_ONLY_MESSAGE = 'Selections are kept in memory only and will not survive a reload.';
const FIRST: SpecificationSelection = {
  specificationId: 'SPEC-123',
  specificationVersion: '1.0',
  specVersionStatus: 'P'
};

function latestState(stream$: Observable<SpecificationSelectionsState>): SpecificationSelectionsState {
  let state: SpecificationSelectionsState | undefined;
  const subscription = stream$.subscribe((value) => {
    state = value;
  });
  subscription.unsubscribe();
  if (state === undefined) {
    throw new Error('Expected the selection state to emit synchronously.');
  }
  return state;
}

describe('SpecificationSelectionsFacade', () => {
  let storage: jasmine.SpyObj<StorageService<unknown>>;
  let toastService: jasmine.SpyObj<ToastService>;
  let cache: Map<string, unknown>;
  let facade: SpecificationSelectionsFacade;

  beforeEach(() => {
    cache = new Map<string, unknown>();
    storage = jasmine.createSpyObj<StorageService<unknown>>('StorageService', ['get', 'set', 'has']);
    storage.get.and.callFake((key: string) => cache.get(key));
    storage.has.and.callFake((key: string) => cache.has(key));
    storage.set.and.callFake((key: string, value: unknown) => {
      const copy: unknown = JSON.parse(JSON.stringify(value));
      cache.set(key, copy);
    });
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showError', 'showInfo', 'showSuccess']);
    facade = new SpecificationSelectionsFacade(storage, toastService);
  });

  it('starts with an immutable empty state without creating a cache entry', () => {
    const state = latestState(facade.state$);

    expect(state).toEqual({ specifications: [], title: '' });
    expect(Object.isFrozen(state)).toBeTrue();
    expect(Object.isFrozen(state.specifications)).toBeTrue();
    expect(storage.get.calls.mostRecent().args[0]).toBe(STORAGE_KEY);
    expect(storage.has).toHaveBeenCalledWith(STORAGE_KEY);
    expect(storage.set).not.toHaveBeenCalled();
    expect(toastService.showError).not.toHaveBeenCalled();
    expect('next' in facade.state$).toBeFalse();
  });

  it('adds separate versions, delimiter-colliding pairs, and every status including null', () => {
    const selections: SpecificationSelection[] = [
      FIRST,
      { ...FIRST, specificationVersion: '2.0', specVersionStatus: null },
      { specificationId: 'A|B', specificationVersion: 'C', specVersionStatus: 'A' },
      { specificationId: 'A', specificationVersion: 'B|C', specVersionStatus: 'O' },
      { specificationId: 'A:B', specificationVersion: 'C', specVersionStatus: 'R' },
      { specificationId: 'A', specificationVersion: 'B:C', specVersionStatus: 'custom' }
    ];
    selections.forEach((selection) => facade.add(selection));

    expect(latestState(facade.state$).specifications).toEqual(selections);
    expect(storage.set).toHaveBeenCalledTimes(selections.length);
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('treats duplicate adds as add-only no-ops without replacing status, emitting, or writing', () => {
    const states: SpecificationSelectionsState[] = [];
    const subscription = facade.state$.subscribe((state) => states.push(state));
    facade.add(FIRST);
    const selectedState = latestState(facade.state$);
    storage.set.calls.reset();

    facade.add({ ...FIRST, specVersionStatus: 'A' });
    facade.add(FIRST);

    expect(latestState(facade.state$)).toBe(selectedState);
    expect(latestState(facade.state$).specifications).toEqual([FIRST]);
    expect(states.length).toBe(2);
    expect(storage.set).not.toHaveBeenCalled();
    expect(toastService.showError).not.toHaveBeenCalled();
    subscription.unsubscribe();
  });

  it('copies only the minimal record from a search result without freezing or retaining the input', () => {
    const result: SpecificationSearchResult = {
      ...FIRST,
      referenceKey: 'REFERENCE',
      specDescription: 'Description not needed in cache',
      securityDepartment: 'Department'
    };
    facade.add(result);

    expect(latestState(facade.state$).specifications).toEqual([FIRST]);
    expect(latestState(facade.state$).specifications[0]).not.toBe(result);
    expect(cache.get(STORAGE_KEY)).toEqual({ schemaVersion: 1, specifications: [FIRST], title: '' });
    expect(Object.isFrozen(result)).toBeFalse();
    result.specificationId = 'CHANGED';
    result.specVersionStatus = 'CHANGED';
    expect(latestState(facade.state$).specifications).toEqual([FIRST]);
  });

  it('restores both selections and an untrimmed title in a new facade from the session cache', () => {
    facade.add(FIRST);
    facade.add({ ...FIRST, specificationVersion: '2.0', specVersionStatus: null });
    facade.setTitle('  My set  ');
    storage.set.calls.reset();

    const restored = new SpecificationSelectionsFacade(storage, toastService);

    expect(latestState(restored.state$)).toEqual(latestState(facade.state$));
    expect(latestState(restored.state$)).not.toBe(latestState(facade.state$));
    expect(storage.set).not.toHaveBeenCalled();
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('deduplicates valid cache records by the pair, keeps the first status, and discards extra DTO fields', () => {
    const cachedSelection = { ...FIRST, specDescription: 'Not retained' };
    cache.set(STORAGE_KEY, {
      schemaVersion: 1,
      specifications: [cachedSelection, { ...FIRST, specVersionStatus: 'A' }, { ...FIRST, specificationVersion: '2.0' }],
      title: 'Cached set',
      details: { description: 'Not retained' }
    });

    const restored = new SpecificationSelectionsFacade(storage, toastService);

    expect(latestState(restored.state$)).toEqual({
      specifications: [FIRST, { ...FIRST, specificationVersion: '2.0' }],
      title: 'Cached set'
    });
    cachedSelection.specificationId = 'CHANGED';
    expect(latestState(restored.state$).specifications[0]).toEqual(FIRST);
    expect(toastService.showError).not.toHaveBeenCalled();
  });

  it('removes only the requested pair and keeps the title after removing the last specification', () => {
    const second = { ...FIRST, specificationVersion: '2.0' };
    facade.add(FIRST);
    facade.add(second);
    facade.setTitle('Keep this title');

    facade.remove(FIRST);
    expect(latestState(facade.state$).specifications).toEqual([second]);
    facade.remove(second);

    expect(latestState(facade.state$)).toEqual({ specifications: [], title: 'Keep this title' });
    expect(cache.get(STORAGE_KEY)).toEqual({ schemaVersion: 1, specifications: [], title: 'Keep this title' });
    expect(latestState(new SpecificationSelectionsFacade(storage, toastService).state$))
      .toEqual({ specifications: [], title: 'Keep this title' });
  });

  it('removes delimiter-colliding identities independently and no-ops for an unknown pair', () => {
    const first = { specificationId: 'A|B', specificationVersion: 'C', specVersionStatus: null };
    const second = { specificationId: 'A', specificationVersion: 'B|C', specVersionStatus: null };
    facade.add(first);
    facade.add(second);
    facade.remove(first);
    const state = latestState(facade.state$);
    storage.set.calls.reset();

    facade.remove({ specificationId: 'A', specificationVersion: 'MISSING' });

    expect(latestState(facade.state$)).toBe(state);
    expect(state.specifications).toEqual([second]);
    expect(storage.set).not.toHaveBeenCalled();
  });

  it('preserves all title whitespace and emits/writes only when the raw title changes', () => {
    const states: SpecificationSelectionsState[] = [];
    const subscription = facade.state$.subscribe((state) => states.push(state));
    facade.setTitle('');
    facade.setTitle(' \t\n ');
    facade.setTitle(' \t\n ');
    facade.setTitle(' Named set ');
    facade.setTitle('Named set');

    expect(states.map((state) => state.title)).toEqual(['', ' \t\n ', ' Named set ', 'Named set']);
    expect(storage.set).toHaveBeenCalledTimes(3);
    subscription.unsubscribe();
  });

  it('prevents consumers from mutating either fresh or restored state and preserves prior snapshots', () => {
    facade.add(FIRST);
    const before = latestState(facade.state$);
    const restored = latestState(new SpecificationSelectionsFacade(storage, toastService).state$);

    [before, restored].forEach((state) => {
      expect(Object.isFrozen(state)).toBeTrue();
      expect(Object.isFrozen(state.specifications)).toBeTrue();
      expect(Object.isFrozen(state.specifications[0])).toBeTrue();
      expect(Reflect.set(state, 'title', 'Injected title')).toBeFalse();
      expect(Reflect.set(state.specifications, '0', { ...FIRST, specificationId: 'Injected' })).toBeFalse();
      expect(Reflect.set(state.specifications[0], 'specificationId', 'Injected')).toBeFalse();
      expect(state).toEqual({ specifications: [FIRST], title: '' });
    });

    facade.setTitle('New title');
    facade.add({ ...FIRST, specificationVersion: '2.0' });
    expect(before).toEqual({ specifications: [FIRST], title: '' });
    expect(latestState(facade.state$).specifications.length).toBe(2);
  });

  const invalidSelections: readonly unknown[] = [
    null, undefined, true, 123, 'SPEC-123', [], {},
    { ...FIRST, specificationId: '' },
    { ...FIRST, specificationId: ' ' },
    { ...FIRST, specificationId: ' SPEC-123' },
    { ...FIRST, specificationVersion: '' },
    { ...FIRST, specificationVersion: '1.0 ' },
    { ...FIRST, specificationVersion: 1 },
    { specificationId: FIRST.specificationId, specificationVersion: FIRST.specificationVersion },
    { ...FIRST, specVersionStatus: undefined },
    { ...FIRST, specVersionStatus: 5 },
    { ...FIRST, specVersionStatus: { value: 'P' } }
  ];

  invalidSelections.forEach((candidate, index) => {
    it(`rejects invalid selection ${index + 1} instead of caching an alias or partial record`, () => {
      facade.add(candidate as SpecificationSelection);

      expect(latestState(facade.state$)).toEqual({ specifications: [], title: '' });
      expect(storage.set).not.toHaveBeenCalled();
      expect(toastService.showError).toHaveBeenCalledWith(
        'Unable to select this specification: a valid specification ID, version, and status are required.'
      );
    });
  });

  it('rejects a whitespace identity on removal rather than removing its canonical pair', () => {
    facade.add(FIRST);
    storage.set.calls.reset();

    facade.remove({ specificationId: ` ${FIRST.specificationId}`, specificationVersion: FIRST.specificationVersion });

    expect(latestState(facade.state$).specifications).toEqual([FIRST]);
    expect(storage.set).not.toHaveBeenCalled();
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to remove this specification: a valid specification ID and version are required.'
    );
  });

  it('rejects a non-text title without corrupting state', () => {
    facade.setTitle(null as unknown as string);

    expect(latestState(facade.state$).title).toBe('');
    expect(storage.set).not.toHaveBeenCalled();
    expect(toastService.showError).toHaveBeenCalledWith('Unable to set the selection title: a text value is required.');
  });

  const invalidCaches: readonly unknown[] = [
    null, true, 123, '{"schemaVersion":1}', [], {},
    { schemaVersion: 2, specifications: [], title: '' },
    { schemaVersion: '1', specifications: [], title: '' },
    { schemaVersion: 1, specifications: {}, title: '' },
    { schemaVersion: 1, specifications: [], title: null },
    { schemaVersion: 1, specifications: [] },
    ...invalidSelections.map((candidate) => ({ schemaVersion: 1, specifications: [FIRST, candidate], title: 'Discarded' }))
  ];

  invalidCaches.forEach((candidate, index) => {
    it(`rejects invalid or unknown cache ${index + 1}, resets the whole state, and reports memory-only fallback`, () => {
      cache.set(STORAGE_KEY, candidate);

      const restored = new SpecificationSelectionsFacade(storage, toastService);

      expect(latestState(restored.state$)).toEqual({ specifications: [], title: '' });
      expect(toastService.showError).toHaveBeenCalledWith(
        'The selected specifications cache has an invalid or unsupported format. The selection list and title have been reset. ' +
        MEMORY_ONLY_MESSAGE
      );
      restored.add(FIRST);
      restored.setTitle('Memory only');
      expect(latestState(restored.state$)).toEqual({ specifications: [FIRST], title: 'Memory only' });
      expect(storage.set).not.toHaveBeenCalled();
    });
  });

  it('detects malformed JSON even though the library silently decodes it to undefined', () => {
    const nativeStorage = jasmine.createSpyObj<Storage>('Storage', ['getItem', 'setItem', 'removeItem', 'clear', 'key']);
    nativeStorage.getItem.and.returnValue('{"broken":');

    const restored = new SpecificationSelectionsFacade(new WebStorageService(nativeStorage), toastService);
    restored.add(FIRST);

    expect(latestState(restored.state$).specifications).toEqual([FIRST]);
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to decode the selected specifications cache. The selection list and title have been reset. ' + MEMORY_ONLY_MESSAGE
    );
    expect(nativeStorage.setItem).not.toHaveBeenCalled();
  });

  it('reports a thrown JSON decoder error without crashing or silently treating it as a missing cache', () => {
    storage.get.and.throwError(new SyntaxError('Invalid JSON'));

    const restored = new SpecificationSelectionsFacade(storage, toastService);
    restored.add(FIRST);

    expect(latestState(restored.state$).specifications).toEqual([FIRST]);
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to decode the selected specifications cache. The selection list and title have been reset. ' + MEMORY_ONLY_MESSAGE
    );
    expect(storage.set).not.toHaveBeenCalled();
  });

  it('reports get failures and keeps later edits in memory without claiming durability', () => {
    storage.get.and.throwError(new Error('Storage is blocked'));

    const restored = new SpecificationSelectionsFacade(storage, toastService);
    restored.add(FIRST);
    restored.setTitle('Memory only');
    restored.remove(FIRST);

    expect(latestState(restored.state$)).toEqual({ specifications: [], title: 'Memory only' });
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to read selected specifications from session storage. ' + MEMORY_ONLY_MESSAGE
    );
    expect(storage.set).not.toHaveBeenCalled();
  });

  it('reports has failures when checking for silently failed JSON decoding', () => {
    storage.has.and.throwError(new Error('Storage is blocked'));

    const restored = new SpecificationSelectionsFacade(storage, toastService);

    expect(latestState(restored.state$)).toEqual({ specifications: [], title: '' });
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to read selected specifications from session storage. ' + MEMORY_ONLY_MESSAGE
    );
  });

  it('retains edits when set throws, switches to memory only, and never sends a success toast', () => {
    storage.set.and.throwError(new Error('Quota exceeded'));

    facade.add(FIRST);
    facade.setTitle('Still usable');
    facade.remove(FIRST);

    expect(latestState(facade.state$)).toEqual({ specifications: [], title: 'Still usable' });
    expect(storage.set).toHaveBeenCalledTimes(1);
    expect(toastService.showError).toHaveBeenCalledTimes(1);
    expect(toastService.showError).toHaveBeenCalledWith(
      'Unable to save selected specifications to session storage. ' + MEMORY_ONLY_MESSAGE
    );
    expect(toastService.showSuccess).not.toHaveBeenCalled();
    expect(cache.has(STORAGE_KEY)).toBeFalse();
  });

  it('detects the library session-storage factory memory fallback and explicitly warns about reload loss', () => {
    const fallback = new InMemoryStorageService();
    const set = spyOn(fallback, 'set').and.callThrough();

    const restored = new SpecificationSelectionsFacade(fallback, toastService);
    restored.add(FIRST);
    restored.setTitle('Memory only');

    expect(latestState(restored.state$)).toEqual({ specifications: [FIRST], title: 'Memory only' });
    expect(toastService.showError).toHaveBeenCalledWith('Session storage is unavailable. ' + MEMORY_ONLY_MESSAGE);
    expect(set).not.toHaveBeenCalled();
  });

  it('only informs users about the future create workflow, without changing state or writing cache', () => {
    facade.add(FIRST);
    facade.setTitle('  Named set  ');
    const state = latestState(facade.state$);
    storage.set.calls.reset();

    facade.createVersions();

    expect(toastService.showInfo).toHaveBeenCalledWith(
      'Creating versions from selections is not available yet. No specifications have been changed.'
    );
    expect(toastService.showSuccess).not.toHaveBeenCalled();
    expect(storage.set).not.toHaveBeenCalled();
    expect(latestState(facade.state$)).toBe(state);
  });

  it('informs users of a missing or whitespace-only title without writing cache', () => {
    facade.add(FIRST);
    ['', ' \t\n '].forEach((title) => {
      facade.setTitle(title);
      storage.set.calls.reset();
      facade.createVersions();

      expect(toastService.showInfo).toHaveBeenCalledWith(
        'Enter a title for your specification set before creating versions. No specifications have been changed.'
      );
      expect(storage.set).not.toHaveBeenCalled();
    });
  });

  it('informs users of missing selections without writing cache or clearing the title', () => {
    facade.setTitle('Named set');
    storage.set.calls.reset();

    facade.createVersions();

    expect(toastService.showInfo).toHaveBeenCalledWith(
      'Select at least one specification before creating versions. No specifications have been changed.'
    );
    expect(storage.set).not.toHaveBeenCalled();
    expect(latestState(facade.state$)).toEqual({ specifications: [], title: 'Named set' });
  });

  it('is a root injectable using SESSION_STORAGE and performs no HTTP requests for any selection action', () => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [
        { provide: SESSION_STORAGE, useValue: storage },
        { provide: ToastService, useValue: toastService }
      ]
    });
    const injected = TestBed.inject(SpecificationSelectionsFacade);
    const http = TestBed.inject(HttpTestingController);

    injected.createVersions();
    injected.add(FIRST);
    injected.setTitle('Set title');
    injected.createVersions();
    injected.remove(FIRST);
    injected.createVersions();

    expect(TestBed.inject(SpecificationSelectionsFacade)).toBe(injected);
    http.expectNone(() => true);
    http.verify();
  });
});
