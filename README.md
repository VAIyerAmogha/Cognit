# Cognit

Cognit is a market research agent in development. Give it a product idea and the goal is to find competitors, compare their public pricing, and show the evidence behind the findings. The same pipeline is designed to research a market as of a past date using archived pages.

## What works today

The runnable demo is a FastAPI and LangGraph prototype. It drafts a list of competitors with Groq, pauses for you to edit the list, and saves its progress in MongoDB. You can restart the API, resume the same run, and get a summary of the edited list.

The backend also has a shared Groq client with rate limits, retries, structured output validation, and a response cache. MongoDB stores competitors, pricing observations, and snapshots by ID so graph checkpoints can stay small.

| Verified check | Result |
| --- | --- |
| [Pause, restart, and resume](backend/tests/test_spike_flow.py) | A fresh API process resumed the same run from MongoDB. The checkpoint documents totaled under 10 KB. |
| [Concurrent pricing extraction](backend/jobs/groq_fanout.py) | 15 distinct synthetic pricing requests completed in 15 attempts on a single Groq Free plan key. |
| [Offline cache replay](backend/jobs/groq_fanout.py) | All 15 results replayed with zero outbound calls and zero additional estimated Groq cost. |

## Run locally

From the repository root, using Python 3.11 or newer:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
cd backend
.venv/bin/python -m pytest -m "not integration"
```

To run the live demo, copy [`.env.example`](.env.example) to `.env` at the repository root and set `MONGODB_URI` and `GROQ_API_KEY`. For optional LangSmith tracing, set `LANGSMITH_API_KEY` and `LANGSMITH_TRACING=true`. Keep `.env` local.

From `backend/`:

```bash
.venv/bin/python -m uvicorn api.main:app --reload
```

Open the [interactive API docs](http://127.0.0.1:8000/docs) and try the review flow.

1. Send `POST /spike/start` with `{"idea": "AI meeting notes for small law firms"}`. Save the returned `thread_id` and review the draft.
2. To try checkpoint recovery, stop the API and start it again with the same MongoDB settings.
3. Send `POST /spike/resume` with that `thread_id` and an `edited_list` of one to three competitor names. The response summarizes your edited list.

Run `.venv/bin/python -m pytest -m integration` from `backend/` to exercise the live integrations, including the restart flow.

## Roadmap

- **Live research** — discover competitors, show which sources were searched, and compare prices backed by those sources.
- **Historical backtests** — research frozen sets of archived pages as of a chosen date and score dated predictions against what happened.
- **Pricing history** — use the same extraction pipeline to build a public SaaS pricing dataset, with measured extraction accuracy.

The evaluation plan compares Cognit with single-prompt and Deep Research baselines on competitor recall, pricing accuracy, cost, and runtime. See the [project design](cognit-project-idea.md) and [build plan](plan.md).
