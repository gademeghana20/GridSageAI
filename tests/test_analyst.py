"""Tests for the AI Energy Analyst without calling the paid API.

Run from the repo root:  python tests/test_analyst.py   (exits non-zero on failure)
1. Loop mechanics with a scripted fake Claude client (tool round-trip, errors, refusal, cap, request shape).
2. Tool argument validation.
3. Tool numbers vs the SQL database (independent source), skipped if LocalDB is unavailable.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analyst.analyst import MAX_TOOL_ROUNDS, EnergyAnalyst  # noqa: E402
from analyst.tools import ToolError, run_tool  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def tool_use(id_, name, args):
    return NS(type="tool_use", id=id_, name=name, input=args)


def text(t):
    return NS(type="text", text=t)


def resp(content, stop):
    return NS(content=content, stop_reason=stop, model="claude-opus-5-5",
              usage=NS(input_tokens=100, output_tokens=20, cache_read_input_tokens=0))


class FakeClient:
    """Mimics client.beta.messages.create; returns scripted responses and records every request."""
    def __init__(self, script):
        self.script, self.requests = list(script), []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.requests.append(json.loads(json.dumps(kw, default=lambda o: o.__dict__)))
        return self.script.pop(0)


def test_loop():
    # 1. normal round trip: one tool call, then a final answer
    fc = FakeClient([resp([text("Let me check."), tool_use("t1", "day_summary", {"day": "2019-06-20"})], "tool_use"),
                     resp([text("Demand was 14% below expected on Corpus Christi.")], "end_turn")])
    a = EnergyAnalyst(client=fc).ask("Why was demand low on 20 June 2019?")
    r0, r1 = fc.requests
    check("final text returned", a.ok and "Corpus Christi" in a.text)
    check("tool executed with real data", a.tool_calls[0].result["actual_vs_expected_pct"] == -14.0)
    tr = r1["messages"][-1]["content"][0]
    check("tool_result sent back with matching id", tr["type"] == "tool_result" and tr["tool_use_id"] == "t1"
          and json.loads(tr["content"])["date"] == "2019-06-20")
    check("request shape: model, strict tools, fallbacks, no forced tool_choice",
          r0["model"] == "claude-opus-5-5" and all(t["strict"] for t in r0["tools"]) and r0["fallbacks"] == "default"
          and "tool_choice" not in r0 and r0["betas"] == ["server-side-fallback-2026-07-01"])
    check("tools identical across turns (cache-friendly prefix)", r0["tools"] == r1["tools"] and r0["system"] == r1["system"])
    check("usage accumulated", a.input_tokens == 200 and a.rounds == 2)

    # 2. bad arguments -> is_error result, loop continues
    fc = FakeClient([resp([tool_use("t1", "day_summary", {"day": "2021-01-01"})], "tool_use"),
                     resp([text("That date is outside the data (ends 30 Sep 2020).")], "end_turn")])
    a = EnergyAnalyst(client=fc).ask("Demand on 1 Jan 2021?")
    tr = fc.requests[1]["messages"][-1]["content"][0]
    check("out-of-range date returned as is_error", tr.get("is_error") is True and "outside the data coverage" in tr["content"])
    check("error recorded in tool calls", a.tool_calls[0].error is not None and a.ok)

    # 3. unknown tool name
    fc = FakeClient([resp([tool_use("t1", "drop_table", {})], "tool_use"), resp([text("ok")], "end_turn")])
    a = EnergyAnalyst(client=fc).ask("x")
    check("unknown tool rejected", "unknown tool" in a.tool_calls[0].error)

    # 4. parallel tool calls -> all results in ONE user message
    fc = FakeClient([resp([tool_use("a", "yearly_kpis", {"year": 2018}), tool_use("b", "yearly_kpis", {"year": 2019})], "tool_use"),
                     resp([text("done")], "end_turn")])
    EnergyAnalyst(client=fc).ask("Compare 2018 and 2019")
    last = fc.requests[1]["messages"][-1]
    check("parallel results in a single message", last["role"] == "user" and len(last["content"]) == 2)

    # 5. refusal
    fc = FakeClient([resp([], "refusal")])
    a = EnergyAnalyst(client=fc).ask("something disallowed")
    check("refusal handled", not a.ok and a.stop_reason == "refusal")

    # 6. runaway loop capped
    fc = FakeClient([resp([tool_use(f"t{i}", "dataset_info", {})], "tool_use") for i in range(MAX_TOOL_ROUNDS + 2)])
    a = EnergyAnalyst(client=fc).ask("loop forever")
    check("tool rounds capped", not a.ok and len(fc.requests) == MAX_TOOL_ROUNDS + 1, f"({len(fc.requests)} calls)")

    # 7. input guards (no API call made)
    fc = FakeClient([])
    check("empty / overlong question rejected without API call",
          not EnergyAnalyst(client=fc).ask("  ").ok and not EnergyAnalyst(client=fc).ask("x" * 2000).ok and not fc.requests)

    # 8. history passed through
    fc = FakeClient([resp([text("ok")], "end_turn")])
    EnergyAnalyst(client=fc).ask("and in 2020?", history=[{"role": "user", "content": "peak 2019?"},
                                                          {"role": "assistant", "content": "76.3 GW"}])
    check("conversation history forwarded", [m["role"] for m in fc.requests[0]["messages"]] == ["user", "assistant", "user"])


def test_validation():
    bad = [("day_summary", {"day": "2014-12-31"}), ("day_summary", {"day": "20-06-2019"}),
           ("period_summary", {"start_date": "2019-02-01", "end_date": "2019-01-01"}),
           ("yearly_kpis", {"year": 2030}), ("forecast_accuracy", {"test_period": "test_2021", "month": None}),
           ("forecast_accuracy", {"test_period": "test_2020", "month": 11}), ("top_days", {"metric": "x", "order": "highest", "year": None, "n": 3}),
           ("top_days", {"metric": "peak_load", "order": "highest", "year": None, "n": 50}),
           ("list_anomalies", {"start_date": "2019-01-01", "end_date": "2019-12-31", "method": "sql", "only_unexplained": False}),
           ("day_summary", {"day": "2019-06-20", "extra": 1})]
    n_ok = 0
    for name, args in bad:
        try:
            run_tool(name, args)
        except ToolError:
            n_ok += 1
    check("invalid arguments rejected", n_ok == len(bad), f"({n_ok}/{len(bad)})")


def test_vs_sql():
    try:
        import pyodbc
        cn = pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=(localdb)\\MSSQLLocalDB;DATABASE=GridSage;"
                            "Trusted_Connection=yes;TrustServerCertificate=yes", timeout=10)
    except Exception as e:
        print(f"[SKIP] SQL cross-check ({type(e).__name__})")
        return
    cur = cn.cursor()
    d = run_tool("day_summary", {"day": "2017-12-13"})
    s = cur.execute("SELECT avg_load_mw, peak_load_mw FROM dbo.vw_daily_energy WHERE date_local='2017-12-13'").fetchone()
    check("day_summary vs SQL view", abs(d["avg_load_gw"] - float(s[0]) / 1000) < 0.01 and abs(d["peak_load_gw"] - float(s[1]) / 1000) < 0.01)
    p = run_tool("period_summary", {"start_date": "2019-01-01", "end_date": "2019-12-31"})
    s = cur.execute("SELECT AVG(CAST(load_mw AS FLOAT)), SUM(CAST(price_eur_mwh AS FLOAT)*0)+SUM(CASE WHEN price_eur_mwh<0 THEN 1 ELSE 0 END) "
                    "FROM dbo.fact_energy_hourly WHERE YEAR(timestamp_local)=2019").fetchone()
    check("period_summary vs SQL fact table", abs(p["avg_load_gw"] - s[0] / 1000) < 0.01 and p["negative_price_hours"] == int(s[1]))
    f = run_tool("forecast_accuracy", {"test_period": "test_2019", "month": 5})
    gb = next(m for m in f["models"] if m["model"].startswith("GridSage"))
    s = cur.execute("SELECT mape_pct FROM dbo.vw_forecast_accuracy_monthly WHERE fold='test_2019' AND model='gradient_boosting' "
                    "AND [year]=2019 AND [month]=5").fetchone()
    check("monthly forecast MAPE vs SQL view", abs(gb["mape_pct"] - float(s[0])) < 0.01, f"({gb['mape_pct']} vs {float(s[0]):.2f})")
    a = run_tool("list_anomalies", {"start_date": "2015-01-01", "end_date": "2020-09-30", "method": None, "only_unexplained": False})
    s = cur.execute("SELECT COUNT(*) FROM dbo.anomaly_event").fetchone()[0]
    check("anomaly count vs SQL table", a["total_events"] == s, f"({a['total_events']} vs {s})")
    cn.close()


if __name__ == "__main__":
    test_loop()
    test_validation()
    test_vs_sql()
    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)
