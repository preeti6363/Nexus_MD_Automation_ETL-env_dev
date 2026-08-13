import {HttpHeaders, HttpRequest} from '@angular/common/http';

import enoviaMasterFrameColumnSettingsMockResponse from './mock-data/enovia/master-frame-column-settings.mock.json';
import enoviaMasterMethodMatchColumnSettingsMockResponse from './mock-data/enovia/master-method-match-column-settings.mock.json';
import enoviaMasterSmeReviewColumnSettingsMockResponse from './mock-data/enovia/master-sme-review-column-settings.mock.json';
import enoviaMethodMatchColumnSettingsMockResponse from './mock-data/enovia/method-match-column-settings.mock.json';
import enoviaProductColumnSettingsMockResponse from './mock-data/enovia/product-column-settings.mock.json';
import enoviaSmeReviewColumnSettingsMockResponse from './mock-data/enovia/sme-review-column-settings.mock.json';
import enoviaTestMethodColumnSettingsMockResponse from './mock-data/enovia/test-method-column-settings.mock.json';
import {MockApiResponse, MockApiRoute} from '../mock-api.models';
import {createTableColumnSettingsMockRoutes} from './table-column-settings.mock-route';

interface TableColumnSettingsMockResponse {
  readonly table_id: string;
  readonly columns: readonly TableColumnSettingsColumnMockResponse[];
  readonly version?: number;
  readonly updated_at?: string;
}

interface TableColumnSettingsColumnMockResponse {
  readonly column_name: string;
  readonly column_label: string;
  readonly hidden: boolean;
  readonly order_num: number;
}

