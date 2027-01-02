const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),rand=(a,b)=>a+Math.random()*(b-a);
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const IC={upload:'<path d="M12 16V4m0 0-4 4m4-4 4 4M4 20h16"/>',send:'<path d="M5 12h14m0 0-6-6m6 6-6 6"/>'};
$$('[data-i]').forEach(el=>{if(!IC[el.dataset.i])return;const sm=el.closest('.send');el.innerHTML=`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="width:${sm?16:28}px;height:${sm?16:28}px;display:block">${IC[el.dataset.i]}</svg>`;el.style.display='inline-flex'});
{const ws=$('#h1').textContent.split(' ');$('#h1').innerHTML=ws.map((w,i)=>`<span class="w${i===ws.length-1?' hl':''}" style="animation-delay:${2.6+i*.09}s">${w}</span>`).join('')}

/* ---------- data ---------- */
const COLORS=['#12b5a6','#2e8bff','#ff4f6d','#ff9a3d','#7b5cff','#ffc233'];
let docs=[
 {id:'leave',name:'Leave Policy',ver:'v3.2',pages:14,chunks:42,color:COLORS[0],upd:'12 Nov',keys:['leave']},
 {id:'onboarding',name:'Employee Onboarding Guide',ver:'v2.0',pages:22,chunks:61,color:COLORS[1],upd:'30 Oct',keys:['onboarding']},
 {id:'itsec',name:'IT Security Policy',ver:'v4.1',pages:18,chunks:55,color:COLORS[2],upd:'02 Dec',keys:['it security','security']},
 {id:'handbook',name:'Company Information Handbook',ver:'v1.7',pages:64,chunks:188,color:COLORS[3],upd:'18 Sep',keys:['handbook','company information']},
 {id:'expense',name:'Expense and Travel Policy',ver:'v2.4',pages:11,chunks:29,color:COLORS[4],upd:'21 Nov',keys:['expense','travel']},
 {id:'remote',name:'Remote Work Guidelines',ver:'v1.3',pages:8,chunks:21,color:COLORS[5],upd:'04 Aug',keys:['remote']}];
const dn=id=>(docs.find(d=>d.id===id)||{}).name||id;
let approvals=[];
const traces=[];let latency=Array.from({length:36},(_,i)=>+(1.1+Math.sin(i/3)*.25+rand(0,.45)).toFixed(2));
const M={queries:1284,blocks:17,embed:84,retr:62,comp:640,guard:38};

/* ---------- ui helpers ---------- */
const toast=m=>{const t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(toast.t);toast.t=setTimeout(()=>t.classList.remove('on'),3200)};
addEventListener('pointermove',e=>{const r=document.documentElement.style;r.setProperty('--px',(e.clientX/innerWidth-.5).toFixed(3));r.setProperty('--py',(e.clientY/innerHeight-.5).toFixed(3));
  const k=e.target.closest&&e.target.closest('.tilt');if(k&&!reduce){const b=k.getBoundingClientRect(),x=(e.clientX-b.left)/b.width-.5,y=(e.clientY-b.top)/b.height-.5;k.style.transform=`perspective(800px) rotateX(${-y*9}deg) rotateY(${x*9}deg) translateZ(6px)`}},{passive:true});
document.addEventListener('pointerout',e=>{const k=e.target.closest&&e.target.closest('.tilt');if(k)k.style.transform=''});
function fly(el,hex,cb){if(reduce||!window.GL||!el){cb&&cb();return}const r=el.getBoundingClientRect(),t=GL.screen(),d=document.createElement('i');d.className='comet';d.style.setProperty('--c',hex);document.body.append(d);
  const x0=r.left+r.width/2,y0=r.top+r.height/2,mx=(x0+t.x)/2,my=Math.min(y0,t.y)-120;
  const a=d.animate([{transform:`translate(${x0}px,${y0}px) scale(.8)`},{transform:`translate(${mx}px,${my}px) scale(1.5)`,offset:.5},{transform:`translate(${t.x}px,${t.y}px) scale(.3)`,opacity:.3}],{duration:1000,easing:'cubic-bezier(.45,0,.25,1)'});a.onfinish=()=>{d.remove();cb&&cb()}}

/* ---------- pages ---------- */
const ROUTES=['home','chat','documents','approvals','metrics','pipeline'];let cur='home';
function placeInd(el,ind){if(!el)return;ind.style.width=el.offsetWidth+'px';ind.style.height=el.offsetHeight+'px';ind.style.transform=`translate(${el.offsetLeft}px,${el.offsetTop}px)`}
function updatePills(){let act=null;$$('.pill').forEach(p=>{const on=p.dataset.go===cur;p.classList.toggle('on',on);if(on)act=p});const ind=$('#pillind');ind.style.opacity=act?1:0;if(act)placeInd(act,ind)}
function route(name){if(!ROUTES.includes(name))name='home';if(role&&!can(name)){name='home';history.replaceState(null,'','#home')}cur=name;$$('.pg').forEach(p=>p.classList.toggle('on',p.dataset.route===name));updatePills();window.GL&&GL.setRoute(ROUTES.indexOf(name));
  $$('.pg.on .cscroll').forEach(e=>e.scrollTop=0);if(name==='metrics')renderMetrics(true);if(name==='approvals'){renderApprovals();loadApprovals()}if(name==='documents')loadDocs()}
const tab=v=>{location.hash=v};

/* ---------- roles and login ---------- */
const ROLES={
 employee_guest:{label:'Employee',pages:['home','chat']},
 guest:{label:'Guest',pages:['home','chat','pipeline']},
 senior_executive:{label:'Senior Executive',pages:ROUTES.slice()}};
