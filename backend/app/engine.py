from __future__ import annotations
import re
from typing import Any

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


def _build_questions(missing: list[dict], vague: list[dict]) -> list[dict]:
    """Build one prioritised question per open decision and suppress duplicate vague-term prompts."""
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    confirmed_keys = {d["key"] for d in missing if d.get("client_confirmed")}
    open_decisions = [d for d in missing if not d.get("client_confirmed")]
    questions = []
    for d in open_decisions:
        questions.append({
            "id": f"q-{d['id']}", "decision_id": d["id"],
            "priority": d["priority"], "question": d["question"],
            "reason": d["description"],
            "status": "Draft answer saved — client confirmation pending" if d.get("answered") else "Open"
        })

    # These vague terms are already addressed by the corresponding structured decision.
    related_decision = {
        "modern": "design", "attractive": "design", "professional": "design",
        "quickly": "deadline", "asap": "deadline", "soon": "deadline"
    }
    seen = {_question_text_key(q["question"]) for q in questions}
    for v in vague:
        related = related_decision.get(v["term"])
        if related and (related in confirmed_keys or any(d["key"] == related for d in open_decisions)):
            continue
        key = _question_text_key(v["question"])
        if key in seen:
            continue
        questions.append({
            "id": f"q-{v['id']}", "decision_id": v["id"],
            "priority": v["priority"], "question": v["question"],
            "reason": f"Clarify vague term: {v['term']}", "status": "Open"
        })
        seen.add(key)

    questions.sort(key=lambda q: (priority_order.get(q["priority"], 2), q["id"]))
    return questions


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
    links={
        "modern":"design", "attractive":"design", "professional":"design",
        "quickly":"deadline", "asap":"deadline", "soon":"deadline"
    }
    by_key={d["key"]:d for d in missing}
    for v in vague:
        v.pop("linked_decision", None)
        key=links.get(v["term"])
        decision=by_key.get(key) if key else None
        if decision:
            state=("client_confirmed" if decision.get("client_confirmed") else
                   "draft_saved" if decision.get("answered") else "open")
            v["linked_decision"]={"id":decision["id"],"title":decision["title"],"status":state}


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
        "design":not any(v["term"] in lower for v in vague if v["term"] in {"modern","attractive","professional","simple"}) and _has(text,[r"\bdesign reference\b",r"\bbrand guideline\b",r"\bwireframe\b",r"\bfigma\b"]),
        "budget":bool(budgets) or _has(text,[r"\bbudget\b",r"\bcost limit\b"]),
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

    # Dependency links between active gaps only; display as proposed dependencies.
    active={d["key"]:d for d in missing}
    edges=[]
    for d in missing:
        for parent in d["depends_on"]:
            if parent in active:
                edges.append({"from":active[parent]["id"],"to":d["id"],"label":"may influence"})

    questions=_build_questions(missing,vague)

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
            ("Acceptance",signals["acceptance"]),("Platform",signals["platform"])]
    for name,ok in groups:
        completeness.append({"name":name,"status":"Covered" if ok else "Needs clarification","complete":bool(ok),"base_complete":bool(ok)})

    return {
        "original_request":text,
        "summary": f"Found {sum(1 for i in items if i['status']=='Confirmed')} explicit items, {sum(1 for i in items if i['status']=='Unclear')} unclear statements and {len(missing)} missing decisions.",
        "items":items,"vague_terms":vague,"missing_decisions":missing,"questions":questions,
        "dependency_graph":{"nodes":[{"id":d["id"],"label":d["title"],"priority":d["priority"],"category":d["category"]} for d in missing],"edges":edges},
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
    answer=answer.strip()
    analysis.setdefault("change_log", [])
    decision = next((d for d in analysis.get("missing_decisions", []) if d["id"] == decision_id), None)
    if decision is None:
        return analysis

    old_answer=decision.get("answer", "")
    old_status=decision.get("status", "Missing")
    decision["answer"]=answer
    decision["answered"]=bool(answer)
    decision["client_confirmed"]=bool(client_confirmed and answer)
    decision["status"]="Confirmed" if decision["client_confirmed"] else ("Answered — pending client confirmation" if answer else "Missing")
    decision["provenance"]="client_confirmed_clarification" if decision["client_confirmed"] else ("user_draft_answer" if answer else "not_provided")

    # Replace, rather than accumulate, the generated clarification item. This also handles
    # reverting a previously confirmed answer back to an unconfirmed draft.
    clarification_item_id=f"clar-{decision_id}"
    # Remove both the prior generated clarification and the original Missing card.
    # The Missing card is restored if the answer is only a draft or is later reopened.
    analysis["items"]=[x for x in analysis.get("items", []) if not (
        x.get("id") == clarification_item_id or
        (x.get("category") == decision["category"] and x.get("text") == decision["title"] and x.get("status") == "Missing")
    )]
    if decision["client_confirmed"]:
        analysis["items"].append({
            "id":clarification_item_id,"category":decision["category"],"status":"Confirmed",
            "text":f"{decision['title']}: {answer}",
            "source_quote":f"Client-confirmed clarification: {answer}",
            "explanation":"Recorded as confirmed by the user as a client-provided answer. Review the source conversation before relying on it.",
            "priority":decision["priority"],"evidence_valid":False,
            "provenance":"client_confirmed_clarification"
        })
    else:
        analysis["items"].append({
            "id":f"missing-{decision_id}","category":decision["category"],"status":"Missing",
            "text":decision["title"],"source_quote":None,"explanation":decision["description"],
            "priority":decision["priority"],"evidence_valid":False,"provenance":"analysis"
        })

    downstream=[x["title"] for x in DECISION_CATALOG if decision["key"] in x.get("depends_on",[])]
    affected=[f"{decision['title']} clarification status", "Project brief unresolved-items section", "Deliverables checklist"]
    affected += [f"Related decision: {x}" for x in downstream]
    analysis["change_log"].insert(0, {
        "id":f"change-{len(analysis['change_log'])+1}",
        "decision":decision["title"],"previous_answer":old_answer or "No answer recorded",
        "new_answer":answer,"previous_status":old_status,
        "new_status":decision["status"],"client_confirmed":bool(decision["client_confirmed"]),
        "affected_areas":affected
    })

    # Keep vague-term panels linked to the current clarification status.
    _refresh_vague_links(analysis.get("missing_decisions", []), analysis.get("vague_terms", []))
    # Rebuild questions from current states so draft answers remain open and a reverted
    # confirmation correctly reopens its question. Duplicate vague-term prompts are suppressed.
    analysis["questions"]=_build_questions(analysis.get("missing_decisions", []), analysis.get("vague_terms", []))

    # Rebuild the graph using only unresolved decisions.
    active={d["id"]:d for d in analysis["missing_decisions"] if not d.get("client_confirmed")}
    key_to_id={d["key"]:d["id"] for d in analysis["missing_decisions"] if d["id"] in active}
    edges=[]
    for d in active.values():
        for parent in d.get("depends_on", []):
            if parent in key_to_id:
                edges.append({"from":key_to_id[parent],"to":d["id"],"label":"may influence"})
    analysis["dependency_graph"]={
        "nodes":[{"id":d["id"],"label":d["title"],"priority":d["priority"],"category":d["category"]} for d in active.values()],
        "edges":edges
    }

    # Build a clean checklist from confirmed source-grounded requirements and current decisions.
    deliverables=[]
    seen_deliverables=set()
    for item in analysis.get("items", []):
        if item.get("status") != "Confirmed" or item.get("provenance") == "user_draft_answer":
            continue
        if item.get("category") not in {"Deliverable", "Feature", "Explicit requirement"} and item.get("provenance") != "client_confirmed_clarification":
            continue
        label=item.get("text", "").strip()
        key=_question_text_key(label)
        if not label or key in seen_deliverables:
            continue
        seen_deliverables.add(key)
        deliverables.append({
            "id":f"del-{len(deliverables)+1}", "text":label, "status":"Confirmed",
            "source_quote":item.get("source_quote")
        })
    for d in analysis["missing_decisions"]:
        if d.get("client_confirmed"):
            label=f"{d['title']}: {d['answer']}"
            status="Confirmed"
        else:
            label=d["title"]
            status="To be confirmed"
        key=_question_text_key(label)
        if key in seen_deliverables:
            continue
        seen_deliverables.add(key)
        deliverables.append({
            "id":f"del-{len(deliverables)+1}","text":label,"status":status,
            "source_quote":f"Client-confirmed clarification: {d['answer']}" if d.get("client_confirmed") else None
        })

    confirmed=[i["text"] for i in analysis["items"] if i.get("status")=="Confirmed"]
    unresolved=[d["title"] for d in analysis["missing_decisions"] if not d.get("client_confirmed")]
    original_constraints=[i["text"] for i in analysis["items"] if i.get("category")=="Constraint" and i.get("status")=="Confirmed" and i.get("provenance")!="client_confirmed_clarification"]
    original_responsibilities=[i["text"] for i in analysis["items"] if i.get("category")=="Responsibility" and i.get("status")=="Confirmed" and i.get("provenance")!="client_confirmed_clarification"]
    confirmed_constraints=original_constraints + [d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"] in {"deadline","budget"}]
    confirmed_responsibilities=original_responsibilities + [d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"]=="responsibilities"]
    acceptance=[d["answer"] for d in analysis["missing_decisions"] if d.get("client_confirmed") and d["key"]=="acceptance"]

    analysis["deliverables"]=deliverables
    analysis["summary"]=f"{sum(1 for i in analysis['items'] if i.get('status')=='Confirmed')} confirmed items · {sum(1 for i in analysis['items'] if i.get('status')=='Unclear')} unclear statements · {len(unresolved)} unresolved decisions."
    analysis["client_confirmed_answer_count"]=sum(1 for d in analysis["missing_decisions"] if d.get("client_confirmed"))
    analysis["brief"]["confirmed_requirements"]=confirmed
    analysis["brief"]["unresolved_fields"]=unresolved
    analysis["brief"]["deliverables"]=deliverables
    analysis["brief"]["constraints"]=list(dict.fromkeys(confirmed_constraints))
    analysis["brief"]["responsibilities"]=list(dict.fromkeys(confirmed_responsibilities))
    if acceptance:
        analysis["brief"]["acceptance_criteria"]=acceptance
    else:
        analysis["brief"]["acceptance_criteria"]=["To be confirmed — client acceptance conditions have not been specified."]

    signal_key_map={
        "Pages or screens":"Deliverables", "Required functionality":"Features", "Target users":"Users",
        "Content and assets":"Content", "Timeline and milestones":"Timeline", "Definition of done":"Acceptance",
        "Target platform and devices":"Platform", "External integrations":"Integrations",
        "Responsibilities and approvals":"Responsibilities", "Design references and criteria":"Design",
        "Budget or effort constraints":"Constraints"
    }
    confirmed_categories={signal_key_map.get(d["title"]) for d in analysis["missing_decisions"] if d.get("client_confirmed")}
    for c in analysis.get("completeness", []):
        base=c.get("base_complete", c.get("complete", False))
        complete=bool(base or c.get("name") in confirmed_categories)
        c["complete"]=complete
        c["status"]="Covered" if complete else "Needs clarification"
    return analysis

