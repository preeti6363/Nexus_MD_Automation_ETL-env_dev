# Local API mocking

## Table of contents

1. [Purpose and boundaries](#purpose-and-boundaries)
2. [How local mocking works](#how-local-mocking-works)
3. [How to add another mock](#how-to-add-another-mock)
4. [Mock write responses and validation](#mock-write-responses-and-validation)
5. [How to use it locally](#how-to-use-it-locally)
6. [Quality gate](#quality-gate)

---

## Purpose and boundaries

This is a local-only API mocking mechanism for frontend development in `frontend/MDAutomation`. It lets a developer decide which Angular `HttpClient` requests should return checked-in JSON responses while running the app with the `local` configuration.

Mock data must never be enabled, imported, bundled, deployed, or served by any non-local environment. Do not add mock conditions directly in components or feature services; extend only the local mock registry described here.

---

## Terminology note

- **Local mock route** — a `MockApiRoute` registered only by the local route registry. It decides whether a matching `HttpClient` request should return local mock data or pass through to the backend.
- **Runtime store** — an in-memory object owned by a local route module for the current browser/session runtime. It can be updated by local write mocks, but it never writes back to checked-in files.
- **Seed JSON** — checked-in JSON data used to initialize a local mock or runtime store. Seed files must stay immutable from frontend code.
- **Mock response envelope** — an explicit `{ mockResponse: true, status, statusText, body }` wrapper used when a mock needs to control HTTP metadata, especially error statuses.

---

## How local mocking works

- `environment.mockData` controls whether mocking is active at runtime.
- `MockApiInterceptor` in `src/app/services/mock-api.interceptor.ts` intercepts `HttpClient` requests only when `environment.mockData === true`.
- Mock routes are provided through the DI token `MOCK_API_ROUTES` from `src/app/services/mock-api.models.ts`.
- The default registry, `src/app/services/mock-api.routes.ts`, is intentionally empty. This prevents mock JSON imports from entering non-local builds.
- The `local` configuration in `angular.json` replaces `mock-api.routes.ts` with `mock-api.routes.local.ts`. Only the local registry and local-only route modules imported from it may import mock JSON files.
- Mock JSON files live under `src/app/services/mock-api/mock-data/<domain>/`.
- Local route modules live under `src/app/services/mock-api/` and keep route-specific mock logic out of `mock-api.routes.local.ts`.
- Column settings routes are implemented and tested in `table-column-settings.mock-route.ts`, but their spread remains intentionally commented out in `mock-api.routes.local.ts`; therefore these routes currently pass through to the backend even in the `local` configuration.
- Routes available in the local mock modules (subject to the registry note above):
  - `POST /mdauto/productapi/`, returning `src/app/services/mock-api/mock-data/enovia/productapi.mock.json`,
  - `POST /mdauto/masterframeapi/`, returning `src/app/services/mock-api/mock-data/enovia/masterframeapi.mock.json`,
  - `POST /mdauto/mastermatchingapi/`, returning `src/app/services/mock-api/mock-data/enovia/mastermatchingapi.mock.json`,
  - available after enabling the column-settings route spread: `GET /mdauto/table-column-settings/all/`, returning every saved column config for the current user (`{ settings: TableColumnConfigDto[] }`, sorted deterministically by `table_id`) from the same shared runtime store as the per-table routes below; requires the `X-MDAuto-User` header (missing header → `400`),
  - `GET /mdauto/table-column-settings/?tableid=enovia.prod`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/product-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.prod`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.master-frame`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/master-frame-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.master-frame`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.test-method`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/test-method-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.test-method`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.master-method-match`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/master-method-match-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.master-method-match`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.method-match`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/method-match-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.method-match`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.master-sme-review`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/master-sme-review-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.master-sme-review`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker,
  - `GET /mdauto/table-column-settings/?tableid=enovia.sme-review`, returning user column settings from a local runtime store seeded with `src/app/services/mock-api/mock-data/enovia/sme-review-column-settings.mock.json`,
  - `PUT /mdauto/table-column-settings/?tableid=enovia.sme-review`, updating the same local runtime store for the current browser session; `columns: []` is accepted as the reset marker.

The column settings JSON file is a seed only. The local save/reset mock does not edit files in `src/app/...`; after a full page refresh the runtime store is initialized from the checked-in JSON again.

---

## How to add another mock

1. Add the response JSON file under `frontend/MDAutomation/src/app/services/mock-api/mock-data/<domain>/`.
2. Do not import mock JSON files in the interceptor, components, feature services, or any file used by non-local builds.
3. Add a local-only route module under `src/app/services/mock-api/`. For a static endpoint use `response` directly:

```ts
import someMockResponse from './mock-data/example/some-endpoint.mock.json';
import {MockApiRoute} from '../mock-api.models';

export const exampleMockRoute: MockApiRoute = {
  method: 'GET',
  path: '/api/example/',
  response: someMockResponse,
};
```

4. Register the new route in `src/app/services/mock-api.routes.local.ts`. Keep this file as a composition root only:

```ts
import {exampleMockRoute} from './mock-api/example.mock-route';
import {MockApiRoute} from './mock-api.models';

export const mockApiRoutes: readonly MockApiRoute[] = [
  exampleMockRoute,
];
```

For a parameterized endpoint, add a local-only matcher and response resolver inside the dedicated route module. This keeps unsupported parameters passing through to the backend and avoids bundling mock JSON in non-local builds:

```ts
const tableColumnSettingsByTableId: Readonly<Record<string, unknown>> = {
  'example.table': exampleTableSettingsMockResponse,
};

export const exampleTableSettingsMockRoutes: readonly MockApiRoute[] = [
  {
    method: 'GET',
    path: '/api/table-settings/',
    match: request => Boolean(tableColumnSettingsByTableId[request.params.get('tableid') || '']),
    response: request => tableColumnSettingsByTableId[request.params.get('tableid') || ''],
  },
];
```

If the endpoint needs local write behavior, keep JSON files as immutable seeds and update an in-memory runtime store in the dedicated route module. Do not write mock changes back to checked-in JSON files from frontend code.

Local write mocks should validate the minimal DTO contract before saving into a runtime store. At minimum, validate required collection fields, stable identifiers such as `table_id` / `tableid`, non-empty item keys, duplicate keys, and order fields that the real backend is expected to reject. This prevents local mocks from silently accepting broken client payloads that production APIs may reject.

For `PUT /mdauto/table-column-settings/?tableid=...`, an empty `columns: []` is valid and means reset / no user settings. The route stores that marker in the runtime store and returns it on the next local `GET`; frontend code merges it with host defaults instead of rendering an empty column list.

5. Use a hostless URL path, preferably with a trailing `/`; the interceptor normalizes trailing slash differences.
6. Add or extend tests for the route module and, if needed, add interceptor-level coverage in `mock-api.interceptor.spec.ts`.
7. Do not enable local mocking outside local development. If a non-local environment needs controlled test data, design a separate explicit solution and document that decision.

---

## Mock write responses and validation

`MockApiRoute.response` may return either a plain response body or a response envelope. Response envelopes must use the explicit `mockResponse: true` discriminator so that plain API payloads with fields like `status` and `body` are not misinterpreted as mock metadata:

```json
{
  "mockResponse": true,
  "status": 400,
  "statusText": "Bad Request",
  "body": {"detail": "Request body columns must be an array."}
}
```

Plain bodies are returned as HTTP `200`. They must be JSON-serializable because the interceptor returns defensive copies through JSON stringify/parse cloning. Envelopes with `mockResponse: true` and `status >= 400` are surfaced through the Angular `HttpClient` error path as `HttpErrorResponse`, which lets facade/components test the same UX paths used for backend failures.

Prefer controlled `400` responses for payloads that match a supported local endpoint but violate the expected DTO. Prefer passthrough to the backend for unsupported identifiers, for example an unknown `tableid`.

---

## How to use it locally

Mocks are active in the `local` configuration because `environment.local.ts` has `mockData: true`, and `angular.json` replaces the empty route registry with the local-only registry.

```bash
cd frontend/MDAutomation
npm run local
```

For local verification, run:

```bash
cd frontend/MDAutomation
npm test -- --watch=false --include=src/app/services/mock-api.interceptor.spec.ts
npm test -- --watch=false --include=src/app/services/mock-api/table-column-settings.mock-route.spec.ts
npm run build -- --configuration local
```

---

## Quality gate

After adding or changing a mock, run at least:

```bash
cd frontend/MDAutomation
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/productapi.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/masterframeapi.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/mastermatchingapi.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/product-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/master-frame-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/test-method-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/master-method-match-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/method-match-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/master-sme-review-column-settings.mock.json >/dev/null
python3 -m json.tool src/app/services/mock-api/mock-data/enovia/sme-review-column-settings.mock.json >/dev/null
npm test -- --watch=false --include=src/app/services/mock-api.interceptor.spec.ts
npm test -- --watch=false --include=src/app/services/mock-api/mastermatching-api.mock-route.spec.ts
npm test -- --watch=false --include=src/app/services/mock-api/table-column-settings.mock-route.spec.ts
npm run build -- --configuration local
npm run build -- --configuration dev
npm run build -- --configuration production
```

The `local` build may contain mock data. The `dev`, `qa`, `tst`, `production`, and default builds must not contain data from mocked responses.

After each non-local build, check that unique values from mocked responses do not appear in build artifacts. Keep the sentinel list current whenever a mock JSON file changes. Example for current ENOVIA mocks:

```bash
grep -R -l "Bismuth Subsalicylate\|DL_JB requestID 1_All_2\|Pepto Liq Cherry 12/8oz\|JB requestID 1\|DL_JB TEST 1_All_1\|masterframeapi.mock.json\|DL_jbtest3_All_1\|MPMP-00027474\|Appearance Overall\|mastermatchingapi.mock.json\|2026-06-18T00:00:00.000Z\|product-column-settings.mock.json\|2026-06-25T00:00:00.000Z\|master-frame-column-settings.mock.json\|2026-07-07T00:00:00.000Z\|test-method-column-settings.mock.json\|2026-06-29T00:00:00.000Z\|master-method-match-column-settings.mock.json\|2026-07-06T00:00:00.000Z\|method-match-column-settings.mock.json\|2026-07-07T06:00:00.000Z\|master-sme-review-column-settings.mock.json\|2026-07-07T07:00:00.000Z\|sme-review-column-settings.mock.json" dist/MDAutomation
```

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/product-column-settings.mock.json`:

- `2026-06-18T00:00:00.000Z`,
- `product-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/masterframeapi.mock.json`:

- `DL_JB TEST 1_All_1`,
- `masterframeapi.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/mastermatchingapi.mock.json`:

- `DL_jbtest3_All_1`,
- `MPMP-00027474`,
- `Appearance Overall`,
- `mastermatchingapi.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/master-frame-column-settings.mock.json`:

- `2026-06-25T00:00:00.000Z`,
- `master-frame-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/test-method-column-settings.mock.json`:

- `2026-07-07T00:00:00.000Z`,
- `test-method-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/master-method-match-column-settings.mock.json`:

- `2026-06-29T00:00:00.000Z`,
- `master-method-match-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/method-match-column-settings.mock.json`:

- `2026-07-06T00:00:00.000Z`,
- `method-match-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/master-sme-review-column-settings.mock.json`:

- `2026-07-07T06:00:00.000Z`,
- `master-sme-review-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Current sentinel values for `src/app/services/mock-api/mock-data/enovia/sme-review-column-settings.mock.json`:

- `2026-07-07T07:00:00.000Z`,
- `sme-review-column-settings.mock.json` for sourcemap/import-name checks where sourcemaps are present.

Do not use runtime `updated_at` values from `PUT /mdauto/table-column-settings/` as non-local bundle sentinels. The local save mock uses `new Date().toISOString()`, so those values are not stable seed JSON values.

Do not use column names such as `U_ENOVIAPRODSTATUS` or labels such as `Part Revision` as sentinel values for this mock, because they can also appear in production product-table code.

Expected result for every non-local build: no matches.
