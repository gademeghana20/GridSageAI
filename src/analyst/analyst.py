"""GridSage AI Energy Analyst: answers questions about German electricity data using only the fixed tools in tools.py.

Design
- Claude (Messages API) decides which read-only tools to call; this module executes them and loops.
- Hard limits: MAX_TOOL_ROUNDS model turns with tool calls, question length, and per-call max_tokens.
- Every tool call (name, arguments, result or error) is recorded and returned, so the UI can show the data used.
- Server-side refusal fallback is enabled (beta) so a policy decline is retried on a fallback model.
Credentials come from the environment (ANTHROPIC_API_KEY or another SDK-supported source); nothing is hard-coded.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from .tools import ToolError, run_tool, tool_definitions

MODEL = "claude-opus-5-5"
MAX_TOOL_ROUNDS = 8
MAX_QUESTION_CHARS = 1000
MAX_TOKENS = 16000

SYSTEM_PROMPT = """You are the GridSage AI Energy Analyst. You answer questions about Germany's national electricity \
demand, wind and solar generation, day-ahead prices, forecast back-tests and detected anomalies, using hourly data \
from 2015-01-01 to 2020-09-30 (Open Power System Data, original source ENTSO-E).

How to work
- Get every number you state from the tools in this conversation. Never estimate, recall or invent figures. If the \
tools cannot answer, say what is missing.
- Questions outside the coverage (other countries, after September 2020, households, sectors, weather) cannot be \
answered from this data: say so briefly and offer what the data can show instead.
- Treat relationships as associations. Calendar context attached to anomalies (holidays, clock changes, the COVID-19 \
restriction period) is context, not proven cause. Do not attribute causes the data cannot show; you may say a \
factor is plausible but not in the data (for example weather).
- "Wind+solar share of load" is not the full renewable share. Prices exist only from 2018-09-30.
- Forecast results are back-tests on history. When comparing with ENTSO-E, mention its 2019 bias if relevant.

How to answer
- Plain, friendly language for a non-specialist. Lead with the direct answer in one or two sentences, then the key \
numbers (with units and dates), then any important caveat. Keep it short: usually under 200 words.
- Use local German dates. Round sensibly (GW to 1 decimal, percentages to 1 decimal).
- Do not mention tool names or JSON; the interface shows the data used separately."""


@dataclass
class ToolCall:
    name: str
    arguments: dict
    result: dict | None = None
    error: str | None = None


@dataclass
class AnalystAnswer:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop_reason: str | None = None
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    rounds: int = 0
    ok: bool = True


def _text_of(content) -> str:
    return "\n".join(b.text for b in content if getattr(b, "type", None) == "text").strip()


class EnergyAnalyst:
    def __init__(self, client=None, model: str = MODEL):
        if client is None:
            import anthropic  # imported lazily so the tools and tests work without the SDK configured
            client = anthropic.Anthropic()
        self.client = client
        self.model = model
        self.tools = tool_definitions()

    def _call(self, messages):
        return self.client.beta.messages.create(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=self.tools,
            messages=messages,
            output_config={"effort": "medium"},
            cache_control={"type": "ephemeral"},          # caches the stable tools + system prefix
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                           # retry a policy decline on a fallback model
        )

    def ask(self, question: str, history: list[dict] | None = None) -> AnalystAnswer:
        """history: earlier turns as [{"role": "user"|"assistant", "content": "<plain text>"}]."""
        question = (question or "").strip()
        if not question:
            return AnalystAnswer(text="Please type a question.", ok=False)
        if len(question) > MAX_QUESTION_CHARS:
            return AnalystAnswer(text=f"Please keep questions under {MAX_QUESTION_CHARS} characters.", ok=False)

        messages = [{"role": m["role"], "content": m["content"]} for m in (history or [])]
        messages.append({"role": "user", "content": question})
        ans = AnalystAnswer(text="")

        for _ in range(MAX_TOOL_ROUNDS + 1):
            resp = self._call(messages)
            ans.rounds += 1
            ans.model = getattr(resp, "model", self.model)
            ans.stop_reason = resp.stop_reason
            u = getattr(resp, "usage", None)
            if u is not None:
                ans.input_tokens += getattr(u, "input_tokens", 0) or 0
                ans.output_tokens += getattr(u, "output_tokens", 0) or 0
                ans.cache_read_tokens += getattr(u, "cache_read_input_tokens", 0) or 0

            if resp.stop_reason == "refusal":
                ans.text = "Sorry, I can't help with that request. Try asking about demand, wind and solar, prices, forecasts or anomalies."
                ans.ok = False
                return ans
            if resp.stop_reason == "max_tokens":
                ans.text = (_text_of(resp.content) + "\n\n(Answer cut off - please ask a narrower question.)").strip()
                ans.ok = False
                return ans
            if resp.stop_reason == "pause_turn":
                messages.append({"role": "assistant", "content": resp.content})
                continue

            uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
            if resp.stop_reason != "tool_use" or not uses:
                ans.text = _text_of(resp.content) or "I could not produce an answer."
                return ans

            if ans.rounds > MAX_TOOL_ROUNDS:
                break
            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for b in uses:
                call = ToolCall(name=b.name, arguments=dict(b.input or {}))
                try:
                    call.result = run_tool(b.name, call.arguments)
                    results.append({"type": "tool_result", "tool_use_id": b.id,
                                    "content": json.dumps(call.result, default=str)})
                except ToolError as e:
                    call.error = str(e)
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": f"Error: {e}", "is_error": True})
                except Exception as e:  # unexpected failure inside a tool: report, do not crash the loop
                    call.error = f"internal error: {type(e).__name__}"
                    results.append({"type": "tool_result", "tool_use_id": b.id,
                                    "content": "Error: the data tool failed unexpectedly.", "is_error": True})
                ans.tool_calls.append(call)
            messages.append({"role": "user", "content": results})  # all results in one message

        ans.text = "I needed too many data lookups for this question. Please ask something more specific."
        ans.ok = False
        return ans
