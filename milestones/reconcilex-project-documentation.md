# ReconcileX — Project Documentation

**Document status:** Initial proposal  
**Version:** 1.1  
**Last updated:** 2026-11-14  
**Project:** ReconcileX — Banking Transaction Reconciliation Platform

## 1. Project overview

ReconcileX is a web application for comparing transaction records from separate financial systems, such as a bank ledger and a payment processor. It synchronizes transaction data, pairs records that represent the same activity, and highlights missing, duplicated, or mismatched transactions. Finance staff can review each discrepancy, record a resolution, and monitor reconciliation progress from a dashboard.

### 1.1 Goals

- Reduce the time spent comparing transaction exports manually.
- Make reconciliation outcomes traceable and repeatable.
- Help users find missing, duplicated, and inconsistent transactions.
- Give reviewers a clear queue of unresolved items and their current status.

### 1.2 Scope

The initial release connects to a small set of defined transaction providers. A background thread periodically pulls transactions from configured providers into ReconcileX; users select two providers, choose a date range and matching rules, run a reconciliation, review results, and export or resolve them. Provider adapters should be designed so mock or course-demo providers can be used first. Payment initiation, accounting-system write-back, and automated machine-learning decisions are outside the initial scope.

### 1.3 Intended users

| User | Primary needs |
| --- | --- |
| Reconciliation analyst | Connect providers, run comparisons, inspect and resolve discrepancies. |
| Finance manager | Track completion, review outstanding issues, and export summaries. |
| Administrator | Manage users, access, configured providers, and workspace settings. |

## 2. Application specifications

### 2.1 Core workflow

1. The user signs in and opens a reconciliation workspace.
2. An in-process background thread periodically polls each configured provider adapter for new or changed transactions.
3. ReconcileX validates and normalizes provider responses, then stores accepted transaction records in PostgreSQL. Provider sync errors are recorded and shown to the user.
4. The user creates a reconciliation run using two configured providers and a date range. The matching process pairs their stored transactions using the configured rules.
5. The results are grouped into matched, unmatched, duplicate, and amount/date/reference mismatch categories.
6. The analyst reviews discrepancies, adds notes, and marks them resolved, ignored with a reason, or still under review.
7. The dashboard updates progress; the user can download a report of the run and its resolution history.

### 2.2 Transaction data

Each provider transaction should be normalized to these fields. Retain the provider name and external transaction identifier for traceability and idempotent synchronization.

| Field | Description |
| --- | --- |
| `source` | Configured transaction provider. |
| `external_id` | Identifier assigned by the source system, when available. |
| `transaction_date` | Date the transaction was recorded or settled. |
| `amount` | Signed decimal amount, stored with currency precision. |
| `currency` | ISO 4217 currency code. |
| `description` | Transaction narrative or memo. |
| `reference` | Payment or bank reference, when supplied. |
| `counterparty` | Counterparty name or account label, when supplied. |
| `synced_at` | Time the record was retrieved by ReconcileX. |

Provider-specific fields should map to these normalized fields during synchronization. Provider adapters should use external identifiers (or a documented stable key) to avoid creating duplicate transaction records on subsequent polls.

### 2.3 Matching and discrepancy behavior

The first version should use deterministic, explainable matching rules. A candidate pair may be considered a match when its currency and amount agree and its date, reference, or description satisfy the run's configured criteria. The system should show which fields matched and which differed. It must not silently discard ambiguous candidates.

| Result type | Meaning |
| --- | --- |
| Matched | A transaction in each source has a sufficiently strong corresponding record. |
| Missing from source A/B | A transaction has no corresponding record in the other source. |
| Duplicate | More than one source record appears to represent the same transaction. |
| Mismatch | Candidate records are related but differ in amount, date, currency, or reference. |
| Needs review | Available data does not support a confident automatic classification. |

Matching thresholds and tolerances should be visible to the user. A reconciliation run should preserve the rules used so its result can be explained later.

## 3. Functional requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | Users can authenticate and access only workspaces for which they have permission. | Must |
| FR-02 | Users can create a reconciliation run with a name, date range, and two data sources. | Must |
| FR-03 | Administrators can configure supported transaction providers and their access credentials. | Must |
| FR-04 | The application validates provider responses and reports sync errors with actionable messages. | Must |
| FR-05 | Users can view provider sync status and the last successful synchronization time. | Should |
| FR-06 | The system compares the two datasets and categorizes matched records and discrepancies. | Must |
| FR-07 | The system identifies likely duplicates and ambiguous matches for human review. | Must |
| FR-08 | Users can search, filter, and sort reconciliation results by status, amount, date, source, and discrepancy type. | Must |
| FR-09 | Users can inspect source details and the reasons behind a match or mismatch. | Must |
| FR-10 | Authorized users can add notes and change an issue's status to open, in review, resolved, or ignored. | Must |
| FR-11 | Status changes and notes are attributed to a user and timestamped. | Must |
| FR-12 | Users can view run-level counts and completion progress on a dashboard. | Must |
| FR-13 | Users can export results and a summary in CSV format. | Should |
| FR-14 | Users can revisit completed runs and view their matching rules and resolution history. | Must |
| FR-15 | Administrators can manage workspace members and assign roles. | Should |
| FR-16 | Provider synchronization is idempotent and does not create duplicate records when the same transaction is fetched again. | Must |

