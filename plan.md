# Cognit build plan

Structure only. Details, prompts and exact tasks get decided together before each phase starts. The full spec (with the reasoning behind each item) is `cognit-project-idea.md`.

**Working rule:** every phase is split into small steps. After each step Claude explains the code, and we pause at each **Checkpoint** before continuing. Nothing moves on until you understand it and say go.

## Flow for every phase

1. **You start a phase** ("start Phase N"). Claude creates `phases/phase-N/` with 3 sub-phase prompt files (`N.1`, `N.2`, `N.3`) and shows them to you. Later phases stay as outlines until you start them.
2. **You approve the prompts.** Nothing is built before that.
3. **Each sub-phase:** small steps, explanation before and after each piece of code. When it is done and verified, Claude writes `dev-docs/phase-N/N.M-done.md`. Every done note opens with a short, easy-to-read **Summary** of what was delivered and the key verification result. Claude then waits until you confirm you understand.
4. **End of phase:** Claude writes `dev-docs/phase-N/report.md` (files changed, what each does, how the pieces connect, how to run it) and summarizes it in chat. Then this file is updated.

`dev-docs/` is gitignored (local notes only).

```
phases/phase-N/N.1-<name>.md      # task prompts, created when the phase starts
phases/phase-N/N.2-<name>.md
phases/phase-N/N.3-<name>.md
dev-docs/phase-N/N.M-done.md      # one per finished sub-phase
dev-docs/phase-N/report.md        # one per finished phase
```

**Status key:** `[ ]` not started, `[~]` in progress, `[x]` done

**Order:** core (Phases 0–4) → pricing dataset (5–6) → backtest (7) → write-ups (8) → extras only if time remains (9).
**Time:** about 10 hours a week; ~32–40 weeks in total. Cut lines are in the spec, section 10.

---

## Phase 0: Foundations and risk spike · core · 1–2 weeks
**Goal:** a working skeleton, and proof that the risky parts of the stack work.

- [x] Repo layout, `.env.example`, `.gitignore`
- [x] Python backend skeleton (FastAPI "hello", dependency management)
- [x] MongoDB Atlas cluster and connection test
- [x] Groq client wrapper (retry, backoff, pinned model IDs **with their training cutoffs**, rate-limit headers logged) with one test call
- [x] LangSmith trace verified through v2 API (input, output, tokens, latency); opened in browser
- [x] **Spike:** a tiny LangGraph graph with a MongoDB checkpointer and a pause-and-resume (interrupt), driven from a test script

**Checkpoint 0:** one traced run pauses, survives a server restart, and resumes; its checkpoint documents are under 50 KB. You can explain each hop.

---

## Phase 1: Building blocks, limits and time travel · core · 3 weeks
**Goal:** the reusable pieces everything else uses, built with the `as_of` date from day one.

- [x] **Measure Groq's real free-tier limits** with one ~12k-token extraction call, before any fan-out; check Batch API availability
- [x] LLM client: token-bucket limiter, concurrency cap, backoff with jitter, LLM call cache, cost tracking
- [x] Data models and collections (global competitors, project links, pricing observations and tier sets, snapshots, caches), `captured_at` on every fetched item, IDs-only state
- [ ] **Search** subgraph (Tavily backend, eval-time blocking, `as_of` parameter)
- [ ] **Read** subgraph: live reader chain (Jina → Firecrawl → Wayback) and the as_of path (closest capture at or before, original capture only)
- [ ] **Time guard** with its blocking test
- [ ] **Extract** (with the grounding check) and **Cite** subgraphs
- [ ] Start answer keys for the 3 development markets

**Checkpoint 1:** limits written down; 15 parallel calls, 0 failures on one key; reruns make 0 network calls; live reader chain usable on ≥ 90% of 25 pricing pages; as_of reader correct on 20 of 20 test URLs; the guard test stops a run fed a later capture.

1.1 verified on 2026-12-17. The configured Groq organization reported 8,000 TPM and 100 requests per day for the 20B route. Batch returned 403 on the Free plan. The verified fan-out had 15 successes in 15 attempts, followed by 15 local cache hits with zero outbound attempts. See `dev-docs/phase-1/1.1-done.md` for the probe and Atlas checks.

---

## Phase 2: Validate · core · 3 weeks
**Goal:** idea in, list of competitors out, with status and evidence.