describe('tableColumnSettingsMockRoutes', () => {
  let routes: readonly MockApiRoute[];

  beforeEach(() => {
    routes = createTableColumnSettingsMockRoutes();
  });

  it('loads seed, saves runtime config, and then returns saved config for supported tableid', () => {
    const initialRequest = createRequest('GET', 'enovia.prod');
    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.prod',
      columns: [
        { column_name: 'PRODUCTDESC', column_label: 'Part Description', hidden: false, order_num: 0 },
        { column_name: 'U_REFERENCEKEY', column_label: 'Part GCAS', hidden: false, order_num: 1 },
        { column_name: 'U_REVISIONNUMBER', column_label: 'Part Revision', hidden: true, order_num: 2 },
      ],
    };
    const saveRequest = createRequest('PUT', 'enovia.prod', saveRequestBody);
    const reloadRequest = createRequest('GET', 'enovia.prod');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();
    expect(putRoute.match?.(saveRequest)).toBeTrue();
    expect(typeof getRoute.response).toBe('function');
    expect(typeof putRoute.response).toBe('function');

    const initialResponse = resolveRouteResponse(getRoute, initialRequest);
    expect(initialResponse).toEqual(enoviaProductColumnSettingsMockResponse);

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.prod');
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaProductColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));

    const reloadResponse = resolveRouteResponse(getRoute, reloadRequest);
    expect(reloadResponse).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.master-frame with 14 managed columns', () => {
    const initialRequest = createRequest('GET', 'enovia.master-frame');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaMasterFrameColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.master-frame');
    expect(initialResponse.columns.length).toBe(14);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'MASTER_VERSION',
      'S_NO',
      'TestMethodID',
      'S_CHARACTERISTIC',
      'S_CHARACTERISTIC_SPECIFICS',
      'S_APPLICATION',
      'S_TEST_METHOD_SPECIFICS',
      'S_TEST_GROUP',
      'PLANT_TESTING_LEVEL',
      'REPORT_TYPE',
      'RELEASE_CRITERIA',
      'ACTION_REQUIRED',
      'CRITICALITY_FACTOR',
      'RefKey',
    ]);

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-frame',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'RefKey',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.master-frame', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.master-frame');
    expect(saveResponse.columns.length).toBe(14);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaMasterFrameColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-frame'))).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.master-method-match with 8 managed columns and no default hidden columns', () => {
    const initialRequest = createRequest('GET', 'enovia.master-method-match');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaMasterMethodMatchColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.master-method-match');
    expect(initialResponse.columns.length).toBe(8);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'MASTER_VERSION',
      'source_label_s_field',
      'incoming_method_id',
      'incoming_reportable_parameter',
      'enovia_tm_specifics',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
    ]);
    expect(initialResponse.columns.map(column => column.column_name)).not.toContain('MASTER_GCAS');
    expect(initialResponse.columns.every(column => column.hidden === false)).toBeTrue();

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-method-match',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'nexus_parameter_list_id',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.master-method-match', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.master-method-match');
    expect(saveResponse.columns.length).toBe(8);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaMasterMethodMatchColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-method-match'))).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.test-method with 18 managed columns and no default hidden columns', () => {
    const initialRequest = createRequest('GET', 'enovia.test-method');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaTestMethodColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.test-method');
    expect(initialResponse.columns.length).toBe(18);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'S_GCAS',
      'BAP_TYPE',
      'BAP_SAP_DESCRIPTION',
      'S_NO',
      'TestMethodID',
      'S_CHARACTERISTIC',
      'S_CHARACTERISTIC_SPECIFICS',
      'S_APPLICATION',
      'S_TEST_METHOD_SPECIFICS',
      'S_TEST_GROUP',
      'PLANT_TESTING_LEVEL',
      'REPORT_TYPE',
      'RELEASE_CRITERIA',
      'ACTION_REQUIRED',
      'CRITICALITY_FACTOR',
      'RefKey',
      'MASTER_GCAS',
      'MASTER_VERSION',
    ]);
    expect(initialResponse.columns.map(column => column.column_name)).not.toContain('__selection');
    expect(initialResponse.columns.every(column => column.hidden === false)).toBeTrue();

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.test-method',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'MASTER_VERSION',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.test-method', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.test-method');
    expect(saveResponse.columns.length).toBe(18);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaTestMethodColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.test-method'))).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.master-sme-review with 7 managed columns and no default hidden columns', () => {
    const initialRequest = createRequest('GET', 'enovia.master-sme-review');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaMasterSmeReviewColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.master-sme-review');
    expect(initialResponse.columns.length).toBe(7);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'MASTER_VERSION',
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ]);
    expect(initialResponse.columns.map(column => column.column_name)).not.toContain('MASTER_GCAS');
    expect(initialResponse.columns.every(column => column.hidden === false)).toBeTrue();

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-sme-review',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'Refsys',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.master-sme-review', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.master-sme-review');
    expect(saveResponse.columns.length).toBe(7);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaMasterSmeReviewColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-sme-review'))).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.method-match with 13 managed columns and no default hidden columns', () => {
    const initialRequest = createRequest('GET', 'enovia.method-match');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaMethodMatchColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.method-match');
    expect(initialResponse.columns.length).toBe(13);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'source_label_s_field',
      'part_gcas',
      'part_type',
      'part_description',
      'incoming_method_id',
      'incoming_reportable_parameter',
      'enovia_tm_specifics',
      'existing_method_id',
      'existing_reportable_parameter',
      'nexus_parameter_list_id',
      'method_gcas',
      'MASTER_GCAS',
      'MASTER_VERSION',
    ]);
    expect(initialResponse.columns.map(column => column.column_name)).not.toContain('approve_match');
    expect(initialResponse.columns.every(column => column.hidden === false)).toBeTrue();

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.method-match',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'MASTER_VERSION',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.method-match', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.method-match');
    expect(saveResponse.columns.length).toBe(13);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaMethodMatchColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.method-match'))).toEqual(saveResponse);
  });

  it('loads and saves runtime config for enovia.sme-review with 8 managed columns and no default hidden columns', () => {
    const initialRequest = createRequest('GET', 'enovia.sme-review');
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');

    expect(getRoute.match?.(initialRequest)).toBeTrue();

    const initialResponse = resolveRouteResponse(getRoute, initialRequest) as TableColumnSettingsMockResponse;
    expect(initialResponse).toEqual(enoviaSmeReviewColumnSettingsMockResponse);
    expect(initialResponse.table_id).toBe('enovia.sme-review');
    expect(initialResponse.columns.length).toBe(8);
    expect(initialResponse.columns.map(column => column.column_name)).toEqual([
      'JoinKey',
      'PART_TYPE',
      'source_label_s_field',
      'TestMethodID',
      'TestMethodDesc',
      'Parameter_Consumable_Instrument',
      'RefKey',
      'Refsys',
    ]);
    expect(initialResponse.columns.map(column => column.column_name)).not.toContain('__selection');
    expect(initialResponse.columns.every(column => column.hidden === false)).toBeTrue();

    const saveRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.sme-review',
      columns: initialResponse.columns.map((column, index) => ({
        ...column,
        hidden: column.column_name === 'Refsys',
        order_num: index,
      })),
    };
    const saveRequest = createRequest('PUT', 'enovia.sme-review', saveRequestBody);

    expect(putRoute.match?.(saveRequest)).toBeTrue();

    const saveResponse = resolveRouteResponse(putRoute, saveRequest) as TableColumnSettingsMockResponse;
    expect(saveResponse.table_id).toBe('enovia.sme-review');
    expect(saveResponse.columns.length).toBe(8);
    expect(saveResponse.columns).toEqual(saveRequestBody.columns);
    expect(saveResponse.version).toBe(((enoviaSmeReviewColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(saveResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.sme-review'))).toEqual(saveResponse);
  });

  it('accepts empty columns as reset marker and returns it on next GET for enovia.prod', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.prod',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.prod', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.prod');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaProductColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.prod'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.master-frame', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-frame',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.master-frame', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.master-frame');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaMasterFrameColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-frame'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.master-method-match', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-method-match',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.master-method-match', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.master-method-match');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaMasterMethodMatchColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-method-match'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.method-match', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.method-match',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.method-match', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.method-match');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaMethodMatchColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.method-match'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.test-method', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.test-method',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.test-method', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.test-method');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaTestMethodColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.test-method'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.master-sme-review', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.master-sme-review',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.master-sme-review', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.master-sme-review');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaMasterSmeReviewColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.master-sme-review'))).toEqual(resetResponse);
  });

  it('accepts empty columns as reset marker for enovia.sme-review', () => {
    const getRoute = findRoute(routes, 'GET');
    const putRoute = findRoute(routes, 'PUT');
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.sme-review',
      columns: [],
    };

    const resetResponse = resolveRouteResponse(
      putRoute,
      createRequest('PUT', 'enovia.sme-review', resetRequestBody)
    ) as TableColumnSettingsMockResponse;

    expect(resetResponse.table_id).toBe('enovia.sme-review');
    expect(resetResponse.columns).toEqual([]);
    expect(resetResponse.version).toBe(((enoviaSmeReviewColumnSettingsMockResponse as TableColumnSettingsMockResponse).version || 0) + 1);
    expect(resetResponse.updated_at).toEqual(jasmine.any(String));
    expect(resolveRouteResponse(getRoute, createRequest('GET', 'enovia.sme-review'))).toEqual(resetResponse);
  });

  it('does not match unsupported tableid', () => {
    const unsupportedGetRequest = createRequest('GET', 'enovia.material');
    const unsupportedPutRequest = createRequest('PUT', 'enovia.material', { table_id: 'enovia.material', columns: [] });

    expect(findRoute(routes, 'GET').match?.(unsupportedGetRequest)).toBeFalse();
    expect(findRoute(routes, 'PUT').match?.(unsupportedPutRequest)).toBeFalse();
  });

  it('rejects save when body table_id differs from query tableid', () => {
    const putRoute = findRoute(routes, 'PUT');
    const response = resolveRouteResponse(putRoute, createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.material',
      columns: [createValidColumn('PRODUCTDESC')],
    })) as MockApiResponse;

    expectBadRequest(response, 'Request body table_id must match query parameter tableid.');
    expect(resolveRouteResponse(findRoute(routes, 'GET'), createRequest('GET', 'enovia.prod')))
      .toEqual(enoviaProductColumnSettingsMockResponse);
  });

  it('rejects save without body table_id and keeps runtime store unchanged', () => {
    const putRoute = findRoute(routes, 'PUT');
    const response = resolveRouteResponse(putRoute, createRequest('PUT', 'enovia.prod', {
      columns: [createValidColumn('PRODUCTDESC')],
    })) as MockApiResponse;

    expectBadRequest(response, 'Request body table_id is required.');
    expect(resolveRouteResponse(findRoute(routes, 'GET'), createRequest('GET', 'enovia.prod')))
      .toEqual(enoviaProductColumnSettingsMockResponse);
  });

  it('rejects save without columns array', () => {
    const response = resolveRouteResponse(findRoute(routes, 'PUT'), createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.prod',
    })) as MockApiResponse;

    expectBadRequest(response, 'Request body columns must be an array.');
  });

  it('rejects save with empty column_name', () => {
    const response = resolveRouteResponse(findRoute(routes, 'PUT'), createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.prod',
      columns: [{ column_name: '   ', column_label: 'Empty', hidden: false, order_num: 0 }],
    })) as MockApiResponse;

    expectBadRequest(response, 'Column at index 0 must have a non-empty column_name.');
  });

  it('rejects save with duplicate column_name', () => {
    const response = resolveRouteResponse(findRoute(routes, 'PUT'), createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.prod',
      columns: [
        createValidColumn('PRODUCTDESC', 0),
        createValidColumn('PRODUCTDESC', 1),
      ],
    })) as MockApiResponse;

    expectBadRequest(response, 'Duplicate column_name is not allowed: PRODUCTDESC.');
  });

  it('rejects save with invalid order_num', () => {
    const response = resolveRouteResponse(findRoute(routes, 'PUT'), createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.prod',
      columns: [{ column_name: 'PRODUCTDESC', column_label: 'Part Description', hidden: false, order_num: -1 }],
    })) as MockApiResponse;

    expectBadRequest(response, 'Column PRODUCTDESC must have order_num as a finite number greater than or equal to 0.');
  });

  it('bulk route requires the X-MDAuto-User header', () => {
    const bulkRoute = findRoute(routes, 'GET', BULK_TABLE_COLUMN_SETTINGS_PATH);
    const response = resolveRouteResponse(bulkRoute, createBulkRequest(undefined)) as MockApiResponse;

    expectBadRequest(response, 'Header X-MDAuto-User is required.');
  });

  it('bulk route returns every seeded table config sorted deterministically by table_id', () => {
    const bulkRoute = findRoute(routes, 'GET', BULK_TABLE_COLUMN_SETTINGS_PATH);
    const response = resolveRouteResponse(bulkRoute, createBulkRequest('user-a')) as { settings: readonly TableColumnSettingsMockResponse[] };

    expect(response.settings.map(entry => entry.table_id)).toEqual([
      'enovia.master-frame',
      'enovia.master-method-match',
      'enovia.master-sme-review',
      'enovia.method-match',
      'enovia.prod',
      'enovia.sme-review',
      'enovia.test-method',
    ]);
    expect(response.settings.find(entry => entry.table_id === 'enovia.prod'))
      .toEqual(enoviaProductColumnSettingsMockResponse as TableColumnSettingsMockResponse);
  });

  it('bulk route reflects a saved config from the shared runtime store', () => {
    const putRoute = findRoute(routes, 'PUT');
    const bulkRoute = findRoute(routes, 'GET', BULK_TABLE_COLUMN_SETTINGS_PATH);
    const savedColumns = [createValidColumn('PRODUCTDESC')];

    resolveRouteResponse(putRoute, createRequest('PUT', 'enovia.prod', {
      table_id: 'enovia.prod',
      columns: savedColumns,
    }));

    const response = resolveRouteResponse(bulkRoute, createBulkRequest('user-a')) as { settings: readonly TableColumnSettingsMockResponse[] };
    const savedEntry = response.settings.find(entry => entry.table_id === 'enovia.prod');

    expect(savedEntry?.columns).toEqual(savedColumns);
  });
});

