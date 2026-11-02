# Nexus MD Automation ETL — Technical Architecture Overview

> Master Data Automation Tool (MDAT) for P&G's Nexus / LabVantage LIMS. It automates the
> extraction, transformation, matching, and loading of master data (products, test methods,
> specifications, sampling plans, batches, and samples) between enterprise systems (Enovia FPM,
> Oracle Nexus LIMS, MSSQL staging) and LabVantage.

---

## 1. System at a Glance

MDAT is a three-tier application:

| Tier | Technology | Responsibility |
|------|-----------|----------------|
| **Presentation** | Angular 17 SPA + Angular Material / ag-Grid / PrimeNG | Wizard-style workflows for master-data authoring, review, and load |
| **Application / API** | Django 5 + Django REST Framework | REST API, business-logic orchestration, ETL engine, async job execution |
| **Data & Integration** | Oracle (Nexus LIMS), MSSQL (staging), LabVantage REST, Enovia FPM, Azure Key Vault / Blob | Persistence, external LIMS/PLM integration, secrets & artifact storage |

Authentication is handled by **Ping Federated Auth (SAML/SSO)** at the edge, with
**JWT (SimpleJWT)** tokens used for API calls.

---

## 2. High-Level Architecture Diagram

```mermaid
graph TB
    subgraph Client["Browser"]
        SPA["Angular 17 SPA<br/>(Material · ag-Grid · PrimeNG)"]
    end

    subgraph Edge["Identity / Edge"]
        PING["Ping Federated Auth<br/>(SAML SSO)"]
    end

    subgraph Backend["Django 5 + DRF (port 8082)"]
        direction TB
        API["REST API Layer<br/>(urls.py routing)"]
        subgraph Apps["Django Apps"]
            MDAUTO["MDAuto<br/>(products, transforms, matching)"]
            BATCHES["batches<br/>(batch/sample creation)"]
            COPYFPC["copyfpc<br/>(Use Case 01 – FPP replace)"]
            COPYMAT["copymaterial<br/>(Use Case 02 – localize)"]
            NEXUSAPP["nexus<br/>(lookup + REST wrapper)"]
        end
        WORKFLOWS["mda_workflows<br/>(business logic use cases)"]
        ETL["MDAutomation_ETL<br/>(transform + load staging)"]
        ASYNC["Background Threads<br/>(async batch/copy jobs)"]
    end

    subgraph Integration["External Systems"]
        LV["LabVantage LIMS<br/>(REST API)"]
        ORA["Oracle — Nexus LIMS<br/>(LV_SENSORY_PROD.*)"]
        MSSQL["MSSQL<br/>(ETL staging tables)"]
        ENOVIA["Enovia FPM / 3DEXPERIENCE<br/>(suppliers, plants)"]
    end

    subgraph Azure["Azure Cloud"]
        KV["Key Vault (kv-mdauto)<br/>secrets & credentials"]
        BLOB["Blob Storage<br/>certs · input · output · log"]
    end

    SPA -->|SAML redirect| PING
    PING -->|token| SPA
    SPA -->|"HTTPS REST (JWT)"| API

    API --> MDAUTO & BATCHES & COPYFPC & COPYMAT & NEXUSAPP
    COPYFPC --> WORKFLOWS
    COPYMAT --> WORKFLOWS
    MDAUTO --> ETL
    WORKFLOWS --> ETL
    COPYFPC -.spawns.-> ASYNC
    COPYMAT -.spawns.-> ASYNC
    BATCHES -.spawns.-> ASYNC
    ASYNC --> WORKFLOWS

    WORKFLOWS --> LV
    ETL --> LV
    ETL --> MSSQL
    NEXUSAPP --> ORA
    ETL --> ORA
    WORKFLOWS --> ENOVIA
    ETL --> ENOVIA

    Backend -->|fetch secrets| KV
    Backend -->|certs / logs / files| BLOB
```

---

## 3. Frontend Architecture (Angular 17)

### 3.1 Key Technologies
- **Angular 17.0.3** (standalone components adopted in newer modules)
- **UI:** Angular Material 17, ag-Grid 31 (data tables), PrimeNG 17 + primeflex
- **State:** Service-based (no NgRx); session persistence via `ngx-webstorage-service`
- **Utilities:** RxJS 6, `xlsx` (Excel template I/O), `quill` (rich text)

### 3.2 Routing & Feature Modules
Routing lives in [frontend/MDAutomation/src/app/app-routing.module.ts](frontend/MDAutomation/src/app/app-routing.module.ts) with a wizard-style nested structure:

