# Cognit: a market-research agent tested against Deep Research and against history

> **One line:** Describe a product idea. Cognit finds the competitors, reads their pricing into one comparable table, and tells you what it found and what it couldn't rule out. It is measured three ways: **against ChatGPT and Perplexity Deep Research** on the same questions; **against history**, by running it as of mid-2024 on archived web pages only and scoring its predictions against what actually happened; and through an **open dataset of SaaS and AI pricing history** (2020 to today) built with the same engine, published with written findings.


---

## 1. Why this project (for getting hired)

Most AI engineer portfolios contain a chatbot or a research bot that writes an essay. Nobody can tell whether they work, whether they beat just asking ChatGPT, or whether their "insights" would have been right.

Cognit has three headline results, in this order. They lead the README, the resume and the interview story.

**Headline 1: Cognit vs. Deep Research** (same eval set, same prompt wording)

| System | Competitor recall (broad markets) | Competitor recall (niche ideas) | Pricing accuracy | Cost per report | Time per report |
|---|---|---|---|---|---|
| Single LLM prompt (no tools) | X% | X% | X% | $X | X s |
| ChatGPT Deep Research (run by hand) | X% | X% | X% | subscription, see 7.5 | X min |
| Perplexity Deep Research (run by hand) | X% | X% | X% | subscription, see 7.5 | X min |
| **Cognit** | **X% ± spread** | **X% ± spread** | **X%** | **$X** | **X min** |

**Headline 2: the backtest.** Run Cognit as of **2024-07-01** using only web pages archived before that date. It makes dated, checkable predictions with probabilities ("Company C will be acquired or shut down within 24 months: 30%"). Score them against what actually happened.

| Predictor (same questions) | Brier score (lower is better) | Skill vs. base rate | Resolved predictions |
|---|---|---|---|
| Base rate for each prediction type | X | 0 (by definition) | N |
| Single LLM prompt, same evidence | X | X | N |
| **Cognit** | **X [95% CI]** | **X [95% CI]** | **N** |
| Leakage control: Cognit's model, no evidence | X | X | N |
| Leakage control: Cognit, company names masked | X | X | N |

The question this answers is **whether Cognit beats the base rate**, and how much of any win could be the model remembering the future.

**Headline 3: an open SaaS pricing-history dataset.** The same engine reads archived pricing pages for 300+ SaaS and AI tools, month by month, into one normalized table. It's published on Hugging Face and GitHub with a datasheet, measured accuracy, and 3–5 written findings (e.g. "how many AI tools moved from per-seat to usage pricing, and when").

### One engine, three results

These are not three projects. One engine powers all of them:

```
            Wayback-aware Read  +  pricing page finder  +  Extract  +  pricing history
                 (as_of date)         (agent)            (+ grounding check)  (two-snapshot rule)
                      │
        ┌─────────────┼───────────────────────────┐
        ▼             ▼                           ▼
   LIVE MODE      BACKFILL                    BACKTEST
   as_of = now    as_of = every month,        as_of = 2024-07-01,
   (the product,  fixed company list          whole pipeline, then predictions
   Headline 1)    → the dataset (Headline 3)  → scored against history (Headline 2)
                          │                          ▲
                          └── answer key for pricing predictions,
                              and pre-2024 base rates ─┘
```

The dataset is the answer key for the backtest's pricing predictions ("will this company cut its price?"), and its pre-`as_of` part gives the backtest honest base rates.

Cognit is different in five ways:

1. **It is measured against baselines**: recall, pricing accuracy, cost and time vs. Deep Research. If Cognit loses on some row, the README says so.
2. **It is measured against history**: predictions with probabilities, scored with a Brier score against a base rate, with leakage controls for what the model may remember.
3. **It produces a public artifact**: a versioned dataset with a datasheet and measured accuracy, not only a demo.
4. **Two parts are real agents, and their behaviour is evaluated.** The discovery loop decides when it has searched enough. The pricing page finder picks its next tool based on what it has seen. Both have trajectory evals.
5. **It says how sure it is.** Gap claims are phrased as "no competitor found in N searches across sources S", with confidence and a list of what was not searched. Status comes with evidence. A death reason is shown only when a primary source states it.

It shows off the skills AI engineer and forward deployed engineer roles ask for:

| Skill | Where it shows up in Cognit |
|---|---|
| **Evals** | Baselines, recall with leakage blocking, extraction accuracy on live *and* archived pages, Brier score and calibration, leakage controls, a pass/fail LLM judge checked against two human labelers |
| **Agentic design** | A discovery loop with a stopping rule, a tool-using pricing page finder, each with trajectory evals |
| **System design** | One graph that runs live or "as of" any past date, with a guard that fails loudly on future data |
| **Data engineering** | A resumable backfill of tens of thousands of archived pages, change detection, quality flags, a versioned public release |
| **LangGraph** | Loops with conditional edges, subgraphs, parallel fan-out, a human-in-the-loop pause, checkpointing |
| **LangSmith** | Tracing every run, datasets, experiments, comparing versions, online evaluators |
| **Production LLM work** | Shared rate limiter, concurrency cap, retry with jitter, LLM call cache, Batch API for bulk jobs, budget guard, model choice by experiment |
| **Product thinking** | A clear "why not Deep Research" answer, honest limits stated in the product, a dataset other people can use |

---

## 2. Who uses it (example story)

**Priya is a PM** who wants to pitch "AI meeting notes for small law firms" to her company.

1. She types "AI meeting notes for small law firms" and starts a run.
2. The discovery loop runs 6 rounds and 34 searches, then **stops because the last two rounds found no new competitors**. It shows her that stop reason and a small chart of "new competitors found per round".
3. It finds 14 competitors:
   - 10 alive (high confidence: active changelog, recent blog posts, working pricing page)
   - 1 alive, low confidence (site works but nothing new in 14 months)
   - 2 dead: one has a shutdown post (quoted and linked), the other shows "reason unknown"
   - 1 acquired (its domain now redirects to the buyer, and there is a news article about it)
4. She reviews the list, removes 2 that aren't relevant, and adds 1 she knows about. She also approves the **feature checklist** the agent proposed for this market (7 features such as "legal-specific templates", "client-matter tagging", "data stays in region"), editing one item.
5. Cognit builds a **pricing table**: 12 have public pricing, 1 says "contact sales". Every tier is normalized to "monthly price for a 5-person team" and checked against the checklist. One company's annual price is marked unknown because the page only showed the monthly price. Where a competitor is in the public dataset, its **price history** is shown too ("raised Pro from $15 to $20 in March 2025").
6. Verdict, with every claim linked to its source:
   *"Public prices cluster at $20–30 per seat per month for a 5-person team. No competitor was found offering a flat price under $50/month for firms under 10 people, in 34 searches across web search, Product Hunt and the YC directory, plus 3 searches aimed at this gap. Not searched: app stores, legal-tech directories, non-English sites. Confidence: medium. This may be an open spot, or a sign that very small firms don't pay for this."*
   Next to it, one line from the backtest: *"In the backtest, gap claims like this were filled by a launched product within 24 months X% of the time."* That line is what makes the verdict worth trusting, or tells her not to.
7. A week later she clicks **Check now** (Watch). Cognit re-reads the pricing pages and shows: *"Competitor X removed its free tier (unconfirmed: seen once; will confirm on the next check)."*

### Who comes back, and why

Checking an idea is a one-time job. Priya runs it once, maybe twice. Watch is the only reason a product user returns: a founder or PM who already has competitors and wants to know when their pricing changes. With the scheduler on hold, Watch runs when you click **Check now**, and the README says so.

The **dataset** has its own users, who never run Cognit: founders deciding what to charge, analysts and journalists writing about SaaS and AI pricing, and researchers. It is also the part most likely to be shared and linked to.

### Tools that already do this

| Tool | What it does |
|---|---|
| **Crayon, Klue, Kompyte** | Competitive intelligence platforms for product marketing and sales teams: track competitor sites and news, build battlecards. Sold to companies, priced for teams |
| **Visualping** (and other page-change monitors) | Tell you that a web page changed. They don't know that a price went from $16 to $19 or that a tier disappeared |
| **ChatGPT / Perplexity / Gemini Deep Research** | One-off cited research reports. No stored history, and no published accuracy on this task |
| **Pricing newsletters and blog analyses** | Hand-picked examples of pricing changes, not a structured, cited, versioned dataset |

**What Cognit does differently:** it publishes its measured accuracy (with Deep Research next to it), shows whether its kind of analysis would have been right in the past, stores pricing as structured tiers with history, and cites every claim. It is a portfolio project, not a rival to Klue. The point is to show how an agent like this is built, measured and checked against reality.

---

## 3. The four stages, two modes, and two features built on them

```
idea ─► 1. VALIDATE ─────► ⏸ you review the list ─► 2. PROFILE ─► 3. PRICE ─► report + verdict
        (discovery loop)     and the feature checklist   (fan-out)    (page finder        │
                                                                       agent, fan-out)    │
                                                               save to knowledge base ◄───┘
                                                                          │
                                                     "Check now" ─► 4. WATCH ─► changes + pricing history

Every stage takes an as_of date: "now" (live mode) or a past date (time-travel mode).

Built on the same engine:   PRICING DATASET  (Price + Watch, run over history for a fixed company list)
                            BACKTEST         (the whole pipeline as of 2024-07-01, plus predictions)

Extras, only if time remains: full web UI and sign-in, market map, death reasons, Watch digest,
dataset browser page, scheduler (on hold)
```

**What's core, what's a feature, what's an extra:**

| Group | Contents | Rule |
|---|---|---|
| **Core** | Validate, Profile, Price, the report, the evals, the Deep Research baselines, time-travel plumbing | Every part has a metric and an answer key (section 7) |
| **Feature: pricing dataset** | Backfill of pricing history, quality flags, public release, findings | Measured: extraction accuracy on archived pages, coverage, change-detection precision |
| **Feature: backtest** | Time-travel runs, predictions, resolution, scoring, leakage controls | Measured: Brier score vs. base rate, calibration, leakage controls |
| **Extras** | Everything else | Built only if time remains. Parts of them can't be measured, and each says which |

### Stage 1: VALIDATE ("Has this been built?")  · core

**Input:** a one-line idea (and an `as_of` date, "now" by default).
**Output:** a list of competitors, each with a status (`alive`, `dead`, `acquired`, `rebranded` or `unknown`), a confidence level, and the evidence for that status.

#### 1a. The discovery loop (an agent, not a fixed list of searches)

The agent keeps searching until new searches stop turning up new competitors.

Each **round**:
1. **Plan queries.** The agent sees the idea, every query it has already run, the competitors found so far (names and one-liners only) and which angles have been tried. It writes 3–5 new queries, picking from angles such as:
   - other words for the same thing ("AI scribe", "call summaries", "meeting transcription")
   - the vertical ("legal", "law firm", "attorney")
   - the buyer ("solo practitioner", "small firm")
   - "alternatives to <a competitor already found>"
   - dead and acquired companies ("shut down", "acquired by", "sunset")
2. **Search.** Run the queries through the Search subgraph. In live mode that means web search (Tavily), Product Hunt and the Y Combinator directory (through site-restricted searches), and "alternatives to X" pages. In time-travel mode it means the frozen corpus (5.4). All results are cached.
3. **Pull out candidates.** A small model reads the result titles and snippets and lists company or product names with their domains.
4. **Resolve.** Match each candidate to companies already found (see 1b). Only truly new ones count.
5. **Relevance check.** A small model drops results that aren't competitors (blog posts, listicles, unrelated tools). The relevance check runs every round, so junk can't keep the loop going.
6. **Count new finds** for this round and decide what to do next.

**Stopping rule.** The loop stops at the first of these, and saves the reason:

| Stop reason | Rule (starting values, tuned by eval) |
|---|---|
| `saturated` | The last 2 rounds together found ≤ 1 new relevant competitor |
| `no_new_queries` | The agent can only suggest queries that are near-duplicates of ones already run |
| `max_searches` | 40 searches used (hard cap) |
| `max_cost` | `cost_so_far` passed the per-run limit (hard cap) |
| `max_rounds` | 8 rounds (hard cap) |

`saturated` and `no_new_queries` mean "I think I've found them". The three hard caps mean "I was cut off". The report and the gap confidence both use this difference. The run also saves a **discovery curve** (total competitors found after each search) for the README.

#### 1b. Entity resolution (merging duplicates)

| Case | Rule |
|---|---|
| Same company, different names | Merge by domain first, then by name similarity |
| **Rebrand** (old domain redirects to the new one) | Follow redirects. Same final domain means the same competitor. Keep the old name in `former_names` and the old domain in `former_domains` |
| **One company, several products** | The thing that competes is the **product**. Each product is its own competitor entry, and both point to one `parent_company` |
| **Subsidiary or acquisition** | Keep the product as its own entry with `parent_company` set to the owner. Status becomes `acquired` only if the product itself stopped being sold separately |

