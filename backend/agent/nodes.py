import json
import os
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from tavily import TavilyClient

from .state import RoastState
from .prompts import (
    SEVERITY_INSTRUCTIONS,
    PARSER_PROMPT,
    VC_PROMPT,
    CTO_PROMPT,
    CUSTOMER_PROMPT,
    COMPETITOR_PROMPT,
    REBUTTAL_PROMPT,
    JUDGE_PROMPT,
)

_llm = None
_tavily = None


def get_llm():
    global _llm
    if _llm is None:
        _llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.8,
            api_key=os.environ["GROQ_API_KEY"],
        )
    return _llm


def get_tavily():
    global _tavily
    if _tavily is None:
        _tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return _tavily


def _call_llm(system: str, user: str) -> str:
    llm = get_llm()
    response = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    return response.content.strip()


def parse_pitch(state: RoastState) -> dict:
    pitch = state["pitch"]
    raw = _call_llm(
        PARSER_PROMPT,
        f"Parse this startup pitch: {pitch}",
    )
    # Strip markdown code fences if the model wraps in ```json
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1]
        cleaned = cleaned.rsplit("```", 1)[0]
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = {
            "idea": pitch,
            "market": "unclear",
            "revenue_model": "unclear",
            "target_user": "unclear",
            "bold_claims": [],
        }
    return {"parsed_pitch": parsed}


def vc_agent(state: RoastState) -> dict:
    severity = SEVERITY_INSTRUCTIONS[state["severity"]]
    prompt = VC_PROMPT.format(severity_instruction=severity)
    parsed = json.dumps(state["parsed_pitch"], indent=2)
    roast = _call_llm(
        prompt,
        f"Original pitch: {state['pitch']}\n\nParsed details:\n{parsed}",
    )
    return {"vc_roast": roast}


def cto_agent(state: RoastState) -> dict:
    severity = SEVERITY_INSTRUCTIONS[state["severity"]]
    prompt = CTO_PROMPT.format(severity_instruction=severity)
    parsed = json.dumps(state["parsed_pitch"], indent=2)
    roast = _call_llm(
        prompt,
        f"Original pitch: {state['pitch']}\n\nParsed details:\n{parsed}",
    )
    return {"cto_roast": roast}


def customer_agent(state: RoastState) -> dict:
    severity = SEVERITY_INSTRUCTIONS[state["severity"]]
    prompt = CUSTOMER_PROMPT.format(severity_instruction=severity)
    parsed = json.dumps(state["parsed_pitch"], indent=2)
    roast = _call_llm(
        prompt,
        f"Original pitch: {state['pitch']}\n\nParsed details:\n{parsed}",
    )
    return {"customer_roast": roast}


def competitor_agent(state: RoastState) -> dict:
    parsed = state["parsed_pitch"]
    market = parsed.get("market", "")
    idea = parsed.get("idea", state["pitch"])

    # Real competitor research via Tavily
    query = f"startups companies {idea} {market} competitors funding 2024"
    try:
        results = get_tavily().search(query=query, max_results=5)
        competitor_data = "\n\n".join(
            f"- {r['title']}: {r['content'][:300]}"
            for r in results.get("results", [])
        )
    except Exception:
        competitor_data = "No live search results available."

    severity = SEVERITY_INSTRUCTIONS[state["severity"]]
    prompt = COMPETITOR_PROMPT.format(
        severity_instruction=severity,
        competitor_data=competitor_data,
    )
    roast = _call_llm(
        prompt,
        f"Original pitch: {state['pitch']}\n\nParsed details:\n{json.dumps(parsed, indent=2)}",
    )
    return {"competitor_roast": roast, "competitor_data": competitor_data}


def rebuttal_round(state: RoastState) -> dict:
    prompt = REBUTTAL_PROMPT.format(
        vc_roast=state["vc_roast"],
        cto_roast=state["cto_roast"],
        customer_roast=state["customer_roast"],
        competitor_roast=state["competitor_roast"],
    )
    raw = _call_llm(prompt, "Generate the rebuttal exchange now.")
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1]
        cleaned = cleaned.rsplit("```", 1)[0]
    try:
        rebuttals = json.loads(cleaned)
    except json.JSONDecodeError:
        rebuttals = [{"agent": "Panel", "target": "All", "rebuttal": cleaned}]
    return {"rebuttals": rebuttals}


def judge(state: RoastState) -> dict:
    severity = SEVERITY_INSTRUCTIONS[state["severity"]]
    prompt = JUDGE_PROMPT.format(
        severity_instruction=severity,
        pitch=state["pitch"],
        parsed_pitch=json.dumps(state["parsed_pitch"], indent=2),
        vc_roast=state["vc_roast"],
        cto_roast=state["cto_roast"],
        customer_roast=state["customer_roast"],
        competitor_roast=state["competitor_roast"],
        rebuttals=json.dumps(state["rebuttals"], indent=2),
    )
    memo = _call_llm(prompt, "Write the investment memo and final verdict now.")

    # Extract the numeric score from the memo text
    score = 5.0
    for line in memo.splitlines():
        if "Investability Score:" in line or "Score:" in line:
            parts = line.split(":")[-1].strip().split("/")
            try:
                score = float(parts[0].strip())
            except (ValueError, IndexError):
                pass
            break

    return {"investment_memo": memo, "final_score": score}
