let civic={route:'ordinary',committee:true,house:38,senate:21,governor:'sign',overrideH:40,overrideS:22,yes:53,court:false}
let decisionRecord=null
let powerPanel='map'
function powerLinks(){
 const buttons={map:'Authority map',vote:'Vote & odds',court:'Court & cases',news:'News',rank:'Rank options'}
 const short={map:'Map',vote:'Vote',court:'Court',news:'News',rank:'Rank'}
 const active=page===2?'rank':powerPanel
 const tabs=Object.entries(buttons).map(([k,t])=>`<button ${active===k?'class="selected" aria-current="page"':''} aria-label="${t}" onclick="powerSwitch('${k}')"><span>${t}</span><span class="powerShort">${short[k]}</span></button>`).join('')
 return `<div class="govHeading"><h1>${active==='rank'?'Policy priorities':'Who decides in Colorado?'}</h1>
 <div class="powerTabs" role="group" aria-label="Power">${tabs}${!fixed||data?.society?'<button onclick="go(23)">Elections ↗</button>':''}</div></div>`
}
function powerSwitch(k){
 if(k==='rank')return go(2)
 powerPanel=k;go(7)
}
function decision(p,tax){
 const ballot=p.route!=='ordinary'||tax
 const initiative=p.route==='initiative'
 const checks=[]
 const check=(name,detail,ok)=>{checks.push({name,detail,ok});return ok}
 let result=true,decider=''
 if(!initiative){
 result=check('Committees',p.committee?'Released for votes':'Held in committee',p.committee)
 if(result)result=check('House',p.house+' of 65 · needs 33',p.house>=33)
 if(result)result=check('Senate',p.senate+' of 35 · needs 18',p.senate>=18)
 }else result=check('Initiative',p.titleDenied?'Title denied before the ballot':'Assumed qualified for the ballot',!p.titleDenied)
 if(result&&ballot)result=check('Voters',p.yes+'% yes · needs over 50%',p.yes>50)
 else if(result&&p.governor==='veto'){
 checks.push({name:'Governor',detail:'Veto · sent back',ok:null})
 result=check('House override',p.overrideH+' of 65 · needs 44',p.overrideH>=44)
 if(result)result=check('Senate override',p.overrideS+' of 35 · needs 24',p.overrideS>=24)
 }else if(result)check('Governor',p.governor==='sign'?'Signed':'Effective without signature',true)
 decider=checks.at(-1).name
 const enacted=result
 if(result&&p.court){
 result=check('Judicial review',p.court==='stay'?'Enforcement paused for the full model period':'Invalidated after a challenge',false);decider='Judicial review'
 }else if(result&&p.challenged){check('Judicial review','Remains enforceable after review',true);decider='Judicial review'}
 return {checks,pass:result,enacted,decider,ballot,initiative}
}
function pivotal(p,tax){
 const options={committee:['Committees',!p.committee],house:['House',p.house>=33?32:33],
 senate:['Senate',p.senate>=18?17:18],governor:['Governor',p.governor==='veto'?'sign':'veto'],
 overrideH:['House override',p.overrideH>=44?43:44],overrideS:['Senate override',p.overrideS>=24?23:24],
 yes:['Voters',p.yes>50?50:51]}
 const outcome=decision(p,tax)
 return Object.entries(options).filter(([key,[name,value]])=>decision({...p,[key]:value},tax).pass!==outcome.pass).map(([k,[name]])=>name)
}
function leverage(p,tax){
 const route=decision(p,tax)
 const choices=route.initiative?{Voters:[0,1]}:route.ballot?
  {Committees:[0,1],House:[0,1],Senate:[0,1],Voters:[0,1]}:
  {Committees:[0,1],House:[0,1,2],Senate:[0,1,2],Governor:[0,1]}
 const passes=x=>decision({...p,committee:!!x.Committees,house:x.House?33:0,senate:x.Senate?18:0,
  overrideH:x.House===2?44:0,overrideS:x.Senate===2?24:0,governor:x.Governor?'sign':'veto',
  yes:x.Voters?51:49,court:false},tax).pass
 return Object.keys(choices).map(key=>{
  let cases=[{}]
  for(const [k,states] of Object.entries(choices)){
   if(k!==key)cases=cases.flatMap(c=>states.map(n=>({...c,[k]:n})))
  }
  const swings=cases.filter(x=>passes({...x,[key]:0})!==passes({...x,[key]:choices[key].at(-1)})).length
  return {key,swings,total:cases.length,share:100*swings/cases.length}
 }).sort((a,b)=>b.share-a.share)
}
function taxReferral(){return ['income','business','sales'].some(k=>draft[k]>data.base[k])||/^\s*levy\s*=/m.test(customCode)}
function activeProposal(){return draftCount()>0&&!pendingText}
function institutions(){
 $('#stage').innerHTML=powerLinks()+(powerPanel==='map'
  ? '<div id="voteArea"></div><div id="powerSummary"></div>'
  : '<p>Vote counts and probabilities are scenario assumptions.</p><div id="powerSummary"></div><div id="voteArea"></div>')+footer()
 updateDecision()
}
function voteChange(k,v){
 civic[k]=v;updateDecision()
}
function updateDecision(){
 if(!$('#voteArea')||page!==7)return
 const tax=taxReferral(),v=decision(civic,tax)
 const stats=powerTrials()
 const ready=activeProposal()
 const box=$('#voteArea')
 if(powerPanel==='map'){
  box.innerHTML=authorityMap(v)
  mountAuthorityMap()
  $('#powerSummary').innerHTML=authoritySummary(stats,ready,v.decider)
  return
 }
 $('#powerSummary').innerHTML=`<div class="powerSummary"><div><small>${ready?'Draft · '+months[config.start-1]+' 1, 2026':'Illustrative case'}</small><strong>${ready?packageName(draft):pendingText?'Unchecked text':'No bill staged'}</strong></div>
 <div><small>Manual vote</small><strong class="${v.pass?'up':'down'}">${v.pass?'In force':'Blocked'} · ${v.decider}</strong></div>
 <div><small>${stats.historical?'2025 replay':'Vote trials'} · approved</small><strong>${pct(stats.approval)}</strong></div><div><small>In force after review</small><strong>${pct(stats.force)}</strong></div>
 <button class="primary" onclick="${powerPanel==='vote'?(ready?'runVote()':'go(8)'):"powerSwitch('vote')"}" ${fixed&&powerPanel==='vote'?'disabled':''}>${powerPanel==='vote'?(ready?'Run manual outcome':'Change law'):'Test a vote →'}</button></div>`
 if(powerPanel==='court'){box.innerHTML=courtView(v);if(!fixed)reviewCourt();return}
 if(powerPanel==='news'){box.innerHTML=headlineView(stats);return}
 box.innerHTML=votePanel(tax,v)+coalitionPanel(stats)+sessionPanel(v,stats)+oddsPanel(stats,v)+leveragePanel(tax)
}
function votePanel(tax,v){
 const slider=(k,title,max)=>`<label class="voteInput"><span>${title}</span><input aria-label="${title}" type="range" min="0" max="${max}" value="${civic[k]}" oninput="this.nextElementSibling.textContent=this.value" onchange="voteChange('${k}',Number(this.value))"><b>${civic[k]}</b></label>`
 const routeOptions=tax?{referral:'Referred tax measure',initiative:'Citizen initiative'}:{ordinary:'Ordinary bill',referral:'Legislative referral',initiative:'Citizen initiative'}
 const list=Object.entries(changes(draft))
 const pivots=pivotal(civic,tax)
 return `<div class="card"><div class="spread"><h2>One vote, step by step</h2>${badge('Manual assumptions')}</div>
 <p>${activeProposal()?list.map(([k,x])=>data.rules[k].label+' · '+valueLabel(k,x)).join(' &nbsp; / &nbsp; ')+codeBox(customCode):'Explore the process with sample votes. Check a proposal in Change law to run its economic effects.'}</p>
 ${tax?'<div class="note warn">A modeled rate increase or new levy goes to voters under the TABOR scenario. The governor does not act on a referred bill.</div>':''}
 <div class="wrap deskChips">${caseButtons()}</div>
 <div class="voteLayout"><div class="voteInputs">
 <label>Procedure<select aria-label="Procedure" onchange="voteChange('route',this.value)">${options(routeOptions,tax&&civic.route==='ordinary'?'referral':civic.route)}</select></label>
 ${v.initiative?`<label><input type="checkbox" ${civic.titleDenied?'checked':''} onchange="voteChange('titleDenied',this.checked)"> Title denied before ballot</label>`:`<label><input type="checkbox" ${civic.committee?'checked':''} onchange="voteChange('committee',this.checked)"> Committees release the bill</label>
 ${slider('house','House yes',65)}${slider('senate','Senate yes',35)}`}
 ${v.ballot?slider('yes','Voter support, %',100):`<label>Governor<select aria-label="Governor" onchange="voteChange('governor',this.value)">${options({sign:'Sign',pass:'No signature',veto:'Veto'},civic.governor)}</select></label>
 ${civic.governor==='veto'?slider('overrideH','House override',65)+slider('overrideS','Senate override',35):''}`}
 ${courtSelect()}
 </div><div><div class="votePath">${v.checks.map(o=>`<div class="${o.ok===false?'fail':o.ok===null?'pause':''}"><b>${o.name}</b><span>${o.detail}</span></div>`).join('')}</div>
 <h2 class="${v.pass?'up':'down'}">${v.pass?'In force':'Blocked'} · ${v.decider}</h2>
 <p>${v.pass?'The proposal would apply in '+months[config.start-1]+' 2026.':'The original rules would remain in force.'}</p>
 ${fixed?'':`<button class="primary" onclick="${activeProposal()?'runVote()':'go(8)'}">${activeProposal()?'Run this outcome →':'Prepare a law →'}</button>`}</div></div>
 <div class="note"><b>Who can change this outcome alone?</b><br>${pivots.join(' · ')||'No single change in voting thresholds reverses this outcome.'}<br><small>Flip one vote result, committee decision or veto at a time. Hold all other assumptions, including court action, fixed.</small></div>
 </div>`
}
function leveragePanel(tax){
 return `<section class="card"><div class="spread"><h2>How often can one institution flip passage?</h2>${badge('Hypothetical')}</div>
 ${table(['Institution','Decisive cases','Other configurations','Switch rate'],leverage({...civic,titleDenied:false},tax).map(o=>`<tr><td>${o.key}</td><td>${o.swings}</td><td>${o.total}</td><td>${pct(o.share)}<div class="tinyBar"><i style="width:${o.share}%;background:var(--gain)"></i></div></td></tr>`).join(''))}
 <p>Each row changes one institution from full opposition to full support across equally weighted combinations of other choices for this procedure. Ordinary chambers can reject, pass or support an override. The ballot is assumed qualified. Judicial review is separate. Switch rates overlap and measure formal leverage in this exercise.</p></section>`
}
async function runVote(sample=false){
 if(busy||fixed||!activeProposal())return
 const proposal=lawPayload(),before=data.serial
 const stats=powerTrials()
 const v=sample?stats.sample:decision(civic,taxReferral())
 const record={proposal,v,sample,trial:stats.index,stats,settings:{...risk,source:stats.historical?'2025 replay':'votes',subjects:stats.tags||[],advocacy:stats.response||null,experiment:{...config}},votes:{...civic},headlines:stats.historical?[]:chosenNews(),seed:config.seed}
 await launch(!v.pass)
 if(data.serial!==before){decisionRecord={serial:data.serial,...record};overview()}
}
function decisionBanner(){
 if((hasLaw()&&!comparing())||!decisionRecord||decisionRecord.serial!==data.serial)return ''
 const {v,sample,trial}=decisionRecord
 return `<div class="note space"><b>${sample?'Trial #'+trial:'Manual vote'} · ${v.pass?'In force':'Blocked'} · ${v.decider}</b> · ${v.pass?'This run includes the proposed changes.':'The economy keeps current rules. Your original proposal remains in Change law.'}
 <button class="link" onclick="decisionReceipt()">View decision record →</button></div>`
}
function decisionReceipt(){
 const {v,proposal,sample,stats,seed,headlines,settings,votes}=decisionRecord
 modal('Decision record',`<h3>${sample?'Trial #'+stats.index:'Manual path'} · Seed ${seed}</h3>
 <p>Proposed start · ${months[proposal.start-1]} 1, 2026 · ${v.pass?'Effective':'Blocked'}</p>
 ${table(['Stage','Outcome'],v.checks.map(o=>`<tr><td>${o.name}</td><td>${o.detail}</td></tr>`).join(''))}
 <p>Across ${fmt(stats.n)} trials, ${pct(stats.approval)} approved, ${pct(stats.force)} in force. The economic run uses the single outcome above.</p>
 ${codeBox(JSON.stringify({proposal,votes,settings,headlines},null,2))}`)
}