- `/home/enovia/*` — Enovia master-data workflow (product → method → match → SME review → model assign → data load)
- `/home/fpc/*` — FPP copy module + templates + previous runs
- `/home/material/*` — Material Copy module + templates + previous runs
- `/home/dataset/*` — **Modern lazy-loaded standalone feature** ([dataset.routes.ts](frontend/MDAutomation/src/app/dataset/dataset.routes.ts))
- `**` — `LoginPageComponent`

### 3.3 Enovia Master-Data Wizard (component flow)

```mermaid
flowchart LR
    Login["LoginPage"] --> Home["Home / Previous Runs"]
    Home --> PS["ProductSelect"]
    PS --> P["Product"]
    P --> MF["MasterFrame"]
    MF --> TMS["TestmethodSelect"]
    TMS --> MMM["MasterMethodMatch"]
    MMM --> MM["MethodMatch"]
    MM --> MSR["MasterSmeReview"]
    MSR --> SR["SmeReview"]
    SR --> MA["ModelAssign"]
    MA --> DL["DataLoad<br/>(transformapi)"]
```

### 3.4 Services (frontend → backend)
- **`ProductService`** — Core orchestrator + client-side state; calls `mdauto/*api/` endpoints, `api/copyfpc/`, `api/copymaterial/`, `api/nexus/*`.
- **`AuditTrailService`** — Session/workflow state persistence keyed by username.
- **`CmtCheckerService`** — Change Management Ticket validation & posting.
- **`DatasetApiService`** — Strictly-typed service for the Dataset feature (batch create/upload/history, nexus lookups).

### 3.5 Dataset Module — Facade Pattern (reference architecture)
The `dataset/` folder demonstrates the modern, layered approach the codebase is moving toward:

```mermaid
graph LR
    PAGE["Page Components<br/>(standalone)"] --> FACADE["Facades<br/>(workflow orchestration + RxJS)"]
    FACADE --> APISVC["DatasetApiService<br/>(HTTP only)"]
    FACADE --> MODELS["Models<br/>DTO · Mapper · VM · TypedForm"]
    APISVC -->|REST| DJANGO["Django API"]
```

Layers: `api/` (HTTP), `facade/` (workflow + RxJS composition), `models/` (DTO ↔ VM mappers, typed forms), `pages/` (standalone components), `components/`, `utils/`.

### 3.6 Environments & Auth
Five configs exist under [frontend/MDAutomation/src/environments](frontend/MDAutomation/src/environments): `local`, `dev`, `tst`, `qa`, `prod`. Each defines `apiUrl` (Django on port 8082), Ping Federated SSO endpoints, template filenames, and the ServiceNow support URL. `local` sets `skipSSO = true`.

> **Observation:** No route guards or HTTP interceptors are implemented — auth is checked
> inline per component and JWT is attached manually. This is a modernization opportunity.

---

## 4. Backend Architecture (Django 5 + DRF)

### 4.1 Django Apps

| App | Responsibility | Key Artifacts |
|-----|----------------|---------------|
| **MDAuto** | Core product/test-method/matching orchestration + ETL entry points | `Sysuser`, `AProdFrame`, `ATmFrame*`, `AMatchFrame*`; 30+ API views; `ReadOnly` permission |
| **batches** | Create/manage LabVantage batches & samples from file upload or API | `DataSetRun`, `Batch`, `DataSetRunAuditEntry`; `batch_services.py`, `file_parsers.py` |
| **copyfpc** | Use Case 01 — new FPP replaces old FPP (spec/sampling-plan copy-down) | `CopyFpcItem`; upload/validate/trigger views |
| **copymaterial** | Use Case 02 — localize material to a target site via Enovia sourcing | `CopyMaterialItem`; upload/validate/trigger views |
| **nexus** | Lookup APIs for UI dropdowns + REST/DB connectors to Nexus & LabVantage | `connectors/nexus_db.py`, `connectors/nexus_rest.py` (no models) |
| **mda_workflows** | High-level business-logic use cases + service clients | `UseCase01…`, `UseCase02…`, `TriggerLogic`, `services/`, `utils/` |
| **MDAutomation_ETL** | Transform + stage + load engine | `Matching_Engine`, `*_Transformation.py`, `*_Load_Staging.py`, `MD_Load_Key`, `azure_logging_handler` |

### 4.2 API Routing (root: [MD-Automation_UI/MDAuto_UI/MDAuto_UI/urls.py](MD-Automation_UI/MDAuto_UI/MDAuto_UI/urls.py))

