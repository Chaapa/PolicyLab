// A cohort is a filter over the fixed population. No personal records are sent to a model.
const groupNotes={
 income:['Starting household income','The starting annual income of the whole household, including earnings outside the job market. Everyone in the home starts in the same band. A raise during the run will not move them to another band.','Starting income helps determine wages, cash and what a home can afford.'],
 age:['Age of each resident','Age bands are sampled by household cell and role from 2024 American Community Survey records. Children and older adults are counted separately for age-based benefits.','Age determines transfer eligibility. Job applications use the assigned participating adult.'],
 sex:['Sex in the ACS survey','The 2024 survey used two response categories. The separate Gender analysis draws on a different survey of Colorado adults.','This field is used for comparisons. It adds no hiring priority, tax rate or rent penalty.'],
 race:['Race in the ACS survey','The model groups the categories reported to the Census Bureau. It samples race and Hispanic or Latino origin together to retain their observed association. Neither field describes skin tone.','Used for comparisons only. Differences can reflect the composition of groups and sampling noise.'],
 origin:['Hispanic or Latino origin','The 2024 U.S. Census survey asked this separately from race. It concerns a person’s reported origin. The labels do not identify Spain, the Caribbean, birthplace, nationality or a region on the map. A person of any race can belong to either category.','Used for descriptive comparisons only. Origin never changes eligibility, priority or the price an agent faces.'],
 education:['Educational attainment','Survey levels refer to completed education. Children under 18 have their own category. Adult education is drawn by age and household role.','Educational labels describe the sample. Employers rank modeled skills independently of this label.'],
 disability:['Disability in the survey','The ACS indicator records whether someone reports a qualifying difficulty, for example with hearing, vision, walking or independent living. It is an aggregate measure with no individual diagnosis.','Used for comparisons only. No disability penalty or specialized payment is assigned by the engine.'],
 tenure:['Housing tenure','This describes how a household occupies its starting home. A renter pays rent, an owner may have a mortgage, and some residents occupy their home rent free. A household renting a home is distinct from the rental owner who operates units.','Renters face renewals, screening and deposits. The model treats owner costs as outside payments.'],
 labor:['Starting work profile','Households have at most one participant in the local job market. Lower and higher wage profiles split at $21 of modeled hourly skill value. Other income comes from outside the hiring market.','Profiles affect the shortlist of employers and the modeled wage. A profile is fixed even if the worker loses a job.'],
 family:['Children at home','All residents of a home with at least one child belong to the same category, including adults. Use Age to study children themselves.','Household size affects expenses. Child allowances follow eligible children.'],
 liquidity:['Opening household savings','Starting cash divided by a month of starting gross household income. Refundable deposits are separate. The model samples reserve levels.','More initial cash can help cover expenses and posted deposits.'],
 district:['Simulated market district','North, Central and South are randomly assigned local markets in this model. They do not represent counties or real Colorado administrative districts.','The district determines which local employers, rental operators and shops an agent can reach.']
}
function dimensionGuide(k){
 const [title,desc,reason]=groupNotes[k],person=['age','race','sex','origin','education','disability'].includes(k)
 return `<details class="dimensionGuide" ${['origin','disability','tenure'].includes(k)?'open':''}>
 <summary>${title} · ${person?'Individual category':'Shared household category'} · What does it mean?</summary>
 <p>${desc}</p><p><b>How it affects the model</b> · ${reason}</p>
 <div class="wrap"><button class="link" onclick="explain('sample')">How people are generated</button>
 ${person?`<button class="link" onclick="openEvidence('${k}')">Survey evidence ↗</button>`:''}
 ${k==='origin'?'<a target="_blank" rel="noopener" href="https://www2.census.gov/programs-surveys/acs/methodology/questionnaires/2024/quest24GQ.pdf#page=2">2024 question wording ↗</a>':''}</div></details>`
}
let cohortCache=null,cohortAxis='age',cohortFilters={},cohortName='',cohortSerial=0,cohortBusy='',cohortError=''
const cohortActive=()=>Object.keys(cohortFilters).length>0
const cohortLabel=()=>Object.entries(cohortFilters).map(([k,values])=>cuts[k]+' · '+values.join(' or ')).join('  /  ')
const cohortKey=()=>JSON.stringify([data.serial,scopeData.lo,scopeData.hi,cohortFilters])
const currentCohort=()=>cohortCache?.key===cohortKey()?cohortCache.result:null
function cohortLaunch(){
 return fixed?'':`<div class="groupLaunch"><div class="groupTitle"><i>${icon(6,22)}</i><div><b>${cohortActive()?'Selected group · '+esc(cohortName||'Custom group'):'Build a group'}</b>
 <p>${cohortActive()?esc(cohortLabel()):'Combine age, income, housing and other characteristics. Compare with everyone else in Colorado.'}</p></div></div>
 <button class="primary" onclick="go(16)">${cohortActive()?'View group →':'Create group +'}</button></div>`
}
function getGroups(){
 try{const x=JSON.parse(localStorage.getItem('policylab:groups:US-CO')||'[]')
 return Array.isArray(x)?x.filter(g=>g&&typeof g.name==='string'&&g.filters&&Object.keys(g.filters).every(k=>Object.hasOwn(cuts,k)&&Array.isArray(g.filters[k])&&g.filters[k].every(t=>typeof t==='string'))).slice(0,20):[]}catch{return []}
}
function saveGroup(){
 const title=cohortName.trim()||cohortLabel().slice(0,55)
 if(!cohortActive()||!currentCohort()?.focus)return toast('Select a group with at least one resident.')
 const rest=getGroups().filter(g=>g.name!==title)
 if(rest.length>=20)return toast('Remove a saved group before adding another.')
 try{localStorage.setItem('policylab:groups:US-CO',JSON.stringify([{name:title,filters:cohortFilters},...rest]));cohortName=title;cohortView();toast('Group filters saved in this browser.')}catch{toast('Storage unavailable. You can still use the group for this run.')}
}
function removeGroup(i){
 const list=getGroups();list.splice(i,1)
 try{localStorage.setItem('policylab:groups:US-CO',JSON.stringify(list));cohortView()}catch{toast('Browser storage unavailable.')}
}
function recallGroup(i){
 const g=getGroups()[i]
 if(g){cohortFilters=g.filters;cohortName=g.name;cohortAxis=Object.keys(g.filters)[0];cohortChanged()}
}
function cohortChanged(){
 cohortCache=null;cohortBusy='';cohortError='';cohortSerial++;cohortView()
}
function cohortToggle(idx){
 const v=scopeData.groups[cohortAxis][idx].label
 const set=new Set(cohortFilters[cohortAxis]||[])
 if(set.has(v))set.delete(v);else set.add(v)
 if(set.size)cohortFilters[cohortAxis]=[...set];else delete cohortFilters[cohortAxis]
 cohortChanged()
}
function resetCohort(){cohortFilters={};cohortName='';cohortChanged()}
function demoCohort(){
 cohortFilters={age:['25–34'],tenure:['Renter'],family:['With children']};cohortAxis='tenure';cohortName='Young renters with children';cohortChanged()
}
async function loadCohort(){
 if(fixed||!cohortActive())return
 const stamp=cohortKey()
 if(cohortBusy===stamp||currentCohort())return
 const serial=++cohortSerial;cohortBusy=stamp;cohortError=''
 try{
 const result=await request('cohort',{run:data.serial,lo:scopeData.lo,hi:scopeData.hi,filters:cohortFilters})
 if(serial!==cohortSerial||cohortKey()!==stamp)return
 cohortCache={key:stamp,result}
 }catch(e){if(serial===cohortSerial)cohortError=e.message}
 finally{
 if(serial===cohortSerial){
 cohortBusy=''
 if(page===16&&$('#cohortResult'))$('#cohortResult').innerHTML=cohortResult()
 if(page===15&&$('#cohortInReport'))$('#cohortInReport').innerHTML=cohortResult(true)
 }
 }
}
function cohortCards(result){
 const a=result.focus
 return `<div class="cohortTotal"><div><small>Residents</small><strong>${fmt(a.n)}</strong></div><div><small>Of population</small><strong>${pct(a.n*100/result.n)}</strong></div><div><small>Households represented</small><strong>${fmt(a.homes)}</strong></div>
 <div><small>Job participants</small><strong>${fmt(a.workers)}</strong></div></div>`
}
function cohortFigures(result){
 const items=[result.focus,result.other,scopeData.all],compare=comparing()
 const columns=items.map((item,i)=>item?['Selected','Everyone else','Overall'][i]+' · '+fmt(item.n):'No others')
 const line=(name,read,how)=>`<tr><td>${name}</td>${items.map(r=>`<td>${r?how(read(r)):'—'}</td>`).join('')}</tr>`
 const side=currentSide(),asCash=x=>x==null?'—':money(x,2),asDiff=x=>x==null?'—':formatIndex('income',x,true)
 const read=(r,k)=>r.stats[k]?.['mean'+side]
 return table(['Period totals per person',...columns],[
 line('Money left · current',r=>r.stats.margin.meanA,asCash),
 ...(compare?[line('Money left · policy',r=>read(r,'margin'),asCash),
 line('Mean change',r=>r.stats.margin.meanB-r.stats.margin.meanA,asDiff),
 line('Median change',r=>r.stats.margin.medianChange,asDiff),
 line('Gained',r=>100*r.stats.margin.won/r.n,pct),
 line('Mean gain among gainers',r=>r.stats.margin.won?r.stats.margin.gains/r.stats.margin.won:null,asDiff),
 line('Lost',r=>100*r.stats.margin.lost/r.n,pct),
 line('Mean loss among losers',r=>r.stats.margin.lost?-r.stats.margin.losses/r.stats.margin.lost:null,asDiff)]:[]),
 line('Take-home income',r=>read(r,'disposable'),asCash),
 line('Direct payments',r=>read(r,'benefits'),asCash),
 line('Housing costs',r=>read(r,'housing'),asCash),
 line('Pay per participating worker',r=>read(r,'wages'),asCash),
 line('Worker-months employed',r=>r['jobs'+side],pct),
 line('Any shortfall',r=>100*r['short'+side]/r.n,pct)
 ].join(''))
}
function cohortSummary(group){
 if(!comparing())return ''
 const s=group.stats.margin,total=s.gains-s.losses
 const lead=s.won>group.n/2&&total<0?'Most residents in this group gain, but the losses are larger in total.':s.lost>group.n/2&&total>0?'Most residents in this group lose, but the gains are larger in total.':''
 const gains=s.won?fmt(s.won)+' gain an average of '+money(s.gains/s.won,2):'No residents gain'
 const losses=s.lost?fmt(s.lost)+' lose an average of '+money(s.losses/s.lost,2):'No residents lose'
 return `<div class="groupSummary">${lead?'<b>'+lead+'</b> ':''}${gains}. ${losses}. ${fmt(group.n-s.won-s.lost)} see no change. Mean change per resident · <b>${formatIndex('net',total/group.n,true)}</b>. Median change · <b>${formatIndex('net',s.medianChange,true)}</b>.</div>`
}
function cohortChart(focus,print=false){
 const trend=side=>focus.timeline[side].slice(scopeData.lo-1,scopeData.hi).map((r,i)=>{
 const p=run.indicators[side][scopeData.lo-1+i].prices
 return p?r.income*100/p:null
 })
 const a=trend(0),b=trend(branch())
 return `<h3>Purchasing power in this group</h3><div class="reading"><span>Per person in January basket prices</span><span class="${comparing()?'lineA':'lineB'}">Current · ${formatIndex('real',a.at(-1))}</span>${comparing()?`<span class="lineB">Policy · ${formatIndex('real',b.at(-1))}</span>`:''}</div>
 ${reportGraph('real',a,b,scopeData.lo,a.length-1,comparing(),true)}<p>Last month shown above. The deflator is the same simulated basket price index used for the entire state. The group’s actual purchase mix may differ.</p>`
}
function cohortResult(print=false){
 const result=currentCohort()
 if(cohortError)return `<p class="note warn">${esc(cohortError)}</p>`
 if(!cohortActive())return '<p>Choose categories above. The same filters will apply to both economic paths.</p>'
 if(!result)return '<p role="status">Counting residents…</p>'
 if(!result.focus)return '<p class="note warn">No residents match all filters. Remove a condition or add another category in the same dimension.</p>'
 return `<h2${print?'':' id="cohortTitle"'}>${esc(cohortName||'Custom group')}</h2><p>${esc(cohortLabel())} · ${windowName()}</p>
 ${cohortCards(result)}${cohortSummary(result.focus)}
 ${result.focus.n<30?'<div class="note warn">Fewer than 30 residents. Small groups can vary sharply across seeds.</div>':''}
 ${cohortFigures(result)}<p>Everyone else excludes the selected people. Overall includes all residents. Payments follow recipients. Budgets are shared within households. A dash means there are no eligible observations. All nonzero changes count here.</p>
 ${cohortChart(result.focus,print)}
 ${print?'':'<div class="wrap space"><button onclick="groupCSV()">Export group CSV ↓</button><button onclick="go(15)">View in report →</button></div>'}`
}
function cohortForPrint(){
 if(!cohortActive())return ''
 return `<section class="card cohortPaper">${currentCohort()?.focus?'':'<h2>Selected group</h2><p>'+esc(cohortLabel())+'</p>'}${cohortResult(true)}</section>`
}
function groupCSV(){
 const r=currentCohort()
 if(!r?.focus)return
 const rows=[['period','filter','group','residents','worker_count','metric','eligible','baseline_mean_USD','policy_mean_USD','change_USD','median_change_USD','increased','decreased','mean_increase_USD','mean_decrease_USD']]
 for(const g of [r.focus,r.other,scopeData.all].filter(Boolean)){
 for(const [k,s] of Object.entries(g.stats)){
 rows.push([windowName(),cohortLabel(),g.label,g.n,g.workers,metricLabel[k],s?.n||0,s?s.meanA/100:'',s&&comparing()?s.meanB/100:'',s&&comparing()?(s.meanB-s.meanA)/100:'',
 s&&comparing()?s.medianChange/100:'',s&&comparing()?s.won:'',s&&comparing()?s.lost:'',
 s?.won&&comparing()?s.gains/s.won/100:'',s?.lost&&comparing()?-s.losses/s.lost/100:''])
 }}
 saveCSV(fileTag()+'-group.csv',rows)
}
function cohortView(){
 const active=cohortFilters[cohortAxis]||[],saved=getGroups()
 $('#stage').innerHTML=contextTop('Build a group','Combine categories to follow the same residents in every selected month. The filters only change who is counted.',false)+
 `<div class="spread briefLinks"><button class="link" onclick="go(6)">← All groups</button><button class="link" onclick="demoCohort()">Try renters aged 25–34 with children</button></div>
 <section class="card groupBuilder"><div class="spread"><h2>Select characteristics</h2><button class="link" onclick="resetCohort()">Clear all</button></div>
 <p>Several choices in a row mean <b>any</b> of them. A person must meet <b>every</b> chosen characteristic. Age applies to the person. Housing applies to everyone in the home.</p>
 <div class="axisList">${Object.keys(cuts).map(k=>`<button class="${cohortAxis===k?'isOn':''}" onclick="cohortAxis='${k}';cohortView()">${cuts[k]} ${cohortFilters[k]?`<i>${cohortFilters[k].length}</i>`:''}</button>`).join('')}</div>
 <div class="axisPick"><h3>${cuts[cohortAxis]}</h3><div class="wrap">${scopeData.groups[cohortAxis].map((r,i)=>`<button aria-pressed="${active.includes(r.label)}" onclick="cohortToggle(${i})">${active.includes(r.label)?'✓ ':''}${esc(r.label)} <small>${fmt(r.n)}</small></button>`).join('')}</div>
 <small>Counts for each option refer to the full population.</small></div>
 ${dimensionGuide(cohortAxis)}
 <div class="wrap activeFilters">${Object.keys(cohortFilters).map(k=>`<button onclick="delete cohortFilters['${k}'];cohortChanged()">${cuts[k]} · ${esc(cohortFilters[k].join(' or '))} ×</button>`).join('')}</div>
 <div class="wrap"><input type="text" maxlength="60" aria-label="Group name" placeholder="Group name (optional)" value="${esc(cohortName)}" oninput="cohortName=this.value;if($('#cohortTitle'))$('#cohortTitle').textContent=this.value||'Custom group'"><button onclick="saveGroup()">Save filters</button></div>
 ${saved.length?`<div class="savedFilters">${saved.map((g,i)=>`<div><button class="link" onclick="recallGroup(${i})">${esc(g.name)}</button><button class="compact" aria-label="Remove saved group ${i+1}" onclick="removeGroup(${i})">×</button></div>`).join('')}</div>`:''}</section>
 <section class="card" id="cohortResult">${cohortResult()}</section>${footer()}`
 if(cohortActive()&&!currentCohort())loadCohort()
}