- [ ] Discovery loop with stopping rule and saved stop reason
- [ ] Entity resolution (domains, redirects, rebrands, products vs. companies)
- [ ] Relevance check
- [ ] Status from several signals, with confidence and evidence
- [ ] Human review pause (list plus feature checklist), resume with edits
- [ ] FastAPI endpoints for Validate and Review
- [ ] Finish answer keys for the 8 broad markets; build the 5 niche lists

**Checkpoint 2:** on 3 development markets the loop stops as `saturated` in ≥ 2 of 3 runs, in budget 100%; duplicate rate < 5%; first recall and status numbers written down.

---

## Phase 3: Profile, Price and the report · core · 3–4 weeks
**Goal:** profiles, a pricing table, a verdict, and the pricing history engine.

- [ ] Profile fan-out with reuse of fresh profiles
- [ ] Pricing page finder agent
- [ ] Pricing extraction (toggles, currency and region, contact sales, usage), grounding check, normalization, checklist comparison
- [ ] Report: gap claims with confidence, targeted gap check, verdict
- [ ] Pricing history graph (fingerprint, pending/confirmed) and "Check now" for Watch
- [ ] Budget guard; endpoints for Profile, Price, Report, Watch
- [ ] Label ~30 live pricing pages and ~30 page-finder cases

**Checkpoint 3:** one idea runs end to end on one key with cost and time shown; page finder right on ≥ 80% with ≤ 6 tool calls; first pricing-accuracy number; pending/confirmed works.

---

## Phase 4: Evals and the Deep Research baselines · core · 5–6 weeks
**Goal:** the first headline result, with honest numbers.

- [ ] Eval datasets in LangSmith, versioned
- [ ] Evaluators: recall (blocked/unblocked), precision, status, entity, profile, pricing, page finder
- [ ] Trajectory evals for both loops (with the extra-rounds probe)
- [ ] Baselines: single prompt; ChatGPT and Perplexity Deep Research (by hand)
- [ ] Model choice experiment (live and archived pages)
- [ ] Pass/fail judge, second labeler, kappa
- [ ] Run-to-run variance; failure analysis; v1 → v2 → v3
- [ ] CI gate: deterministic blocking part, non-blocking recall report

**Checkpoint 4:** the Deep Research table filled with mean ± spread (broad and niche, blocked and unblocked); kappa reported; model table filled; one improvement larger than the spread; CI gate runs on a pull request.

---

## Phase 5: Pricing dataset pilot · feature · 3 weeks
**Goal:** 50 companies of pricing history, measured and published as v0.1.

- [ ] Company-selection rule; 50 pilot companies (including dead ones) in `dataset/companies.yaml`
- [ ] Pricing URL timelines (archive listings plus page finder in as_of mode)
- [ ] Backfill job: quarterly, polite, resumable, fingerprint rule, Batch API where available
- [ ] Quality flags; coverage check; ~50 hand-labeled archived snapshots
- [ ] Known-changes set: change-detection precision and recall
- [ ] CSV + Parquet export, datasheet draft, publish v0.1

**Checkpoint 5:** 50 companies backfilled; coverage reported; extraction accuracy on ~50 archived snapshots; change-detection precision/recall; v0.1 on Hugging Face and GitHub.

---

## Phase 6: Dataset v1.0 and findings · feature · 4–6 weeks
**Goal:** 300 companies, monthly, published with findings.

- [ ] Scale to 300 companies, monthly (500 only if coverage and accuracy hold)
- [ ] ~100 hand-labeled archived snapshots; second labeler on 20
- [ ] Live refresh script (`source = live`)
- [ ] Datasheet, changelog, license, corrections process; publish v1.0
- [ ] 3–5 pre-planned findings; blog post

**Checkpoint 6:** v1.0 published; accuracy on 100 archived snapshots at or above the post-pilot target, kappa on 20; coverage by year and category; ≥ 3 findings with sample sizes and limits.

---

## Phase 7: Backtest · feature · 7–9 weeks
**Goal:** the second headline result: does Cognit beat the base rate, and how much could be memory?

