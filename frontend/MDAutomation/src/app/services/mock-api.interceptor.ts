import {Injectable, inject} from '@angular/core';
import {
  HttpErrorResponse,
  HttpEvent,
  HttpHandler,
  HttpHeaders,
  HttpInterceptor,
  HttpRequest,
  HttpResponse,
} from '@angular/common/http';
import {Observable, of, throwError} from 'rxjs';

import {environment} from 'src/environments/environment';
import {MOCK_API_ROUTES, MockApiResponse, MockApiRoute, MockApiRouteStaticResponse} from './mock-api.models';

@Injectable()
export class MockApiInterceptor implements HttpInterceptor {
  private readonly mockRoutes = inject(MOCK_API_ROUTES);

  intercept(request: HttpRequest<unknown>, next: HttpHandler): Observable<HttpEvent<unknown>> {
    if (environment.mockData !== true) {
      return next.handle(request);
    }

    const mockRoute = findMockRoute(request, this.mockRoutes);

    if (!mockRoute) {
      return next.handle(request);
    }

    const resolvedResponse = normalizeMockResponse(resolveMockResponse(mockRoute, request));
    const responseBody = cloneMockResponse(resolvedResponse.body);
    const responseHeaders = createHttpHeaders(resolvedResponse.headers);

    if (resolvedResponse.status >= 400) {
      return throwError(new HttpErrorResponse({
        error: responseBody,
        headers: responseHeaders,
        status: resolvedResponse.status,
        statusText: resolvedResponse.statusText,
        url: request.url,
      }));
    }

    return of(new HttpResponse({
      status: resolvedResponse.status,
      statusText: resolvedResponse.statusText,
      headers: responseHeaders,
      body: responseBody,
      url: request.url,
    }));
  }
}

function findMockRoute(
  request: HttpRequest<unknown>,
  mockRoutes: readonly MockApiRoute[]
): MockApiRoute | undefined {
  const requestMethod = request.method.toUpperCase();
  const requestPath = normalizePath(request.url);

  return mockRoutes.find(route =>
    route.method.toUpperCase() === requestMethod &&
    route.path === requestPath &&
    (route.match ? route.match(request) : true)
  );
}

function resolveMockResponse(route: MockApiRoute, request: HttpRequest<unknown>): MockApiRouteStaticResponse {
  return typeof route.response === 'function'
    ? route.response(request)
    : route.response;
}

function normalizeMockResponse(response: MockApiRouteStaticResponse): Required<Pick<MockApiResponse, 'status' | 'body'>> & Omit<MockApiResponse, 'mockResponse'> {
  if (isMockApiResponse(response)) {
    return {
      ...response,
      status: response.status || 200,
    };
  }

  return {
    status: 200,
    body: response,
  };
}

function isMockApiResponse(response: MockApiRouteStaticResponse): response is MockApiResponse {
  return typeof response === 'object'
    && response !== null
    && (response as { mockResponse?: unknown }).mockResponse === true
    && 'body' in response
    && ('status' in response ? typeof (response as { status?: unknown }).status === 'number' : true)
    && ('headers' in response ? isMockApiResponseHeaders((response as { headers?: unknown }).headers) : true);
}

function isMockApiResponseHeaders(headers: unknown): headers is Readonly<Record<string, string | readonly string[]>> {
  if (!headers || typeof headers !== 'object' || Array.isArray(headers)) {
    return false;
  }

  return Object.keys(headers).every((headerName) => {
    const headerValue = (headers as Record<string, unknown>)[headerName];
    return typeof headerValue === 'string'
      || (Array.isArray(headerValue) && headerValue.every((value) => typeof value === 'string'));
  });
}

function createHttpHeaders(headers: MockApiResponse['headers']): HttpHeaders | undefined {
  if (!headers) {
    return undefined;
  }

  const mutableHeaders: Record<string, string | string[]> = {};

  Object.keys(headers).forEach((headerName) => {
    const headerValue = headers[headerName];
    mutableHeaders[headerName] = typeof headerValue === 'string'
      ? headerValue
      : [...headerValue];
  });

  return new HttpHeaders(mutableHeaders);
}

function normalizePath(url: string): string {
  const parsedUrl = new URL(url, 'http://mock.local');
  const path = parsedUrl.pathname.startsWith('/')
    ? parsedUrl.pathname
    : `/${parsedUrl.pathname}`;

  return path.endsWith('/') ? path : `${path}/`;
}

function cloneMockResponse(response: unknown): unknown {
  if (response === undefined || response === null) {
    return response;
  }

  return JSON.parse(JSON.stringify(response));
}
