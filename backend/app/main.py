from __future__ import annotations
import os, json, re, hashlib
from pathlib import Path
from typing import Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from .engine import analyze_request, apply_answer
from .storage import init_db, create_session, get_session, update_session, list_sessions, delete_session
from .ai_provider import enhance_with_gemini

BASE_DIR=Path(__file__).resolve().parents[2]
FRONTEND_DIR=BASE_DIR/"frontend"
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app=FastAPI(title="BriefMind API",version="1.0.0",description="Evidence-first project brief and scope discovery system",lifespan=lifespan)

class AnalyzeInput(BaseModel):
    request_text: str = Field(min_length=12,max_length=12000)
    title: str | None = Field(default=None,max_length=120)
    use_ai: bool = True

class AnswerInput(BaseModel):
    decision_id: str
    answer: str = Field(min_length=1,max_length=1200)
    client_confirmed: bool = False

    @field_validator("answer")
    @classmethod
    def answer_must_contain_text(cls, value: str) -> str:
        value=value.strip()
        if not value:
            raise ValueError("Please enter an answer before saving.")
        return value

class BriefUpdate(BaseModel):
    title: str = Field(min_length=1,max_length=160)
    overview: str = Field(max_length=3000)
    objectives: list[str] = Field(default_factory=list)
    confirmed_requirements: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def title_must_contain_text(cls, value: str) -> str:
        value=value.strip()
        if not value:
            raise ValueError("Please enter a project title.")
        return value

