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
 ${stats.historical?'App draws one bill ID uniformly with replacement per trial. A veto or failed bill stops here. Independent challenge and adverse outcome draws apply to enacted measures. Judicial outcomes are hypothetical. The same seed and pool reproduce the sample.':`<p>Each vote starts at the support set above. Add the headline and household advocacy adjustments, then a normal shock in percentage points with the chosen spread. The shock combines a shared draw × 0.8 and an independent draw × 0.6. Clip to the chamber size and round. Other probabilities use independent yes/no draws. Review can stop only an approved and challenged law. The initiative route includes the ballot access assumption.</p>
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
let selectedAuthority='governor'
const authority={
 people:['Residents & groups','Testify · organize','Workers, companies, unions and owners can advocate and testify. Financial gains are reported separately from voting authority.','votes'],
 voters:['Voters','Elect · petition · retain','Elect representatives and executive officers. Decide statutory ballot measures and judicial retention questions.','ballot'],
 charter:['Constitution','Limits every branch','Sets the boundaries of authority. Constitutional amendments have different requirements and are outside the ordinary statutory simulation.','constitution'],
 counsel:['Sponsors & counsel','Request · draft','A legislator can request a bill from the Office of Legislative Legal Services. The proposal editor is a research draft with no official sponsor.','counsel'],
 committee:['Committees','Hear · amend · hold','Hear testimony, amend measures and decide whether to advance them. A committee hold ends this simulated session for the bill.','votes'],
 budget:['Budget review','Fiscal impact','Fiscal staff estimate costs. The Joint Budget Committee develops budget recommendations. A funding warning signals that an appropriation may need further work.','structure'],
 house:['House','Needs 33 of 65','The House and Senate must approve the same text. In this model, the House needs 33 votes for passage and 44 to override a veto. Either chamber can introduce an ordinary bill, subject to constitutional limits.','constitution'],
 senate:['Senate','Needs 18 of 35','The Senate must approve the same text as the House. In this model, it needs 18 votes for passage and 24 to override a veto.','constitution'],
 governor:['Governor','Sign · veto · appoint','The governor can sign, veto or let a bill take effect unsigned. An override needs both chambers. The governor also appoints judges from nominees.','votes'],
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

// The direction of each relationship is shared by the graph and its text equivalent.
const edges=[
 ['people','counsel','Propose a bill'],['people','voters','Advocate',1],['charter','voters','Reserved powers',1],
 ['voters','officers','Elect'],['voters','title','Petition'],
 ['charter','selection','Sets rules',1],['selection','supreme','Appoint & retain',1],
 ['counsel','committee','Introduce'],['budget','committee','Fiscal review',1],['committee','house','Release bill'],
 ['house','senate','Sends text'],['senate','governor','Sends bill'],['senate','ballot','Refers to voters'],
 ['governor','house','Can veto',1],['governor','agencies','Directs'],['governor','tax','Oversees',1],
 ['title','ballot','Qualifies'],['title','supreme','Title dispute',1],
 ['ballot','agencies','Approval'],['agencies','tax','Administer'],
 ['tax','effect','Implement'],['agencies','effect','Apply'],['effect','party','Affects'],
 ['party','district','Files suit'],['district','appeals','Appeal'],['appeals','supreme','Review'],
 ['district','agencies','Court order',1]
]
const govBranches={
 legislative:['Legislative', {counsel:'note-pencil',committee:'chats',budget:'coins',house:'bank',senate:'lectern'}],
 executive:['Executive', {governor:'pen-nib',agencies:'buildings',tax:'hand-coins',officers:'identification-card'}],
 judicial:['Judicial', {selection:'user-check',district:'gavel',appeals:'books',supreme:'scales'}],
 public:['Public participation', {people:'megaphone',voters:'users-three',party:'user',title:'file-magnifying-glass',ballot:'check-square'}],
 rules:['Rules & implementation', {charter:'scroll',effect:'seal-check'}]
}
const govMeta=Object.fromEntries(Object.entries(govBranches).flatMap(([group,[title,icons]])=>
 Object.entries(icons).map(([k,symbol])=>[k,{group,title,symbol}])))
const govCheck={Committees:'committee',House:'house',Senate:'senate',Governor:'governor',Voters:'ballot',
 Initiative:'title','Judicial review':'district','House override':'house','Senate override':'senate'}
const govLinks=k=>edges.filter(([a,b])=>a===k||b===k)
const govOther=([a,b],k)=>k===a?b:a
const govStateIcon={pass:'check-circle',pause:'arrow-u-up-left',stop:'x-circle'}
const govIcon=(key,size=18)=>`<svg width="${size}" height="${size}" viewBox="0 0 256 256" fill="currentColor" aria-hidden="true"><use href="#ph-${key}"/></svg>`

let govOverview=false,govHistory=[],govSteps=[],lastDecision=''
function govPath(v){
 const steps=v.checks.map(({name,detail,ok})=>({key:govCheck[name],name,detail,state:ok===null?'pause':ok?'pass':'stop'}))
 if(v.pass)steps.push({key:'effect',name:'Implementation',detail:'In force',state:'pass'})
 return steps
}
function authorityMap(v){
 govSteps=govPath(v)
 // A changed vote should open at its deciding step, including failed overrides.
 const fingerprint=JSON.stringify(govSteps)
 if(fingerprint!==lastDecision){
  selectedAuthority=govCheck[v.decider]
  govHistory=[]
  lastDecision=fingerprint
 }
 const jump=Object.values(govBranches).map(([title,items])=>`<optgroup label="${title}">${Object.keys(items)
  .map(k=>`<option value="${k}">${authority[k][0]}</option>`).join('')}</optgroup>`).join('')
 return `<section class="government" aria-label="Colorado authority and review network">
 <div id="govDock"><div class="govWorkspace">
  <div class="govSheet">
   <div class="govTools">
    <div role="group" aria-label="Map view" class="govModes">
     <button id="govLocal" onclick="setGovOverview(false)">${govIcon('share-network')}Connections</button>
     <button id="govAll" onclick="setGovOverview(true)">${govIcon('graph')}Full map</button>
    </div>
    <div class="govToolsRight">
     <button class="govTool" id="govBack" title="Previous institution" aria-label="Previous institution" onclick="showInstitution(govHistory.pop(),'back')">${govIcon('arrow-left')}</button>
     <label class="govJump">${govIcon('list-magnifying-glass',19)}<select aria-label="Jump to institution" onchange="showInstitution(this.value,'jump');this.value=''"><option value="" disabled selected>Jump to…</option>${jump}</select></label>
     <button class="govTool" id="govExpand" onclick="expandGovMap()" aria-label="Expand map" title="Expand map">${govIcon('arrows-out-simple',19)}</button>
    </div>
   </div>
   <div class="govViewport"><div id="govMap" role="group" aria-label="Institution connections"></div></div>
   <div class="govKey"><span><i></i>Procedure or authority</span><span><i></i>Review or influence</span></div>
  </div>
  <div id="govDetail" aria-live="polite" aria-atomic="true"></div>
 </div></div>
 <dialog id="govLarge" aria-label="Expanded authority map" onclose="restoreGovMap()"></dialog>
 <div class="govRoute"><div><small>Manual vote</small><strong class="${v.pass?'up':'down'}">${v.pass?'In force':'Blocked'}</strong></div>
 <ol>${govSteps.map(({key,name,detail,state})=>`<li><button class="${state}" title="${name} · ${detail}" data-step="${key}" aria-label="${name} · ${detail}" onclick="showInstitution('${key}','step')">${govIcon(govStateIcon[state],18)}${name}</button></li>`).join('')}</ol>
 <button onclick="powerSwitch('vote')" class="primary">Test a vote ${icon('arrow',16)}</button></div></section>`
}
function authoritySummary(stats,ready,decider){
 return `<div class="govContext">
 <div><small>${ready?'Draft · '+months[config.start-1]+' 1, 2026':'Illustrative case'}</small><b>${ready?packageName(draft):pendingText?'Unchecked text':'No bill staged'}</b></div>
 <div><small>Manual decision</small><b>${decider}</b></div>
 <div><small>${stats.historical?'2025 replay':'Vote trials'} · approved</small><b>${pct(stats.approval)}</b></div>
 <div><small>In force after review</small><b>${pct(stats.force)}</b></div>
 <button class="link" onclick="powerSwitch('court')">Court & cases ${icon('arrow',15)}</button></div>
 <details class="govNotes"><summary>How to read this map & sources</summary>
 <p>Select any participant to see its immediate connections. Arrows run from the source to the recipient. The full map shows all ${Object.keys(authority).length} participants and ${edges.length} relationships in this model. It shows one possible chamber order.</p>
 <p>Committees can hold a bill. Either chamber can defeat it. Both chambers can override a veto. On a ballot route the final approval belongs to voters. A court order can separately prevent enforcement. Staff and independent officers have no modeled veto.</p>
 <p>The manual vote follows your scenario. Trial percentages use simulated assumptions and may differ from the manual result.</p>
 <div class="wrap small">${Object.keys(references).map(refLink).join('')}</div>
 <p>Photography by Carol M. Highsmith · <a href="https://www.loc.gov/resource/highsm.48747/" target="_blank" rel="noopener noreferrer">Colorado State Capitol</a> and <a href="https://loc.gov/pictures/resource/highsm.33514/" target="_blank" rel="noopener noreferrer">Denver skyline</a>. Gates Frontiers Fund Colorado Collection within the Carol M. Highsmith Archive, Library of Congress, Prints and Photographs Division.</p></details>`
}
function govInspector(k){
 const [name,,note,ref]=authority[k],{title,group}=govMeta[k]
 const links=govLinks(k)
 const capitol=group==='legislative'||group==='executive'
 return `<div class="govPhoto ${capitol?'capitol':'city'}" role="img" aria-label="${capitol?'Colorado State Capitol':'Denver skyline'}"></div>
 <div class="govBio"><div class="govSection ${group}">${title}</div><h2>${name}</h2><p>${note}</p>
 <div class="govEvidence">${refLink(ref)}
 ${govSteps.filter(step=>step.key===k).map(({name,detail,state})=>`<div class="govResult ${state}">${govIcon(govStateIcon[state],16)} <span>${name.includes('override')?'Override · ':''}${detail}</span></div>`).join('')}</div>
 <div class="govRelated"><h3>Connections <span>${links.length}</span></h3>
 ${links.map(edge=>{
  const [a,b,t,dashed]=edge,peer=govOther(edge,k)
  return `<button data-peer="${peer}" onclick="showInstitution('${peer}','peer')" aria-label="${authority[a][0]} → ${t} → ${authority[b][0]}. Go to ${authority[peer][0]}">
   <span class="govWay ${a===k?'':'reverse'} ${dashed?'soft':''}">${icon('arrow',16)}</span><b>${authority[peer][0]}</b><span>${t}</span></button>`
 }).join('')}</div></div>`
}

// Fixed lanes keep the same node in the same position while exploring the full map.
// Columns follow legislation, executive action, public decisions and judicial review.
const govLanes=[
 ['counsel','people','voters','charter','selection'],
 ['committee','budget','officers','title','supreme'],
 ['house','senate',null,'ballot','appeals'],
 [null,'governor',null,'agencies','district'],
 [null,null,'tax','effect','party']
]
const govPortrait=[
 ['people','voters','charter','selection'],
 ['counsel','officers','title','supreme'],
 ['committee','budget','ballot','appeals'],
 ['house','senate',null,null],
 [null,'governor','agencies','district'],
 [null,'tax','effect','party']
]
function govPositions(k,all,narrow){
 const pos={}
 if(all){
  const rows=narrow?govPortrait:govLanes
  rows.forEach((lane,i)=>lane.forEach((id,j)=>{
   if(id)pos[id]=[100*(j+.5)/lane.length,100*(i+.35)/rows.length]
  }))
  if(narrow){
   pos.governor[0]=24
   pos.tax[0]=16
   pos.effect[0]=52
  }
  return pos
 }
 // Split neighbors across two banks. Rotate the layout for portrait screens.
 const peers=govLinks(k).map(e=>govOther(e,k))
 const split=Math.ceil(peers.length/2)
 pos[k]=narrow?[50,43]:[peers.length===1?73:50,43]
 const banks=[peers.slice(0,split),peers.slice(split)]
 banks.forEach((bank,i)=>{
  bank.forEach((key,j)=>{
   const spots=[[],[43],[19,70],[10,43,74]]
   pos[key]=narrow?[(j+.5)*100/bank.length,i?82:9]:[peers.length===1?27:i?84:16,spots[bank.length][j]]
  })
 })
 if(narrow&&peers.length===1){pos[k]=[50,63];pos[peers[0]]=[50,23]}
 return pos
}
function govNode(k){
 const [name,role]=authority[k],{group,symbol}=govMeta[k]
 const current=selectedAuthority===k
 const status=govSteps.findLast(s=>s.key===k)
 const edge=govLinks(selectedAuthority).find(e=>govOther(e,selectedAuthority)===k)
 const action=current?'setGovOverview(!govOverview)':`showInstitution('${k}','node')`
 return `<button type="button" class="govNode ${group} ${current?'chosen':edge?'near':''}" id="gov_${k}" data-node="${k}"
 aria-label="${name}" aria-pressed="${current}" title="${current?govOverview?'Show connections':'Show full map':name+' · '+role}" onclick="${action}">
 <span class="govSeal">${govIcon(symbol,32)}</span>
 <span class="govCaption"><b>${name}</b><small>${role}</small></span>
 ${status?`<span class="govMark ${status.state}" title="${status.detail}">${govIcon(govStateIcon[status.state],17)}</span>`:''}</button>`
}
function govConnector(p,q,all,narrow,width){
 // The anchor boxes include wrapped text. Vertical lines always clear the captions.
 // Half-pixel rounding of different seal sizes must not bend a horizontal line.
 const dx=Math.sign(Math.round(q.x-p.x)),dy=Math.sign(Math.round(q.y-p.y))
 const side=(n,dir)=>[n.x+dir*(n.r+5),n.y]
 const end=(n,dir)=>[n.x,dir>0?n.bottom+6:n.y-n.r-6]
 let start,finish,fromSide,toSide
 if(all){
  const pair=p.key+' '+q.key
  fromSide=!dy||pair==='governor house'||pair==='senate ballot'||(!narrow&&pair==='agencies tax')
  toSide=!dy||pair==='voters title'||(!narrow&&pair==='governor tax')
  start=fromSide?side(p,dx):end(p,dy)
  finish=toSide?side(q,-dx):end(q,-dy)
  // Keep the two lines out of Voters and the two lines into Revenue distinct.
  if(pair==='voters title')start[0]+=15
  if(pair==='agencies tax'){
   if(narrow){start[0]-=13;finish[0]+=13}
   else start[1]+=14
  }
  if(narrow&&pair==='governor tax')finish[0]-=8
  if(narrow&&pair==='senate ballot')finish[0]-=15
 }else if(narrow){
  start=end(p,dy);finish=end(q,-dy)
  if(p.key===selectedAuthority)start[0]+=dx*24
  if(q.key===selectedAuthority)finish[0]-=dx*24
 }else{
  fromSide=toSide=true
  start=side(p,dx);finish=side(q,-dx)
  if(p.key===selectedAuthority)start[1]+=dy*16
  if(q.key===selectedAuthority)finish[1]-=dy*16
 }
 const [x,y]=start,[u,v]=finish
 const factor=fromSide===toSide ? .49 : .66
 const c1=fromSide?[x+(u-x)*factor,y]:[x,y+(v-y)*factor]
 const c2=toSide?[u+(x-u)*factor,v]:[u,v+(y-v)*factor]
 // Move labels along the curve to clear the captions below upper nodes.
 let t=.5
 if(narrow&&width<360)t=p.key===selectedAuthority ? .64 : .36
 else if(!narrow&&width<705&&dy)t+=dy*.16
 const s=1-t
 const at=i=>s**3*start[i]+3*s*s*t*c1[i]+3*s*t*t*c2[i]+t**3*finish[i]
 return {path:`M${x} ${y}C${c1} ${c2} ${u} ${v}`,x:at(0),y:at(1)}
}
function drawGovLinks(){
 const map=$('#govMap')
 if(!map?.clientWidth)return
 const compact=map.clientWidth<545
 const pos=govPositions(selectedAuthority,govOverview,compact)
 const coords={}
 // Position first, then measure once per redraw. ResizeObserver handles font and viewport changes.
 for(const [k,[x,y]] of Object.entries(pos)){
  const node=$('#gov_'+k)
  node.style.left=x+'%';node.style.top=y+'%'
 }
 const frame=map.getBoundingClientRect()
 for(const k of Object.keys(pos)){
  const node=$('#gov_'+k),seal=node.querySelector('.govSeal').getBoundingClientRect()
  coords[k]={key:k,x:seal.left-frame.left+seal.width/2,y:seal.top-frame.top+seal.height/2,
   r:seal.width/2,bottom:node.getBoundingClientRect().bottom-frame.top}
 }
 const links=govOverview?edges:govLinks(selectedAuthority)
 const markers=['direct','review','faint'].map(id=>`<marker id="gov-${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="${id}" d="M1 1L9 5L1 9" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>`).join('')
 let labels=''
 const paths=links.map(([a,b,label,dashed])=>{
  const line=govConnector(coords[a],coords[b],govOverview,compact,frame.width)
  const active=a===selectedAuthority||b===selectedAuthority
  const cls=active?(dashed?'review':'direct'):'faint'
  if(!govOverview)labels+=`<span class="govLabel ${cls}" data-pair="${a} ${b}" style="left:${line.x}px;top:${line.y}px">${label}</span>`
  return `<path data-pair="${a} ${b}" class="govEdge ${cls} ${dashed?'soft':''}" marker-end="url(#gov-${cls})" d="${line.path}"><title>${authority[a][0]} → ${label} → ${authority[b][0]}</title></path>`
 }).join('')
 $('#govInk').innerHTML=`<svg width="100%" height="100%"><defs>${markers}</defs>${paths}</svg>${labels}`
}

