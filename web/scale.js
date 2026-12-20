// Compare complete economies on matched seeds. The accounting journal is left untouched.
const scaleMeasures={
 career:['Workers promoted','Share of the opening labor pool promoted at least once',1.5],
 short:['Residents with a shortfall','Share of residents in a household with any missed cost or purchase',.5],
 learning:['Residents who learned','Share of residents with at least one successful lesson',1],
 budget:['Budget per resident','Annual household margins summed once and divided by residents',200]
}
let scaleRun=null,scaleMeasure='career',scaleLevel=95,scaleLimits={},scaleTarget={},scaleJob=null
const scaleNumber=(value,d=2)=>Number(value).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})
const scaleLimit=()=>scaleLimits[scaleMeasure]??scaleMeasures[scaleMeasure][2]
const scaleSide=()=>comparing()?'effect':'base'
const scaleUnit=(diff=false)=>scaleMeasure==='budget'?'USD':diff?'pp':'%'
function scaleValue(x,diff=false){
 if(x==null)return '—'
 const sign=x<0?'−':diff&&x>0?'+':''
 return sign+(scaleMeasure==='budget'?money(Math.abs(x)*100,2):scaleNumber(Math.abs(x),diff?3:2)+(diff?' pp':'%'))
}
function scaleInterval(x,diff=false){
 return x.low==null?'No variation observed':scaleValue(x.low,diff)+' to '+scaleValue(x.high,diff)
}
function scaleInfo(){
 return data.sampling?.results?.[scaleLevel]||null
}
function scaleFit(row,side=scaleSide()){
 const m=row.outcomes[scaleMeasure],gap=m[side+'_gap']
 if(!gap)return 'Reference'
 if(gap.low===null||m[side].half===null)return 'Unresolved'
 const limit=scaleLimit()
 if(gap.low>limit||gap.high< -limit)return 'Outside'
 if(gap.low>=-limit&&gap.high<=limit&&m[side].half<=limit)return 'Within'
 return 'Unresolved'
}
function scaleTools(){
 const names=Object.fromEntries(Object.keys(scaleMeasures).filter(k=>k in run.sample.base).map(k=>[k,scaleMeasures[k][0]]))
 return `<div class="scaleTools"><label>Outcome<select aria-label="Outcome" onchange="scaleMeasure=this.value;scaleView()">${options(names,scaleMeasure)}</select></label>
 <label>Confidence<select aria-label="Confidence" onchange="scaleLevel=Number(this.value);scaleView()">${options({90:'90% · α 0.10',95:'95% · α 0.05',99:'99% · α 0.01'},scaleLevel)}</select></label>
 <label>Allowed gap · ± ${scaleUnit(true)}<input aria-label="Allowed gap" id="scaleLimit" type="number" step="any" min="0.001" max="${scaleMeasure==='budget'?1000000:100}" value="${scaleLimit()}" required onchange="if(this.reportValidity()){scaleLimits[scaleMeasure]=Number(this.value);scaleView()}"></label>
 </div>`
}
function scaleBand(gap,max){
 const x=v=>50+v/max*50,limit=scaleLimit()
 const span=(a,b)=>`left:${x(a)}%;width:${x(b)-x(a)}%`
 return `<div class="scaleBand" aria-hidden="true"><i style="${span(-limit,limit)}"></i><b></b>${gap?.low!=null?`<em style="${span(gap.low,gap.high)}"></em>`:''}
 <strong style="left:${x(gap?.mean??0)}%"></strong></div>`
}
function scaleQualified(row){
 return scaleFit(row)==='Within'&&scaleFit(row,'base')==='Within'
}
function scaleCheck(info){
 const check=data.validation?.[scaleLevel]
 if(!check||info.draws!==20||info.panels.map(r=>r.homes).join(',')!=='500,2000,5000,10000')return null
 return check
}
function replicationView(info){
 const validation=scaleCheck(info)
 if(!validation)return ''
 const effect=comparing()
 const matches=validation.panels.filter(scaleQualified)
 const first=matches[0]
 const msg=first?`${fmt(first.homes)} homes pass against the larger reference`:'No smaller size confirmed against 15,000 homes'
 return `<section class="card scaleCheck">
 <div class="eyebrow">Independent check · 20 new draws · seeds 142–161</div>
 <h2>${msg}</h2><p>${scaleMeasures[scaleMeasure][0]} · the same tolerance applied to a separate set of economies. ${effect?'Both the level and the policy change must fit.':''}</p>
 ${table(['Homes','Current rules','Gap vs 15,000',...(effect?['Policy effect','Effect gap']:[]),'Fit'],validation.panels.map(r=>{
  const o=r.outcomes[scaleMeasure]
  return `<tr><td>${fmt(r.homes)}</td><td>${scaleValue(o.base.mean)}</td><td>${o.base_gap?scaleInterval(o.base_gap,true):'—'}</td>${effect?`<td>${scaleValue(o.effect.mean,true)}</td><td>${o.effect_gap?scaleInterval(o.effect_gap,true):'—'}</td>`:''}<td>${r.homes===validation.reference?'Reference':scaleQualified(r)?'Within':[scaleFit(r),scaleFit(r,'base')].includes('Outside')?'Outside':'Unresolved'}</td></tr>`
 }).join(''))}
 <p>Separate ${scaleLevel}% simultaneous intervals over ${validation.gaps} size gaps. The 15,000-home reference averages ${fmt(Math.round(validation.panels.at(-1).residents))} residents. This is a simulation check within Colorado.</p></section>`
}
function scaleComparison(info){
 const rows=info.panels,key=scaleMeasure,side=scaleSide(),effect=side==='effect',limit=scaleLimit()
 const gapOf=r=>r.outcomes[key][side+'_gap']
 const bounds=rows.flatMap(r=>[gapOf(r)?.low,gapOf(r)?.high,gapOf(r)?.mean]).filter(Number.isFinite)
 const max=1.1*Math.max(limit,...bounds.map(Math.abs))
 const check=scaleCheck(info)
 const accepted=rows.find(r=>scaleQualified(r)&&(!check||check.panels.some(v=>v.homes===r.homes&&scaleQualified(v))))
 const referenceOK=check?.panels.some(r=>r.homes===info.reference&&scaleQualified(r))
 const result=accepted?`${fmt(accepted.homes)} households meet this tolerance`:rows.length===1?'Only the reference was tested':'No smaller size confirmed'
 const guidance=accepted?`${check?'Smallest match in both studies':'Smallest tested match'} · about ${fmt(Math.round(accepted.residents))} residents. ${pct(100*(1-accepted.homes/info.reference))} fewer homes than the reference.`:referenceOK?'Keep 10,000 homes. The smaller panels did not pass both studies.':check?'See the separate 15,000-home check below.':'Add comparisons, increase the number of draws, or keep the reference size.'
 const label=effect?'Change under the proposal':'Current rules'
 return `<div class="scaleFinding"><div><div class="eyebrow">${label} · ${scaleMeasures[key][0]}</div><h2>${result}</h2><p>${guidance}</p></div>
 ${accepted&&!fixed?`<button onclick="adoptSize(${accepted.homes})">Simulate ${fmt(accepted.homes)} homes</button>`:''}</div>
 <div class="scaleRows">
 <div class="scaleRow scaleCols"><span>Homes · residents</span><span>${effect?'Paired effect':'Estimate'} · ${scaleLevel}% CI</span><span>Gap vs ${fmt(info.reference)} homes</span><span>${effect?'Effect / base':'Fit'}</span></div>
 ${rows.map(r=>{
  const value=r.outcomes[key][side],gap=gapOf(r),fit=scaleFit(r)
  return `<div class="scaleRow"><div><b>${fmt(r.homes)}</b><small>≈ ${fmt(Math.round(r.residents))} residents</small></div>
  <div><b>${scaleValue(value.mean,effect)}</b><small>${scaleInterval(value,effect)}</small></div>
  <div>${scaleBand(gap,max)}<small>${gap?scaleInterval(gap,true):'Reference · zero gap'}</small></div>
  <div class="fitPair"><span class="scaleStatus ${fit.toLowerCase()}">${fit}</span>${effect&&gap?`<small>Base · ${scaleFit(r,'base')}</small>`:''}</div></div>`
 }).join('')}</div>
 <p class="scaleCaption"><i></i>Green band · ±${scaleNumber(limit,limit<.01?3:2)} ${scaleUnit(true)} &nbsp; / &nbsp; Dot · mean gap &nbsp; / &nbsp; Line · simultaneous interval for the gap</p>
 <p class="scaleMicro">A smaller size qualifies when its entire gap interval stays within your tolerance and its estimate has a margin of error no larger than that tolerance. ${effect?'Both the baseline and the policy effect must qualify. Select Baseline to inspect the opening rates. ':''}Results apply to this outcome and scenario only.</p>
 ${effect?significanceTable(info):''}`
}
function pLabel(p){
 return p==null?'—':p<.001?'&lt;0.001':scaleNumber(p,3)
}
function significanceTable(info){
 return `<details open class="scaleTests"><summary>Policy effects and significance · α = ${info.alpha.toFixed(2)}</summary>
 ${table(['Homes','Current rules','With proposal','Change','p','Adjusted p','After correction'],info.panels.map(r=>{
  const a=r.outcomes[scaleMeasure],e=a.effect
  return `<tr><td>${fmt(r.homes)}</td><td>${scaleValue(a.base.mean)}</td><td>${scaleValue(a.proposal.mean)}</td><td>${scaleValue(e.mean,true)}</td><td>${pLabel(e.p)}</td><td>${pLabel(e.adjusted)}</td><td>${e.significant===null?'No spread':e.significant?'Detected':'Inconclusive'}</td></tr>`
 }).join(''))}
 <p>Two-sided paired t tests of zero mean change across ${info.draws} economies. Bonferroni correction covers ${info.tests} outcome and size tests in this comparison. The estimate intervals above are pointwise. A detectable policy effect can coexist with a poor size match.</p></details>`
}
function scaleProjection(info){
 const k=scaleMeasure,workers=k==='career',budget=k==='budget',targetKey=workers?'workers':'residents'
 const target=scaleTarget[targetKey]??(workers?100000:data.evidence.population)
 const result=info.panels.at(-1).outcomes[k][scaleSide()]
 const convert=v=>budget?money(v*target*100):fmt(Math.round(v*target/100))
 const label=workers?'Target workers':'Target residents'
 return `<section class="card scaleProjection">
 <div class="eyebrow">What if the same rates applied elsewhere?</div><h2>Illustrative projection</h2>
 <div class="projectionBody"><label>${label}<input type="number" min="1" max="100000000000" step="1" required aria-label="${label}" value="${target}" onchange="if(this.reportValidity()){scaleTarget['${targetKey}']=Number(this.value);scaleView()}"></label>
 <div><small>${comparing()?'Change in ':''}${scaleMeasures[k][0]}${budget?' · aggregate':''} · ${fmt(info.reference)}-home reference</small><strong>${convert(result.mean)}</strong>
 <small>${result.low===null?'No interval available':`${scaleLevel}% simulation CI · ${convert(result.low)} to ${convert(result.high)}`}</small></div></div>
 <p>${workers?'The default is 100,000 workers in the modeled labor pool.':'The default uses the Colorado household population in the 2024 survey.'} Changing the count multiplies this model’s rate and interval. A city, country or worldwide estimate requires local population groups, markets, networks and validation.</p></section>`
}
function scaleDesign(){
 const sample=run.sample,d=sample.design
 return `<section class="card scaleDesign">
 <div class="spread"><h2>Opening population</h2>${fixed?'':`<button class="link" onclick="go(13)">Edit population</button>`}</div>
 <div class="scaleCounts">${[['Households',fmt(sample.homes)],['Residents',fmt(sample.residents)],['Groups covered',d.covered+' / '+d.strata],['Effective homes¹',fmt(d.effective)]].map(([l,v])=>`<div><small>${l}</small><b>${v}</b></div>`).join('')}</div>
 <p>${run.config.balanced?'Balanced by survey group':'Independent household draws'} · seed ${run.config.seed} · ${run.agents?openingNote(run.config):'Personal skills off'}.</p>
 <details><summary>Weights and limits</summary><p>Each simulated home represents ${fmt(d.low)} to ${fmt(d.high)} homes in the Colorado frame. ${run.config.balanced?'Weights use the true group total in the source divided by its simulated count.':'Every home gets the same weight.'} This page uses weights for annual statistics. Markets, individual journals and the cash ledger keep actual simulated units.</p>
 <p>¹ Effective homes = (sum of weights)² / sum of squared weights. This only describes weight imbalance. The independent units for the intervals are complete simulated economies. The smallest group has ${d.smallest} homes in this run. ${d.singletons} groups have just one home.</p></details></section>`
}
function studyControls(info){
 if(fixed)return info?'':'<p class="note">Start the local app to run new draws, or open scale.html for the saved size comparison.</p>'
 const n=run.config.households
 const sizes=info?info.panels.map(x=>x.homes).slice(0,-1):[Math.floor(n/2)].filter(x=>x>=100)
 return `<details class="scaleForm" ${info?'':'open'}><summary>${info?'Run another comparison':'Estimate uncertainty'}</summary>
 <p>The active simulation uses ${fmt(n)} homes. Enter up to three smaller sizes separated by commas or leave blank for one size. The same seeds and rules apply throughout. Each draw rebuilds a complete economy.</p>
 <form onsubmit="event.preventDefault();runStudy()" class="scaleTools"><label>Smaller panels · homes<input id="trialSizes" aria-label="Smaller panels" value="${sizes.join(', ')}" maxlength="32" ${n<=100?'disabled':''}></label>
 <label>Independent draws<input type="number" aria-label="Independent draws" min="5" max="50" step="1" value="${info?.draws||10}" required id="trialCount"></label>
 <button type="submit" class="primary">Run size test</button></form>
 <p id="trialIssue" role="status"></p><small>5–50 draws. Fewer than 20 is a pilot. Results appear after the full batch. Other runs and saved settings stay intact.</small></details>`
}
function scaleView(){
 if(scaleRun!==run){
  scaleRun=run
  if(!(scaleMeasure in run.sample.base))scaleMeasure='short'
 }
 const info=scaleInfo(),active=run.sample,key=scaleMeasure
 const label=scaleMeasures[key][1]
 const now=comparing()?active.proposal[key]-active.base[key]:active.base[key]
 const noEstimate=`<div class="scaleFinding"><div><div class="eyebrow">One economy · ${comparing()?'policy change':'current rules'}</div><h2>${scaleValue(now,comparing())}</h2><p>Repeat the simulation to estimate a confidence interval. A single run has no between-run variance estimate.</p></div></div>`
 $('#stage').innerHTML=`<div class="scalePage"><div class="pageTitle">
 <div class="spread"><h1>Scale & precision</h1><div class="wrap">${comparisonModes()}${fixed?'':'<button onclick="go(13)">Population settings</button>'}${info?'<button onclick="exportStudy()">CSV ↓</button>':''}</div></div>
 <p>Colorado · Full year 2026 · ${info?`${info.draws} independent ${info.draws<20?'pilot ':''}draws per size · seeds ${run.config.seed}–${run.config.seed+info.draws-1}`:'One synthetic population'} · ${run.config.balanced?'64 balanced groups':'Independent household sampling'}</p></div>
 ${changesSummary()}
 <section class="card scalePanel">
 <div class="spread"><h2>How small can the model be?</h2>${canTrySharing()?'<button class="link" onclick="tryScalePolicy()">Test a policy effect →</button>':''}</div>
 ${scaleTools()}<p class="scaleCaption">${label}. ${comparing()?'Proposal minus current rules.':'Current rules across all twelve months.'}</p>
 ${info?scaleComparison(info):noEstimate}
 ${studyControls(info)}
 </section>
 ${info?replicationView(info):''}
 <div class="scaleBottom">${scaleDesign()}${info?scaleProjection(info):''}</div>
 <section class="card scaleMethod"><details><summary>What does this confidence interval cover?</summary>
 <p>Each observation represents a new population, firms, contacts and events. Workers compete for the same openings. A t interval uses variation across whole runs. Policy estimates use paired differences on matching seeds. The shaded band uses your chosen tolerance, in percentage points or dollars per resident.</p>
 <p>Size gaps compare each candidate to the largest simulated panel on matching seeds. Their intervals use a Bonferroni correction across ${info?.gaps||'all'} planned gap comparisons. Zero observed spread is shown without a test. Repeatedly adjusting thresholds or re-running a study turns it into exploration.</p>
 <p>These intervals measure simulation noise. They exclude errors in the survey, model rules and transfer to another region. The reference itself is a simulation. Small markets can change competition and firm size. No sample size alone guarantees a representative world.</p></details>
 <div class="wrap"><button class="link" onclick="go(20)">Agents →</button><button class="link" onclick="go(11)">Survey evidence →</button></div></section></div>`
}
async function tryScalePolicy(){
 if(!canTrySharing()||busy)return
 const old={config,draft},serial=data.serial
 config={...run.config,start:4}
 draft={...data.base,...data.presets['Workers and tenants']}
 await launch(false)
 if(data.serial===serial){config=old.config;draft=old.draft;rail();return}
 go(21)
}
async function adoptSize(homes){
 if(fixed||busy)return
 if(hasLaw()&&!rolePreview())return toast('Your draft has changed. Run or restore its terms before changing size.')
 const old=config,serial=data.serial,mode=baselineView
 config={...run.config,households:homes}
 if(!hasLaw())config.start=old.start
 await launch(!hasLaw())
 if(data.serial===serial){config=old;return}
 baselineView=mode;go(21)
}
async function runStudy(){
 if(fixed||busy||scaleJob)return
 const value=$('#trialSizes').value.trim(),repeats=Number($('#trialCount').value)
 const sizes=value?value.split(',').map(x=>Number(x.trim())):[]
 if(sizes.length>3||new Set(sizes).size!==sizes.length||sizes.some(s=>!Number.isInteger(s)||s<100||s>=run.config.households)){
  $('#trialIssue').textContent='Use up to three distinct whole numbers between 100 and '+fmt(run.config.households-1)+'.'
  return
 }
 const plan={sizes,repeats,run:data.serial,step:false},dialog=$('#progressDialog')
 const job=scaleJob={stop:false}
 busy=true
 dialog.innerHTML=`<h2>Testing population size</h2><div class="queueTrack"><div id="scaleFill"></div></div>
 <p id="studyStatus" role="status">Finding matching runs…</p><button id="stopStudy" onclick="scaleJob.stop=true;this.disabled=true;this.textContent='Finishing current draw…'">Stop after this draw</button>`
 dialog.oncancel=e=>{e.preventDefault();job.stop=true}
 dialog.showModal()
 try{
  while(!job.stop){
   const next=await request('precision',plan)
   if(plan.run!==data.serial||job.stop)break
   $('#scaleFill').style.width=100*next.done/next.total+'%'
   $('#studyStatus').textContent=next.done+' of '+next.total+' economy runs complete'
   if(next.results){data.sampling=next;scaleView();toast('Size comparison complete');return}
   plan.step=true
  }
  toast('Stopped. Completed draws are cached for this run.')
 }catch(err){toast(err.message)}
 finally{dialog.oncancel=null;dialog.close();scaleJob=null;busy=false;rail()}
}
function exportStudy(){
 const info=scaleInfo()
 if(!info)return
 const rows=[['reference_homes','homes','mean_residents','seeds','starting_seed','confidence','metric','series','mean','sd','se','low','high','p','adjusted_p','family_size','unit','training_years','habit_strength','balanced']]
 for(const part of [info,scaleCheck(info)].filter(Boolean))for(const r of part.panels)for(const [k,streams] of Object.entries(r.outcomes))for(const [kind,v] of Object.entries(streams)){
  const group=kind.endsWith('_gap')?part.gaps:kind==='effect'?part.tests:1
  rows.push([part.reference,r.homes,r.residents,part.draws,part===info?run.config.seed:142,part.confidence,k,kind,v.mean,v.sd,v.se,v.low??'',v.high??'',v.p??'',v.adjusted??'',group,k==='budget'?'USD/person':kind.includes('gap')||kind==='effect'?'pp':'percent',run.config.training_years,run.config.habit_strength,run.config.balanced])
 }
 saveCSV('Colorado-scale-2026.csv',rows)
}