## 4. Non-functional requirements

| ID | Requirement | Initial target / guidance |
| --- | --- | --- |
| NFR-01 | Security | Enforce authenticated access, role-based authorization, secure password/session handling, and encrypted transport (HTTPS). |
| NFR-02 | Data protection | Do not log provider credentials or unnecessary payment details. Restrict access to provider data and define retention/deletion behavior before production use. |
| NFR-03 | Auditability | Record provider syncs, who ran a reconciliation, changed a status, or added a note, with timestamps. |
| NFR-04 | Performance | For an initial deployment, target a dashboard response under 2 seconds and completion of a 100,000-row comparison within 60 seconds on agreed reference hardware. |
| NFR-05 | Reliability | A provider sync or comparison failure must be reported without marking partial work as complete; the next poll or a user retry should be safe. |
| NFR-06 | Scalability | Keep provider polling outside web requests. The initial in-process polling thread is intended for a single application instance and should resume from persisted sync state after restart. |
| NFR-07 | Usability | Provide clear empty, loading, success, and error states; explain provider sync errors in user-readable language. |
| NFR-08 | Accessibility | Target WCAG 2.1 AA for key workflows, including keyboard navigation, focus visibility, labels, and contrast. |
| NFR-09 | Maintainability | Separate user interface, API, reconciliation logic, and persistence concerns; document APIs and data formats. |
| NFR-10 | Observability | Capture structured application logs and polling health metrics without exposing sensitive transaction content. |
| NFR-11 | Compatibility | Support current stable versions of Chrome, Firefox, Safari, and Edge on desktop-sized screens. |
| NFR-12 | Data integrity | Store monetary values as fixed-precision decimals and ensure a transaction cannot be attached to conflicting final match decisions within a run. |

## 5. Mockups and wireframes

These graphic mockups illustrate the proposed desktop interface and core workflow. They are visual direction for discussion, not final production screens.

### 5.1 Dashboard

The dashboard shows the workspace overview: outstanding work, recent runs, and provider sync health.

![ReconcileX workspace dashboard mockup](reconcilex-dashboard.png)

### 5.2 Create reconciliation / choose providers

The setup screen includes provider selection and explicit matching tolerances. These settings should be saved with the run.

![ReconcileX create reconciliation mockup](reconcilex-create-run.png)

### 5.3 Reconciliation results and issue review

The results screen pairs a filterable issue list with a detail panel. Source records are shown side by side, the differing amount is highlighted, and the classification reason remains visible alongside note and status actions.

![ReconcileX reconciliation results and issue review mockup](reconcilex-results-review.png)

Names, dates, and transaction values in the mockups are illustrative sample data.

### 5.4 Navigation and interaction notes

- Keep run status, date range, and issue counts visible while reviewing results.
- Filters should be combinable, and selected filters should be easy to clear.
- A resolution or ignore action should request confirmation and, where appropriate, a reason.
- Show the source record values side by side so differences are easy to spot.

## 6. Proposed architecture

The following is a logical architecture proposal for a first release. Provider polling runs in a dedicated background thread inside the backend application process. This keeps the initial deployment simple and assumes one application instance.

```mermaid
flowchart LR
    U[Finance user] -->|HTTPS| W[Web client]
    W -->|REST / JSON| API[Application API]
    API --> AUTH[Authentication and authorization]
    API --> DB[(Relational database)]
    API --> MATCH[Matching module]
    MATCH --> DB
    THREAD[Provider polling thread] --> ADAPTER[Provider adapters]
    ADAPTER --> P[Defined transaction providers]
    THREAD --> VALIDATE[Validation and normalization]
    VALIDATE --> DB
    API --> AUDIT[Audit event service]
    THREAD --> AUDIT
    AUDIT --> DB
```

### 6.1 Main components

| Component | Responsibility |
| --- | --- |
| Web client | Dashboard, provider selection and sync status, results table, filters, and issue review experience. |
| Application API | Authentication checks, workspace and run operations, result queries, and exports. |
| Provider adapters | Retrieve transaction data from each defined provider and convert provider-specific responses to the shared internal format. |
| Provider polling thread | Periodically calls configured adapters, validates and normalizes returned records, and stores them in PostgreSQL. It resumes polling from persisted sync state after restart. |
| Matching module | Applies explicit matching rules, records candidate pairs, and classifies discrepancies with explainable reasons. |
| Relational database | Stores users, workspaces, provider connections and sync checkpoints, transactions, runs, match results, issue states, notes, and audit events. |

### 6.2 High-level data relationships

