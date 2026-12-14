from __future__ import annotations
import re
import copy
from datetime import datetime, timezone
from typing import Any


def brief_view_with_user_edits(analysis: dict[str, Any]) -> dict[str, Any]:
    """Return the generated brief with the user's explicit edits overlaid.

    Human edits are stored separately as add/remove patches. The generated
    baseline can therefore be recalculated after a clarification without
    silently discarding the user's own brief refinements.
    """
    brief = copy.deepcopy(analysis.get("brief", {}))
    edits = analysis.get("brief_user_edits", {}) or {}
    for field, value in (edits.get("fields", {}) or {}).items():
        brief[field] = copy.deepcopy(value)
    for field, patch in (edits.get("list_patches", {}) or {}).items():
        baseline = list(brief.get(field, []) or [])
        removed = set(patch.get("removed", []) or [])
        additions = list(patch.get("added", []) or [])
        merged = [value for value in baseline if value not in removed]
        for value in additions:
            if value not in merged:
                merged.append(value)
        brief[field] = merged
    return brief

VAGUE_TERMS = {
    "modern": ("Modern is subjective and does not define a visual direction.", "Which reference websites, styles or design principles should guide the design?"),
    "simple": ("Simple can refer to visual design, navigation or functionality.", "What should be simple: the interface, the user journey, or the feature set?"),
    "user-friendly": ("User-friendly does not identify the users or measurable usability expectations.", "Who are the primary users, and what should they be able to accomplish easily?"),
    "easy to use": ("Ease of use is not defined by a task or usability criterion.", "Which key tasks should users be able to complete without assistance?"),
    "quickly": ("Quickly does not specify a calendar deadline or milestone.", "What is the exact delivery date or milestone schedule?"),
    "asap": ("ASAP is not an actionable deadline.", "What exact date is required, and is there a fixed launch event?"),
    "soon": ("Soon is subjective and has no specific date.", "What date should the deliverable be ready?"),
    "robust": ("Robust does not specify reliability, capacity or failure expectations.", "What reliability, load or recovery expectations should the system meet?"),
    "secure": ("Secure does not identify the data, threats or controls in scope.", "What data must be protected, and are there specific security requirements?"),
    "scalable": ("Scalable does not state expected users, traffic or data volume.", "What current and future usage volume should the solution support?"),
    "attractive": ("Attractive is subjective without design references or audience context.", "Can you provide visual references or a preferred design direction?"),
    "seamless": ("Seamless does not define the expected user journey or integrations.", "Which steps should feel seamless, and which systems must connect?"),
    "best": ("Best is an unmeasurable superlative without evaluation criteria.", "Which criteria matter most: cost, speed, usability, reliability or another measure?"),
    "high quality": ("High quality needs measurable acceptance criteria.", "How will quality be evaluated, and what must pass before acceptance?"),
    "professional": ("Professional can mean different things across audiences and industries.", "What examples or brand standards define the expected professional style?"),
}

FEATURE_TERMS = [
    ("user authentication", [r"\blog ?in\b", r"\blog ?out\b", r"\bsign ?in\b", r"\bauthentication\b", r"\bregistration\b", r"\bsign ?up\b"]),
    ("payment processing", [r"\bpayment(s)?\b", r"\bcheckout\b", r"\bpay online\b", r"\bpayment gateway\b"]),
    ("shopping cart", [r"\bcart\b", r"\bbasket\b"]),
    ("search and filtering", [r"\bsearch\b", r"\bfilter(s|ing)?\b"]),
    ("notifications", [r"\bnotification(s)?\b", r"\bemail alert(s)?\b", r"\bpush alert(s)?\b"]),
    ("admin dashboard", [r"\badmin(istration)? dashboard\b", r"\badmin panel\b"]),
    ("booking or scheduling", [r"\bbooking(s)?\b", r"\breservation(s)?\b", r"\bscheduling\b", r"\bbook(?:ing)?\s+(?:\w+\s+){0,2}(?:facilit(?:y|ies)|rooms?|slots?|appointments?)\b"]),
    ("reporting and analytics", [r"\breport(s|ing)?\b", r"\banalytics\b"]),
    ("file upload", [r"\bfile upload(s)?\b", r"\bupload document(s)?\b", r"\battachment(s)?\b"]),
    ("order tracking", [r"\border tracking\b", r"\btrack orders?\b", r"\bdelivery tracking\b"]),
    ("product catalogue", [r"\bproduct catalogue\b", r"\bproduct catalog\b", r"\bproduct listing(s)?\b", r"\bshow products\b"]),
    ("content management", [r"\bcontent management\b", r"\bmanage content\b", r"\bcms\b"]),
    ("chat or messaging", [r"\blive chat\b", r"\bchat\b", r"\bmessaging\b"]),
    ("contact or enquiry capability", [r"\bcontact us\b", r"\bcontact the (?:business|team|company)\b", r"\bcontact information\b", r"\bsend an? enquiry\b"]),
    ("class or service information", [r"\bclass(es)? information\b", r"\blearn about classes\b", r"\bservice(s)? information\b"]),
    ("maps or location", [r"\bmap(s)?\b", r"\blocation tracking\b", r"\bgeolocation\b"]),
]

DELIVERABLE_PATTERNS = [
    ("E-commerce / online store", r"\be[ -]?commerce\b|\bonline store\b"),
    ("Website", r"\bwebsite\b|\bweb site\b"),
    ("Web application", r"\bweb app(lication)?\b"),
    ("Mobile application", r"\bmobile app(lication)?\b|\bandroid app\b|\bios app\b"),
    ("Dashboard", r"(?<!admin )\bdashboard\b"),
    ("Landing page", r"\blanding page\b"),
    ("API / backend", r"\bapi\b|\bbackend\b|\bback-end\b"),
    ("Prototype", r"\bprototype\b|\bproof of concept\b|\bpoc\b"),
    ("Report", r"\breport\b|\bdocumentation\b"),
]

