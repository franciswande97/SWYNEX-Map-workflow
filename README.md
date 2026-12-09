# Task 01 — Map Workflow (Simulated Lead Routing Project)

## Overview
This task maps the lead routing workflow for the simulated AI Workflow Automation project (SWYNEX Technologies — Task 01). It validates incoming lead events against schema rules, assigns routing states and owner queues without silently altering missing or invalid values, and records validation outcomes using local synthetic/practice files.

## Workflow Map

```mermaid
flowchart TD
    A["Incoming Lead Event<br/>(event_id, lead_id, segment, status, attempt)"] --> B{"Validate Schema & Rules<br/>(data-dictionary.csv)"}
    B -- "Missing / Empty / Invalid / Out of Range" --> C["INVALID_INPUT<br/>Owner: Data Hygiene / Dead-Letter Log"]
    B -- "Valid (PASS)" --> D{"Evaluate status"}
    D -- "status == closed" --> E["ARCHIVED_NO_ROUTE<br/>Owner: No Owner (Closed Archive)"]
    D -- "status == pending" --> F{"attempt == 5?"}
    F -- "Yes (attempt == 5)" --> G["ESCALATE_MANUAL_REVIEW<br/>Owner: Sales Ops / RevOps Escalation Queue"]
    F -- "No (attempt 1..4)" --> H["RETRY_QUEUE<br/>Owner: Automated Follow-Up / Sequence Queue"]
    D -- "status == open" --> I{"Route by segment"}
    I -- "Enterprise" --> J["ROUTED_ACTIVE<br/>Owner: Enterprise AE Queue"]
    I -- "Mid-market" --> K["ROUTED_ACTIVE<br/>Owner: Mid-Market Sales Queue"]
    I -- "Small business" --> L["ROUTED_ACTIVE<br/>Owner: SMB Inbound Queue"]
```

## Routing States & Owner Rules

- **`INVALID_INPUT`** -> **Data Hygiene / Dead-Letter Log**: Any required field (`event_id`, `lead_id`, `segment`, `status`, `attempt`) is missing, empty, malformed, or outside allowed dictionary constraints.
- **`ARCHIVED_NO_ROUTE`** -> **No Owner (Closed Archive)**: Valid record with `status == closed`.
- **`RETRY_QUEUE`** -> **Automated Follow-Up / Sequence Queue**: Valid record with `status == pending` and `attempt` below max attempt (`< 5`).
- **`ESCALATE_MANUAL_REVIEW`** -> **Sales Ops / RevOps Escalation Queue**: Valid record with `status == pending` and `attempt == 5`.
- **`ROUTED_ACTIVE`** -> **Segment Owner Queue**: Valid record with `status == open`:
  - `Enterprise` -> `Enterprise AE Queue`
  - `Mid-market` -> `Mid-Market Sales Queue`
  - `Small business` -> `SMB Inbound Queue`

## Folder Structure

- `inputs/`: Original practice/dictionary/validation/mock files plus synthetic test input (`test.csv`).
- `working/route_leads.py`: Python CLI script that validates records, applies routing rules, and writes working/output CSVs.
- `outputs/`: Generated routed CSV outputs from validation runs.

## Inputs, Assumptions & Constraints

- **Synthetic / Practice Data Only:** All records are fictional/synthetic; no real customer data, credentials, or production systems are used.
- **No Silent Imputation:** Missing, blank, or invalid fields are preserved as observed and flagged in `validation_errors` (`INVALID_INPUT`) rather than silently overwritten.
- **Rules & Constraints:** Enforces the 5 required fields (`event_id`, `lead_id`, `segment`, `status`, `attempt`), ID formats (`EVENT-####`, `LEAD-####`), allowed segments (`Small business`, `Mid-market`, `Enterprise`), allowed statuses (`open`, `pending`, `closed`), and integer `attempt` range `1..5`.

## Setup & How to Run

1. Activate the virtual environment in PowerShell from `Task 1`:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Run against practice data and synthetic test cases:

   ```powershell
   python .\working\route_leads.py --input .\inputs\practice-data.csv --output .\outputs\routed-practice-data.csv
   python .\working\route_leads.py --input .\inputs\test.csv --output .\outputs\routed-test.csv
   ```

## Validation & Observed Results

- **Practice dataset (`practice-data.csv`, 24 records):** `PASS: 24, FAIL: 0` -> output written to `.\outputs\routed-practice-data.csv`.
- **Synthetic edge/normal test set (`test.csv`, 3 records — normal case, empty/missing input case, and constraint violation case):** `PASS: 1, FAIL: 2` -> output written to `.\outputs\routed-test.csv`.

## Limitations

- Operates locally on static CSV/JSON files; does not yet connect live/mock APIs or webhooks (Task 2), execute automated retry loops or deduplication (Task 3), or cover full end-to-end integration test suites (Task 4).