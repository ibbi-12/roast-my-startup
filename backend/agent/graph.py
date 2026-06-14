from langgraph.graph import StateGraph, END

from .state import RoastState
from .nodes import (
    parse_pitch,
    vc_agent,
    cto_agent,
    customer_agent,
    competitor_agent,
    rebuttal_round,
    judge,
)

_graph = StateGraph(RoastState)

_graph.add_node("parse_pitch", parse_pitch)
_graph.add_node("vc_agent", vc_agent)
_graph.add_node("cto_agent", cto_agent)
_graph.add_node("customer_agent", customer_agent)
_graph.add_node("competitor_agent", competitor_agent)
_graph.add_node("rebuttal_round", rebuttal_round)
_graph.add_node("judge", judge)

_graph.set_entry_point("parse_pitch")
_graph.add_edge("parse_pitch", "vc_agent")
_graph.add_edge("vc_agent", "cto_agent")
_graph.add_edge("cto_agent", "customer_agent")
_graph.add_edge("customer_agent", "competitor_agent")
_graph.add_edge("competitor_agent", "rebuttal_round")
_graph.add_edge("rebuttal_round", "judge")
_graph.add_edge("judge", END)

roast_graph = _graph.compile()
