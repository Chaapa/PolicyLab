// Public 2025 session records. A multi-subject bill is counted only once.
let trialSource='votes',subjectFilter='auto'
const billTopics={
 Work:['Labor & Employment'],Tax:['Fiscal Policy & Taxes'],Housing:['Housing'],
 Budget:['State Revenue & Budget','Human Services'],Competition:['Business & Economic Development']
}
function peerBills(){
 const rows=data.history.bills
 const topics=new Set()
 const add=k=>billTopics[k].forEach(t=>topics.add(t))
 if(activeProposal()){
 for(const k of Object.keys(changes(draft))){
 if(k==='child')topics.add('Children & Domestic Matters')
 else if(k==='hiring')add('Competition')
 else add(data.rules[k].domain)
 }
 for(const match of customCode.matchAll(/^\s*(resident|child|worker|senior|company|levy)\s*=/gm)){
 if(match[1]==='child')topics.add('Children & Domestic Matters')
 else add(({worker:'Work',company:'Competition',levy:'Tax'})[match[1]]||'Budget')
 }
 }
 const tags=subjectFilter==='auto'?[...topics]:subjectFilter==='all'?[]:[subjectFilter]
 const pool=tags.length?rows.filter(b=>b.topics.some(t=>tags.includes(t))):rows
 const signed=pool.filter(b=>b.status==='law').length,veto=pool.filter(b=>b.status==='veto').length
 return {pool,signed,veto,tags}
}
function sessionEnabled(){return trialSource==='records'&&civic.route==='ordinary'&&!taxReferral()}
function sessionTrials(peers,settings,seed,n=5000){
 let state=(seed^0x932715ac)>>>0
 const draw=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state+.5)/4294967296}
 const losses={},index=Math.max(1,Math.min(n,settings.trial||1))
 let sample=null,challenged=0,passed=0,approved=0
 for(let i=1;i<=n;i++){
 const bill=peers.pool[Math.floor(draw()*peers.pool.length)]
 const enacted=bill.status==='law'
 const dispute=draw()*100<settings.challenge,blocked=draw()*100<settings.adverse
 const pass=enacted&&!(dispute&&blocked)
 const stop=bill.status==='stopped'?'Legislature':bill.status==='veto'?'Governor':'Judicial review'
 if(enacted){approved++;if(dispute)challenged++}
 if(pass)passed++
 else losses[stop]=(losses[stop]||0)+1
 if(i===index){
 const checks=[{name:'2025 reference',detail:bill.id+' · '+({law:'Became law',veto:'Vetoed',stopped:'Did not pass'})[bill.status],ok:enacted}]
 if(enacted&&dispute)checks.push({name:'Judicial review',detail:blocked?'Assumed blocked':'Assumed enforceable',ok:pass})
 sample={checks,enacted,pass,decider:enacted&&!dispute?'2025 reference':stop,reference:bill.id}
 }
 }
 return {n,index,losses,approved,passed,challenged,approval:100*approved/n,force:100*passed/n,sample,historical:true,tags:peers.tags}
}
function powerTrials(){
 return sessionEnabled()?sessionTrials(peerBills(),risk,config.seed):trialSummary(civic,taxReferral(),risk,config.seed,newsShift())
}
function sessionPanel(v,stats){
 const {pool,signed,veto,tags}=peerBills()
 const subjects=Array.from(new Set(data.history.bills.flatMap(b=>b.topics))).sort()
 const menu={auto:'Match draft topics',all:'All bills',...Object.fromEntries(subjects.map(t=>[t,t]))}
 const choice=`<label>Reference group <select aria-label="Reference group" onchange="subjectFilter=this.value;updateDecision()">${options(menu,subjectFilter)}</select></label>`
 return `<section class="card sessionBox"><div class="spread"><h2>What happened to similar bills?</h2>${badge('2025 regular session',true)}</div>
 <p>${tags.length?'Any of these broad subjects · '+tags.map(esc).join(' · '):'All House and Senate bills in the session.'} The comparison counts each bill once. Similar subjects can contain very different proposals.</p>
 ${choice}
 <div class="grid3 space">${kpi('Introduced',fmt(pool.length),'Distinct bills')+kpi('Passed both chambers',fmt(signed+veto),pct(100*(signed+veto)/pool.length)+' of introduced')+kpi('Became law',fmt(signed),pct(100*signed/pool.length)+' of introduced')}</div>
 <details><summary>Inspect all ${pool.length} bills and sources</summary>
 <p>The legislature stopped ${pool.length-veto-signed} bills. The governor vetoed ${veto}. The official session totals are 657 introduced, 487 passed, 476 signed and 11 vetoed. Each ID links to its record.</p>
 <div class="wrap"><a href="${esc(data.history.source)}" target="_blank" rel="noopener">Search bills ↗</a>${refLink('stats')}</div>
 <div class="pastBills">${table(['Bill','Outcome','Subjects'],pool.map(b=>`<tr><td><a href="https://leg.colorado.gov/bills/${b.id}" target="_blank" rel="noopener">${b.id} ↗</a></td><td>${({law:'Became law',stopped:'Did not pass',veto:'Vetoed'})[b.status]}</td><td>${b.topics.map(esc).join(' · ')}</td></tr>`).join(''))}</div></details>
 ${v.ballot?'<div class="note">Ballot measures use the vote model. Historical ordinary bills are context only for this route.</div>':`<div class="spread"><b>Trial model</b>${pills({votes:'Vote assumptions',records:'Replay 2025 outcomes'},trialSource,'setTrialSource')}</div>
 <p>${stats.historical?'Each trial draws a bill from this group, then applies your judicial assumptions to successful outcomes. The sampled ID identifies the historical precedent used in that trial.':'Vote trials use your support settings. Choose replay to use these records for the legislative and executive stages instead.'}</p>`}
 <small>This comparison cannot forecast the outcome of an individual bill.</small></section>`
}
function setTrialSource(v){trialSource=v;updateDecision()}
