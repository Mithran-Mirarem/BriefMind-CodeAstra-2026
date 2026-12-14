const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const state = {sessionId:null, session:null, analysis:null, brief:null, filter:'All', tab:'overview', checklist:new Set()};
const WORKSPACE_TOKEN = (() => {
  try {
    let token = localStorage.getItem('briefmind.workspace-token');
    if (!token) {
      token = (typeof crypto !== 'undefined' && crypto.randomUUID) ? crypto.randomUUID() : ('bm-' + Math.random().toString(36).slice(2) + '-' + Date.now() + '-' + Math.random().toString(36).slice(2));
      localStorage.setItem('briefmind.workspace-token', token);
    }
    return token;
  } catch { return 'briefmind-browser-' + Math.random().toString(36).slice(2) + '-' + Date.now(); }
})();

function esc(value='') {
  return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function showToast(message) {
  const el=$('#toast'); el.textContent=message; el.classList.add('show');
  clearTimeout(showToast.timer); showToast.timer=setTimeout(()=>el.classList.remove('show'),2600);
}
function loading(on) { $('#loading-overlay').classList.toggle('hidden',!on); $('#analyze-btn').disabled=on; }
function setPage(page) {
  $('#new-view').classList.toggle('hidden',page!=='new');
  $('#results-view').classList.toggle('hidden',page!=='results');
  $('#recent-view').classList.toggle('hidden',page!=='recent');
  $('#breadcrumb-current').textContent=page==='new'?'New analysis':page==='recent'?'Recent projects':(state.session?.title||'Project analysis');
  $('#nav-new').classList.toggle('active',page==='new');
  $('#nav-recent').classList.toggle('active',page==='recent');
}
function setTab(tab) {
  state.tab=tab;
  $$('.view-tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));
  $$('.tab-panel').forEach(p=>p.classList.toggle('active',p.id===`tab-${tab}`));
}
function dateLabel(iso) {
  try{return new Date(iso).toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});}catch{return '';}
}

async function api(url, options={}) {
  const response=await fetch(url,{headers:{'Content-Type':'application/json','X-Workspace-Token':WORKSPACE_TOKEN,...(options.headers||{})},...options});
  const type=response.headers.get('content-type')||'';
  const data=type.includes('application/json')?await response.json():await response.text();
  if(!response.ok) throw new Error(data.detail||data||`Request failed (${response.status})`);
  return data;
}

async function refreshRecent() {
  try {
    const data=await api('/api/sessions');
    const list=$('#recent-list');
    if(!data.sessions.length){list.innerHTML='<div class="recent-empty">Your analyses will appear here.</div>';return;}
    list.innerHTML=data.sessions.map(s=>`<button class="recent-item" data-open-session="${esc(s.id)}"><strong>${esc(s.title)}</strong><small>${esc(dateLabel(s.updated_at))} · ${esc(s.summary||'Saved project')}</small></button>`).join('');
    list.querySelectorAll('[data-open-session]').forEach(b=>b.addEventListener('click',()=>openSession(b.dataset.openSession)));
  } catch(e) { console.warn('Recent list unavailable',e); }
}

async function analyze() {
  const input=$('#request-input').value.trim();
  $('#input-error').textContent='';
  if(input.length<12){$('#input-error').textContent='Please paste a little more detail (at least 12 characters).';$('#request-input').focus();return;}
  loading(true);
  try {
    const result=await api('/api/analyze',{method:'POST',body:JSON.stringify({request_text:input,use_ai:$('#enable-ai-assist').checked})});
    state.sessionId=result.session_id;
    $('#engine-label').textContent=result.ai_status==='gemini_advisory'?'Local analysis + Gemini advisory · Human-reviewed':'Local analysis · Human-reviewed';
    state.analysis=result.analysis;
    state.brief=result.analysis.brief;
    state.session={id:result.session_id,title:result.title,original_request:input,analysis:result.analysis,brief:result.analysis.brief};
    state.checklist=new Set();
    renderResults();
    setPage('results');setTab('overview');
    await refreshRecent();
    showToast(result.ai_status==='gemini_advisory'?'Local analysis complete; Gemini suggestions are advisory only.':'Analysis complete · Local evidence engine used.');
  } catch(e) { $('#input-error').textContent=e.message||'Could not analyse this request. Please try again.'; }
  finally {loading(false);}
}

