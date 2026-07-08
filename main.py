"""
main.py — FastAPI app exposing POST /agent.

Request:  {"request": "..."}
Response: {"plan": [...], "result": "...", "docx_path": "..."}

End-to-end flow (the "agent"):
  1. planner.create_plan()   -> decides doc type + section list (multi-step planning)
  2. executor.execute_plan() -> retrieves RAG guidance (simple RAG) + generates
                                 each section's content, with retry/fallback
  3. doc_builder.build_docx()-> assembles everything into a polished .docx
"""

from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")

load_dotenv()

from doc_builder import OUTPUT_DIR, build_docx
from executor import execute_plan
from planner import create_plan
from llm_client import LLMUnavailableError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Autonomous Document Agent", version="1.0.0")

# Serve generated .docx files so the browser UI can offer a download link.
os.makedirs(OUTPUT_DIR, exist_ok=True)
app.mount("/output", StaticFiles(directory=OUTPUT_DIR), name="output")


class AgentRequest(BaseModel):
    # No min_length here on purpose: a missing "request" key should fail with
    # FastAPI's automatic 422 (wrong shape), but an empty/whitespace-only
    # "request" value should fail with an explicit 400 (bad value) handled
    # below in run_agent. Conflating the two into one pydantic constraint
    # would make both return 422, which the assignment's edge cases treat as
    # two distinct, separately-testable behaviors.
    request: str = Field(..., description="Natural language request describing the document needed")


class AgentResponse(BaseModel):
    status: str
    plan: list[str]
    result: str
    docx_path: str
    document: str


@app.get("/")
def serve_ui():
    return FileResponse(os.path.join(BASE_DIR, "static", "index.html"))


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "autonomous-document-agent"}


@app.post("/agent", response_model=AgentResponse)
def run_agent(payload: AgentRequest):
    request_text = payload.request.strip()

    # Explicit validation step (Validate Request, before Understand Intent).
    # A missing "request" key is already rejected by FastAPI/pydantic with a
    # 422 before this function is even called. An empty or whitespace-only
    # value reaches here and gets a distinct, explicit 400.
    if not request_text:
        return JSONResponse(status_code=400, content={"error": "Request cannot be empty."})

    # Edge Case 4: Truncate very long inputs to prevent token limits/crashes
    if len(request_text) > 4000:
        request_text = request_text[:4000]

    try:
        # Step 1: multi-step planning
        plan = create_plan(request_text)

        # Step 2: execute each planned section (simple RAG + retry/fallback inside)
        sections = execute_plan(request_text, plan)

        # Step 3: build the .docx
        docx_path = build_docx(
            plan.get("doc_title", "Generated Document"),
            sections,
            doc_type=plan.get("doc_type", "Document"),
            custom_filename=plan.get("filename")
        )
    except LLMUnavailableError as exc:
        return JSONResponse(
            status_code=503,
            content={"error": f"LLM service is currently unavailable. {str(exc)}"}
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"error": f"An unexpected error occurred: {str(exc)}"}
        )

    sections_generated = len(sections)
    assumptions_made    = plan.get("assumptions", [])

    result_summary = (
        f"Successfully generated '{plan.get('doc_title')}' "
        f"({plan.get('doc_type')}) with {sections_generated} sections."
    )
    if assumptions_made:
        result_summary += (
            f" {len(assumptions_made)} assumption(s) were made for unspecified details: "
            + "; ".join(assumptions_made)
        )

    return AgentResponse(
        status="success",
        plan=plan.get("sections", []),
        result=result_summary,
        docx_path=docx_path,
        document=os.path.basename(docx_path),
    )


if __name__ == "__main__":
    import socket
    import threading
    import time
    import webbrowser
    import uvicorn

    host = "127.0.0.1"
    default_port = int(os.environ.get("PORT", 8000))

    def _find_free_port(start: int) -> int:
        port = start
        while True:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind((host, port))
                    return port
                except OSError:
                    port += 1

    port = _find_free_port(default_port)
    url  = f"http://{host}:{port}"

    def _open_browser():
        time.sleep(1.5)
        webbrowser.open(url)

    threading.Thread(target=_open_browser, daemon=True).start()
    print(f"\n🚀  Starting Document Agent — browser will open at {url}\n")

    uvicorn.run("main:app", host=host, port=port, reload=True)
