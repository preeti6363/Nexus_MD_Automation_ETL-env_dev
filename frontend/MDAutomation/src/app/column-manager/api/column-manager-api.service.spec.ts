import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';

import { environment } from 'src/environments/environment';

import { ColumnManagerColumn, ColumnManagerConfig } from '../models/column-manager.models';
import { ColumnManagerApiService } from './column-manager-api.service';
import {
  COLUMN_MANAGER_USER_HEADER,
  ColumnManagerUserKeyMissingError,
  ColumnManagerUserKeyResolver
} from './column-manager-user-key.resolver';

describe('ColumnManagerApiService', () => {
  let service: ColumnManagerApiService;
  let httpMock: HttpTestingController;
  let userKeyResolver: jasmine.SpyObj<ColumnManagerUserKeyResolver>;

  beforeEach(() => {
    userKeyResolver = jasmine.createSpyObj<ColumnManagerUserKeyResolver>('ColumnManagerUserKeyResolver', ['resolveUserKey']);
    userKeyResolver.resolveUserKey.and.returnValue('sample.user');

    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [
        ColumnManagerApiService,
        {
          provide: ColumnManagerUserKeyResolver,
          useValue: userKeyResolver
        }
      ]
    });

    service = TestBed.inject(ColumnManagerApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('loads remote column settings over HTTP by normalized table id and merges with defaults', () => {
    const defaults: ColumnManagerColumn[] = [
      { name: 'U_REFERENCEKEY', label: 'Part GCAS', hidden: false, orderNum: 0, canHide: false, metadata: { source: 'defaults' } },
      { name: 'SAMPLETYPEID', label: 'Part Type', hidden: false, orderNum: 1 },
      { name: 'PRODUCTDESC', label: 'Part Description', hidden: false, orderNum: 2 }
    ];

    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('  enovia.prod  ', defaults).subscribe((config) => {
      result = config;
    });

    expectColumnSettingsRequest('enovia.prod').flush({
      table_id: 'enovia.prod',
      version: 7,
      updated_at: '2026-06-18T00:00:00.000Z',
      columns: [
        { column_name: 'PRODUCTDESC', column_label: 'Ignored by merge', hidden: false, order_num: 0 },
        { column_name: 'U_REFERENCEKEY', column_label: 'Ignored by merge', hidden: true, order_num: 1 },
        { column_name: 'SAMPLETYPEID', column_label: 'Ignored by merge', hidden: true, order_num: 2 }
      ]
    });

    expect(result).toEqual({
      tableId: 'enovia.prod',
      version: 7,
      updatedAt: '2026-06-18T00:00:00.000Z',
      columns: [
        { name: 'PRODUCTDESC', label: 'Part Description', hidden: false, orderNum: 0 },
        { name: 'U_REFERENCEKEY', label: 'Part GCAS', hidden: false, orderNum: 1, canHide: false, metadata: { source: 'defaults' } },
        { name: 'SAMPLETYPEID', label: 'Part Type', hidden: true, orderNum: 2 }
      ]
    });
  });

  it('returns normalized defaults when remote column settings are unavailable', () => {
    const defaults = [
      { name: ' owner ', label: ' Owner ', hidden: true, orderNum: 3 },
      { name: ' status ', label: ' Status ', hidden: false, orderNum: 0 },
      { name: ' batchId ', label: ' Batch ID ', hidden: false, orderNum: 2 }
    ];

    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('  home.previousRuns  ', defaults).subscribe((config) => {
      result = config;
    });

    expectColumnSettingsRequest('home.previousRuns').flush(
      { detail: 'Not found' },
      { status: 404, statusText: 'Not Found' }
    );

    expect(result).toEqual({
      tableId: 'home.previousRuns',
      columns: [
        { name: 'owner', label: 'Owner', hidden: true, orderNum: 0 },
        { name: 'status', label: 'Status', hidden: false, orderNum: 1 },
        { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
      ]
    });
  });

  it('does not leak mutable references from loaded config', () => {
    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let firstResult: ColumnManagerConfig | undefined;

    service.loadColumnConfig('table.runs', defaults).subscribe((config) => {
      firstResult = config;
    });

    expectColumnSettingsRequest('table.runs').flush({
      table_id: 'table.runs',
      columns: [
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }
      ]
    });

    const mutableColumn = firstResult?.columns[0] as { label: string; hidden: boolean };
    mutableColumn.label = 'Mutated label';
    mutableColumn.hidden = true;

    let secondResult: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.runs', defaults).subscribe((config) => {
      secondResult = config;
    });

    expectColumnSettingsRequest('table.runs').flush({
      table_id: 'table.runs',
      columns: [
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }
      ]
    });

    expect(secondResult).toEqual({
      tableId: 'table.runs',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
  });

  it('saves config per table id and returns persisted version metadata', () => {
    const columns: ColumnManagerColumn[] = [
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0, canHide: false, metadata: { source: 'defaults' } },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 }
    ];

    let saved: ColumnManagerConfig | undefined;
    service.saveColumnConfig('table.one', columns).subscribe((config) => {
      saved = config;
    });

    const request = expectColumnSettingsRequest('table.one', 'PUT');
    expect(request.request.body).toEqual({
      table_id: 'table.one',
      columns: [
        { column_name: 'batchId', column_label: 'Batch ID', hidden: false, order_num: 0 },
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 1 },
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 2 }
      ]
    });
    expectBodyNotToContainUserIdentity(request.request.body);
    request.flush({
      table_id: 'table.one',
      version: 1,
      updated_at: '2026-06-18T01:00:00.000Z',
      columns: [
        { column_name: 'batchId', column_label: 'Batch ID', hidden: true, order_num: 0 },
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 1 },
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 2 }
      ]
    });

    expect(saved?.tableId).toBe('table.one');
    expect(saved?.columns).toEqual([
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0, canHide: false, metadata: { source: 'defaults' } },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 }
    ]);
    expect(saved?.version).toBe(1);
    expect(saved?.updatedAt).toBe('2026-06-18T01:00:00.000Z');
  });

  it('propagates HTTP save errors for facade-level UX handling', () => {
    const columns: ColumnManagerColumn[] = [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 }
    ];
    let saveError: HttpErrorResponse | undefined;

    service.saveColumnConfig('table.save-error', columns).subscribe({
      next: () => fail('Expected HTTP save error'),
      error: (error: HttpErrorResponse) => saveError = error
    });

    expectColumnSettingsRequest('table.save-error', 'PUT').flush(
      { detail: 'Save failed' },
      { status: 500, statusText: 'Internal Server Error' }
    );

    expect(saveError?.status).toBe(500);
    expect(saveError?.error).toEqual({ detail: 'Save failed' });
  });

  it('returns defaults without sending GET when user key is unavailable', () => {
    userKeyResolver.resolveUserKey.and.returnValue(null);
    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;

    service.loadColumnConfig('table.no-user', defaults).subscribe((config) => {
      result = config;
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/table-column-settings/`);
    expect(result).toEqual({
      tableId: 'table.no-user',
      columns: defaults
    });
  });

  it('propagates controlled save error without sending PUT when user key is unavailable', () => {
    userKeyResolver.resolveUserKey.and.returnValue(null);
    let saveError: ColumnManagerUserKeyMissingError | undefined;

    service.saveColumnConfig('table.no-user-save', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]).subscribe({
      next: () => fail('Expected missing user key save error'),
      error: (error: ColumnManagerUserKeyMissingError) => saveError = error
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/table-column-settings/`);
    expect(saveError instanceof ColumnManagerUserKeyMissingError).toBeTrue();
  });

  it('propagates controlled reset error without sending PUT when user key is unavailable', () => {
    userKeyResolver.resolveUserKey.and.returnValue(null);
    let resetError: ColumnManagerUserKeyMissingError | undefined;

    service.resetColumnConfig('table.no-user-reset').subscribe({
      next: () => fail('Expected missing user key reset error'),
      error: (error: ColumnManagerUserKeyMissingError) => resetError = error
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/table-column-settings/`);
    expect(resetError instanceof ColumnManagerUserKeyMissingError).toBeTrue();
  });

  it('preserves persisted order when a hidden column is between shown columns', () => {
    const defaults: ColumnManagerColumn[] = [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 },
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 2 }
    ];
    const savedColumns: ColumnManagerColumn[] = [
      { name: 'batchId', label: 'Batch ID', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: true, orderNum: 1 },
      { name: 'status', label: 'Status', hidden: false, orderNum: 2 }
    ];

    let loaded: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.ordered', defaults).subscribe((config) => {
      loaded = config;
    });

    expectColumnSettingsRequest('table.ordered').flush({
      table_id: 'table.ordered',
      columns: [
        { column_name: 'batchId', column_label: 'Batch ID', hidden: false, order_num: 0 },
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 1 },
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 2 }
      ]
    });

    expect(loaded?.columns).toEqual(savedColumns);
  });

  it('returns version metadata provided by consecutive HTTP saves for the same table', () => {
    let firstSave: ColumnManagerConfig | undefined;
    service.saveColumnConfig('table.versioned', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]).subscribe((config) => {
      firstSave = config;
    });
    expectColumnSettingsRequest('table.versioned', 'PUT').flush({
      table_id: 'table.versioned',
      version: 1,
      columns: [
        { column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }
      ]
    });

    let secondSave: ColumnManagerConfig | undefined;
    service.saveColumnConfig('table.versioned', [{ name: 'owner', label: 'Owner', hidden: false, orderNum: 0 }]).subscribe((config) => {
      secondSave = config;
    });
    expectColumnSettingsRequest('table.versioned', 'PUT').flush({
      table_id: 'table.versioned',
      version: 2,
      columns: [
        { column_name: 'owner', column_label: 'Owner', hidden: false, order_num: 0 }
      ]
    });

    expect(firstSave?.version).toBe(1);
    expect(secondSave?.version).toBe(2);
    expect(secondSave?.columns).toEqual([{ name: 'owner', label: 'Owner', hidden: false, orderNum: 0 }]);
  });

  it('sends save requests isolated by table id', () => {
    service.saveColumnConfig('table.alpha', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]).subscribe();
    service.saveColumnConfig('table.beta', [{ name: 'owner', label: 'Owner', hidden: true, orderNum: 0 }]).subscribe();

    const alphaRequest = expectColumnSettingsRequest('table.alpha', 'PUT');
    const betaRequest = expectColumnSettingsRequest('table.beta', 'PUT');

    expect(alphaRequest.request.body.table_id).toBe('table.alpha');
    expect(betaRequest.request.body.table_id).toBe('table.beta');

    alphaRequest.flush({
      table_id: 'table.alpha',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });
    betaRequest.flush({
      table_id: 'table.beta',
      columns: [{ column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 0 }]
    });
  });

  it('resets persisted config over HTTP with empty columns marker and returns registered defaults', () => {
    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    service.loadColumnConfig('table.resettable', defaults).subscribe();
    expectColumnSettingsRequest('table.resettable').flush(
      { detail: 'Not found' },
      { status: 404, statusText: 'Not Found' }
    );
    service.saveColumnConfig('table.resettable', [{ name: 'owner', label: 'Owner', hidden: true, orderNum: 0 }]).subscribe();
    expectColumnSettingsRequest('table.resettable', 'PUT').flush({
      table_id: 'table.resettable',
      columns: [
        { column_name: 'owner', column_label: 'Owner', hidden: true, order_num: 0 }
      ]
    });

    let resetResult: ColumnManagerConfig | undefined;
    service.resetColumnConfig('table.resettable').subscribe((config) => {
      resetResult = config;
    });

    const resetRequest = expectColumnSettingsRequest('table.resettable', 'PUT');
    expect(resetRequest.request.body).toEqual({
      table_id: 'table.resettable',
      columns: []
    });
    expectBodyNotToContainUserIdentity(resetRequest.request.body);
    resetRequest.flush({
      table_id: 'table.resettable',
      version: 3,
      updated_at: '2026-06-29T00:00:00.000Z',
      columns: []
    });

    expect(resetResult).toEqual({
      tableId: 'table.resettable',
      columns: [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]
    });
  });

  it('loads defaults when remote column settings contain the reset marker', () => {
    const defaults: ColumnManagerColumn[] = [
      { name: 'status', label: 'Status', hidden: false, orderNum: 0 },
      { name: 'owner', label: 'Owner', hidden: false, orderNum: 1 }
    ];
    let loadedResult: ColumnManagerConfig | undefined;

    service.loadColumnConfig('table.reset-marker', defaults).subscribe((config) => {
      loadedResult = config;
    });
    expectColumnSettingsRequest('table.reset-marker').flush({
      table_id: 'table.reset-marker',
      version: 4,
      updated_at: '2026-06-29T00:00:00.000Z',
      columns: []
    });

    expect(loadedResult).toEqual({
      tableId: 'table.reset-marker',
      version: 4,
      updatedAt: '2026-06-29T00:00:00.000Z',
      columns: defaults
    });
  });

  it('returns empty config after successful HTTP reset when defaults are not registered', () => {
    let result: ColumnManagerConfig | undefined;

    service.resetColumnConfig('  table.empty  ').subscribe((config) => {
      result = config;
    });

    const resetRequest = expectColumnSettingsRequest('table.empty', 'PUT');
    expect(resetRequest.request.body).toEqual({
      table_id: 'table.empty',
      columns: []
    });
    expectBodyNotToContainUserIdentity(resetRequest.request.body);
    resetRequest.flush({
      table_id: 'table.empty',
      columns: []
    });

    expect(result).toEqual({
      tableId: 'table.empty',
      columns: []
    });
  });

  it('propagates HTTP reset errors without returning local defaults', () => {
    service.loadColumnConfig('table.reset-error', [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]).subscribe();
    expectColumnSettingsRequest('table.reset-error').flush({
      table_id: 'table.reset-error',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });

    let resetError: HttpErrorResponse | undefined;
    service.resetColumnConfig('table.reset-error').subscribe({
      next: () => fail('Expected HTTP reset error'),
      error: (error: HttpErrorResponse) => resetError = error
    });

    expectColumnSettingsRequest('table.reset-error', 'PUT').flush(
      { detail: 'Reset failed' },
      { status: 500, statusText: 'Internal Server Error' }
    );

    expect(resetError?.status).toBe(500);
    expect(resetError?.error).toEqual({ detail: 'Reset failed' });
  });

  it('prefetches every saved config over the bulk endpoint and populates the cache for immediate cache-hit loads', () => {
    let prefetchCompleted = false;
    service.prefetchAllColumnConfigs().subscribe({ complete: () => prefetchCompleted = true });

    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.prefetched', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    expect(prefetchCompleted).toBeTrue();

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.prefetched', defaults).subscribe((config) => {
      result = config;
    });

    expect(result?.columns).toEqual([{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]);

    expectColumnSettingsRequest('table.prefetched').flush({
      table_id: 'table.prefetched',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });
  });

  it('propagates a controlled prefetch error without sending the bulk GET when user key is unavailable', () => {
    userKeyResolver.resolveUserKey.and.returnValue(null);
    let prefetchError: ColumnManagerUserKeyMissingError | undefined;

    service.prefetchAllColumnConfigs().subscribe({
      next: () => fail('Expected missing user key prefetch error'),
      error: (error: ColumnManagerUserKeyMissingError) => prefetchError = error
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/table-column-settings/all/`);
    expect(prefetchError instanceof ColumnManagerUserKeyMissingError).toBeTrue();
  });

  it('replaces the previous cache atomically so a table missing from a later prefetch is no longer served as cached', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.stale', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({ settings: [] });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.stale', defaults).subscribe((config) => {
      result = config;
    });

    expect(result).toBeUndefined();

    expectColumnSettingsRequest('table.stale').flush({
      table_id: 'table.stale',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });

    expect(result?.columns).toEqual([{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);
  });

  it('keeps the existing cache when a later bulk response is invalid', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.valid-cache', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    let prefetchError: Error | undefined;
    service.prefetchAllColumnConfigs().subscribe({
      error: (error: Error) => prefetchError = error
    });
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: '   ', columns: [] }
      ]
    });

    expect(prefetchError?.message).toBe('Table id is required');

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.valid-cache', defaults).subscribe((config) => {
      result = config;
    });

    expect(result?.columns).toEqual([{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]);
    expectColumnSettingsRequest('table.valid-cache').flush({
      table_id: 'table.valid-cache',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });
  });

  it('emits the cached config immediately and a second result once the synced effective columns changed', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.cache-changed', columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }] }
      ]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    const emissions: ColumnManagerConfig[] = [];
    service.loadColumnConfig('table.cache-changed', defaults).subscribe((config) => {
      emissions.push(config);
    });

    expect(emissions.length).toBe(1);
    expect(emissions[0].columns).toEqual([{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);

    expectColumnSettingsRequest('table.cache-changed').flush({
      table_id: 'table.cache-changed',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    expect(emissions.length).toBe(2);
    expect(emissions[1].columns).toEqual([{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]);
  });

  it('does not emit a second result when the synced effective columns are unchanged from the cached ones', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.cache-same', columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }] }
      ]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    const emissions: ColumnManagerConfig[] = [];
    service.loadColumnConfig('table.cache-same', defaults).subscribe((config) => {
      emissions.push(config);
    });

    expect(emissions.length).toBe(1);

    expectColumnSettingsRequest('table.cache-same').flush({
      table_id: 'table.cache-same',
      version: 9,
      updated_at: '2026-07-01T00:00:00.000Z',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });

    expect(emissions.length).toBe(1);
  });

  it('keeps the cached config and completes without error when the sync request fails', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.cache-error', columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }] }
      ]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    const emissions: ColumnManagerConfig[] = [];
    let completed = false;
    let errored = false;
    service.loadColumnConfig('table.cache-error', defaults).subscribe({
      next: (config) => emissions.push(config),
      error: () => errored = true,
      complete: () => completed = true
    });

    expectColumnSettingsRequest('table.cache-error').flush(
      { detail: 'Sync failed' },
      { status: 500, statusText: 'Internal Server Error' }
    );

    expect(errored).toBeFalse();
    expect(completed).toBeTrue();
    expect(emissions.length).toBe(1);
    expect(emissions[0].columns).toEqual([{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);
  });

  it('clears the previous user cache when the resolved user key changes, so the new user never sees stale cached settings', () => {
    service.prefetchAllColumnConfigs().subscribe();
    expectBulkColumnSettingsRequest().flush({
      settings: [
        { table_id: 'table.user-isolated', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    userKeyResolver.resolveUserKey.and.returnValue('other.user');

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.user-isolated', defaults).subscribe((config) => {
      result = config;
    });

    expect(result).toBeUndefined();

    const request = expectColumnSettingsRequest('table.user-isolated', 'GET', 'other.user');
    request.flush({
      table_id: 'table.user-isolated',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });

    expect(result?.columns).toEqual([{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }]);
  });

  it('ignores an in-flight bulk response after the resolved user changes', () => {
    service.prefetchAllColumnConfigs().subscribe();
    const firstUserRequest = expectBulkColumnSettingsRequest();

    userKeyResolver.resolveUserKey.and.returnValue('other.user');
    firstUserRequest.flush({
      settings: [
        { table_id: 'table.user-race', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.user-race', defaults).subscribe((config) => {
      result = config;
    });

    expect(result).toBeUndefined();
    expectColumnSettingsRequest('table.user-race', 'GET', 'other.user').flush({
      table_id: 'table.user-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });
    expect(result?.columns).toEqual(defaults);
  });

  it('does not emit an in-flight per-table response after the resolved user changes', () => {
    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    const emittedConfigs: ColumnManagerConfig[] = [];
    service.loadColumnConfig('table.user-get-race', defaults).subscribe((config) => {
      emittedConfigs.push(config);
    });
    const firstUserRequest = expectColumnSettingsRequest('table.user-get-race');

    userKeyResolver.resolveUserKey.and.returnValue('other.user');
    firstUserRequest.flush({
      table_id: 'table.user-get-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    expect(emittedConfigs).toEqual([]);

    let currentUserResult: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.user-get-race', defaults).subscribe((config) => {
      currentUserResult = config;
    });
    expectColumnSettingsRequest('table.user-get-race', 'GET', 'other.user').flush({
      table_id: 'table.user-get-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });
    expect(currentUserResult?.columns).toEqual(defaults);
  });

  it('does not let an older GET overwrite a newer successful save', () => {
    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let loaded: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.read-write-race', defaults).subscribe((config) => {
      loaded = config;
    });
    const staleGetRequest = expectColumnSettingsRequest('table.read-write-race');

    service.saveColumnConfig(
      'table.read-write-race',
      [{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]
    ).subscribe();
    expectColumnSettingsRequest('table.read-write-race', 'PUT').flush({
      table_id: 'table.read-write-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    staleGetRequest.flush({
      table_id: 'table.read-write-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }]
    });

    expect(loaded?.columns).toEqual([
      { name: 'status', label: 'Status', hidden: true, orderNum: 0 }
    ]);
  });

  it('does not let an older bulk response replace a newer successful save', () => {
    service.prefetchAllColumnConfigs().subscribe();
    const staleBulkRequest = expectBulkColumnSettingsRequest();

    service.saveColumnConfig(
      'table.bulk-write-race',
      [{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]
    ).subscribe();
    expectColumnSettingsRequest('table.bulk-write-race', 'PUT').flush({
      table_id: 'table.bulk-write-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    staleBulkRequest.flush({
      settings: [
        { table_id: 'table.bulk-write-race', columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }] }
      ]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let loaded: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.bulk-write-race', defaults).subscribe((config) => {
      loaded = config;
    });

    expect(loaded?.columns).toEqual([
      { name: 'status', label: 'Status', hidden: true, orderNum: 0 }
    ]);
    expectColumnSettingsRequest('table.bulk-write-race').flush({
      table_id: 'table.bulk-write-race',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });
  });

  it('keeps a newer per-table GET while still caching the other tables from an older bulk response', () => {
    service.prefetchAllColumnConfigs().subscribe();
    const bulkRequest = expectBulkColumnSettingsRequest();

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let firstTableResult: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.concurrent-get', defaults).subscribe((config) => {
      firstTableResult = config;
    });
    expectColumnSettingsRequest('table.concurrent-get').flush({
      table_id: 'table.concurrent-get',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    bulkRequest.flush({
      settings: [
        { table_id: 'table.concurrent-get', columns: [{ column_name: 'status', column_label: 'Status', hidden: false, order_num: 0 }] },
        { table_id: 'table.bulk-sibling', columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }] }
      ]
    });

    expect(firstTableResult?.columns).toEqual([
      { name: 'status', label: 'Status', hidden: true, orderNum: 0 }
    ]);

    let siblingResult: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.bulk-sibling', defaults).subscribe((config) => {
      siblingResult = config;
    });
    expect(siblingResult?.columns).toEqual([
      { name: 'status', label: 'Status', hidden: true, orderNum: 0 }
    ]);
    expectColumnSettingsRequest('table.bulk-sibling').flush({
      table_id: 'table.bulk-sibling',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });
  });

  it('updates the cache after a successful save so a subsequent load emits the saved config immediately from cache', () => {
    service.saveColumnConfig('table.save-then-load', [{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]).subscribe();
    expectColumnSettingsRequest('table.save-then-load', 'PUT').flush({
      table_id: 'table.save-then-load',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.save-then-load', defaults).subscribe((config) => {
      result = config;
    });

    expect(result?.columns).toEqual([{ name: 'status', label: 'Status', hidden: true, orderNum: 0 }]);

    expectColumnSettingsRequest('table.save-then-load').flush({
      table_id: 'table.save-then-load',
      columns: [{ column_name: 'status', column_label: 'Status', hidden: true, order_num: 0 }]
    });
  });

  it('updates the cache after a successful reset so a subsequent load emits from cache immediately', () => {
    service.resetColumnConfig('table.reset-then-load').subscribe();
    expectColumnSettingsRequest('table.reset-then-load', 'PUT').flush({
      table_id: 'table.reset-then-load',
      columns: []
    });

    const defaults = [{ name: 'status', label: 'Status', hidden: false, orderNum: 0 }];
    let result: ColumnManagerConfig | undefined;
    service.loadColumnConfig('table.reset-then-load', defaults).subscribe((config) => {
      result = config;
    });

    expect(result?.columns).toEqual(defaults);

    expectColumnSettingsRequest('table.reset-then-load').flush({
      table_id: 'table.reset-then-load',
      columns: []
    });
  });

  function expectColumnSettingsRequest(tableId: string, method = 'GET', expectedUser = 'sample.user') {
    const request = httpMock.expectOne(req =>
      req.method === method &&
      req.url === `${environment.apiUrl}mdauto/table-column-settings/` &&
      req.params.get('tableid') === tableId
    );

    expect(request.request.method).toBe(method);
    expect(request.request.headers.get(COLUMN_MANAGER_USER_HEADER)).toBe(expectedUser);

    return request;
  }

  function expectBulkColumnSettingsRequest(expectedUser = 'sample.user') {
    const request = httpMock.expectOne(req =>
      req.method === 'GET' &&
      req.url === `${environment.apiUrl}mdauto/table-column-settings/all/`
    );

    expect(request.request.headers.get(COLUMN_MANAGER_USER_HEADER)).toBe(expectedUser);

    return request;
  }

  function expectBodyNotToContainUserIdentity(body: Record<string, unknown>): void {
    expect(body['username']).toBeUndefined();
    expect(body['user']).toBeUndefined();
    expect(body['user_key']).toBeUndefined();
    expect(body['userKey']).toBeUndefined();
    expect(JSON.stringify(body)).not.toContain('sample.user');
  }
});
