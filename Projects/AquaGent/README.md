# AquaGent Web — CS3151

A full-stack **academic demonstration** aligned to the latest supplied `AquaGent Lab5 Final.pdf` (10 use cases, REQ-01–40, five role workspaces). The original Bayesian inference, Fog/MOF scientific demo equations and CSP were retained from `AquaGent_3.zip`. The original lab PDFs and SRS were not edited.

Team: Zainab Alameri · Abubaker Baobaid

## Screenshots

Real screenshots of the running app, taken by `tests/browser_check.py` (see `evidence/`).

| Sign in | Operating plan (Bayesian + CSP) |
|---|---|
| ![Sign in](evidence/01-login.png) | ![Operating plan](evidence/03-planning.png) |
| **Plant monitoring** | **Phone (390 px)** |
| ![Plant monitoring](evidence/02-monitoring.png) | ![Phone view](evidence/06-mobile.png) |

## Quick start — Mac / Linux

Clone this repository, open a terminal in its folder, and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Alternatively `bash start.command` performs these steps. Python 3.11+ recommended. Dependencies must be available from pip on first installation. Stop with Ctrl+C. On Windows use `.venv\Scripts\activate` instead of `source`.

The locally tested configuration serves the functional HTML/CSS/JS frontend and FastAPI from the same origin, with SQLite. It automatically creates and seeds `aquagent.db` on first launch. Use a fresh database for a clean demo; renaming the old database preserves your prior records. Do not expose this demo to the internet.

## Demo accounts

All five demo accounts use password `AquaDemo!2026`. The login form provides a demo-role selector for convenience; the server validates credentials and determines the role. The selector does not grant permissions.

| Role | Email | Workspace |
|---|---|---|
| Plant Operator | operator@aquagent.demo | UC-02,03,04,05 |
| Site Engineer | engineer@aquagent.demo | UC-06,07 |
| Maintenance Technician | technician@aquagent.demo | UC-08 |
| System Administrator | admin@aquagent.demo | UC-01 administration, UC-09 |
| Site Manager / Water Customer | manager@aquagent.demo | UC-07,10 |

UC-01 authentication applies to all roles. Public deployment is not supported by this demo: default credentials are intentionally public, HTTPS/MFA/rate limiting and security review remain required. Changing `DEMO_PASSWORD` before first seed changes backend demo passwords, but the demo selector still fills the documented default; type the new password manually.

## Demonstration sequence

1. Operator: select normal simulation; open planning; generate a 4-hour plan. Compare Fog/MOF, view the Bayesian probability and CSP alternatives.
2. Operator: return to monitoring, inject threshold/missing/offline event, reopen pending plan. Approval is blocked; reject the plan. Restore normal source readings, generate a new plan and approve it. Decision is persisted; **no physical command is sent**.
3. Technician: open fault diagnosis, select related alarm, record a passing device verification, then resolve the alarm. Failed or absent verification does not permit closure.
4. Engineer: inspect stored weather and telemetry history, forecasts, period KPIs, quality samples and equipment alarm history.
5. Administrator: create a demo account, change its role, update the device registry and policy, view audit logs, and disable the account. Role and active status are checked on each protected API request.
6. Manager: view daily production/target, reporting period KPIs, service-impact events and recorded water quality. Missing data is not marked Met or Safe.

## Proposed five-container deployment

`compose.yaml` describes the target Web UI (Next.js wrapper), Application API (FastAPI), PostgreSQL, Planning Worker and Device Gateway. Only API owns DB writes; the worker computes forecasts without database/device access; the gateway produces simulated source records only. The browser never connects directly to worker/gateway. The tested local alternative uses the same application logic and browser assets without npm or PostgreSQL.

With Docker and network access:

```bash
docker compose up --build
```

Open http://localhost:3000 (Next.js wrapper) or http://localhost:8000 (same direct frontend). The Compose deployment is **provided but not run in the restricted verification environment**: npm downloads and a PostgreSQL server were unavailable. The Next.js wrapper serves the existing JS/CSS UI via rewrites rather than a full React component migration. PostgreSQL DDL was compiled, not executed. Treat this configuration as a deployment candidate, not verified production infrastructure.

## Source structure

- `app.py`: identity, monitoring, planning approval, alert, reporting and maintenance routes; audit and role policy.
- `storage.py`: SQLAlchemy relational schema with 22 canonical Lab 5 tables plus sessions; physical PK/FK names and selected indexes; retains JSON payload snapshots for demonstration. `docs/postgresql_schema_preview.sql` is a compiled preview.
- `src/`: preserved scientific algorithms; `strategies.py` connects Lab 5 Strategy design to forecasts.
- `services.py`, `worker.py`, `gateway.py`: internal planning and source simulation contracts; separate-process mode via `WORKER_URL` and `GATEWAY_URL` or in-process local fallback.
- `web/`: complete local browser UI, responsive layout, role-based navigation.
- `frontend/`: Next.js delivery wrapper; unverified npm build.
- `tests/`: original scientific tests plus API, role and safety tests; `browser_check.py` browser workflow.
- `evidence/`: actual UI screenshots and test outputs, not design mockups.
- `docs/REQUIREMENT_TRACEABILITY.md`: coverage and limitations mapped to REQ-01–40.
- `docs/QA_REPORT.md`: verification scope, reproducibility, outstanding limitations.

## Re-run verification

```bash
python -m pip install pytest httpx playwright
python -m pytest -q
```

Browser smoke test requires Chromium. Start a **fresh** demo DB on port 8765; set `CHROMIUM_PATH` to your executable. For a normal browser connection use `BROWSER_DIRECT=1`; in the restricted environment, `browser_check.py` uses a controlled browser-to-HTTP bridge because direct browser navigation is blocked by policy. The bridge is test-only; runtime app uses native fetch and HTTP cookies.

```bash
# terminal 1
DATABASE_URL=sqlite:///./browser-qa.db python -m uvicorn app:app --host 127.0.0.1 --port 8765
# terminal 2
BROWSER_DIRECT=1 CHROMIUM_PATH=/path/to/chromium python tests/browser_check.py
```

For a separated local stack, run `uvicorn worker:app --port 8001` and `uvicorn gateway:app --port 8002` in separate terminals, then run the API with `WORKER_URL=http://127.0.0.1:8001 GATEWAY_URL=http://127.0.0.1:8002`. The test environment used distinct service processes for the final UI suite.

## Academic scope

All plant/weather/production/energy/quality data in this deliverable are simulated, all predictions illustrative, no physical control and no potable-water certification. The 40 requirements are traced, but this does not certify that every SMART target or all acceptance criteria have been independently verified. Read the QA report for partial features, unsupported deployment/security tests and deviations from the exact ER and architecture.