```mermaid
erDiagram
    WORKSPACE ||--o{ MEMBERSHIP : has
    USER ||--o{ MEMBERSHIP : joins
    WORKSPACE ||--o{ RECONCILIATION_RUN : owns
    WORKSPACE ||--o{ PROVIDER_CONNECTION : configures
    PROVIDER_CONNECTION ||--o{ TRANSACTION : provides
    RECONCILIATION_RUN ||--o{ RUN_SOURCE : uses
    PROVIDER_CONNECTION ||--o{ RUN_SOURCE : selected_for
    RUN_SOURCE {
        int id PK
        int reconciliation_run_id FK
        int provider_connection_id FK
    }
    RECONCILIATION_RUN ||--o{ MATCH_RESULT : produces
    MATCH_RESULT ||--o{ TRANSACTION : references
    MATCH_RESULT ||--o{ ISSUE_NOTE : has
    USER ||--o{ ISSUE_NOTE : writes
    RECONCILIATION_RUN ||--o{ AUDIT_EVENT : records
    USER ||--o{ AUDIT_EVENT : performs
```

## 7. Proposed technology stack

The project brief does not specify an existing stack. The following choices prioritize a common, maintainable web stack and an explainable data-processing workflow.

| Layer | Proposed technology | Reason for choosing it |
| --- | --- | --- |
| Frontend | React with TypeScript | Component-based interface and static typing help maintain dashboard and review workflows as they grow. |
| Backend API | Python with FastAPI | Python works well for transaction data processing, and FastAPI provides typed request models and generated API documentation. |
| Database | PostgreSQL | Relational constraints and transactions fit workspace, run, transaction, match, and audit relationships. |
| API contract | REST with OpenAPI | Familiar integration model and machine-readable API documentation. |
| Deployment | Docker containers | Provides repeatable local and hosted environments; the hosting provider can be selected later. |
| Source control and documentation | GitHub with Markdown | Keeps specifications, change history, and implementation review close to the code. |

## 8. Security, privacy, and operational considerations

- Use workspace-scoped authorization on every API operation that reads or changes a run or transaction.
- Keep provider credentials protected and encrypted where stored; never include credentials in logs.
- Keep secrets out of source control and logs. Use environment-specific secret management in deployment.
- Generate exports on demand and avoid retaining generated export files after download.
- Keep the audit history for provider synchronization, run creation, status changes, notes, and exports. Avoid recording unnecessary sensitive values in audit messages.
- Validate provider responses, dates, currencies, and decimal amounts before storing transaction records.
- Treat provider data as untrusted input and safely encode values when rendering or exporting them.
- Run only one polling thread per application instance. This initial design assumes a single backend instance; multiple instances would need coordination to avoid duplicate polling.

## 9. Acceptance criteria for the initial release

1. An authorized user can configure two providers, synchronize transactions, and create a run for a selected period.
2. Invalid provider responses produce a clear sync error and do not create incomplete transactions.
3. A valid run produces matched and discrepancy categories, with a reason visible for each non-obvious classification.
4. An analyst can filter issues, inspect source values, add a note, and resolve or ignore an issue with a recorded actor and time.
5. The dashboard reflects run totals and resolution progress after updates.
6. A user can export the run's results, and access controls prevent users outside the workspace from viewing them.
7. A completed run can be reopened with its matching configuration and audit history intact.

## 10. Team roster and assigned roles

Names are placeholders. Replace them with the complete student roster and agreed role assignments before submission.

| Student | Assigned role | Main responsibilities |
| --- | --- | --- |
| Bianca-Ioana TĂNASE | Business Analyst | Gather requirements, document user needs, and maintain project scope. |
| Andrei GORNEANU | QA Engineer | Define acceptance criteria and verify application behavior. |
| Marius-Daniel SAFTA | UI/UX Designer | Design user flows, wireframes, and application screens. |
| Cezar-Gabriel NAGHI | DevOps Engineer | Manage deployment environments and delivery automation. |
| Vlad-Ionut ȘALGĂU | Solution Architect | Define system architecture, component boundaries, integrations, and technical decisions. |
| Andrei GORNEANU | Frontend Developer | Implement the dashboard, provider selection, reconciliation results, and issue-review screens. |
| Andrei GORNEANU | Backend Developer | Implement APIs, provider adapters, data persistence, matching, and discrepancy classification. |

## 11. Document changelog

| Version | Date | Contributor | Sections worked on | Change summary |
| --- | --- | --- | --- | --- |
| 1.0 | 2026-11-14 | Gorneanu Andrei | Initial document | First iteration of milestone 1 documentation |
| 1.1 | 2026-11-14 | Gorneanu Andrei | Team roster | Assign roles |
| 1.2 | 2026-11-15 | Gorneanu Andrei | Team roster | Assign Frontend Dev role |
| 1.3 | 2026-11-15 | Gorneanu Andrei | Mockups and wireframes | Create mockups |
