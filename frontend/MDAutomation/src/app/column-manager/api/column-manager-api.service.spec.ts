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

  function expectColumnSettingsRequest(tableId: string, method = 'GET') {
    const request = httpMock.expectOne(req =>
      req.method === method &&
      req.url === `${environment.apiUrl}mdauto/table-column-settings/` &&
      req.params.get('tableid') === tableId
    );

    expect(request.request.method).toBe(method);
    expect(request.request.headers.get(COLUMN_MANAGER_USER_HEADER)).toBe('sample.user');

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
