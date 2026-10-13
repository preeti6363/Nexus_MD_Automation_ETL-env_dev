# Specifications feature requirements

## Purpose

The **Specifications** feature supports searching Nexus specifications and
viewing, editing, and creating their details. This is a living document:
requirements and decisions are added to the appropriate sections as they are
confirmed.

## Contents

1. [Feature scope](#feature-scope)
2. [Specifications search](#specifications-search)
3. [Technical context of the SPEC table](#technical-context-of-the-spec-table)
4. [Details, editing, and creation](#details-editing-and-creation)
5. [Section 1 - Specification](#section-1---specification)
6. [Section 2 - Limit types](#section-2---limit-types)
7. [Section 3 - Parameter Limits](#section-3---parameter-limits)
8. [Section 4 - Parameter Details](#section-4---parameter-details)
9. [Section 5 - Rules](#section-5---rules)
10. [Section 6 - Required Parameter Lists](#section-6---required-parameter-lists)
11. [Section 7 - Categories](#section-7---categories)
12. [Section 8 - Markets](#section-8---markets)
13. [Section 9 - Sites](#section-9---sites)
14. [Section 10 - Organizations](#section-10---organizations)

## Feature scope

The feature view contains a search page and specification details sections.
Details sections will support reading, editing, and creating specifications.

| Area | Status |
| --- | --- |
| Specification search | Implemented in the backend |
| Specification details - section 1 | Implemented in the backend |
| Security Department - searchable dropdown | Implemented in the backend |
| Creating a single new specification version | `AddSDIVersion` endpoint; no field edits or batch |
| Specification overview editing | Authenticated PATCH for Provisional specifications |
| Specification creation | To be defined |
| Sections 1-10 | To be defined |

### Backend module structure

The feature is permanently organised by section, allowing different engineers
to develop independent sections without changing the same files. The current
**overview** section contains search, the first details section, and
`edit-options`:

```text
specifications/
  urls.py
  overview/
    nexus_repository.py
    serializers.py
    services.py
    urls.py
    views.py
    tests/
```

The root `specifications/urls.py` is only a section URL aggregator. It must
not contain views, SQL, serializers, or domain logic. Every new section, such
as `limit_types` or `parameter_limits`, receives an equivalent directory with
its own modules, tests, and `urls.py`; the root router only includes it.

Sections do not import another section's code. Only behaviour genuinely needed
by at least two sections may be extracted into an explicit shared module in the
`specifications` package root. Do not create abstractions or duplicate helpers
speculatively. Existing overview public routes do not change as part of this
structure refactor.

## Specifications search

### Endpoint

```http
GET /api/specifications/
```

The endpoint reads the specification catalog directly from Nexus Oracle. It
uses the application's technical account, so the catalog scope does not depend
on Nexus `processas` permissions. The endpoint retains the global API
`IsAuthenticatedOrReadOnly` policy, therefore GET has no additional local JWT
requirement.

| Parameter | Required | Type | Default | Behaviour |
| --- | --- | --- | --- | --- |
| `spec_id` | No | string | `""` | Case-insensitive identifier fragment. `%`, `_`, and `\` are treated literally rather than as SQL wildcards. |
| `spec_version` | No | string | `""` | Missing or blank returns every version. |
| `reference_key` | No | string | `""` | Case-insensitive LabVantage custom reference-key fragment. `%`, `_`, and `\` are literal rather than SQL wildcards. It is combined with other filters using AND. |
| `page` | No | positive integer | `1` | One-based page number. |
| `page_size` | No | positive integer | `50` | Number of items per page; maximum `500`. |

### Frontend response contract

```json
{
  "specifications": [
    {
      "spec_id": "01057364_Common_All_9979",
      "spec_version": "3",
      "spec_description": "Common specification",
      "reference_key": "GCAS-123",
      "security_department": null,
      "spec_version_status": "A"
    }
  ],
  "page": 3,
  "page_size": 50,
  "total": 137,
  "total_pages": 3
}
```

`reference_key` is the `SPEC.U_REFERENCEKEY` value for the specification. An
Oracle `NULL` is returned as `"reference_key": null`.

| Response field | Oracle column |
| --- | --- |
| `spec_description` | `SPECDESC` |
| `security_department` | `SECURITYDEPARTMENT` |
| `spec_version_status` | `VERSIONSTATUS` |

When no records match, the response is `specifications: []`, `total: 0`, and
`total_pages: 0`. When a requested page is beyond the last page,
`specifications` is empty but `total` and `total_pages` still describe the
complete result. The frontend must use those fields for pagination and treat
an empty array as no records on the current page, not as an error.

### Errors

| Condition | HTTP status | Response |
| --- | --- | --- |
| `page` or `page_size` is outside `1-500` | 400 | DRF validation error |
| Oracle connection or query fails | 502 | `{"detail": "Unable to search specifications in Nexus."}` |

### Observability

On Oracle connection or query failure, the backend logs the exception type and
standard traceback. Credentials and query results are not logged.

## Technical context of the SPEC table

Metadata was verified in Oracle on 2026-09-09. The table is
`LV_SENSORY_PROD.SPEC`.

### Keys and constraints

| Name | Type | Columns / purpose |
| --- | --- | --- |
| `XPKSPEC` | Primary key | `SPECID`, `SPECVERSIONID` |
| `XIEFU03SPEC` | Unique | `UUID` |
| `SYS_C0033170` | Check | `SPECID` |
| `SYS_C0033171` | Check | `SPECVERSIONID` |
| `SYS_C0033172` | Check | `OOSGENERATINGFLAG` |
| `FKADDRESS_SPEC` | Foreign key | `SPECUSEADDRESSID`, `SPECUSEADDRESSTYPE` |
| `FKDEPARTMENT_SPEC` | Foreign key | `SECURITYDEPARTMENT` |
| `FKSYSUSER_SPEC` | Foreign key | `SECURITYUSER` |

### Indexes

| Name | Unique | Columns |
| --- | --- | --- |
| `XPKSPEC` | Yes | `SPECID`, `SPECVERSIONID` |
| `XIEFU03SPEC` | Yes | `UUID` |
| `XIE1SPEC` | No | `SPECUSEADDRESSID`, `SPECUSEADDRESSTYPE` |
| `XIEFU01SPEC` | No | `SECURITYUSER` |
| `XIEFU02SPEC` | No | `SECURITYDEPARTMENT` |

### Columns

The following metadata comes from `ALL_TAB_COLUMNS`. All supplied column
comments are empty.

| # | Column | Oracle type | Character length | `NULL` allowed |
| --- | --- | --- | ---: | --- |
| 1 | `SPECID` | `VARCHAR2` | 40 | No |
| 2 | `SPECVERSIONID` | `VARCHAR2` | 40 | No |
| 3 | `SPECDESC` | `VARCHAR2` | 255 | Yes |
| 4 | `SPECOPTIONS` | `VARCHAR2` | 255 | Yes |
| 5 | `USERSEQUENCE` | `NUMBER` | - | Yes |
| 6 | `NOTES` | `VARCHAR2` | 2000 | Yes |
| 7 | `AUDITSEQUENCE` | `NUMBER` | - | Yes |
| 8 | `TRACELOGID` | `VARCHAR2` | 40 | Yes |
| 9 | `TEMPLATEFLAG` | `VARCHAR2` | 1 | Yes |
| 10 | `CREATEDT` | `DATE` | - | Yes |
| 11 | `CREATEBY` | `VARCHAR2` | 40 | Yes |
| 12 | `CREATETOOL` | `VARCHAR2` | 20 | Yes |
| 13 | `MODDT` | `DATE` | - | Yes |
| 14 | `MODBY` | `VARCHAR2` | 40 | Yes |
| 15 | `MODTOOL` | `VARCHAR2` | 20 | Yes |
| 16 | `VERSIONSTATUS` | `VARCHAR2` | 20 | Yes |
| 17 | `RULETYPEFLAG` | `VARCHAR2` | 1 | Yes |
| 18 | `SPECTYPEFLAG` | `VARCHAR2` | 1 | Yes |
| 19 | `ACTIVEFLAG` | `VARCHAR2` | 1 | Yes |
| 20 | `EMBEDDEDFLAG` | `VARCHAR2` | 1 | Yes |
| 21 | `DEFAULTCONDITION` | `VARCHAR2` | 80 | Yes |
| 22 | `VERSIONAPPROVEDDT` | `DATE` | - | Yes |
| 23 | `VERSIONEFFECTIVEDT` | `DATE` | - | Yes |
| 24 | `SECURITYUSER` | `VARCHAR2` | 40 | Yes |
| 25 | `SECURITYDEPARTMENT` | `VARCHAR2` | 40 | Yes |
| 26 | `SPECUSEADDRESSID` | `VARCHAR2` | 40 | Yes |
| 27 | `SPECUSEADDRESSTYPE` | `VARCHAR2` | 80 | Yes |
| 28 | `SPECUSETYPE` | `VARCHAR2` | 80 | Yes |
| 29 | `OOSGENERATINGFLAG` | `VARCHAR2` | 1 | No |
| 30 | `U_REFERENCESYSTEM` | `VARCHAR2` | 80 | Yes |
| 31 | `U_REFERENCEKEY` | `VARCHAR2` | 80 | Yes |
| 32 | `UUID` | `VARCHAR2` | 40 | Yes |
| 33 | `U_ADHOCFLAG` | `VARCHAR2` | 1 | Yes |
| 34 | `U_ENOVIAPARTPATHKEY` | `VARCHAR2` | 255 | Yes |
| 35 | `U_MANUFACTURINGSTATUS` | `VARCHAR2` | 80 | Yes |
| 36 | `U_SPECPURPOSE` | `VARCHAR2` | 80 | Yes |
| 37 | `U_ATSNUMBER` | `VARCHAR2` | 40 | Yes |
| 38 | `U_ATSEXPIRATIONDATE` | `DATE` | - | Yes |
| 39 | `U_ATSPROCESSED` | `VARCHAR2` | 1 | Yes |

### UI labels and reference-value mappings

#### Spec Usage

The **Spec Usage** label does not come directly from `SPEC.SPECUSETYPE`. The
column stores a reference-value code, while the visible UI label comes from the
`REFVALUE` dictionary.

| Object | Role |
| --- | --- |
| `SPEC.SPECUSETYPE` | Value code, for example `Product` |
| `REFTYPE` | Dictionary type definition; for this field `REFTYPEID = 'SpecUse'` |
| `REFVALUE.REFVALUEID` | Dictionary value code, for example `Product` |
| `REFVALUE.REFVALUEDESC` | Value description |
| `REFVALUE.REFDISPLAYVALUE` | Label displayed in Nexus UI, for example `SAP Materials` |

Example details endpoint join:

```sql
LEFT JOIN refvalue spec_use
    ON spec_use.reftypeid = 'SpecUse'
    AND spec_use.refvalueid = spec.specusetype
```

Use `spec_use.refdisplayvalue` for the API display field. Do not filter this
join by `REFVALUE.ACTIVEFLAG`: existing specification details must retain a
label even after the corresponding reference value is deactivated.
When `REFDISPLAYVALUE` is `NULL`, use `REFVALUEID` as the display label.

The dictionary is available in Nexus UI at:
**System Admin Menu -> Reference Type List -> SpecUse**. The type definition
is stored in `REFTYPE`, and its values are stored in `REFVALUE`.

#### Finding a UI field's mapping source

Open **Web Page Designer -> Pages -> SpecSdcView** and inspect the field
properties. The configuration determines whether a label is:

- a dynamic lookup based on a reference type, such as `Spec Usage -> SpecUse`;
- a directly displayed column value;
- a hardcoded value mapping.

For example, **Version Status** has the following hardcoded Display Values in
`SpecSdcView`:

```text
P = Provisional
C = Current
A = Active
E = Expired
X = Expired
```

Do not assume a `REFVALUE` join for `VERSIONSTATUS` unless the field
configuration identifies a reference type.

#### Rule Type

**Rule Type** is directly based on `SPEC.RULETYPEFLAG` and has hardcoded
Display Values in `SpecSdcView`:

```text
S = Structured
B = Banded
C = Custom
E = Expression (unsupported)
```

#### Restricted

**Restricted** is not a mapping of `SPEC.SPECTYPEFLAG`. It is a calculated
pseudo-column named `countofenoviaspecdetail`, configured in
**Web Page Designer -> Pages -> SpecSdcView** as a checkbox with Display
Values:

```text
Y = Yes
N = No
```

Its value is calculated for the current `SPECID` and `SPECVERSIONID` pair:

```text
N when the record count in U_SPECMARKET + U_SPECSITE + U_SPECORGANIZATION is 0
Y when at least one record exists in any of those tables
```

The UI logic is semantically equivalent to:

```sql
SELECT CASE
    WHEN EXISTS (
        SELECT 1
        FROM u_specmarket
        WHERE specid = spec.specid
          AND specversionid = spec.specversionid
        UNION ALL
        SELECT 1
        FROM u_specsite
        WHERE specid = spec.specid
          AND specversionid = spec.specversionid
        UNION ALL
        SELECT 1
        FROM u_specorganization
        WHERE specid = spec.specid
          AND specversionid = spec.specversionid
    ) THEN 'Y'
    ELSE 'N'
END
FROM dual
```

The details endpoint must return this result as a calculated field rather than
reading `SPECTYPEFLAG` as Restricted.

## Details, editing, and creation

The following sections reflect the visible view structure. Field requirements,
validation rules, read endpoints, and editing/creation operations will be
completed before each part is implemented.

### Direction C - frontend editing-options contract

The frontend retrieves available values for confirmed editable fields through
one request:

```http
GET /api/specifications/edit-options/
```

The response always includes five top-level fields:

```json
{
  "spec_version_status": [
    {"value": "P", "label": "Provisional"},
    {"value": "C", "label": "Current"}
  ],
  "rule_type": [
    {"value": "S", "label": "Structured"},
    {"value": "B", "label": "Banded"}
  ],
  "spec_usage": [
    {"value": "Product", "label": "SAP Materials"}
  ],
  "reference_system": [
    {"value": "Enovia", "label": "Enovia"}
  ],
  "default_condition": [
    {"value": "Ambient", "label": "Ambient"}
  ]
}
```

Every item follows the `{value, label}` contract: the frontend displays
`label` and sends the stable `value` for future writes. `spec_version_status`
and `rule_type` use their canonical hardcoded Display Values from Nexus
`SpecSdcView` and preserve the declared order. The backend does not filter any
known code from those static lists.

`spec_usage` is a dynamic `REFVALUE` list: only `REFTYPEID = 'SpecUse'`
records, excluding only `ACTIVEFLAG = 'N'`. A record with `ACTIVEFLAG = NULL`
remains selectable. `value` is `REFVALUEID`, `label` is `REFDISPLAYVALUE`
(falling back to `REFVALUEID` when `REFDISPLAYVALUE` is `NULL`), and ordering
is `USERSEQUENCE ASC NULLS LAST`, then `REFVALUEID ASC`. No active values
returns `spec_usage: []` without removing the static lists.

`reference_system` is a dynamic `REFVALUE` list: only
`REFTYPEID = 'ExternalReferenceSys'` records, excluding only
`ACTIVEFLAG = 'N'`. `value` is `REFVALUEID`; `label` is
`REFDISPLAYVALUE`, falling back to `REFVALUEID` when `REFDISPLAYVALUE` is
`NULL`. Ordering is `USERSEQUENCE ASC NULLS LAST`, then `REFVALUEID ASC`.
The blank option rendered by the Nexus form is not a dictionary record and is
not returned by the API.

`default_condition` is a dynamic `REFVALUE` list: only
`REFTYPEID = 'Spec Condition'` records, excluding only `ACTIVEFLAG = 'N'`.
`value` is `REFVALUEID`; `label` is `REFDISPLAYVALUE`, falling back to
`REFVALUEID` when `REFDISPLAYVALUE` is `NULL`. Ordering is
`USERSEQUENCE ASC NULLS LAST`, then `REFVALUEID ASC`. Existing details
continues to return the direct `SPEC.DEFAULTCONDITION` value as
`default_condition`.

On Nexus failure, the endpoint returns HTTP 502 with the safe message:

```json
{"detail": "Unable to retrieve specification edit options from Nexus."}
```

It does not expose database details, queries, or credentials.

`spec_purpose`, `manufacturing_status`, and other unconfirmed dropdown
mappings are intentionally deferred. Do not add them to this endpoint or
create frontend hardcodes until their Nexus source and selectable-value
semantics are confirmed.

#### Security Department - searchable dropdown

`security_department` is a dropdown, but it does not belong in
`GET /api/specifications/edit-options/`: the number of departments requires
server-side filtering and lazy pagination. A separate endpoint has the
following contract:

```http
GET /api/specifications/security-departments/
```

| Parameter | Required | Type | Default | Behaviour |
| --- | --- | --- | --- | --- |
| `search` | No | string | `""` | Case-insensitive fragment matched against `DEPARTMENTID` **or** `DEPARTMENTDESC`. `%`, `_`, and `\` are literal rather than SQL wildcards. |
| `offset` | No | integer >= 0 | `0` | Index of the first result; maps to PrimeNG `onLazyLoad.first`. |
| `limit` | No | integer 1-100 | `40` | Maximum record count; maps to the PrimeNG page size. |

An empty `search` returns the first 40 results. The frontend resets `offset`
to `0` after changing the search phrase. The backend always orders by
`DEPARTMENTID ASC`.

The lookup reads active site/department records using:

```sql
SELECT DEPARTMENTID, DEPARTMENTDESC
FROM LV_SENSORY_PROD.DEPARTMENT
WHERE ACTIVEFLAG = 'Y'
  AND (
    :search IS NULL
    OR UPPER(DEPARTMENTID) LIKE '%' || UPPER(:search) || '%' ESCAPE '\'
    OR UPPER(DEPARTMENTDESC) LIKE '%' || UPPER(:search) || '%' ESCAPE '\'
  )
ORDER BY DEPARTMENTID ASC
```

Filtering only by `ACTIVEFLAG = 'Y'` was confirmed in Nexus UI:
**Spec Security Department Lookup**. `DEVGROUPFLAG` must not filter dropdown
options. The existing legacy endpoint `GET /api/nexus/department_list/`
currently adds `DEVGROUPFLAG = 'Y'`, so it is not the source of truth for the
new dropdown.
`DEPARTMENTID` is the stable code stored in `SPEC.SECURITYDEPARTMENT`, while
`DEPARTMENTDESC` is the business display description. Codes must remain
strings to preserve leading zeroes, for example `0007`.

The endpoint returns both fields explicitly; it does not use the generic
`{value, label}` contract:

```json
{
  "items": [
    {
      "department_id": "0007",
      "department_description": "DIMENSIONAL MDSE INC-WHRTN-PGM"
    }
  ],
  "total": 137,
  "offset": 0,
  "limit": 40
}
```

`department_id` is the form value sent in a future write operation; the
frontend can display both fields in its dropdown template. `total` is the
filtered result count before pagination and allows PrimeNG to load additional
pages while scrolling. `department_description` may be JSON `null` when
`DEPARTMENT.DEPARTMENTDESC` is `NULL`.

An invalid `offset` or `limit` returns HTTP 400. An Oracle connection or query
failure returns safe HTTP 502:

```json
{"detail": "Unable to retrieve security departments from Nexus."}
```

The existing legacy endpoint returns identifiers only, such as `B680`.

#### Validation during overview writes

The dropdown list is not sufficient write validation because a department can
be deactivated between retrieving options and submitting the form. The
overview PATCH endpoint revalidates a nonempty submitted `security_department`
on the backend:

```sql
SELECT 1
FROM department
WHERE departmentid = :security_department
  AND activeflag = 'Y'
```

No matching record means that the department does not exist or is no longer
active. The backend must reject the write as an HTTP 400 validation error for
the `security_department` field; it must not store an inactive value or rely
on the previously retrieved option list. The frontend must handle this error
and tell the user that the selected Security Department is no longer active
and that they must select another active department.

The details endpoint keeps the current `security_department` code and returns
`security_department_description`, loaded with a left join:

```sql
LEFT JOIN department security_department
    ON security_department.departmentid = spec.securitydepartment
```

The details join intentionally does not filter `ACTIVEFLAG`, so a historical
specification retains its description after department deactivation.

`reference_system` has a confirmed Nexus dictionary and is returned by
`edit-options`:

```sql
SPEC.U_REFERENCESYSTEM -> REFVALUE.REFVALUEID
WHERE REFVALUE.REFTYPEID = 'ExternalReferenceSys'
```

The API value comes from `REFVALUEID` and the visible label from
`REFDISPLAYVALUE`, falling back to `REFVALUEID` when `REFDISPLAYVALUE` is
`NULL`; `REFVALUEDESC` is not the UI label. For example, `New Chapter` has
description `New Chapter packed finshed products`, but the UI displays `New
Chapter` from `REFDISPLAYVALUE`. The nonblank options rendered by the Nexus
form correspond 1:1 to the 26 `ExternalReferenceSys` records, ordered by
`USERSEQUENCE ASC NULLS LAST`, then `REFVALUEID ASC`. As with `spec_usage`,
option retrieval excludes only `ACTIVEFLAG = 'N'`.

The initial `<option value=""></option>` rendered by the Nexus form is not an
`ExternalReferenceSys` record. It is a technical value-clearing option, not a
business dictionary entry.

`spec_purpose` is not currently configured in Nexus and observed
specifications have an empty value. Nexus will configure this field and its
options during **Gen2**; the backend must be adapted to the confirmed source
and contract at that time.

`manufacturing_status` and `enovia_part_path_key` are currently empty and
read-only in Nexus UI. They are not edit-option fields. Their configuration is
deferred to the Nexus-side **Gen2** adaptation.

### Editing specification overview

```http
PATCH /api/specifications/{spec_id}/{spec_version}/
Content-Type: application/json
```

Edits one existing, non-template specification. API login is not required;
the existing GET under the same URL keeps its access rules and response.
The backend reads the current source from Oracle and allows the operation
only when `VERSIONSTATUS = 'P'` (Provisional). Missing sources and templates
return 404; every other or unknown status returns 409.

The body is a partial object with the following optional fields:

| API field | Nexus action property | Accepted value |
| --- | --- | --- |
| `spec_description` | `specdesc` | string or null; maximum 255 characters |
| `oos_generating` | `oosgeneratingflag` | JSON boolean only; mapped to `Y` or `N` |
| `spec_usage` | `specusetype` | string or null; maximum 80 characters; selectable `SpecUse` code |
| `rule_type` | `ruletypeflag` | nonempty string code `S`, `B`, `C`, or `E` |
| `default_condition` | `defaultcondition` | string or null; maximum 80 characters; selectable `Spec Condition` code |
| `security_department` | `securitydepartment` | string or null; maximum 40 characters; active department ID |
| `reference_system` | `u_referencesystem` | string or null; maximum 80 characters; selectable `ExternalReferenceSys` code |
| `reference_key` | `u_referencekey` | string or null; maximum 80 characters |
| `ats_number` | `u_atsnumber` | string or null; maximum 40 characters |
| `effective_date` | `versioneffectivedt` | ISO date or timestamp with explicit timezone; null/blank clears |
| `ats_expiration_date` | `u_atsexpirationdate` | ISO date or timestamp with explicit timezone; null/blank clears |
| `audit_reason` | `auditreason` | string; optional audit information, not an edited overview field |

Omitted fields stay unchanged. `null` or `""` explicitly clears a nullable
field by sending its Nexus property as `""`; the property is not omitted.
Strings are not coerced from numbers or booleans. Text whitespace and
literal semicolons in a single specification description are preserved.
Dropdown values are codes, not `{value, label}` objects. Nonempty submitted
dictionary codes are revalidated against the current edit-options queries,
which exclude only `ACTIVEFLAG = 'N'`. Nonempty departments must currently
have `ACTIVEFLAG = 'Y'`; IDs remain strings to preserve leading zeroes.
Clearing a nullable lookup does not require a matching dictionary record.

Editable dates accept `YYYY-MM-DD` or
`YYYY-MM-DDTHH:mm:ss[.ffffff]Z` / `YYYY-MM-DDTHH:mm:ss[.ffffff]+/-HH:mm`.
A date without a time means midnight on that calendar day in
`America/New_York`; a timestamp with a timezone preserves its represented
instant and is converted to that zone. Nexus receives local
`YYYY-MM-DD HH:mm:ss`, not the raw ISO timestamp.

Only whole-second timestamps are representable: an optional fractional
part must contain only zeroes and at most six digits. Timezone-less
datetimes, invalid dates, and instants that cannot round-trip through the
existing Nexus date readback policy return field-specific 400 errors before
integration. The second occurrence of an overlapping New York autumn hour
is rejected because Oracle `DATE` cannot retain its offset and GET uses
the first occurrence (`fold=0`). Date whitespace is not trimmed.

The audit date fields `approval_date`, `create_date`, and `mod_date` are
**ignored**, regardless of value, without parsing or forwarding them.
Other unknown or read-only fields are validation errors.
`audit_reason` is trimmed and sent only when nonblank; it cannot be null.

For example:

```json
{
  "spec_description": "Updated description; literal text",
  "reference_key": null,
  "effective_date": "2026-10-15",
  "audit_reason": "Correct provisional overview"
}
```

After preflight and lookup validation, the backend sends at most one
`POST {nexus_rest_base_url}/actions/EditSDI` through `NexusRestClient`,
using `sdcid: SpecSDC`, the source `keyid1` and `keyid2`, and only the
submitted editable properties. It does not send `applylock`,
`operationcheck`, or a `processas` header. It does not change version status,
perform checkout/check-in, or write directly to Oracle. Nexus records audit
metadata using the technical integration account, not the frontend user.

Success requires HTTP 2xx and an action envelope with integer `code: 200`,
`status: "OK"`, an object `output` (including `{}`), and no nonempty
`error`/`errors`. Raw Nexus JSON is never returned.

HTTP **200** returns a backend-owned receipt:

```json
{
  "specification": {
    "spec_id": "01075072_Common_All_B680",
    "spec_version": "1"
  },
  "updated_fields": ["effective_date", "reference_key", "spec_description"]
}
```

`updated_fields` is a sorted list of accepted submitted overview fields,
not a computed diff or a readback of final values. The frontend can refresh
details with the existing GET. No query is made after the action.
A body of `{}`, only ignored dates, or only `audit_reason` is a no-op:
existence and Provisional status are still checked, but no REST client/token
is requested and no action runs; the receipt has `updated_fields: []`.

| Condition | HTTP status | Response |
| --- | --- | --- |
| Invalid keys, body, field types/lengths, or lookup values | 400 | Field-specific DRF validation error |
| Source missing or a template | 404 | `{"detail": "Specification not found."}` |
| Source status is not Provisional | 409 | `{"detail": "Only Provisional specifications can be edited."}` |
| Oracle/configuration/REST failure or unconfirmed action result | 502 | `{"detail": "Unable to edit the specification in Nexus."}` |

The status preflight and REST write are **not atomic**: another actor may
change the status between them. No distributed transaction or lock is
promised. POST is never retried automatically. A timeout, lost response,
or invalid response may occur after an upstream write; a 502 does not
prove that nothing changed. Read the current details before deciding
whether to submit the operation again.

### Creating a single new specification version

```http
POST /api/specifications/{spec_id}/{spec_version}/versions/
Content-Type: application/json
```

Creates one new version of the same `SPECID`, based on the source version
in the URL. This is not creation of a new specification ID, field editing,
a batch, or a processing pool. API login is not required, consistent with
the other Specifications endpoints. Source lookup uses the technical Oracle account;
the action uses the existing technical Nexus REST token without a `processas`
header. The temporary hardcoded user and its TODO have been removed.
The API user's identity is not automatically mapped to the Nexus user.

`processas` alone does not guarantee operation-level access checks. The supplied
Operation Security Check documentation requires appropriate SDC configuration,
`operationcheck` or mandatory RestPolicy properties, and action support.
`AddSDIVersion` is not in its supported-action list; the endpoint does not
claim operation-level authorization in the API user's context or add
unverified action properties.

The request body is `{}` or contains an optional string:

```json
{"audit_reason": "Prepare specification changes"}
```

Surrounding whitespace is trimmed from `audit_reason`; omitted or blank values
are not sent to Nexus. `null`, nonstring values, and unknown body fields are
validation errors. URL identifiers must be single strings up to 40 characters;
LabVantage's list separator `;`, the path separator `/`, and control characters
are rejected. Returned identifiers with surrounding whitespace are rejected
so the identity remains unambiguous and addressable by the existing details
endpoint. The new version number is not accepted as input.

After verifying that the non-template source exists, the backend sends one
`POST {nexus_rest_base_url}/actions/AddSDIVersion`:

```json
{
  "sdcid": "SpecSDC",
  "keyid1": "01075072_Common_All_B680",
  "keyid2": "1",
  "auditreason": "Prepare specification changes"
}
```

`auditreason` is included only for a nonblank `audit_reason`. The backend does
not send `keyid3`, `templateflag`, `eventnotify`, `adduserroles`,
`addtemplateroles`, `applyworkitems`, or `forcenew`. It does not perform
checkout/check-in, change statuses, or write directly to Oracle.
There is **no local Provisional (P) block**: Nexus permits creating a new
version from a provisional source. Other versioning and integration-account
permission rules are enforced by Nexus.

HTTP **201** returns the explicit backend-owned response:

```json
{
  "specification": {
    "spec_id": "01075072_Common_All_B680",
    "spec_version": "2"
  }
}
```

Values come from the action response's `output.newkeyid1` and
`output.newkeyid2`. Nexus assigns the version; the backend never adds `1`
locally and preserves the returned string. It requires the same specification
ID and a version different from the source. Missing, malformed, or multiple
returned identifiers are not converted into a successful response. Raw action
output is not exposed, and no further details query is made after the write.
The frontend can retrieve details using the returned identity.

| Condition | HTTP status | Response |
| --- | --- | --- |
| Invalid identifiers or body | 400 | DRF validation error |
| Source absent or a template | 404 | `{"detail": "Specification not found."}` |
| Oracle/configuration/REST failure, rejected action, or invalid result | 502 | `{"detail": "Unable to create a new specification version in Nexus."}` |

The Nexus POST is **never retried automatically**. This endpoint is not
idempotent: another request may create another version. A timeout, lost
response, or malformed result can occur after a successful upstream write.
Therefore **502 does not guarantee that no version was created**; users
should inspect Nexus versions before retrying. No rollback is promised.
Detail and relation copying is delegated to `AddSDIVersion`; complete
copy-down and change-control behaviour require installation-specific
integration verification.

## Section 1 - Specification

### Endpoint

```http
GET /api/specifications/{spec_id}/{spec_version}/
```

`spec_id` and `spec_version` together identify one specification, following
the composite primary key `SPEC(SPECID, SPECVERSIONID)`. The version is a
string because `SPECVERSIONID` is `VARCHAR2(40)`. The endpoint does not return
template specifications (`TEMPLATEFLAG = 'Y'`), consistently with search.

The first implementation returns only the visible **Specification** panel.
Further sections of the same view will be incrementally added to the top-level
response and are not part of the current endpoint or query.

### Response contract

```json
{
  "specification": {
    "spec_id": "01075072_Common_All_B680",
    "spec_version": "1",
    "spec_description": "01075072 Dicetyldimonium Chloride in Propyl-PrimG",
    "spec_version_status": {"value": "A", "label": "Active"},
    "oos_generating": true,
    "spec_purpose": null,
    "spec_usage": {"value": "Product", "label": "SAP Materials"},
    "rule_type": {"value": "B", "label": "Banded"},
    "default_condition": null,
    "effective_date": "2023-03-30T18:01:21Z",
    "approval_date": "2023-03-30T18:01:21Z",
    "create_date": "2023-04-13T05:53:31Z",
    "create_by": {"value": "EB0579", "label": "Katoch.pk Prateek"},
    "mod_date": "2023-04-20T15:05:14Z",
    "mod_by": {"value": "CL3273", "label": "Lopezalequin.j Jameslly"},
    "security_department": "B680",
    "security_department_description": "Prague Lab",
    "reference_system": "Enovia",
    "reference_key": "01075072.010",
    "manufacturing_status": null,
    "enovia_part_path_key": null,
    "restricted": false,
    "ats_number": null,
    "ats_expiration_date": null
  }
}
```

`DATE` fields are returned as ISO 8601 or JSON `null`. Nullable Nexus values
remain `null`; the backend does not replace them with empty strings.

| API field | Type | Source / behaviour |
| --- | --- | --- |
| `spec_id` | string | `SPEC.SPECID` |
| `spec_version` | string | `SPEC.SPECVERSIONID` |
| `spec_description` | string \| null | `SPEC.SPECDESC` |
| `spec_version_status` | `{value, label}` | `SPEC.VERSIONSTATUS` code and hardcoded `SpecSdcView` Display Value. |
| `oos_generating` | boolean | `SPEC.OOSGENERATINGFLAG`: `Y` = `true`, every other value = `false`. |
| `spec_purpose` | string \| null | `SPEC.U_SPECPURPOSE`; currently not configured in Nexus and empty. Options and editing are deferred to Nexus Gen2. |
| `spec_usage` | `{value, label}` | `value` from `SPEC.SPECUSETYPE`, `label` from `REFVALUE.REFDISPLAYVALUE` for `REFTYPEID = 'SpecUse'`. |
| `rule_type` | `{value, label}` | `SPEC.RULETYPEFLAG` code and hardcoded `SpecSdcView` Display Value. |
| `default_condition` | string \| null | `SPEC.DEFAULTCONDITION` |
| `effective_date` | ISO 8601 datetime \| null | `SPEC.VERSIONEFFECTIVEDT` |
| `approval_date` | ISO 8601 datetime \| null | `SPEC.VERSIONAPPROVEDDT` |
| `create_date` | ISO 8601 datetime \| null | `SPEC.CREATEDT` |
| `create_by` | `{value, label}` | `value` from `SPEC.CREATEBY`; `label` prefers `SYSUSER.SYSUSERDESC`, then `SYSUSER.LOGONNAME`, then the stored user ID. |
| `mod_date` | ISO 8601 datetime \| null | `SPEC.MODDT` |
| `mod_by` | `{value, label}` | As `create_by`, using `SPEC.MODBY`. |
| `security_department` | string \| null | `SPEC.SECURITYDEPARTMENT`; stable department code. |
| `security_department_description` | string \| null | `DEPARTMENT.DEPARTMENTDESC` where `DEPARTMENT.DEPARTMENTID = SPEC.SECURITYDEPARTMENT`. Details uses a left join without an `ACTIVEFLAG` filter so a historical specification retains its description after department deactivation. |
| `reference_system` | string \| null | `SPEC.U_REFERENCESYSTEM`; dictionary value and label are `REFVALUE.REFVALUEID` and `REFVALUE.REFDISPLAYVALUE` for `REFTYPEID = 'ExternalReferenceSys'`. |
| `reference_key` | string \| null | `SPEC.U_REFERENCEKEY` |
| `manufacturing_status` | string \| null | `SPEC.U_MANUFACTURINGSTATUS`; currently empty and read-only in Nexus UI. Options and editing are deferred to Nexus Gen2. |
| `enovia_part_path_key` | string \| null | `SPEC.U_ENOVIAPARTPATHKEY`; currently empty and read-only in Nexus UI. Options and editing are deferred to Nexus Gen2. |
| `restricted` | boolean | `true` when the `SPECID` and `SPECVERSIONID` pair has a record in `U_SPECMARKET`, `U_SPECSITE`, or `U_SPECORGANIZATION`. |
| `ats_number` | string \| null | `SPEC.U_ATSNUMBER`; ATS means **Authorized Temporary Standard**. |
| `ats_expiration_date` | ISO 8601 datetime \| null | `SPEC.U_ATSEXPIRATIONDATE` |

`spec_version_status`, `rule_type`, `spec_usage`, `create_by`, and `mod_by`
intentionally share the `{value, label}` shape. `value` preserves the Nexus
code and `label` is ready for display.

### Nexus date normalization

Oracle `DATE` does not store a time zone. For this specification-details
contract, its value is interpreted as local `America/New_York` time; this is
an integration decision, not an Oracle type property. It applies only to
`effective_date`, `approval_date`, `create_date`, `mod_date`, and
`ats_expiration_date` in this endpoint response.

The backend assigns the Nexus source zone to a naive value and normalizes its
instant to UTC. For example, Oracle `2026-09-15 09:12:00` returns
`"2026-09-15T13:12:00Z"`, while winter value `2026-01-15 09:12:00` returns
`"2026-01-15T14:12:00Z"`. A value already carrying a time zone retains its
instant and is also serialized as UTC. `NULL` remains JSON `null`.

For the repeated autumn time `2026-11-01 01:30:00`, the backend uses the first
occurrence (`fold=0`, EDT), returning `"2026-11-01T05:30:00Z"`. A nonexistent
spring-forward local time, for example `2026-03-08 02:30:00`, is rejected: the
endpoint returns a safe 502 with:

```json
{"detail": "Unable to retrieve specification details from Nexus."}
```

The frontend always receives ISO 8601 with a `Z` suffix and is responsible for
displaying that instant in the user's selected zone, for example
`Europe/Prague`.

### Errors

| Condition | HTTP status | Response |
| --- | --- | --- |
| No specification for the supplied `spec_id` and `spec_version` pair | 404 | `{"detail": "Specification not found."}` |
| Oracle connection/query failure, or a Nexus source date inside the spring DST gap | 502 | `{"detail": "Unable to retrieve specification details from Nexus."}` |

The 502 message does not reveal Nexus infrastructure, SQL, or credentials.
Backend logs retain only the exception type and traceback, without the source
timestamp value.

## Section 2 - Limit types

To be defined.

## Section 3 - Parameter Limits

To be defined.

## Section 4 - Parameter Details

To be defined.

## Section 5 - Rules

To be defined.

## Section 6 - Required Parameter Lists

To be defined.

## Section 7 - Categories

To be defined.

## Section 8 - Markets

To be defined.

## Section 9 - Sites

To be defined.

## Section 10 - Organizations

To be defined.
