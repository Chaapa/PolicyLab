// Passage probabilities are conditional on scenario inputs. The economic seed is shared.
let risk={release:80,qualify:85,veto:12,spread:7,challenge:20,adverse:25,trial:1}
let headlines=null,newsLoading=false,newsVotes={},newsError='',allHeadlines=false
const newsShift=()=>Math.min(5,Math.max(-5,Object.values(newsVotes).reduce((a,b)=>a+b,0)))
const chosenNews=()=>Object.entries(newsVotes).filter(([,n])=>n).map(([url,points])=>({url,points}))
function trialSummary(p,tax,r,seed,shift=0,n=5000){
 let state=(seed^0x6ac8219d)>>>0
 const random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state+.5)/4294967296}
 const normal=()=>Math.sqrt(-2*Math.log(random()))*Math.cos(2*Math.PI*random())
 const sampleIndex=Math.min(n,Math.max(1,r.trial||1))
 let approved=0,passed=0,challenged=0,sample=null
 const losses={}
 for(let i=1;i<=n;i++){
 const common=.8*normal(),seats=(x,max)=>Math.min(max,Math.max(0,Math.round(x+max*(shift+r.spread*(common+.6*normal()))/100)))
 const disputed=100*random()<r.challenge,invalid=100*random()<r.adverse
 const vote={...p,committee:100*random()<r.release,titleDenied:100*random()>=r.qualify,
 house:seats(p.house,65),senate:seats(p.senate,35),yes:seats(p.yes,100),
 governor:100*random()<r.veto?'veto':'sign',overrideH:seats(p.overrideH,65),overrideS:seats(p.overrideS,35),
 challenged:disputed,court:disputed&&invalid}
 const v=decision(vote,tax)
 if(i===sampleIndex)sample=v
 if(v.enacted){approved++;if(disputed)challenged++}
 if(v.pass)passed++
 else losses[v.decider]=(losses[v.decider]||0)+1
 }
 return {n,approved,passed,challenged,approval:100*approved/n,force:100*passed/n,losses,sample,index:sampleIndex}
}
function setRisk(k,val){
 risk[k]=Number(val);updateDecision()
}
function oddsPanel(stats,v){
 const slider=(k,t,max=100)=>`<label class="voteInput"><span>${t}</span><input aria-label="${t}" type="range" min="0" max="${max}" value="${risk[k]}" oninput="this.nextElementSibling.textContent=this.value" onchange="setRisk('${k}',this.value)"><b>${risk[k]}</b></label>`
 const lost=Object.entries(stats.losses).sort((a,b)=>b[1]-a[1])
 const parts=[['Failed before approval',stats.n-stats.approved,'#9babb5'],['Stopped by review',stats.approved-stats.passed,'#d98158'],['In force',stats.passed,'#07846e']]
 return `<section class="card"><div class="spread"><h2>How likely is passage under these assumptions?</h2>${badge(fmt(stats.n)+' trials')}</div>
 ${stats.historical?'<p>2025 replay uses the historical mix of paths. Chamber support, executive sliders and news adjustments are inactive. Judicial assumptions remain editable.</p>':`<p>The procedure and vote counts above set the route and average support. The following probabilities replace the manual committee, veto and court decisions for repeated trials. Each one is an editable assumption.</p>`}
 <div class="voteLayout"><div class="voteInputs">
 ${stats.historical?'':`${v.initiative?slider('qualify','Ballot access, %'):slider('release','Release, %')}
 ${slider('spread','Vote spread, pp',25)}
 ${v.ballot?'':slider('veto','Veto, %')+(civic.governor==='veto'?'':`<small>Override centers · ${civic.overrideH} House, ${civic.overrideS} Senate. Select Veto above to edit.</small>`)}`}
 ${slider('challenge','Challenge, %')+slider('adverse','Blocked if sued, %')}
 ${stats.historical?'':`<button class="link" onclick="powerSwitch('news')">Headline adjustment · ${newsShift()>0?'+':''}${newsShift()} pp →</button>`}</div>
 <div><div class="eyebrow">Survives all stages</div><div class="oddsBig">${pct(stats.force)}</div>
 <div class="bar thick">${parts.map(([t,n,c])=>`<i style="width:${100*n/stats.n}%;background:${c}"></i>`).join('')}</div>
 ${parts.map(([t,n,c])=>`<div class="railLine"><span><i class="swatch" style="background:${c}"></i>${t}</span><b>${fmt(n)} · ${pct(100*n/stats.n)}</b></div>`).join('')}
 <p>${fmt(stats.approved)} approved. Of these, ${fmt(stats.challenged)} faced a challenge. Most frequent stop · ${lost.length?lost[0][0]:'none'}.</p></div></div>
 <details><summary>See every failure point and the algorithm</summary>
 ${table(['Final stop','Trials','Share of all trials'],lost.map(([k,n])=>`<tr><td>${k}</td><td>${fmt(n)}</td><td>${pct(100*n/stats.n)}</td></tr>`).join(''))}
 ${stats.historical?'App draws one bill ID uniformly with replacement per trial. A veto or failed bill stops here. Independent challenge and adverse outcome draws apply to enacted measures. Judicial outcomes are hypothetical. The same seed and pool reproduce the sample.':`<p>Each vote starts at the support set above. Add the headline adjustment, then a normal shock in percentage points with the chosen spread. The shock combines a shared draw × 0.8 and an independent draw × 0.6. Clip to the chamber size and round. Other probabilities use independent yes/no draws. Review can stop only an approved and challenged law. The initiative route includes the ballot access assumption.</p>
 <p>The same seed repeats the draws. The draft determines whether a tax referral applies. Other proposals with the same route and inputs have the same odds. The model has no polling or individual legislator predictions.</p>`}</details>

 <div class="spread"><label>Trial to apply <input type="number" min="1" max="${stats.n}" step="1" value="${stats.index}" onchange="setRisk('trial',Math.min(5000,Math.max(1,Math.round(+this.value))))"></label>
 <b>${stats.sample.reference?stats.sample.reference+' · ':''}${stats.sample.pass?'In force':'Blocked'} · ${stats.sample.decider}</b>
 ${fixed?'':`<button class="primary" onclick="${activeProposal()?'runVote(true)':'go(8)'}">${activeProposal()?'Run selected trial →':'Prepare a law →'}</button>`}</div>
 <p>One selected trial determines the economic outcome. Change the trial number to try another path. Repeating the same inputs reproduces the same result.</p></section>`
}
const references={
 structure:['State structure','https://content.leg.colorado.gov/sites/default/files/fy2023_acfr_.pdf#page=11'],
 votes:['Bill procedure','https://content.leg.colorado.gov/sites/default/files/how_a_bill_becomes_a_law_accessible_2.pdf'],
 counsel:['Legislative drafting','https://content.leg.colorado.gov/agencies/office-legislative-legal-services/olls-bill-drafting-publications-services'],
 constitution:['Constitutional rules','https://content.leg.colorado.gov/agencies/office-legislative-legal-services/constitutional-requirements'],
 referral:['Referred measures','https://content.leg.colorado.gov/agencies/office-legislative-legal-services/special-types-bills'],
 ballot:['Initiative petitions','https://www.coloradosos.gov/pubs/elections/Initiatives/signatureRequirements.html'],
 tax:['TABOR','https://content.leg.colorado.gov/agencies/legislative-council-staff/tabor'],
 courts:['Court jurisdiction & appeals','https://www.coloradojudicial.gov/sites/default/files/2026-08/How_Colorado_Trial_Courts_Work_August_2026.pdf#page=5'],
 judges:['Judicial appointments','https://www.coloradojudicial.gov/sites/default/files/2026-04/2025%20Annual%20Report%20Final_1.pdf#page=18'],
 precedent:['2026 CO 58 · opinion','https://www.coloradojudicial.gov/system/files/opinions-2026-06/26SA122%2C%2026SA123%2C%2026SA157.pdf#page=1'],
 stats:['2025 Digest of Bills · p. 7','https://content.leg.colorado.gov/sites/default/files/digest-2025-accessible.pdf#page=7']
}
function refLink(key){
 const [title,url]=references[key]
 return `<a target="_blank" rel="noopener noreferrer" href="${url}">${title} ↗</a>`
}
let selectedAuthority='supreme'
const authority={
 people:['Residents & groups','Testify · organize','Workers, companies, unions and owners can advocate and testify. Financial gains are reported separately from voting authority.','votes'],
 voters:['Voters','Elect · petition · retain','Elect representatives and executive officers. Decide statutory ballot measures and judicial retention questions.','ballot'],
 charter:['Constitution','Limits every branch','Sets the boundaries of authority. Constitutional amendments have different requirements and are outside the ordinary statutory simulation.','constitution'],
 counsel:['Sponsors & counsel','Request · draft','A legislator can request a bill from the Office of Legislative Legal Services. The proposal editor is a research draft with no official sponsor.','counsel'],
 committee:['Committees','Hear · amend · hold','Hear testimony, amend measures and decide whether to advance them. A committee hold ends this simulated session for the bill.','votes'],
 budget:['Budget review','Fiscal impact','Fiscal staff estimate costs. The Joint Budget Committee develops budget recommendations. A funding warning signals that an appropriation may need further work.','structure'],
 house:['House','65 seats · 33 yes','Must agree on the same text as the Senate. This statutory exercise uses 33 votes for passage and 44 to override a veto. Either chamber can originate an ordinary bill subject to constitutional limits.','constitution'],
 senate:['Senate','35 seats · 18 yes','Must also approve the text. This exercise uses 18 votes for passage and 24 to override a veto. Disagreement can stop a proposal.','constitution'],
 governor:['Governor','Sign · veto · appoint','May sign, veto or let an ordinary bill take effect without signature. An override needs both chambers. The governor appoints judges from nominees.','votes'],
 agencies:['Departments','Administer','Most executive departments answer to the governor. Agencies implement enacted requirements within delegated powers.','structure'],
 tax:['Revenue & labor','Collect · enforce','Revenue and labor agencies administer particular requirements. The simulation treats their modeled collections and wage rules as implemented on the effective date.','tax'],
 officers:['Elected officers','Independent offices','The attorney general, treasurer and secretary of state lead separate departments. Voters elect these officers. Their responsibilities differ from those of the governor.','structure'],
 title:['Title Board','Initiative review','A citizen initiative goes through title review. A dispute over a title can reach the Supreme Court before voting. This is separate from review of an enacted law.','precedent'],
 ballot:['Ballot','Voters decide','A statutory initiative needs qualification. Referred measures go to voters after legislative action. The modeled statutory vote needs more than half in favor.','referral'],
 party:['Affected party','Bring a challenge','A party with a proper case can contest a law. A lawsuit does not by itself stop enforcement. The trial model separates the chance of a challenge from its outcome.','courts'],
 district:['District court','Trial · remedies','A typical civil dispute starts in district court. Judges can resolve claims and consider relief. Jurisdiction and the remedy depend on the actual case.','courts'],
 appeals:['Court of Appeals','Review decisions','Reviews many trial court rulings for legal errors. Some matters have a direct route to the Supreme Court.','courts'],
 supreme:['Supreme Court','7 justices · state law','Highest court on Colorado law. It selects many appeals and has special jurisdiction over matters such as initiative title review. A judgment can prevent enforcement without the court taking a legislative vote.','courts'],
 selection:['Judicial selection','Nominate · retain','Nominating commissions recommend candidates. The governor appoints. Voters later decide retention. These roles confer no right to dictate the decision in a case.','judges'],
 effect:['Implementation','Monthly accounts','After approval, the economic engine applies the policy from the chosen month. A modeled order blocking the entire law before implementation leaves current rules in place.','constitution']
}