- [ ] Choose `as_of`; pin models by training cutoff
- [ ] Coverage check; choose 8–12 markets (3 development)
- [ ] Frozen corpus per market and its search backend
- [ ] As_of runs on development markets, zero guard violations
- [ ] Question templates; all predictors (Cognit, base rate, single prompt, no-evidence, masked); mask check
- [ ] Freeze prompts; run held-out markets once; export and hash predictions; **you commit the file**
- [ ] Pricing history for backtest competitors (cohort `backtest`)
- [ ] Resolution sheet: LLM first pass, your check, second labeler on ~30
- [ ] Scoring: Brier, skill score, calibration chart, by type, market-level bootstrap, false-gap rate
- [ ] Optional: live-search ablation on development markets

**Checkpoint 7:** 100+ resolved held-out predictions; Brier and skill vs. base rate with 95% CIs; calibration chart; normal / no-evidence / masked side by side with the mask check; zero guard violations; resolver kappa.

---

## Phase 8: Write-ups and polish · 2 weeks
**Goal:** the results are easy to find and to trust.

- [ ] README: Deep Research table, then the backtest (leakage as a finding), then the dataset; architecture; limits
- [ ] Online evaluators in LangSmith
- [ ] Write-ups: dataset findings; "evaluating a market research agent against Deep Research and against history"

**Checkpoint 8:** all three headline numbers, with error bars, on the README's first screen.

---

## Phase 9: Extras (only if time remains)
- [ ] Web UI (Next.js), invite-code sign-in, per-user run limit, deploy to Render and Vercel
- [ ] Watch digest and significance filter for non-pricing pages
- [ ] Market map from measured fields
- [ ] Death reasons from primary sources only
- [ ] Dataset browser page

---

## On hold
- Scheduler for Watch (weekly runs, daily confirm)
- Email or Slack digests
- Second search source (Exa)

## Decision log
| Date | Decision | Reason |
|---|---|---|
| 2026-12-02 | Python backend, Next.js frontend | Best LangGraph support, user preference |
| 2026-12-02 | Backend on Render, frontend on Vercel | No short function time limit for long runs |
| 2026-12-02 | MongoDB Atlas, Groq API | User choice |
| 2026-12-02 | No CLI | Keep scope small |
| 2026-12-02 | Tavily for search, Jina Reader for pages | Simplest start |
| 2026-12-03 | Spec revised after engineering and business review | Baselines, agent loops, honest gap claims, eval fixes (spec section 16) |
| 2026-12-03 | Firecrawl, then Wayback, as reader fallbacks, in Phase 1 | Jina alone fails on JavaScript-heavy pricing pages |
| 2026-12-03 | Scheduler stays on hold | User decision; Watch runs from "Check now" or a script |
| 2026-12-03 | Added the pricing-history dataset and the historical backtest | Novelty; one shared engine (Wayback-aware Read + Extract + pricing history) |
| 2026-12-03 | Order: core → dataset → backtest → extras; web UI, sign-in and deploy are extras | Depth and measured results over features |
| 2026-12-03 | Time travel via a frozen corpus of archived pages, not filtered live search | Live search ranking reflects what happened after `as_of` (survivorship) |
| 2026-12-03 | Backtest predictions from fixed question templates, answered by every predictor | Fair Brier comparison; the agent can't pick easy predictions |
| 2026-12-03 | `as_of` built into Search, Read and Cite from Phase 1 | Cheaper than retrofitting every node |
| 2026-12-03 | No Next.js in Phase 0; spike driven by a test script | Web UI is an extra |
| 2026-12-07 | pip and venv, versions pinned with `==` | Standard tools, nothing extra to install |
| 2026-12-07 | `httpx2` instead of `httpx` for tests | Starlette deprecated `httpx` in its test client |

| 2026-12-17 | Small/medium use GPT-OSS 20B; large uses 120B | Current public production models; June 2024 cutoff stored conservatively as June 30. Medium remains an alias until measured. |
| 2026-12-17 | One Groq budget per model ID and three global in-flight attempts | 20B probe exposed 8,000 TPM and 100 RPD. Low reasoning with a 1,024-token completion allowance passed the short pricing extraction fan-out. |

### Checkpoint 0 verification — 2026-12-17
The HTTP restart test passed: first server terminated after review interrupt; fresh server resumed the same thread using MongoDB. Stored BSON total: 9,961 bytes (5 checkpoints, 17 pending writes). LangSmith verified both Groq calls and graph halves under thread `e6d8d554-8dcb-4586-aa2e-749d0d1d1947`. Start and resume are separate traces grouped as one thread, rather than a trace held open across human review. Awaiting user walkthrough before Phase 1.
