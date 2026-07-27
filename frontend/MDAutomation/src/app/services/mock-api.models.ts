import {HttpRequest} from '@angular/common/http';
import {InjectionToken} from '@angular/core';

export type MockApiJsonPrimitive = string | number | boolean | null;
export type MockApiPlainBody = MockApiJsonPrimitive | readonly MockApiPlainBody[] | MockApiJsonObject;

export interface MockApiJsonObject {
  readonly [key: string]: MockApiPlainBody | undefined;
}

export interface MockApiResponse {
  readonly mockResponse: true;
  readonly status?: number;
  readonly statusText?: string;
  readonly body: MockApiPlainBody;
  readonly headers?: Readonly<Record<string, string | readonly string[]>>;
}

export type MockApiRouteStaticResponse = MockApiPlainBody | MockApiResponse;
export type MockApiRouteResponseResolver = (request: HttpRequest<unknown>) => MockApiRouteStaticResponse;
export type MockApiRouteResponse = MockApiRouteStaticResponse | MockApiRouteResponseResolver;

export interface MockApiRoute {
  readonly method: string;
  readonly path: string;
  readonly response: MockApiRouteResponse;
  readonly match?: (request: HttpRequest<unknown>) => boolean;
}

export const MOCK_API_ROUTES = new InjectionToken<readonly MockApiRoute[]>('MOCK_API_ROUTES', {
  factory: () => [],
});
