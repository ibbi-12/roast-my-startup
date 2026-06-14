# 🔥 RoastMyStartup

A multi-agent AI system that tears apart your startup pitch from five expert perspectives and delivers a scored investment verdict in real time.

---

## What it does

Submit a one-sentence startup pitch. Choose your severity level. Watch five AI agents rip it apart:

- **VC Agent** — attacks your market size, revenue model, and moat
- **CTO Agent** — questions technical feasibility and whether "AI-powered" means anything
- **Customer Agent** — plays the skeptical target user who won't bother switching
- **Competitor Analyst** — searches the web for who already does this and why they'd win
- **Judge** — reads all four roasts, synthesizes a structured investment memo, and gives a 1–10 investability score

The rebuttal round is the agentic twist: agents read each other's critiques and argue back before the judge delivers the verdict.

---

## Demo

![RoastMyStartup Demo](https://via.placeholder.com/800x400?text=Add+a+screenshot+or+GIF+here)

---

## Tech Stack

| Layer | Tech |
|---|---|
| Agent orchestration | LangGraph |
| LLM | Groq (Llama 3.3 70B) |
| Web search | Tavily |
| Backend | FastAPI + Server-Sent Events |
| Frontend | Vanilla HTML/CSS/JS |

---

## How it works

```
Browser → FastAPI → LangGraph pipeline → Groq LLM
                                       → Tavily search (competitor agent)
```

LangGraph runs 7 nodes in sequence — each node is one agent. They share a single state object so every agent downstream can read what the previous ones wrote. The frontend connects to a streaming endpoint via `EventSource` and reveals each agent card the moment its node completes, so you watch the roast build in real time.

```
parse_pitch → vc_agent → cto_agent → customer_agent
           → competitor_agent → rebuttal_round → judge
```

---

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/yourusername/roast-my-startup.git
cd roast-my-startup
```

**2. Get API keys**
- Groq: [console.groq.com](https://console.groq.com) — free
- Tavily: [tavily.com](https://tavily.com) — free tier (1000 searches/month)

**3. Create your `.env`**
```bash
cp .env.example .env
# paste your keys into .env
```

**4. Install dependencies**
```bash
cd backend
pip install -r requirements.txt
```

**5. Start the backend**
```bash
uvicorn main:app --reload
```

**6. Open the frontend**

Open `frontend/index.html` directly in your browser. No build step needed.

---

## Project Structure

```
roast-my-startup/
├── backend/
│   ├── agent/
│   │   ├── state.py       # shared state definition
│   │   ├── nodes.py       # all 7 agent functions
│   │   ├── graph.py       # LangGraph wiring
│   │   └── prompts.py     # all system prompts
│   └── main.py            # FastAPI app with SSE streaming
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── .env.example
└── requirements.txt
```

---

## Built with

- [LangGraph](https://github.com/langchain-ai/langgraph) — multi-agent orchestration
- [Groq](https://groq.com) — fast LLM inference
- [Tavily](https://tavily.com) — real-time web search for AI agents
- [FastAPI](https://fastapi.tiangolo.com) — async Python backend