async function openSession(id) {
  try {
    const data=await api(`/api/sessions/${id}`);
    state.sessionId=data.id;state.session=data;state.analysis=data.analysis;state.brief=data.brief;state.checklist=new Set();
    renderResults();setPage('results');setTab('overview');
  } catch(e){showToast(e.message);}
}

function statusClass(status) {
  if(status==='Confirmed')return 'confirmed';
  if(status==='Unclear')return 'unclear';
  if(status==='Missing')return 'missing';
  return 'pending';
}
function itemStatusText(item) {
  if(item.status==='Answered — pending client confirmation') return 'Pending client confirmation';
  return item.status;
}
function sourceMarkup(text, items) {
  const ranges=[];
  [...items].filter(i=>i.source_quote && i.evidence_valid).sort((a,b)=>a.source_quote.length-b.source_quote.length).forEach(item=>{
    let start=0;const q=item.source_quote;
    while(start<text.length){const idx=text.toLowerCase().indexOf(q.toLowerCase(),start);if(idx<0)break;
      if(!ranges.some(r=>idx<r.end&&idx+q.length>r.start))ranges.push({start:idx,end:idx+q.length,kind:item.status==='Unclear'?'unclear':'confirmed'});
      start=idx+q.length;
    }
  });
  ranges.sort((a,b)=>a.start-b.start);let out='',pos=0;
  for(const r of ranges){out+=esc(text.slice(pos,r.start))+`<mark class="source-mark ${r.kind}">${esc(text.slice(r.start,r.end))}</mark>`;pos=r.end;}
  return out+esc(text.slice(pos));
}

function renderResults() {
  const a=state.analysis; if(!a)return;
  const title=state.session?.title||'Project analysis';
  $('#result-title').textContent=title;
  $('#result-summary').textContent=a.summary;
  const confirmed=a.items.filter(i=>i.status==='Confirmed').length;
  const unclear=a.items.filter(i=>i.status==='Unclear').length;
  const missing=a.missing_decisions.filter(d=>!d.client_confirmed).length;
  $('#metrics-grid').innerHTML=`
    <div class="metric-card"><div class="metric-icon blue">◎</div><div><div class="metric-value">${a.items.length}</div><div class="metric-label">Items reviewed</div></div></div>
    <div class="metric-card"><div class="metric-icon green">✓</div><div><div class="metric-value">${confirmed}</div><div class="metric-label">Confirmed</div></div></div>
    <div class="metric-card"><div class="metric-icon amber">~</div><div><div class="metric-value">${unclear}</div><div class="metric-label">Unclear wording</div></div></div>
    <div class="metric-card"><div class="metric-icon red">?</div><div><div class="metric-value">${missing}</div><div class="metric-label">Open decisions</div></div></div>`;
  $('#question-tab-count').textContent=String(a.questions.length).padStart(2,'0');
  $('#source-text').innerHTML=sourceMarkup(a.original_request,a.items);
  $('#coverage-list').innerHTML=a.completeness.map(c=>`<div class="coverage-item"><div class="coverage-head"><strong>${esc(c.name)}</strong><span>${c.complete?'Specified':'Not specified'}</span></div><div class="coverage-bar"><span class="${c.complete?'':'empty'}" style="width:${c.complete?100:17}%"></span></div></div>`).join('');
  renderRequirementCards();renderAiSuggestions();renderVague();renderDependencyMap();renderQuestions();renderBrief();renderChanges();
}

function renderAiSuggestions() {
  const suggestions=state.analysis.ai_suggestions||[];
  const panel=$('#ai-suggestions-panel');
  if(!suggestions.length){panel.classList.add('hidden');return;}
  panel.classList.remove('hidden');
  $('#ai-model-label').textContent=`ADVISORY · ${esc(state.analysis.ai_model||'GEMINI')}`;
  $('#ai-summary').textContent=state.analysis.ai_summary||'Review these suggestions manually against the original request.';
  $('#ai-suggestions-list').innerHTML=suggestions.map(item=>`<article class="ai-suggestion-card"><div class="requirement-top"><span class="requirement-category">${esc(item.category||'Suggestion')}</span><span class="status-badge pending">Suggested: ${esc(item.status||'Review')}</span></div><h3>${esc(item.text)}</h3><p>${esc(item.explanation||'Review this suggestion against the original wording.')}</p>${item.source_quote?`<div class="evidence-quote">“${esc(item.source_quote)}”</div>`:'<div class="evidence-quote">No source phrase — verify this as a possible missing decision.</div>'}</article>`).join('');
}

