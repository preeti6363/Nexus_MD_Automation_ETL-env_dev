import {HTTP_INTERCEPTORS, HttpClient, HttpErrorResponse} from '@angular/common/http';
import {HttpClientTestingModule, HttpTestingController} from '@angular/common/http/testing';
import {TestBed} from '@angular/core/testing';

import enoviaProductColumnSettingsMockResponse from './mock-api/mock-data/enovia/product-column-settings.mock.json';
import masterframeApiMockResponse from './mock-api/mock-data/enovia/masterframeapi.mock.json';
import mastermatchingApiMockResponse from './mock-api/mock-data/enovia/mastermatchingapi.mock.json';
import productApiMockResponse from './mock-api/mock-data/enovia/productapi.mock.json';
import {masterframeApiMockRoute} from './mock-api/masterframe-api.mock-route';
import {mastermatchingApiMockRoute} from './mock-api/mastermatching-api.mock-route';
import {productApiMockRoute} from './mock-api/product-api.mock-route';
import {createTableColumnSettingsMockRoutes} from './mock-api/table-column-settings.mock-route';
import {environment} from 'src/environments/environment';
import {MockApiInterceptor} from './mock-api.interceptor';
import {MOCK_API_ROUTES, MockApiRoute} from './mock-api.models';

interface ProductApiMockResponse {
  products: unknown[];
  readonly product_load?: unknown[];
  readonly product_api_call?: unknown;
}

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

const badRequestMockRoute: MockApiRoute = {
  method: 'GET',
  path: '/mdauto/mock-error/',
  response: {
    mockResponse: true,
    status: 400,
    statusText: 'Bad Request',
    body: {detail: 'Invalid mock request'},
  },
};

const serverErrorMockRoute: MockApiRoute = {
  method: 'GET',
  path: '/mdauto/mock-server-error/',
  response: () => ({
    mockResponse: true,
    status: 500,
    statusText: 'Internal Server Error',
    body: {detail: 'Mock server error'},
  }),
};

const plainStatusBodyMockRoute: MockApiRoute = {
  method: 'GET',
  path: '/mdauto/plain-status-body/',
  response: {
    status: 'OK',
    body: {value: 1},
  },
};

