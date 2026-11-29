import os
import sys
from pathlib import Path

import streamlit as st

from lib_data import require_snapshot

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:  # local development: read ANTHROPIC_API_KEY from .env (git-ignored)
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from analyst.analyst import EnergyAnalyst  # noqa: E402

require_snapshot()
MAX_QUESTIONS_PER_SESSION = 20
EXAMPLES = ["Why was demand so low on 20 June 2019?",
            "How did April 2020 compare with April 2019?",
            "Which day had the highest peak demand, and when?",
            "How accurate was the GridSage forecast in 2019 compared with ENTSO-E?",
            "What anomalies were found in September 2015?"]
TOOL_LABELS = {"dataset_info": "Dataset facts", "day_summary": "Day summary", "period_summary": "Period statistics",
               "compare_periods": "Period comparison", "hourly_profile": "Hourly profile", "yearly_kpis": "Yearly KPIs",
               "forecast_accuracy": "Forecast accuracy", "list_anomalies": "Anomaly events", "top_days": "Top days"}


def daily_limit() -> int:
    """Max AI questions per UTC day across ALL visitors (protects the API bill on a public site)."""
    v = os.environ.get("GRIDSAGE_DAILY_AI_LIMIT")
    if v is None:
        try:
            v = st.secrets.get("GRIDSAGE_DAILY_AI_LIMIT")
        except Exception:
            v = None
    try:
        return max(0, int(v)) if v is not None else 100
    except ValueError:
        return 100


@st.cache_resource
def _global_counter() -> dict:
    # shared by every session in this server process; resets at UTC midnight or on app restart
    return {"day": None, "count": 0}


def try_reserve_question() -> bool:
    import datetime as _dt
    c = _global_counter()
    today = _dt.datetime.now(_dt.timezone.utc).date()
    if c["day"] != today:
        c["day"], c["count"] = today, 0
    if c["count"] >= daily_limit():
        return False
    c["count"] += 1
    return True


def configured() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    try:  # Streamlit Cloud: key stored in app secrets
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        key = None
    if key:
        os.environ["ANTHROPIC_API_KEY"] = key
        return True
    return False


st.title("Ask the AI Energy Analyst")
st.caption("Ask in plain English. The analyst can only look up data through fixed, read-only tools over this project's "
           "dataset (Germany, 2015 - Sep 2020) and must ground every number in those lookups. Answers can still contain "
           "mistakes - check the data used, shown under each answer.")

ok = configured()
if not ok:
    st.info("The AI analyst is not configured yet: an Anthropic API key is needed (environment variable "
            "`ANTHROPIC_API_KEY`, or `ANTHROPIC_API_KEY` in Streamlit secrets). The rest of the dashboard works without it.",
            icon=":material/key:")

st.session_state.setdefault("chat", [])
st.session_state.setdefault("n_questions", 0)


def show_tool_calls(calls):
    if not calls:
        return
    with st.expander(f"Data used ({len(calls)} lookup{'s' if len(calls) != 1 else ''})"):
        for c in calls:
            args = ", ".join(f"{k}={v}" for k, v in c["arguments"].items() if v is not None) or "-"
            st.markdown(f"**{TOOL_LABELS.get(c['name'], c['name'])}** ({args})" + (f"  \n:red[Error: {c['error']}]" if c["error"] else ""))
            if c.get("result") is not None:
                st.json(c["result"], expanded=False)


for m in st.session_state.chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        show_tool_calls(m.get("tool_calls"))

if not st.session_state.chat:
    st.markdown("**Try one of these:**")
    for q in EXAMPLES:
        if st.button(q, disabled=not ok, icon=":material/arrow_forward:"):
            st.session_state.pending = q
            st.rerun()

limit_hit = st.session_state.n_questions >= MAX_QUESTIONS_PER_SESSION
typed = st.chat_input("Ask about demand, wind and solar, prices, forecasts or anomalies...", disabled=not ok or limit_hit,
                      max_chars=1000)
question = typed or st.session_state.pop("pending", None)
if limit_hit:
    st.caption(f"Question limit for this session reached ({MAX_QUESTIONS_PER_SESSION}).")

if question and ok and not limit_hit and not try_reserve_question():
    st.warning("The AI analyst has reached its daily question limit for this demo. Please try again tomorrow - "
               "the rest of the dashboard is fully available.", icon=":material/hourglass_empty:")
    question = None

if question and ok and not limit_hit:
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.chat][-10:]
    st.session_state.chat.append({"role": "user", "content": question})
    st.session_state.n_questions += 1
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Looking up the data..."):
            try:
                a = EnergyAnalyst().ask(question, history=history)
                text = a.text
                calls = [{"name": c.name, "arguments": c.arguments, "error": c.error, "result": c.result} for c in a.tool_calls]
            except Exception as e:  # authentication, rate limit, network: show a friendly message, keep the app alive
                text, calls = f"Sorry, the AI service could not answer right now ({type(e).__name__}).", []
        st.markdown(text)
        show_tool_calls(calls)
    st.session_state.chat.append({"role": "assistant", "content": text, "tool_calls": calls})

if st.session_state.chat and st.button("Clear conversation", icon=":material/delete:"):
    st.session_state.chat = []
    st.rerun()
