from __future__ import annotations
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import settings
from app.services import audit, models, prompts, rag, workflows

app = FastAPI(
    title="EnableFlow AI",
    version="1.0.0",
    description="Independent AI enablement portfolio lab."
)

STATIC = Path("app/static")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

class AskRequest(BaseModel):
    question: str = Field(min_length=3,max_length=2000)

class WorkflowRequest(BaseModel):
    workflow_id: str
    input: dict[str,Any] = Field(default_factory=dict)

class PromptRequest(BaseModel):
    prompt_id: str
    variables: dict[str,str] = Field(default_factory=dict)

class IngestRequest(BaseModel):
    title: str
    text: str
    metadata: dict[str,Any] = Field(default_factory=dict)

@app.on_event("startup")
def startup():
    audit.add("system.start","EnableFlow AI started",provider=settings.ai_provider)

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/health")
def health():
    return {
        "status":"ok",
        "app":"EnableFlow AI",
        "provider":settings.ai_provider,
        "retrieval":"in-memory RAG demo",
        "qdrant_ready":True,
    }

@app.get("/api/overview")
def overview():
    return {
        "name":"EnableFlow AI",
        "departments":["Operations","HR","Finance","Marketing","Sales","Product","Engineering"],
        "capabilities":[
            "Reusable prompts",
            "RAG / internal knowledge",
            "Deterministic + AI workflows",
            "Commercial AI API integration",
            "Open-source model integration",
            "Self-hosted Docker architecture",
            "Audit and human-review patterns",
        ],
        "principles":[
            "Use deterministic logic for repeatable rules",
            "Use AI where interpretation adds value",
            "Ground answers with internal context",
            "Keep human review for high-impact outputs",
        ],
    }

@app.get("/api/prompts")
def list_prompts():
    return prompts.list()

@app.post("/api/prompts/run")
def run_prompt(request: PromptRequest):
    try:
        rendered = prompts.render(request.prompt_id,request.variables)
        result = models.complete(
            "Follow the reusable prompt. State uncertainty and do not invent facts.",
            rendered,
        )
        audit.add("prompt.run",f"Ran prompt {request.prompt_id}",provider=result["provider"])
        return {"prompt_id":request.prompt_id,"rendered_prompt":rendered,**result}
    except (KeyError,ValueError,RuntimeError) as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc

@app.get("/api/workflows")
def list_workflows():
    return workflows.list()

@app.post("/api/workflows/run")
def run_workflow(request: WorkflowRequest):
    try:
        return workflows.run(request.workflow_id,request.input)
    except (KeyError,ValueError,RuntimeError) as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc

@app.post("/api/knowledge/ask")
def ask_knowledge(request: AskRequest):
    try:
        return rag.ask(request.question)
    except RuntimeError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc

@app.post("/api/knowledge/ingest")
def ingest(request: IngestRequest):
    count = rag.ingest(request.title,request.text,request.metadata)
    audit.add("knowledge.ingest",f"Ingested {count} chunks",title=request.title)
    return {"status":"ok","chunks":count}

@app.get("/api/audit")
def audit_events():
    return audit.list()