function createRequest(method: string, tableId: string, body?: unknown): HttpRequest<unknown> {
  return new HttpRequest(method, `/mdauto/table-column-settings/?tableid=${encodeURIComponent(tableId)}`, body);
}

const BULK_TABLE_COLUMN_SETTINGS_PATH = '/mdauto/table-column-settings/all/';

function createBulkRequest(user: string | undefined): HttpRequest<unknown> {
  return new HttpRequest('GET', BULK_TABLE_COLUMN_SETTINGS_PATH, null, {
    headers: user === undefined ? undefined : new HttpHeaders({'X-MDAuto-User': user}),
  });
}

function createValidColumn(columnName: string, orderNum = 0): TableColumnSettingsColumnMockResponse {
  return {
    column_name: columnName,
    column_label: columnName,
    hidden: false,
    order_num: orderNum,
  };
}

function findRoute(
  routes: readonly MockApiRoute[],
  method: string,
  path: string = '/mdauto/table-column-settings/'
): MockApiRoute {
  const route = routes.find(candidate => candidate.method === method && candidate.path === path);
  expect(route).toBeDefined();
  return route as MockApiRoute;
}

function resolveRouteResponse(route: MockApiRoute, request: HttpRequest<unknown>): unknown {
  expect(typeof route.response).toBe('function');
  return (route.response as (httpRequest: HttpRequest<unknown>) => unknown)(request);
}

function expectBadRequest(response: MockApiResponse, detail: string): void {
  expect(response.status).toBe(400);
  expect((response.body as { readonly detail: string }).detail).toBe(detail);
}
