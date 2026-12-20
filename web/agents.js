// Annual personal histories. Decisions belong to the completed run and a stable resident ID.
const oddsLabels={practice_access:'Time for practice',learning_chance:'Learning success',contact_chance:'Peer contact',task_chance:'Task success',review_access:'Employer review',promotion_chance:'Promotion check'}
const preparationLabels={training_years:'Years of training',habit_strength:'Routine influence'}
const agentFields={...preparationLabels,...oddsLabels}
const openingNote=a=>a.training_years?a.training_years+' years of prior training · routine influence '+a.habit_strength+'%':'Original learning rules · no prior training'
const personalGoals={
 Mastery:'Prioritizes craft and learns more easily.',
 Advancement:'Takes challenging work more often.',
 Stability:'Values continuity and prefers standard assignments.',
 Cooperation:'Prioritizes teamwork and connects more often.'
}
let personRun=null,personHome=null,personId=0,personMonth=1,personQuery=0,personPrior=null
function agentAssumptions(a){
 if(!a.agent_model)return 'Reference economy without individual skill checks.'
 return openingNote(a)+' · draw '+a.agent_draw+' · '+Object.keys(oddsLabels).map(k=>oddsLabels[k]+' '+a[k]+'%').join(' / ')+'.'
}
const agentPct=bp=>(bp/100).toFixed(2)+'%'
const personRow=(id,month,side=branch())=>personHome.decisions[side][id][month-1]
function eventLabel(r){
 if(r.promoted)return 'Promoted'
 if(r.passed)return 'No slot'
 if(r.review)return 'Review missed'
 if(r.active)return r.completed?'Task completed':'Task missed'
 return r.learned?'Skill improved':r.practice?'Practice missed':r.available?'Used familiar skills':'No practice'
}
function agentAnnual(id=personId){
 const rows=personHome.decisions[branch()][id]
 return {awards:rows.filter(r=>r.promoted).length,trained:rows.filter(r=>r.learned).length,
  tasks:rows.filter(r=>r.completed).length,paid:personHome.paths[branch()].reduce((s,r)=>s+r.wages,0)}
}
function currentPerson(){
 return personHome.members.find(p=>p.person===personId)
}
function sampleList(){
 const order=['Promotion and raise','Started a business','Different paths','Skilled but unsuccessful','Lost a promotion slot','Early breakthrough','Hired through a contact','Learning with a peer','Familiar routine','Working adult','Monthly practice','Resident']
 return order.filter(k=>run.agents.examples[k])
}
function loadSample(label){
 const item=run.agents.examples[label]
 if(item)loadPerson(item.home,item.person,item.month)
}
async function loadPerson(home,id=0,at=personMonth){
 const key=++personQuery,source=run
 try{
  const result=personHome?.profile.id===home?personHome:fixed?Object.values(data.examples).find(x=>x.profile.id===home):await request('household?id='+home+'&run='+data.serial)
  if(page!==20||key!==personQuery||source!==run)return
  if(!result?.decisions)throw Error('This household is unavailable in the saved example.')
  personHome=result
  personId=(result.members.find(p=>p.person===id)||result.members.find(p=>p.focal)||result.members[0]).person
  personMonth=at
  if(personPrior?.id!==personId)personPrior=null
  agentsView()
 }catch(err){
  if(page===20&&key===personQuery){
   if(!personHome)$('#stage').innerHTML=`<section class="card"><h2>Unable to load resident</h2><p>${esc(err.message)}</p><button onclick="go(5)">Overview</button></section>`
   toast(err.message)
  }
 }
}
function fromJournal(id,month){
 personQuery++;personRun=run;personPrior=null;personHome=caseData
 personId=(personHome.members.find(x=>x.focal)||personHome.members[0]).person
 personMonth=month
 go(20)
}
async function agentToJournal(){
 chosen=personHome.profile.id;caseData=personHome;caseMonth=personMonth
 if(caseMonth<scopeData.lo||caseMonth>scopeData.hi)await setWindow(1,12,4)
 else go(4)
}
function agentSettings(){
 const c=run.config
 const fields=Object.entries(agentFields).map(([k,name])=>{
  const bounds=data.agentSettings[k]
  const suffix=k==='training_years'?' yr':'%'
  return `<label class="oddsControl"><span>${name}</span><input aria-label="${name}" id="odds_${k}" type="range" min="0" max="${bounds.max}" value="${c[k]}" oninput="this.nextElementSibling.textContent=this.value+'${suffix}'" ${fixed?'disabled':''}><b>${c[k]}${suffix}</b></label>`
 }).join('')
 modal('Chance settings',`<p>Prior training builds skills and work experience before January. With training on, routine reduces exploration. Set years to 0 for the original fast-learning rules. The six other rates govern 2026 and later.</p>
 <div class="oddsGrid">${fields}</div>
 <div class="spread"><label>Personal draw <input type="number" step="1" min="0" max="999999" id="odds_agent_draw" aria-label="Personal draw" value="${c.agent_draw}" ${fixed?'disabled':''}></label>
 <small>Population seed ${c.seed}</small></div>
 <p class="space">A zero rate disables that event. Positive skill chances are limited to 1–95%. Each roll ranges from 0.00 to 99.99. It must fall below the chance to pass. Skills, goals and peer links are synthetic assumptions.</p>
 ${fixed?'<p>Open the local app to edit rates or draw again.</p>':`<div class="spread space"><button class="link" onclick="resetOdds()">Reset settings</button><button class="primary" onclick="applyOdds()">Apply & simulate</button></div>
 <small>Replaces the current run. Both paths use the same settings. The population and other market draws stay fixed.</small>`}`)
}
function resetOdds(){
 for(const [k,v] of Object.entries(data.agentSettings)){
  const input=$('#odds_'+k)
  if(!input)continue
  input.value=k==='training_years'?5:v.initial
  if(k!=='agent_draw')input.nextElementSibling.textContent=input.value+(k==='training_years'?' yr':'%')
 }
}
function applyOdds(){
 const values={}
 for(const k of [...Object.keys(agentFields),'agent_draw']){
  const input=$('#odds_'+k)
  if(!input.reportValidity())return
  values[k]=Number(input.value)
 }
 $('#modal').close()
 simulateAgents(values)
}
async function simulateAgents(overrides){
 if(fixed||busy)return
 if(hasLaw()&&!rolePreview())return toast('Your draft differs from this comparison. Run the draft or restore its terms first.')
 const before=config,serial=data.serial,compare=hasLaw(),mode=baselineView
 const resident=personHome?{home:personHome.profile.id,id:personId,month:personMonth}:null
 const prior=resident?{...resident,draw:run.config.agent_draw,...agentAnnual(),side:branch(),result:eventLabel(personRow(personId,personMonth))}:null
 config={...run.config,agent_model:1,...overrides}
 if(!compare)config.start=before.start
 await launch(!compare)
 if(data.serial===serial){config=before;return}
 marketDraft=null
 baselineView=mode
 if(!resident){go(20);return}
 personRun=run;personHome=null;personPrior=prior
 personMonth=resident.month;personId=resident.id
 go(20)
}
function chooseAgentMonth(m){
 personMonth=m;agentsView()
 $('#agentM'+m)?.focus?.({preventScroll:true})
}
function agentIntro(){
 const label=sampleList().find(k=>run.agents.examples[k].person===personId&&run.agents.examples[k].month===personMonth)
 const id=personHome.profile.id
 return `<section class="card peopleChooser">
 <label>Example from current rules<select aria-label="Agent example" onchange="loadSample(this.value)"><option disabled ${label?'':'selected'}>Select an event</option>${optList(sampleList(),label)}</select></label>
 ${fixed?'':`<form onsubmit="event.preventDefault();loadPerson(Number($('#personHid').value))"><label>Household<input type="number" min="1" max="${run.config.households}" required id="personHid" value="${id}" aria-label="Agent household"></label><button aria-label="Open household" title="Open household">${icon('arrow',16)}</button></form>`}
 <label>Person in home #${id}<select aria-label="Resident" onchange="loadPerson(${id},Number(this.value))">${personHome.members.map(p=>`<option value="${p.person}" ${selected(p.person,personId)}>#${p.person} · ${p.focal?'Worker':p.child?'Young learner':'Adult'}</option>`).join('')}</select></label>
 <button class="link" onclick="agentToJournal()">Household journal ${icon('arrow',15)}</button></section>`
}
function personProfile(p,r){
 const goal=personalGoals[p.goal]
 const action=personHome.paths[branch()][personMonth-1]
 const skills=[['Craft',r.craft,p.initial_craft],['Teamwork',r.team,p.initial_team],['Learning ability',p.aptitude,p.aptitude],['Initiative',p.initiative,p.initiative]]
 const link=p.contact&&(!fixed||Object.values(run.examples).includes(Math.floor(p.contact/100)))
 const h=personHome.profile
 return `<section class="card personProfile">
 <div class="profileTop"><span class="personMark">${icon(20,29)}</span><div><div class="eyebrow">${p.focal?'Worker':p.child?'Young learner':'Adult'} · ${h.district}</div>
 <h2>Resident #${p.person}</h2></div></div>
 <div class="personGoal"><b>${p.goal}</b><p>${esc(goal)}</p></div>
 <div class="spread"><b>Skills at month start</b><small>0–100</small></div>
 ${skills.map(([name,v,initial])=>`<div class="personalMeter"><span>${name}${v>initial?` <small>+${v-initial} this year</small>`:''}</span><b>${v}</b><div><i style="width:${v}%"></i></div></div>`).join('')}
 ${previousSkills(p)}<button class="skillTest" onclick="skillExperiment()">${icon('slider',15)} Test different skills</button>
 <div class="agentData"><span>Age group</span><b>${esc(p.age)}</b><span>Peer</span><b>${!p.contact?'None':link?`<button class="link" onclick="loadPerson(${Math.floor(p.contact/100)},${p.contact})">#${p.contact} ↗</button>`:'#'+p.contact}</b>
 ${p.focal?`<span>Experience</span><b>${r.experience} months</b><span>Career level</span><b>${r.level} of ${run.agents.max_level}</b>
 <span>Employer</span><b>${r.job<0?'No job':'#'+(r.job+1)}</b><span>Hourly wage</span><b>${r.job<0?'—':money(r.wage,2)}</b><span>Of which level pay</span><b>${money(r.premium,2)}</b>`:''}</div>
 ${p.focal?'':'<p>Learning and peer contact are active. A single focal adult per participating household competes for local jobs.</p>'}
 ${moneyMode()&&p.focal&&action.startup_odds?`<div class="priorSkills"><strong>${action.startup_id?'Started company #'+action.startup_id:'Business opportunity'}</strong>
 <p>${bankRate(action.startup_odds)} chance · ${bankRate(action.startup_roll)} draw. ${action.startup_id?'Invested '+money(action.startup_cash)+' of household savings.':action.startup_roll<action.startup_odds?'No space in the local market.':'No investment made.'}</p>
 ${action.startup_id?`<button class="link" onclick="showVenture(${action.startup_id},${personMonth})">Open company books →</button>`:''}</div>`:''}
 </section>`
}
function oddsCheck(title,attempt,chance,roll,passed,message,formula){
 const tone=!attempt?'skip':passed?'pass':'miss',label=!attempt?'No attempt':passed?'Passed':'Missed'
 return `<details class="oddsRow ${tone}"><summary><span>${title}<small>${message}</small></span>
 <span class="rollGraphic">${attempt?`<span><i style="width:${chance/100}%"></i><b style="left:${roll/100}%"></b></span><small>${agentPct(chance)} chance · ${agentPct(roll)} roll</small>`:'—'}</span>
 <b class="oddsBadge">${label}</b></summary><p>${formula}${attempt?` The roll ${agentPct(roll)} ${passed?'was below':'did not fall below'} ${agentPct(chance)}.`:''}</p></details>`
}
function modifierLine(start,parts){
 const labels=parts.filter(([,v])=>v).map(([label,v])=>(v>0?'+':'−')+' '+agentPct(Math.abs(v))+' '+label)
 return `Base ${start}% ${labels.join(' ')}. Adjustments use percentage points. ${start?'Final chance is limited to 1–95%.':'This check is switched off.'}`
}
function skillFactors(p,r){
 const experience=20*Math.min(r.experience,36)
 return {
  contact_chance:[['teamwork',40*(r.team-50)],['initiative',20*(p.initiative-50)],['goal',800*(p.goal==='Cooperation')],['financial strain',-200*r.pressure]],
  learning_chance:[['aptitude',45*(p.aptitude-50)],['skill difficulty',25*(50-(r.study_team?r.team:r.craft))],['mastery',600*(p.goal==='Mastery')],['peer help',1000*r.mentor],['financial strain',-300*r.pressure]],
  task_chance:[['craft',60*(r.craft-50)],['teamwork',20*(r.team-50)],['experience',experience],['firm support',500*r.support],['financial strain',-300*r.pressure],['stretch task',-1000*r.stretch]],
  promotion_chance:[['craft',42*(r.craft-50)],['teamwork',18*(r.team-50)],['experience',experience],['prior streak',150*Math.min(r.streak,4)],['stretch task',450*r.stretch],['current level',-450*r.level]]
 }
}
function previewChance(key,parts){
 const base=run.config[key]
 return base?Math.max(100,Math.min(9500,parts.reduce((s,x)=>s+x[1],base*100))):0
}
function skillExperiment(){
 const p=currentPerson(),r=personRow(personId,personMonth)
 const knobs=[['craft','Craft',r.craft],['team','Teamwork',r.team],['aptitude','Learning ability',p.aptitude],['initiative','Initiative',p.initiative]]
 modal('Test different skills',`<p>Resident #${p.person} · ${months[personMonth-1]} 2026. Change one skill to see how the odds move. This preview keeps the recorded task, help, practice topic and rolls fixed. The journal stays unchanged.</p>
 <div class="oddsGrid">${knobs.map(([k,label,value])=>`<label class="oddsControl"><span>${label}</span><input id="try_${k}" aria-label="Test ${label}" type="range" min="0" max="100" value="${value}" oninput="this.nextElementSibling.textContent=this.value;previewSkills()"><b>${value}</b></label>`).join('')}</div>
 <div id="skillPreview" aria-live="polite"></div><p>Each row is a separate check, conditional on getting the opportunity. A dash means no attempt that month. Reviews and promotion slots stay outside this preview.</p>
 <div class="spread space"><button class="link" onclick="skillExperiment()">Restore recorded skills</button><button onclick="$('#modal').close()">Done</button></div>`)
 previewSkills()
}
function previewSkills(){
 const p=currentPerson(),r=personRow(personId,personMonth)
 const val=k=>Number($('#try_'+k).value)
 const factors=skillFactors({...p,initiative:val('initiative'),aptitude:val('aptitude')},{...r,craft:val('craft'),team:val('team')})
 const rows=[['contact','has_peer'],['learning','practice'],...(p.focal?[['task','active'],['promotion','review']]:[])]
 $('#skillPreview').innerHTML=table(['Check','Recorded','New chance','Same roll'],rows.map(([k,gate])=>{
  const key=k+'_chance',a=r[k+'_bp'],b=previewChance(key,factors[key]),roll=r[k+'_roll']
  return `<tr><td>${oddsLabels[key]}</td><td>${agentPct(a)}</td><td><strong>${agentPct(b)}</strong></td><td>${r[gate]?agentPct(roll)+(roll<b?' · Pass':' · Miss'):'—'}</td></tr>`
 }).join(''))
}
function agentChecks(p,r){
 const factors=skillFactors(p,r)
 const c=run.config,skill=r.study_team?'teamwork':'craft',studied=r.study_team?r.team:r.craft
 const lessonDone=studied>=100
 const lead=r.referral_used?' Hired via referral.':r.referral>=0?' Job lead at #'+(r.referral+1)+'.':''
 const contactMessage=!r.has_peer?'No peer in this circle':r.connected?(r.mentor?'Peer helped with learning.':'Connected.')+lead:'No help this month'
 const accessMessage=lessonDone?'Both skills at 100':r.available?'Time available for '+skill:'No time for practice'
 const learnMessage=!r.practice?'No practice':r.learned?`${skill} +${r.gain} next month`:'No skill increase'
 let checks=oddsCheck('Peer contact',r.has_peer,r.contact_bp,r.contact_roll,r.connected,contactMessage,
  modifierLine(c.contact_chance,factors.contact_chance)+' A more skilled peer can help with practice. Adult contact opens up to two extra stores. Workers can hear of a job at their contact’s prior employer.')
 checks+=oddsCheck('Time to practice',!lessonDone,r.access_bp,r.access_roll,r.available,accessMessage,'The monthly opportunity rate applies before the learning check. A resident favors their weaker skill, with a bias toward their goal.')
 if(c.training_years)checks+=oddsCheck('Try a new technique',r.available,r.explore_bp,r.explore_roll,r.practice,!r.available?'No opportunity':r.practice?'Tried a new approach':'Used familiar skills',
  `85% − ${agentPct(25*(r.craft+r.team))} for existing skills − ${agentPct(Math.floor(p.routine*c.habit_strength/2))} for routine. The chance stays between 5% and 95%. Familiar skills still count for work and contact. A successful lesson adds ${studied<60?2:1} point${studied<60?'s':''} next month.`)
 checks+=oddsCheck('Learning',r.practice,r.learning_bp,r.learning_roll,r.learned,learnMessage,
  modifierLine(c.learning_chance,factors.learning_chance))
 if(p.focal){
  const taskMessage=r.job<0?'No job':!r.active?'No hours worked':(r.stretch?'Stretch':'Standard')+' · output '+(r.output_bp>0?'+':'')+(r.output_bp/100)+'%'
  const missing=!r.active?'No active job':!r.completed?'Task missed':!r.tenured?'Fewer than two prior months here':!r.surviving?'Employer closed':r.level>=run.agents.max_level?'At top level':'No review this month'
  checks+=oddsCheck('Work task',r.active,r.task_bp,r.task_roll,r.completed,taskMessage,
   modifierLine(c.task_chance,factors.task_chance)+' This affects the employer’s productive output.')
  checks+=oddsCheck('Employer review',r.eligible,c.review_access*100,r.review_roll,r.review,r.review?`${r.slots} promotion slot${r.slots===1?'':'s'}`:missing,'Each surviving employer gets one shared monthly draw. A completed task, two prior months at the same employer and room to advance are required.')
  checks+=oddsCheck('Promotion check',r.review,r.promotion_bp,r.promotion_roll,r.passed,!r.review?'No review':r.passed?'Qualified for a slot':'Did not qualify',
   modifierLine(c.promotion_chance,factors.promotion_chance))
 }
 return checks
}
function personEvents(p,r){
 const records=personHome.decisions[branch()][personId]
 const slot=r.passed?`Random rank ${r.seat_rank} of ${r.contenders} for ${r.slots} slot${r.slots===1?'':'s'}.`:''
 const msg=r.promoted?`Level ${r.level} → ${r.level+1}. ${slot} Next employed month adds ${run.agents.raise_bp/100}% of the offered rate for this level.`:r.passed?slot+' Other candidates received the available slots.':p.focal?'Success on a task opens a chance to advance. The employer must have a review and a free slot.':'New skills can improve future outcomes and help peers.'
 return `<section class="card agentEvents">
 <div class="spread"><h2>${months[personMonth-1]} 2026 · ${comparing()?'With proposal':'Current rules'}</h2><button class="link" onclick="exportAgent()">CSV ↓</button></div>
 <div class="agentYear">${records.map((v,i)=>`<button id="agentM${i+1}" class="${v.promoted?'earned':v.passed?'waiting':''}" aria-label="${months[i]} · ${eventLabel(v)}" aria-pressed="${personMonth===i+1}" onclick="chooseAgentMonth(${i+1})"><span>${months[i]}</span><b>${v.promoted?'★':v.passed?'○':v.learned?'+':'·'}</b></button>`).join('')}</div>
 <div class="monthLegend"><span>★ Promotion</span><span>○ Qualified, no slot</span><span>+ Skill gain</span></div>
 <div class="personalResult ${r.promoted?'success':''}"><b>${eventLabel(r)}</b><span>${msg}</span></div>
 <p class="oddsLegend">The filled bar shows the chance. The marker shows the random roll. A lower roll passes. Open a row for the calculation.</p>
 ${agentChecks(p,r)}
 </section>`
}
function agentPopulation(){
 const stats=run.agents.paths[branch()],checks=stats.checks
 const checkNames={contact:'Peer contact',practice:'Learning',task:'Work tasks',promotion:'Promotion checks'}
 const paired=comparing(),ref=run.agents.paths[0]
 const number=(n,b)=>fmt(n)+(paired?`<small> ${n===b?'±0':(n>b?'+':'')+fmt(n-b)} vs current</small>`:'')
 return `<section class="card careerStats">
 <div class="spread"><h2>Career outcomes by starting skill</h2>${badge('All of 2026',true)}</div>
 <p>The bars count workers with at least one promotion. Everyone in the opening labor pool counts, including those who never got a review.</p>
 <div class="careerStatsGrid">
 <div class="cohortBars">${stats.bands.map((g,i)=>{
  const rate=g.workers?100*g.advanced/g.workers:0,base=ref.bands[i],first=base.workers?100*base.advanced/base.workers:0
  return `<div><div class="spread"><b>Craft ${g.low}–${g.high}</b><span>${fmt(g.advanced)} of ${fmt(g.workers)} · <b>${g.workers?pct(rate):'—'}</b></span></div>
  <div class="agentTrack"><i style="width:${rate}%"></i>${paired&&base.workers?`<b style="left:${first}%" title="Current rules · ${pct(first)}"></b>`:''}</div></div>`
 }).join('')}<small>${paired?'The vertical mark shows current rules. ':''}Starting craft is one of several factors. These are simulated group outcomes.</small></div>
 <div class="careerTotals">${[['People promoted','advanced'],['Promotions','awards'],['Jobs filled via a new contact lead','referrals']].map(([label,key])=>`<div><span>${label}</span><b>${number(stats[key],ref[key])}</b></div>`).join('')}
 <div><span>Extra pay from career levels</span><b>${money(stats.premium,2)}</b></div>
 <p>${fmt(checks.promotion.successes)} passed checks for ${fmt(stats.awards)} awards. A worker can advance more than once. Extra pay counts actual paid hours at each level.</p></div></div>
 <details><summary>Expected chances and observed results</summary>
 ${table(['Check','Attempts','Passed','Mean chance','Pass rate'],Object.entries(checks).map(([k,v])=>`<tr><td>${checkNames[k]}</td><td>${fmt(v.trials)}</td><td>${fmt(v.successes)}</td><td>${pct(v.expected)}</td><td>${pct(v.observed)}</td></tr>`).join(''))}
 <p>Rates use attempts only. Skipped opportunities and competition for seats are separate. A match between these columns checks the draw mechanism. Real-world outcomes need independent evidence.</p></details>
 </section>`
}
function agentComparison(p){
 if(!comparing())return ''
 return `<section class="card careerCompare"><h2>Same resident under both rules · ${months[personMonth-1]}</h2>
 ${table(['Path','Craft','Task chance','Review chance¹','Result','Pay / hour','Home margin'],['Current rules','With proposal'].map((title,i)=>{
 const r=personRow(personId,personMonth,i)
 return `<tr><td>${title}</td><td>${r.craft}</td><td>${r.active?agentPct(r.task_bp):'—'}</td><td>${r.review?agentPct(r.promotion_bp):'—'}</td><td>${eventLabel(r)}</td><td>${r.job<0?'—':money(r.wage,2)}</td><td>${money(personHome.paths[i][personMonth-1].margin,2)}</td></tr>`
 }).join(''))}
 <p>¹ Chance to pass a promotion check if reviewed. Same person and month use the same roll in both paths. A different job, set of rivals or prior history can change the outcome.</p></section>`
}
function compareDraws(p){
 if(!personPrior||personPrior.side!==branch()||personPrior.id!==personId)return ''
 const old=personPrior,newStats=agentAnnual()
 return `<section class="card drawCompare"><div class="spread"><h2>Resident #${p.person} · before and after the rerun</h2><button class="link" onclick="personPrior=null;agentsView()">Dismiss</button></div>
 ${table(['Same population','Personal draw',months[old.month-1]+' outcome','Skills improved',...(p.focal?['Tasks completed','Promotions','Wages in 2026']:[])],[old,newStats].map((s,i)=>`<tr><td>${i?'Latest':'Previous'}</td><td>${i?run.config.agent_draw:old.draw}</td><td>${i?eventLabel(personRow(personId,old.month)):old.result}</td><td>${s.trained}</td>${p.focal?`<td>${s.tasks}</td><td>${s.awards}</td><td>${money(s.paid,2)}</td>`:''}</tr>`).join(''))}
 </section>`
}
function exportAgent(){
 const rows=personHome.decisions[0][personId],keys=Object.keys(rows[0]),p=currentPerson()
 const settings=[...Object.keys(agentFields),'agent_draw','balanced']
 const header=['path','seed','goal','aptitude','initiative','peer','routine','prior_craft','prior_team','prior_experience',...settings.map(k=>'config_'+k),...keys]
 const result=[header]
 for(const i of comparing()?[0,1]:[0])for(const entry of personHome.decisions[i][personId]){
  result.push([i?'proposal':'baseline',run.config.seed,p.goal,p.aptitude,p.initiative,p.contact,p.routine,p.prior_craft,p.prior_team,p.prior_experience,...settings.map(k=>run.config[k]),...keys.map(k=>entry[k])])
 }
 saveCSV('Colorado-resident-'+personId+'.csv',result)
}
function agentsView(){
 if(personRun!==run){
  personRun=run;personQuery++;personHome=null;personPrior=null;personId=0;personMonth=1
 }
 const title=`<div class="pageTitle peopleTitle"><div class="spread"><h1>Agents</h1><div class="wrap"><button class="link" onclick="go(21)">Scale & precision</button>${comparisonModes()}
 ${run.agents?`<button onclick="agentSettings()">${icon('slider',16)} Chance settings</button>${fixed?'':`<button class="primary" onclick="simulateAgents({agent_draw:(run.config.agent_draw+1)%1000000})">Draw again</button>`}`:''}</div></div>
 <p>Follow one resident through 2026. Abilities affect the odds. Contacts, employers and other candidates shape the opportunities.</p></div>`
 if(!run.agents){
  $('#stage').innerHTML=title+`<section class="card agentOff"><h2>Personal skill checks are off</h2>
  <p>This run uses the reference economy. ${fixed?'Open agents.html or start the local app to explore individual outcomes.':'Enable personal skills on the same population. This replaces the current run and retains its rules.'}</p>
  ${fixed?'':'<button class="primary" onclick="simulateAgents({})">Enable & simulate</button>'}</section>`
  return
 }
 if(!personHome){
  $('#stage').innerHTML=title+'<p class="space" role="status">Reading resident history…</p>'
  if(personPrior)loadPerson(personPrior.home,personPrior.id,personPrior.month)
  else loadSample(sampleList()[0])
  return
 }
 const p=currentPerson(),r=personRow(personId,personMonth)
 $('#stage').innerHTML=title+changesSummary()+`<div class="agentMeta"><b>${fmt(scopeData.all.n)} residents</b><span>Population seed ${run.config.seed}</span><span>Personal draw ${run.config.agent_draw}</span><span>${openingNote(run.config)}</span><span>${fixed?'Saved year':'Draw again keeps people and market shocks fixed'}</span></div>`+
 agentIntro()+compareDraws(p)+`<div class="personGrid">${personProfile(p,r)}${personEvents(p,r)}</div>`+agentComparison(p)+trainingPopulation()+agentPopulation()+
 `<div class="agentMethod"><p>Skills, peer circles and all probabilities are assumptions. Levels carry across jobs, up to ${run.agents.max_level} × ${run.agents.raise_bp/100}% extra pay. One worker per participating household earns modeled wages. Learning and contacts extend to everyone.</p>
 <div class="wrap"><button onclick="go(21)">Scale & precision</button><button onclick="go(19)">Long run</button><button onclick="go(17)">Who benefits?</button><button onclick="go(14)">Models</button></div></div>`
}
function previousSkills(p){
 if(!run.config.training_years)return ''
 const rows=[['Craft',p.prior_craft,p.initial_craft],['Teamwork',p.prior_team,p.initial_team]]
 if(p.focal)rows.push(['Experience (mo)',p.prior_experience,p.initial_experience])
 return `<div class="priorSkills"><div class="spread"><b>Preference for routine</b><strong>${p.routine}/100</strong></div>
 <details><summary>${run.config.training_years} years before January</summary>
 ${table(['Skill','Before','Jan'],rows.map(([t,a,b])=>`<tr><td>${t}</td><td>${a}</td><td>${b}</td></tr>`).join(''))}
 <small>Training runs once before both paths. A higher preference for routine makes trying a new technique less likely.</small></details></div>`
}
function trainingPopulation(){
 const a=run.agents.preparation,s=run.agents.paths[branch()]
 if(!a?.years)return ''
 return `<section class="card trainingSummary"><div class="spread"><h2>Skills before and after January</h2>${badge('All residents · 2026',true)}</div>
 <div class="trainingNumbers">
 <div><small>Mean skill · before → January</small><b>${fmt(a.before)} → ${fmt(a.opening)}</b>${fmt(a.both)} improved both skills in ${a.years} years</div>
 <div><small>Familiar approach</small><b>${s.available?pct(100*(s.available-s.explored)/s.available):'—'}</b>${fmt(s.available-s.explored)} of ${fmt(s.available)} opportunities</div>
 <div><small>Combined gain per resident</small><b>+${s.progress.toFixed(2)} in 2026</b>+${a.steps.toFixed(2)} during preparation</div></div>
 <p>The historical phase develops skills and work experience only. No debt, wages, employers or promotions carry in from those years. Existing skills still count each month. Adjust the training period and routine in Chance settings.</p></section>`
}