```
/admin/                       Django admin
/api/token/ , /refresh/       JWT (SimpleJWT)
/mdauto/                      MDAuto app (product/transform/matching/review/dataload APIs)
/api/copyfpc/                 items · upload · trigger (Use Case 01)
/api/copymaterial/            items · upload · trigger (Use Case 02)
/api/nexus/                   department_list · revision_list · change_request_list · product · product_variant_selections
/api/batch/                   create · upload · history (+ CSV download)
```

### 4.3 Settings & Configuration
Settings package: [MD-Automation_UI/MDAuto_UI/MDAuto_UI/settings](MD-Automation_UI/MDAuto_UI/MDAuto_UI/settings)
- `common.py` — base config, `INSTALLED_APPS`, DRF, CORS, middleware.
- `development.py` — dual DB config (`default` = MSSQL via ODBC Driver 17; `mdps` = Oracle Nexus), permissive CORS/hosts.
- `config.py` — `Config` class: lazy secret fetch from Azure Key Vault, environment map (`nx-d/q/m/t`), credential resolution order (Key Vault → `.env` → env vars).

> **Repo note:** standalone scripts must run with `DJANGO_SETTINGS_MODULE=MDAuto_UI.settings.development` — `settings/__init__.py` is empty, so `MDAuto_UI.settings` loads no app settings.

### 4.4 Asynchronous Processing
`batches`, `copyfpc`, and `copymaterial` upload/trigger endpoints **spawn background threads** to run long LabVantage operations, returning a run/dataset ID immediately. Status is tracked via `DataSetRun` / item status fields (`InProgress`, `Success`, `Error`, `BatchFailed`, `SampleFailed`) and polled by the UI.

### 4.5 Batch Security Department
Both direct batch creation and file uploads use `get_sampling_plan_from_product_variant` to resolve the sampling plan ID, version, and security department together before creating a batch. Explicit, current, and fallback version lookups read `SECURITYDEPARTMENT` from the same `S_SAMPLINGPLAN` version they select, without a separate department query. The initial Nexus Batch `AddSDI.securitydepartment` and local `Batch.security_department_site` use that department. An unresolved department fails batch creation before either batch is created; it does not block product-variant lookup responses. There is no `Non_Prod` fallback for the batch department. The batch `productsiteaddressid` and QC batch security departments remain `Non_Prod`.

### 4.6 Batch Audit Export
When QC batch creation is enabled, sample datasets are refreshed after QC batches are created, before audit rows are saved. This prevents pre-creation cached data from leaving `QCBatchID` and `WorksheetID` blank. Missing worksheet IDs are resolved through `WORKSHEETSDI` using the QC batch IDs. The CSV download exports persisted audit rows without querying Nexus again; existing runs are not backfilled automatically.

---

## 5. Business-Logic Use Cases (`mda_workflows`)

```mermaid
sequenceDiagram
    participant UI as Angular SPA
    participant API as Django (copymaterial/copyfpc)
    participant TH as Background Thread
    participant BL as UseCase Business Logic
    participant EN as Enovia FPM
    participant LV as LabVantage REST
    participant ORA as Oracle Nexus

    UI->>API: POST /upload (Excel template)
    API->>API: validate + persist items
    API-->>UI: validation result / run id
    UI->>API: POST /trigger
    API->>TH: spawn async job
    API-->>UI: 202 accepted (run id)
    TH->>BL: run_businesslogic()
    BL->>BL: run_prechecks() (verify product/site/version)
    BL->>ORA: query master data (SQL)
    BL->>EN: fetch suppliers/plants for site
    BL->>LV: copy spec / sampling plan / product variant
    LV-->>BL: response (ok / error)
    BL-->>TH: Log(success, message)
    UI->>API: poll status
```

- **Use Case 01 — `UseCase01NewFppReplacesOldFpp`** ([business_logic_usecase01.py](MD-Automation_UI/MDAuto_UI/mda_workflows/business_logic_usecase01.py)): copies product variants, sampling plans, process groups, and categories; handles controlled vs. non-controlled release via changelog check-out/edit/check-in.
- **Use Case 02 — `UseCase02LocalizeMaterial`** ([business_logic_usecase02.py](MD-Automation_UI/MDAuto_UI/mda_workflows/business_logic_usecase02.py)): localizes a material to a target site — verifies inputs/change request/product/revision/departments, sourcing suppliers from Enovia, then copies spec + sampling plan + product variant, landing records in `P` or `C` version status.
- **`TriggerLogic`** dispatches to the correct use case.

**Service clients** (`mda_workflows/services/`):
- `MdmaConfig` — thread-safe singleton; lazy-loads Key Vault secrets, maps env → FPM URLs.
- `Services` (LabVantage) — token-auth REST client (AddSDI/EditSDI/actions/changelog); caches SQLAlchemy engines by DB credentials.
- `Enovia` — REST client for FPM material/supplier/plant data.

