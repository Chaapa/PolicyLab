let civic={route:'ordinary',committee:true,house:38,senate:21,governor:'sign',overrideH:40,overrideS:22,yes:53,court:false}
let decisionRecord=null
function powerLinks(){
 return `<div class="topSwitch"><button class="${page===7?'selected':''}" onclick="go(7)">Government & votes</button><button class="${page===2?'selected':''}" onclick="go(2)">Rank policy options</button></div>`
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
 }else check('Initiative','Assumed qualified for the ballot',true)
 if(result&&ballot)result=check('Voters',p.yes+'% yes · needs over 50%',p.yes>50)
 else if(result&&p.governor==='veto'){
 checks.push({name:'Governor',detail:'Veto · sent back',ok:null})
 result=check('House override',p.overrideH+' of 65 · needs 44',p.overrideH>=44)
 if(result)result=check('Senate override',p.overrideS+' of 35 · needs 24',p.overrideS>=24)
 }else if(result)check('Governor',p.governor==='sign'?'Signed':'Effective without signature',true)
 decider=checks.at(-1).name
 const enacted=result
 if(result&&p.court){result=check('Judicial review','Invalidated after a challenge',false);decider='Judicial review'}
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
function taxReferral(){return ['income','business','sales'].some(k=>draft[k]>data.base[k])}
function institutions(){
 $('#stage').innerHTML=powerLinks()+head('Who can decide?', 'Colorado · Formal authority and a hypothetical vote on your draft')+`
 <section class="card"><div class="tree">
 <div class="sourcePower"><b>Colorado voters & state constitution</b><small>Elect representatives and statewide officers · reserve initiative and referendum powers</small></div>
 <div class="treeBranches">
 <article><span>01 / Legislative</span><h3>General Assembly</h3><b>House · 65 &nbsp; Senate · 35</b><p>Committees hear bills. Both chambers must agree to the same text. The legislature appropriates funds. The Joint Budget Committee prepares budget recommendations.</p></article>
 <article><span>02 / Executive</span><h3>Governor & agencies</h3><b>Sign · veto · administer</b><p>Most departments report to the governor. The treasurer, attorney general and secretary of state separately lead their departments. Agencies implement enacted laws.</p></article>
 <article><span>03 / Judicial</span><h3>State courts</h3><b>Trial → appeals → Supreme Court</b><p>Courts interpret laws in cases. A challenge can result in invalidation. The Colorado Supreme Court is the highest state court. Review is separate from the legislative vote.</p></article>
 </div></div><p>Each branch has its own authority. Private companies, landlords, unions and workers have economic stakes. Cash gains do not confer a formal vote over legislation.</p></section>
 <div id="voteArea"></div>
 <div class="card"><h3>Scope and official references</h3><p>This exercise assumes the same text on final passage, simplified committee review and a qualified statutory ballot measure. The vote counts are adjustable examples. No actual legislator positions, election forecasts, timing rules, constitutional amendments, funding requirements or detailed legal eligibility are inferred. Tax-rate increases use a single referred measure for the full package. Courts act only in an assumed challenge.</p>
 <div class="wrap small"><a target="_blank" rel="noopener" href="https://content.leg.colorado.gov/sites/default/files/fy2023_acfr_.pdf#page=11">Government structure ↗</a><a target="_blank" rel="noopener" href="https://content.leg.colorado.gov/agencies/office-legislative-legal-services/constitutional-requirements">Constitutional rules ↗</a>
 <a target="_blank" rel="noopener" href="https://content.leg.colorado.gov/sites/default/files/how_a_bill_becomes_a_law_accessible_2.pdf">Bill procedure ↗</a><a target="_blank" rel="noopener" href="https://content.leg.colorado.gov/agencies/legislative-council-staff/tabor">TABOR ↗</a><a target="_blank" rel="noopener" href="https://www.coloradojudicial.gov/sites/default/files/2026-07/Impact_of_Judicial_Review_Lesson_Plan_July_2026.pdf">Judicial review ↗</a></div></div>`
 updateDecision()
}
function voteChange(k,v){
 civic[k]=v;updateDecision()
}
function updateDecision(){
 if(!$('#voteArea'))return
 const tax=taxReferral(),v=decision(civic,tax),pivots=pivotal(civic,tax)
 const slider=(k,title,max)=>`<label class="voteInput"><span>${title}</span><input aria-label="${title}" type="range" min="0" max="${max}" value="${civic[k]}" oninput="this.nextElementSibling.textContent=this.value" onchange="voteChange('${k}',Number(this.value))"><b>${civic[k]}</b></label>`
 const routeOptions=tax?{referral:'Referred tax measure',initiative:'Citizen initiative'}:{ordinary:'Ordinary bill',referral:'Legislative referral',initiative:'Citizen initiative'}
 const list=Object.entries(changes(draft)),influence=leverage(civic,tax)
 if(!list.length){
 $('#voteArea').innerHTML=`<section class="card"><h2>Which decisions can change the outcome?</h2>
 <p>For an ordinary bill, committees release the text before both chambers vote. The governor may sign or veto it. Legislators can override a veto. A referred measure goes directly to voters after the chambers approve it.</p>
 <div class="wrap space">${fixed?'':`<button class="primary" onclick="go(8)">Design a change to test →</button>`}<button onclick="go(2)">Rank policy options</button></div>
 <p>An economic ranking reflects your priorities. Voting rules determine whether a draft passes.</p></section>`
 return
 }
 $('#voteArea').innerHTML=`<div class="card"><div class="spread"><h2>Simulate the decision · ${months[config.start-1]} 2026</h2>${badge(packageName(draft))}</div>
 <p>${list.map(([k,x])=>data.rules[k].label+' · '+valueLabel(k,x)).join(' &nbsp; / &nbsp; ')||'The draft retains existing rules.'}</p>
 ${tax?'<div class="note warn">This draft increases a modeled tax rate. Voter approval applies under the TABOR scenario. The governor does not act on a referred bill.</div>':''}
 <div class="voteLayout"><div class="voteInputs">
 <label>Procedure<select aria-label="Procedure" onchange="voteChange('route',this.value)">${options(routeOptions,tax&&civic.route==='ordinary'?'referral':civic.route)}</select></label>
 ${v.initiative?'':`<label><input type="checkbox" ${civic.committee?'checked':''} onchange="voteChange('committee',this.checked)"> Committees release the bill</label>
 ${slider('house','House yes',65)}${slider('senate','Senate yes',35)}`}
 ${v.ballot?slider('yes','Voter support, %',100):`<label>Governor<select aria-label="Governor" onchange="voteChange('governor',this.value)">${options({sign:'Sign',pass:'No signature',veto:'Veto'},civic.governor)}</select></label>
 ${civic.governor==='veto'?slider('overrideH','House override',65)+slider('overrideS','Senate override',35):''}`}
 <label><input type="checkbox" ${civic.court?'checked':''} onchange="voteChange('court',this.checked)"> Assume a court invalidates the law before implementation</label>
 </div><div><div class="votePath">${v.checks.map(o=>`<div class="${o.ok===false?'fail':o.ok===null?'pause':''}"><b>${o.name}</b><span>${o.detail}</span></div>`).join('')}</div>
 <h2 class="${v.pass?'up':'down'}">${v.pass?'In force':'Blocked'} · ${v.decider}</h2>
 <p>${v.pass?'The proposed policy applies in the selected month.':'The original rules remain in force for both branches.'}</p></div></div>
 <div class="note"><b>Who can change this outcome alone?</b><br>${pivots.join(' · ')||'No single change in voting thresholds reverses this outcome.'}<br><small>Flip one vote result, committee decision or veto at a time. Hold all other assumptions, including court action, fixed.</small></div>
 ${fixed?'':`<button class="primary space" onclick="runVote()">Run the decision outcome →</button><p class="small">Run comparison in the designer assumes the draft takes effect.</p>`}
 </div><section class="card"><div class="spread"><h2>How often can one institution flip passage?</h2>${badge('Hypothetical')}</div>
 ${table(['Institution','Decisive cases','Other configurations','Switch rate'],influence.map(o=>`<tr><td>${o.key}</td><td>${o.swings}</td><td>${o.total}</td><td>${pct(o.share)}<div class="tinyBar"><i style="width:${o.share}%;background:var(--gain)"></i></div></td></tr>`).join(''))}
 <p>Each row changes one institution from full opposition to full support across equally weighted combinations of other choices for this procedure. Ordinary chambers can reject, pass or support an override. Other choices are binary. Court review is excluded. These rates overlap, need not sum to 100% and do not estimate real political power.</p></section>`
}
async function runVote(){
 if(busy||fixed||!Object.keys(changes(draft)).length)return
 const v=decision(civic,taxReferral()),proposal={...draft}
 const before=data.serial
 if(!v.pass){draft={...data.base};preset='No change';rail(true)}
 await launch()
 if(data.serial!==before){
 decisionRecord={serial:data.serial,proposal,v}
 if(!v.pass){draft=proposal;preset=packageName(draft);rail(true)}
 overview()
 }else{draft=proposal;preset=packageName(draft);rail(true)}
}
function decisionBanner(){
 if((hasLaw()&&!comparing())||!decisionRecord||decisionRecord.serial!==data.serial)return ''
 const {proposal,v}=decisionRecord
 return `<div class="note space"><b>${packageName(proposal)} · ${v.pass?'In force':'Blocked'} by ${v.decider}</b> · ${v.pass?'This run includes the proposed changes.':'The economy keeps the baseline rules. Your original proposal remains in the designer.'}</div>`
}
