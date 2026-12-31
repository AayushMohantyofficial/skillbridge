'use strict';
const $ = selector => document.querySelector(selector);
const icons = {
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 route:'M7 18h10a4 4 0 0 0 0-8H8a3 3 0 0 1 0-6h6M7 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0M15 2v5l6-2.5z',
 compare:'M4 20v-7h3v7zM11 20V4h3v16zM18 20V9h3v11z',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3m0 3h.01',
 plus:'M12 5v14M5 12h14', x:'M6 6l12 12M18 6 6 18',
 arrow:'M4 12h16m-6-6 6 6-6 6',down:'M6 9l6 6 6-6',
 download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
 upload:'M12 16V3M7 8l5-5 5 5M4 16v5h16v-5',
 edit:'M4 16 16 4a3 3 0 0 1 4 4L8 20l-5 1zM14 6l4 4',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3',
 check:'m5 12 4 4L19 6', gap:'M5 12h14', clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l3 2',
 spark:'M10 3q0 8 8 9-8 1-8 9-1-8-8-9 7-1 8-9M19 2v6m-3-3h6',
};
const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
document.querySelectorAll('[data-icon]').forEach(i => i.outerHTML = icon(i.dataset.icon));
const esc = value => String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const app = $('#app'), editor = $('#editor');
let demo, input, reports, sample, active = 0, filter = 'All', pace = 6, completed = new Set();
const pages = {report:'Skill overview', plan:'Learning plan', compare:'Compare roles'};
const current = () => reports[active];
const gaps = report => report.skills.filter(s => !s.evidence);
const totalHours = report => gaps(report).reduce((sum,s)=>sum+s.hours,0);
const rank = s => s.rank === 'core' ? 'Core' : 'Preferred';
const note = report => `${report.matched} of ${report.total} requirements found in your résumé`;