**Utilities** (`mda_workflows/utils/`): `make_api_request.py` (3 retries, 2 s backoff, 90 s timeout), `db_utils.py` (SQLAlchemy `oracle+oracledb` engine factory, DataFrame conversion).

---

## 6. ETL & Transformation Engine (`MDAutomation_ETL`)

```mermaid
graph LR
    subgraph Extract
        EN2["Enovia FPM raw data"]
        ORA2["Oracle Nexus"]
    end
    subgraph Transform
        TMT["TestMethod_Transformation"]
        TMTT["TM_Template_Transformation"]
        SPT["Specification_Transformation"]
        SPLT["SamplingPlan_Transformation"]
        ME["Matching_Engine<br/>(fuzzy match ≥90%)"]
    end
    subgraph Stage
        MSSQL2["MSSQL Staging<br/>(Category/Spec/SP/TM/Prod _Load_Staging)"]
    end
    subgraph Load
        APIL["API_Load<br/>(AddSDI/EditSDI)"]
        LV2["LabVantage LIMS"]
    end

    EN2 --> TMT --> TMTT --> ME
    ORA2 --> ME
    EN2 --> SPT
    EN2 --> SPLT
    ME --> MSSQL2
    SPT --> MSSQL2
    SPLT --> MSSQL2
    MSSQL2 --> APIL --> LV2
```

- **`Matching_Engine`** — fuzzy-matches test-method IDs (fuzzywuzzy/Levenshtein), separating Gen vs. Enovia/PG methods; suggests matches above a strength threshold (default 90%).
- **`*_Transformation.py`** — reshape Enovia/raw data into LabVantage-compatible frames (specs, sampling plans, test methods, templates).
- **`*_Load_Staging.py`** — write transformed frames into MSSQL staging tables.
- **`API_Load`** — load QC methods/workitems into LabVantage via REST.
- **`Extraction_Verification` / `TM_Template_Verification`** — integrity checks pre-load.
- **`MD_Load_Key`** — singleton credential manager (Oracle + MSSQL) from Key Vault across DEV/QA/TST/PROD.
- **`azure_logging_handler.py`** — appends logs to Azure Blob append-blobs.

---

## 6a. Data Model (Entity Relationships)

The core persisted entities live in three Django apps. `batches` owns the batch/sample
run tracking with real foreign-key relationships; `copyfpc` and `copymaterial` each store a
flat work-item table representing one queued copy/localization request.

```mermaid
erDiagram
    DataSetRun ||--o{ Batch : "batches"
    DataSetRun ||--o{ DataSetRunAuditEntry : "audit_entries"

    DataSetRun {
        int id PK
        string title
        datetime created_at "auto_now_add"
        string status "Success|Error|InProgress|BatchFailed|SampleFailed"
        text details "nullable"
    }

    Batch {
        int id PK
        int data_set_run_id FK "nullable -> DataSetRun"
        string product
        string product_type
        string product_variant
        string security_department_site
        string inspection_type "nullable"
        string batch_id "nullable"
        text samples "nullable"
        bool receive_samples "default False"
        string template "nullable"
        bool group_qc_methods "default False"
        bool create_qc_batches "default False"
    }

    DataSetRunAuditEntry {
        int id PK
        int data_set_run_id FK "-> DataSetRun"
        string batch_id
        string sample_id
        string worksheet_id
        string qc_batch_id
        string qc_method
        string workitem
    }

    CopyFpcItem {
        int id PK
        string title
        string department
        string change_request
        string new_fpp_gcas
        string new_fpp_revision "001-075"
        string new_fpp_final_status "P|C, default P"
        bool is_new_fpp_in_controlled_release
        string old_fpp_gcas
        string old_fpp_revision "001-075"
        string old_fpp_nexus_product_version
        bool is_old_fpp_in_controlled_release
        string category "nullable"
        datetime created "auto_now_add"
        string created_by "nullable"
        string ou "Baby|Beauty|Corporate|... "
        string status "New|Queued|In Progress|Success|Error"
        text details "nullable"
        string filename "default copyfpc_<ts>"
    }

    CopyMaterialItem {
        int id PK
        string title
        string product_id
        string enovia_product_revision "001-075"
        string source_site
        string target_site
        string category "nullable"
        string change_request
        string type_of_work "GxP|Non-GxP|... nullable"
        bool is_auto_batch_release "default True"
        string spec_version_status "P|C, default P"
        string sampling_plan_version_status "P|C, default P"
        string source_site_nexus_version "nullable"
        string ou "Baby|Beauty|Corporate|..."
        datetime created "auto_now_add"
        string created_by "nullable"
        string status "New|Queued|In Progress|Success|Error"
        text details "nullable"
        string filename "default copymaterial_<ts>"
    }
```