function renderRequirementCards() {
  const items=state.analysis.items.filter(i=>state.filter==='All'||i.status===state.filter|| (state.filter==='Missing'&&i.status==='Missing'));
  $('#requirements-list').innerHTML=items.length?items.map(item=>`<article class="requirement-card"><div class="requirement-top"><span class="requirement-category">${esc(item.category)}</span><span class="status-badge ${statusClass(item.status)}">${esc(itemStatusText(item))}</span></div><h3>${esc(item.text)}</h3><p>${esc(item.explanation)}</p>${item.source_quote?`<div class="evidence-quote">“${esc(item.source_quote)}”</div>`:'<div class="evidence-quote">No source phrase — this is an identified information gap.</div>'}</article>`).join(''):'<div class="no-results">No items in this category.</div>';
}
function renderVague() {
  const list=state.analysis.vague_terms||[];$('#vague-count').textContent=list.length;
  $('#vague-list').innerHTML=list.length?list.map(v=>{const status=v.linked_decision?.status;const linked=status==='covered'?`<strong>Covered by stated criteria:</strong> ${esc(v.linked_decision.title)}.`:v.linked_decision?`<strong>${status==='client_confirmed'?'Confirmed in':status==='draft_saved'?'Draft answer in':'Resolve in'}:</strong> ${esc(v.linked_decision.title)} clarification.`:`<strong>Review:</strong> ${esc(v.question)}`;return `<div class="vague-item"><span class="vague-term">${esc(v.term)}</span><span class="vague-explain">${esc(v.explanation)}<br>${linked}</span></div>`}).join(''):'<div class="empty-note">No common vague terms detected. Review the request manually for context-specific ambiguity.</div>';
}
function renderDependencyMap() {
  const graph=state.analysis.dependency_graph||{};
  const nodes=graph.nodes||[];
  const edges=graph.edges||[];
  if(!nodes.length){
    $('#dependency-map').innerHTML='<div class="empty-note">No unresolved decisions need dependency links for this request.</div>';
    $('#dependency-editor').innerHTML='';
    $('#edit-dependencies-btn').disabled=true;
    return;
  }
  $('#edit-dependencies-btn').disabled=false;
  const edgeByTo={};
  edges.forEach(e=>(edgeByTo[e.to]??=[]).push(e));
  const links=edges.length?`<div class="dependency-links"><div class="dependency-links-title">Prerequisite relationships</div>${edges.map(edge=>{const parent=nodes.find(x=>x.id===edge.from);const child=nodes.find(x=>x.id===edge.to);return parent&&child?`<div class="dependency-link-row"><span class="dependency-link-node">${esc(parent.label)}<small>${parent.status==='client_confirmed'?'Confirmed':parent.ready?'Ready':'Waiting'}</small></span><span class="dependency-link-arrow" aria-label="leads to">→</span><span class="dependency-link-node target">${esc(child.label)}<small>${child.status==='client_confirmed'?'Confirmed':child.ready?'Ready':'Waiting'}</small></span></div>`:''}).join('')}</div>`:'<div class="dependency-links-empty">No prerequisite links are defined. All open decisions can be considered independently.</div>';
  $('#dependency-map').innerHTML=links+nodes.map(n=>{
    const parents=edgeByTo[n.id]||[];
    const status=n.status==='client_confirmed'?'Client-confirmed':n.ready?'Ready to clarify':'Waiting for prerequisites';
    const parentText=parents.map(e=>{
      const parent=nodes.find(x=>x.id===e.from);
      return parent?esc(parent.label):'Unknown decision';
    });
    return `<article class="dependency-node-card ${n.status==='client_confirmed'?'resolved':n.ready?'ready':'blocked'}"><div class="dependency-node"><span class="dependency-symbol">${n.status==='client_confirmed'?'✓':n.ready?'◇':'↳'}</span><strong>${esc(n.label)}</strong><span class="node-priority">${esc(n.priority)}</span></div><div class="dependency-node-state">${esc(status)}</div><div class="dependency-prereqs">${parentText.length?`Prerequisites: ${parentText.join(' · ')}`:'No prerequisite decisions'}</div></article>`;
  }).join('');
  renderDependencyEditor();
}