async function request(url, options) {
  let response;
  try { response = await fetch(url, options); }
  catch { throw Error('Could not reach SkillBridge. Restart the local app and retry.'); }
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Could not read this request.');
  return data;
}
async function analyze(data, initial=false) {
  const result = await request('/api/analyze', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  input=data;
  reports=result.reports;
  sample=JSON.stringify(data)===JSON.stringify(demo);
  completed.clear();
  active=0;
  filter='All';
  if(!initial) location.hash='report';
  render();
}
function heading(page) {
  return `<section class="heading line"><div class="inline"><h1>${pages[page]}</h1>${sample?'<span class="badge">Example data</span>':''}</div>
  <div class="inline"><button data-edit>${icon('edit')}Edit inputs</button><button data-export>${icon('download')}Export report</button></div></section>`;
}
function roleSelect() {
  if (reports.length===1) return `<h2>${esc(current().title)}</h2>`;
  return `<label class="picker"><span aria-hidden="true">${esc(current().title)}</span><select id="role" aria-label="Active role">${reports.map((r,i)=>`<option value="${i}" ${i===active?'selected':''}>${esc(r.title)}</option>`).join('')}</select>${icon('down')}</label>`;
}
function hero(r) {
  return `<section class="hero">
    <div class="ring"><svg viewBox="0 0 130 130" aria-hidden="true"><circle cx="65" cy="65" r="58"/><circle cx="65" cy="65" r="58" pathLength="100" stroke-dasharray="${r.coverage} 100" opacity="${r.coverage?1:0}"/></svg><strong>${r.coverage}<span>%</span></strong></div>
    <div class="score"><div class="eyebrow">Skill coverage</div>${roleSelect()}<p>${note(r)}</p>
    <div class="legend"><span><b></b>${r.matched} matched</span><span><b></b>${r.gaps} ${r.gaps===1?'gap':'gaps'}</span></div></div>
  </section>`;
}
function breakdown(r) {
  const subsets={All:r.skills,Matched:r.skills.filter(s=>s.evidence),Gaps:gaps(r)};
  return `<section class="card breakdown"><div class="line"><h2>Skill breakdown</h2><div class="filters">${Object.entries(subsets).map(([name,rows])=>`<button data-filter="${name}" aria-pressed="${filter===name}">${name} ${rows.length}</button>`).join('')}</div></div>
    ${subsets[filter].map(s=>`<details>
      <summary><span class="status ${s.evidence?'yes':'no'}">${icon(s.evidence?'check':'gap')}</span>
      <span class="skillName">${esc(s.name)}</span><span class="priority">${rank(s)}</span>
      <span class="state ${s.evidence?'good':'warn'}">${s.evidence?'Matched':'Gap'}</span>${icon('down')}</summary>
      <div class="proof"><small>Job description · ${s.reason}</small><p>${esc(s.job)}</p>
      <small>${s.evidence?'Résumé evidence':'Suggested exercise · '+s.hours+' h'}</small><p>${esc(s.evidence || s.exercise)}</p></div>
    </details>`).join('') || '<p class="empty">No skills in this filter. Try All to see every requirement.</p>'}
    </section>`;
}
function preview(r) {
  const todo = gaps(r).filter(s=>!completed.has(s.focus));
  return `<aside><section class="card planPreview"><h2><span class="tile">${icon('route')}</span>Your learning plan</h2>
    <p>${todo.length?'Start with these skills, ordered by priority.':r.gaps?'All exercises completed. Add your project evidence when it’s ready.':'All detected skills are covered. Prepare a project example for your interview.'}</p>
    <ol>${todo.slice(0,3).map((s,i)=>`<li><span>${i+1}</span><div><strong>${esc(s.focus)}</strong><small>${rank(s)} skill</small></div><small>${icon('clock')}${s.hours} h</small></li>`).join('')}</ol>
    <a class="primary" href="#plan">View learning plan ${icon('arrow')}</a></section>
    <section class="tip"><h3>${icon('spark')}Résumé tip</h3><p>${r.matched?`Show how you used ${esc(r.skills.find(s=>s.evidence).focus)} in a project. Describe one decision and a result you can verify.`:'Check for skills you already use but describe differently. Add only experience you can support.'}</p></section></aside>`;
}
function plan(r) {
  const work=gaps(r), done=work.filter(s=>completed.has(s.focus)).length;
  let consumed=0;
  const cards=work.map((s,i)=>{
    const start=Math.floor(consumed/pace)+1;
    consumed+=s.hours;
    const end=Math.ceil(consumed/pace);
    return `<article class="card exercise ${completed.has(s.focus)?'finished':''}">
      <div class="line"><small>Week ${start}${start===end?'':'–'+end} · ${rank(s)} · ${s.hours} h</small><label class="inline"><input type="checkbox" data-done="${i}" ${completed.has(s.focus)?'checked':''}>Completed</label></div>
      <h2>${esc(s.focus)}</h2><p>${esc(s.exercise)}</p>
      <details><summary>Why this skill? ${icon('down')}</summary><p>${esc(s.job)}</p>${s.options.length>1?'<p>This is one possible route. The role also accepts '+esc(s.options.slice(1).join(' or '))+'.</p>':''}</details>
    </article>`;
  }).join('');
  return `<section class="card planHead"><div class="line">${roleSelect()}<label>Study pace <select id="pace">${[2,4,6,8,10,12,16].map(h=>`<option value="${h}" ${pace===h?'selected':''}>${h} h / week</option>`).join('')}</select></label></div>
  <p>${consumed} hours of practice · ${Math.ceil(consumed/pace)} weeks scheduled · ${done} of ${work.length} exercises completed</p>
  <progress max="${work.length||1}" value="${work.length?done:1}" aria-label="Exercise progress"></progress>
  <small>Estimates cover a first exercise in each skill. Progress resets on refresh or reanalysis. Export to keep a copy.</small></section>
  <div class="exercises">${cards || '<p>No detected gaps. Practice explaining a project and its trade-offs.</p>'}</div>`;
}
function compareRoles() {
  const freq=new Map();
  reports.forEach(r=>new Set(gaps(r).map(s=>s.focus)).forEach(s=>freq.set(s,(freq.get(s)||0)+1)));
  const shared=[...freq].filter(([,n])=>n>1).sort((a,b)=>b[1]-a[1]);
  return `<p class="intro">Compare the same résumé across roles. Coverage reflects the detected requirements in each posting.</p>
  <div class="compare">${reports.map((r,i)=>`<article class="card roleCard">
    <h2>${esc(r.title)}</h2><strong>${r.coverage}%</strong><progress value="${r.coverage}" max="100" aria-label="Coverage"></progress>
    <p>${note(r)}</p><h3>${r.gaps} gaps · ${totalHours(r)} h of practice</h3><div class="pills">${gaps(r).map(s=>`<span>${esc(s.name)}</span>`).join('')}</div>
    <button data-show="${i}">View overview ${icon('arrow')}</button></article>`).join('')}
    ${reports.length<3?'<button class="addcard" data-another>'+icon('plus')+'Add a role</button>':''}</div>
    <section class="card shared"><h2>Shared learning opportunities</h2>
    ${shared.map(([name,count])=>`<p><strong>${esc(name)}</strong> · ${count} roles</p>`).join('') || '<p>'+ (reports.length===1?'Add another role to find skills that help with both.':'No suggested exercises overlap across these roles.')+'</p>'}</section>`;
}
function render() {
  if(!reports) return;
  const page=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):'report';
  document.querySelectorAll('nav a').forEach(a=>a.setAttribute('aria-current',a.dataset.page===page?'page':'false'));
  const r=current();
  app.innerHTML=heading(page)+(page==='compare'?compareRoles():page==='plan'?plan(r):
    hero(r)+`<div class="columns">${breakdown(r)}${preview(r)}</div>`);
}
function exportReport() {
  const lines=['# SkillBridge report', '', 'Coverage counts detected requirements mentioned in the résumé. Verify all evidence.',
    'Practice budget: '+pace+' hours per week. Exercises are estimates.'];
  for (const r of reports) {
    lines.push('', '## '+r.title, note(r)+' ('+r.coverage+'%)', '', '### Skills');
    for(const s of r.skills) lines.push('- '+s.name+' · '+rank(s)+' · '+(s.evidence?'Matched':'Gap'),
      '  - Job: '+s.job, '  - Résumé: '+(s.evidence||'No mention found'));
    lines.push('', '### Practice schedule');
    let h=0;
    for(const s of gaps(r)){
      const wk=Math.floor(h/pace)+1;
      h+=s.hours;
      lines.push('- ['+(completed.has(s.focus)?'x':' ')+'] Start week '+wk+' · '+s.focus+' ('+s.hours+' h) — '+s.exercise);
    }
  }
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/plain;charset=utf-8'}));
  a.download='skillbridge-report.txt';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
window.addEventListener('hashchange',()=>{ render();window.scrollTo(0,0); });
app.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  const d=btn.dataset;
  if('edit' in d) openEditor(true);
  if('another' in d){openEditor(true);addRole();$('.job:last-child input').focus();}
  if('export' in d) exportReport();
  if('filter' in d){filter=d.filter;$('.breakdown').outerHTML=breakdown(current());$('button[data-filter="'+filter+'"]').focus({preventScroll:true});}
  if('show' in d){active=+d.show;filter='All';location.hash='report';}
});
app.addEventListener('change',e=>{
  const t=e.target;
  if(t.id==='role'){active=+t.value;filter='All';}
  if(t.id==='pace')pace=+t.value;
  if('done' in t.dataset){
    const focus=gaps(current())[+t.dataset.done].focus;
    if(t.checked)completed.add(focus);else completed.delete(focus);
  }
  render();
  const sel=t.id?'#'+t.id:'[data-done="'+t.dataset.done+'"]';
  $(sel)?.focus({preventScroll:true});
});
function addRole(job={title:'',description:''}) {
  if($('#roles').children.length>=3)return;
  const node=document.createElement('div');
  node.className='job';
  node.innerHTML=`<div class="line"><b>Job details</b><button type="button" class="plain remove">Remove</button></div>
    <input required maxlength="80" aria-label="Job title" placeholder="Job title, e.g. Backend Developer Intern">
    <textarea required maxlength="20000" aria-label="Job description" rows="4" placeholder="Paste the job description, including required and preferred skills…"></textarea>`;
  node.querySelector('input').value=job.title;
  node.querySelector('textarea').value=job.description;
  node.querySelector('button').onclick=()=>{node.remove();$('#add').hidden=false;};
  $('#roles').append(node);
  $('#add').hidden=$('#roles').children.length>=3;
}
function loadForm(data) {
  $('#resume').value=data?.resume||'';
  $('#roles').replaceChildren();
  (data?.jobs||[undefined]).forEach(addRole);
  $('#error').textContent='';
  $('#file').value='';
}
function openEditor(edit=false){
  $('#editorTitle').textContent=edit?'Edit inputs':'New analysis';
  loadForm(edit?input:null);
  editor.showModal();
  editor.scrollTop=0;
}
$('#new').onclick=()=>openEditor();
$('#add').onclick=()=>{addRole();$('.job:last-child input').focus();};
$('#demo').onclick=()=>loadForm(demo);
$('#help').onclick=$('#method').onclick=()=>$('#info').showModal();
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
$('#upload').onclick=()=>$('#file').click();
let generation=0;
editor.addEventListener('close',()=>{generation++;loadForm(null);$('#submit').disabled=$('#upload').disabled=false;});
$('#file').onchange=async e=>{
  const file=e.target.files[0]; if(!file)return;
  const id=++generation;
  $('#submit').disabled=$('#upload').disabled=true;
  $('#error').textContent='Reading your file…';
  try{
    if(file.size>3145728)throw Error('The file must be 3 MB or smaller.');
    const type=file.name.split('.').pop().toLowerCase();
    if(!['pdf','docx','txt','md'].includes(type))throw Error('Choose PDF, DOCX, TXT or MD.');
    const result=await request('/api/extract',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-File-Type':type},body:file});
    if(id!==generation)return;
    $('#resume').value=result.text;
    $('#resume').focus();
    $('#error').textContent='';
  }catch(err){if(id===generation)$('#error').textContent=err.message;}
  finally{if(id===generation){$('#submit').disabled=$('#upload').disabled=false;e.target.value='';}}
};
$('#inputs').onsubmit=async e=>{
  e.preventDefault();
  $('#submit').disabled=true;
  const jobs=[...document.querySelectorAll('.job')].map(div=>({title:div.querySelector('input').value,description:div.querySelector('textarea').value}));
  try{await analyze({resume:$('#resume').value,jobs});editor.close();window.scrollTo(0,0);}
  catch(err){$('#error').textContent=err.message;$('#error').scrollIntoView({block:'nearest'});}
  finally{$('#submit').disabled=false;}
};
(async()=>{
  try{demo=await request('/example.json');await analyze(demo,true);}
  catch(err){app.textContent=err.message;}
})();
