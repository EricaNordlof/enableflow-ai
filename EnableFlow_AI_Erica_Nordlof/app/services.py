from __future__ import annotations
import hashlib, json, math, re
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any
import requests
from app.config import settings

TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_'-]+")

def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]

def vectorize(text: str) -> dict[str,float]:
    counts = Counter(tokenize(text))
    norm = math.sqrt(sum(v*v for v in counts.values())) or 1.0
    return {k:v/norm for k,v in counts.items()}

def cosine(a: dict[str,float], b: dict[str,float]) -> float:
    if len(a) > len(b):
        a,b = b,a
    return sum(v*b.get(k,0.0) for k,v in a.items())

def chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")
    chunks, start = [], 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = end - overlap
    return chunks

class Audit:
    def __init__(self):
        self.events = deque(maxlen=200)
        self.lock = Lock()
    def add(self, kind: str, message: str, **details: Any):
        with self.lock:
            self.events.appendleft({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": kind,
                "message": message,
                "details": details,
            })
    def list(self, limit=40):
        with self.lock:
            return list(self.events)[:limit]

audit = Audit()

class PromptRegistry:
    def __init__(self):
        raw = json.loads(Path("data/prompts.json").read_text(encoding="utf-8"))
        self.items = {x["id"]:x for x in raw}
    def list(self):
        return list(self.items.values())
    def render(self, prompt_id: str, variables: dict[str,str]) -> str:
        item = self.items.get(prompt_id)
        if not item:
            raise KeyError(f"Unknown prompt: {prompt_id}")
        missing = [v["name"] for v in item.get("variables",[]) if v["name"] not in variables]
        if missing:
            raise ValueError("Missing variables: " + ", ".join(missing))
        return item["template"].format(**variables)

prompts = PromptRegistry()

class ModelGateway:
    def complete(self, system: str, user: str, context: str | None = None) -> dict[str,Any]:
        if settings.ai_provider == "ollama":
            prompt = f"Context:\n{context}\n\nUser:\n{user}" if context else user
            r = requests.post(
                f"{settings.ollama_base_url}/api/chat",
                json={"model":settings.ollama_model,"stream":False,"messages":[
                    {"role":"system","content":system},
                    {"role":"user","content":prompt}
                ]},
                timeout=90,
            )
            r.raise_for_status()
            return {"text":r.json()["message"]["content"],"provider":"ollama","model":settings.ollama_model}

        if settings.ai_provider in {"openai","openai-compatible"}:
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY is required for AI_PROVIDER=openai")
            prompt = f"Context:\n{context}\n\nUser:\n{user}" if context else user
            r = requests.post(
                f"{settings.openai_base_url}/chat/completions",
                headers={"Authorization":f"Bearer {settings.openai_api_key}","Content-Type":"application/json"},
                json={"model":settings.openai_model,"temperature":0.2,"messages":[
                    {"role":"system","content":system},
                    {"role":"user","content":prompt}
                ]},
                timeout=90,
            )
            r.raise_for_status()
            return {"text":r.json()["choices"][0]["message"]["content"],"provider":"openai-compatible","model":settings.openai_model}

        compact = " ".join((context or "").split())[:600]
        return {
            "text": f"Demo AI response for: {user[:260]}. Grounded context: {compact or 'No context supplied.'}",
            "provider":"demo",
            "model":"deterministic-demo",
        }

models = ModelGateway()

class MemoryRAG:
    def __init__(self):
        self.items = {}
        self.bootstrap()
    def ingest(self, title: str, text: str, metadata: dict[str,Any] | None = None):
        metadata = dict(metadata or {})
        metadata["title"] = title
        chunks = chunk_text(text)
        for i, chunk in enumerate(chunks):
            item_id = hashlib.sha256(f"{title}:{i}:{chunk}".encode()).hexdigest()[:20]
            self.items[item_id] = {"text":chunk,"vector":vectorize(chunk),"metadata":{**metadata,"chunk_index":i}}
        return len(chunks)
    def bootstrap(self):
        for path in sorted(Path("data/knowledge").glob("*.md")):
            self.ingest(path.stem.replace("_"," ").title(), path.read_text(encoding="utf-8"), {"source":str(path)})
    def search(self, query: str, limit: int | None = None):
        q = vectorize(query)
        scored = []
        for item_id,item in self.items.items():
            score = cosine(q,item["vector"])
            if score > 0:
                scored.append((score,item_id,item))
        scored.sort(reverse=True,key=lambda x:x[0])
        return scored[:limit or settings.top_k]
    def ask(self, question: str):
        hits = self.search(question)
        context = "\n\n".join(f"[{i+1}] {h[2]['metadata']['title']}: {h[2]['text']}" for i,h in enumerate(hits))
        result = models.complete(
            "Answer from the supplied internal context. If context is insufficient, say so. Be concise and practical.",
            question,
            context or "No matching internal knowledge was found.",
        )
        audit.add("knowledge.ask","Answered internal knowledge question",provider=result["provider"],retrieved=len(hits))
        return {
            "answer":result["text"],
            "provider":result["provider"],
            "model":result["model"],
            "sources":[{"title":h[2]["metadata"]["title"],"score":round(h[0],4),"snippet":h[2]["text"][:280]} for h in hits],
        }

rag = MemoryRAG()

class WorkflowEngine:
    def __init__(self):
        raw = json.loads(Path("data/workflows.json").read_text(encoding="utf-8"))
        self.items = {x["id"]:x for x in raw}
    def list(self):
        return list(self.items.values())
    def run(self, workflow_id: str, payload: dict[str,Any]):
        w = self.items.get(workflow_id)
        if not w:
            raise KeyError(f"Unknown workflow: {workflow_id}")
        if w["mode"] == "deterministic":
            invoice = float(payload.get("invoice_total",0))
            po = float(payload.get("purchase_order_total",0))
            variance = invoice - po
            pct = variance / po * 100 if po else 0
            status = "review" if abs(pct) > 5 else "auto-approve"
            result = {
                "workflow":workflow_id,
                "mode":"deterministic",
                "status":status,
                "checks":{
                    "invoice_total":invoice,
                    "purchase_order_total":po,
                    "variance":round(variance,2),
                    "variance_pct":round(pct,2),
                    "threshold_pct":5,
                },
                "why":"A repeatable numeric rule is deterministic and auditable; AI should not decide this threshold."
            }
        else:
            rendered = prompts.render(w["prompt_id"],{k:str(v) for k,v in payload.items()})
            ai = models.complete("Return a practical draft for human review. Do not invent missing facts.",rendered)
            result = {"workflow":workflow_id,"mode":w["mode"],"provider":ai["provider"],"model":ai["model"],"output":ai["text"],"human_review_required":True}
        audit.add("workflow.run",f"Ran workflow {workflow_id}",department=w["department"],mode=w["mode"])
        return result

workflows = WorkflowEngine()
