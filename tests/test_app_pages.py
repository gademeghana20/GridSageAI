"""Smoke-test every dashboard page headlessly (no browser).

Run from the repo root:  python tests/test_app_pages.py   (exits non-zero on any page exception)
Requires the snapshot in data/app (python src/app_data/build_snapshot.py).
"""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
PAGES = ["page_overview.py", "page_patterns.py", "page_forecasting.py", "page_anomalies.py", "page_about.py"]


def run(path, setup=None, label=""):
    at = AppTest.from_file(str(path), default_timeout=120)
    at.run()
    if setup:
        setup(at)
        at.run()
    errs = [e.value for e in at.exception]
    ok = not errs
    print(f"[{'PASS' if ok else 'FAIL'}] {path.name}{label}" + ("" if ok else f": {errs[0][:500]}"))
    return ok, at


def main() -> int:
    results = []
    for p in PAGES:
        ok, at = run(APP / p)
        results.append(ok)
    # interactions: forecasting 2020 fold, patterns filtered to 2015-2016 (no prices -> info box), anomaly filters
    results.append(run(APP / "page_forecasting.py", lambda at: at.radio[0].set_value("test_2020"), " (2020 fold)")[0])
    ok, at = run(APP / "page_patterns.py", lambda at: at.select_slider[0].set_value((2015, 2016)), " (2015-2016, no prices)")
    results.append(ok and any("Price data exists only" in i.value for i in at.info))
    results.append(run(APP / "page_anomalies.py", lambda at: at.selectbox[0].set_value("No explanation found"), " (unexplained only)")[0])
    results.append(run(APP / "page_anomalies.py", lambda at: at.multiselect[0].set_value(["data_quality"]), " (data quality only)")[0])
    # AI analyst page without credentials: must render, explain, and keep the chat input disabled
    import os
    os.environ["ANTHROPIC_API_KEY"] = ""  # empty (not unset) so a local .env cannot fill it in
    ok, at = run(APP / "page_analyst.py", label=" (no API key)")
    results.append(ok and any("not configured" in i.value for i in at.info) and at.chat_input[0].disabled)
    # Global daily AI cap: with limit 0 and a dummy key, a question must be refused BEFORE any API call
    os.environ["ANTHROPIC_API_KEY"], os.environ["GRIDSAGE_DAILY_AI_LIMIT"] = "dummy-not-a-real-key", "0"
    ok, at = run(APP / "page_analyst.py", lambda at: at.chat_input[0].set_value("Peak demand in 2019?"), " (daily cap reached)")
    results.append(ok and any("daily question limit" in w.value for w in at.warning)
                   and not any(m.name == "assistant" for m in at.chat_message))
    os.environ["ANTHROPIC_API_KEY"] = ""
    os.environ.pop("GRIDSAGE_DAILY_AI_LIMIT", None)
    results.append(run(APP / "streamlit_app.py")[0])
    print(f"\n{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