function renderDependencyEditor() {
  const graph=state.analysis.dependency_graph||{};
  const nodes=graph.nodes||[];
  const edges=graph.edges||[];
  const edgeSet=new Set(edges.map(e=>`${e.from}->${e.to}`));
  const editor=$('#dependency-editor');
  if(!nodes.length){editor.innerHTML='';return;}
  editor.innerHTML=`<div class="dependency-editor-head"><strong>Configure prerequisites</strong><p>Choose which decisions must be client-confirmed before another question becomes ready. Remove a selection to make that question independent.</p></div><div class="dependency-editor-grid">${nodes.map(child=>{
    const options=nodes.filter(parent=>parent.id!==child.id).map(parent=>`<label class="dependency-option"><input type="checkbox" data-dep-child="${esc(child.id)}" value="${esc(parent.id)}" ${edgeSet.has(`${parent.id}->${child.id}`)?'checked':''}><span>${esc(parent.label)}</span></label>`).join('');
    return `<fieldset class="dependency-edit-field"><legend>${esc(child.label)}</legend><div class="dependency-options">${options}</div></fieldset>`;
  }).join('')}</div><div class="dependency-editor-actions"><button class="primary-button compact" id="save-dependencies-btn" type="button">Save dependency model</button><span class="dependency-editor-note">Cycles are rejected. Draft answers never unlock downstream decisions.</span></div>`;
  $('#save-dependencies-btn').addEventListener('click',saveDependencies);
}

async function saveDependencies() {
  const edges=[];
  $$('[data-dep-child]:checked').forEach(input=>edges.push({from:input.value,to:input.dataset.depChild}));
  const button=$('#save-dependencies-btn');
  button.disabled=true;
  try {
    const result=await api(`/api/sessions/${state.sessionId}/dependencies`,{method:'PUT',body:JSON.stringify({edges})});
    state.analysis=result.analysis;
    const latest=await api(`/api/sessions/${state.sessionId}`);
    state.session=latest;state.brief=latest.brief;
    renderResults();
    $('#dependency-editor').classList.add('hidden');
    $('#edit-dependencies-btn').setAttribute('aria-expanded','false');
    showToast(result.changed?'Prerequisites saved. Clarification order recalculated.':'Dependency model is unchanged.');
  } catch(e) {
    showToast(e.message||'Could not save dependency links.');
  } finally {
    if(button.isConnected) button.disabled=false;
  }
}

