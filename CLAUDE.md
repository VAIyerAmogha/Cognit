# CLAUDE.md

Guidance for Claude Code when working in this repo.

## Project
**Cognit** takes a product idea, finds competitors (including dead ones), benchmarks pricing, gives a verdict, and can re-check competitors on demand. The same engine also runs "as of" a past date (the historical backtest) and backfills pricing history from the Wayback Machine (the open SaaS pricing dataset).

Order of work: core (Validate, Profile, Price, evals, Deep Research baselines) → pricing dataset → backtest → extras (web UI, map, death reasons) only if time remains.

- Full idea and background: `cognit-project-idea.md`
- Phased build plan and current status: `plan.md`

## Stack (decided)
| Part | Choice |
|---|---|
| Backend | Python, LangGraph, FastAPI, Pydantic |
| LLMs | Groq API (small / medium / large models by job) |
| Database | MongoDB Atlas (also stores LangGraph checkpoints) |
| Tracing and evals | LangSmith |
| Search | Tavily (behind a small interface so it can be swapped) |
| Page reading | Jina Reader, then Firecrawl, then Wayback (reader chain). In `as_of` mode: Wayback captures only |
| History | Wayback Machine (CDX API and original captures) |
| Dataset release | CSV + Parquet on GitHub releases and Hugging Face Datasets |
| Frontend | Next.js (App Router, TypeScript), UI only. An extra, built only if time remains |
| Hosting | Frontend on Vercel, backend on Render (only when the web UI is built) |
| CI | GitHub Actions |

## Out of scope (do not add)
- No user-facing command line tool. Batch scripts for jobs (backfill, corpus build, exports) and evals are fine.
- No scheduler or cron. Watch runs on demand only, until the user says otherwise.
- No agent logic in the frontend.

## Repo layout
```
cognit/
  backend/
    core/      # graphs, subgraphs, agent loops, state, prompts, LLM client, time guard
    sources/   # search (Tavily, frozen corpus), reader chain, wayback
    db/        # MongoDB models and queries
    jobs/      # backfill, corpus build, dataset export (resumable scripts)
    evals/     # datasets, evaluators, baselines, backtest scoring, run scripts
    api/       # FastAPI app
    tests/
  dataset/     # companies.yaml, datasheet, changelog (release files go to GitHub/HF)
  frontend/    # Next.js app (extra)
  phases/      # sub-phase prompt files, created when a phase starts
  dev-docs/    # done notes and phase reports (gitignored)
  plan.md
  CLAUDE.md
  cognit-project-idea.md
```

## How we work together
The user wants to understand every piece of code as it is built. So:

1. **Work in small steps.** One small piece at a time (one file, or one function and its test). No large multi-file dumps.
2. **Explain before and after.** Before writing, say what you are about to build and why, in plain language. After writing, walk through what the code does.
3. **Stop at each checkpoint** in `plan.md` and wait for the user to confirm before moving on.
4. **Ask when a decision is the user's.** Offer a recommendation and the reason, not a long list of options.
5. **Show, don't hide.** Run the code and show real output so the user can see it working.
6. **Keep `plan.md` current.** Tick items off and note decisions as they are made.

## Phase workflow
The build follows `plan.md`. Each phase has **3 sub-phases** (for example 2.1, 2.2, 2.3).

**When the user starts a phase** (for example "start Phase 2"):
1. Create `phases/phase-N/` with one prompt file per sub-phase: `N.1-<name>.md`, `N.2-<name>.md`, `N.3-<name>.md`. Do not create files for phases the user has not started. Base them on that phase in `plan.md` (items and checkpoint numbers) **and** the matching sections of `cognit-project-idea.md` (the design details, e.g. the time guard, the grounding check, the stopping rule). If the two disagree, ask the user before writing the prompts.
2. Each prompt file has: goal, what to build, files expected to change, how to verify, and a "what the user should understand" list.
3. Show the user the three prompts and wait for approval before building anything.

**For each sub-phase:**
1. Work in small steps. Explain the code before and after writing it.
2. When it is finished and verified, write `dev-docs/phase-N/N.M-done.md`. Put a short, plain-language `## Summary` immediately below the title. Cover what was delivered and the key verification result in whatever length reads clearly. Follow it with what was built, files added or changed, how it works, and how it was verified.
3. Stop and wait for the user to confirm they understand before starting the next sub-phase.

**When all three sub-phases are done:**
1. Write `dev-docs/phase-N/report.md`: a basic run-down of the changes (files added or edited, what each does, how the pieces connect, what to run to see it working, open questions).
2. Give the user a short summary in chat and point to the report.
3. Tick the items in `plan.md` and add any decisions to its decision log.

`dev-docs/` is gitignored. It is for the user's own understanding, so write it in plain language.

## Code conventions
- Python 3.11+, type hints everywhere, Pydantic models for every LLM output and API payload.
- Keep each LangGraph node small and single-purpose. Reusable pieces (Search, Read, Extract, Cite) are subgraphs.
- Put prompts in `backend/core/prompts/`, not inline in node code.
- Cache every search and page fetch so tests are cheap and repeatable.
- Every LLM call goes through one Groq client wrapper: shared rate limiter, concurrency cap, retry with backoff and jitter, and a call cache keyed on (model, prompt version, input hash).
- Pin Groq model IDs in one config file, each with its training cutoff. Backtest analysis and prediction calls only use models whose cutoff is at or before `as_of`.
- Search, Read and Cite take an `as_of` parameter. Every fetched item records `captured_at`. Never bypass the time guard: anything captured after `as_of` must stop the run loudly.
- Never guess a price: an extracted price must appear in the page (grounding check); otherwise mark it `unknown` or `missing`.
- Graph state holds IDs and small fields only; large data lives in collections.
- Keep a budget guard (`cost_so_far`) in graph state.
- Never commit secrets. Use `.env` locally and platform environment variables in deploys; keep an `.env.example`.
- The frontend only talks to the backend over HTTP.

## Commands
All from `backend/`.

```bash
# first-time setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env      # then fill in the values

# every new terminal
source .venv/bin/activate

uvicorn api.main:app --reload   # run backend on localhost:8000
pytest                          # run tests
```

Frontend and eval commands get added when those exist.

## Notes
- Groq model names and prices change often. Check current docs before relying on them.
- When answering questions about prices or limits, verify against the vendor page.

## Phase 0.3 spike commands
From `backend/`:
```bash
LANGSMITH_TRACING=true .venv/bin/uvicorn api.main:app
.venv/bin/pytest -m "not integration" -q
.venv/bin/pytest tests/test_spike_flow.py -s -q
```
The integration test manages two separate server processes itself. It leaves its small checkpoint records in `cognit_spike.checkpoints` and `cognit_spike.checkpoint_writes` for inspection; filter both by the printed thread_id. Start with POST /spike/start {"idea":"..."}; resume with POST /spike/resume {"thread_id":"...","edited_list":["..."]}.