@app.get("/api/health")
def health():
    return {"status":"ok","product":"BriefMind","version":"1.0.0","ai_configured":bool(os.getenv("GEMINI_API_KEY")),"llm_model":os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite"),"workspace_scoping":True}

def _owner_key(workspace_token: str) -> str:
    token=(workspace_token or "").strip()
    if len(token)<32:
        raise HTTPException(401,"A valid browser workspace token is required. Refresh the page and try again.")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

@app.post("/api/analyze")
async def analyze(payload: AnalyzeInput, workspace_token: str = Header(..., alias="X-Workspace-Token")):
    text=payload.request_text.strip()
    if len(text)<12: raise HTTPException(422,"Please provide a more detailed project request (at least 12 characters).")
    analysis=analyze_request(text)
    ai_status="local_rules"
    if payload.use_ai and os.getenv("GEMINI_API_KEY"):
        enhanced=await enhance_with_gemini(text,analysis)
        if enhanced:
            # Preserve local analysis and add only evidence-validated AI suggestions.
            analysis["ai_suggestions"]=enhanced["suggestions"]
            analysis["ai_summary"]=enhanced["summary"]
            analysis["ai_model"]=enhanced["model"]
            # Merge only source-validated Confirmed/Unclear suggestions. Local gap logic stays authoritative.
            existing={(x.get("text","").casefold(),x.get("status")) for x in analysis["items"]}
            for idx, suggestion in enumerate(enhanced["suggestions"],1):
                if suggestion["status"]=="Missing":
                    continue
                key=(suggestion["text"].casefold(),suggestion["status"])
                if key in existing:
                    continue
                analysis["items"].append({
                    "id":f"ai-{idx}","category":suggestion["category"],"status":suggestion["status"],
                    "text":suggestion["text"],"source_quote":suggestion["source_quote"],
                    "explanation":suggestion["explanation"],"priority":suggestion["priority"],
                    "evidence_valid":suggestion["source_quote"].casefold() in text.casefold(),
                    "provenance":"gemini_suggestion"
                })
                existing.add(key)
            analysis["engine"]="local_rules+gemini"
            ai_status="gemini_enhanced"
    title=payload.title or _suggest_title(text)
    # Ensure API export has a useful title even before the user opens/saves the brief editor.
    analysis["brief"]["title"]=title
    analysis["brief"]["project_title"]=title
    sid=create_session(text,analysis,_owner_key(workspace_token),title)
    return {"session_id":sid,"title":title,"analysis":analysis,"ai_status":ai_status}

def _suggest_title(text: str):
    words=re.findall(r"[A-Za-z0-9]+",text)
    return " ".join(words[:6]).title()[:80] or "New project brief"

@app.get("/api/sessions")
def sessions(workspace_token: str = Header(..., alias="X-Workspace-Token")):
    return {"sessions":list_sessions(_owner_key(workspace_token))}

@app.get("/api/sessions/{sid}")
def session(sid: str, workspace_token: str = Header(..., alias="X-Workspace-Token")):
    data=get_session(sid,_owner_key(workspace_token))
    if not data: raise HTTPException(404,"Project session not found.")
    return data

@app.post("/api/sessions/{sid}/answers")
def answer(sid: str,payload: AnswerInput,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    owner=_owner_key(workspace_token)
    data=get_session(sid,owner)
    if not data: raise HTTPException(404,"Project session not found.")
    analysis=data["analysis"]
    if not any(d["id"]==payload.decision_id for d in analysis.get("missing_decisions",[])):
        raise HTTPException(404,"Decision not found. Refresh the project and try again.")
    analysis=apply_answer(analysis,payload.decision_id,payload.answer,payload.client_confirmed)
    brief=data["brief"]
    # Keep user-edited title/overview/objectives, but sync fields affected by a clarification.
    for field in ("unresolved_fields", "deliverables", "confirmed_requirements", "constraints", "responsibilities", "acceptance_criteria"):
        brief[field]=analysis["brief"].get(field, brief.get(field, []))
    update_session(sid,owner,analysis=analysis,brief=brief)
    return {"analysis":analysis}

@app.put("/api/sessions/{sid}/brief")
def save_brief(sid: str,payload: BriefUpdate,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    owner=_owner_key(workspace_token)
    data=get_session(sid,owner)
    if not data: raise HTTPException(404,"Project session not found.")
    brief=payload.model_dump()
    brief["unresolved_fields"]=data["brief"].get("unresolved_fields",data["analysis"].get("brief",{}).get("unresolved_fields",[]))
    brief["deliverables"]=data["analysis"].get("deliverables",[])
    update_session(sid,owner,brief=brief,title=payload.title)
    return {"saved":True,"brief":brief}

@app.delete("/api/sessions/{sid}")
def remove_session(sid: str,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    if not delete_session(sid,_owner_key(workspace_token)): raise HTTPException(404,"Project session not found.")
    return {"deleted":True}

@app.get("/api/sessions/{sid}/export")
def export_brief(sid: str,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    data=get_session(sid,_owner_key(workspace_token))
    if not data: raise HTTPException(404,"Project session not found.")
    brief=data["brief"]
    lines=[f"# {brief.get('title','Project Brief')}","","> Generated with BriefMind. This is an editable draft; unresolved items require client confirmation.","", "## Original request", data["original_request"], "", "## Project overview", brief.get("overview", "To be confirmed."), "", "## Confirmed requirements"]
    lines += [f"- {x}" for x in brief.get("confirmed_requirements",[])] or ["- None confirmed yet."]
    lines += ["", "## Deliverables checklist"]
    for item in data["analysis"].get("deliverables",[]):
        lines.append(f"- [{'x' if item.get('status')=='Confirmed' else ' '}] {item.get('text')} — {item.get('status')}")
    lines += ["", "## Constraints"] + [f"- {x}" for x in brief.get("constraints",[])]
    lines += ["", "## Responsibilities"] + [f"- {x}" for x in brief.get("responsibilities",[])]
    lines += ["", "## Acceptance criteria"] + [f"- {x}" for x in brief.get("acceptance_criteria",[])]
    lines += ["", "## Still to be confirmed"] + [f"- {x}" for x in brief.get("unresolved_fields",data["analysis"].get("brief",{}).get("unresolved_fields",[]))]
    lines += ["", "## Client clarification questions"]
    lines += [f"{i}. {q['question']}" for i,q in enumerate(data["analysis"].get("questions",[]),1)]
    content="\n".join(lines)
    return PlainTextResponse(content,headers={"Content-Disposition":f'attachment; filename="briefmind-{sid[:8]}.md"'})

# Serve the frontend from the same service for a simple judge-accessible deployment.
if FRONTEND_DIR.exists():
    app.mount("/assets",StaticFiles(directory=FRONTEND_DIR),name="assets")

@app.get("/",include_in_schema=False)
def index():
    index_file=FRONTEND_DIR/"index.html"
    if not index_file.exists(): return PlainTextResponse("BriefMind frontend is not built.",status_code=503)
    return FileResponse(index_file)