function renderChanges() {
  const changes=state.analysis.change_log||[];
  const dependencyChanges=state.analysis.dependency_log||[];
  const changeCards=changes.length?changes.slice(0,8).map(c=>{
    const diff=c.scope_diff||{};
    const before=diff.before||{};
    const after=diff.after||{};
    const requirementBefore=(before.requirements||[]).map(x=>`${x.status}: ${x.text}`);
    const requirementAfter=(after.requirements||[]).map(x=>`${x.status}: ${x.text}`);
    const deliverableBefore=(before.deliverables||[]).map(x=>`${x.status}: ${x.text}`);
    const deliverableAfter=(after.deliverables||[]).map(x=>`${x.status}: ${x.text}`);
    const sectionNames=Object.keys(after.brief_sections||{}).filter(k=>JSON.stringify((before.brief_sections||{})[k])!==JSON.stringify(after.brief_sections[k]));
    const sectionDiff=sectionNames.map(k=>({name:k,before:(before.brief_sections||{})[k],after:(after.brief_sections||{})[k]}));
    const formatSectionValues=values=>(values||[]).map(value=>{
      if(value&&typeof value==='object'){
        const label=value.text||value.title||JSON.stringify(value);
        return value.status?`${value.status}: ${label}`:String(label);
      }
      return String(value);
    }).join(' · ')||'Empty';
    const unresolvedChanged=JSON.stringify(before.unresolved_fields||[])!==JSON.stringify(after.unresolved_fields||[]);
    return `<article class="change-card"><div class="change-card-top"><h3>Revision ${esc(c.revision??'—')} · ${esc(c.decision)}</h3><span class="change-time">${esc(c.recorded_at?new Date(c.recorded_at).toLocaleString(): 'History')}</span></div><div class="change-pair"><div class="change-value"><strong>PREVIOUS</strong><span>${esc(c.previous_answer)}</span><small>${esc(c.previous_status||before.status||'')}</small></div><div class="change-value new"><strong>UPDATED</strong><span>${esc(c.new_answer)}</span><small>${esc(c.new_status||after.status||'')}</small></div></div><div class="change-affected"><strong>Impact:</strong> ${esc(diff.impact_summary|| (c.affected_areas||[]).join(' · ')||'No material scope change detected')}</div>${requirementBefore.length||requirementAfter.length?`<div class="change-diff-grid"><div><strong>Requirement before</strong>${requirementBefore.map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None recorded</span>'}</div><div><strong>Requirement after</strong>${requirementAfter.map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None recorded</span>'}</div></div>`:''}${deliverableBefore.length||deliverableAfter.length?`<div class="change-diff-grid"><div><strong>Deliverable before</strong>${deliverableBefore.map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None recorded</span>'}</div><div><strong>Deliverable after</strong>${deliverableAfter.map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None recorded</span>'}</div></div>`:''}${unresolvedChanged?`<div class="change-diff-grid"><div><strong>Open decisions before</strong>${(before.unresolved_fields||[]).map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None</span>'}</div><div><strong>Open decisions after</strong>${(after.unresolved_fields||[]).map(x=>`<span>${esc(x)}</span>`).join('')||'<span>None</span>'}</div></div>`:''}${sectionDiff.length?`<div class="change-section-diff"><strong>Brief fields changed</strong>${sectionDiff.map(x=>`<div><span>${esc(x.name.replaceAll('_',' '))}</span><small>Before: ${esc(formatSectionValues(x.before))}</small><small>After: ${esc(formatSectionValues(x.after))}</small></div>`).join('')}</div>`:''}${(diff.newly_ready_questions||[]).length?`<div class="change-unblocked"><strong>Now ready:</strong> ${(diff.newly_ready_questions||[]).map(esc).join(' · ')}</div>`:''}${(diff.newly_blocked_questions||[]).length?`<div class="change-blocked"><strong>Waiting again:</strong> ${(diff.newly_blocked_questions||[]).map(esc).join(' · ')}</div>`:''}${(diff.closed_questions||[]).length?`<div class="change-closed"><strong>Closed questions:</strong> ${(diff.closed_questions||[]).map(esc).join(' · ')}</div>`:''}${(diff.downstream_decisions||[]).length?`<div class="change-affected"><strong>Downstream decisions:</strong> ${(diff.downstream_decisions||[]).map(esc).join(' · ')}</div>`:''}<div class="${c.client_confirmed?'change-confirmed':'change-draft'}">${c.client_confirmed?'CLIENT-CONFIRMED UPDATE':'DRAFT · CLIENT CONFIRMATION PENDING'}</div></article>`;
  }).join(''):'<div class="empty-note">No clarification changes yet. When an answer changes, BriefMind records the previous and updated state, affected requirements, deliverables, open decisions, brief sections and dependent questions.</div>';
  const dependencyCards=dependencyChanges.length?`<section class="dependency-history"><div class="dependency-history-title">Prerequisite model history</div>${dependencyChanges.slice(0,5).map(event=>`<article class="dependency-history-card"><div class="change-card-top"><strong>Dependency revision ${esc(event.revision)}</strong><span class="change-time">${esc(new Date(event.recorded_at).toLocaleString())}</span></div><p>${esc(event.summary)}</p><div class="dependency-history-diff"><div><strong>BEFORE</strong>${(event.before||[]).map(edge=>`<span>${esc(edge.label)}</span>`).join('')||'<span>No prerequisite links</span>'}</div><div><strong>AFTER</strong>${(event.after||[]).map(edge=>`<span>${esc(edge.label)}</span>`).join('')||'<span>No prerequisite links</span>'}</div></div><small>Affected decisions: ${esc((event.affected_decisions||[]).join(' · ')||'None')}</small></article>`).join('')}</section>`:'';
  $('#change-history').innerHTML=changeCards+dependencyCards;
}

function renderQuestions() {
  const a=state.analysis;
  const open=a.missing_decisions.filter(d=>!d.client_confirmed);
  const confirmed=a.missing_decisions.filter(d=>d.client_confirmed);
  const questionOrder=(a.questions||[]).filter(q=>a.missing_decisions.some(d=>d.id===q.decision_id)).map(q=>q.decision_id);
  const orderedOpen=[...open].sort((x,y)=>{
    const xi=questionOrder.indexOf(x.id), yi=questionOrder.indexOf(y.id);
    return (xi<0?999:xi)-(yi<0?999:yi);
  });
  const readyCount=(a.questions||[]).filter(q=>q.ready).length;
  $('#open-count').textContent=`${open.length} open · ${readyCount} ready`;

  const openHtml=orderedOpen.length?orderedOpen.map(d=>{
    const q=a.questions.find(q=>q.decision_id===d.id);
    const current=d.answer||'';
    const blocked=Boolean(q&&!q.ready);
    const blockedText=(q?.blocked_by||[]).join(' · ');
    return `<article class="question-card ${blocked?'question-blocked':'question-ready'}" data-decision-card="${esc(d.id)}"><div class="question-card-header"><span class="priority-pill ${d.priority.toLowerCase()}">${esc(d.priority)} PRIORITY</span><span class="requirement-category">${esc(d.category)}</span><span class="status-badge ${d.answered?'pending':'missing'}">${d.answered?'Draft saved':'Open'}</span><span class="readiness-pill ${blocked?'waiting':'ready'}">${blocked?'WAITING':'READY NEXT'}</span></div><h3>${esc(d.title)}</h3><p>${esc(d.description)}</p><div class="question-text">${esc(q?.question||d.question)}</div>${blocked?`<div class="blocked-explanation"><strong>Prerequisite not confirmed:</strong> ${esc(blockedText)}. Resolve these first for the recommended sequence. You may still record information you already have.</div>`:'<div class="ready-explanation">This decision is ready to clarify; its prerequisites are resolved.</div>'}<div class="answer-row"><input class="answer-input" data-answer-input="${esc(d.id)}" value="${esc(current)}" placeholder="Record an answer or write a draft..."/><label class="confirm-check"><input type="checkbox" data-client-confirm="${esc(d.id)}"/> I have received this answer directly from the client and it is accurate.</label></div><button class="secondary-button save-answer" data-save-answer="${esc(d.id)}">Save answer</button><div class="answer-state">${d.answered?'Saved as draft · awaiting client confirmation':'No answer recorded yet.'}</div></article>`;
  }).join(''):'<div class="panel question-card"><h3>No open clarification decisions.</h3><p>All current gaps have client-confirmed answers. Review the brief and scope history before exporting.</p></div>';

  const confirmedHtml=confirmed.length?`<section class="panel confirmed-decisions"><div class="panel-heading compact-heading"><div><span class="section-overline">REVIEWED DECISIONS</span><h2>Client-confirmed answers</h2><p>Reopen an answer if the client changes it. Dependent questions may return to waiting status.</p></div></div><div class="confirmed-decision-list">${confirmed.map(d=>`<article class="confirmed-decision-card"><div><strong>${esc(d.title)}</strong><p>${esc(d.answer)}</p><span class="status-badge confirmed">Client-confirmed</span></div><button class="secondary-button" data-reopen-answer="${esc(d.id)}">Reopen for editing</button></article>`).join('')}</div></section>`:'';
  $('#question-stack').innerHTML=openHtml+confirmedHtml;
  $$('[data-save-answer]').forEach(b=>b.addEventListener('click',()=>saveAnswer(b.dataset.saveAnswer)));
  $$('[data-reopen-answer]').forEach(b=>b.addEventListener('click',()=>reopenAnswer(b.dataset.reopenAnswer)));
}

async function reopenAnswer(id) {
  const decision=state.analysis.missing_decisions.find(d=>d.id===id);
  if(!decision || !decision.answer) return;
  const button=$(`[data-reopen-answer="${CSS.escape(id)}"]`);
  if(button?.disabled)return;
  if(button){button.disabled=true;button.textContent='Reopening...';}
  try {
    const result=await api(`/api/sessions/${state.sessionId}/answers`,{method:'POST',body:JSON.stringify({decision_id:id,answer:decision.answer,client_confirmed:false})});
    state.analysis=result.analysis;
    const latest=await api(`/api/sessions/${state.sessionId}`);state.session=latest;state.brief=latest.brief;
    renderResults();setTab('clarifications');
    showToast('Decision reopened. Dependent questions were recalculated.');
    await refreshRecent();
  }catch(e){showToast(e.message);}
  finally{if(button?.isConnected){button.disabled=false;button.textContent='Reopen for editing';}}
}

async function saveAnswer(id) {
  const input=$(`[data-answer-input="${CSS.escape(id)}"]`);const answer=input.value.trim();
  if(!answer){showToast('Write an answer before saving.');input.focus();return;}
  const button=$(`[data-save-answer="${CSS.escape(id)}"]`);
  if(button?.disabled)return;
  const confirmed=$(`[data-client-confirm="${CSS.escape(id)}"]`).checked;
  if(button){button.disabled=true;button.textContent='Saving...';}
  try {
    const result=await api(`/api/sessions/${state.sessionId}/answers`,{method:'POST',body:JSON.stringify({decision_id:id,answer,client_confirmed:confirmed})});
    state.analysis=result.analysis;
    const latest=await api(`/api/sessions/${state.sessionId}`);state.session=latest;state.brief=latest.brief;
    renderResults();setTab('clarifications');
    showToast(result.changed?(confirmed?'Client-confirmed answer recorded.':'Draft answer saved; confirmation still pending.'):'No change detected; existing answer and history were preserved.');
    await refreshRecent();
  }catch(e){showToast(e.message);}
  finally{if(button?.isConnected){button.disabled=false;button.textContent='Save answer';}}
}

function renderBrief() {
  const b=state.brief||state.analysis.brief;
  $('#brief-title').value=b.project_title||b.title||'Project brief — To be confirmed';
  $('#brief-overview').value=b.overview||'';
  $('#brief-objectives').value=(b.confirmed_requirements||b.objectives||[]).join('\n');
  $('#brief-constraints').value=(b.constraints||[]).join('\n');
  $('#brief-responsibilities').value=(b.responsibilities||[]).join('\n');
  $('#brief-acceptance').value=(b.acceptance_criteria||[]).join('\n');
  $('#deliverables-list').innerHTML=(state.analysis.deliverables||[]).map(d=>`<label class="check-item"><input type="checkbox" ${d.status==='Confirmed'?'checked':''} disabled aria-label="${esc(d.status)}" data-check-deliverable="${esc(d.id)}"/><span>${esc(d.text)}<span class="check-status">${esc(d.status)}</span></span></label>`).join('')||'<div class="empty-note">No deliverables extracted yet.</div>';
  $('#unresolved-list').innerHTML=(b.unresolved_fields||[]).length?(b.unresolved_fields||[]).map(x=>`<div class="unresolved-chip">${esc(x)}</div>`).join(''):'<div class="empty-note">No unresolved items recorded.</div>';
  $('#brief-questions').innerHTML=state.analysis.questions.slice(0,5).map((q,i)=>`<div class="client-question"><strong>${i+1}. ${esc(q.ready===false?'WAITING':'READY')}</strong> ${esc(q.question)}</div>`).join('')||'<div class="empty-note">No open client questions.</div>';
}
function readBriefForm() {
  return {
    title:$('#brief-title').value.trim()||'Project brief',
    overview:$('#brief-overview').value,
    objectives:$('#brief-objectives').value.split('\n').map(x=>x.trim()).filter(Boolean),
    confirmed_requirements:$('#brief-objectives').value.split('\n').map(x=>x.trim()).filter(Boolean),
    constraints:$('#brief-constraints').value.split('\n').map(x=>x.trim()).filter(Boolean),
    responsibilities:$('#brief-responsibilities').value.split('\n').map(x=>x.trim()).filter(Boolean),
    acceptance_criteria:$('#brief-acceptance').value.split('\n').map(x=>x.trim()).filter(Boolean),
  };
}
async function saveBrief() {
  const button=$('#save-brief-btn');
  if(button?.disabled)return false;
  if(button){button.disabled=true;button.textContent='Saving...';}
  try {
    const result=await api(`/api/sessions/${state.sessionId}/brief`,{method:'PUT',body:JSON.stringify(readBriefForm())});
    state.brief={...state.brief,...result.brief,project_title:result.brief.title};
    if(state.session){state.session.title=result.brief.title;$('#result-title').textContent=result.brief.title;}
    showToast('Project brief edits saved.');await refreshRecent();return true;
  } catch(e){showToast(e.message);return false;}
  finally{if(button?.isConnected){button.disabled=false;button.textContent='Save edits';}}
}
function markdownBrief() {
  const b=readBriefForm();const a=state.analysis;
  return `# ${b.title}\n\n> BriefMind draft — human review required. Unresolved items are not client-approved.\n\n## Original request\n${a.original_request}\n\n## Project overview\n${b.overview}\n\n## Confirmed requirements\n${b.confirmed_requirements.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Deliverables checklist\n${(a.deliverables||[]).map(x=>`- [${x.status==='Confirmed'?'x':' '}] ${x.text} — ${x.status}`).join('\n')}\n\n## Constraints and timeline\n${b.constraints.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Responsibilities\n${b.responsibilities.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Acceptance criteria\n${b.acceptance_criteria.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Open decisions\n${(state.analysis.missing_decisions||[]).filter(x=>!x.client_confirmed).map(x=>'- '+x.title+(x.answer?' — Draft answer: '+x.answer:' — To be confirmed')).join('\n')||'- None currently open'}\n\n## Client questions\n${state.analysis.questions.map((x,i)=>`${i+1}. ${x.question}`).join('\n')||'No open questions'}\n`;
}
async function copyBrief(){if(!await saveBrief())return;try{await navigator.clipboard.writeText(markdownBrief());showToast('Brief copied to clipboard.');}catch{showToast('Clipboard unavailable. Use Export brief instead.');}}
async function exportBrief(){
  try {
    if(!await saveBrief()) throw new Error('Save the brief edits before exporting.');
    const response=await fetch(`/api/sessions/${state.sessionId}/export`,{headers:{'X-Workspace-Token':WORKSPACE_TOKEN}});
    if(!response.ok) throw new Error('Could not export this brief. Reopen the analysis and try again.');
    const blob=await response.blob();const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download=`briefmind-${state.sessionId.slice(0,8)}.md`;document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);showToast('Markdown brief downloaded.');
  } catch(e){showToast(e.message);}
}
async function copyQuestions(){const txt=state.analysis.questions.map((q,i)=>`${i+1}. ${q.question}`).join('\n');try{await navigator.clipboard.writeText(txt);showToast('Client questions copied.');}catch{showToast('Clipboard unavailable.');}}

