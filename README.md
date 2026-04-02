# Nion Orchestration Engine (FastAPI Prototype)

This project is a simplified, layered orchestration system inspired by Nion’s “AI Program Manager” architecture. It exposes a small FastAPI backend that:

1. **L1 Orchestrator**: plans tasks only (no direct L3 access).
2. **L2 Coordinators (3 domains)**: execute L1-directed work by coordinating **domain-scoped L3 agents**.
3. **L3 Agents (functions)**: perform domain-specific extraction/tracking behaviors (implemented as lightweight function stubs).
4. **Cross-cutting agents**: shared agents (e.g., `knowledge_retrieval`, `evaluation`) that are callable from **L1 and L2**, but do **not** violate the hierarchy.

The system returns a formatted orchestration map in the exact “NION ORCHESTRATION MAP” style required by `assessment_rules.md`.

---

## Visibility / Hierarchy Rules (Strict)

The code enforces the required hierarchy:

- **L1 cannot call L3 directly**.
- **L2 calls L3**.
- **L1 only delegates to**:
  - an `L2Coordinator` by `L2Domain`, and
  - `CrossCuttingAgent`s directly.
- **L2 may only run L3 agents allowed for its domain**.

In this prototype:

- L3 and cross-cutting agents are implemented as plain functions and wrapped into agent classes.
- The “real” work is intentionally lightweight; the main goal is to match orchestration behavior and output formatting.

---

## Project Layout

Key modules:

- `nion/`
  - `layers/`: L1, L2, L3 abstractions
  - `orchestration_map.py`: formatting to match the assessment output
  - `l1_planner.py`: L1 planner (OpenAI-backed if configured, otherwise heuristic)
  - `plan_order.py`: dependency ordering for L1 plan tasks
- `app/`
  - `api/`: FastAPI routes
  - `agents/`: function implementations for L3 and cross-cutting
  - `services/`: orchestration execution service (L1 → L2 → L3, plus L1 cross-cutting)
  - `wiring.py`: builds the engine graph (L1 + 3 L2 coordinators + L3 agents + cross-cutting)
- `static/`
  - `index.html`: minimal frontend for test-case execution and visualization
- `scripts/`
  - `run_test_cases.py`: runs all cases from `test_cases.json` (no HTTP server required)

---

## Prerequisites

- Python 3.11+ (this project uses Python 3.13 in the dev environment, but it should work with 3.11/3.12 too)
- `pip`
- Optional: `OPENAI_API_KEY` if you want the L1 planner to use an LLM.

---

## Setup (Local Development)

From the project root (the folder that contains `requirements.txt`):

1. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

### Environment Variable (Optional)

If `OPENAI_API_KEY` is set, L1 planning uses the OpenAI planner:

```powershell
$env:OPENAI_API_KEY="your_key_here"
```

If it is not set, the system falls back to a deterministic **heuristic** planner (no external calls).

---

## Run the Backend (FastAPI)

Start the server:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Useful endpoints:

- `GET /health`
- `POST /v1/orchestrate` (returns JSON: orchestration map + message_id)
- `POST /v1/orchestrate/raw` (returns plain text orchestration map)
- Frontend UI:
  - `GET /ui/`
  - `GET /` redirects to `/ui/`

Interactive API docs:

- `http://127.0.0.1:8000/docs`

---

## Frontend UI (To Check Test Cases Easily)

With the server running, open:

- `http://127.0.0.1:8000/ui/`

The UI can:

- Load cases from the bundled `test_cases.json` (via `GET /v1/test-cases`)
- Run one selected case (`POST /v1/orchestrate`)
- Run a manual JSON message

Note: If you open `static/index.html` directly from disk (`file://`), browsers can block requests depending on security policy. Using the UI served by FastAPI (`/ui/`) avoids that.

---

## Check Test Cases (No Server Required)

This is the recommended “quick check” mode:

```powershell
python scripts\run_test_cases.py
```

To also save each output map:

```powershell
python scripts\run_test_cases.py --write-out
```

