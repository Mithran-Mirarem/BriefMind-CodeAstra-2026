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
    const result=await api('/api/analyze',{method:'POST',body:JSON.stringify({request_text:input,use_ai:true})});
    state.sessionId=result.session_id;
    $('#engine-label').textContent=result.ai_status==='gemini_enhanced'?'Gemini-enhanced · Human-reviewed':'Local analysis · Human-reviewed';
    state.analysis=result.analysis;
    state.brief=result.analysis.brief;
    state.session={id:result.session_id,title:result.title,original_request:input,analysis:result.analysis,brief:result.analysis.brief};
    state.checklist=new Set();
    renderResults();
    setPage('results');setTab('overview');
    await refreshRecent();
    showToast(result.ai_status==='gemini_enhanced'?'AI-assisted analysis completed.':'Analysis complete · Local evidence engine used.');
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
  renderRequirementCards();renderVague();renderDependencyMap();renderQuestions();renderBrief();renderChanges();
}

function renderRequirementCards() {
  const items=state.analysis.items.filter(i=>state.filter==='All'||i.status===state.filter|| (state.filter==='Missing'&&i.status==='Missing'));
  $('#requirements-list').innerHTML=items.length?items.map(item=>`<article class="requirement-card"><div class="requirement-top"><span class="requirement-category">${esc(item.category)}</span><span class="status-badge ${statusClass(item.status)}">${esc(itemStatusText(item))}</span></div><h3>${esc(item.text)}</h3><p>${esc(item.explanation)}</p>${item.source_quote?`<div class="evidence-quote">“${esc(item.source_quote)}”</div>`:'<div class="evidence-quote">No source phrase — this is an identified information gap.</div>'}</article>`).join(''):'<div class="no-results">No items in this category.</div>';
}
function renderVague() {
  const list=state.analysis.vague_terms||[];$('#vague-count').textContent=list.length;
  $('#vague-list').innerHTML=list.length?list.map(v=>`<div class="vague-item"><span class="vague-term">${esc(v.term)}</span><span class="vague-explain">${esc(v.explanation)}<br>${v.linked_decision?`<strong>${v.linked_decision.status==='client_confirmed'?'Confirmed in':v.linked_decision.status==='draft_saved'?'Draft answer in':'Resolve in'}:</strong> ${esc(v.linked_decision.title)} clarification.`:`<strong>Ask:</strong> ${esc(v.question)}`}</span></div>`).join(''):'<div class="empty-note">No common vague terms detected. Review the request manually for context-specific ambiguity.</div>';
}
function renderDependencyMap() {
  const graph=state.analysis.dependency_graph||{};const nodes=graph.nodes||[];const edges=graph.edges||[];
  if(!nodes.length){$('#dependency-map').innerHTML='<div class="empty-note">No linked open decisions right now. As related gaps are identified, their proposed dependencies will appear here.</div>';return;}
  const edgeByTo={};edges.forEach(e=>(edgeByTo[e.to]??=[]).push(e));
  $('#dependency-map').innerHTML=nodes.map(n=>`<div class="dependency-node"><span>◇</span><strong>${esc(n.label)}</strong><span class="node-priority">${esc(n.priority)}</span></div>${(edgeByTo[n.id]||[]).map(e=>`<div class="dependency-edge">↑ May depend on ${esc((nodes.find(x=>x.id===e.from)||{}).label||'another decision')}</div>`).join('')}`).join('');
}

function renderChanges() {
  const changes=state.analysis.change_log||[];
  $('#change-history').innerHTML=changes.length?changes.slice(0,6).map(c=>`<article class="change-card"><h3>${esc(c.decision)}</h3><div class="change-pair"><div class="change-value"><strong>PREVIOUS</strong>${esc(c.previous_answer)}</div><div class="change-value new"><strong>UPDATED</strong>${esc(c.new_answer)}</div></div><div class="change-affected"><strong>Affected:</strong> ${c.affected_areas.map(esc).join(' · ')}</div><div class="${c.client_confirmed?'change-confirmed':'change-draft'}">${c.client_confirmed?'✓ CLIENT-CONFIRMED UPDATE':'◷ DRAFT · CLIENT CONFIRMATION PENDING'}</div></article>`).join(''):'<div class="empty-note">No clarification changes yet. When an answer is recorded, BriefMind will show the previous and updated values and the parts of the scope that may be affected.</div>';
}