const seats=[
 ['people','voters','charter','selection'],
 ['counsel','officers','title','supreme'],
 ['committee','budget','ballot','appeals'],
 ['house','governor','agencies','district'],
 ['senate','tax','effect','party']
]
const edges=[
 ['people','counsel','Propose a measure'],['people','voters','Advocacy',1],['charter','voters','Reserved powers',1],
 ['voters','officers','Elect'],['voters','title','Initiate',0,'M398 38H418V146H428'],
 ['charter','selection','Selection rules',1],['selection','supreme','Appointment and retention',1],
 ['counsel','committee','Introduce'],['budget','committee','Fiscal review',1],['committee','house','Release'],
 ['house','senate','Same text'],['senate','governor','Ordinary bill',0,'M187 434H211V368H275V357'],
 ['senate','ballot','Referral',0,'M187 423H202V279H518V273'],
 ['governor','house','Return veto',1],['governor','agencies','Direct'],['governor','tax','Supervise',1],
 ['title','ballot','If qualified'],['title','supreme','Title dispute',1],
 ['ballot','agencies','Approve'],['agencies','tax','Administration',0,'M518 357V377H308V407'],
 ['tax','effect','Implement'],['agencies','effect','Apply'],['effect','party','Affects'],
 ['party','district','Suit'],['district','appeals','Appeal'],['appeals','supreme','Review'],
 ['district','agencies','Court order',1]
]
function authorityMap(v){
 const status={Committees:'committee',House:'house',Senate:'senate',Governor:'governor',Voters:'ballot',Initiative:'title','Judicial review':'district','House override':'house','Senate override':'senate'}
 const shade=Object.fromEntries(v.checks.map(o=>[status[o.name],o.ok===false?'stop':o.ok===null?'pause':'pass']))
 if(v.pass)shade.effect='pass'
 const point={}
 seats.forEach((row,i)=>row.forEach((k,j)=>{point[k]=[97+211*j,[38,146,245,329,435][i]]}))
 const links=edges.map(([a,b,label,dashed,route])=>{
 const [x,y]=point[a],[u,w]=point[b]
 const dx=Math.sign(u-x)*90,dy=Math.sign(w-y)*28
 const d=route||`M${x+dx} ${y+dy}L${u-dx} ${w-dy}`
 return `<path class="govEdge ${dashed?'soft':''}" data-pair="${a} ${b}" d="${d}" marker-end="url(#arrowGov)"><title>${label}</title></path>`
 }).join('')
 const nodes=Object.entries(point).map(([k,[x,y]])=>`<g role="button" class="govNode ${shade[k]||''}" tabindex="0" aria-label="${authority[k][0]}" id="gov_${k}" transform="translate(${x} ${y})" onclick="showInstitution('${k}')" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();showInstitution('${k}')}">
 <rect x="-90" y="-28" width="180" height="56" rx="10"/><text text-anchor="middle" y="-3">${authority[k][0]}</text><text class="sub" text-anchor="middle" y="16">${authority[k][1]}</text>${shade[k]?`<circle cx="80" cy="-18" r="4"/>`:''}</g>`).join('')
 return `<section class="card government"><div class="spread"><h2>Authority & checks</h2><small>Select an institution to inspect its role</small></div>
 <div class="graphScroll"><svg class="govMap" viewBox="0 0 827 472" aria-label="Colorado authority and review network" role="group">
 <defs><marker id="arrowGov" markerWidth="7" markerHeight="7" refX="6.8" refY="3.5" orient="auto"><path fill="#78928f" d="M0 0L7 3.5L0 7Z"/></marker></defs>
 ${['Legislative','Executive & staff','Ballot & administration','Judiciary'].map((t,i)=>`<rect x="${211*i}" y="77" width="194" height="394" rx="15" fill="${['#f0f5fa','#edf7f4','#f8f6ef','#f3f1fa'][i]}"/>`).join('')}
 ${links}${['Legislative','Executive & staff','Ballot & administration','Judiciary'].map((t,i)=>`<text x="${97+211*i}" y="101" class="lane" text-anchor="middle" stroke="${['#f0f5fa','#edf7f4','#f8f6ef','#f3f1fa'][i]}" stroke-width="8" stroke-linejoin="round" paint-order="stroke">${t}</text>`).join('')}${nodes}</svg></div>
 <div class="wrap graphKey"><span><i class="swatch"></i>Manual path</span><span><i class="swatch" style="background:var(--loss)"></i>Stopped</span><span>→ Procedure or authority</span><span>⇢ Review or influence</span></div>
 <div id="govDetail" aria-live="polite"></div></section>
 <div class="cols"><section class="card"><h2>Who can stop a proposal?</h2><p>Committees can hold it. Either chamber can defeat it. A veto can be overridden. On a ballot route the final approval belongs to voters. A court order can separately prevent enforcement.</p><button onclick="powerSwitch('vote')">Test a veto or override →</button></section>
 <section class="card"><h2>How much power do judges have?</h2><p>Judges act in cases. Explore a real title dispute and change a hypothetical ruling to see when the same bill leaves the economy untouched.</p><button onclick="powerSwitch('court')">Court & cases →</button></section></div>
 <section class="card"><h3>Scope & sources</h3><p>This network shows selected relationships. A link can represent review, participation or administration. Branches exercise different legal powers. Budget staff advise the legislature. No veto by staff or independent officers is modeled. The diagram shows one possible chamber order.</p>
 <div class="wrap small">${Object.keys(references).map(refLink).join('')}</div></section>`
}
function showInstitution(k){
 selectedAuthority=k
 const [name,role,note,ref]=authority[k]
 const links=edges.filter(([a,b])=>a===k||b===k)
 for(const node of document.querySelectorAll?.('.govNode')||[])node.classList.toggle('chosen',node.id==='gov_'+k)
 for(const edge of document.querySelectorAll?.('.govEdge')||[])edge.classList.toggle('chosen',edge.dataset.pair.split(' ').includes(k))
 $('#govDetail').innerHTML=`<div class="spread"><h2>${name}</h2>${refLink(ref)}</div><p>${note}</p>
 <div class="wrap">${links.map(([a,b,t])=>`<button class="compact" onclick="showInstitution('${a===k?b:a}')">${a===k?t+' → '+authority[b][0]:authority[a][0]+' → '+t}</button>`).join('')}</div>`
}
const manualCases={
 pass:['Passage',{}],hold:['Committee hold',{committee:false}],veto:['Veto',{governor:'veto'}],
 override:['Override',{governor:'veto',overrideH:44,overrideS:24}],public:['Ballot fails',{route:'referral',yes:49}],
 denied:['Title denied',{route:'initiative',titleDenied:true}],review:['Court blocks',{court:true}]
}
function caseButtons(){
 return Object.entries(manualCases).filter(([k])=>!taxReferral()||!['veto','override'].includes(k)).map(([k,[t]])=>`<button onclick="chooseVoteCase('${k}')">${t}</button>`).join('')
}
function chooseVoteCase(k){
 civic={route:'ordinary',committee:true,house:38,senate:21,governor:'sign',overrideH:40,overrideS:22,yes:53,court:false,...manualCases[k][1]}
 updateDecision()
}
function courtSelect(){
 return `<label>Judicial review<select aria-label="Judicial review" onchange="setRuling(this.value)">${options({none:'No challenge',upheld:'Challenged · enforceable',stay:'Order pauses enforcement',invalid:'Invalidated'},civic.court==='stay'?'stay':civic.court?'invalid':civic.challenged?'upheld':'none')}</select></label>`
}
function setRuling(v){
 civic.challenged=v!=='none';civic.court=v==='stay'?'stay':v==='invalid';updateDecision()
}
function courtView(v){
 return `<div class="cols"><section class="card"><div class="eyebrow">01 · Before a ballot</div><h2>Can voters even consider it?</h2>
 <p>In 2026 CO 58, the Colorado Supreme Court concluded that initiatives 241, 242 and 328 violated the single-subject requirement. The dispute concerned Title Board actions before a ballot.</p>
 <p>${refLink('precedent')}</p><button onclick="chooseVoteCase('denied')">Model a title denial</button>
 <p>A title denial in this exercise ends the initiative route before the public vote. The real decision concerns those three measures only.</p></section>
 <section class="card"><div class="eyebrow">02 · After enactment</div><h2>Can the rule be enforced?</h2>
 <p>A typical civil path runs from district court to the Court of Appeals, with possible Supreme Court review. Some matters bypass intermediate review.</p>
 <p>${refLink('courts')}</p><div class="voteInputs">${courtSelect()}</div>
 <p>A stay is temporary. For this test it lasts to December. The invalidation case assumes the entire law is blocked before its first payment.</p></section></div>
 <section class="card"><h2>Try a different case</h2><div class="wrap deskChips">${caseButtons()}</div>
 <p>${v.checks.map(o=>o.name+' · '+o.detail).join(' → ')}</p>
 <div class="note space">${!v.enacted?'The proposal stops at '+v.decider+'. Post-enactment review never starts.':v.pass?'The law remains enforceable in the manual case.':'Approval was followed by a court order. No new amounts are collected or paid.'}</div>
 <div class="wrap"><button onclick="powerSwitch('vote')">Edit votes & odds</button>${!fixed&&activeProposal()?'<button class="primary" onclick="runVote()">Run court outcome →</button>':''}</div></section>
 <section class="card"><div class="spread"><h2>Draft review</h2>${badge('Advisory only')}</div>
 <p>Checks identify legal questions for counsel. Only the selected outcome or the sampled trial determines enforcement.</p>
 <div id="courtReview">${fixed?'Open the local app to review a new draft.':'Checking terms…'}</div></section>`
}
async function reviewCourt(){
 const box=$('#courtReview')
 if(!activeProposal()){box.innerHTML='<button onclick="go(8)">Prepare a law for review →</button>';return}
 try{
 const p=await request('prepare',lawPayload())
 const mode=agentModels.court?'both':agentMode.court
 box.innerHTML=(mode==='review'?'':fundingAssessment(p))+(mode==='finance'?[]:p.checks).map(c=>`<div class="checkItem"><b>${esc(c.title)}</b><p>${esc(c.note)}</p><a href="${esc(c.url)}" target="_blank" rel="noopener">Official source ↗</a></div>`).join('')+
 `<div class="wrap"><button onclick="openDocument()">View amendment</button>${agentModels.court?`<button onclick="reviewWithModel(this)">Ask ${esc(agentModels.court)}</button>`:'<button class="link" onclick="go(14)">Choose optional review model</button>'}</div><p id="courtAdvice"></p>`
 }catch(e){box.textContent=e.message}
}
async function reviewWithModel(button){
 const box=$('#courtAdvice');button.disabled=true;box.textContent='Reviewing…'
 try{
 const p=await request('prepare',lawPayload())
 const result=await request('advice',{job:'court',model:agentModels.court,text:p.document.slice(0,9000)})
 box.textContent='Model suggestion · '+result.answer
 }catch(e){box.textContent=e.message}finally{button.disabled=false}
}

