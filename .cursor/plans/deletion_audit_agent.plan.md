---
name: Deletion Audit Agent
overview: Treat deletion_requests.csv as the only prediction input. Use every other participant CSV plus evidence to audit each case at audit_at, then write one output.csv row per case_id. Implement a LangGraph supervisor with specialized agents and retrieval tools (SQLite, pandas logs, identity, policy, vision).
todos:
  - id: scaffold
    content: Scaffold CLI + loaders + LangGraph stub; write 518-row output.csv (NOT_APPLICABLE, []); no cloud LLM (Ollama later)
    status: completed
  - id: agent-tools
    content: Implement supervisor plus Intent, Identity, Evidence, Policy, Planner, Serializer agents and their tools
    status: pending
  - id: identity-intent
    content: Identity graph from user_identities + user_audit_log; multilingual deletion-intent tool
    status: pending
  - id: sqlite-sql
    content: Load evidence/*.sql dumps into SQLite; query by identifiers, snapshot time, and replicas
    status: pending
  - id: logs-pandas
    content: Parse logs into pandas (and SQLite log_facts) with file_id and timestamps
    status: pending
  - id: json-txt
    content: Index JSON/txt records into the same fact schema
    status: pending
  - id: images-pdfs
    content: Extract structured facts from PNG/PDF while keeping original files as-is
    status: pending
  - id: policy-steps
    content: deletion_rules policy engine and FINDING/REMEDIATION/VERIFICATION step ordering
    status: pending
  - id: eval-sample
    content: Local scorer vs sample_output.csv plus Phoenix traces; three custom eval cases
    status: pending
  - id: full-run
    content: Run all 518 cases, write root output.csv, evaluation_report.md, usage_report.md, README
    status: pending
isProject: false
---

# Ghost Data Still Exists — Plan of Attack

Welcome to HackerRank Orchestrate. Build and ship Ghost Data Still Exists, an AI-powered deletion-audit agent. Challenge end time is **not configured**.

This revision follows [AGENTS.md](AGENTS.md) §6 and [problem_statement.md](problem_statement.md): **only `deletion_requests.csv` is scored as input**. Other CSVs are context used to judge whether deletion is actually complete. The system does **not** mutate source CSVs; it emits an audit plan in `output.csv`.

## Todo 1 — Scaffold (review gate)

Approved choices from the user:

- First run writes **all 518** `case_id`s to root `output.csv` as a stub: `deletion_status=NOT_APPLICABLE`, `steps_json=[]`. Later todos replace this with real audits.
- **No cloud LLM client** in todo 1. Intent/vision later use a **local** model (Ollama or similar) via env, not OpenAI/Anthropic/xAI keys.

In scope:

- `code/main.py` CLI: `python3 code/main.py` from repo root; paths relative to repo root.
- Load `dataset/deletion_requests.csv` only for this slice (other CSVs loaded as empty hooks or unused).
- LangGraph skeleton: Supervisor node that maps each case to the stub result (passthrough; no tool calls yet).
- Writer: header `case_id,deletion_status,steps_json`; sort by `case_id`; JSON array `[]` as text; exactly 518 data rows.
- `code/requirements.txt`: pandas, langgraph (minimal). No cloud SDKs.
- Short README run command (or a code/README note); venv stays in WSL, not Windows.

Out of scope for todo 1: identity, SQLite evidence, logs, policy, real intent, Phoenix, evaluation reports.

Acceptance:

- `python3 code/main.py` produces root `output.csv` with 518 sorted rows.
- Every row is `NOT_APPLICABLE` + `[]`.
- No API keys required.

## Input vs context vs output (contract)

```text
INPUT (predict every row)
  dataset/deletion_requests.csv     518 cases

CONTEXT (evaluate deletion completeness against these; never emit a row per CSV line)
  dataset/user_identities.csv       current user_id, name, email, phone, hash
  dataset/user_audit_log.csv        historical identifiers
  dataset/system_activity.csv       claims only (sync/delete/backup/index)
  dataset/deletion_rules.csv        required treatment per category
  dataset/evidence_files.csv        file_id -> path, origin, captured_at
  dataset/evidence/**               SQL, logs, JSON, PNG, PDF, txt
  dataset/sample_*                  public format + local eval gold

NOT USED FOR PREDICTIONS
  dataset/output.csv                blank template only
  anything outside dataset/         organizer-only; forbidden

OUTPUT (one row per case_id, sorted)
  <repo>/output.csv                 case_id,deletion_status,steps_json
```

`sample_deletion_requests.csv` / `sample_output.csv` are the 32-case dry run. Hidden grader uses the same schema on the 518 evaluation cases.

**Do not write one output row per user in `user_identities.csv`.** Output is keyed by `case_id` from the request file. A user may appear in multiple cases; decoy users appear in identities/activity/evidence and must be ignored unless linked to the request.

## What “evaluate for correctness and deletion” means

For **each request**:

1. **Intent** from `request_text` (any language). Access / correction / export / marketing opt-out → `NOT_APPLICABLE`, `steps_json=[]`.
2. **Identity** from request `email` against identities + audit log (current and old emails/phones/hashes/`user_id`).
3. **Search all context + evidence** at or before `audit_at` for remaining records, exposed PII, active sync, restore risk.
4. **Apply `deletion_rules.csv`**: DELETE, REDACT, ANONYMIZE, RETAIN, or tombstone (keep `user_id`, strip direct identifiers).
5. **Do not trust** `reported_status` or activity `reported_result`.
6. Emit structured analysis as `steps_json` (not free-text):

| `deletion_status` | What `steps_json` contains |
|---|---|
| `NOT_APPLICABLE` | `[]` |
| `INCOMPLETE` | FINDING (cite `file_id` / `activity_id` / `audit_id`) then REMEDIATION then VERIFICATION (`evidence_id=""` on future work) |
| `COMPLETE` | VERIFICATION only, each step citing evidence that proves the state at `audit_at` |

Step object shape is fixed: `step_no, phase, system_id, resource_id, operation, state, evidence_id`. Sort: phase, then allowed operation order, then `system_id`, then `resource_id`.

## Agents to build

Use **LangGraph** (Python) with a supervisor and specialized nodes. Deterministic tools do retrieval and policy; LLMs only handle language and pixels. This matches sample gold, which is too rigid for a single free-form chat agent.

```mermaid
flowchart LR
  req[deletion_requests.csv]
  sup[SupervisorAgent]
  intent[IntentAgent]
  ident[IdentityAgent]
  evid[EvidenceAgent]
  pol[PolicyAgent]
  plan[PlannerAgent]
  ser[SerializerAgent]
  out[output.csv]
  req --> sup
  sup --> intent
  intent --> ident
  ident --> evid
  evid --> pol
  pol --> plan
  plan --> ser
  ser --> out
```

- **SupervisorAgent** — one case at a time; enforces `audit_at` cutoff; retries missing evidence; never skips serializer.
- **IntentAgent** — deletion vs non-deletion. Early exit to `NOT_APPLICABLE`.
- **IdentityAgent** — expand email → `{user_id, emails, phones, hashes, names, account_ids}`.
- **EvidenceAgent** — call retrieval tools; return grounded facts with `evidence_id` and `captured_at`.
- **PolicyAgent** — map each fact to a rule (`USER_PROFILE`, `SEARCH_INDEX_ENTRY`, `SUPPORT_MESSAGE`, `ANALYTICS_PROFILE`, `BACKUP_ARCHIVE`, `ACCOUNT_TOMBSTONE`, …) and a required action.
- **PlannerAgent** — if any violation/risk: INCOMPLETE findings + ordered remediation (disable flows / block restore **before** delete/redact/anonymize) + verification. Else COMPLETE verification only.
- **SerializerAgent** — consecutive `step_no`, legal operations/states, CSV row, stable JSON.

Optional later: **VisionAgent** as a sub-tool of EvidenceAgent for PNG/PDF.

## Tools each agent should have

| Tool | Used by | Behavior |
|---|---|---|
| `load_case(case_id)` | Supervisor | Row from `deletion_requests.csv` |
| `classify_intent(request_text)` | Intent | Deletion authorized? Cached. |
| `resolve_identity(email, audit_at)` | Identity | Join identities + audit log; case-insensitive email |
| `query_sqlite(identifiers, as_of)` | Evidence | All `.sql` dumps loaded into SQLite; replica vs primary |
| `query_logs(identifiers, as_of)` | Evidence | Pandas `key=value` frames (also indexed in SQLite) |
| `query_records(identifiers, as_of)` | Evidence | JSON/txt under `evidence/records/` |
| `query_activity(resource_or_user, as_of)` | Evidence | `system_activity.csv` as **claims**, not proof |
| `open_evidence(file_id)` | Evidence | Manifest lookup; skip if `captured_at > audit_at` |
| `extract_image(path)` / `extract_pdf(path)` | Evidence | Files kept as-is; return structured facts |
| `apply_rules(facts)` | Policy | `deletion_rules.csv` |
| `build_steps(status, findings)` | Planner | Legal operations + sort |
| `write_output_row(...)` | Serializer | Root `output.csv` |

SQLite for SQL snapshots (and a unified `facts` table). Pandas for logs. Images/PDFs unchanged on disk.

## Data-source mapping (what “all CSVs except output” contribute)

- **user_identities** — who the request email is now.
- **user_audit_log** — who they were (old email still in search/support).
- **system_activity** — where to look (index/sync/restore events); verify with evidence.
- **deletion_rules** — whether leftover data is a violation or required retain.
- **evidence_files** — clock + `evidence_id` for citations.
- **evidence SQL/logs/JSON/images/PDFs** — actual state (present profile, 404, anonymized analytics, `restore_allowed=1`, tombstone PII, replica drift).

## Evaluation

- Score locally vs `dataset/sample_output.csv` (status, fields, sequence).
- Trace agent/tool calls with **Arize Phoenix** (local, no Docker). Langfuse optional if a LangSmith-like UI is needed. Cloud LangSmith is not local.
- Three custom cases in `evaluation_report.md` (non-deletion, replica drift, tombstone PII).
- `usage_report.md` for the 518-run token/cost totals.

## Implementation order

1. Scaffold graph + CSV IO + serializer.
2. Tools: identity, SQLite, logs, JSON.
3. Intent + policy + planner until sample cases 01–32 match.
4. Image/PDF tools for cases that need them.
5. Phoenix + sample scorer; then full 518 run.

## Risks

- Output keyed by `case_id`, not `user_id`.
- Decoy similar emails in logs.
- Replica drift (failover still has `account_005`).
- Later evidence after `audit_at` must not leak.
- COMPLETE steps must cite real `evidence_*`, not activity SUCCESS.
- Illegal extra operations or wrong phase order fail the grader.