function renderHistory() {
  api('/api/sessions').then(data=>{
    $('#history-list').innerHTML=data.sessions.length?data.sessions.map(s=>`<div class="history-card"><div class="history-main"><strong>${esc(s.title)}</strong><p>${esc(s.preview)}</p><span class="history-date">${esc(dateLabel(s.updated_at))}</span></div><button class="secondary-button" data-history-open="${esc(s.id)}">Open analysis ↗</button></div>`).join(''):'<div class="empty-note">No saved analyses yet. Start by analysing a project request.</div>';
    $$('[data-history-open]').forEach(b=>b.addEventListener('click',()=>openSession(b.dataset.historyOpen)));
  }).catch(e=>showToast(e.message));
}

// Events
$('#analyze-btn').addEventListener('click',analyze);
$('#request-input').addEventListener('input',()=>$('#char-count').textContent=`${$('#request-input').value.length.toLocaleString()} / 12,000 characters`);
$('#clear-input').addEventListener('click',()=>{$('#request-input').value='';$('#char-count').textContent='0 / 12,000 characters';$('#request-input').focus();});
$$('[data-sample]').forEach(b=>b.addEventListener('click',()=>{$('#request-input').value=b.dataset.sample;$('#char-count').textContent=`${b.dataset.sample.length} / 12,000 characters`;}));
$('#nav-new').addEventListener('click',()=>setPage('new'));
$('#nav-recent').addEventListener('click',()=>{setPage('recent');renderHistory();});
$('#new-analysis-btn').addEventListener('click',()=>setPage('new'));
$('#recent-new-btn').addEventListener('click',()=>setPage('new'));
$$('.view-tab').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
$$('.filter-pill').forEach(b=>b.addEventListener('click',()=>{state.filter=b.dataset.filter;$$('.filter-pill').forEach(x=>x.classList.toggle('active',x===b));renderRequirementCards();}));
$('#save-brief-btn').addEventListener('click',saveBrief);
$('#copy-brief-btn').addEventListener('click',copyBrief);
$('#export-btn').addEventListener('click',exportBrief);
$('#copy-questions-btn').addEventListener('click',copyQuestions);
$('#edit-dependencies-btn').addEventListener('click',()=>{
  const editor=$('#dependency-editor');
  const willOpen=editor.classList.contains('hidden');
  editor.classList.toggle('hidden',!willOpen);
  $('#edit-dependencies-btn').setAttribute('aria-expanded',String(willOpen));
  if(willOpen) editor.scrollIntoView({behavior:'smooth',block:'nearest'});
});
document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='enter'&&!$('#results-view').classList.contains('hidden')){e.preventDefault();setTab('brief');}});

// Check backend health and load previous sessions.
api('/api/health').then(h=>{
  const toggle=$('#enable-ai-assist');const note=$('#ai-assist-status');
  if(h.ai_configured){toggle.disabled=false;note.textContent=`Gemini (${h.llm_model}) is available. It is off by default; enable it only when you want advisory suggestions.`;$('#engine-label').textContent='Local analysis · Human-reviewed';}
  else{toggle.checked=false;toggle.disabled=true;note.textContent='Gemini is not configured on this deployment. The local evidence-first engine is active; no external model request will be sent.';$('#engine-label').textContent='Local analysis · Human-reviewed';}
}).catch(()=>{const toggle=$('#enable-ai-assist');if(toggle)toggle.disabled=true;showToast('Backend is unavailable. Start the API server and refresh.');});
refreshRecent();