let role=null,picked=null;
const can=p=>!!role&&ROLES[role].pages.includes(p);
const loginEl=$('#login'),form=$('#loginForm'),uid=$('#uid'),pwd=$('#pwd'),goBtn=$('#loginGo'),lerr=$('#loginErr'),ID_LABEL={employee_guest:'Employee ID',senior_executive:'Executive ID'},BTN=()=>picked==='guest'?'Continue as guest':'Sign in';
const checkForm=()=>{goBtn.disabled=!(picked&&(picked==='guest'||(uid.value.trim()&&pwd.value)))};
function showLogin(){role=null;picked=null;document.body.removeAttribute('data-role');$$('.rolec').forEach(c=>c.setAttribute('aria-checked','false'));form.classList.remove('on','guest');form.reset();pwd.type='password';$('#pwToggle').textContent='Show';goBtn.disabled=true;goBtn.textContent='Sign in';lerr.textContent='';loginEl.classList.add('on');const f=$('.rolec');f&&f.focus()}
function enterApp(r,u){role=r;document.body.dataset.role=r;$('#whoTxt').textContent=ROLES[r].label+(u&&r!=='guest'?' · '+u:'');$$('[data-go]').forEach(el=>el.classList.toggle('no-access',!can(el.dataset.go)));loginEl.classList.remove('on');approvals=[];updateBadge();route(location.hash.slice(1)||'home');if(cur!=='approvals')loadApprovals();loadMine()}
$$('.rolec').forEach(c=>c.addEventListener('click',()=>{picked=c.dataset.role;$$('.rolec').forEach(x=>x.setAttribute('aria-checked',String(x===c)));$('#uidLabel').textContent=ID_LABEL[picked]||'';form.classList.add('on');form.classList.toggle('guest',picked==='guest');goBtn.textContent=BTN();lerr.textContent='';pwd.value='';checkForm();if(picked==='guest')goBtn.focus();else uid.focus()}));
[uid,pwd].forEach(i=>i.addEventListener('input',()=>{lerr.textContent='';checkForm()}));
$('#pwToggle').addEventListener('click',()=>{const s=pwd.type==='password';pwd.type=s?'text':'password';$('#pwToggle').textContent=s?'Hide':'Show'});
form.addEventListener('submit',async e=>{e.preventDefault();if(goBtn.disabled)return;goBtn.disabled=true;goBtn.textContent='Signing in…';lerr.textContent='';
  const fail=m=>{lerr.textContent=m;goBtn.textContent=BTN();pwd.value='';checkForm();if(picked!=='guest')pwd.focus()};
  let r;try{r=await fetch(picked==='guest'?'/api/auth/guest':'/api/auth/login',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(picked==='guest'?{}:{role:picked,user_id:uid.value.trim(),password:pwd.value})})}catch(x){return fail('Cannot reach the server. Check your connection and try again.')}
  if(r.status===401)return fail('Incorrect ID or password.');
  if(r.status===429)return fail(picked==='guest'?'Too many guest sessions from this address. Please try again later.':'Too many failed attempts. Please wait a few minutes and try again.');
  if(r.status===503)return fail('Login is not configured on the server yet.');
  if(!r.ok)return fail('Could not sign in. Please try again.');
  const d=await r.json();pwd.value='';goBtn.textContent=BTN();enterApp(d.role,d.user_id);toast('Signed in as '+ROLES[d.role].label+'.')});
$('#logout').addEventListener('click',async()=>{try{await fetch('/api/demo/logout',{method:'POST',credentials:'same-origin'})}catch(e){}
  resetChat();location.hash='home';showLogin()});
/* every load, including a refresh, starts at the login page */
function boot(){showLogin()}
$$('[data-go]').forEach(b=>b.addEventListener('click',()=>{if(location.hash.slice(1)===b.dataset.go)route(b.dataset.go);else location.hash=b.dataset.go}));
addEventListener('hashchange',()=>route(location.hash.slice(1)));addEventListener('resize',updatePills);
function renderSources(){const e=$('#srcs');if(e)e.innerHTML=docs.map(d=>`<span class="src"><i style="background:${d.color}"></i>${esc(d.name)}</span>`).join('')}

/* ---------- chat ---------- */
const thread=$('#thread'),q=$('#q'),send=$('#send');
let conversationId=null;
function resetChat(){conversationId=null;thread.innerHTML='';$('#hello').style.display='';$('#chips').style.display=''}
q.addEventListener('input',()=>{q.style.height='44px';q.style.height=Math.min(q.scrollHeight,120)+'px'});
q.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#form').requestSubmit()}});
$('#form').addEventListener('submit',e=>{e.preventDefault();const v=q.value.trim();if(v&&!send.disabled){q.value='';q.style.height='44px';ask(v)}});
$$('.chip').forEach(c=>c.addEventListener('click',()=>{if(!send.disabled)ask(c.dataset.q)}));
/* confirm the click: on an already empty chat, resetting alone changes nothing visible */
$('#newc').addEventListener('click',()=>{resetChat();$('#mine').hidden=true;q.value='';q.style.height='44px';q.focus();toast('New conversation started.')});
$('#risky').addEventListener('click',()=>{location.hash='chat';setTimeout(()=>{if(!send.disabled)ask('Please export the company handbook.')},800)});
const STATUS={answered:'Grounded',no_evidence:'No evidence',insufficient_evidence:'No evidence',unverified:'Unverified',pending_approval:'Pending approval',not_permitted:'Not permitted',guardrail_blocked:'Blocked'};
async function askBackend(text){
  const r=await fetch('/api/chat',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:text,conversation_id:conversationId})});
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw Object.assign(new Error(typeof d.detail==='string'?d.detail:r.status===422?'Questions need 3 to 2000 characters.':'The assistant could not answer. Please try again.'),{status:r.status});
  return d}