DECISION_CATALOG = [
    {"key":"pages","title":"Pages or screens","description":"The number and names of pages or screens are not specified.","category":"Deliverables","priority":"High","question":"How many pages or screens are required, and what should each one contain?","depends_on":[]},
    {"key":"features","title":"Required functionality","description":"The essential user actions and features need to be listed explicitly.","category":"Features","priority":"High","question":"Which exact features and user actions must be included in the first release?","depends_on":["pages"]},
    {"key":"audience","title":"Target users","description":"The people who will use the product are not clearly identified.","category":"Users","priority":"Medium","question":"Who are the primary users, and are there distinct user roles or permission levels?","depends_on":[]},
    {"key":"content","title":"Content and assets","description":"Ownership of text, images, logos and other assets is not stated.","category":"Content","priority":"Medium","question":"Who will provide the text, images, logo and other content, and by when?","depends_on":["pages"]},
    {"key":"deadline","title":"Timeline and milestones","description":"A specific delivery date or milestone plan is not established.","category":"Timeline","priority":"High","question":"What is the exact target delivery date, and are there intermediate milestones?","depends_on":["features"]},
    {"key":"acceptance","title":"Definition of done","description":"The conditions for accepting the final work are not defined.","category":"Acceptance","priority":"High","question":"What must work or be delivered for you to consider the project complete and accepted?","depends_on":["features","pages"]},
    {"key":"platform","title":"Target platform and devices","description":"Supported platforms, browsers or device types are not fully specified.","category":"Platform","priority":"Medium","question":"Which platforms and devices must be supported: desktop web, mobile web, Android, iOS or others?","depends_on":[]},
    {"key":"integrations","title":"External integrations","description":"Required third-party services or integrations are not identified.","category":"Integrations","priority":"Medium","question":"Does the solution need to connect to any existing services, payment providers, APIs or databases?","depends_on":["features"]},
    {"key":"responsibilities","title":"Responsibilities and approvals","description":"It is unclear who supplies inputs, reviews work and approves deliverables.","category":"Responsibilities","priority":"Medium","question":"Who will provide materials, give feedback and approve each deliverable?","depends_on":["content"]},
    {"key":"design","title":"Design references and criteria","description":"The visual direction or measurable design criteria are not specified.","category":"Design","priority":"Low","question":"Do you have reference websites, brand guidelines or preferred colours and styles?","depends_on":["audience"]},
    {"key":"budget","title":"Budget or effort constraints","description":"No budget or effort boundary is stated.","category":"Constraints","priority":"Low","question":"Is there a budget range or any technical or operational constraint we should respect?","depends_on":[]},
    {"key":"usability","title":"Usability and accessibility expectations","description":"Ease of use, key task completion and accessibility expectations are not measurable yet.","category":"Usability","priority":"Medium","question":"Which key tasks must users complete easily, and are there accessibility standards or usability targets to meet?","depends_on":["audience","features"]},
    {"key":"security","title":"Security and data-protection requirements","description":"The data, risks and security controls that matter to this project are not specified.","category":"Security","priority":"High","question":"What data must be protected, what risks are in scope, and which controls or standards are required?","depends_on":["platform"]},
    {"key":"reliability","title":"Reliability and scale targets","description":"Expected usage volume, performance, uptime and recovery requirements are not defined.","category":"Reliability","priority":"Medium","question":"What usage volume, performance, uptime and recovery targets should the system meet?","depends_on":["platform"]},
]