### Notes & Relationships

- **`DataSetRun` → `Batch`** (1‑to‑many, `related_name='batches'`): `Batch.data_set_run` is a
  nullable `ForeignKey` with `on_delete=CASCADE`. A run groups all batches created in one
  upload/creation session. Source: [batches/models.py](MD-Automation_UI/MDAuto_UI/batches/models.py).
- **`DataSetRun` → `DataSetRunAuditEntry`** (1‑to‑many, `related_name='audit_entries'`, `on_delete=CASCADE`):
  each entry records the identifiers produced in LabVantage (batch, sample, worksheet, QC batch,
  QC method, workitem); ordered by `id`.
- **`Batch.samples`** is a free-text field (serialized sample rows from the uploaded template),
  not a normalized relation.
- **`CopyFpcItem`** ([copyfpc/models.py](MD-Automation_UI/MDAuto_UI/copyfpc/models.py)) and
  **`CopyMaterialItem`** ([copymaterial/models.py](MD-Automation_UI/MDAuto_UI/copymaterial/models.py))
  are **standalone tables** — no FKs. Rows are grouped logically by the auto-generated
  `filename` (one per uploaded spreadsheet) and progress through the shared
  `status` lifecycle `New → Queued → In Progress → Success | Error`.
- Both copy items reuse the same enumerations: `OU_CHOICES` (organizational unit),
  `REVISION_CHOICES` (`001`–`075`), and `FPP_STATUS_CHOICES` (`P` = Prepared, `C` = Current).
- `CopyFpcItem` drives **Use Case 01** (FPP replace) and `CopyMaterialItem` drives
  **Use Case 02** (material localization) in [`mda_workflows`](MD-Automation_UI/MDAuto_UI/mda_workflows).

---

## 7. External Integrations

| System | Protocol | Purpose | Auth |
|--------|----------|---------|------|
| **LabVantage LIMS** | REST (`/labvantage/rest`) | Create/edit master data & batches (AddSDI, EditSDI, actions, changelog) | `Authorization: Token …` |
| **Oracle — Nexus LIMS** | oracledb / SQLAlchemy | Direct SQL over `LV_SENSORY_PROD.*` and `S_*` tables | Key Vault creds |
| **MSSQL** | mssql-django / ODBC Driver 17 | ETL staging tables | Key Vault creds |
| **Enovia FPM** | REST (3DEXPERIENCE) | Supplier / plant / PQR sourcing for localization | Bearer token (encrypted) |
| **Azure Key Vault** (`kv-mdauto`) | azure-identity + keyvault-secrets | All DB/API secrets & environment config | ClientSecret / DefaultAzureCredential |
| **Azure Blob Storage** | azure-storage-blob | `certs`, `input`, `output`, `log`, `loadtemplates` containers | SA account key |
| **Ping Federated Auth** | SAML | SSO login (per-environment endpoints) | Federated |

---

## 8. Security Model

- **Edge auth:** SAML SSO (Ping Federated); `local` env can bypass via `skipSSO`.
- **API auth:** JWT via `djangorestframework-simplejwt` (`/api/token/`, `/api/token/refresh/`).
- **Secrets:** centralized in Azure Key Vault; resolved via Key Vault → `.env` → environment variables; never hard-coded in prod.
- **Transport:** HTTPS with SSL certs (dev/qa/prod build targets); certificates pulled from Blob `certs` container.

> **Hardening opportunities:** add Angular route guards + a single HTTP interceptor for token
> attachment/refresh; enforce non-permissive CORS in production; move most `AllowAny`
> DRF views to authenticated permission classes; enable LabVantage TLS verification
> (`verify=True`) outside dev.

---

## 9. Technology Stack Summary

**Frontend:** Angular 17 · Angular Material 17 · ag-Grid 31 · PrimeNG 17 · RxJS 6 · TypeScript (ES2020, strict).

**Backend:** Python · Django 5.0.2 · DRF 3.14 · SimpleJWT 5.3 · django-cors-headers · django-sslserver · django-pandas.

**Data / ETL:** oracledb · mssql-django · SQLAlchemy 2 · pandas 2 · numpy · openpyxl · fuzzywuzzy 

**Cloud:** azure-keyvault-secrets · azure-identity · azure-storage-blob · msal.

```