Outputs are written to:

- `out/MSG-101.txt`, `out/MSG-102.txt`, etc.

This runner:

- reads `test_cases.json`
- runs the orchestration pipeline in-process
- prints each resulting orchestration map to the console

---

## Manual Run via API (Quick Smoke Test)

Example request (PowerShell):

```powershell
$body = @{
  message_id = "MSG-101"
  source = "slack"
  sender = @{ name = "John Doe"; role = "Engineering Manager" }
  content = "What's the status of the authentication feature?"
  project = "PRJ-BETA"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/orchestrate/raw" `
  -Method Post `
  -Body $body `
  -ContentType "application/json; charset=utf-8"
```

---

## How I Solved the Reported Issues

### 1) L1 plan arrow formatting mismatch

Problem: the assessment expects the L1 plan lines to match the PDF character-for-character, specifically removing the arrow symbol.

Fix:

- Updated `nion/orchestration_map.py` so L1 plan lines now render as:
  - `[TASK-XXX] L2:<DOMAIN>`
  - `[TASK-XXX] L3:<agent>`
  rather than using a Unicode arrow.

This eliminates character differences in the output.

### 2) “Infinite Loop” behavior in Case 6 (`MSG-106`)

Problem: the final output appeared to repeat multiple times for the last case.

Root cause:

- The plan execution orderer (`nion/plan_order.py`) was not fully resilient to duplicate dependency edges.
- If the plan contained duplicate task ids (or duplicate dependency ids), the topological ordering could enqueue the same task multiple times.
- That led to repeated execution blocks and repeated console sections, which looked like an “infinite loop”.

Fix:

- Hardened `order_plan_tasks()` to:
  - de-duplicate tasks by `task_id` (first instance kept),
  - de-duplicate dependency edges using `set(...)`,
  - ensure the “incoming edge count” logic cannot be inflated by duplicate edges.

Verification:

- After the change, `MSG-106` produces exactly one orchestration map section and the `qna` output appears only once.

### 3) Test cases JSON validity (supporting step)

Problem:

- `test_cases.json` initially was not a valid JSON array (it contained multiple top-level objects).

Fix:

- Updated `test_cases.json` into a single JSON array of message objects so both:
  - the UI loader, and
  - `scripts/run_test_cases.py`
  can parse it correctly.

---

## Assumptions Made (Important for Review)

This prototype intentionally assumes:

- **L3 “function agents” are stubs**: they return deterministic “processed inbound message …” output. This keeps the focus on hierarchy + orchestration map formatting rather than real NLP extraction.
- **L1 planning is configurable**:
  - If `OPENAI_API_KEY` is set, planning uses an LLM.
  - Otherwise, the heuristic planner is used (no API calls).
- **L3 selection within each domain is heuristic**:
  - `app/services/execution_service.py` picks which L3 agents to run based on L1 task purpose + message content keywords.
  - This is sufficient for the internship assessment scaffolding.
- **Output formatting must match** `assessment_rules.md` exactly:
  - separators, headers, and indentation are controlled by `nion/orchestration_map.py`.

---

## Adding This to GitHub (and Not Committing `.venv`)

When you add this repository to GitHub:

1. Ensure `README.md` is included (already created in your workspace).
2. Do **not** commit virtual environment artifacts:
   - `.venv/`
3. Either:
   - create a `.gitignore` file with at least:

     ```gitignore
     .venv/
     out/
     ```

   - or use your existing `.gitignore` rules.

To add the files on GitHub using Git locally:

```powershell
git init               # only if not already a repo
git add README.md requirements.txt app/ nion/ scripts/ static/ test_cases.json
git commit -m "Add Nion orchestration FastAPI prototype"
git push
```

---

## What to Run for Submission

Recommended:

- `python scripts\run_test_cases.py --write-out`
- Copy/paste or inspect the generated `out/*.txt` orchestration maps.

If you also want to visually verify:

- start the server and open `http://127.0.0.1:8000/ui/`.