function govHighlight(key){
 const root=$('.govWorkspace')
 if(!root)return
 for(const el of root.querySelectorAll('[data-pair],[data-peer],[data-node]')){
  const {pair,peer,node}=el.dataset
  const ends=pair?.split(' ')
  const match=key&&(ends?ends.includes(key):key===peer||key===node)
  el.classList.toggle('traced',!!match)
  el.classList.toggle('muted',!!key&&!match&&node!==selectedAuthority)
 }
}
function renderGovSelection(){
 const map=$('#govMap')
 const ids=Object.keys(govPositions(selectedAuthority,govOverview,false))
 $('#govLocal').setAttribute?.('aria-pressed',String(!govOverview))
 $('#govAll').setAttribute?.('aria-pressed',String(govOverview))
 $('#govBack').disabled=!govHistory.length
 map.classList.toggle('overview',govOverview)
 map.classList.toggle('dense',ids.length===6)
 map.innerHTML='<div id="govInk" aria-hidden="true"></div>'+ids.map(govNode).join('')
 $('#govDetail').innerHTML=govInspector(selectedAuthority)
 for(const step of document.querySelectorAll?.('[data-step]')||[]){
  step.classList.toggle('current',step.dataset.step===selectedAuthority)
 }
 drawGovLinks()
}
function showInstitution(k,from){
 if(!authority[k])return
 if(k!==selectedAuthority&&from!=='back'){
  govHistory.push(selectedAuthority)
  if(govHistory.length>40)govHistory.shift()
 }
 selectedAuthority=k
 renderGovSelection()
 const node=$('#gov_'+k)
 if(from==='node'||from==='peer'||from==='step'||from==='back'&&!govHistory.length)node.focus({preventScroll:true})
 if(from==='peer'||from==='step'||(govOverview&&(from==='jump'||from==='back')))node.scrollIntoView({block:'nearest',inline:'nearest'})
}
function setGovOverview(all){
 const onNode=document.activeElement?.classList.contains('govNode')
 govOverview=all
 renderGovSelection()
 if(onNode)$('#gov_'+selectedAuthority).focus({preventScroll:true})
}
function mountAuthorityMap(){
 renderGovSelection()
 const root=$('.govWorkspace'),map=$('#govMap')
 if(!root.addEventListener)return
 const observer=new ResizeObserver(()=>{
  if(!map.isConnected)observer.disconnect()
  else drawGovLinks()
 })
 observer.observe(map)
 document.fonts?.ready.then(()=>{if(map.isConnected)drawGovLinks()})
 function trace(target){
  const el=target?.closest?.('[data-node],[data-peer]')
  const k=el?.dataset.node||el?.dataset.peer
  govHighlight(k&&k!==selectedAuthority?k:null)
 }
 for(const type of ['pointerover','focusin'])root.addEventListener(type,e=>trace(e.target))
 for(const type of ['pointerout','focusout'])root.addEventListener(type,e=>trace(e.relatedTarget))
}
function expandGovMap(){
 const dialog=$('#govLarge'),button=$('#govExpand')
 if(dialog.open)return dialog.close()
 dialog.append($('.govWorkspace'))
 button.innerHTML=govIcon('arrows-in-simple',19)
 button.title='Exit expanded map'
 button.setAttribute('aria-label',button.title)
 dialog.showModal()
 button.focus()
 drawGovLinks()
}
function restoreGovMap(){
 const button=$('#govExpand')
 $('#govDock').append($('.govWorkspace'))
 button.innerHTML=govIcon('arrows-out-simple',19)
 button.title='Expand map'
 button.setAttribute('aria-label',button.title)
 button.focus({preventScroll:true})
 drawGovLinks()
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
 const base=trialSummary(civic,taxReferral(),risk,config.seed,stats.response?.shift||0)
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
