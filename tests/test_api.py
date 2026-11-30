"""Tests for the read-only REST API (no paid AI calls).

Run from the repo root:  python tests/test_api.py   (exits non-zero on failure)
"""
import os
import sys
from pathlib import Path

os.environ["ANTHROPIC_API_KEY"] = ""      # empty (not unset) so a local .env cannot fill it in
os.environ["ANTHROPIC_AUTH_TOKEN"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

c = TestClient(app)
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


r = c.get("/health"); check("health", r.status_code == 200 and r.json()["ai_configured"] is False)
r = c.get("/day/2019-06-20"); check("day", r.status_code == 200 and r.json()["actual_vs_expected_pct"] == -14.0)
r = c.get("/day/2021-01-01"); check("day outside coverage -> 422", r.status_code == 422 and "outside" in r.json()["detail"])
r = c.get("/kpis", params={"year": 2019}); check("kpis", r.json()["years"][0]["total_consumption_twh"] == 490.5)
r = c.get("/period", params={"start_date": "2020-04-01", "end_date": "2020-04-30"}); check("period", r.status_code == 200)
r = c.get("/compare", params={"a_start": "2020-04-01", "a_end": "2020-04-30", "b_start": "2019-04-01", "b_end": "2019-04-30"})
check("compare", r.status_code == 200 and "avg_load_gw" in r.json()["differences_a_vs_b"])
r = c.get("/forecast/accuracy", params={"test_period": "test_2019"}); check("forecast", r.json()["models"][1]["mape_pct"] == 2.34)
r = c.get("/anomalies", params={"start_date": "2019-06-01", "end_date": "2019-06-30"}); check("anomalies", r.json()["total_events"] > 0)
r = c.get("/top-days", params={"metric": "peak_load", "n": 1}); check("top days", r.json()["days"][0]["date"] == "2017-12-13")
r = c.get("/top-days", params={"metric": "peak_load", "n": 99}); check("bad n -> 422", r.status_code == 422)
r = c.post("/ask", json={"question": "Why was 20 June 2019 low?"}); check("ask without key -> 503", r.status_code == 503)
r = c.post("/ask", json={"question": ""}); check("empty question -> 422", r.status_code == 422)
r = c.get("/health", headers={"Origin": "http://localhost:5173"})
check("CORS allows the local React site", r.headers.get("access-control-allow-origin") == "http://localhost:5173")
r = c.get("/health", headers={"Origin": "https://evil.example"})
check("CORS rejects unknown origins", "access-control-allow-origin" not in r.headers)
r = c.get("/openapi.json"); check("openapi schema", r.status_code == 200 and "/ask" in r.json()["paths"])

# Daily cost cap: with a (fake) key configured but the cap reached, /ask must refuse before any AI call is made.
import api.main as m  # noqa: E402
os.environ["ANTHROPIC_API_KEY"] = "dummy-not-a-real-key"
m.DAILY_AI_LIMIT = 0
r = c.post("/ask", json={"question": "Peak demand in 2019?"})
check("daily question cap -> 429, no AI call", r.status_code == 429 and "today's question limit" in r.json()["detail"])
os.environ["ANTHROPIC_API_KEY"] = ""
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