Each competitor has `kind: product | company`, so a small company with one product is simply both.

#### 1c. Status from several signals

A website that answers is not proof of a live company: domains get bought by squatters and return a page, acquired companies redirect, and companies rebrand. So status is built from several signals:

| Signal | What it tells you |
|---|---|
| **Redirect target** | Redirects to another company's domain: acquired or rebranded. To a parking service: likely dead |
| **Parked-domain check** | "This domain is for sale" text, known parking hosts, a near-empty page |
| **Wayback history** | When the real site's content stopped (the last snapshot that still looks like the product) |
| **Shutdown or acquisition news** | A shutdown post, an acquisition press release, credible news |
| **Recent activity** | Latest dates on the blog, changelog or careers page |

Rules (not a model's guess) combine the signals into a status and a confidence (`high`, `medium`, `low`). A small model is used only to read news articles and pages for dates and announcements. Every status shows its evidence, with links. When signals disagree, the status is `unknown`. In time-travel mode, every signal is read as it looked on `as_of`.

### ⏸ Human review (the pause)

Before the expensive part, Cognit **stops and shows you two things**. This is a LangGraph *interrupt*.

1. **The competitor list.** Approve it, remove companies, or add some.
2. **The feature checklist for this market.** The agent proposes 5–10 features that matter in this market, taken from the competitors' own pages. You edit and approve them. The checklist is fixed for the rest of the run.

Your removals are a useful signal of agent mistakes, but **not** the main precision data: precision comes from independent hand labels (section 7).

**In the backtest the pause is skipped.** You know what happened after `as_of`, so any edit you made would leak the future into the run. Backtest runs are fully automatic.

### Stage 2: PROFILE ("Who are they?")  · core

**Input:** the approved competitor list and the feature checklist.
**Output:** a short, sourced profile for each competitor.

1. **Fan out**: one worker per competitor, with a global cap on how many run at once (see 5.6).
2. **Reuse first.** Competitors live in a shared knowledge base. If a live profile is less than 30 days old, it is reused instead of rebuilt.
3. Each worker reads the homepage and about page (and recent news if needed) and fills in:
   - what it does (one sentence)
   - **target customer size** (individual / small business / mid-market / enterprise), with the quote that supports it
   - product or company, and parent company
   - founding year, if the site or a source states it
   - each **checklist feature**: yes / no / unknown, with the quote and link
4. Every field holds its value, its source URL, the date of that source, and a short quote. A field without a source stays empty.

Only fields that can be checked against hand labels are kept. Funding and team size were dropped because they are hard to label and not needed for the verdict or the backtest.

### Stage 3: PRICE ("What does everyone charge?")  · core

**Input:** the approved competitors.
**Output:** one pricing table, a checklist comparison, a pricing suggestion, and the report with the verdict.

#### 3a. The pricing page finder (an agent with tools)

The pricing page may be at `/pricing`, `/plans`, a subdomain, behind a link that says "Get started", only on an old snapshot, or not public at all. A small agent handles it, picking its next tool based on what it has seen:

| Tool | What it does |
|---|---|
| `guess_urls` | Try common paths: `/pricing`, `/plans`, `/pricing-plans`, `/price` |
| `homepage_links` | Read the homepage and list links whose text mentions price, plans or buying |
| `site_search` | Search "pricing" restricted to the competitor's domain (in time-travel mode: list archived URLs on the domain whose path mentions pricing or plans) |
| `read_page` | Fetch a candidate page through the reader chain (3b) and report what it looks like: has prices, has a monthly/annual toggle, says "contact sales", asks for a login, or is empty |
| `wayback_snapshot` | Get an archived copy of a candidate URL (used when the live page is empty or blocked; marked stale, with its date) |
| `give_up` | Stop with a reason: `contact_sales`, `not_public`, `login_required` or `not_found` |

The agent sees the result of each call (status code, final URL, what kind of page it is, links found) and decides the next step. Hard cap: 6 tool calls per competitor. The trajectory is saved for the trajectory eval. The **same agent, in time-travel mode, finds where a company's pricing page lived in past years** for the dataset backfill, because pricing pages move.

#### 3b. Reading pages: the reader chain

In live mode:
1. **Jina Reader** (default, cheapest).
2. **Firecrawl** if Jina returns empty text, very short text, or a page that looks like a pricing page but has no prices (common with JavaScript-heavy pages).
3. **Wayback snapshot** if both fail. The data is marked stale with the snapshot date.

In time-travel mode, every read goes to **the closest Wayback snapshot at or before `as_of`** (5.4).

The raw HTML is kept too (for 3c). Every page records which reader produced it and its **capture time** (live fetch time or snapshot timestamp). Live pages are fetched from **one fixed region** (the backend's region, in the US), saved with the page.

#### 3c. Turning a pricing page into structured tiers

Each pricing page becomes **structured tiers**:
- tier name, monthly price, annual price (shown per month)
- **currency** and the **region the page was fetched from** (archived pages: "archive crawler", usually US)
- price unit (per seat / per user / flat / usage-based / credits)
- limits (seats, minutes, storage, …)
- free tier? free trial? "contact sales"?
- each checklist feature: included / not included / unknown

**Grounding check (automatic):** every extracted price must appear, as a number, in the page text or raw HTML. A price that can't be found in the page is rejected as a likely invention. This is cheap, catches the worst extraction errors, and matters most for the public dataset.

Messy cases, handled on purpose:

| Case | How it's handled |
|---|---|
| **Monthly/annual toggle**, where the static page only shows one price | Detect toggle words ("Monthly / Yearly", "billed annually", "save 20%"). Look for both price sets in the raw HTML and embedded data. If the other price can't be found, it is `unknown`, not guessed. If the page states an exact discount, the other price may be computed and is marked `derived` |
| **Prices that change by visitor location** | Always fetch live pages from the fixed region. Save currency and region on every tier. Only compare prices with the same currency. No currency conversion |
| **"Contact sales"** | Tier kept with price `null` and `contact_sales: true` |
| **Credits or usage pricing** | Unit and rate stored; normalization uses a stated assumption, shown next to the number |
| **Price inside an image** | Marked `unknown` (no OCR) |
| **Archived page captured empty** (JavaScript-rendered) | Marked `missing`, never guessed |

#### 3d. Normalize and compare

1. **Normalize** every tier to "monthly price for a 5-person team", for monthly and (when known) annual billing.
2. **Compare on the checklist.** One table: each tier, its normalized price, and a yes/no/unknown mark for each checklist feature. "Cheapest tier that has features A, B and C" becomes a simple lookup.
3. There is no "price vs. number of features" chart. Counting listed features measures marketing copy, not value.

#### 3e. Report, verdict and predictions

The report brings the pricing table and profiles together into a verdict. Gap claims are the riskiest output, because "nobody serves X" only means "search didn't find anyone". So every gap claim has to:

1. **Be phrased as a search result, not a fact:** "No competitor found offering X in N searches across sources S (searched on <date>)."
2. **State what was searched and what was not.**
3. **Carry a confidence level**, set by rules:
   - **high**: discovery stopped as `saturated`, *and* 3 targeted searches aimed at this exact gap found nothing
   - **medium**: one of the two holds
   - **low**: discovery was cut off by a hard cap, or the gap rests on a single field from a single source
4. **Name the other explanations**, including **no market at all** (people in that spot don't pay for this).

The **targeted gap check** is a small extra agent step: for each gap claim, the agent writes up to 3 searches meant to *disprove* it. If it finds a competitor, the claim is dropped or rewritten.

**Predictions.** In time-travel mode, the report also answers a fixed set of **prediction questions** (defined in 3g) with probabilities. Each answer is structured data, not prose. In live mode, the same questions can be shown as an experimental section, labeled with the backtest's calibration result.

### Stage 4: WATCH ("Tell me when something changes")  · core engine, extra UI

**Input:** competitors linked to a project with Watch turned on.
**Output:** confirmed pricing changes and pricing history.

**What starts it:** a **"Check now"** button or a script. **The scheduler is on hold**, so nothing runs on its own.

How it works:
1. List every competitor linked to at least one watched project. **Each page is fetched once**, no matter how many projects use that competitor.
2. Fetch each competitor's pricing page (and, in the extra, its changelog, blog and careers page).
3. Compare the page's **pricing fingerprint** with the last one (see 3f). Same fingerprint: record the check and stop.
4. Changed: extract the tiers again and compare them **as data** with the last confirmed tiers. A new currency is not a price change.
5. **Two observations before flagging.** A change is first saved as `pending`. It becomes `confirmed` when a later check, at least 12 hours after the first, shows the same change. This stops A/B price tests from looking like real changes. Until then the app shows it as "unconfirmed".
6. Store the new tiers in the pricing history.

**Watch is the dataset backfill run forward in time**: the same fingerprint rule, the same two-observation rule, the same history. The digest, the significance filter for non-pricing pages and the "why it matters" lines are extras.

### 3f. Feature: the open SaaS pricing-history dataset

**Idea:** point Price and Watch at a fixed list of SaaS and AI tools, backfill their pricing history from the Wayback Machine, normalize it, publish it as a versioned open dataset, and write up what it shows.

#### Company list

- **Size:** a **50-company pilot** first, then **300 companies** for v1.0. 500 is a stretch goal, only if coverage and accuracy hold up at 300.
- **Categories:** about 10 (e.g. note-taking and meetings, writing assistants, AI image and video, developer tools, project management, CRM, email marketing, customer support, analytics, design tools).
- **Mix:** AI-native tools (founded 2022 or later) and older SaaS in the same categories, so the findings can compare them.
- **Chosen by a written rule before looking at any pricing data** (e.g. "every tool in category directory X as archived on 2023-01-01, plus the top N by a public list"), to avoid picking companies because their pricing story is interesting.
- **Survivorship:** include companies that have since shut down or been acquired (the status eval and the backtest both find these). A list made only of today's survivors would bias every finding.
- Stored as a **versioned file in the repo** (`dataset/companies.yaml`): name, domain, category, AI-native or not, cohort (`core_list` or `backtest`), and the date added. Companies added only to resolve backtest questions are tagged `backtest` and left out of the findings, so they don't change the sample.

#### The backfill pipeline

For each company:
1. **Find where the pricing page lived over time.** Pricing pages move (`/pricing` → `/plans` → a new domain after a rebrand). List every archived URL on the domain whose path mentions pricing or plans, and run the pricing page finder in time-travel mode at the start of each year. The result is a URL timeline per company.
2. **Pick one snapshot per month** from January 2020 (or the company's first pricing snapshot) to today: the capture closest to the middle of the month, from whichever URL was the pricing page then. No capture that month: `missing`. (The pilot uses quarterly snapshots to go faster.)
3. **Fetch the raw archived page** (the original capture, without the Wayback toolbar or later-captured pieces), politely and resumably (section 15).
4. **Fingerprint rule.** Archived HTML changes all the time for reasons that don't matter (tracking scripts, testimonials, footers), so a hash of the whole page would always differ. Instead, hash a **pricing fingerprint**: the tier headings and every price-like number in the cleaned text. Only run the LLM extraction when the fingerprint changes. This is the hash rule from Watch, made robust for archived pages.
5. **Extract** with the existing Extract subgraph, then the grounding check, then normalize.
6. **Store** a `pricing_observations` row for every month (with its snapshot timestamp and a link to the tier set it showed) and `pricing_tiers` rows only when the tiers changed. `source` = `wayback`.
7. **Empty captures** (JavaScript-rendered pages archived without prices) are marked `missing`, never guessed.
8. **Live refresh:** a script runs the same steps on today's live pages with `source` = `live`, so the dataset can be extended without a scheduler.

#### Data quality

- **Every row cites its source:** the exact Wayback URL with its timestamp (or the live URL and fetch time).
- **Quality flag per row:**

  | Flag | Meaning |
  |---|---|
  | `high` | Static text, every price passed the grounding check, no toggle ambiguity, and the same tiers were seen in at least two consecutive snapshots |
  | `medium` | One of those conditions is missing (e.g. seen in one snapshot only, or the annual price is `derived`) |
  | `low` | Partial page, conflicting prices, or extraction needed the Firecrawl render of an archived page |
  | `missing` | No usable capture that month |

- **Changes need two consecutive snapshots to agree** (the A/B-test rule). A one-month blip is stored as `unconfirmed` and not counted as a change in the findings.
- **Accuracy is measured on archived snapshots**, not only live pages: ~100 hand-labeled historical snapshots, spread across years and categories (7.8).
- **Coverage is reported:** the share of company-months with usable data, by year and by category.

#### Public schema and release

One row per company, per month, per tier:

| Column | Example |
|---|---|
| `company`, `domain`, `category`, `ai_native` | "Otter.ai", otter.ai, "meetings", true |
| `month` | 2024-03 |
| `tier` | "Pro" |
| `price`, `currency`, `billing_period` | 16.99, USD, monthly |
| `price_annual_per_month` | 8.33 (or empty) |
| `unit` | per_seat / per_user / flat / usage / credits |
| `limits` | {"minutes": 1200} |
| `free_tier`, `contact_sales` | true, false |
| `normalized_5_seat_monthly` | 84.95 |
| `source_url`, `captured_at` | the Wayback URL, 2024-03-14 |
| `source` | wayback / live |
| `quality` | high / medium / low / missing |

**Release:**
- Formats: **CSV and Parquet**.
- Where: a **GitHub release** and a **Hugging Face Datasets** repo.
- Versions: `v0.1` (pilot), `v1.0` (300 companies), with a **changelog** listing what was added or corrected.
- A **datasheet** (README): how companies were chosen, how pages were collected and read, the measured accuracy and coverage, known gaps (thin coverage for small startups, JavaScript-only pages, prices inside images, US-only view of location-based prices), the survivorship rule, and the license.
- **License:** recommended CC BY 4.0 for the data (decision in section 14).

**Legal and ethical rules:**
- Only publicly visible pricing facts. No page text is copied beyond the extracted facts.
- Live fetches respect robots.txt. Archive access follows the Internet Archive's terms and rate limits.
- Every row cites its source.
- A **corrections and removal process**: anyone can open a GitHub issue to report an error or ask for a company to be removed; corrections go in the changelog.
- This is not legal advice; check the Internet Archive's terms for bulk access before the full backfill.

#### Findings write-up

Plan 3–5 questions before looking at the results. Candidates:
1. How many AI tools moved from per-seat pricing to usage or credit pricing, and when? AI-native vs. older SaaS.
2. How did entry prices change per category, quarter by quarter?
3. How often were free tiers removed (per company per year)?
4. How often did "contact sales" replace public prices?
5. Do AI-native tools change prices more often than older SaaS?

Each finding states its sample size, coverage, which quality flags it used (`high` and `medium` only by default), and its limits (survivorship, US view, missing months). The findings become a blog post and the README's second section after the Deep Research table.

#### Optional: dataset browser page

A public page in the Next.js app to search a company and see its price history chart. **An extra.** Hugging Face's dataset viewer covers the basics for free.

### 3g. Feature: the historical backtest ("time-travel mode")

**Idea:** run Cognit as of a past date using only web content that existed then. It produces its competitor list, pricing table, gap claims and predictions. Then score them against what actually happened between that date and today.

#### Choosing the date

- **`as_of` = 2024-07-01** (recommended; decision in section 14).
- Why: the backtest should use models whose training cutoff is **at or before `as_of`**, so they can't simply remember the outcome. GPT-OSS 120B's stated cutoff is June 2024; the Llama 3.x models' is December 2023. Both are before 2024-07-01. (Check each model card; section 5.7.)
- A 24-month window then closes on 2026-07-01, so every prediction can be resolved today, with a few months for news to appear.
- Wayback coverage in mid-2024 is good, which helps.

#### What runs in time-travel mode

The **same graph** as live mode, with `as_of` set (5.4):
- Validate searches the frozen corpus and reads archived pages.
- Status signals are read as of `as_of`.
- Profile and Price read the closest snapshot at or before `as_of`.
- Pricing **history before `as_of`** comes from the dataset, cut off at `as_of`.
- No human pause.
- Prompts and models are frozen before the held-out markets are run (see "development and held-out markets" below).

#### Predictions in a checkable form

Predictions are not written freely by the agent. A **fixed set of question templates** is filled in from the knowledge base built at `as_of`, so **every predictor answers exactly the same questions**: Cognit, the base rate, the single-prompt baseline and the leakage controls. Otherwise Cognit could pick easy predictions, and the Brier scores wouldn't be comparable.

| Type | Template | Asked for | Resolved from |
|---|---|---|---|
| `company_exit` | "C will shut down or be acquired within 24 months" | Every competitor alive at `as_of` | Status signals after `as_of`, shutdown and acquisition news |
| `price_cut` | "C's cheapest paid tier (normalized) will fall by 10% or more within 24 months" | Every competitor with public pricing at `as_of` | **The pricing dataset** |
| `pricing_model_shift` | "C will move to, or add, usage or credit pricing within 24 months" | Every competitor priced per seat or flat at `as_of` | **The pricing dataset** |
| `free_tier_removed` | "C will remove its free tier within 24 months" | Every competitor with a free tier at `as_of` | **The pricing dataset** |
| `new_entrant` | "At least 3 new products targeting this market will launch within 24 months" | Every market | Product Hunt launches, YC batches, news, dated after `as_of` |
| `gap_filled` | "Gap G will be filled by a launched or funded product within 24 months" | Every gap claim in the report | Launches and pricing pages after `as_of` |

Each prediction stores:
- type, subject, the **probability**
- the **resolution criteria, written before resolving** (e.g. "counts as filled if a product publicly lists a flat price under $30/month for teams under 10 on its pricing page")
- the resolution window (`as_of` → `as_of` + 24 months)
- the **evidence cited**, all dated before `as_of`

**Pre-registration:** after all backtest runs finish, the predictions are exported to a file and hashed, and you commit it, **before any resolution starts**. That proves the predictions weren't edited after seeing outcomes.

**Gap claims get a second check:** was the gap real at `as_of`? If a product serving the gap was launched *before* `as_of` (found during resolution), the claim was a false gap at the time. That is the historical **false-gap rate**.

#### Resolution (the answer key comes from history)

Each prediction is resolved as **true**, **false** or **unresolvable**, using sources dated after `as_of`: live search, Wayback captures after `as_of`, launch dates, shutdown and acquisition news, and the pricing dataset.

1. **LLM-assisted first pass:** for each question, a script searches for evidence and proposes an answer with dated links.
2. **You check every item** in a simple labeling sheet (question, criteria, window, suggested answer, evidence links, your answer, notes).
3. **The second labeler** (the same person as in 7.7) checks a random sample of about 30 items plus every `unresolvable` one, without seeing your answers. Agreement (Cohen's kappa) is reported.
4. **Pricing questions** are resolved from the dataset automatically, then spot-checked by hand (about 20), since dataset errors would pass straight into the scores.
5. `unresolvable` items are left out of the Brier score, but their count is reported.

#### Development and held-out markets

You know what happened after 2024, so tuning prompts while looking at backtest results would leak your own knowledge into the system. So:
- **3 development markets**: build and debug the backtest here.
- **5–9 held-out markets**: prompts and models are frozen before they are run, and they are run once. Only these count in the headline.

#### Metrics and baselines

Defined in 7.9: Brier score, skill vs. base rate, a calibration chart, accuracy by prediction type, confidence intervals, and the leakage controls in 7.10.

---

### Extras (only if time remains)

#### Extra A: the market map (2×2 chart)

The map must be repeatable: **the same data gives the same map.** Default axes come from structured, sourced fields:
- **x-axis:** normalized entry price (cheapest paid tier for a 5-person team, per month)
- **y-axis:** target customer size from the profile

Competitors with no public price sit in a separate "no public price" strip. Dead companies are shown faded. The agent may suggest an alternative axis with its reasoning, clearly labeled "suggested by the model", never the default.

**What can't be evaluated** (stated in the README): whether a suggested axis is insightful, whether clusters are meaningful, what an empty quadrant means. The fields behind the default axes *are* evaluated.

#### Extra B: why dead companies died

- A reason is shown **only when a primary source states it** (the founders' post-mortem, a shutdown post, credible news), as a **quote with a link**.
- Otherwise: **"reason unknown"**. No verdicts like "failed at distribution, not demand".
- Measured by: whether the quote appears in the source (automatic), and the share marked "unknown".

#### Extra C: the full web UI, sign-in and public deploy

The pages in section 9, invite-code sign-in, a per-user run limit, and deploying to Render and Vercel. Until then the interface is scripts, the API and the README. The dataset and the write-ups are the public artifacts.

#### Extra D: Watch digest

The significance filter for changelog, blog and careers pages, "why it matters" lines, and a digest per project.

#### Extra E: dataset browser page (see 3f)

#### On hold: scheduler

Weekly Watch runs and the daily confirm job (e.g. GitHub Actions calling a protected endpoint). On hold until you say otherwise. The design keeps Watch triggerable by one endpoint, so adding a schedule later is small.

---

## 4. The shared knowledge base (the glue)

This is the design decision that makes Cognit **one product rather than separate tools**. Every competitor is stored **once, globally**, and projects, the dataset and the backtest all link to it:

- **Validate** creates competitors (or finds existing ones) and links them to the project.
- **Profile** fills in their profiles, reused across projects while fresh.
- **Price** and **Watch** add pricing observations, stored per competitor, live or archived.
- **The dataset** is a fixed list of competitors whose pricing history is filled from the archive.
- **The backtest** reads the same history, cut off at `as_of`.

Every stored fact carries the **time it describes** (`captured_at`) as well as when it was stored. That's what lets the same data serve live mode and time-travel mode.

### Collections

**`projects`**: one per idea you research
| field | example |
|---|---|
| id | `proj_01` |
| idea | "AI meeting notes for small law firms" |
| feature_checklist | ["legal-specific templates", "client-matter tagging", …] |
| watch_enabled | true |
| created_at | 2026-12-01 |

**`competitors`**: one per product, shared by everything
| field | example |
|---|---|
| id | `comp_17` |
| name | "Otter.ai" |
| kind | product / company |
| parent_company | "Otter.ai, Inc." |
| domain | otter.ai |
| former_names, former_domains | [], [] |
| status, status_confidence | alive, high |
| status_evidence | [{signal: "changelog", date: "2026-11-20", url: …}] |
| one_liner, target_customer, founded_year | each {value, source_url, captured_at, quote} |
| dataset | {in_dataset: true, category: "meetings", ai_native: true, cohort: "core_list"} |
| pricing_url_timeline | [{url: "otter.ai/pricing", from: 2020-01, to: null}] |
| death_reason | only in Extra B: {quote, source_url} or "unknown" |

**`project_competitors`**: the link between a project and a competitor
| field | example |
|---|---|
| project_id, competitor_id | `proj_01`, `comp_17` |
| relevance | 0.82, plus a one-line reason |
| segment | "general meeting tools" |
| checklist | {"legal-specific templates": {value: "no", source_url, quote}, …} |
| added_by, review | agent / user, approved / removed / added |

**`pricing_observations`**: one per pricing-page reading (live check, Watch check, or archived month)
| field | example |
|---|---|
| competitor_id | `comp_17` |
| url | otter.ai/pricing |
| captured_at | 2024-03-14 (snapshot time or live fetch time) |
| source | wayback / live |
| fingerprint | (pricing fingerprint, 3f) |
| tier_set_id | `ts_0091` (the tiers this page showed), or null if missing |
| quality | high / medium / low / missing |
| fetch_region, reader | us-west or "archive", jina / firecrawl / wayback-raw |

**`pricing_tiers`**: one row per tier per **tier set**. A new tier set is written only when the fingerprint changed and the tiers really differ.
| field | example |
|---|---|
| tier_set_id | `ts_0091` |
| competitor_id | `comp_17` |
| tier_name | "Pro" |
| price_monthly, price_annual_monthly | 16.99, 8.33 |
| annual_price_status | found / derived / unknown |
| currency | USD |
| unit | per seat |
| limits | {"minutes": 1200} |
| free_tier, contact_sales | false, false |
| grounded | true (every price found in the page) |

**`snapshots`**: any page fetch record (pricing, changelog, blog, careers, corpus pages)
| field | example |
|---|---|
| competitor_id | `comp_17` (or null for corpus pages) |
| page_type | pricing / changelog / blog / careers / corpus |
| url | otter.ai/pricing |
| captured_at, source | 2024-03-14, wayback |
| content_hash | (for "did it change?" checks) |
| text_ref | id of the stored page text, **only when the content changed** |

**`changes`**: confirmed and pending pricing changes, per competitor
| field | example |
|---|---|
| competitor_id | `comp_17` |
| type | price_change / free_tier_removed / new_tier / unit_change / … |
| summary | "Pro went from $16.99 to $19.99/seat" |
| state | pending / confirmed / unconfirmed_blip |
| first_seen_at, confirmed_at | 2025-03-14, 2025-04-15 |
| source | live / wayback |

**`predictions`**: one per backtest question. **Never edited after pre-registration.**
| field | example |
|---|---|
| id | `pred_0412` |
| run_id, market, as_of | `run_88`, "AI writing assistants", 2024-07-01 |
| type, subject | company_exit, `comp_33` |
| predictor | cognit / base_rate / single_prompt / no_evidence / masked |
| probability | 0.30 |
| criteria | "Counts as true if the product stops being sold or is acquired …" |
| window_end | 2026-07-01 |
| evidence | [{url (Wayback), captured_at, quote}] |
| registered_hash | hash of the frozen predictions file |

**`resolutions`**: one per question (shared by all predictors of that question)
| field | example |
|---|---|
| question_id | `q_0412` |
| outcome | true / false / unresolvable |
| evidence | [{url, date, quote}] |
| llm_suggestion, labeler_1, labeler_2 | true, true, true |
| resolved_at | 2027-01-10 |

**Large data lives in its own collections**, and the graph state only holds their IDs (5.5):

| Collection | What it holds |
|---|---|
| `runs` | One per run: mode (`live` / `as_of`), the `as_of` date, stage, stop reason, counts, cost, time, guard violations, the IDs it produced |
| `search_results` | Every search query and its results (also the search cache) |
| `pages` | Cleaned page text, keyed by URL, capture time and content hash (also the page cache). Raw HTML stays on local disk |
| `wayback_index` | Cached archive listings (which captures exist for a URL, and when) |
| `corpus_pages` | Which archived pages make up each market's frozen corpus (5.4) |
| `llm_cache` | LLM outputs keyed on (model, prompt version, input hash) |
| `users`, `invites` | Only for Extra C (sign-in and run limits) |

The database is **MongoDB Atlas**, starting on the free 512 MB cluster. LangGraph's checkpoints are stored in MongoDB too.

### How much space it takes

| What | Estimate |
|---|---|
| **One live report** (15 competitors): search results, page text, LLM cache, profiles, tiers, ID-only checkpoints | ~2.5 MB (~1 MB if the competitors are already known) |
| **Live runs and evals** (~60 reports over the project) | ~150 MB |
| **Dataset at 300 companies** (monthly, 2020 → today): ~25k monthly observations (~8 MB), ~10k tier rows (~6 MB), page text only where the fingerprint changed (~4k pages, ~40 MB compressed), archive listings (~5 MB) | ~60 MB (~100 MB at 500 companies) |
| **Backtest** (10 markets): frozen corpus (~3.5k archived pages, ~50 MB compressed), runs, predictions, resolutions | ~70 MB |
| **Total in Atlas** | **~280–320 MB**: fits the free cluster |

Raw archived HTML (~1.5–2.5 GB for the full backfill) is **not** stored in Atlas. It is kept compressed on local disk (gitignored, backed up), so pages can be re-extracted without fetching from the archive again. If Atlas passes ~400 MB, move to the Flex tier.

With the old design (raw results and page text inside the state, saved at every step), one run would have been ~80 MB, and six runs would have filled the cluster.

**Retention rules:**
- Snapshots: save the hash on every fetch; save page text **only when the content changed**. Keep every changed version of pricing pages; for other pages keep only the latest text.
- Checkpoints: delete the step-by-step checkpoints of finished runs after 14 days. The `runs` row keeps the final IDs.
- Predictions and resolutions: kept forever (they are the backtest's record).
- Eval caches live on local disk and in test fixtures, not in Atlas.

---

## 5. Architecture (LangGraph)

### 5.1 The big picture

```
                     ┌──────────────────────────── MAIN GRAPH (live or as_of) ─────────────────────────────┐
 idea + as_of ─► [Discovery loop] ─► [Status] ─► [⏸ Review*] ─► [Profile] ─► [Price] ─► [Report + predictions**]
                      │    ▲                                     fan-out      fan-out
                      └────┘  loop until saturated or capped                 page finder agent → reader chain
                                                                              → extract → grounding → normalize
 * skipped in as_of mode    ** predictions only in as_of mode


                     ┌──────────────────── PRICING HISTORY GRAPH (Watch and backfill) ─────────────────────┐
 company + as_of ─► [Pricing URL for that date] ─► [Read capture] ─► [Fingerprint changed?] ─no─► record observation
                                                                          │ yes
                                                     [Extract → grounding → normalize] ─► [Pending or confirmed] ─► store

   Watch:    as_of = now, for watched competitors, "Check now" button
   Backfill: as_of = mid-month of every month, for the dataset company list, a resumable job


                     ┌──────────────────────────── BACKTEST (scripts around the main graph) ───────────────┐
 markets ─► [Coverage check] ─► [Build frozen corpus] ─► [Main graph, as_of = 2024-07-01] ─► [Fill question templates]
   ─► [All predictors answer the same questions] ─► [Freeze + hash] ─► [Resolution sheet] ─► [Scoring]
```

### 5.2 Subgraphs (reusable pieces)

| Subgraph | Job | Takes `as_of`? | Used by |
|---|---|---|---|
| **Search** | Runs queries, caches results, applies eval-time blocking (7.3). Live: Tavily and site searches. As of: the frozen corpus | **Yes** | Discovery, gap check, page finder, resolution |
| **Read** | Live: Jina → Firecrawl → Wayback. As of: closest capture at or before `as_of`. Caching, retries, "unavailable" instead of crashing | **Yes** | Profile, Price, Watch, backfill, status |
| **Extract** | Page text to validated structured data, plus the grounding check | No (it only sees text) | Profile, Price, Watch, backfill |
| **Cite** | Attaches a source URL, capture time and quote to every claim, and drops claims without one. In as_of mode, refuses any citation captured after `as_of` | **Yes** | Profile, Report, predictions |

**Design point for the README:** because Read, Search and Cite take `as_of` as a parameter, **the same graph runs in live mode and in historical mode**. Nothing in the nodes knows which mode it's in. That's what makes the backtest a test of the real system, not of a copy.

### 5.3 The two agent loops

| Loop | Decides | Tools / actions | Hard limits | Trajectory saved |
|---|---|---|---|---|
| **Discovery loop** | Which queries to try next, and when to stop | Search subgraph, candidate extraction, resolve, relevance check | 40 searches, 8 rounds, cost limit | Queries per round, new finds per round, stop reason |
| **Pricing page finder** | Which tool to call next, and when to give up | `guess_urls`, `homepage_links`, `site_search`, `read_page`, `wayback_snapshot`, `give_up` | 6 tool calls per competitor | Every tool call, what it returned, final page or give-up reason |

Both are small LangGraph loops (decide → act → observe → decide again) rather than a prebuilt agent, so every step shows up clearly in LangSmith. Both work in either mode, because their tools go through Search and Read.

### 5.4 Time-travel mode

One `as_of` date in the run config. In live mode it is "now". In time-travel mode **every source returns only content from before `as_of`**.

**Reading pages.** Read asks the archive for the closest capture **at or before** `as_of`. The archive's "closest" lookup can return a capture *after* the requested date, so Read checks the real capture time on the response and moves to an earlier capture if needed. It fetches the **original capture only**, never images, scripts or embedded data loaded separately, because the archive can serve those from other dates.

**Discovery: two options, and the pick.**

| Option | How it works | Problem |
|---|---|---|
| A. Live search, filtered | Search today's web, keep a result only if its URL has a capture before `as_of`, then read that capture | **Survivorship bias and leakage through ranking.** Today's search index ranks companies that later succeeded higher, and the pages of companies that died are often gone. The list of results already reflects what happened after `as_of` |
| B. **Frozen corpus** (picked) | Before the run, build a fixed set of archived pages per market, all captured before `as_of`, and search only that set | Lower coverage: only what was archived and reachable from the seeds |

**Pick: B, the frozen corpus.** It is the only option where nothing after `as_of` can shape the results. Option A is run once on the development markets as an ablation, to measure how much survivorship bias it adds. That number goes in the README.

**How the frozen corpus is built** (per market, before any backtest run):
1. **Seeds by rule, not by hindsight:** category and listing pages as archived before `as_of`, such as Product Hunt topic pages, YC directory pages for the industry, "alternatives to" and "best X tools" pages for the category term, and category pages from software directories. Seeds are chosen at the **category** level, never by naming companies you know succeeded.
2. **Expand one or two steps:** follow links from the seed captures to company homepages and their pricing and about pages, using captures at or before `as_of`.
3. **Index** the cleaned text in a simple keyword index (BM25). The Search subgraph's as_of backend queries it.
4. Typical size: ~50 seed pages and ~300 linked pages per market.

**The time guard.** Every fetched item records its capture time. A guard sits in Read, Search and Cite and:
- rejects anything captured after `as_of`
- flags pages whose text mentions a year after `as_of`'s year (a sign of a mixed or redated capture) and keeps them out of the run
- **fails the run loudly** (stops it, records the violation in `runs`, shows it in the trace) if anything dated after `as_of` reaches a node. It never silently drops and continues.

A blocking CI test feeds the guard a fixture with a later capture and checks that the run stops.

**Models in time-travel mode** are pinned separately from live mode (5.7).

### 5.5 State (what flows through the graph)

Checkpoints save the full state at every step, so **the state holds IDs and small fields only**. Large data lives in collections.

```
run_id: str
mode: "live" | "as_of"
as_of: date                       # "now" in live mode
project_id: str
idea: str
round: int
query_ids: list[str]              # → search_results
candidate_ids: list[str]          # → competitors
new_finds_per_round: list[int]
stop_reason: str | None
checklist: list[str]              # 5–10 short strings
approved_ids: list[str]           # → competitors
pricing_page_ids: dict[str, str]  # competitor id → pages id, or a give-up reason
tier_set_ids: dict[str, str]      # → pricing_tiers
report_id: str | None             # → reports
prediction_ids: list[str]         # → predictions (as_of mode only)
cost_so_far: float                # budget guard
tokens_so_far: int
errors: list[str]                 # short messages only
```

### 5.6 The LLM client (rate limits are the real constraint)

Groq's rate limits apply **per organization, not per API key**. They cover requests and tokens per minute and per day, and you hit whichever runs out first. Every LLM call goes through one client that has:

1. **A shared token-bucket rate limiter**, one per model, counting requests and tokens per minute. Before each call it estimates the call's tokens and waits until there is room. It tracks tokens per day and stops the run cleanly before the daily limit. Limits come from config, set from the measured numbers (Phase 1) and updated from Groq's `x-ratelimit-*` response headers.
2. **A global concurrency cap** on fan-out workers (e.g. 3 on the free tier).
3. **Retry with exponential backoff and jitter** on 429 and 5xx errors, respecting `retry-after`. No retry on 400 or bad-key errors.
4. **A cache of every LLM call**, keyed on (model, prompt version, input hash, temperature, output schema). Evals, reruns and re-extractions read from the cache. It also keeps the backtest reproducible if Groq retires a model.
5. **Cost and token tracking** per call, added to `cost_so_far` and `tokens_so_far`.
6. **A batch path** for bulk jobs (the dataset backfill, large eval runs): Groq's **Batch API** is discounted and doesn't use the normal per-minute limits. Check its current terms and whether your plan includes it.

The limiter lives in the backend's memory, so the backend runs as a single process.

**Several API keys (development only).** A config option can rotate 2–3 keys during development. Keys in the **same** Groq organization share the same limits, so rotating them gives nothing; using several accounts to get around limits may break Groq's terms. The design does **not** depend on this. Anything deployed runs on **one key**, on the paid Developer tier if needed.

### 5.7 Choosing models (decided by experiment, not assumed)

Groq's lineup and prices change often. **Check Groq's current model list, prices, and which models support JSON or tool output before building.**

**Live mode:** in Phase 4 one experiment picks the model for each job:
1. **Candidates:** the 3–4 current Groq models with structured output, small to large.
2. **Jobs:** pricing extraction, profile extraction, the relevance check, the two agent controllers.
3. **For each candidate on each job's dataset** (temperature 0, cached pages): field accuracy, valid-JSON rate, cost per item, latency, tokens per minute used. Pricing extraction is tested on **both live and archived pages**, because the dataset backfill uses the same model.
4. **Rule:** use the cheapest model whose accuracy is within 2 points of the best one (or within the measured run-to-run spread, if wider).
5. Measure real cost from actual token counts. Reasoning models (like GPT-OSS) produce hidden reasoning tokens billed as output.

**Time-travel mode:** every model used for **analysis or prediction** must have a training cutoff at or before `as_of`. Each model's cutoff is recorded in the model config, next to its ID:

| Model (example) | Stated training cutoff | Usable for `as_of` = 2024-07-01? |
|---|---|---|
| GPT-OSS 120B | June 2024 | Yes |
| Llama 3.3 70B, Llama 3.1 8B | December 2023 | Yes |
| Newer models (later cutoffs) | after mid-2024 | Only for extraction (reading archived pages), never for predictions |

Stated cutoffs are approximate. Published benchmarks have found real knowledge boundaries that differ from what model cards say. That's one reason the no-evidence control (7.10) is required, not optional. If a pinned model leaves Groq, the LLM cache keeps the finished runs reproducible; record the change in the README.

### 5.8 LangGraph features you'll use (and what each one shows)

| Feature | Where | What it shows |
|---|---|---|
| **Loops with conditional edges** | Discovery loop, pricing page finder | Real agent behaviour: deciding when to continue and when to stop |
| **Subgraphs with a mode parameter** | Search, Read, Cite take `as_of` | One system, live and historical |
| **Send API (fan-out)** | One worker per competitor, capped | Parallelism under rate limits |
| **Interrupt** | Review of the list and the checklist (live mode) | Human-in-the-loop |
| **Checkpointer** | Saves progress at every step (IDs only) | Long runs and the backfill resume where they stopped |
| **Budget guard** | Stops if `cost_so_far` or tokens pass the limit | Production awareness |
| **Streaming** | Live progress (scripts now, web UI in Extra C) | Good user experience |

---

## 6. Tech stack

| Part | Tool | Notes |
|---|---|---|
| Backend language | **Python** | The whole backend: agents, evals, jobs, API |
| Agent framework | **LangGraph** (Python) | The core of the project |
| Tracing and evals | **LangSmith** | Traces, datasets, experiments, online evaluators |
| LLMs | **Groq API** | Model per job by experiment; time-travel models pinned by cutoff; Batch API for bulk jobs |
| Web search | **Tavily** | Behind a small interface, next to the frozen-corpus backend |
| Page reading | **Jina Reader**, then **Firecrawl**, then Wayback | Reader chain (3b) |
| History | **Wayback Machine** (CDX API and original captures) | Time-travel reads, the frozen corpus, the dataset backfill, status checks |
| Corpus search | A simple local keyword index (BM25) | For the frozen corpus only |
| Database | **MongoDB Atlas** | Knowledge base, pricing history, predictions, caches, LangGraph checkpoints |
| API | **FastAPI** | Pydantic validates every LLM output and API payload |
| Dataset files | **CSV and Parquet** | Built by an export job |
| Dataset hosting | **Hugging Face Datasets** and **GitHub releases** | Free |
| Frontend | **Next.js** (App Router, TypeScript) | UI only, no agent logic. **Extra C** |
| Sign-in | Invite codes (recommended) | Only with Extra C |
| Charts | Plotly (in the write-ups) or Recharts (in the app) | Calibration chart, discovery curve, price history |
| Hosting | **Vercel** (frontend) and **Render** (backend) | Only with Extra C. Until then nothing needs hosting |
| CI | GitHub Actions | Deterministic gate plus a non-blocking eval report (7.12) |
| Scheduler | **On hold** | Watch runs from "Check now" or a script |

**Jobs are scripts, not a product CLI.** The backfill, the corpus build, the backtest and the eval runs are batch scripts you start by hand. They are resumable (they record progress in MongoDB and pick up where they stopped). There is still no user-facing command line tool.

**The cost of the plumbing.** Next.js plus FastAPI, server-sent events across two domains, CORS, sign-in and two hosts take real time and show little AI skill. The stack stays decided, but the web app is Extra C. The public face of the project is the README, the dataset and the write-ups.

**Project layout idea:**
```
cognit/
  backend/
    core/        # graphs, subgraphs, agent loops, state, prompts, LLM client, time guard
    sources/     # search (Tavily, frozen corpus), reader chain, wayback, product hunt, yc
    db/          # MongoDB models and queries
    jobs/        # backfill, corpus build, dataset export (resumable scripts)
    evals/       # datasets, evaluators, baselines, backtest scoring, run scripts
    api/         # FastAPI app
    tests/
  dataset/       # companies.yaml, datasheet, changelog (release files go to GitHub/HF)
  frontend/      # Next.js app (Extra C)
```

---

## 7. Evals (the most important section)

**Goal:** be able to say, with numbers: *"Cognit finds X% of known competitors in niche markets where Deep Research finds Y%. Run as of July 2024, its predictions score a Brier of A against the base rate's B, and the no-evidence and masked controls show at most C of that could be memory. Its pricing extraction is D% accurate on archived pages, which is why the public dataset can be trusted."*

### 7.1 The headline results

The three tables in section 1: Deep Research comparison, backtest, and dataset quality (accuracy on archived pages, coverage, change-detection precision). Every number has its count and its spread or confidence interval next to it.

### 7.2 What to measure

| Part | Question | Metric | Answer key |
|---|---|---|---|
| Validate | Did it find the real competitors? | **Recall**, with and without blocking (7.3) | Broad set: 2–3 dated sources per market. Niche set: hand-built lists |
| Validate | Did it add junk? | **Precision** | Independent hand labels on a sample |
| Validate | Are duplicates merged correctly? | Duplicate and wrong-merge rate | ~20 hand-labeled tricky pairs |
| Validate | Is the status right? | Status accuracy, by confidence level | Status checked by hand when building answer keys |
| Validate | Does the loop stop sensibly? | Trajectory eval (7.6) | Rules plus the extra-rounds probe |
| Profile | Are the profiles right? | Field-level accuracy | ~20 competitors profiled by hand |
| Price | Does it find the pricing page? | Correct page or correct give-up; tool calls | ~30 companies labeled by hand |
| Price | Is the pricing table right? | Exact match per tier on price, unit, currency, limits, annual status | ~30 live pricing pages labeled by hand |
| Report | Are gap claims honest? | Pass/fail rubric (7.7); false-gap rate on the niche set | Two humans on a sample |
| **Dataset** | Are archived extractions right? | Tier-level exact match; grounding-check failure rate | **~100 hand-labeled archived snapshots** (7.8) |
| **Dataset** | How much is covered? | Share of company-months with usable data, by year and category | Counted |
| **Dataset / Watch** | Are changes real? | Precision and recall of confirmed changes; timing window | ~30 known changes (7.8) |
| **Backtest** | Are predictions any good? | Brier score, skill vs. base rate, calibration, by type (7.9) | History, resolved by hand with a second checker |
| **Backtest** | How much is memory? | No-evidence and masked controls (7.10) | Same questions |
| **Backtest** | Is time travel clean? | Guard violations (must be 0 in finished runs) | The time guard |
| All | Is it efficient? | Cost, time, tool calls; rate-limit waits | LangSmith traces |
| Extras | Map, death reasons | Only what section 3 lists for each | Parts not evaluated, as stated |

### 7.3 Answer keys, kept separate from search

**The problem:** "alternatives to X" pages are both a search source and an obvious answer key, and the same lists get copied across many listicles.

**The rules:**
1. **Answer-key sources and search sources never overlap.** Write down both lists before any eval run:

   | Used as answer key only | Used as search source only |
   |---|---|
   | Published market maps (VC firms, analyst reports), G2/Capterra category pages (read by hand, never scraped), hand research for niche ideas | Tavily web search, Product Hunt, YC directory, "alternatives to X" pages |

2. **During evals, block** the answer-key domains **and** listicle-style pages that copy them ("alternatives to", "best X tools", "top 10", "X vs Y").
3. **Report recall both ways**, blocked and unblocked, and explain the gap in the README.

**Stale maps:** build each answer key from **2–3 dated sources**, **check every listed company's current status by hand**, score recall **only against companies that still existed at eval time**, track dead and pivoted ones separately, and **finish each answer key before the agent runs on that market**.

### 7.4 The datasets

| Dataset | Size | How it's built |
|---|---|---|
| **Broad markets** | 8 (3 development, 5 held out) | Answer keys from 2–3 dated sources, status checked by hand |
| **Niche ideas** | 5 | Competitor lists built by hand from sources the agent doesn't search |
| **Status** | ~30 companies | Alive, dead, acquired, rebranded, parked domains |
| **Entity pairs** | ~20 pairs | Rebrands, multi-product companies, subsidiaries |
| **Pricing page finder** | ~30 companies | Correct URL or give-up reason |
| **Live pricing pages** | ~30 pages | Tiers, price, unit, limits, currency, annual status, region seen |
| **Archived pricing pages** | ~100 snapshots | Spread over 2020–2026 and the dataset's categories; same fields |
| **Known changes** | ~30 changes in ~15 companies | Real pricing changes with the date range they happened in; replaces the old 10-company Watch replay set |
| **Backtest markets** | 8–12 (3 development, the rest held out) | Chosen after the coverage check (7.9); 100+ resolved predictions in the held-out markets |

All datasets go into **LangSmith datasets**, versioned.

**Sample sizes, stated honestly:** one competitor is several points of recall; 100 predictions give wide error bars. The README puts counts next to every percentage and confidence intervals next to every Brier score, and doesn't claim differences smaller than the spread.

### 7.5 Running the Deep Research baselines

- **Same inputs:** the 5 niche ideas and the 5 held-out broad markets, same prompt wording.
- **Single prompt:** scripted, temperature 0, run 3 times.
- **Deep Research (ChatGPT, Perplexity):** run by hand on one fixed date. Record the date, the plan and its monthly price, and the wall-clock time. Save every report.
- **Scoring:** turn each report into a competitor list and pricing table (checked by hand), then use **the same evaluators** as Cognit.
- **Fairness notes:** Deep Research can't block answer-key pages, so it is compared with Cognit's **unblocked** recall. Its cost is a subscription, so the table shows the plan and runs used, not a made-up per-report price.

### 7.6 Trajectory evals (the agent parts)

**Discovery loop:**
| Check | How |
|---|---|
| Stopped for a sensible reason | Share stopping as `saturated` vs. hitting a hard cap |
| Not too early | **Extra-rounds probe:** after it stops, force 3 more rounds and count new answer-key competitors. A good stop finds ≤ 1 more |
| Not too late | Searches used after the last new find |
| Queries really new | Share of near-duplicate queries |
| Stayed in budget | 100% within caps |

**Pricing page finder:**
| Check | How |
|---|---|
| Found the right page | Final URL or give-up reason matches the label |
| Efficient | Tool calls per competitor (average and max) |
| Fell back when it should | On pages labeled "needs JavaScript" or "blocked", did it reach Firecrawl or Wayback? |
| Didn't fall back when it shouldn't | Wayback used while the live page worked counts as a failure |
| Gave up correctly | Precision and recall of `give_up` |
| Works on history | Correct URL timeline for 10 companies whose pricing page moved |

### 7.7 Labels and the LLM judge

1. **Pass/fail rubric items**, not a 1–5 score: gap claims phrased as search results; what was and wasn't searched; confidence given; "may be no market" mentioned; every claim has a working source; pricing suggestion cites its tiers.
2. **A second person labels independently**: at least 10 reports, 10 live pricing pages, 20 archived snapshots, and ~30 backtest resolutions. About 8–10 hours in total.
3. **Agreement:** Cohen's kappa human–human and judge–human, per item, plus raw agreement.
4. **Sample sizes stated**, with the warning that 10 reports give a wide margin.
5. Your review-pause edits are an extra signal, never the only precision data.

### 7.8 Dataset quality and change detection

**Before the full backfill**, on the 50-company pilot:
1. **Coverage check:** for each company, how many months have a usable capture (not empty, has prices)? This also checks the ~15 companies in the known-changes set have usable captures around each change.
2. **Extraction accuracy on archived pages:** hand-label ~50 snapshots (100 for v1.0), spread across years and categories; tier-level exact match and field accuracy; grounding failure rate.
3. **Change detection:** run the pricing history graph over the known-changes companies. Precision and recall of confirmed changes.

**Timing:** captures are irregular (days to months apart), so timing is measured as **"detected within the window between two usable captures"**. Report the median window size. With the two-snapshot rule, a change is confirmed one capture later, so report both "first seen" and "confirmed". Archived captures rarely show A/B price variants, so the A/B protection itself can't be measured this way; the README says so.

### 7.9 Scoring the backtest

**Coverage check first.** Before choosing backtest markets, list candidate markets and check Wayback coverage at `as_of`: how many seed pages exist, and how many competitors' homepages and pricing pages have usable captures. Keep 8–12 markets with good coverage. (Coverage favors better-known companies; the README says so.)

**Metrics:**
- **Brier score:** the average of (probability − outcome)², where outcome is 1 or 0. Lower is better; always saying 50% scores 0.25.
- **Brier skill score vs. the base rate:** 1 − (Cognit's Brier ÷ base rate's Brier). Above 0 means Cognit beats the base rate. **This is the headline number.**
- **Calibration chart:** predictions grouped into 5 probability bins; for each bin, how often they came true, with the count in each bin. Are 70% predictions true about 70% of the time?
- **By prediction type:** Brier, accuracy (at 50%) and count for each type. Types that are almost always true or false say little; the README points them out.
- **Confidence intervals:** predictions in one market are related, so intervals come from a **bootstrap that resamples whole markets**. With 8–12 markets they will be wide, and the README says so.
- **False-gap rate** from the gap claims (3g).

**Baselines (same questions):**
| Baseline | What it is |
|---|---|
| **Base rate** | For each prediction type, the share that came true **in the other markets** (leave one market out). This is a tough baseline on purpose: it uses hindsight from other markets. A second version uses only pre-`as_of` rates from the dataset (e.g. how often companies cut prices in 2021–2023) and is reported too |
| **Single prompt, same evidence** | One call to the same model with all the pre-`as_of` evidence Cognit had, asked for the same probabilities |

**Headline question:** does Cognit's skill score stay above 0 on the held-out markets, outside its confidence interval? If not, the README says so plainly. "It doesn't beat the base rate" is still a real, honest finding.

### 7.10 Leakage from the model's own training data

This gets its own subsection because it can make the whole backtest meaningless. A model trained on data from after `as_of` may simply "remember" that a company was acquired in 2025. Then a good score measures memory, not analysis.

**How it's reduced:**
1. **Models with cutoffs at or before `as_of`** for every analysis and prediction call (5.7). `as_of` was chosen to fit the available models' cutoffs, not the other way round. Each model's stated cutoff is documented.
2. **Evidence only from before `as_of`**, enforced by the time guard.
3. **No human edits** in backtest runs, and **frozen prompts** before the held-out markets, since you know what happened.

**How it's measured** (all three reported side by side):

| Variant | What changes | What it tells you |
|---|---|---|
| **Normal** | Nothing | The score to explain |
| **No evidence** | Same questions, same model, **no retrieved evidence**, just "today is 2024-07-01" and the question | If this scores well above the base rate, the model is using memory (or general knowledge it had before `as_of`), not analysis |
| **Masked** | Company names, product names and domains in the evidence replaced with placeholders ("Company A") | If the score drops a lot, the model was relying on knowing *who* the company is |

**Checking the mask:** on 30 masked samples, ask the model to guess the company. The share it gets right is reported, because a mask that the model can see through doesn't prove anything.

**How to read the results:**
- Normal ≫ no-evidence, and masked ≈ normal: the score comes from the evidence. Best case.
- No-evidence ≈ normal: the retrieval adds little; the model already "knew".
- Masked ≪ normal: names are doing the work; part of the score could be memory.

The README presents this **as a finding**, with the three numbers and an honest estimate of how much of the score could be leakage, not as a footnote.

**Other leakage, also handled:** later-dated pieces inside archived pages (the guard and original-capture-only reads), today's search ranking (frozen corpus, with the live-search ablation measuring it), and your own hindsight (no edits, frozen prompts, held-out markets).

### 7.11 Leakage in the live evals

Search returns **today's** web:
- **The answer key itself is found:** blocked during evals (7.3).
- **Copies of the answer key** (listicles): blocked; recall reported with and without blocking.
- **Facts that changed after the answer key was made:** dated sources and hand-checked status.

### 7.12 The CI gate (built around run-to-run variance)

**Blocking (deterministic):**
- Unit tests: normalization, status rules, the fingerprint, the grounding check.
- **The time guard test:** a fixture with a capture after `as_of` must stop the run.
- **Pricing extraction on cached pages** (live and archived) at temperature 0. When the prompt and model haven't changed, the answers come from the LLM cache and are exactly repeatable. When they have changed, fresh calls run at temperature 0.
- Blocks if pricing accuracy falls below the baseline by more than the measured noise (measured once by running the extraction 5 times).

**Non-blocking (reported on the pull request):**
- Recall on the small eval set, run **3 times**, posted with mean and spread next to the stored baseline.
- Turns into a block **only when the drop is larger than the measured run-to-run variance**.
- Runs only when `core/` or `sources/` change, or with a `run-evals` label.

The backtest is **not** in CI: its held-out markets are run once, on purpose.

### 7.13 Online evals (after it's running)

In LangSmith, attach evaluators to real runs: "is every confirmed change backed by two observations?", "does every gap claim follow the rubric?", "did the discovery loop stop for a sensible reason?", "were there zero guard violations?"

---

## 8. Observability (what to track in LangSmith)

- **Every run is traced**: each node, each LLM call, each tool call, each step of the agent loops.
- **Tag runs** with mode (live / as_of), the `as_of` date, project or market, stage, model, prompt version and eval mode (blocked/unblocked).
- **Per report**: cost, tokens, time, **time waiting on the rate limiter**, cost and time per stage, pages fetched and by which reader, failures and why, **cache hit rate**, discovery stop reason, tool calls per pricing page, storage used.
- **Backfill**: companies and months done, archive fetch rate and errors (429s, timeouts), share of months skipped by the fingerprint rule, extraction calls, coverage so far, estimated time left.
- **Backtest**: guard violations (must be 0), corpus size per market, predictions per type, resolution progress.
- **Failure analysis**: group failures by cause ("pricing page behind login", "archived page empty", "rate limited", "toggle not resolved"). Write about the top 3 in the README.

---

## 9. What it looks like

**The core and the two features have no web UI.** Runs go through scripts and the API. The public face is:
- the **README**: the three headline tables, the calibration chart, the leakage table, architecture, limits
- the **dataset** on Hugging Face and GitHub, with its datasheet
- the **write-ups**: the dataset findings and "what I learned evaluating a market research agent against Deep Research and against history"

**Extra C: web UI pages** (only if time remains):
1. **Sign in**: invite code.
2. **New idea**: text box, Run button, live progress, the discovery curve.
3. **Review**: approve or remove competitors with their status evidence; edit and approve the checklist.
4. **Pricing**: tier table with normalized prices, currency and region, checklist marks, "unknown" shown plainly, price history where the competitor is in the dataset.
5. **Report**: verdict, gap claims with confidence and "what was / wasn't searched", the backtest calibration line, sources, run cost.
6. **Watch**: "Check now" button, pending and confirmed changes, price history.
7. **Market map** (Extra A) and **dataset browser** (Extra E).

---

## 10. Build plan

Time estimates assume **one person working part-time, about 10 hours a week**.

| Block | Phases | Time |
|---|---|---|
| **Core** | 0–4 | ~16–20 weeks |
| **Pricing dataset** | 5–6 | ~7–9 weeks |
| **Backtest** | 7 | ~7–9 weeks |
| **Write-ups** | 8 | ~2 weeks |
| **Total** | | **~32–40 weeks (about 8–9 months)** |
| Extras | 9 | Only if time remains |

That's long. **Cut lines**, in order, if time runs short: stop the dataset at 200 companies; run the backtest on 8 markets; skip the live-search ablation; publish the pilot dataset (v0.1) early as a visible result. Each block ends with something publishable, so stopping early still leaves a finished story.

Hand labeling runs **in parallel from Phase 1 onward**: answer keys, pricing labels, and later the archived-snapshot labels. Each answer key is finished before the agent runs on that market.

### Phase 0: Foundations and risk spike · core · 1–2 weeks
- [ ] Repo layout, FastAPI "hello", config, `.env.example`
- [ ] MongoDB Atlas connection, LangSmith tracing on
- [ ] Groq client skeleton (pinned model IDs with their training cutoffs, retry, rate-limit headers logged)
- [ ] Spike: a tiny LangGraph graph with the MongoDB checkpointer and an interrupt, driven from a test script

**Done when:** one traced run pauses, survives a server restart, and resumes; the checkpoint documents for it are under 50 KB.

### Phase 1: Building blocks, limits and time travel · core · 3 weeks
- [ ] **Measure Groq's real free-tier limits** with one realistic ~12k-token extraction call, **before** building any fan-out. Check whether the Batch API is available on your plan
- [ ] LLM client: token-bucket limiter, concurrency cap, backoff with jitter, LLM call cache, cost tracking
- [ ] Data models and collections, with `captured_at` on every fetched item; state with IDs only
- [ ] Search subgraph (Tavily backend, eval-time blocking) with an `as_of` parameter
- [ ] Read subgraph: live reader chain (Jina → Firecrawl → Wayback) and the as_of path (closest capture at or before, original capture only)
- [ ] **The time guard**, with its blocking test
- [ ] Extract (with the grounding check) and Cite subgraphs
- [ ] Start the answer keys for the 3 development markets

Building `as_of` in from the start is much cheaper than adding it to every node later.

**Done when:** limits measured and written down; a burst of 15 parallel calls finishes with 0 failures on one key; rerunning the same inputs makes 0 network calls; the live reader chain returns usable text for at least 90% of 25 sample pricing pages; the as_of reader returns a capture at or before the date for 20 of 20 test URLs, and the guard test stops a run fed a later capture.

### Phase 2: Validate · core · 3 weeks
- [ ] Discovery loop with the stopping rule and saved stop reason
- [ ] Entity resolution, relevance check, status from signals
- [ ] Review pause (list plus checklist), resume with edits
- [ ] FastAPI endpoints for Validate and Review
- [ ] Finish answer keys for all 8 broad markets; build the 5 niche lists

**Done when:** on the 3 development markets the loop stops as `saturated` in at least 2 of 3 runs and stays in budget in 100%; duplicate rate under 5% on the entity pairs; first recall and status-accuracy numbers written down.

### Phase 3: Profile, Price and the report · core · 3–4 weeks
- [ ] Profile fan-out with reuse of fresh profiles
- [ ] Pricing page finder agent
- [ ] Pricing extraction (toggles, currency and region, contact sales, usage pricing), grounding check, normalization, checklist comparison
- [ ] Report: gap claims with confidence, targeted gap check, verdict
- [ ] Pricing history graph (fingerprint, pending/confirmed) and "Check now" for Watch
- [ ] Label the ~30 live pricing pages and the ~30 page-finder cases

**Done when:** one idea runs end to end on a single key with cost and time shown; the page finder is right on at least 80% of labeled companies with at most 6 tool calls each; first pricing-accuracy number written down; a change seen on two checks becomes `confirmed`, one seen once stays `pending`.

### Phase 4: Evals and the Deep Research baselines · core · 5–6 weeks
- [ ] All datasets in LangSmith, versioned
- [ ] Evaluators: recall (blocked and unblocked), precision, status, entity, profile fields, pricing, page finder
- [ ] Trajectory evals for both loops, with the extra-rounds probe
- [ ] **Baselines:** single prompt and both Deep Research tools
- [ ] Model choice experiment (live and archived pages)
- [ ] Pass/fail judge; second labeler; kappa
- [ ] Run-to-run variance (3 runs each); failure analysis; v1 → v2 → v3
- [ ] CI gate: blocking part and non-blocking report

**Done when:** the Deep Research table is filled with mean ± spread from 3 runs, blocked and unblocked, broad and niche; kappa reported; model table filled; at least one improvement larger than the run-to-run spread; the CI gate runs on a pull request.

### Phase 5: Pricing dataset pilot · feature · 3 weeks
- [ ] Write the company-selection rule; pick 50 pilot companies across the categories (including some dead ones); `dataset/companies.yaml`
- [ ] Pricing URL timelines (archive listings plus the page finder in as_of mode)
- [ ] Backfill job: quarterly captures, polite and resumable, fingerprint rule, Batch API for extraction where available
- [ ] Quality flags; coverage check; hand-label ~50 archived snapshots
- [ ] Known-changes set: change-detection precision and recall
- [ ] Export to CSV and Parquet; datasheet draft; publish **v0.1**

**Done when:** 50 companies backfilled; coverage reported (share of company-quarters with usable data); extraction accuracy on ~50 archived snapshots measured; change-detection precision and recall reported on the known-changes set; v0.1 published on Hugging Face and GitHub.

### Phase 6: Dataset v1.0 and findings · feature · 4–6 weeks
- [ ] Scale to 300 companies, monthly captures (500 only if coverage and accuracy hold)
- [ ] Hand-label ~100 archived snapshots in total; second labeler checks 20
- [ ] Live refresh script (`source = live`)
- [ ] Datasheet, changelog, license, corrections process; publish **v1.0**
- [ ] Analyse 3–5 pre-planned questions; write the findings post

**Done when:** v1.0 published with 300 companies; extraction accuracy on 100 archived snapshots at or above the target you set after the pilot (with kappa on 20); coverage table by year and category; at least 3 findings, each with its sample size and limits; blog post drafted.

### Phase 7: Backtest · feature · 7–9 weeks
- [ ] Choose `as_of` and pin models by cutoff
- [ ] Coverage check on candidate markets; pick 8–12 (3 development)
- [ ] Build the frozen corpus per market, and the corpus search backend
- [ ] Run the main graph in as_of mode on the development markets; zero guard violations
- [ ] Question templates; all predictors (Cognit, base rate, single prompt, no-evidence, masked); mask check
- [ ] Freeze prompts; run held-out markets once; export, hash, **you commit** the predictions file
- [ ] Backfill pricing history for every backtest competitor (cohort `backtest`) to resolve pricing questions
- [ ] Resolution sheet: LLM first pass, your check, second labeler on ~30
- [ ] Scoring: Brier, skill score, calibration chart, by type, market-level bootstrap intervals, false-gap rate
- [ ] Optional: live-search ablation on the development markets

**Done when:** 100+ resolved predictions in the held-out markets; Brier score and skill vs. base rate with 95% confidence intervals; calibration chart; normal, no-evidence and masked results reported side by side, with the mask check; zero guard violations in finished runs; resolver agreement (kappa) reported.

### Phase 8: Write-ups and polish · 2 weeks
- [ ] README: Deep Research table first, then the backtest (with leakage as a finding), then the dataset; architecture; limits
- [ ] Online evaluators in LangSmith
- [ ] Write-ups: dataset findings; "evaluating a market research agent against Deep Research and against history"

**Done when:** a reader can find all three headline numbers, with their error bars, in the README's first screen.

### Phase 9: Extras (only if time remains)
- [ ] Extra C: web UI, invite-code sign-in, per-user run limit, deploy to Render and Vercel
- [ ] Extra D: Watch digest and significance filter
- [ ] Extra A: market map from measured fields
- [ ] Extra B: death reasons from primary sources only
- [ ] Extra E: dataset browser page
- [ ] On hold: scheduler

Each extra keeps its "done when" from section 3 (e.g. Extra A: the same data gives the same map in 3 runs; Extra B: 100% of shown reasons have a quote found in the cited source).

---

## 11. Risks and how to handle them

| Risk | What happens | How to handle it |
|---|---|---|
| **Groq rate limits** | Runs stall; evals and the backfill can't finish | Measure limits first; limiter, concurrency cap, LLM cache, Batch API for bulk work; paid Developer tier if needed |
| **Thin Wayback coverage for small startups** | Missing months, small companies under-represented, backtest markets with too little data | Coverage checks before choosing dataset companies and backtest markets; `missing` instead of guesses; coverage reported by year and category; README states the bias toward better-known companies |
| **Pricing page URL changes** | Gaps or wrong pages in the history | URL timelines from archive listings plus the page finder in as_of mode; follow redirects and rebrands; 10-company test of the timelines |
| **Archived pages captured empty** (JavaScript) | No prices for those months | Mark `missing`; try embedded data in the raw capture; Firecrawl render of the archived page for a small sample only |
| **Mixed-date pieces in archived pages** | Future content leaks into a past run | Original-capture-only reads; the time guard checks capture times and later years in the text; fails loudly |
| **Training-data leakage** | The backtest measures memory, not analysis | Models with cutoffs at or before `as_of`; no-evidence and masked controls with a mask check; leakage reported as a finding |
| **Your own hindsight** | Prompts tuned to known outcomes | No human edits in backtest runs; development vs. held-out markets; prompts frozen; predictions pre-registered by commit |
| **Survivorship bias** | Dataset and backtest only see companies that survived | Frozen corpus with category-level seeds; dead companies included in the dataset list; live-search ablation measures the effect |
| **Small sample sizes** | Wide error bars, results that don't hold up | 100+ predictions, market-level bootstrap intervals, counts next to every percentage, no claims inside the error bars |
| **The backfill takes far longer than planned** | The dataset phase eats the schedule | Pilot first and measure real throughput; quarterly before monthly; resumable job that runs overnight; 300 not 500; cut lines in section 10 |
| **Dataset errors are publicly visible** | Wrong prices with your name on them | Grounding check, two-snapshot rule, quality flags, measured accuracy in the datasheet, findings use `high`/`medium` rows only, corrections process and changelog |
| **Legal and terms questions** | A company or the archive objects | Facts only, no page text; cite every row; follow archive terms and rate limits; robots.txt for live fetches; removal process |
| **Groq retires a model** | Backtest can't be rerun | LLM cache keeps finished runs reproducible; record model changes in the README |
| Websites block scraping | Live pages fail | Reader chain; respect robots.txt; mark "unavailable" instead of crashing |
| Monthly/annual toggles, prices by location, A/B tests | Wrong or half prices; fake changes | Raw HTML search or `unknown`; fixed region, currency and region stored; two observations before a change counts |
| Parked or redirected domains | Dead companies marked alive | Status from several signals, with confidence |
| Eval leakage and copied lists | Inflated recall | Separate answer-key and search sources; blocking; both numbers reported |
| Noisy evals | CI fails at random | Deterministic blocking gate; recall reported with spread |
| One labeler | Biased labels | Second labeler on samples of every hand-labeled set; kappa |
| MongoDB storage | Free cluster fills up | IDs-only state, text only on change, raw HTML on local disk; Flex tier above ~400 MB |
| Scope creep | Never finish | Core, then dataset, then backtest; extras only if time remains; cut lines |

---

## 12. How to talk about it

### Resume bullets (fill in real numbers later)

- Built **Cognit**, a LangGraph market-research agent that finds **X% of known competitors in niche markets vs. Y% for ChatGPT Deep Research and Z% for Perplexity Deep Research**, with **X% pricing accuracy** at **$X per report**.
- **Backtested the agent as of July 2024** using only archived web pages: **Brier score X vs. Y for the base rate** (skill score Z, 95% CI) over **N resolved predictions** in M held-out markets; no-evidence and name-masked controls show at most **X** of the score could come from model memory.
- **Published an open SaaS pricing-history dataset**: **N companies, 2020–2026, X company-months**, **X% extraction accuracy** on hand-labeled archived pages, on Hugging Face; findings include **"X% of AI tools moved from per-seat to usage pricing, mostly in <period>"**.
- Designed one graph that runs **live or "as of" any past date** (Search, Read and Cite take the date as a parameter, with a guard that fails runs on future data), and two agent loops (a saturation-based discovery loop and a tool-using pricing page finder) with **trajectory evals**.
- Built the eval system around honest numbers: answer-key sources separated from search sources, copied lists blocked (recall X% vs. Y% unblocked), a CI gate that blocks only on deterministic tests and reports recall as mean ± spread, and a pass/fail LLM judge with **Cohen's kappa of X** against two human labelers.

### Interview talking points

1. **The Deep Research comparison**: how the runs were made fair, and where Cognit lost.
2. **The backtest**: why predictions are templated (same questions for every predictor), why Brier skill vs. a base rate, what the calibration chart showed.
3. **Leakage from training data**: choosing `as_of` by model cutoffs, the no-evidence and masked controls, the mask check, and how much of the score could be memory.
4. **Time travel as a design**: one graph, three subgraphs with an `as_of` parameter, the frozen corpus vs. filtered live search (survivorship), and a guard that fails loudly.
5. **The dataset**: the fingerprint rule, the grounding check, quality flags, accuracy on archived pages, the findings, and how errors get corrected in public.
6. **The two agent loops**: the stopping rule, the extra-rounds probe, the page finder working on history.
7. **Answer-key circularity and the variance-aware CI gate.**
8. **Rate limits as the real constraint**: org-level limits, the token bucket, the cache, the Batch API for the backfill.
9. **The messiest pricing page**: toggles, location pricing, A/B tests, empty archived captures.

---

## 13. Glossary (simple)

| Term | Meaning |
|---|---|
| **Agent** | An LLM program that decides its own next steps and uses tools |
| **Agent loop** | Decide → act → look at the result → decide again, until a stopping rule says stop |
| **Stopping rule** | The condition that ends a loop, e.g. "two rounds with no new finds" |
| **Saturation** | When more searching stops turning up anything new |
| **`as_of` date** | The date a run pretends it is. "Now" in live mode, a past date in time-travel mode |
| **Time-travel mode** | Running the same graph using only content captured before the `as_of` date |
| **Frozen corpus** | A fixed set of archived pages, all from before `as_of`, that the agent searches in time-travel mode |
| **Time guard** | The check that stops a run if anything dated after `as_of` gets in |
| **Backtest** | Running a system on the past and checking its outputs against what happened next |
| **Prediction** | A dated, checkable statement with a probability, e.g. "C cuts its price within 24 months: 20%" |
| **Resolution** | Deciding whether a prediction came true, using later sources |
| **Pre-registration** | Freezing predictions (here: committing a hashed file) before checking outcomes |
| **Brier score** | Average of (probability − outcome)². 0 is perfect; always saying 50% gives 0.25 |
| **Base rate** | How often something happens in general, e.g. "20% of these companies were acquired within 2 years" |
| **Brier skill score** | How much better than the base rate: above 0 is better, 0 is the same, below 0 is worse |
| **Calibration** | Whether 70% predictions come true about 70% of the time |
| **Bootstrap** | Estimating error bars by re-sampling the data many times (here: whole markets) |
| **Training cutoff** | The last date of data a model was trained on |
| **Training-data leakage** | The model "remembers" an outcome instead of working it out |
| **Survivorship bias** | Only seeing the things that survived, which skews conclusions |
| **Wayback Machine** | A free archive of old versions of websites (web.archive.org) |
| **Capture / snapshot** | One saved copy of a page in the archive, with its timestamp |
| **Backfill** | Filling in history after the fact, here from archived pages |
| **Pricing fingerprint** | A hash of a page's tier names and prices only, so unrelated page changes are ignored |
| **Grounding check** | Checking that every extracted price actually appears in the page |
| **Datasheet** | The document that explains how a dataset was made, its accuracy, gaps and license |
| **Parquet** | A compact file format for tables, common for datasets |
| **LangGraph** | A library for building agents as a graph of steps (nodes) connected by arrows (edges) |
| **Node / Conditional edge** | One step in the graph / an arrow whose target depends on the state |
| **Subgraph** | A small graph used as a single step inside a bigger graph; reusable |
| **State** | The shared data that flows through the graph |
| **Fan-out / Send** | Running the same step many times in parallel |
| **Interrupt** | Pausing the graph to wait for a human, then continuing |
| **Checkpointer** | Saves the state after each step so a run can resume |
| **LangSmith / Trace** | A tool for seeing every step an agent took / the full record of one run |
| **Eval / Answer key** | A test that measures output quality / the known-correct answers it compares against |
| **Baseline** | A simpler or existing approach measured on the same test |
| **Recall / Precision** | Of what should be found, how much was found / of what was found, how much was right |
| **Run-to-run variance** | How much a score changes when you run the exact same eval again |
| **LLM judge / Rubric item** | An LLM grading outputs / one pass/fail question it answers |
| **Cohen's kappa** | How much two labelers agree beyond chance (1 = perfect, 0 = chance) |
| **Trajectory eval** | Checking the *path* the agent took, not just the final answer |
| **Leakage (eval)** | When the agent accidentally sees the answers during testing |
| **Listicle** | A "top 10 tools" or "alternatives to X" article |
| **Entity resolution** | Figuring out that two names refer to the same company or product |
| **Parked domain** | A domain with no real site, often "for sale" |
| **Token bucket** | A rate limiter that refills at a fixed speed |
| **Backoff with jitter** | Waiting longer after each failure, plus a random bit |
| **Regression gate** | A CI check that blocks changes that make results worse |

---

## 14. Decisions to make before starting

**Decided**
- [x] **Name**: Cognit
- [x] **Database**: MongoDB (Atlas)
- [x] **LLM provider**: Groq API (model per job by experiment; time-travel models pinned by cutoff)
- [x] **Language**: Python backend; Next.js frontend only (Extra C)
- [x] **Hosting**: Vercel and Render, used only with Extra C
- [x] **Interface**: no CLI; scripts for jobs and evals; web app is an extra
- [x] **Search**: Tavily (live), frozen corpus (time-travel)
- [x] **Page reader**: Jina Reader → Firecrawl → Wayback
- [x] **Scheduler**: on hold. Watch runs from "Check now" or a script
- [x] **Scope order**: core → pricing dataset → backtest → extras

**To decide**
- [ ] **Groq limits**: measure free-tier limits with one ~12k-token call (Phase 1); free vs. paid Developer tier; is the Batch API available on your plan?
- [ ] **Baseline tools**: confirm ChatGPT and Perplexity Deep Research, and which plan of each
- [ ] **Second labeler**: one person for ~8–10 hours across reports, pricing pages, archived snapshots and backtest resolutions
- [ ] **Niche ideas**: the 5 for the niche eval set
- [ ] **Broad markets**: the 8 (3 development, 5 held out)
- [ ] **`as_of` date**: recommended **2024-07-01** (fits GPT-OSS 120B's June 2024 and Llama 3.x's December 2023 cutoffs; 24-month windows closed by mid-2026)
- [ ] **Backtest markets**: 8–12, chosen after the coverage check
- [ ] **Dataset company list**: the selection rule, ~10 categories, 50 pilot / 300 target
- [ ] **Snapshot interval**: recommended quarterly for the pilot, monthly for v1.0, from January 2020
- [ ] **Dataset license**: recommended CC BY 4.0
- [ ] **Hugging Face account** for the dataset
- [ ] **Time budget**: confirm ~10 hours a week, or adjust section 10
- [ ] **Sign-in method** (only for Extra C): recommended invite codes

---

## 15. Cost breakdown

Prices were checked in December 2026 and some sources conflict. When this spec was revised, Groq's model page listed GPT-OSS 120B at about **$0.33 input / $0.71 output per million tokens** (an older figure was $0.15 / $0.60), and the Llama models as "contact sales". **Verify on Groq's pages before committing money.** All numbers below are **estimates**; Phase 1 and the dataset pilot replace them with measured ones.

### The real constraints are rate limits and time, not dollars

- **Groq:** a live report uses about **780k tokens** but costs cents. On a free tier with per-minute limits around ~10k tokens and daily limits of a few hundred thousand tokens per model (measure the real numbers in Phase 1), one report may take over an hour or not finish in a day, and a single 12k-token call can exceed one minute's whole allowance.
- **The archive:** Wayback access is free but slow. At a polite single-connection rate of roughly **one request every 3 seconds** (start there, slow down on errors; the archive doesn't promise a fixed limit), 1,000 fetches take about an hour.
- **Your time:** hand labeling and resolution (~40–60 hours across the project) is the biggest cost of all.

### Fixed monthly costs

| Item | Free option | Paid option | Notes |
|---|---|---|---|
| **MongoDB Atlas** | Free cluster: $0, 512 MB | Flex: about $8 to $30 per month, 5 GB | ~280–320 MB estimated in total (section 4); Flex if it passes ~400 MB |
| **LangSmith** | Developer: $0, 5,000 traces per month | Plus: about $39 per seat | Backfill traces can be sampled to stay under the limit |
| **GitHub** (repo, Actions, releases) | Free for public repos | | Hosts the dataset release files |
| **Hugging Face Datasets** | Free for public datasets | | Hosts the dataset |
| **Groq Developer tier** | | Pay as you go | For higher limits and possibly the Batch API |
| **Vercel, Render** | $0 | Render Starter about $7 per month | **Only with Extra C** |
| **Domain** (optional) | | About $10 to $15 per year | |

### Pay per use

| Item | Free allowance | Paid price | Use in Cognit |
|---|---|---|---|
| **Groq: small model** (8B class) | Free tier, low limits | About $0.05 / $0.08 per million tokens at last check | Candidates, relevance, status reading, page finder |
| **Groq: larger models** (GPT-OSS 120B) | Free tier, low limits | About $0.33 / $0.71 | Extraction, report, predictions (if the experiment picks them) |
| **Groq Batch API** | | Discounted (check current rate) | Dataset extraction, big eval runs |
| **Tavily** | 1,000 credits per month | About $0.008 per credit | ~50 searches per live report; resolution searches |
| **Jina Reader** | Free with a rate limit, 10M free tokens on a new key | Billed by tokens after that | Live page reads |
| **Firecrawl** | 1,000 credits per month | From roughly $16 per month | Live fallbacks; a small sample of archived renders |
| **Wayback Machine** | Free | | Time-travel reads, corpus, backfill. Be polite |

### Estimated tokens and cost per live report (15 competitors)

**Unit note:** a cleaned page is about **4k tokens**. A profile reads 3 pages, so **~12k tokens per competitor** (not per page). A pricing page is about 6k tokens.

| Step | Work | Tokens (in / out) |
|---|---|---|
| Discovery loop | ~8 rounds of query planning; candidates from ~40 searches; ~60 relevance checks | ~200k / ~17k |
| Status | ~30 candidates × ~2k | ~60k / ~3k |
| Profile | 15 competitors × ~12k | ~180k / ~15k |
| Pricing page finder | 15 × ~4 steps × ~1.5k | ~90k / ~6k |
| Pricing extraction | 15 pages × ~6k | ~90k / ~22k |
| Report and gap checks | report ~60k, gap checks ~27k | ~90k / ~7k |
| **Total** | | **~710k in / ~70k out ≈ 780k tokens** |

| All-in per live report | Estimate |
|---|---|
| LLM | $0.04 (all small model) to $0.20 (larger model for extraction and report) |
| Search (~50 Tavily searches) | $0 on free credits (~20 reports a month), about $0.40 paid |
| Page reads | $0 on Jina; ~5–15 Firecrawl credits |
| **Total** | **about $0.05–0.20 on free tiers, $0.45–0.65 fully paid** |

### The pricing dataset backfill

| Item | Pilot (50 companies, quarterly) | v1.0 (300, monthly) | Stretch (500, monthly) |
|---|---|---|---|
| Archive listings (URL timelines) | ~200 calls | ~1,200 | ~2,000 |
| Captures fetched (~2020 → today) | ~1,400 | ~25,000 | ~41,000 |
| **Time at ~20 fetches a minute** | **~1.5 hours** | **~22 hours** | **~36 hours** |
| Fingerprint changed → LLM extraction (~15%) | ~300 | ~4,000 | ~6,000 |
| Extraction tokens (~7k each) | ~2M | ~28M | ~42M |
| LLM cost, small model / GPT-OSS 120B | ~$0.10 / ~$0.80 | ~$1.50 / ~$11 | ~$2.30 / ~$16 |
| With the Batch API (if available) | about half | about half | about half |

The real archive time will be longer than these figures (retries, slow responses, missing captures), so plan for **2–3× the estimate**, run the job overnight in pieces, and measure the real throughput in the pilot. Without the Batch API, 28M tokens is far beyond free-tier daily limits, so the full backfill needs either the Batch API or the paid tier over several days. Hosting the result on Hugging Face and GitHub is free.

### The backtest

| Item | Estimate |
|---|---|
| Frozen corpus (~350 archived pages × 10 markets) | ~3,500 fetches, **~3–6 hours** of archive time, $0 |
| Pricing history for backtest competitors (~120 companies, monthly 2020–2026) | ~10,000 fetches (~8–16 hours), ~$1–5 of extraction |
| Main graph in as_of mode (10 markets) | ~8M tokens, about $0.50–2 |
| All predictors on ~350 questions (Cognit, single prompt, no-evidence, masked, mask check) | ~3–5M tokens, about $0.50–3 |
| Resolution first pass (~350 questions, ~2 searches each) | ~700 Tavily searches (~$6, or spread over a month of free credits), ~3M tokens (< $2) |
| **Total** | **about $10–20, plus ~15–20 hours of your time resolving** |

### Evals and Watch

- One **full live eval run** (13 markets and ideas × 3 runs, ~30 pricing pages, judge calls) is about 40 report-equivalents: **about $5 to $25** the first time; reruns with unchanged prompts cost close to nothing thanks to the caches.
- **Deep Research baselines** use existing subscriptions; the single-prompt baseline costs cents.
- **CI gate:** blocking part mostly cached (near $0); recall report about **$1 to $3**, only when core files change or a label asks for it.
- **Watch "Check now"**: about 1 pricing page per competitor, LLM only when the fingerprint changed: **under $0.05 per 15 competitors**.

### Totals

| Scenario | Total |
|---|---|
| **Building the core** (monthly) | **$0 to $15** (more if the free Groq limits force the Developer tier) |
| **Dataset v1.0** (one-off) | **$5 to $30** in LLM and search, plus possibly a month of Groq Developer tier |
| **Backtest** (one-off) | **$10 to $20** |
| **Atlas Flex**, if storage passes ~400 MB | $8 to $30 per month |
| **Extra C** (public web app) | +$7 to $22 per month (Render always-on, optional Vercel Pro) |

### Where costs can surprise you

- **Groq rate limits**: org-level, per minute and per day. The backfill and eval runs hit them first.
- **Archive throughput**: slower than you expect; measure it in the pilot before promising 300 companies.
- **Search volume**: discovery, gap checks and resolution together can use more than the free 1,000 Tavily credits a month.
- **Storage**: fine with IDs-only state, text-on-change and raw HTML on local disk; fills quickly without them.
- **Extra C abuse**: a public demo needs invite codes, a per-user run limit and the budget guard.

---

## 16. What changed and why

### This revision: backtest, dataset, re-scope

| Request | What changed | Where |
|---|---|---|
| Scheduler back on hold | Removed the weekly and daily jobs from the build; Watch runs from "Check now" or a script; listed under "On hold" | 3 (Stage 4, Extras), 6, 10, 14 |
| New tagline | "A market-research agent tested against Deep Research and against history"; the one-liner leads with the three headline results | Title, 1 |
| **1.1** Time-travel mode | One `as_of` in the run config; Read uses the closest capture at or before `as_of` (original capture only); discovery uses a **frozen corpus** (picked over filtered live search because of survivorship and ranking leakage; live search kept as an ablation); time guard fails loudly; Search, Read and Cite take `as_of` | 3 (3b, 3g), 5.2, 5.4, 7.12 |
| **1.2** Checkable predictions | Six templated prediction types with probability, criteria written first, window, evidence before `as_of`; **same questions for every predictor**; pre-registration by hashed commit | 3 (3e, 3g), 4 (`predictions`) |
| **1.3** Resolution | True / false / unresolvable from post-`as_of` sources; LLM first pass, your check, second labeler on ~30, kappa; pricing questions from the dataset with a spot check | 3g, 4 (`resolutions`), 7.7 |
| **1.4** Metrics | Brier, skill score vs. base rate (headline), calibration chart, by type, market-level bootstrap intervals; base-rate and single-prompt baselines on the same questions | 1, 7.9 |
| **1.5** Training-data leakage | Own subsection: models with cutoffs at or before `as_of` (date chosen to fit), no-evidence and masked controls plus a mask check, all reported side by side as a finding | 5.7, 7.10 |
| **1.6** Dataset size | 8–12 markets after a coverage check; 100+ resolved predictions in held-out markets; confidence intervals | 7.4, 7.9, 10 (Phase 7) |
| **2.1** Company list | Selection rule written first, ~10 categories, AI-native and older SaaS, dead companies included, versioned `dataset/companies.yaml`, 50-company pilot | 3f, 6, 10 (Phase 5) |
| **2.2** Backfill pipeline | URL timelines, monthly captures, original-capture fetches, **pricing fingerprint** instead of a whole-page hash, Extract, `pricing_observations` and `pricing_tiers` with `source`, empty captures marked `missing` | 3f, 4, 5.1 |
| **2.3** Data quality | Wayback URL cited per row; quality flags; two consecutive snapshots for a change; accuracy on ~100 archived snapshots; coverage by year and category; **grounding check** added | 3c, 3f, 7.8 |
| **2.4** Schema and release | Public schema; CSV + Parquet on GitHub and Hugging Face; versions, changelog, datasheet, license; facts only, robots.txt and archive terms, corrections process | 3f, 6 |
| **2.5** Findings | 3–5 questions planned before analysis, each with sample size and limits; the README's second headline | 1, 3f, 10 (Phase 6) |
| **2.6** Dataset browser | Optional Extra E | 3 (Extras), 9 |
| **3.1** How they connect | "One engine, three results" diagram; dataset is the answer key and base-rate source for pricing predictions; Watch is the backfill run forward | 1, 3 (Stage 4), 5.1 |
| **3.2** Re-scope | Core, then dataset, then backtest; web UI, sign-in, deploy, map, death reasons, Watch digest moved to extras | 3, 9, 10 |
| **3.3** Build plan | Part-time estimates (~32–40 weeks), numeric "done when" per phase, cut lines | 10 |
| **3.4** Costs | Archive time at a polite rate, backfill LLM cost with the fingerprint rule and Batch API, backtest cost, storage fits the free cluster with raw HTML on disk, free hosting | 4, 15 |
| **3.5** New risks | Thin coverage, URL changes, empty captures, mixed-date captures, training-data leakage, your own hindsight, survivorship, small samples, slow backfill, public dataset errors, legal, model retirement | 11 |
| **3.6** Pitch | One-liner, resume bullets and talking points lead with Deep Research, the backtest with leakage controls, and the dataset | Title, 1, 12 |

**Ideas added beyond the request:** the review pause is skipped in backtest runs (your edits would leak the future); development vs. held-out backtest markets with frozen prompts; a tough leave-one-market-out base rate plus a pre-`as_of` one; the false-gap rate at `as_of`; the grounding check; the Watch replay eval merged into the dataset's known-changes eval; `as_of` built into Phase 1 rather than added later.

### Previous revision (kept): engineering and business review

| Critique | Now handled in |
|---|---|
| A1 Deep Research baselines as the headline | 1, 7.1, 7.5, 12 |
| A2 Tagline vs. scheduler | Tagline no longer promises automatic updates; scheduler on hold (this revision) |
| A3 One-time use, existing tools | 2 |
| A4 Gap claims as search results with confidence | 2, 3e, 7.7 |
| A5 Death reasons only from primary sources | Extra B |
| A6 / C4 Niche eval set | 7.4 |
| B1 / C7 Discovery loop and page finder, with trajectory evals | 3 (1a, 3a), 5.3, 7.6 |
| B2 Model choice by experiment | 5.7 |
| B3 Rate-limited LLM client, single key, limits measured first | 5.6, 10 (Phase 1) |
| B4 Toggles, location pricing, A/B tests, reader chain in Phase 1 | 3b, 3c, Stage 4, 10 (Phase 1) |
| B5 Feature checklist instead of feature-count chart | Pause, 3d |
| B6 Map from measured fields | Extra A |
| B7 Status from several signals | 1c |
| B8 Rebrands, products vs. companies, parent companies | 1b, 4 |
| B9 Global competitors and project links; fetch once | 4, Stage 4 |
| B10 IDs-only state, storage estimate, retention | 4, 5.5 |
| B11 Plumbing cost; sign-in | 6, Extra C |
| B12 Cost per competitor, rate limits as the constraint | 15 |
| C1 Answer-key circularity | 7.3, 7.11 |
| C2 Dated answer keys, status checked by hand | 7.3 |
| C3 Pass/fail judge, second labeler, kappa | 7.7 |
| C5 Variance-aware CI gate | 7.12 |
| C6 Wayback snapshot checks and timing windows | 7.8 (now part of the dataset's known-changes eval) |
| D1–D3 Scope, estimates, decisions | 10, 14 |
| D4 Resume and talking points | 12 |
