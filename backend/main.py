import json
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from agent.graph import roast_graph
from agent.state import RoastState

app = FastAPI(title="RoastMyStartup API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

NODE_LABELS = {
    "parse_pitch": "Parsing pitch...",
    "vc_agent": "VC Agent",
    "cto_agent": "CTO Agent",
    "customer_agent": "Customer Agent",
    "competitor_agent": "Competitor Analyst",
    "rebuttal_round": "Rebuttal Round",
    "judge": "Judge",
}

# Keys each node writes to state — used to extract incremental output
NODE_OUTPUT_KEYS = {
    "parse_pitch": ["parsed_pitch"],
    "vc_agent": ["vc_roast"],
    "cto_agent": ["cto_roast"],
    "customer_agent": ["customer_roast"],
    "competitor_agent": ["competitor_roast", "competitor_data"],
    "rebuttal_round": ["rebuttals"],
    "judge": ["investment_memo", "final_score"],
}


class RoastRequest(BaseModel):
    pitch: str
    severity: str = "medium"


@app.post("/roast")
async def roast(req: RoastRequest):
    initial_state: RoastState = {
        "pitch": req.pitch,
        "severity": req.severity,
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
    result = roast_graph.invoke(initial_state)
    return result


async def _stream_roast(pitch: str, severity: str) -> AsyncGenerator[str, None]:
    initial_state: RoastState = {
        "pitch": pitch,
        "severity": severity,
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

    # LangGraph stream emits one event per node completion
    for event in roast_graph.stream(initial_state):
        for node_name, node_output in event.items():
            payload = {
                "node": node_name,
                "label": NODE_LABELS.get(node_name, node_name),
                "data": {k: node_output[k] for k in NODE_OUTPUT_KEYS.get(node_name, []) if k in node_output},
            }
            yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(0)  # yield control to the event loop

    yield "data: {\"node\": \"done\", \"label\": \"Done\"}\n\n"


@app.get("/roast/stream")
async def roast_stream(
    pitch: str = Query(...),
    severity: str = Query("medium"),
):
    return StreamingResponse(
        _stream_roast(pitch, severity),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
