# AI Energy Analyst and REST API (Phase 8)

## What it is
A question-answering assistant for this project's data. A user asks in plain English, for example "Why was demand low on 20 June 2019?". Claude decides which **fixed, read-only data tools** to call. The tools return the numbers, and Claude writes a short, grounded answer. Every lookup (tool, arguments, result) is shown under the answer in the dashboard.

## Architecture
```
Streamlit "Ask the analyst" page ─┐
                                  ├─> src/analyst/analyst.py (Claude tool loop) ─> src/analyst/tools.py ─> data/app/*.parquet
FastAPI POST /ask ────────────────┘
FastAPI GET /day, /period, ... ─────────────────────────────────────────────────────> src/analyst/tools.py
```

**Approved queries only.** The 9 tools in `src/analyst/tools.py` are the only way the model can touch data:
- `dataset_info`
- `day_summary`
- `period_summary`
- `compare_periods`
- `hourly_profile`
- `yearly_kpis`
- `forecast_accuracy`
- `list_anomalies`
- `top_days`

There is no model-generated SQL or code. The tools read the same snapshot as the dashboard, whose numbers are reconciled with the SQL database (see Tests).

**Argument checks:**
- Tool schemas use `strict: true`, with `additionalProperties: false`.
- The tools validate every argument themselves: dates inside 2015-01-01 to 2020-09-30, enumerations, and ranges.
- Invalid arguments go back to the model as an error result, so it can correct itself or explain the problem.

**Model call** (`client.beta.messages.create`):
- Model: `claude-opus-5-5`, effort `medium`, adaptive thinking (default).
- Prompt caching: top-level `cache_control` on the stable tools + system prefix.
- Server-side refusal fallback: beta `server-side-fallback-2026-07-01`, `fallbacks="default"`. If Claude declines on policy grounds, the request is retried on a fallback model.

**System prompt rules:**
- Every number must come from tool results.
- Questions outside the data's coverage (other countries, after September 2020, weather) get a decline instead of a guess.
- No causal claims. Calendar context is presented as context only.
- Short, plain-language answers.

**Limits:**
- At most 8 rounds of tool calls per question.
- Questions up to 1,000 characters.
- `max_tokens` 16,000.
- In the dashboard: 20 questions per session and the last 10 messages of history.
- On the API: a 10 questions per minute rate limit, configurable.

**Failure handling:** refusals, cut-off answers, too many lookups, tool errors and API errors (authentication, rate limit, network) all produce a friendly message. None of them crash the app.

**Why the Messages API with our own loop:** the project's architecture is a FastAPI service with Claude API calls. Our loop gives a hard cap on lookups and a complete record of every lookup to display. Anthropic's hosted Managed Agents would be an alternative for a more autonomous agent, at the cost of beta status and session charges.

## Credentials
Set `ANTHROPIC_API_KEY` using any one of these:
- an environment variable
- a `.env` file in the repo root (git-ignored, see `.env.example`)
- `ANTHROPIC_API_KEY` in Streamlit secrets when deployed

Without a key:
- The dashboard page explains that the analyst is not configured and disables the input.
- `POST /ask` returns 503.
- Everything else keeps working.

## REST API
Run `uvicorn api.main:app --port 8100`. Interactive docs are at `http://127.0.0.1:8100/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | status and whether the AI analyst is configured |
| GET | `/dataset` | source, coverage, units, licence status, limitations |
| GET | `/day/{YYYY-MM-DD}` | one day: load, wind, solar, price, actual vs expected, anomalies |
| GET | `/period?start_date&end_date` | aggregates for a date range |
| GET | `/compare?a_start&a_end&b_start&b_end` | period A vs period B |
| GET | `/profile?start_date&end_date` | average load by hour, weekday and weekend |
| GET | `/kpis?year` | yearly KPIs |
| GET | `/forecast/accuracy?test_period&month` | forecast back-test metrics |
| GET | `/anomalies?start_date&end_date&method&only_unexplained` | anomaly events |
| GET | `/top-days?metric&order&year&n` | ranked days |
| POST | `/ask` `{"question": "...", "history": [...]}` | AI answer plus the list of lookups and token usage |

Invalid input returns 422 with a readable message.

## Tests (no paid calls)
- **`tests/test_analyst.py`**: 19 checks.
  - The loop, run against a scripted fake Claude client:
    - tool round-trip with matching IDs
    - request shape (model, strict tools, fallbacks, no forced `tool_choice`)
    - an identical cacheable prefix across turns
    - error results
    - an unknown tool
    - parallel results sent in one message
    - refusal
    - the round cap
    - input guards
    - history
  - Argument validation (10 bad inputs).
  - Tool numbers against the **SQL database**: day view, fact table, monthly forecast view, anomaly table.
- **`tests/test_api.py`**: 13 endpoint checks, including 422 on bad input and 503 for `/ask` without a key.
- **`tests/test_app_pages.py`**: also covers the analyst page without a key.

## Live check (costs money, run on purpose)
`python tests/eval_analyst_live.py` asks 6 questions:
- 4 factual questions, which must contain the verified figures: Corpus Christi −14%, the 13 Dec 2017 peak of 77.5 GW, 490 TWh in 2019, and forecast errors of 2.3% vs 3.5%.
- 2 out-of-scope questions (2022 data, weather), which must be declined.

It prints the tokens used. **It has not been run yet, because no API key is available.**

## Limitations
- The analyst has not been tested against the live model yet, so its answer quality and real cost are unmeasured until the live check runs.
- It inherits every data limitation: historical Germany-only data, no weather, prices only from Sep 2018, and an unconfirmed licence.
- The rate limits are simple in-process limits, suitable for a demo, not for a public high-traffic service.
