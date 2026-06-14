"""Quick sanity check — run each node in isolation before wiring the graph."""
import json
from dotenv import load_dotenv
load_dotenv()

from backend.agent.nodes import parse_pitch, vc_agent, cto_agent, customer_agent, competitor_agent, rebuttal_round, judge

state = {
    "pitch": "An app that uses AI to write breakup texts for you",
    "severity": "brutal",
    "parsed_pitch": {},
    "vc_roast": "",
    "cto_roast": "",
    "customer_roast": "",
    "competitor_roast": "",
    "competitor_data": "",
    "rebuttals": [],
    "investment_memo": "",
    "final_score": 0.0,
}

print("=== PARSE ===")
state.update(parse_pitch(state))
print(json.dumps(state["parsed_pitch"], indent=2))

print("\n=== VC ===")
state.update(vc_agent(state))
print(state["vc_roast"][:300], "...")

print("\n=== CTO ===")
state.update(cto_agent(state))
print(state["cto_roast"][:300], "...")

print("\n=== CUSTOMER ===")
state.update(customer_agent(state))
print(state["customer_roast"][:300], "...")

print("\n=== COMPETITOR ===")
state.update(competitor_agent(state))
print(state["competitor_roast"][:300], "...")

print("\n=== REBUTTALS ===")
state.update(rebuttal_round(state))
print(json.dumps(state["rebuttals"], indent=2))

print("\n=== JUDGE ===")
state.update(judge(state))
print(state["investment_memo"])
print(f"\nFinal score: {state['final_score']}/10")