def _has(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def _clean_sentence(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip(" \t\n-•"))


def _split_sentences(text: str) -> list[str]:
    # Keep useful fragments, but avoid splitting decimals and common abbreviations.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [_clean_sentence(p) for p in parts if len(_clean_sentence(p)) >= 5]


def _sentence_containing(text: str, position: int) -> str:
    """Return the full source sentence containing position (never a mid-word slice)."""
    for match in re.finditer(r"[^.!?\n]+(?:[.!?]+|$)|[^\n]+", text):
        if match.start() <= position < match.end():
            return _clean_sentence(match.group(0))
    return _clean_sentence(text)


def _question_text_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _default_dependency_edges(decisions: list[dict]) -> list[dict]:
    """Create a prerequisite graph from the reviewed decision catalogue."""
    by_key = {d.get("key"): d for d in decisions}
    edges = []
    for child in decisions:
        for parent_key in child.get("depends_on", []):
            parent = by_key.get(parent_key)
            if parent and parent["id"] != child["id"]:
                edges.append({
                    "from": parent["id"], "to": child["id"],
                    "label": "prerequisite", "source": "catalog"
                })
    return edges


def _dependency_maps(decisions: list[dict], edges: list[dict]):
    by_id = {d["id"]: d for d in decisions}
    parents: dict[str, list[str]] = {d["id"]: [] for d in decisions}
    children: dict[str, list[str]] = {d["id"]: [] for d in decisions}
    for edge in edges:
        parent_id, child_id = edge.get("from"), edge.get("to")
        if parent_id in by_id and child_id in by_id and parent_id != child_id:
            if parent_id not in parents[child_id]:
                parents[child_id].append(parent_id)
                children[parent_id].append(child_id)
    return by_id, parents, children


def _decision_depth(decision_id: str, parents: dict[str, list[str]], memo=None, visiting=None) -> int:
    memo = memo if memo is not None else {}
    visiting = visiting if visiting is not None else set()
    if decision_id in memo:
        return memo[decision_id]
    if decision_id in visiting:
        return 0  # Cycle validation is performed before a custom graph is stored.
    visiting.add(decision_id)
    depth = max((1 + _decision_depth(p, parents, memo, visiting) for p in parents.get(decision_id, [])), default=0)
    visiting.remove(decision_id)
    memo[decision_id] = depth
    return depth


def _build_dependency_graph(decisions: list[dict], edges: list[dict] | None = None, customized: bool = False) -> dict:
    edges = copy.deepcopy(edges if edges is not None else _default_dependency_edges(decisions))
    by_id, parents, _children = _dependency_maps(decisions, edges)
    nodes = []
    for decision in decisions:
        blockers = [
            by_id[parent_id]["title"]
            for parent_id in parents.get(decision["id"], [])
            if not by_id[parent_id].get("client_confirmed")
        ]
        state = "client_confirmed" if decision.get("client_confirmed") else ("draft_saved" if decision.get("answered") else "open")
        nodes.append({
            "id": decision["id"], "key": decision.get("key"),
            "label": decision["title"], "priority": decision["priority"],
            "category": decision["category"], "status": state,
            "ready": not blockers, "blocked_by": blockers
        })
    return {
        "nodes": nodes,
        "edges": edges,
        "customized": bool(customized),
        "is_acyclic": True
    }


def _build_questions(missing: list[dict], vague: list[dict], dependency_edges: list[dict] | None = None) -> list[dict]:
    """Rebuild clarification prompts, prioritising ready prerequisites before blocked decisions."""
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    edges = dependency_edges if dependency_edges is not None else _default_dependency_edges(missing)
    by_id, parents, _children = _dependency_maps(missing, edges)
    depth_cache = {}
    questions = []
    open_decisions = [d for d in missing if not d.get("client_confirmed")]
    for d in open_decisions:
        blocker_ids = [pid for pid in parents.get(d["id"], []) if not by_id[pid].get("client_confirmed")]
        blocker_titles = [by_id[pid]["title"] for pid in blocker_ids]
        ready = not blocker_ids
        questions.append({
            "id": f"q-{d['id']}", "decision_id": d["id"],
            "priority": d["priority"], "question": d["question"],
            "reason": d["description"],
            "status": "Draft answer saved — client confirmation pending" if d.get("answered") else "Open",
            "ready": ready,
            "readiness": "Ready to clarify" if ready else "Waiting for prerequisite decisions",
            "blocked_by": blocker_titles,
            "dependency_depth": _decision_depth(d["id"], parents, depth_cache)
        })

    related_decision = {
        "modern": "design", "attractive": "design", "professional": "design",
        "quickly": "deadline", "asap": "deadline", "soon": "deadline",
        "simple": "usability", "user-friendly": "usability", "easy to use": "usability",
        "secure": "security", "robust": "reliability", "scalable": "reliability",
        "seamless": "integrations", "best": "acceptance", "high quality": "acceptance"
    }
    seen = {_question_text_key(q["question"]) for q in questions}
    for v in vague:
        related = related_decision.get(v["term"])
        # All known vague terms resolve through a real decision from the catalogue.
        # Never create a question ID that the answer API cannot save.
        if related:
            continue
        key = _question_text_key(v["question"])
        if key in seen:
            continue
        questions.append({
            "id": f"q-{v['id']}", "decision_id": v["id"],
            "priority": v["priority"], "question": v["question"],
            "reason": f"Clarify vague term: {v['term']}", "status": "Open",
            "ready": True, "readiness": "Ready to clarify", "blocked_by": [],
            "dependency_depth": 0
        })
        seen.add(key)

    questions.sort(key=lambda q: (
        not q.get("ready", True),
        q.get("dependency_depth", 0),
        priority_order.get(q["priority"], 2),
        q["id"]
    ))
    for position, question in enumerate(questions, 1):
        question["order"] = position
    return questions


def refresh_dependency_workflow(analysis: dict[str, Any]) -> dict[str, Any]:
    """Recompute graph states and adaptive question order after any workflow change."""
    decisions = analysis.get("missing_decisions", [])
    prior = analysis.get("dependency_graph") or {}
    customized = bool(prior.get("customized"))
    edges = prior.get("edges") if customized else _default_dependency_edges(decisions)
    if edges is None:
        edges = _default_dependency_edges(decisions)
    analysis["dependency_graph"] = _build_dependency_graph(decisions, edges, customized)
    analysis["questions"] = _build_questions(decisions, analysis.get("vague_terms", []), edges)
    return analysis


def apply_dependency_edges(analysis: dict[str, Any], requested_edges: list[dict]) -> dict[str, Any]:
    """Replace dependency links after validating IDs, duplicates and acyclicity."""
    decisions = analysis.get("missing_decisions", [])
    by_id = {d["id"]: d for d in decisions}
    normalised = []
    seen = set()
    adjacency = {decision_id: [] for decision_id in by_id}
    for raw in requested_edges:
        parent_id = str(raw.get("from", "")).strip()
        child_id = str(raw.get("to", "")).strip()
        if parent_id not in by_id or child_id not in by_id:
            raise ValueError("A dependency refers to a decision that no longer exists. Refresh and try again.")
        if parent_id == child_id:
            raise ValueError("A decision cannot depend on itself.")
        edge_key = (parent_id, child_id)
        if edge_key in seen:
            continue
        seen.add(edge_key)
        adjacency[parent_id].append(child_id)
        normalised.append({"from": parent_id, "to": child_id, "label": "prerequisite", "source": "user"})

    visiting, visited = set(), set()
    def visit(node: str):
        if node in visiting:
            raise ValueError("These links create a dependency cycle. Remove one link so prerequisite order remains possible.")
        if node in visited:
            return
        visiting.add(node)
        for child in adjacency[node]:
            visit(child)
        visiting.remove(node)
        visited.add(node)
    for node in adjacency:
        visit(node)

    previous_edges = copy.deepcopy((analysis.get("dependency_graph") or {}).get("edges", []))
    previous_signature = sorted((edge.get("from"), edge.get("to")) for edge in previous_edges)
    new_signature = sorted((edge.get("from"), edge.get("to")) for edge in normalised)
    analysis["dependency_graph"] = {"nodes": [], "edges": normalised, "customized": True, "is_acyclic": True}
    refresh_dependency_workflow(analysis)

    if previous_signature != new_signature:
        analysis.setdefault("dependency_log", [])
        revision = (analysis["dependency_log"][0].get("revision", len(analysis["dependency_log"])) + 1) if analysis["dependency_log"] else 1
        titles = {decision_id: decision["title"] for decision_id, decision in by_id.items()}
        def readable(edges):
            return [
                {"from": edge["from"], "to": edge["to"],
                 "label": f"{titles.get(edge['from'], edge['from'])} → {titles.get(edge['to'], edge['to'])}"}
                for edge in edges
            ]
        before_readable = readable(previous_edges)
        after_readable = readable(normalised)
        touched = sorted({edge["from"] for edge in previous_edges + normalised} | {edge["to"] for edge in previous_edges + normalised})
        analysis["dependency_log"].insert(0, {
            "revision": revision,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "before": before_readable,
            "after": after_readable,
            "affected_decisions": [titles[x] for x in touched if x in titles],
            "summary": f"Dependency model changed from {len(previous_edges)} to {len(normalised)} prerequisite links."
        })
    return analysis


def _decision_scope_snapshot(analysis: dict[str, Any], decision: dict) -> dict:
    title = decision["title"]
    decision_id = decision["id"]
    related_item_ids = {f"missing-{decision_id}", f"clar-{decision_id}"}
    requirement_rows = [
        {"id": item.get("id"), "text": item.get("text"), "status": item.get("status"), "provenance": item.get("provenance")}
        for item in analysis.get("items", [])
        if item.get("id") in related_item_ids or (item.get("text") == title and item.get("category") == decision.get("category"))
    ]
    deliverable_rows = [
        {"id": item.get("id"), "text": item.get("text"), "status": item.get("status")}
        for item in analysis.get("deliverables", [])
        if item.get("text", "").casefold().startswith(title.casefold())
    ]
    section_by_key = {
        "pages": ["deliverables", "unresolved_fields"],
        "features": ["confirmed_requirements", "deliverables", "unresolved_fields"],
        "audience": ["confirmed_requirements", "unresolved_fields"],
        "content": ["responsibilities", "unresolved_fields"],
        "deadline": ["constraints", "unresolved_fields"],
        "acceptance": ["acceptance_criteria", "unresolved_fields"],
        "platform": ["confirmed_requirements", "unresolved_fields"],
        "integrations": ["confirmed_requirements", "unresolved_fields"],
        "responsibilities": ["responsibilities", "unresolved_fields"],
        "design": ["confirmed_requirements", "unresolved_fields"],
        "budget": ["constraints", "unresolved_fields"],
        "usability": ["acceptance_criteria", "confirmed_requirements", "unresolved_fields"],
        "security": ["constraints", "confirmed_requirements", "unresolved_fields"],
        "reliability": ["constraints", "confirmed_requirements", "unresolved_fields"]
    }
    brief = brief_view_with_user_edits(analysis)
    brief_sections = {name: copy.deepcopy(brief.get(name, [])) for name in section_by_key.get(decision.get("key"), ["unresolved_fields"])}
    questions = [
        {"id": q.get("id"), "decision_id": q.get("decision_id"), "question": q.get("question"), "ready": q.get("ready", True), "blocked_by": q.get("blocked_by", [])}
        for q in analysis.get("questions", [])
    ]
    return {
        "answer": decision.get("answer", ""),
        "status": decision.get("status", "Missing"),
        "client_confirmed": bool(decision.get("client_confirmed")),
        "requirements": requirement_rows,
        "deliverables": deliverable_rows,
        "unresolved_fields": copy.deepcopy(brief.get("unresolved_fields", [])),
        "brief_sections": brief_sections,
        "questions": questions
    }


def _snapshot_changes(before: dict, after: dict, decision_id: str, analysis: dict) -> dict:
    before_questions = {q["id"]: q for q in before.get("questions", [])}
    after_questions = {q["id"]: q for q in after.get("questions", [])}
    newly_ready = [q["question"] for q in after_questions.values() if q.get("ready") and not before_questions.get(q["id"], {}).get("ready", False)]
    newly_blocked = [q["question"] for q in after_questions.values() if not q.get("ready") and before_questions.get(q["id"], {}).get("ready", True)]
    closed = [q["question"] for qid, q in before_questions.items() if qid not in after_questions]
    affected = []
    if before.get("requirements") != after.get("requirements"):
        affected.append("Requirement cards")
    if before.get("deliverables") != after.get("deliverables"):
        affected.append("Deliverables checklist")
    if before.get("unresolved_fields") != after.get("unresolved_fields"):
        affected.append("Open decisions")
    if before.get("brief_sections") != after.get("brief_sections"):
        affected.append("Project brief")
    if before.get("questions") != after.get("questions"):
        affected.append("Clarification queue and prerequisite readiness")
    return {
        "before": before,
        "after": after,
        "affected_areas": affected,
        "newly_ready_questions": newly_ready,
        "newly_blocked_questions": newly_blocked,
        "closed_questions": closed
    }

def _extract_date(text: str) -> list[str]:
    patterns = [
        r"\b(?:by|before|on|due|deadline(?: is)?|within)\s+(?:the\s+)?(?:\d{1,2}\s*(?:st|nd|rd|th)?\s+)?(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:\s+\d{1,2},?\s+\d{4})?",
        r"\b(?:within|in)\s+\d+\s+(?:day|days|week|weeks|month|months)\b",
        r"\b(?:today|tomorrow|next week|end of this month)\b",
        r"\b\d{4}-\d{2}-\d{2}\b",
    ]
    found=[]
    for p in patterns:
        for m in re.finditer(p, text, re.I):
            v=m.group(0)
            if v not in found: found.append(v)
    return found


def _extract_budget(text: str) -> list[str]:
    pat = r"(?:₹|rs\.?\s*|inr\s*)\s?\d[\d,]*(?:\.\d+)?(?:\s*(?:k| lakh| lakhs| crore))?|\$\s?\d[\d,]*(?:\.\d+)?|\b(?:budget|cost|price)\s*(?:of|is|:)?\s*\d[\d,]*(?:\.\d+)?"
    return list(dict.fromkeys(m.group(0).strip() for m in re.finditer(pat, text, re.I)))


AUDIENCE_PATTERNS = [
    r"\b(?:for|help|serve|support|used by|designed for|built for|intended for)\s+(?:the\s+)?((?:(?:college|university|school)\s+)?(?:students|teachers|customers|patients|employees|admins|users|freelancers|developers|children|parents))\b",
    r"\b((?:(?:college|university|school)\s+)?(?:students|teachers|customers|patients|employees|admins|users|freelancers|developers|children|parents))\s+(?:can|will|should|need|needs|learn|book|use|access|contact|manage|view)\b",
]


def _extract_audience_mentions(text: str) -> list[tuple[str, str]]:
    found=[]
    seen=set()
    for pattern in AUDIENCE_PATTERNS:
        for match in re.finditer(pattern, text, re.I):
            phrase=match.group(1).strip()
            key=phrase.casefold()
            if key not in seen:
                found.append((phrase, phrase))
                seen.add(key)
    return found


def _refresh_vague_links(missing: list[dict], vague: list[dict]) -> None:
    links = {
        "modern":"design", "attractive":"design", "professional":"design",
        "quickly":"deadline", "asap":"deadline", "soon":"deadline",
        "simple":"usability", "user-friendly":"usability", "easy to use":"usability",
        "secure":"security", "robust":"reliability", "scalable":"reliability",
        "seamless":"integrations", "best":"acceptance", "high quality":"acceptance"
    }
    by_key = {d["key"]: d for d in missing}
    catalog_titles = {d["key"]: d["title"] for d in DECISION_CATALOG}
    for v in vague:
        v.pop("linked_decision", None)
        key = links.get(v["term"])
        if not key:
            continue
        decision = by_key.get(key)
        if decision:
            state = ("client_confirmed" if decision.get("client_confirmed") else
                     "draft_saved" if decision.get("answered") else "open")
            v["linked_decision"] = {"id": decision["id"], "title": decision["title"], "status": state}
        else:
            v["linked_decision"] = {"title": catalog_titles.get(key, key.title()), "status": "covered"}


def analyze_request(request_text: str) -> dict[str, Any]:
    text=request_text.strip()
    lower=text.lower()
    items=[]
    seen=set()

    def add_item(category, status, text_value, quote, explanation, priority="Medium"):
        key=(category,status,text_value.lower())
        if key in seen: return
        seen.add(key)
        items.append({
            "id": f"req-{len(items)+1}", "category":category, "status":status,
            "text":text_value, "source_quote":quote or None, "explanation":explanation,
            "priority":priority, "evidence_valid": bool(quote and quote.casefold() in text.casefold()),
            "provenance":"original_request" if quote else "analysis"
        })

    # Extract explicit deliverable nouns with exact sentence-level evidence.
    sentences=_split_sentences(text)
    for label,pattern in DELIVERABLE_PATTERNS:
        m=re.search(pattern,text,re.I)
        if m:
            evidence=m.group(0)
            add_item("Deliverable","Confirmed",label,evidence,"The requested deliverable is explicitly named in the request.","High")

    # Explicitly stated target audiences (e.g. "for college students", "help customers").
    audience_mentions=_extract_audience_mentions(text)
    for audience, quote in audience_mentions:
        add_item("Users","Confirmed",f"Target users: {audience}",quote,
                 "The request explicitly identifies this user group.","Medium")

    # Explicit features, with the phrase as exact evidence.
    for label,patterns in FEATURE_TERMS:
        for p in patterns:
            m=re.search(p,text,re.I)
            if m:
                # The matched words are the smallest direct evidence for this feature.
                # Use the exact match, not a fixed-width slice that can cut words in half.
                quote=text[m.start():m.end()]
                add_item("Feature","Confirmed",label,quote,"This capability is explicitly mentioned in the request.","High")
                break

    # Extract explicit action/requirement sentences without repeating atomic facts already extracted.
    action_pattern=r"\b(build|create|develop|design|implement|include|support|provide|deliver|integrate|deploy|host|launch|must|should|need|needs|require|requires)\b"
    responsibility_pattern = r"\b(client|customer|i|we|our team|developer|you)\s+(will|should|must|can)\s+(provide|supply|approve|review|maintain|deliver)\b"
    for s in sentences:
        if not re.search(action_pattern,s,re.I):
            continue
        if any(term in s.lower() for term in ["modern","simple","quickly","asap","soon","user-friendly","robust","secure","seamless","attractive","professional"]):
            continue
        # Responsibility statements are represented by the dedicated Responsibility item below.
        if re.search(responsibility_pattern, s, re.I):
            continue
        if _extract_date(s) or _extract_budget(s):
            continue
        feature_hits = sum(1 for _, patterns in FEATURE_TERMS if _has(s, patterns))
        deliverable_hit = any(re.search(pattern, s, re.I) for _, pattern in DELIVERABLE_PATTERNS)
        # If a composite sentence is already covered by a deliverable and/or multiple atomic feature cards,
        # do not add the whole sentence again as a duplicate requirement card.
        if (deliverable_hit and feature_hits >= 1) or feature_hits >= 2:
            continue
        add_item("Explicit requirement","Confirmed",s,s,"The request directly states this requirement.","High")

    # Constraints with traceable phrases.
    dates=_extract_date(text)
    for d in dates:
        add_item("Constraint","Confirmed",f"Deadline / timing: {d}",d,"A specific timing constraint is stated.","High")
    budgets=_extract_budget(text)
    for b in budgets:
        add_item("Constraint","Confirmed",f"Budget / cost reference: {b}",b,"A budget or cost value is explicitly stated.","Medium")
    for token in ["desktop","mobile","android","ios","web","website","browser"]:
        if re.search(rf"\b{token}\b",text,re.I):
            m=re.search(rf"\b{token}\b",text,re.I)
            quote=m.group(0)
            add_item("Platform","Confirmed",f"Platform reference: {token.title()}",quote,"The request names this platform or access context.","Medium")

    # Vague expressions are separately classified as unclear even when inside a broader sentence.
    vague=[]
    for term,(why,q) in VAGUE_TERMS.items():
        for m in re.finditer(rf"(?<!\w){re.escape(term)}(?!\w)",text,re.I):
            quote=m.group(0)
            obj={"id":f"vague-{len(vague)+1}","term":term,"source_quote":quote,"explanation":why,"question":q,"priority":"High" if term in {"quickly","asap","soon","secure"} else "Medium"}
            if not any(v["term"]==term and v["source_quote"]==quote for v in vague): vague.append(obj)
            add_item("Ambiguous wording","Unclear",f"{term.title()} needs clarification",quote,why,obj["priority"])

    # Explicit responsibilities / ownership only if the request identifies them.
    responsibility_patterns=[r"\b(client|customer|i|we|our team|developer|you)\s+(will|should|must|can)\s+(provide|supply|approve|review|maintain|deliver)\b"]
    for p in responsibility_patterns:
        for m in re.finditer(p,text,re.I):
            sentence=next((s for s in sentences if re.search(p,s,re.I)), text[max(0,m.start()-20):min(len(text),m.end()+75)].strip())
            add_item("Responsibility","Confirmed",sentence,sentence,"The request assigns an explicit responsibility.","Medium")

    # Decide missing fields based only on explicit evidence.
    signals={
        "pages":_has(text,[r"\b\d+\s+pages?\b",r"\bpages?\s*[:=-]",r"\b\d+\s+screens?\b",r"\bhome page\b",r"\babout page\b"]),
        "features":len([x for x in items if x["category"]=="Feature"])>0 or _has(text,[r"\bfeatures?\s*[:=-]",r"\bfunctionality\b",r"\bfunctions?\b"]),
        "audience":bool(audience_mentions),
        "content":_has(text,[r"\bcontent\b",r"\bimages?\b",r"\blogo\b",r"\bassets?\b",r"\bprovided by\b"]),
        "deadline":bool(dates) or _has(text,[r"\bdeadline\b",r"\bdue date\b",r"\btimeline\b",r"\blaunch date\b"]),
        "acceptance":_has(text,[r"\bacceptance criteria\b",r"\bdefinition of done\b",r"\bconsidered complete\b",r"\bsuccess criteria\b"]),
        "platform":_has(text,[r"\bdesktop\b",r"\bmobile\b",r"\bandroid\b",r"\bios\b",r"\bweb\b",r"\bwebsite\b",r"\bweb app\b",r"\bbrowser\b"]),
        "integrations":_has(text,[r"\bintegrat(e|ion|ions|ing)\b",r"\bapi(s)?\b",r"\bpayment gateway\b",r"\bconnect to\b"]),
        "responsibilities":_has(text,[r"\b(client|customer|i|we|our team|developer|you)\s+(will|should|must|can)\s+(provide|supply|approve|review|maintain|deliver)\b"]),
        "design":_has(text,[r"\bdesign reference\b",r"\bbrand guideline\b",r"\bwireframe\b",r"\bfigma\b",r"\bdesign system\b"]),
        "budget":bool(budgets) or _has(text,[r"\bbudget\b",r"\bcost limit\b"]),
        "usability":_has(text,[r"\busability (?:criteria|requirements|testing)\b",r"\baccessibility (?:standards|requirements)\b",r"\bWCAG\b",r"\bkeyboard navigation\b",r"\bscreen reader\b",r"\btask completion target\b"]),
        "security":_has(text,[r"\bsecurity requirements?\b",r"\bdata protection requirements?\b",r"\bencryption\b",r"\bmulti[- ]factor authentication\b",r"\bmfa\b",r"\brole[- ]based access\b",r"\bOWASP\b"]),
        "reliability":_has(text,[r"\b\d+(?:\.\d+)?%\s*(?:uptime|availability)\b",r"\bperformance targets?\b",r"\bload targets?\b",r"\bconcurrent users\b",r"\brequests per second\b",r"\breliability requirements?\b",r"\bscalability requirements?\b",r"\bresponse time target\b"]),
    }

    # The project type itself does not imply all of its conventional features.
    missing=[]
    for d in DECISION_CATALOG:
        if not signals[d["key"]]:
            item={**d,"id":f"gap-{len(missing)+1}","status":"Missing","answer":"","answered":False,"client_confirmed":False}
            missing.append(item)

    # Add missing requirements as analysis items, no source quote because absence has no quote.
    for d in missing:
        add_item(d["category"],"Missing",d["title"],None,d["description"],d["priority"])

    # Adaptive question order, priority-first.
    priority_order={"High":0,"Medium":1,"Low":2}
    missing.sort(key=lambda x:(priority_order[x["priority"]],x["title"]))
    for i,d in enumerate(missing,1): d["id"]=f"gap-{i}"
    # Link vague signals only after sorted, stable decision IDs have been assigned.
    _refresh_vague_links(missing, vague)
    dependency_graph = _build_dependency_graph(missing)
    questions = _build_questions(missing, vague, dependency_graph["edges"])

    # Confirmed-only brief. User-facing editing is allowed, but initial generated statements must be safe.
    confirmed=[i["text"] for i in items if i["status"]=="Confirmed"]
    named_deliverables=list(dict.fromkeys(i["text"] for i in items if i["category"]=="Deliverable" and i["status"]=="Confirmed"))
    named_features=list(dict.fromkeys(i["text"] for i in items if i["category"]=="Feature" and i["status"]=="Confirmed"))
    stated_constraints=list(dict.fromkeys(i["text"] for i in items if i["category"]=="Constraint" and i["status"]=="Confirmed"))
    stated_responsibilities=list(dict.fromkeys(i["text"] for i in items if i["category"]=="Responsibility" and i["status"]=="Confirmed"))
    stated_audiences=list(dict.fromkeys(i["text"].replace("Target users: ", "") for i in items if i["category"]=="Users" and i["status"]=="Confirmed"))
    overview_parts=[]
    if named_deliverables:
        overview_parts.append("Proposed deliverable: " + ", ".join(named_deliverables) + ".")
    if named_features:
        overview_parts.append("Explicitly requested capabilities: " + "; ".join(x.rstrip(" .;") for x in named_features) + ".")
    if stated_audiences:
        overview_parts.append("Target users: " + ", ".join(x.rstrip(" .;") for x in stated_audiences) + ".")
    if stated_constraints:
        overview_parts.append("Stated constraints: " + "; ".join(x.rstrip(" .;") for x in stated_constraints) + ".")
    if stated_responsibilities:
        overview_parts.append("Stated responsibilities: " + "; ".join(x.rstrip(" .;") for x in stated_responsibilities) + ".")
    overview_parts.append("Other scope details remain to be confirmed." if missing else "This draft reflects the details explicitly stated in the request.")
    overview=" ".join(overview_parts) if len(overview_parts)>1 else (overview_parts[0] if overview_parts else "To be confirmed — the request does not yet state enough explicit requirements to define the project scope.")
    deliverables=[]
    for i in items:
        if i["category"] in {"Deliverable","Feature","Explicit requirement"} and i["status"]=="Confirmed":
            deliverables.append({"id":f"del-{len(deliverables)+1}","text":i["text"],"status":"Confirmed","source_quote":i["source_quote"]})
    for d in missing:
        deliverables.append({"id":f"del-{len(deliverables)+1}","text":d["title"],"status":"To be confirmed","source_quote":None})

    completeness=[]
    groups=[("Deliverables", any(x["category"]=="Deliverable" and x["status"]=="Confirmed" for x in items)),
            ("Features", signals["features"]),("Users",signals["audience"]),("Content",signals["content"]),
            ("Timeline",signals["deadline"]),("Responsibilities",signals["responsibilities"]),
            ("Acceptance",signals["acceptance"]),("Platform",signals["platform"]),
            ("Integrations",signals["integrations"]),("Usability",signals["usability"]),
            ("Security",signals["security"]),("Reliability",signals["reliability"])]
    for name,ok in groups:
        completeness.append({"name":name,"status":"Covered" if ok else "Needs clarification","complete":bool(ok),"base_complete":bool(ok)})

    return {
        "original_request":text,
        "summary": f"Found {sum(1 for i in items if i['status']=='Confirmed')} explicit items, {sum(1 for i in items if i['status']=='Unclear')} unclear statements and {len(missing)} missing decisions.",
        "items":items,"vague_terms":vague,"missing_decisions":missing,"questions":questions,
        "dependency_graph":dependency_graph,
        "dependency_log":[],
        "change_log":[],
        "deliverables":deliverables,
        "completeness":completeness,
        "brief":{
            "project_title":"Project brief — To be confirmed",
            "overview":overview,
            "objectives":confirmed[:5],
            "confirmed_requirements":confirmed,
            "constraints":[i["text"] for i in items if i["category"]=="Constraint" and i["status"]=="Confirmed"],
            "responsibilities":[i["text"] for i in items if i["category"]=="Responsibility" and i["status"]=="Confirmed"],
            "deliverables":deliverables,
            "acceptance_criteria": ["To be confirmed — client acceptance conditions have not been specified."],
            "unresolved_fields":[d["title"] for d in missing]
        },
        "engine":"local_rules",
        "client_confirmed_answer_count":0
    }


def apply_answer(analysis: dict[str, Any], decision_id: str, answer: str, client_confirmed: bool) -> dict[str, Any]:
    answer = answer.strip()
    analysis.setdefault("change_log", [])
    decision = next((d for d in analysis.get("missing_decisions", []) if d["id"] == decision_id), None)
    if decision is None:
        return analysis

    old_answer = decision.get("answer", "")
    old_status = decision.get("status", "Missing")
    old_confirmed = bool(decision.get("client_confirmed"))
    new_confirmed = bool(client_confirmed and answer)
    if old_answer == answer and old_confirmed == new_confirmed:
        # Idempotent save: refreshing or double-clicking Save does not create fake history.
        return analysis

    before = _decision_scope_snapshot(analysis, decision)
    decision["answer"] = answer
    decision["answered"] = bool(answer)
    decision["client_confirmed"] = new_confirmed
    decision["status"] = "Confirmed" if new_confirmed else ("Answered — pending client confirmation" if answer else "Missing")
    decision["provenance"] = "client_confirmed_clarification" if new_confirmed else ("user_draft_answer" if answer else "not_provided")

    clarification_item_id = f"clar-{decision_id}"
    analysis["items"] = [x for x in analysis.get("items", []) if not (
        x.get("id") == clarification_item_id or
        (x.get("category") == decision["category"] and x.get("text") == decision["title"] and x.get("status") == "Missing")
    )]
    if new_confirmed:
        analysis["items"].append({
            "id": clarification_item_id, "category": decision["category"], "status": "Confirmed",
            "text": f"{decision['title']}: {answer}",
            "source_quote": f"Client-confirmed clarification: {answer}",
            "explanation": "Recorded as confirmed by the user as a client-provided answer. Review the source conversation before relying on it.",
            "priority": decision["priority"], "evidence_valid": False,
            "provenance": "client_confirmed_clarification"
        })
    else:
        analysis["items"].append({
            "id": f"missing-{decision_id}", "category": decision["category"], "status": "Missing",
            "text": decision["title"], "source_quote": None, "explanation": decision["description"],
            "priority": decision["priority"], "evidence_valid": False, "provenance": "analysis"
        })

    # Keep vague-term links, dependency blockers and question ranking in sync.
    _refresh_vague_links(analysis.get("missing_decisions", []), analysis.get("vague_terms", []))
    refresh_dependency_workflow(analysis)

    # Rebuild deliverables from evidence-backed source items and explicit client confirmations.
    deliverables = []
    seen_deliverables = set()
    for item in analysis.get("items", []):
        if item.get("status") != "Confirmed" or item.get("provenance") == "user_draft_answer":
            continue
        if item.get("category") not in {"Deliverable", "Feature", "Explicit requirement"} and item.get("provenance") != "client_confirmed_clarification":
            continue
        label = item.get("text", "").strip()
        key = _question_text_key(label)
        if not label or key in seen_deliverables:
            continue
        seen_deliverables.add(key)
        deliverables.append({
            "id": f"del-{len(deliverables)+1}", "text": label, "status": "Confirmed",
            "source_quote": item.get("source_quote")
        })
    for d in analysis["missing_decisions"]:
        label = f"{d['title']}: {d['answer']}" if d.get("client_confirmed") else d["title"]
        status = "Confirmed" if d.get("client_confirmed") else "To be confirmed"
        key = _question_text_key(label)
        if key in seen_deliverables:
            continue
        seen_deliverables.add(key)
        deliverables.append({
            "id": f"del-{len(deliverables)+1}", "text": label, "status": status,
            "source_quote": f"Client-confirmed clarification: {d['answer']}" if d.get("client_confirmed") else None
        })

    confirmed = [i["text"] for i in analysis["items"] if i.get("status") == "Confirmed"]
    unresolved = [d["title"] for d in analysis["missing_decisions"] if not d.get("client_confirmed")]
    original_constraints = [i["text"] for i in analysis["items"] if i.get("category") == "Constraint" and i.get("status") == "Confirmed" and i.get("provenance") != "client_confirmed_clarification"]
    original_responsibilities = [i["text"] for i in analysis["items"] if i.get("category") == "Responsibility" and i.get("status") == "Confirmed" and i.get("provenance") != "client_confirmed_clarification"]
    confirmed_constraints = original_constraints + [d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"] in {"deadline", "budget"}]
    confirmed_responsibilities = original_responsibilities + [d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"] == "responsibilities"]
    acceptance = [d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"] == "acceptance"]

    analysis["deliverables"] = deliverables
    analysis["summary"] = f"{sum(1 for i in analysis['items'] if i.get('status') == 'Confirmed')} confirmed items · {sum(1 for i in analysis['items'] if i.get('status') == 'Unclear')} unclear statements · {len(unresolved)} unresolved decisions."
    analysis["client_confirmed_answer_count"] = sum(1 for d in analysis["missing_decisions"] if d.get("client_confirmed"))
    analysis["brief"]["confirmed_requirements"] = confirmed
    analysis["brief"]["unresolved_fields"] = unresolved
    analysis["brief"]["deliverables"] = deliverables
    analysis["brief"]["constraints"] = list(dict.fromkeys(confirmed_constraints))
    analysis["brief"]["responsibilities"] = list(dict.fromkeys(confirmed_responsibilities))
    analysis["brief"]["acceptance_criteria"] = acceptance or ["To be confirmed — client acceptance conditions have not been specified."]

    signal_key_map = {
        "Pages or screens": "Deliverables", "Required functionality": "Features", "Target users": "Users",
        "Content and assets": "Content", "Timeline and milestones": "Timeline", "Definition of done": "Acceptance",
        "Target platform and devices": "Platform", "External integrations": "Integrations",
        "Responsibilities and approvals": "Responsibilities", "Design references and criteria": "Design",
        "Budget or effort constraints": "Constraints", "Usability and accessibility expectations": "Usability",
        "Security and data-protection requirements": "Security", "Reliability and scale targets": "Reliability"
    }
    confirmed_categories = {signal_key_map.get(d["title"]) for d in analysis["missing_decisions"] if d.get("client_confirmed")}
    for category in analysis.get("completeness", []):
        base = category.get("base_complete", category.get("complete", False))
        complete = bool(base or category.get("name") in confirmed_categories)
        category["complete"] = complete
        category["status"] = "Covered" if complete else "Needs clarification"

    after = _decision_scope_snapshot(analysis, decision)
    scope_diff = _snapshot_changes(before, after, decision_id, analysis)
    # Capture the full transitive impact path, not only immediate children.
    children_by_id = {d["id"]: [] for d in analysis["missing_decisions"]}
    for edge in analysis.get("dependency_graph", {}).get("edges", []):
        if edge.get("from") in children_by_id and edge.get("to") in children_by_id:
            children_by_id[edge["from"]].append(edge["to"])
    downstream_ids = []
    visited_downstream = set()
    frontier = list(children_by_id.get(decision_id, []))
    while frontier:
        candidate = frontier.pop(0)
        if candidate == decision_id or candidate in visited_downstream:
            continue
        visited_downstream.add(candidate)
        downstream_ids.append(candidate)
        frontier.extend(children_by_id.get(candidate, []))
    by_id = {d["id"]: d for d in analysis["missing_decisions"]}
    scope_diff["downstream_decisions"] = [by_id[x]["title"] for x in downstream_ids if x in by_id]
    scope_diff["impact_summary"] = (
        f"{decision['title']} changed from {old_status.lower()} to {decision['status'].lower()}. "
        + ("The answer unblocked dependent clarification." if scope_diff["newly_ready_questions"] else "")
        + (" Open clarification was closed." if scope_diff["closed_questions"] else "")
        + (" Affected scope sections: " + ", ".join(scope_diff["affected_areas"]) + "." if scope_diff["affected_areas"] else "")
    ).strip()
    revision = (analysis["change_log"][0].get("revision", len(analysis["change_log"])) + 1) if analysis["change_log"] else 1
    analysis["change_log"].insert(0, {
        "id": f"change-{revision}", "revision": revision,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "decision_id": decision_id, "decision": decision["title"],
        "previous_answer": old_answer or "No answer recorded",
        "new_answer": answer or "Answer cleared",
        "previous_status": old_status, "new_status": decision["status"],
        "client_confirmed": bool(decision["client_confirmed"]),
        "affected_areas": scope_diff["affected_areas"],
        "scope_diff": scope_diff
    })
    return analysis