function renderQuestions() {
  const a=state.analysis;
  const open=a.missing_decisions.filter(d=>!d.client_confirmed);
  const confirmed=a.missing_decisions.filter(d=>d.client_confirmed);
  $('#open-count').textContent=`${open.length} open`;

  const openHtml=open.length?open.map(d=>{
    const q=a.questions.find(q=>q.decision_id===d.id);
    const current=d.answer||'';
    return `<article class="question-card" data-decision-card="${esc(d.id)}"><div class="question-card-header"><span class="priority-pill ${d.priority.toLowerCase()}">${esc(d.priority)} PRIORITY</span><span class="requirement-category">${esc(d.category)}</span><span class="status-badge ${d.answered?'pending':'missing'}">${d.answered?'Draft saved':'Open'}</span></div><h3>${esc(d.title)}</h3><p>${esc(d.description)}</p><div class="question-text">${esc(q?.question||d.question)}</div><div class="answer-row"><input class="answer-input" data-answer-input="${esc(d.id)}" value="${esc(current)}" placeholder="Record an answer or write a draft..."/><label class="confirm-check"><input type="checkbox" data-client-confirm="${esc(d.id)}"/> I have received this answer directly from the client and it is accurate.</label></div><button class="secondary-button save-answer" data-save-answer="${esc(d.id)}">Save answer</button><div class="answer-state">${d.answered?'Saved as draft · awaiting client confirmation':'No answer recorded yet.'}</div></article>`;
  }).join(''):'<div class="panel question-card"><h3>No open clarification decisions.</h3><p>Review the client-confirmed decisions below or inspect the generated project brief.</p></div>';

  const confirmedHtml=confirmed.length?`<section class="panel confirmed-decisions"><div class="panel-heading compact-heading"><div><span class="section-overline">REVIEWED DECISIONS</span><h2>Client-confirmed answers</h2><p>Reopen an answer if the client changes it. Reopening removes its confirmed status until it is confirmed again.</p></div></div><div class="confirmed-decision-list">${confirmed.map(d=>`<article class="confirmed-decision-card"><div><strong>${esc(d.title)}</strong><p>${esc(d.answer)}</p><span class="status-badge confirmed">Client-confirmed</span></div><button class="secondary-button" data-reopen-answer="${esc(d.id)}">Reopen for editing</button></article>`).join('')}</div></section>`:'';
  $('#question-stack').innerHTML=openHtml+confirmedHtml;
  $$('[data-save-answer]').forEach(b=>b.addEventListener('click',()=>saveAnswer(b.dataset.saveAnswer)));
  $$('[data-reopen-answer]').forEach(b=>b.addEventListener('click',()=>reopenAnswer(b.dataset.reopenAnswer)));
}

async function reopenAnswer(id) {
  const decision=state.analysis.missing_decisions.find(d=>d.id===id);
  if(!decision || !decision.answer) return;
  try {
    const result=await api(`/api/sessions/${state.sessionId}/answers`,{method:'POST',body:JSON.stringify({decision_id:id,answer:decision.answer,client_confirmed:false})});
    state.analysis=result.analysis;
    const latest=await api(`/api/sessions/${state.sessionId}`);state.session=latest;state.brief=latest.brief;
    renderResults();setTab('clarifications');
    showToast('Decision reopened. Edit the answer and reconfirm it when verified with the client.');
    await refreshRecent();
  }catch(e){showToast(e.message);}
}

async function saveAnswer(id) {
  const input=$(`[data-answer-input="${CSS.escape(id)}"]`);const answer=input.value.trim();
  if(!answer){showToast('Write an answer before saving.');input.focus();return;}
  const confirmed=$(`[data-client-confirm="${CSS.escape(id)}"]`).checked;
  try {
    const result=await api(`/api/sessions/${state.sessionId}/answers`,{method:'POST',body:JSON.stringify({decision_id:id,answer,client_confirmed:confirmed})});
    state.analysis=result.analysis;
    const latest=await api(`/api/sessions/${state.sessionId}`);state.session=latest;state.brief=latest.brief;
    renderResults();setTab('clarifications');
    showToast(confirmed?'Client-confirmed answer recorded.':'Draft answer saved; confirmation still pending.');
    await refreshRecent();
  }catch(e){showToast(e.message);}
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
  $('#brief-questions').innerHTML=state.analysis.questions.slice(0,5).map((q,i)=>`<div class="client-question">${i+1}. ${esc(q.question)}</div>`).join('')||'<div class="empty-note">No open client questions.</div>';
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
  try {
    const result=await api(`/api/sessions/${state.sessionId}/brief`,{method:'PUT',body:JSON.stringify(readBriefForm())});
    state.brief={...state.brief,...result.brief,project_title:result.brief.title};
    if(state.session){state.session.title=result.brief.title;$('#result-title').textContent=result.brief.title;}
    showToast('Project brief edits saved.');await refreshRecent();return true;
  } catch(e){showToast(e.message);return false;}
}
function markdownBrief() {
  const b=readBriefForm();const a=state.analysis;
  return `# ${b.title}\n\n> BriefMind draft — human review required. Unresolved items are not client-approved.\n\n## Original request\n${a.original_request}\n\n## Project overview\n${b.overview}\n\n## Confirmed requirements\n${b.confirmed_requirements.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Deliverables checklist\n${(a.deliverables||[]).map(x=>`- [${x.status==='Confirmed'?'x':' '}] ${x.text} — ${x.status}`).join('\n')}\n\n## Constraints and timeline\n${b.constraints.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Responsibilities\n${b.responsibilities.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Acceptance criteria\n${b.acceptance_criteria.map(x=>'- '+x).join('\n')||'- To be confirmed'}\n\n## Open decisions\n${(state.analysis.missing_decisions||[]).filter(x=>!x.client_confirmed).map(x=>'- '+x.title+(x.answer?' — Draft answer: '+x.answer:' — To be confirmed')).join('\n')||'- None currently open'}\n\n## Client questions\n${state.analysis.questions.map((x,i)=>`${i+1}. ${x.question}`).join('\n')||'No open questions'}\n`;
}
async function copyBrief(){await saveBrief();try{await navigator.clipboard.writeText(markdownBrief());showToast('Brief copied to clipboard.');}catch{showToast('Clipboard unavailable. Use Export brief instead.');}}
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
document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='enter'&&!$('#results-view').classList.contains('hidden')){e.preventDefault();setTab('brief');}});

// Check backend health and load previous sessions.
api('/api/health').then(h=>{if(h.ai_configured){$('#engine-label').textContent='Gemini-assisted · Human-reviewed';showToast(`AI enhancement available · ${h.llm_model}`);}else{$('#engine-label').textContent='Local analysis · Human-reviewed';}}).catch(()=>showToast('Backend is unavailable. Start the API server and refresh.'));
refreshRecent();
