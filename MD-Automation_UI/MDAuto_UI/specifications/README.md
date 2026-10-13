# Specifications backend structure

This directory contains the Django backend for the **Specifications** feature.
It is intentionally organised by feature section so engineers can develop
different specification sections concurrently with minimal merge conflicts.

`requirements.md` contains the feature requirements in English.

## Directory ownership

```text
specifications/
  apps.py
  urls.py
  README.md
  requirements.md

  overview/
    nexus_gateway.py
    nexus_repository.py
    serializers.py
    services.py
    urls.py
    views.py
    tests/
```

- `urls.py` at the package root is an **aggregator only**. It includes section
  URL modules and must not contain SQL, serializers, services, views, or
  section-specific routes.
- Each section owns its repository, serializers, services, views, URL module,
  and tests. The existing `overview` section owns specification search,
  overview details, overview edit options, overview editing, and creation
  of a single new specification version.
- A future section such as `limit_types` or `parameter_limits` must be added
  as a sibling directory, not by adding code to `overview`.

## Adding a section

Create the section as a self-contained package:

```text
specifications/
  limit_types/
    __init__.py
    nexus_repository.py
    serializers.py
    services.py
    urls.py
    views.py
    tests/
      __init__.py
      test_nexus_repository.py
      test_services.py
      test_views.py
```

Then include its `urls.py` from `specifications/urls.py`. Keep the URL prefix
owned by the section and preserve all existing routes. Static paths must appear
before parameterised paths that could otherwise match them.

## Module responsibilities

| Module | Responsibility |
| --- | --- |
| `nexus_repository.py` | Section-owned Oracle/Nexus queries, parameter binding, result mapping, and safe translation of infrastructure failures to the section repository error. |
| `nexus_gateway.py` | Section-owned REST actions, typed integration results, and safe validation of upstream responses; reuses the generic Nexus REST transport. |
| `serializers.py` | Explicit request and response contracts consumed by the frontend. Do not return raw integration data or untyped `Any` payloads. |
| `services.py` | Section domain mapping and orchestration. It must not expose Oracle rows directly. |
| `views.py` | HTTP validation, status codes, and safe public error responses. |
| `urls.py` | Routes for that one section only. |
| `tests/` | Repository, service, and view tests for that one section. |

## Shared code

Sections must not import another section's repository, service, serializer, or
view. Do not duplicate code pre-emptively either.

Extract a module into the `specifications` package root only when the same
generic behaviour is genuinely needed by at least two sections. The extracted
module must have a narrow, section-neutral name and its own tests. Examples may
include a generic database-factory helper or a generic `{value, label}`
serializer; SQL and business mappings remain owned by their section.

## API and Nexus rules

- Keep established public routes and response shapes backward-compatible.
- Treat `SPECID` and `SPECVERSIONID` together as a specification identity.
- Keep Nexus transport/database details in a repository. Never expose SQL,
  credentials, hostnames, or raw infrastructure errors in API responses.
- Reuse the existing safe `502` error pattern for Nexus/Oracle failures.
- Where an editable Nexus field has a dictionary, return stable
  `{value, label}` objects. The frontend displays `label` and submits `value`.
- Do not create frontend hardcodes as the source of truth for Nexus mappings.
- `PATCH /api/specifications/{spec_id}/{spec_version}/` edits the eleven
  documented overview fields via `EditSDI` with `sdcid: SpecSDC`.
  A current Provisional (`P`) source is required; API login is not required.
  Validate submitted lookup values again before the write. `effective_date`
  and `ats_expiration_date` accept calendar dates or timezone-aware timestamps,
  formatted as local New York time for Nexus. Reject dates that cannot
  round-trip without loss. Only approval/create/modification dates are
  ignored; omitted fields remain unchanged and explicit null/blank values
  clear nullable fields. Return an identity and `updated_fields` receipt,
  not raw action output or a fabricated details object.
- Overview edits do not send `applylock`, `operationcheck`, or `processas`,
  change status, or perform checkout/check-in. Never retry the action
  automatically. The status check and REST write are not atomic, and a 502
  can leave the write outcome uncertain.
- `POST /api/specifications/{spec_id}/{spec_version}/versions/` creates one
  version using `AddSDIVersion` with `sdcid: SpecSDC`. It does not require
  API login and returns only the new `spec_id` and `spec_version`.
  Provisional sources are allowed; the endpoint does not edit fields,
  perform checkout/check-in, or implement batches or processing pools.
- Never retry this write automatically or calculate the new version locally.
  A timeout or malformed response can leave the write outcome uncertain;
  a 502 is not proof that no version was created. Complete relation
  copy-down still needs installation-specific integration verification.

## Concurrent-work rules

1. An engineer changing overview edits only `overview/` and the minimal
   corresponding documentation.
2. An engineer adding another section creates and changes only that section
   directory and its tests.
3. Changes to root `specifications/urls.py`, package-wide shared helpers, and
   `requirements.md` should be small, isolated, and coordinated because they
   are intentional shared integration points.
4. Do not plan a later consolidation back into one repository/service/view
   file. The per-section structure is the permanent architecture.

## Documentation

- Update `requirements.md` when a backend contract, Nexus mapping, route, or
  section status changes.
- Keep code identifiers, API paths, database names, and JSON examples accurate
  and internally consistent.