describe('MockApiInterceptor', () => {
  let httpClient: HttpClient;
  let httpMock: HttpTestingController;
  let originalMockData: boolean;

  beforeEach(() => {
    originalMockData = environment.mockData;

    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [
        {
          provide: HTTP_INTERCEPTORS,
          useClass: MockApiInterceptor,
          multi: true,
        },
        {
          provide: MOCK_API_ROUTES,
          useValue: [
            productApiMockRoute,
            masterframeApiMockRoute,
            mastermatchingApiMockRoute,
            ...createTableColumnSettingsMockRoutes(),
            badRequestMockRoute,
            serverErrorMockRoute,
            plainStatusBodyMockRoute,
          ],
        },
      ],
    });

    httpClient = TestBed.inject(HttpClient);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    environment.mockData = originalMockData;
    httpMock.verify();
  });

  it('should return productapi mock response when mockData is enabled', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post(`${environment.apiUrl}mdauto/productapi/`, {GCAS: '80325014'})
      .subscribe(response => responseBody = response);

    httpMock.expectNone(`${environment.apiUrl}mdauto/productapi/`);
    expect(responseBody).toEqual(productApiMockResponse);
  });

  it('should return masterframeapi mock response when mockData is enabled', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post(`${environment.apiUrl}mdauto/masterframeapi/`, {product: []})
      .subscribe(response => responseBody = response);

    httpMock.expectNone(`${environment.apiUrl}mdauto/masterframeapi/`);
    expect(responseBody).toEqual(masterframeApiMockResponse);
  });

  it('should return mastermatchingapi mock response when mockData is enabled', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post(`${environment.apiUrl}mdauto/mastermatchingapi/`, {master_match: []})
      .subscribe(response => responseBody = response);

    httpMock.expectNone(`${environment.apiUrl}mdauto/mastermatchingapi/`);
    expect(responseBody).toEqual(mastermatchingApiMockResponse as unknown);
  });

  it('should return table column settings mock response for matching tableid', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.get(`${environment.apiUrl}mdauto/table-column-settings/`, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => responseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(responseBody).toEqual(enoviaProductColumnSettingsMockResponse);
  });

  it('should update table column settings runtime store for matching tableid', () => {
    environment.mockData = true;
    let saveResponseBody: unknown;
    let loadResponseBody: unknown;
    const savedRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.prod',
      columns: [
        { column_name: 'PRODUCTDESC', column_label: 'Part Description', hidden: false, order_num: 0 },
        { column_name: 'U_REFERENCEKEY', column_label: 'Part GCAS', hidden: false, order_num: 1 },
        { column_name: 'U_REVISIONNUMBER', column_label: 'Part Revision', hidden: true, order_num: 2 },
      ],
    };

    httpClient.put(`${environment.apiUrl}mdauto/table-column-settings/`, savedRequestBody, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => saveResponseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(saveResponseBody).toEqual({
      ...savedRequestBody,
      version: 2,
      updated_at: jasmine.any(String),
    });

    httpClient.get(`${environment.apiUrl}mdauto/table-column-settings/`, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => loadResponseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(loadResponseBody).toEqual(saveResponseBody);
  });

  it('should handle table column settings reset marker without backend request', () => {
    environment.mockData = true;
    let saveResponseBody: unknown;
    let loadResponseBody: unknown;
    const resetRequestBody: TableColumnSettingsMockResponse = {
      table_id: 'enovia.prod',
      columns: [],
    };

    httpClient.put(`${environment.apiUrl}mdauto/table-column-settings/`, resetRequestBody, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => saveResponseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(saveResponseBody).toEqual({
      ...resetRequestBody,
      version: 2,
      updated_at: jasmine.any(String),
    });

    httpClient.get(`${environment.apiUrl}mdauto/table-column-settings/`, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => loadResponseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(loadResponseBody).toEqual(saveResponseBody);
  });

  it('should pass table column settings request through for unsupported tableid', () => {
    environment.mockData = true;
    let responseBody: unknown;
    const backendResponse = {table_id: 'enovia.material', columns: []};

    httpClient.get(`${environment.apiUrl}mdauto/table-column-settings/`, { params: { tableid: 'enovia.material' } })
      .subscribe(response => responseBody = response);

    const request = httpMock.expectOne(req =>
      req.url === `${environment.apiUrl}mdauto/table-column-settings/` &&
      req.params.get('tableid') === 'enovia.material'
    );
    expect(request.request.method).toBe('GET');
    request.flush(backendResponse);

    expect(responseBody).toEqual(backendResponse);
  });

  it('should surface mock 400 response through HttpClient error path', () => {
    environment.mockData = true;
    let errorResponse: HttpErrorResponse | undefined;

    httpClient.get(`${environment.apiUrl}mdauto/mock-error/`).subscribe({
      next: () => fail('Expected mock error response'),
      error: (error: HttpErrorResponse) => errorResponse = error,
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/mock-error/`);
    expect(errorResponse?.status).toBe(400);
    expect(errorResponse?.statusText).toBe('Bad Request');
    expect(errorResponse?.error).toEqual({detail: 'Invalid mock request'});
  });

  it('should surface dynamic mock 500 response through HttpClient error path', () => {
    environment.mockData = true;
    let errorResponse: HttpErrorResponse | undefined;

    httpClient.get(`${environment.apiUrl}mdauto/mock-server-error/`).subscribe({
      next: () => fail('Expected mock server error response'),
      error: (error: HttpErrorResponse) => errorResponse = error,
    });

    httpMock.expectNone(`${environment.apiUrl}mdauto/mock-server-error/`);
    expect(errorResponse?.status).toBe(500);
    expect(errorResponse?.statusText).toBe('Internal Server Error');
    expect(errorResponse?.error).toEqual({detail: 'Mock server error'});
  });

  it('should surface table column settings validation errors through HttpClient error path', () => {
    environment.mockData = true;
    let errorResponse: HttpErrorResponse | undefined;
    let reloadResponseBody: unknown;

    httpClient.put(`${environment.apiUrl}mdauto/table-column-settings/`, {
      columns: [
        { column_name: 'PRODUCTDESC', column_label: 'Part Description', hidden: false, order_num: 0 },
      ],
    }, { params: { tableid: 'enovia.prod' } }).subscribe({
      next: () => fail('Expected table-column-settings validation error response'),
      error: (error: HttpErrorResponse) => errorResponse = error,
    });

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(errorResponse?.status).toBe(400);
    expect(errorResponse?.error).toEqual({detail: 'Request body table_id is required.'});

    httpClient.get(`${environment.apiUrl}mdauto/table-column-settings/`, { params: { tableid: 'enovia.prod' } })
      .subscribe(response => reloadResponseBody = response);

    httpMock.expectNone(request => request.url === `${environment.apiUrl}mdauto/table-column-settings/`);
    expect(reloadResponseBody).toEqual(enoviaProductColumnSettingsMockResponse);
  });

  it('should treat plain payload with status and body fields as a 200 response body', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.get(`${environment.apiUrl}mdauto/plain-status-body/`)
      .subscribe(response => responseBody = response);

    httpMock.expectNone(`${environment.apiUrl}mdauto/plain-status-body/`);
    expect(responseBody).toEqual({
      status: 'OK',
      body: {value: 1},
    });
  });

  it('should pass table column settings save request through for unsupported tableid', () => {
    environment.mockData = true;
    let responseBody: unknown;
    const backendResponse = {table_id: 'enovia.material', columns: [], version: 3};

    httpClient.put(`${environment.apiUrl}mdauto/table-column-settings/`, { table_id: 'enovia.material', columns: [] }, {
      params: { tableid: 'enovia.material' }
    }).subscribe(response => responseBody = response);

    const request = httpMock.expectOne(req =>
      req.url === `${environment.apiUrl}mdauto/table-column-settings/` &&
      req.params.get('tableid') === 'enovia.material'
    );
    expect(request.request.method).toBe('PUT');
    request.flush(backendResponse);

    expect(responseBody).toEqual(backendResponse);
  });

  it('should pass productapi request through when mockData is disabled', () => {
    environment.mockData = false;
    let responseBody: unknown;
    const backendResponse = {products: []};

    httpClient.post(`${environment.apiUrl}mdauto/productapi/`, {GCAS: '80325014'})
      .subscribe(response => responseBody = response);

    const request = httpMock.expectOne(`${environment.apiUrl}mdauto/productapi/`);
    expect(request.request.method).toBe('POST');
    request.flush(backendResponse);

    expect(responseBody).toEqual(backendResponse);
  });

  it('should pass mastermatchingapi request through when mockData is disabled', () => {
    environment.mockData = false;
    let responseBody: unknown;
    const backendResponse = {master_match: []};

    httpClient.post(`${environment.apiUrl}mdauto/mastermatchingapi/`, {master_match: []})
      .subscribe(response => responseBody = response);

    const request = httpMock.expectOne(`${environment.apiUrl}mdauto/mastermatchingapi/`);
    expect(request.request.method).toBe('POST');
    request.flush(backendResponse);

    expect(responseBody).toEqual(backendResponse);
  });

  it('should pass non-mocked endpoint through when mockData is enabled', () => {
    environment.mockData = true;
    let responseBody: unknown;
    const backendResponse = {ok: true};

    httpClient.post(`${environment.apiUrl}mdauto/testmethodapi/`, {})
      .subscribe(response => responseBody = response);

    const request = httpMock.expectOne(`${environment.apiUrl}mdauto/testmethodapi/`);
    expect(request.request.method).toBe('POST');
    request.flush(backendResponse);

    expect(responseBody).toEqual(backendResponse);
  });

  it('should match productapi mock by path regardless of host and trailing slash', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post('https://example.test/mdauto/productapi', {})
      .subscribe(response => responseBody = response);

    httpMock.expectNone('https://example.test/mdauto/productapi');
    expect(responseBody).toEqual(productApiMockResponse);
  });

  it('should match masterframeapi mock by path regardless of host and trailing slash', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post('https://example.test/mdauto/masterframeapi', {})
      .subscribe(response => responseBody = response);

    httpMock.expectNone('https://example.test/mdauto/masterframeapi');
    expect(responseBody).toEqual(masterframeApiMockResponse);
  });

  it('should match mastermatchingapi mock by path regardless of host and trailing slash', () => {
    environment.mockData = true;
    let responseBody: unknown;

    httpClient.post('https://example.test/mdauto/mastermatchingapi', {})
      .subscribe(response => responseBody = response);

    httpMock.expectNone('https://example.test/mdauto/mastermatchingapi');
    expect(responseBody).toEqual(mastermatchingApiMockResponse as unknown);
  });

  it('should return a defensive copy of the mock response', () => {
    environment.mockData = true;
    let firstResponse: ProductApiMockResponse | undefined;
    let secondResponse: unknown;

    httpClient.post('https://example.test/mdauto/productapi/', {})
      .subscribe(response => firstResponse = response as ProductApiMockResponse);

    expect(firstResponse).toBeDefined();
    firstResponse!.products = [];

    httpClient.post('https://example.test/mdauto/productapi/', {})
      .subscribe(response => secondResponse = response);

    httpMock.expectNone('https://example.test/mdauto/productapi/');
    expect(secondResponse).toEqual(productApiMockResponse);
  });

});

