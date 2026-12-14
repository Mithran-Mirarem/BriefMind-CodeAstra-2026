from __future__ import annotations
import os, json, re, hashlib, copy
from threading import RLock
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
from .engine import analyze_request, apply_answer, apply_dependency_edges, brief_view_with_user_edits
from .storage import init_db, create_session, get_session, update_session, list_sessions, delete_session
from .ai_provider import enhance_with_gemini

BASE_DIR=Path(__file__).resolve().parents[2]
FRONTEND_DIR=BASE_DIR/"frontend"
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

SESSION_MUTATION_LOCK = RLock()
APP_VERSION = "1.4.0"
RELEASE_STAGE = "codeastra-round3"

app=FastAPI(title="BriefMind API",version=APP_VERSION,description="Evidence-first project brief and scope discovery system",lifespan=lifespan)

class AnalyzeInput(BaseModel):
    request_text: str = Field(min_length=12,max_length=12000)
    title: str | None = Field(default=None,max_length=120)
    use_ai: bool = False

class AnswerInput(BaseModel):
    decision_id: str = Field(min_length=1, max_length=80)
    answer: str = Field(min_length=1,max_length=1200)
    client_confirmed: bool = False

    @field_validator("answer")
    @classmethod
    def answer_must_contain_text(cls, value: str) -> str:
        value=value.strip()
        if not value:
            raise ValueError("Please enter an answer before saving.")
        return value



class DependencyEdge(BaseModel):
    parent_id: str = Field(alias="from", min_length=1, max_length=80)
    child_id: str = Field(alias="to", min_length=1, max_length=80)

    model_config = {"populate_by_name": True}


class DependencyUpdate(BaseModel):
    edges: list[DependencyEdge] = Field(default_factory=list, max_length=80)

class BriefUpdate(BaseModel):
    title: str = Field(min_length=1,max_length=160)
    overview: str = Field(max_length=3000)
    objectives: list[str] = Field(default_factory=list, max_length=80)
    confirmed_requirements: list[str] = Field(default_factory=list, max_length=80)
    constraints: list[str] = Field(default_factory=list, max_length=80)
    responsibilities: list[str] = Field(default_factory=list, max_length=80)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=80)

    @field_validator("objectives", "confirmed_requirements", "constraints", "responsibilities", "acceptance_criteria")
    @classmethod
    def normalise_brief_lines(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value and value.strip()]
        if any(len(value) > 1200 for value in cleaned):
            raise ValueError("Each brief item must be 1,200 characters or fewer.")
        return cleaned

    @field_validator("title")
    @classmethod
    def title_must_contain_text(cls, value: str) -> str:
        value=value.strip()
        if not value:
            raise ValueError("Please enter a project title.")
        return value

