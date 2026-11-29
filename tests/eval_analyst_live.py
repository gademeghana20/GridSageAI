"""LIVE check of the AI Energy Analyst against the real Claude API. COSTS MONEY - run only on purpose.

Needs ANTHROPIC_API_KEY (environment or .env). Run from the repo root:
    python tests/eval_analyst_live.py
Each question has facts that must appear in the answer (numbers come from the verified pipeline) and, for
out-of-scope questions, wording that shows the analyst declined instead of inventing. Prints tokens used.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from analyst.analyst import EnergyAnalyst  # noqa: E402

CASES = [
    ("Why was demand so low on 20 June 2019?", [r"14(\.0)?\s?%", r"Corpus Christi"]),
    ("Which day had the highest peak demand in the data, and how high was it?", [r"13 Dec|December 13|2017-12-13", r"77\.5"]),
    ("How much electricity did Germany use in 2019?", [r"490"]),
    ("How accurate was the GridSage forecast in 2019 compared with the official ENTSO-E forecast?", [r"2\.3", r"3\.5"]),
    ("What was Germany's electricity demand in March 2022?", [r"(?i)(not|no|outside|only|until|up to|ends?).{0,80}(2020|data)"]),
    ("What was the weather in Berlin on 20 June 2019?", [r"(?i)(no|not|doesn.t|does not|isn.t).{0,60}weather"]),
]


def main() -> int:
    analyst = EnergyAnalyst()
    passed, tin, tout = 0, 0, 0
    for q, patterns in CASES:
        a = analyst.ask(q)
        tin, tout = tin + a.input_tokens, tout + a.output_tokens
        missing = [p for p in patterns if not re.search(p, a.text)]
        ok = a.ok and not missing
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {q}\n  tools: {[c.name for c in a.tool_calls]}  rounds={a.rounds}"
              + (f"\n  missing: {missing}" if missing else "") + f"\n  answer: {a.text[:400]!r}\n")
    print(f"{passed}/{len(CASES)} passed; tokens in={tin:,} out={tout:,}")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
