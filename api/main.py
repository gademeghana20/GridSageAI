"""GridSage AI - read-only REST API.

Run from the repo root:  uvicorn api.main:app --port 8100     (docs at http://localhost:8100/docs)
Data endpoints call the same fixed, read-only tools the AI analyst uses (no free-form SQL anywhere).
POST /ask needs Anthropic credentials in the environment (e.g. ANTHROPIC_API_KEY); without them it returns 503.
"""
import os
import sys
import time
from collections import deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:  # local development: read ANTHROPIC_API_KEY etc. from .env (git-ignored); hosting platforms set real env vars
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from analyst.tools import ToolError, run_tool  # noqa: E402

app = FastAPI(title="GridSage AI API", version="0.1.0",
              description="Read-only access to German electricity demand analytics (2015 - Sep 2020): "
                          "daily and period statistics, KPIs, forecast back-tests, anomalies, and an AI analyst.")

from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

# Browsers may call this API only from these origins (the React site). Comma-separated; set in production.
CORS_ORIGINS = [o.strip() for o in os.environ.get(
    "GRIDSAGE_CORS_ORIGINS", "http://localhost:5173,http://localhost:4173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

ASK_LIMIT_PER_MIN = int(os.environ.get("GRIDSAGE_ASK_LIMIT_PER_MIN", "10"))
# Cost guard for a public deployment: total AI questions per UTC day across all visitors (0 = AI off).
# Kept in memory, so it resets when the server restarts; the Anthropic Console spend limit is the hard backstop.
DAILY_AI_LIMIT = int(os.environ.get("GRIDSAGE_DAILY_AI_LIMIT", "100"))
_ask_times: deque = deque()
_daily = {"day": "", "count": 0}


def _run(name: str, **args):
    try:
        return run_tool(name, args)
    except ToolError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))}


@app.get("/dataset")
def dataset():
    return _run("dataset_info")


@app.get("/day/{day}")
def day(day: str):
    return _run("day_summary", day=day)


@app.get("/period")
def period(start_date: str, end_date: str):
    return _run("period_summary", start_date=start_date, end_date=end_date)


@app.get("/compare")
def compare(a_start: str, a_end: str, b_start: str, b_end: str):
    return _run("compare_periods", a_start=a_start, a_end=a_end, b_start=b_start, b_end=b_end)


@app.get("/profile")
def profile(start_date: str, end_date: str):
    return _run("hourly_profile", start_date=start_date, end_date=end_date)


@app.get("/kpis")
def kpis(year: int | None = None):
    return _run("yearly_kpis", year=year)


@app.get("/forecast/accuracy")
def forecast(test_period: str = "test_2019", month: int | None = None):
    return _run("forecast_accuracy", test_period=test_period, month=month)


@app.get("/anomalies")
def anomalies(start_date: str, end_date: str, method: str | None = None, only_unexplained: bool = False):
    return _run("list_anomalies", start_date=start_date, end_date=end_date, method=method, only_unexplained=only_unexplained)


@app.get("/top-days")
def top(metric: str = "peak_load", order: str = "highest", year: int | None = None, n: int = Query(5)):
    return _run("top_days", metric=metric, order=order, year=year, n=n)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    history: list[dict] = Field(default_factory=list, max_length=20)


@app.post("/ask")
def ask(req: AskRequest):
    if not health()["ai_configured"]:
        raise HTTPException(status_code=503, detail="AI analyst not configured: set ANTHROPIC_API_KEY on the server.")
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    if _daily["day"] != today:
        _daily.update(day=today, count=0)
    if _daily["count"] >= DAILY_AI_LIMIT:
        raise HTTPException(status_code=429, detail="The analyst has reached today's question limit. Please try again tomorrow.")
    while _ask_times and now - _ask_times[0] > 60:
        _ask_times.popleft()
    if len(_ask_times) >= ASK_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Too many questions; try again in a minute.")
    _ask_times.append(now)
    _daily["count"] += 1
    history = [{"role": m["role"], "content": str(m["content"])} for m in req.history
               if m.get("role") in ("user", "assistant") and m.get("content")]
    from analyst.analyst import EnergyAnalyst
    import anthropic
    try:
        a = EnergyAnalyst().ask(req.question, history=history)
    except anthropic.AuthenticationError:
        raise HTTPException(status_code=503, detail="AI analyst credentials were rejected.")
    except anthropic.RateLimitError:
        raise HTTPException(status_code=429, detail="AI service is busy; try again shortly.")
    except anthropic.APIConnectionError:
        raise HTTPException(status_code=502, detail="Could not reach the AI service.")
    except anthropic.APIStatusError as e:
        raise HTTPException(status_code=502, detail=f"AI service error ({e.status_code}).")
    return {"answer": a.text, "ok": a.ok, "model": a.model, "stop_reason": a.stop_reason, "rounds": a.rounds,
            "tool_calls": [{"name": c.name, "arguments": c.arguments, "error": c.error} for c in a.tool_calls],
            "usage": {"input_tokens": a.input_tokens, "output_tokens": a.output_tokens, "cache_read_tokens": a.cache_read_tokens}}