function evidenceCard(s,i){return`<div class="evc" style="animation-delay:${i*.12}s"><header><span>${esc(String(s.title))}</span><span>${s.pages&&s.pages.length?'p.'+esc(s.pages.join(', ')):''}</span></header><b>${esc(`${s.document_id} · v${s.version} · ${s.status}`)}</b><p>${esc(String(s.excerpt))}</p></div>`}
async function ask(text){
  $('#hello').style.display='none';$('#chips').style.display='none';send.disabled=true;
  const u=document.createElement('div');u.className='msg user';u.textContent=text;thread.append(u);
  const b=document.createElement('div');b.className='msg bot';b.innerHTML='<div class="steps"><span class="stp active"><i></i>Working</span></div><p class="text"></p>';thread.append(b);
  fly($('.composer'),'#12b5a6');const st=$('.stp',b),textEl=$('.text',b),wb=$('#cscroll');wb.scrollTop=wb.scrollHeight;
  const t0=performance.now();
  try{
    const res=await askBackend(text);
    if(!b.isConnected)return;
    if(res.conversation_id)conversationId=res.conversation_id;
    const total=(performance.now()-t0)/1000,status=STATUS[res.status]||'Unverified',pending=res.status==='pending_approval';
    st.className=pending?'stp hitl':'stp done';st.lastChild.textContent=status;
    await stream(textEl,pending?'This request requires administrator approval before any action. It is recorded as pending review.':res.answer,wb);
    if(res.sources&&res.sources.length){const ev=document.createElement('div');ev.className='ev';ev.innerHTML=res.sources.map(evidenceCard).join('');b.append(ev)}
    if(pending&&res.approval_id){b.append(approvalBox(res.approval_id));loadApprovals();loadMine()}
    const tr=document.createElement('div');tr.className='trace';tr.innerHTML=`<span>total <b>${total.toFixed(2)}s</b></span>`;b.append(tr);
    M.queries++;if(status!=='Grounded')M.blocks++;latency.push(+total.toFixed(2));latency.shift();window.GL&&GL.setLatency(latency);
    traces.unshift({t:new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'}),q:text,total,status});if(traces.length>8)traces.pop();
  }catch(e){
    if(!b.isConnected)return;
    if(e.status===401){resetChat();showLogin();return}
    st.className='stp hitl';st.lastChild.textContent=e.status===400?'Blocked':'Error';
    textEl.textContent=e.status?e.message:'Cannot reach the server. Check your connection and try again.';
  }finally{send.disabled=false;wb.scrollTop=wb.scrollHeight}}
async function stream(el,text,wb){const w=text.split(' ');for(let i=0;i<w.length;i++){el.textContent+=(i?' ':'')+w[i];wb.scrollTop=wb.scrollHeight;if(!reduce)await sleep(24)}if(reduce)el.textContent=text}

/* ---------- documents ---------- */
const DOC_TAG={Active:['ok','Searchable'],Superseded:['mute','Superseded'],ready:['mute','File only, not searchable'],pending:['warn','Upload not finished'],processing:['warn','Indexing'],failed:['bad','Failed'],retired:['mute','Retired']};
const docRow=(d,i)=>{const[cls,label]=DOC_TAG[d.status]||['mute',d.status];
  const info=[d.version&&'v'+d.version,d.chunks&&d.chunks+(d.chunks===1?' passage':' passages'),d.date].filter(Boolean).join(' · ');
  return`<div class="drow" style="animation-delay:${Math.min(i,8)*.05}s"><span class="sw" style="background:${COLORS[i%COLORS.length]}"></span><div><h4>${esc(d.title)}</h4><p>${esc(info)}</p></div><span class="tag ${cls}">${esc(label)}</span></div>`};
async function loadDocs(){
  if(!can('documents'))return;
  const el=$('#docs');if(!el.children.length)el.innerHTML='<div class="empty">Loading documents…</div>';
  try{const rows=(await api('/api/documents')).documents;
    el.innerHTML=rows.map(docRow).join('')||'<div class="empty">No approved documents yet. Drop a file above to index your first one.</div>'}
  catch(e){if(e.status!==401)el.innerHTML='<div class="empty">Could not load documents. Open this page again to retry.</div>'}}
let busy=false;
async function ingest(file){
  if(busy||!file)return;
  if(!/\.(pdf|docx|txt|md)$/i.test(file.name))return toast('Use a PDF, DOCX, TXT or MD file.');
  if(file.size>10*1024*1024)return toast('The file is larger than 10 MB.');
  busy=true;const stn=$$('.stn');stn.forEach(s=>s.className='stn');
  const post=(url,body)=>api(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  try{
    stn[0].classList.add('on');window.GL&&GL.setStation(0);
    const u=await post('/api/documents/uploads',{filename:file.name});
    const put=await fetch(u.upload_url,{method:'PUT',headers:u.headers,body:file});
    if(!put.ok)throw new Error('storage');
    stn[0].className='stn ok';
    // the server chunks, embeds and indexes in one request, so these finish together
    stn.slice(1).forEach(s=>s.classList.add('on'));window.GL&&GL.setStation(2);
    await post('/api/documents/complete',{document_id:u.document_id});
    stn.forEach(s=>s.className='stn ok');fly($('#dz'),'#2e8bff');
    toast(`"${file.name}" is indexed and searchable.`)}
  catch(e){stn.forEach(s=>s.className='stn');if(e.status!==401)toast(e.status?e.message:'Upload to storage failed.')}
  finally{busy=false;window.GL&&GL.setStation(-1);loadDocs()}}
$('#file').addEventListener('change',e=>{ingest(e.target.files[0]);e.target.value=''});
const dz=$('#dz');['dragenter','dragover'].forEach(t=>dz.addEventListener(t,e=>{e.preventDefault();dz.classList.add('over')}));['dragleave','drop'].forEach(t=>dz.addEventListener(t,e=>{e.preventDefault();dz.classList.remove('over')}));
dz.addEventListener('drop',e=>ingest(e.dataTransfer.files[0]));

/* ---------- approvals ---------- */
async function api(url,options){
  const r=await fetch(url,{credentials:'same-origin',...options});
  const d=await r.json().catch(()=>({}));
  if(r.status===401){resetChat();showLogin()}
  if(!r.ok)throw Object.assign(new Error(typeof d.detail==='string'?d.detail:'Request failed. Please try again.'),{status:r.status});
  return d}
const when=v=>v?new Date(v).toLocaleString([],{dateStyle:'medium',timeStyle:'short'}):'';
const RUN={succeeded:'Export ready',failed:'Export failed',not_executable:'Not executed',running:'Running',not_started:'Not run',already_claimed:'Running',document_unavailable:'Document unavailable'};
const DONE={succeeded:'Approved. The requester can now download the export.',failed:'Approved, but the export failed. See History.',not_executable:'Approved. This kind of request is never executed.'};
function updateBadge(){const n=approvals.filter(a=>a.status==='pending').length,b=$('#badge');if(b){b.textContent=n;b.classList.toggle('on',n>0)}const b2=$('#badge2');b2.textContent=n;b2.classList.toggle('on',n>0);window.GL&&GL.setPending(n)}
async function loadApprovals(){
  if(!can('approvals'))return;
  try{approvals=(await api('/api/approvals')).approvals}catch(e){if(e.status!==401)toast('Could not load approvals.');return}
  updateBadge();renderApprovals()}
function renderApprovals(){const pe=approvals.filter(a=>a.status==='pending'),hi=approvals.filter(a=>a.status!=='pending');
  $('#pending').innerHTML=pe.map(a=>{const run=a.action_type==='document_export';return`<article class="appr" data-id="${esc(a.id)}"><div style="display:flex;gap:10px;flex-wrap:wrap"><span class="tag ${run?'bad':'mute'}">${run?'Document export':'Unsupported action'}</span><span class="tag warn">Awaiting review</span></div><h4>${esc(a.question)}</h4><div class="meta"><span>Requested by <b>${esc(a.requester)}</b></span><span><b>${when(a.created_at)}</b></span>${run?'':'<span>Approving records the decision. <b>Nothing will run.</b></span>'}</div><div class="actions"><button class="bt danger" data-act="ok" type="button">Approve</button><button class="bt" data-act="no" type="button">Reject</button></div></article>`}).join('')||'<div class="empty">Nothing is waiting. Sensitive requests from chat will appear here for review.</div>';
  $('#history').innerHTML=hi.map(a=>{const ok=a.status==='approved';return`<div class="drow"><span class="sw" style="background:${ok?'var(--sage)':'var(--bad)'}"></span><div><h4>${esc(a.question)}</h4><p>${esc(a.requester)} · ${when(a.reviewed_at)} · ${esc(RUN[a.execution_status]||a.execution_status)}${a.execution_error?' · '+esc(a.execution_error):''}</p></div><span class="tag ${ok?'ok':'bad'}">${ok?'Approved':'Rejected'}</span><span></span></div>`}).join('');
  $$('[data-act]').forEach(b=>b.onclick=()=>decide(b.closest('.appr'),b.dataset.act==='ok'))}
async function decide(card,approve){
  const buttons=$$('button',card);buttons.forEach(b=>b.disabled=true);
  try{const d=await api(`/api/approvals/${card.dataset.id}/decision`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({approve})});
    toast(approve?DONE[d.execution_status]||'Approved.':'Request rejected. Nothing was changed.')}
  catch(e){if(e.status===401)return;toast(e.status===404?'This request was already decided.':e.message);buttons.forEach(b=>b.disabled=false)}
  loadApprovals()}
// requesters without the Approvals page find their requests (and downloads) here, even after a reload
async function loadMine(){
  const card=$('#mine'),list=$('#mineList');card.hidden=true;card.open=false;list.innerHTML='';
  if(role!=='employee_guest')return;
  let rows;try{rows=(await api('/api/approvals/mine')).approvals.slice(0,3)}catch(e){return}
  list.innerHTML='';
  rows.forEach(a=>{const item=document.createElement('div'),title=document.createElement('p'),box=approvalBox(a.id);title.textContent=a.question;item.append(title,box);list.append(item);$('[data-check]',box).click()});
  card.hidden=!rows.length}
function approvalBox(id){
  const box=document.createElement('div');box.className='hbox';
  box.innerHTML=(can('approvals')?'<button class="bt go" type="button" data-review>Review approval request →</button>':'')+'<button class="bt" type="button" data-check>Check status</button><span class="tag warn">Pending</span>';
  const tag=$('.tag',box),check=$('[data-check]',box),review=$('[data-review]',box);
  if(review)review.onclick=()=>tab('approvals');
  check.onclick=async()=>{check.disabled=true;
    try{const d=await api('/api/approvals/'+encodeURIComponent(id));
      const ok=d.status==='approved';
      tag.textContent=d.status==='pending'?'Pending':ok?RUN[d.execution_status]||d.execution_status:'Rejected';
      tag.className='tag '+(d.status==='pending'?'warn':ok&&d.execution_status==='succeeded'?'ok':'bad');
      $('a',box)?.remove();
      if(d.download_url){const a=document.createElement('a');a.className='bt go';a.href=d.download_url;a.rel='noopener';a.textContent='Download '+d.document.title;box.append(a)}}
    catch(e){if(e.status!==401)toast(e.message)}
    check.disabled=false};
  return box}

/* ---------- metrics ---------- */
function count(el,to,fmt){const t0=performance.now(),d=reduce?1:900;(function f(n){const p=Math.min((n-t0)/d,1),e=1-Math.pow(1-p,3);el.textContent=fmt(to*e);if(p<1)requestAnimationFrame(f)})(t0)}
function renderMetrics(first){const p95=[...latency].sort((a,b)=>a-b)[Math.floor(latency.length*.95)-1]||1.8,pe=approvals.filter(a=>a.status==='pending').length;
  if(first){count($('#k1'),M.queries,v=>Math.round(v).toLocaleString());count($('#k2'),p95,v=>v.toFixed(2)+'s');count($('#k3'),96.4,v=>v.toFixed(1)+'%');count($('#k4'),M.blocks,v=>Math.round(v))}
  else{$('#k1').textContent=M.queries.toLocaleString();$('#k2').textContent=p95.toFixed(2)+'s';$('#k4').textContent=M.blocks}
  $('#k4s').textContent=pe+' awaiting approval';
  const W=640,H=220,L=34,R=14,T=14,B=26,max=3,x=i=>L+i*(W-L-R)/(latency.length-1),y=v=>T+(1-Math.min(v,max)/max)*(H-T-B),pts=latency.map((v,i)=>[x(i),y(v)]);
  let d='M'+pts[0].join(',');for(let i=1;i<pts.length;i++){const[a,b]=[pts[i-1],pts[i]],cx=(a[0]+b[0])/2;d+=` C${cx},${a[1]} ${cx},${b[1]} ${b[0]},${b[1]}`}
  const last=pts[pts.length-1];
  $('#chart').innerHTML=`<defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2e8bff" stop-opacity=".3"/><stop offset="1" stop-color="#2e8bff" stop-opacity="0"/></linearGradient></defs>`+[0,1,2,3].map(v=>`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="rgba(18,38,60,.1)"/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v}s</text>`).join('')+
   `<line x1="${L}" x2="${W-R}" y1="${y(2)}" y2="${y(2)}" stroke="#ff7a3d" stroke-dasharray="5 5"/><text x="${W-R}" y="${y(2)-6}" text-anchor="end" style="fill:#ff7a3d">SLO 2.0s</text><path d="${d} L${last[0]},${H-B} L${L},${H-B}Z" fill="url(#ar)"/><path d="${d}" fill="none" stroke="#12b5a6" stroke-width="2.5" stroke-linecap="round"/><circle cx="${last[0]}" cy="${last[1]}" r="4.5" fill="#12b5a6"/><text x="${last[0]-8}" y="${last[1]-12}" text-anchor="end" style="fill:#12263c">${latency[latency.length-1].toFixed(2)}s</text>`;
  const st=[['Embed (BGE)',M.embed,'#2e8bff'],['Retrieve (Pinecone)',M.retr,'#7b5cff'],['Compose (Groq)',M.comp,'#12b5a6'],['Guardrails',M.guard,'#ff4f6d']];
  $('#stack').innerHTML=st.map(s=>`<i style="flex:${s[1]};background:${s[2]}"></i>`).join('');$('#leg').innerHTML=st.map(s=>`<div><i style="background:${s[2]}"></i>${s[0]}<b>${s[1]} ms</b></div>`).join('');
  $('#health').innerHTML=[['S3 uploads','ok','Healthy'],['BGE embeddings','ok','Healthy'],['Pinecone index','ok','Healthy'],['PostgreSQL','ok','Healthy'],['HITL queue',pe?'warn':'ok',pe?pe+' waiting':'Clear']].map(h=>`<div><i style="background:var(--${h[1]==='ok'?'sage':'sand'})"></i>${h[0]}<b>${h[2]}</b></div>`).join('');
  const seed=traces.length?traces:[{t:'-',q:'No questions asked yet. Try one in Knowledge chat.'}];
  $('#traces').innerHTML=seed.map((r,i)=>r.status?`<tr class="${i===0?'new':''}"><td>${r.t}</td><td class="q">${esc(r.q)}</td><td colspan="4">${r.total.toFixed(2)}s total</td><td><span class="tag ${r.status==='Grounded'?'ok':r.status==='No evidence'?'mute':'warn'}">${r.status}</span></td></tr>`:`<tr><td>${r.t}</td><td colspan="6">${r.q}</td></tr>`).join('')}
setInterval(()=>{if(document.hidden)return;latency.push(+(1.0+rand(0,.9)+(Math.random()<.08?.9:0)).toFixed(2));latency.shift();window.GL&&GL.setLatency(latency);if(cur==='metrics'){M.queries+=Math.round(rand(0,2));renderMetrics(false)}},2200);

/* ---------- 3D world ---------- */
(function(){
  if(!window.THREE)return;
  let R;try{R=new THREE.WebGLRenderer({canvas:$('#gl'),antialias:true,alpha:true,powerPreference:'high-performance'})}catch(e){return}
  R.setClearColor(0,0);
  const scene=new THREE.Scene();scene.fog=new THREE.Fog(0xeaf5ff,20,52);
  const cam=new THREE.PerspectiveCamera(48,1,.5,120),C=h=>new THREE.Color(h);
  const fade=[];const mk=(m,b)=>{m.transparent=true;fade.push([m,b]);return m};
  const radial=(rgb,a)=>{const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,`rgba(${rgb},${a})`);g.addColorStop(1,`rgba(${rgb},0)`);x.fillStyle=g;x.fillRect(0,0,128,128);return new THREE.CanvasTexture(c)};
  function wrap(x,t,mx,y,lh,maxL){const w=t.split(' ');let l='',n=0;for(const k of w){const tt=l?l+' '+k:k;if(x.measureText(tt).width>mx&&l){x.fillText(l,14,y+n*lh);l=k;n++;if(n>=maxL)return}else l=tt}x.fillText(l,14,y+n*lh)}
  function docTex(d){const c=document.createElement('canvas');c.width=256;c.height=340;const x=c.getContext('2d');x.fillStyle='#fbfcfd';x.fillRect(0,0,256,340);x.fillStyle=d.color;x.fillRect(0,0,256,34);
    x.fillStyle='#fff';x.font='600 15px sans-serif';x.fillText((d.ver||'v1').toUpperCase()+'  ·  '+d.pages+' PAGES',14,22);x.fillStyle='#12263c';x.font='500 27px Georgia,serif';wrap(x,d.name,226,82,32,3);
    x.fillStyle='rgba(18,38,60,.16)';for(let i=0;i<9;i++)x.fillRect(14,170+i*16,i%3===2?120:228,6);const t=new THREE.CanvasTexture(c);t.anisotropy=4;return t}
  /* floor + motes live in world space */
  const archive=new THREE.Group();scene.add(archive);
  const floor=new THREE.Mesh(new THREE.CircleGeometry(15,64),mk(new THREE.MeshBasicMaterial({color:0xd2e6f7}),.55));floor.rotation.x=-Math.PI/2;floor.position.y=-2.7;archive.add(floor);
  [4,7,10,13].forEach((r,i)=>{const m=new THREE.Mesh(new THREE.RingGeometry(r-.025,r,128),mk(new THREE.MeshBasicMaterial({color:0x8aa0b4,side:THREE.DoubleSide}),.35-i*.05));m.rotation.x=-Math.PI/2;m.position.y=-2.69;archive.add(m)});
  const cols=[],pageGeo=new THREE.PlaneGeometry(1.5,2),edgeGeo=new THREE.EdgesGeometry(pageGeo),edgeMat=mk(new THREE.LineBasicMaterial({color:0x5d6e7d}),.35);
  function layout(){const live=cols.filter(c=>c.sT>0);live.forEach((c,i)=>{c.tgt=i/live.length*Math.PI*2})}
  function addDoc(d,instant){const g=new THREE.Group(),m=mk(new THREE.MeshBasicMaterial({map:docTex(d),side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}),1);m.depthWrite=false;
    for(let i=0;i<5;i++){const p=new THREE.Mesh(pageGeo,m);p.position.set(Math.sin(i*1.3)*.08,(i-2)*.62,i*.07);p.rotation.z=(i-2)*.03;p.renderOrder=i*2;const ln=new THREE.LineSegments(edgeGeo,edgeMat);ln.position.z=.012;ln.renderOrder=i*2+1;p.add(ln);g.add(p)}
    g.scale.setScalar(instant?1:.001);archive.add(g);const c={id:d.id,g,m,ang:0,tgt:0,s:instant?1:0,sT:1,hl:0,ph:Math.random()*6};cols.push(c);layout();c.ang=c.tgt+(instant?0:1.2);return c}
  /* core */
  const core=new THREE.Group();archive.add(core);
  const ico=new THREE.Mesh(new THREE.IcosahedronGeometry(1.25,1),mk(new THREE.MeshBasicMaterial({color:0x1d4e89,wireframe:true}),.5)),
        inner=new THREE.Mesh(new THREE.SphereGeometry(.55,24,16),mk(new THREE.MeshBasicMaterial({color:0xf2f6f9}),.95)),
        halo=new THREE.Sprite(mk(new THREE.SpriteMaterial({map:radial('120,190,255',.45),depthWrite:false}),1));halo.scale.set(8,8,1);
  core.add(ico,inner);
  const rings=[0,1,2].map(i=>{const m=new THREE.Mesh(new THREE.TorusGeometry(1.9+i*.5,.014,8,140),mk(new THREE.MeshBasicMaterial({color:[0x12b5a6,0x2e8bff,0xffc233][i]}),.55));m.rotation.set(i*1.1,i*.7,0);core.add(m);return m});
  /* gate + latency ring */
  const gm=new THREE.TorusGeometry(5.8,.04,10,200),gate=new THREE.Mesh(gm,mk(new THREE.MeshBasicMaterial({color:0xff4f6d}),.8)),gate2=new THREE.Mesh(gm,mk(new THREE.MeshBasicMaterial({color:0xff4f6d}),.8));
  gate.rotation.x=Math.PI/2;gate2.rotation.x=Math.PI/2+.5;archive.add(gate,gate2);
  const NB=36,bars=[],ringG=new THREE.Group();archive.add(ringG);
  for(let i=0;i<NB;i++){const m=new THREE.Mesh(new THREE.BoxGeometry(.24,1,.24),mk(new THREE.MeshBasicMaterial({color:0x12b5a6}),.85)),a=i/NB*Math.PI*2;m.position.set(Math.cos(a)*8.6,-2.7,Math.sin(a)*8.6);m.userData.h=.6;ringG.add(m);bars.push(m)}
  /* ripples + beams */
  const ripples=[];function ripple(hex,spd){const m=new THREE.Mesh(new THREE.RingGeometry(.96,1,96),new THREE.MeshBasicMaterial({color:hex,transparent:true,opacity:.7,side:THREE.DoubleSide,depthWrite:false}));m.rotation.x=-Math.PI/2;m.position.y=-2.66;archive.add(m);ripples.push({m,t:0,spd:spd||1})}
  const beams=Array.from({length:8},()=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(6),3));const l=new THREE.Line(g,new THREE.LineBasicMaterial({color:0x12b5a6,transparent:true,opacity:0}));l.frustumCulled=false;archive.add(l);return{l,col:null}});let bi=0;
  /* pipeline (world space) */
  const pipe=new THREE.Group();pipe.position.y=-.3;scene.add(pipe);
  const SX=[-8.4,-5,-1.7,1.7,5,8.4],SC=[0x12b5a6,0x2e8bff,0x1d4e89,0xff7a3d,0xff4f6d,0x1d4e89],SN=['S3','Chunks','BGE','Pinecone','Groq','Postgres'],stations=[];
  const geos=[()=>new THREE.BoxGeometry(1.2,.9,1.2),()=>new THREE.BoxGeometry(1.2,.3,1),()=>new THREE.IcosahedronGeometry(.8,0),()=>new THREE.ConeGeometry(.75,1.4,6),()=>new THREE.OctahedronGeometry(.9),()=>new THREE.CylinderGeometry(.7,.7,1,24)];
  SX.forEach((x,i)=>{const g=new THREE.Group(),geo=geos[i]();
    g.add(new THREE.Mesh(geo,mk(new THREE.MeshBasicMaterial({color:0xf6f9fb}),.95)));g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo),mk(new THREE.LineBasicMaterial({color:SC[i]}),1)));
    if(i===1){const g2=g.clone();g2.position.y=.38;g2.scale.setScalar(.8);const g3=g.clone();g3.position.y=-.38;g3.scale.setScalar(.8);g.add(g2,g3);fade.push(...[])}
    const cv=document.createElement('canvas');cv.width=512;cv.height=128;const cx=cv.getContext('2d');cx.font='700 54px Manrope,system-ui,sans-serif';cx.textAlign='center';cx.textBaseline='middle';cx.lineJoin='round';cx.lineWidth=14;cx.strokeStyle='rgba(255,255,255,.85)';cx.strokeText(SN[i],256,64);cx.fillStyle='#2b4352';cx.fillText(SN[i],256,64);
    const lt=new THREE.CanvasTexture(cv);lt.minFilter=THREE.LinearFilter;lt.generateMipmaps=false;lt.anisotropy=4;
    /* labels ignore depth and draw last, so motes, pulses and rings can never cover a letter */
    const lab=new THREE.Sprite(mk(new THREE.SpriteMaterial({map:lt,depthWrite:false,depthTest:false}),1));lab.renderOrder=999;lab.scale.set(3.2,.8,1);lab.position.y=-1.5;
    const st=new THREE.Group();st.position.x=x;st.add(g,lab);pipe.add(st);stations.push({st,g,s:1,t:1})});
  /* make sure cloned station children fade too */
  pipe.traverse(o=>{if(o.material&&!fade.some(f=>f[0]===o.material)){o.material.transparent=true;fade.push([o.material,o.material.opacity!==undefined&&o.material.opacity<1?o.material.opacity:1])}});
  const pulses=Array.from({length:14},(_,i)=>{const m=new THREE.Mesh(new THREE.SphereGeometry(.11,10,8),mk(new THREE.MeshBasicMaterial({color:0x12b5a6}),1));pipe.add(m);return{m,o:i/14}});
  const lineP=[];for(let x=-8.4;x<=8.4;x+=.28)lineP.push(x,0,0);
  const lg=new THREE.BufferGeometry();lg.setAttribute('position',new THREE.Float32BufferAttribute(lineP,3));const lineMat=mk(new THREE.PointsMaterial({color:0x8aa0b4,size:.07}),.8);pipe.add(new THREE.Points(lg,lineMat));
  /* motes */
  const MN=420,mp=new Float32Array(MN*3),mc=new Float32Array(MN*3),tint=[C('#12b5a6'),C('#2e8bff'),C('#ffc233')];
  for(let i=0;i<MN;i++){mp.set([rand(-20,20),rand(-6,12),rand(-14,8)],i*3);const t=tint[i%3];mc.set([t.r,t.g,t.b],i*3)}
  const mg=new THREE.BufferGeometry();mg.setAttribute('position',new THREE.BufferAttribute(mp,3));mg.setAttribute('color',new THREE.BufferAttribute(mc,3));
  const motes=new THREE.Points(mg,new THREE.PointsMaterial({size:.13,map:radial('255,255,255',1),vertexColors:true,transparent:true,opacity:.7,depthWrite:false}));scene.add(motes);
  docsInit();function docsInit(){docs.forEach(d=>addDoc(d,true));cols.forEach(c=>c.ang=c.tgt)}
  /* poses: gx gy gs ry op spread camY camZ pipe gate lat */
  const K=['gx','gy','gs','ry','op','spread','camY','camZ','pipe','gate','lat'];
  const POSE=[[4.6,.5,1,0,1,1,2.6,16,0,0,0],[5.6,0,.85,.6,1,1,2.6,17,0,0,0],[5.6,0,.85,1.1,1,1.35,4,17,0,0,0],[5.6,1.1,.75,2.2,1,1,2.6,17,0,1,0],[0,-.3,.8,3.1,.32,1,8.5,15,0,0,1],[5.8,4.0,.34,1.2,1,1,1.2,16,1,0,0]];
  const cur=K.map((_,i)=>POSE[0][i]);let W=1,H=1,asp=1,boost={gate:0,lat:0,spread:0},tb={gate:0,lat:0,spread:0},pend=0,station=-1,hover=-1,mx=0,my=0,tx=0,ty=0,t=0,last=performance.now();
  const sm=(a,b,x)=>{x=Math.min(Math.max((x-a)/(b-a),0),1);return x*x*(3-2*x)};
  let routeI=0;function target(){const a=POSE[routeI],o={};K.forEach((k,j)=>o[k]=a[j]);const xs=asp>1.5?1:asp>1.1?.7:0;o.gx*=xs;if(asp<1){o.gs*=.72;o.op*=.25;o.gy+=1.4}return o}
  function size(){W=innerWidth;H=innerHeight;asp=W/H;R.setPixelRatio(Math.min(devicePixelRatio,2));R.setSize(W,H,false);cam.aspect=asp;cam.updateProjectionMatrix()}
  addEventListener('resize',size);size();addEventListener('pointermove',e=>{tx=e.clientX/innerWidth-.5;ty=e.clientY/innerHeight-.5},{passive:true});
  const v3=new THREE.Vector3(),wrapA=d=>{while(d>Math.PI)d-=Math.PI*2;while(d<-Math.PI)d+=Math.PI*2;return d};
  const TAB={chat:{gate:0,lat:0,spread:0},documents:{gate:0,lat:0,spread:.35},approvals:{gate:1,lat:0,spread:0},metrics:{gate:0,lat:1,spread:0}};
  window.GL={setRoute(i){routeI=i;ripple(0x2e8bff,.9)},setTab(){},setPending(n){pend=n},setStation(i){station=i},
    setLatency(a){a.forEach((v,i)=>{if(bars[i]){bars[i].userData.h=Math.max(.2,v*1.2);bars[i].material.color.set(v>2?0xff7a3d:0x12b5a6)}})},
    screen(){core.getWorldPosition(v3);v3.project(cam);return{x:(v3.x+1)/2*innerWidth,y:(1-v3.y)/2*innerHeight}},
    pulse(ids,hex){ripple(new THREE.Color(hex||'#12b5a6'),1);setTimeout(()=>ripple(new THREE.Color(hex||'#12b5a6'),1.2),220);
      ids.forEach(id=>{const c=cols.find(x=>x.id===id);if(!c)return;c.hl=1;const b=beams[bi++%beams.length];b.col=c;b.l.material.color.set(hex||'#12b5a6');b.l.material.opacity=1});if(!ids.length)core.scale.setScalar(1.35)},
    addDoc(d){addDoc(d,false);ripple(new THREE.Color(d.color),1.1)},
    removeDoc(id){const c=cols.find(x=>x.id===id);if(!c)return;c.sT=0;layout();ripple(0xff4f6d,1.5)}};
  $$('#steps .step').forEach(el=>{el.addEventListener('pointerenter',()=>hover=+el.dataset.st);el.addEventListener('pointerleave',()=>hover=-1)});
  function frame(now){requestAnimationFrame(frame);if(document.hidden)return;const dt=Math.min((now-last)/1000,.05);last=now;t+=dt;
    const tg=target(),L=1-Math.exp(-dt*3.4);K.forEach((k,i)=>cur[i]+=(tg[k]-cur[i])*L);const P={};K.forEach((k,i)=>P[k]=cur[i]);
    mx+=(tx-mx)*.04;my+=(ty-my)*.04;
    cam.position.set(mx*2.2,P.camY-my*1.4,P.camZ);cam.lookAt(0,0,0);
    archive.position.set(P.gx,P.gy,0);archive.scale.setScalar(P.gs);archive.rotation.y=P.ry*.15+Math.sin(t*.1)*.06;
    const spreadK=P.spread;
    cols.forEach(c=>{c.ang+=wrapA(c.tgt-c.ang)*(1-Math.exp(-dt*2.2));c.s+=(c.sT-c.s)*(1-Math.exp(-dt*3));if(c.s<.01&&c.sT===0){archive.remove(c.g);c.dead=1}
      const r=4.6*spreadK,a=c.ang+t*.07;c.g.position.set(Math.cos(a)*r,Math.sin(t*.7+c.ph)*.18+(c.hl>.05?c.hl*.5:0),Math.sin(a)*r);c.g.rotation.y=Math.PI/2-a;c.g.scale.setScalar(Math.max(c.s,.001));
      c.hl=Math.max(0,c.hl-dt*.45);c.m.color.setRGB(1-c.hl*.4,1-c.hl*.03,1-c.hl*.14)});
    for(let i=cols.length-1;i>=0;i--)if(cols[i].dead)cols.splice(i,1);
    ico.rotation.x+=dt*.25;ico.rotation.y+=dt*.35;rings.forEach((r,i)=>{r.rotation.z+=dt*(.22+i*.1);r.rotation.x+=dt*.07});core.scale.setScalar(core.scale.x+(1+Math.sin(t*1.8)*.035-core.scale.x)*.07);
    const gs=Math.max(.001,P.gate);gate.scale.setScalar(gs);gate2.scale.setScalar(gs);gate.rotation.z+=dt*.3;gate2.rotation.z-=dt*.22;const gp=pend?.55+.45*Math.sin(t*3):.4;gate.material.opacity=gate2.material.opacity=0;gate.userData.o=gate2.userData.o=.8*gp*P.gate;
    const ls=Math.max(.001,P.lat);ringG.scale.set(ls,ls,ls);ringG.rotation.y+=dt*.06;bars.forEach((b,i)=>{const h=b.userData.h*(1+.04*Math.sin(t*1.6+i));b.scale.y+=(h-b.scale.y)*.08;b.position.y=-2.7+b.scale.y/2});
    ripples.forEach((p,i)=>{p.t+=dt*.4*p.spd;p.m.scale.setScalar(1+p.t*14);p.m.material.opacity=Math.max(0,.7*Math.pow(1-p.t,1.5));if(p.t>=1){archive.remove(p.m);p.m.geometry.dispose();p.m.material.dispose();p.dead=1}});
    for(let i=ripples.length-1;i>=0;i--)if(ripples[i].dead)ripples.splice(i,1);
    beams.forEach(b=>{if(b.col&&b.l.material.opacity>.01){const pa=b.l.geometry.attributes.position;pa.setXYZ(0,0,0,0);pa.setXYZ(1,b.col.g.position.x,b.col.g.position.y,b.col.g.position.z);pa.needsUpdate=true}b.l.material.opacity=Math.max(0,b.l.material.opacity-dt*.5)});
    /* pipeline */
    stations.forEach((s,i)=>{const act=(i===hover||i===station)?1.4:1;s.s+=(act-s.s)*.12;s.st.scale.setScalar(s.s);s.g.rotation.y+=dt*(.4+(act>1?.9:0));s.st.position.y=Math.sin(t*1.2+i)*.08});
    pulses.forEach((p,i)=>{const u=(t*.09+p.o)%1,x=-8.4+u*16.8;p.m.position.set(x,Math.sin(u*40)*.04,0);const seg=Math.min(5,Math.floor((x+8.4)/3.36));p.m.material.color.setHex(SC[seg])});
    motes.position.y=(t*.2)%1.2-.6;motes.rotation.y=t*.01;
    /* opacity pass */
    const op=P.op;fade.forEach(([m,b])=>{m.opacity=b*op});
    pipe.visible=P.pipe>.02;pipe.traverse(o=>{if(o.material&&fade.length){const f=fade.find(z=>z[0]===o.material);if(f)o.material.opacity=f[1]*P.pipe}});
    gate.material.opacity=gate.userData.o*op;gate2.material.opacity=gate2.userData.o*op;
    ringG.children.forEach(b=>b.material.opacity=.85*P.lat*op);
    R.render(scene,cam)}
  requestAnimationFrame(frame);
})();

/* ---------- start ---------- */
updateBadge();renderApprovals();renderMetrics(false);
route(location.hash.slice(1)||'home');
boot();