@app.get("/api/health")
def health():
    return {"status":"ok","product":"BriefMind","version":APP_VERSION,"release_stage":RELEASE_STAGE,"ai_configured":bool(os.getenv("GEMINI_API_KEY")),"llm_model":os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite"),"workspace_scoping":True,"round3_workflow":True}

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
            # Provider output stays advisory. It never enters Requirement DNA or
            # silently marks a candidate as Confirmed.
            analysis["ai_suggestions"] = enhanced["suggestions"]
            analysis["ai_summary"] = enhanced["summary"]
            analysis["ai_model"] = enhanced["model"]
            analysis["engine"] = "local_rules+gemini_advisory"
            ai_status = "gemini_advisory"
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
    with SESSION_MUTATION_LOCK:
        owner=_owner_key(workspace_token)
        data=get_session(sid,owner)
        if not data: raise HTTPException(404,"Project session not found.")
        analysis=data["analysis"]
        if not any(d["id"]==payload.decision_id for d in analysis.get("missing_decisions",[])):
            raise HTTPException(404,"Decision not found. Refresh the project and try again.")
        previous_log_count=len(analysis.get("change_log",[]))
        analysis=apply_answer(analysis,payload.decision_id,payload.answer,payload.client_confirmed)
        changed=len(analysis.get("change_log",[]))>previous_log_count
        # Reapply explicit human edits over the newly recalculated generated brief.
        brief=brief_view_with_user_edits(analysis)
        update_session(sid,owner,analysis=analysis,brief=brief,title=brief.get("title",data.get("title")))
        return {"analysis":analysis,"changed":changed,"message":"Answer change recorded." if changed else "No change detected; existing state was preserved."}

@app.put("/api/sessions/{sid}/dependencies")
def update_dependencies(sid: str,payload: DependencyUpdate,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    with SESSION_MUTATION_LOCK:
        owner=_owner_key(workspace_token)
        data=get_session(sid,owner)
        if not data: raise HTTPException(404,"Project session not found.")
        requested=[edge.model_dump(by_alias=True) for edge in payload.edges]
        previous=data["analysis"].get("dependency_graph",{}).get("edges",[])
        try:
            analysis=apply_dependency_edges(copy.deepcopy(data["analysis"]),requested)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
        updated=analysis.get("dependency_graph",{}).get("edges",[])
        # Compare the semantic graph, not its source metadata (catalog vs user).
        previous_signature=sorted((edge.get("from"),edge.get("to")) for edge in previous)
        updated_signature=sorted((edge.get("from"),edge.get("to")) for edge in updated)
        changed=previous_signature!=updated_signature
        if not changed:
            # Preserve the original graph and provenance on a true no-op save.
            analysis=data["analysis"]
            return {"analysis":analysis,"changed":False,"message":"Dependency model is unchanged."}
        update_session(sid,owner,analysis=analysis)
        return {"analysis":analysis,"changed":True,"message":"Dependency links saved and clarification order recalculated."}

@app.put("/api/sessions/{sid}/brief")
def save_brief(sid: str,payload: BriefUpdate,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    with SESSION_MUTATION_LOCK:
        owner=_owner_key(workspace_token)
        data=get_session(sid,owner)
        if not data: raise HTTPException(404,"Project session not found.")
        brief=payload.model_dump()
        analysis=data["analysis"]
        generated=analysis.get("brief",{})
        brief["unresolved_fields"]=generated.get("unresolved_fields",data["brief"].get("unresolved_fields",[]))
        brief["deliverables"]=analysis.get("deliverables",[])

        # Store human edits as add/remove patches against the generated baseline.
        # Later clarifications can then recalculate the baseline without erasing
        # explicitly edited title, overview, objectives or brief sections.
        list_patches={}
        for field in ("objectives","confirmed_requirements","constraints","responsibilities","acceptance_criteria"):
            baseline=list(generated.get(field,[]))
            selected=list(brief.get(field,[]))
            list_patches[field]={
                "removed":[value for value in baseline if value not in selected],
                "added":[value for value in selected if value not in baseline]
            }
        analysis["brief_user_edits"]={
            "fields":{"title":payload.title,"project_title":payload.title,"overview":payload.overview},
            "list_patches":list_patches
        }
        update_session(sid,owner,analysis=analysis,brief=brief,title=payload.title)
        return {"saved":True,"brief":brief}

@app.delete("/api/sessions/{sid}")
def remove_session(sid: str,workspace_token: str = Header(..., alias="X-Workspace-Token")):
    with SESSION_MUTATION_LOCK:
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
    lines += ["", "## Decision dependencies"]
    graph=data["analysis"].get("dependency_graph",{})
    nodes={n["id"]:n.get("label",n["id"]) for n in graph.get("nodes",[])}
    lines += [f"- {nodes.get(e['from'],e['from'])} → {nodes.get(e['to'],e['to'])}" for e in graph.get("edges",[])] or ["- No explicit dependency links."]
    lines += ["", "## Client clarification questions"]
    lines += [f"{i}. {q['question']} ({q.get('readiness','Ready to clarify')})" + (f" — blocked by: {', '.join(q.get('blocked_by', []))}" if q.get("blocked_by") else "") for i,q in enumerate(data["analysis"].get("questions",[]),1)]
    lines += ["", "## Dependency model change history"]
    for event in data["analysis"].get("dependency_log", []):
        lines.append(f"- Revision {event.get('revision','?')}: {event.get('summary','Dependency model updated')}")
        lines.append(f"  - Before: {', '.join(edge.get('label','') for edge in event.get('before',[])) or 'No links'}")
        lines.append(f"  - After: {', '.join(edge.get('label','') for edge in event.get('after',[])) or 'No links'}")
    lines += ["", "## Scope change history"]
    for event in data["analysis"].get("change_log",[]):
        diff = event.get("scope_diff", {})
        before = diff.get("before", {})
        after = diff.get("after", {})
        lines += [
            f"", f"### Revision {event.get('revision','?')}: {event.get('decision')}",
            f"- Recorded at (UTC): {event.get('recorded_at','Not recorded')}",
            f"- Previous answer: {event.get('previous_answer','No answer recorded')}",
            f"- Updated answer: {event.get('new_answer','No answer recorded')}",
            f"- Status: {event.get('previous_status','Unknown')} → {event.get('new_status','Unknown')}",
            f"- Confirmation: {'Client-confirmed' if event.get('client_confirmed') else 'Draft; confirmation pending'}",
            f"- Impact: {diff.get('impact_summary','No impact summary recorded')}",
            f"- Affected areas: {', '.join(diff.get('affected_areas',[])) or 'None recorded'}",
            f"- Downstream decisions: {', '.join(diff.get('downstream_decisions',[])) or 'None recorded'}",
        ]
        for label, snapshot in (("Before", before), ("After", after)):
            lines.append(f"#### {label} snapshot")
            lines.append(f"- Decision status: {snapshot.get('status','Unknown')}")
            lines.append(f"- Client confirmed: {'Yes' if snapshot.get('client_confirmed') else 'No'}")
            lines.append(f"- Open decisions: {', '.join(snapshot.get('unresolved_fields',[])) or 'None'}")
            lines.append(f"- Requirements: " + ("; ".join(f"{row.get('status')}: {row.get('text')}" for row in snapshot.get('requirements',[])) or "None"))
            lines.append(f"- Deliverables: " + ("; ".join(f"{row.get('status')}: {row.get('text')}" for row in snapshot.get('deliverables',[])) or "None"))
            for section_name, values in snapshot.get('brief_sections',{}).items():
                formatted_values = []
                for value in values or []:
                    if isinstance(value, dict):
                        label = value.get("text") or value.get("title") or json.dumps(value, ensure_ascii=False)
                        status = value.get("status")
                        formatted_values.append(f"{status}: {label}" if status else str(label))
                    elif isinstance(value, (list, tuple)):
                        formatted_values.append(json.dumps(value, ensure_ascii=False))
                    else:
                        formatted_values.append(str(value))
                lines.append(f"- Brief {section_name.replace('_',' ')}: " + ("; ".join(formatted_values) if formatted_values else "Empty"))
        lines.append("- Newly ready questions: " + ("; ".join(diff.get('newly_ready_questions',[])) or "None"))
        lines.append("- Newly blocked questions: " + ("; ".join(diff.get('newly_blocked_questions',[])) or "None"))
        lines.append("- Closed questions: " + ("; ".join(diff.get('closed_questions',[])) or "None"))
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