function relevantTitle(s){
 const domains=new Set(Object.keys(changes(draft)).map(k=>data.rules[k].domain))
 if(customCode)domains.add('Budget')
 if(taxReferral())domains.add('Tax')
 const terms={Tax:/tax|revenue|tabor|levy/i,Budget:/fund|benefit|budget|child|program|famil|afford/i,Housing:/rent|home|housing|tenant|lease/i,Work:/job|labor|wage|employ|worker/i,Competition:/compan|business|small|retail|store|market/i}
 return [...domains].some(k=>terms[k]?.test(s))||/legislatur|governor|bill\b|ballot|election|legislat|lawmakers|judge|court|senate/i.test(s)
}
function headlineView(stats){
 const entries=headlines?.items||[]
 const active=entries.map((r,i)=>({...r,i,relevant:relevantTitle(r.title)})).sort((a,b)=>+b.relevant-+a.relevant)
 const visible=allHeadlines?active:active.filter(h=>h.relevant||newsVotes[h.url])
 const base=trialSummary(civic,taxReferral(),risk,config.seed,0)
 if(stats.historical)stats=trialSummary(civic,taxReferral(),risk,config.seed,newsShift())
 const feeds=headlines?.feeds.map(f=>`<small>${esc(f.source)} · ${f.at?new Date(f.at).toLocaleString('en-US'):'unavailable'}${f.stale?' · stale or offline':''}</small>`).join('')||''
 return `<section class="card"><div class="spread"><h2>Colorado headlines</h2>${badge('Opt-in RSS')}</div>
 <p>Request public headlines from The Colorado Sun and Colorado Public Radio. Only the two feed addresses are requested. Topic matching runs locally. Refresh is limited to once a minute.</p>
 <div class="wrap">${fixed?'Open the local app to fetch headlines.':`<button class="primary" onclick="loadHeadlines()" ${newsLoading?'disabled':''}>${newsLoading?'Checking feeds…':headlines?'Refresh headlines':'Collect headlines'}</button>`}${feeds}</div>
 <p role="status">${esc(newsError)}</p>
 </section><section class="card"><h2>What if support shifts?</h2>${sessionEnabled()?'<div class="note">Preview only. Choose Vote assumptions in Vote & odds to use headline adjustments. The 2025 replay is unaffected.</div>':''}
 <p>Choose an assumed response to each story. Every selection adds or removes one percentage point from support in each vote trial. Total adjustment is capped at ±5 points. Manual votes stay unchanged. These headlines are current context and may be later than the proposed effective date.</p>
 <div class="grid3">${kpi('Your adjustment',(newsShift()>0?'+':'')+newsShift()+' pp','Neutral by default')+kpi('Without adjustment',pct(base.force),'In force after review')+kpi('With adjustment',pct(stats.force),'In force after review')}</div>
 <div class="wrap"><button onclick="powerSwitch('vote')">View vote trials →</button><button onclick="newsVotes={};updateDecision()">Clear assumptions</button>
 ${entries.length?`<button class="link" onclick="allHeadlines=!allHeadlines;updateDecision()">${allHeadlines?'Show topic matches':'Show all '+entries.length}</button>`:''}</div>
 ${entries.length&&!visible.length?'<p>No matching policy headlines. Select Show all to see the rest.</p>':''}
 ${visible.map(h=>`<div class="headline"><div><small>${esc(h.source)} · ${esc(h.date.slice(0,10))} UTC · ${h.relevant?'Topic keyword match':'Other news'}</small><br><a target="_blank" rel="noopener noreferrer" href="${esc(h.url)}">${esc(h.title)} ↗</a></div>
 <select aria-label="Assumed response to headline ${h.i+1}" onchange="setHeadline(${h.i},+this.value)">${options({'0':'Neutral','1':'Support +1 pp','-1':'Opposition −1 pp'},newsVotes[h.url]||0)}</select></div>`).join('')}
 </section>`
}
async function loadHeadlines(){
 if(newsLoading||fixed)return
 newsLoading=true;newsError='';updateDecision()
 try{
 headlines=await request('news?refresh='+(headlines?1:0))
 newsVotes=Object.fromEntries(chosenNews().filter(h=>headlines.items.some(i=>i.url===h.url)).map(h=>[h.url,h.points]))
 if(!headlines.items.length)newsError='No feed available. Trials still work with your assumptions.'
 }catch(err){newsError=err.message}finally{newsLoading=false;if(page===7&&powerPanel==='news')updateDecision()}
}
function setHeadline(i,n){newsVotes[headlines.items[i].url]=n;updateDecision()}
