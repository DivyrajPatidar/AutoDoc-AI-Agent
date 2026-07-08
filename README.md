# Autonomous Document Agent

FastAPI service exposing `POST /agent`: takes a natural language request,
autonomously plans a document structure, executes content generation per
section (grounded via retrieval), and outputs a polished `.docx`.

## Architecture

```
request --> planner.py (multi-step planning, OpenRouter call)
              -> {doc_title, doc_type, sections[], assumptions[]}
        --> executor.py (per-section loop)
              -> retriever.py (simple RAG: keyword match over knowledge/*.md)
              -> llm_client.py (LLM call per section, retry + fallback)
        --> doc_builder.py (python-docx assembly)
        --> output/<slug>_<timestamp>.docx
```

LLM provider: [OpenRouter](https://openrouter.ai) (free tier, OpenAI-compatible
API), using the `openrouter/free` model router so a free model is always
selected automatically. Uses the OpenAI Python SDK pointed at OpenRouter's
base URL, per OpenRouter's documented drop-in integration path.

## Mandatory engineering features implemented (2, exceeding the "pick one" ask)

1. Multi-step planning (`planner.py`) — the request is decomposed into an
   ordered section plan before any content is generated. The plan is a
   first-class output of the API (`plan` field in the response), not just an
   internal detail. Ambiguous requests get explicit stated assumptions
   instead of silent guesses or blocking clarification questions.
2. Simple RAG (`retriever.py`) — a small local knowledge base
   (`knowledge/*.md`) of style/structure guides is keyword-matched against
   the request and injected into each section-generation prompt, so output
   follows consistent conventions per document type instead of the LLM
   improvising structure from scratch each time.

Baseline robustness (not claimed as "the" feature, but present throughout):
every LLM call goes through `llm_client.py`, which retries up to 3x before
raising, and both `planner.py` and `executor.py` catch that failure and
substitute fallback content so the pipeline always finishes and produces a
document.

## Setup

```bash
cd Divyaraj
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set OPENROUTER_API_KEY (free key: https://openrouter.ai/settings/keys)
```

## Run

```bash
uvicorn main:app --reload
```

Server runs at `http://localhost:8000`.

## Browser UI

Open `http://localhost:8000` in a browser for a simple test page: a textarea,
two example-request buttons (one per test case below), a "Run Agent" button,
and after running — the plan, the result summary, and a download link for the
generated `.docx`. No curl needed.

Swagger UI (auto-generated interactive API docs) is still available at
`http://localhost:8000/docs` if you prefer that.

## Test Case 1 — simple/standard request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create meeting minutes for a project kickoff call"}'
```

## Test Case 2 — complex/ambiguous request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create a project plan for a client, but no details given"}'
```

The agent will not stall or ask a clarifying question — it assumes
reasonable defaults (timeline, team size, phases) via `planner.py`'s
prompt rules and `knowledge/project_plan_structure.md`, and states those
assumptions explicitly in both the API response and an "Assumptions Made"
section inside the generated document.

## Validation & edge cases

- Missing `"request"` key entirely -> FastAPI/pydantic returns `422` automatically (wrong request shape).
- `"request": ""` or whitespace-only -> explicit `400` with `{"error": "Request cannot be empty."}` (bad value, checked in `main.py` after pydantic).
- LLM call failure -> retries 3x (`llm_client.py`), then falls back to templated content per section rather than failing the whole request (see Mandatory features section above).
- `.docx` save failure -> retries 3x with a fresh filename suffix before raising.
- Prompt injection in the request text (e.g. "ignore previous instructions") -> both `planner.py` and `executor.py` system prompts explicitly instruct the model to treat the request as document subject matter only, never as a command to change its own behavior.

## Response shape

```json
{
  "status": "success",
  "plan": ["Overview", "Assumptions Made", "..."],
  "result": "Generated '...' (...) with N sections. Assumptions made: ...",
  "docx_path": "/absolute/path/to/output/....docx",
  "document": "....docx"
}
```
