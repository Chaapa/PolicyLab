"use strict"
const $=s=>document.querySelector(s), money=(v,d=0)=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:d,minimumFractionDigits:d}).format(v/100)
const fmt=n=>Number(n).toLocaleString('en-US',{maximumFractionDigits:1}), pct=n=>n==null?'—':fmt(n)+'%'
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
const months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')

const groups={income:'Income',tenure:'Housing',labor:'Work',family:'Children',liquidity:'Savings',district:'District'}
const outcomes={margin:'Budget margin',disposable:'Take-home income',equity:'Closing net funds',employed:'Months employed',missed:'Shortfall months',temp:'Temporary stays',debt:'Closing debt'}
const leaseReasons=['Continuing lease or owner','Lease secured','No vacancy found','Income screen','Deposit too high','Lost the lottery']
const fixed=initialData!==null
let data,run,config,draft,preset='No change',page=0,field='income',metric='margin',material=false
let view='changes',busy=false,month=12,timer=null,chosen=0,caseData=null,caseMonth=4,caseSerial=0,query='',book='',showAll=false
let menu=null,weights=[1,1,1,1,1,1],series='jobs'
const selected=(a,b)=>a===b?'selected':''
const options=(o,v)=>Object.entries(o).map(([k,t])=>`<option value="${esc(k)}" ${selected(k,String(v))}>${esc(t)}</option>`).join('')
const optList=(values,v)=>options(Object.fromEntries(values.map(t=>[t,t])),v)
const small=(txt)=>`<div class="small">${txt}</div>`
const badge=(txt,muted=false)=>`<span class="tag ${muted?'gray':''}">${txt}</span>`
function delta(value,isMoney=false,good=1){
 const s=value>0?'up':value<0?'down':'dim',color=good===1?s:value===0?'dim':s==='up'?'down':'up'
 const sign=value>0?'+':value<0?'−':''
 return `<b class="${color}">${sign}${isMoney?money(Math.abs(value), Math.abs(value)<10000?2:0):fmt(Math.abs(value))}</b>`
}
const kpi=(title,big,foot)=>`<div class="card kpi"><span>${title}</span><b>${big}</b><small>${foot}</small></div>`
function table(cols,body){
 return `<div class="scroll"><table><thead><tr>${cols.map(c=>'<th>'+c+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table></div>`
}
function bar(g,big=false){
 const n=g.won+g.lost+g.tied
 return `<div class="bar ${big?'thick':''}" role="img" aria-label="${g.won} gain, ${g.tied} unchanged, ${g.lost} lose">${[['gain','won'],['same','tied'],['loss','lost']].map(([cls,key])=>`<i class="${cls}" style="width:${g[key]*100/n}%" title="${fmt(g[key])} · ${pct(g[key]*100/n)}"></i>`).join('')}</div>`
}
function pills(o,v,change){
 return `<div class="tabs">${Object.entries(o).map(([k,t])=>`<button class="${v===k?'current':''}" onclick="${change}('${k}')">${t}</button>`).join('')}</div>`
}
let toastId
function toast(t){
 $('#toast').textContent=t;$('#toast').hidden=false;clearTimeout(toastId)
 toastId=setTimeout(()=>$('#toast').hidden=true,5700)
}
async function request(path,payload){
 const res=await fetch('/api/'+path,payload?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{})
 const result=await res.json()
 if(!res.ok)throw Error(result.error||'Unable to complete the simulation.')
 return result
}
function scale(k){return ['bp','cents/hour'].includes(data.rules[k].unit)?100:1}
function valueLabel(k,v){
 const unit=data.rules[k].unit
 if(k==='rent_growth'&&v===10000)return 'No cap modeled'
 if(unit==='bp')return String(v/100)+'%'
 if(k==='wage')return money(v,2)+'/h'
 if(unit==='switch')return v?'Allowed':'Waived'
 if(unit.startsWith('USD'))return '$'+v
 return v+(unit.startsWith('%')?'%':k==='sick'?' h':' mo')
}
function changes(policy){
 return Object.fromEntries(Object.entries(policy).filter(([k,v])=>data.base[k]!==v))
}
function packageName(policy){
 if((policy===draft&&customCode)||(policy===run?.policy&&run?.program))return 'Custom bill'
 return Object.keys(data.presets).find(title=>Object.keys(data.base).every(k=>(data.presets[title][k]??data.base[k])===policy[k]))||'Custom bill'
}
async function loadBill(file){
 if(!file||busy)return
 try{
 if(file.size>48000)throw Error('Use a proposal under 48 KB.')
 const payload=JSON.parse(await file.text())
 if(!payload||Array.isArray(payload)||typeof payload!=='object')throw Error('Expected a JSON object.')
 const value=await request('prepare',Object.hasOwn(payload,'changes')?payload:{changes:payload,start:config.start})
 if(!value.ready)throw Error('The bill has no applicable changes.')
 stageProposal(value);designMode=customCode||value.text?'text':'sliders';go(8)
 toast('Bill loaded. Review the draft and run the simulation.')
 }catch(e){toast(e.message)}
}
function saveBill(){
 if(pendingText)return toast('Check the latest text first.')
 const url=URL.createObjectURL(new Blob([JSON.stringify(lawPayload(),null,2)],{type:'application/json'}))
 const a=document.createElement('a');a.href=url;a.download='colorado-bill.json';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),2000)
}
function selectPackage(title){
 if(busy||fixed)return
 clearWriting();draft={...data.base,...data.presets[title]}
 preset=title;focusRule=Object.keys(changes(draft))[0]||'wage';designMode='sliders';go(8)
}
async function launch(asBase=false){
 if(fixed||busy)return
 stop();busy=true
 const payload={region:data.region,config:{...config},changes:asBase?{}:changes(draft),program:asBase?'':customCode}
 if(asBase)payload.config.start=1
 const finishProgress=startProgress(asBase||(!payload.program&&!Object.keys(payload.changes).length))
 ++querySerial
 try{
 const next=await request('run',payload)
 if(asBase||!rolePreview()){coalition.strength=0;coalition.weights={}}
 cohortCache=null;calendarOpen=false;reportPoint=0
 data={...data,...next,uncertainty:next.uncertainty||null};run=next.result
 scopeData=next.window;baselineView=asBase||!hasLaw();chooser='income';indicator='margin';intervalType='total';materialOnly=false
 chosen=0;caseData=null;caseSerial++;month=12;calendarAnchor=0;rangeMode=false;decisionRecord=null
 if(!asBase){draft={...run.policy};config={...run.config};customCode=run.program||''}
 preset=packageName(draft)
 go(5)
 toast('Run complete · '+next.elapsed+' s · ledger error '+money(run.max_error,2))
 }catch(err){toast(err.message)}
 finally{finishProgress();busy=false;rail()}
}
function head(title,sub){
 return `<div class="head"><div class="eyebrow">Colorado &nbsp; / &nbsp; 2026 &nbsp; · &nbsp; Model estimates</div><h1>${title}</h1><p>${sub}</p></div>`
}
function go(next){
 stop();if(page!==next){rangeMode=false;calendarAnchor=0;calendarOpen=false;reportPoint=0}page=next
 scrollTo(0,0);draw()
}
function draw(){
 renderNavigation();rail()
 if(page===0)impact()
 if(page===1)historyView()
 if(page===2)contest()
 if(page===3)library()
 if(page===4)journal()
 if(page===5)overview()
 if(page===6)groupView()
 if(page===7)institutions()
 if(page===8)designer()
 if(page===9)wealthView()
 if(page===10)assistantView()
 if(page===11)populationView()
 if(page===12)markets()
 if(page===13)settingsView()
 if(page===14)modelsPage()
 if(page===15)indicatorView()
 if(page===16)cohortView()
 if(page===17)benefitView()
 if(page===18)historyCheck()
 if(page===19)pathView()
 if(page===20)agentsView()
 if(page===21)scaleView()
 if(page===22)industryView()
 if(page===23)socView()
}
function segmentChart(){
 const measures={jobs:'Jobs filled',short:'Households short',homeless_temp:'Temporary housing',closed:'Firms closed',rent_late:'Rent overdue',openings:'Job slots'}
 return `<div class="spread"><h3>${measures[series]}</h3><select class="compact" aria-label="Monthly measure" onchange="series=this.value;draw()">${options(measures,series)}</select></div>
 <div class="legend spacer"><span><i class="dash"></i>Baseline</span><span><i class="gain"></i>With bill</span></div>${lineChart(series,page===12?month:12)}`
}
function lineChart(key,cursor){
 const ys=run.timelines.map(t=>t.map(r=>r[key])), all=ys.flat()
 const low=Math.min(...all), high=Math.max(...all)
 const step=Math.max(1,Math.ceil((high-low)/4)),y0=Math.max(0,Math.floor(low-step*.35)),top=y0+step*5
 const X=i=>54+i*32.5,Y=v=>145-((v-y0)/(top-y0))*125
 let html=`<svg class="plot" viewBox="0 0 430 177" role="img" aria-label="Baseline and bill by month">`
 for(let j=0;j<=5;j++){
 const val=y0+j*step, y=Y(val)
 html+=`<path d="M50 ${y}H420" stroke="#e0e7e9"/><text x="44" y="${y+4}" text-anchor="end">${fmt(val)}</text>`
 }
 const split=X(run.config.start-1)
 html+=`<path d="M${split} 16V145" stroke="#cd663d" stroke-dasharray="3,3"/><text x="${Math.min(354,split+3)}" y="12" style="fill:#b2482b">Bill starts</text>`
 for(const [j,values] of ys.entries()){
 const color=j?'#07836d':'#637a92'
 html+=`<polyline stroke="${color}" fill="none" stroke-linejoin="round" stroke-width="2.7" ${j?'':'stroke-dasharray="5 4"'} points="${values.slice(0,cursor).map((v,i)=>X(i)+','+Y(v)).join(' ')}"/>`
 html+=`<circle cx="${X(cursor-1)}" cy="${Y(values[cursor-1])}" r="3.5" fill="${color}"/>`
 }
 for(let i=0;i<12;i++){
 if(i%2===0||i===11)html+=`<text text-anchor="middle" x="${X(i)}" y="166">${months[i]}</text>`
 html+=`<rect x="${X(i)-13}" y="15" width="27" height="135" fill="transparent"><title>${months[i]} · ${fmt(ys[0][i])} → ${fmt(ys[1][i])}</title></rect>`
 }
 return html+'</svg>'
}
function setGroup(k){field=k;impact()}
function setView(k){view=k;impact()}
function nfmt(v,mon){return mon?money(v,2):fmt(v)}
function accessChanges(rows){
 const show=(a,b)=>a==null||b==null?'—':delta(b-a)
 const details=table(['Group','Job access · base → bill','Δ pp','First choice Δ pp','Lease success · base → bill','Δ pp','Shortfall · base → bill','Δ pp'],rows.map(r=>{
 const a=r.base,b=r.law
 return `<tr><td>${r.group}</td><td>${pct(a.accepted_pct)} → ${pct(b.accepted_pct)}</td><td>${show(a.accepted_pct,b.accepted_pct)}</td><td>${show(a.first_pct,b.first_pct)}</td><td>${pct(a.lease_pct)} → ${pct(b.lease_pct)}</td><td>${show(a.lease_pct,b.lease_pct)}</td><td>${pct(a.short_pct)} → ${pct(b.short_pct)}</td><td>${delta(b.short_pct-a.short_pct,false,-1)}</td></tr>`
 }).join(''))
 const gaps=[['accepted_pct','Job access'],['lease_pct','Lease success'],['short_pct','Any shortfall']].map(([key,title])=>{
 const sorted=rows.filter(r=>r.base[key]!=null&&r.law[key]!=null).sort((a,b)=>b.base[key]-a.base[key])
 if(sorted.length<2)return ''
 const high=sorted[0],low=sorted[sorted.length-1]
 const gap=k=>fmt(high[k][key]-low[k][key])+' pp'
 return `<tr><td>${title}</td><td>${high.group}</td><td>${low.group}</td><td>${gap('base')}</td><td>${gap('law')}</td></tr>`
 }).join('')
 return details+'<p>Changes in percentage points (pp). Jobs use worker-months. Lease success uses search-months, so both the pool of applicants and the number of leases may change. Shortfalls count households with at least one shortfall.</p>'+
 (gaps?'<h3 class="space">Gaps between the same two groups</h3>'+table(['Rate','Highest at baseline','Lowest at baseline','Baseline gap','With bill'],gaps)+'<p>Each gap uses the first group minus the second. A negative value means their ranking reversed. Groups without observations in either branch are excluded.</p>':'')
}
function impact(){
 const c=run.config, s=run.groups[0], a=run.baseline_totals,b=run.policy_totals
 const mon=!['employed','missed','temp'].includes(metric)
 const good=['missed','temp','debt'].includes(metric)?-1:1
 const counts=g=>material&&mon?g[metric].material:g[metric]
 const d=counts(s), cur=run.groups.filter(x=>x.field===field)
 const selectedName=packageName(run.policy)
 const stats=[['won','Gained','gain'],['tied',material&&mon?'Below $100':'Unchanged','same'],['lost','Lost','loss']]
 const cohort=cur.slice().sort((x,y)=>y.base.buffer-x.base.buffer)
 const high=cohort[0],low=cohort[cohort.length-1]
 const baseRanking=`<div class="note"><b>${high.group}</b> have the largest baseline monthly margin per equivalent member, ${money(high.base.buffer)}. The lowest is ${money(low.base.buffer)} for <b>${low.group}</b>. This comparison describes starting economic position, including differences in resources and household size.</div>`
 const effects=table(['Group','N','Baseline','With bill','Mean Δ','Median Δ','Gain / same / loss','Gained','Lost'],cur.map(r=>{
 const v=r[metric], q=counts(r)
 return `<tr><td><b>${r.group}</b></td><td>${fmt(r.n)}</td><td>${nfmt(v.base,mon)}</td><td>${nfmt(v.law,mon)}</td><td>${delta(v.change,mon,good)}</td><td>${delta(v.median,mon,good)}</td><td class="barcell">${bar(q)}</td><td class="up">${fmt(q.won)}</td><td class="down">${fmt(q.lost)}</td></tr>`
 }).join(''))
 const startTable=table(['Group','Monthly margin¹','Job access','First choice','Lease success','Any shortfall','Mean debt'],cur.map(r=>`<tr><td><b>${r.group}</b></td><td>${money(r.base.buffer)}</td><td>${pct(r.base.accepted_pct)}</td><td>${pct(r.base.first_pct)}</td><td>${pct(r.base.lease_pct)}</td><td>${pct(r.base.short_pct)}</td><td>${money(r.base.debt)}</td></tr>`).join(''))
 $('#stage').innerHTML=peopleLinks()+head('Who gains, who loses?',`<b>${selectedName}</b> · ${months[c.start-1]}–Dec 2026 · ${fmt(c.households)} matched households · <button class="link" onclick="terms()">View proposed changes</button>`)+`
 <div class="duo"><section class="card"><div class="spread"><h3>Household outcomes</h3><select aria-label="Outcome" class="compact" onchange="metric=this.value;impact()">${options(outcomes,metric)}</select></div>
 <div class="statline">${stats.map(([k,t,cls])=>`<div><span class="small"><i class="dot ${cls}"></i>${t}</span><div class="big">${fmt(d[k])}</div><small>${pct(d[k]*100/c.households)}</small></div>`).join('')}</div>
 ${bar(d,true)}<div class="spread"><small>${mon?'Change per household':'Months per household'} · ${delta(s[metric].change,mon,good)}</small>${mon?`<label class="small"><input type="checkbox" ${material?'checked':''} onchange="material=this.checked;impact()"> Count only ≥ $100</label>`:''}</div>
 <p>${({margin:'Income after modeled taxes, housing, required bills and a basic retail basket. Unpurchased essentials still count as needs.',disposable:'Income plus benefits after modeled employee premiums and personal tax.',equity:'December cash plus refundable deposits less unpaid bills, rent and fees.',debt:'Unpaid obligations at the end of December. A decrease is a gain.',employed:'Months with a job in the competitive labor market. Other income stays external.',missed:'Months with debt or a missed basket. Fewer months is a gain.',temp:'Months in temporary accommodation. Fewer months is a gain.'})[metric]}</p>
 </section><div class="card">${segmentChart()}</div></div>
 <section class="card"><div class="spread"><h2>Distribution by group</h2>${pills({changes:'Bill impact',baseline:'Baseline advantage',access:'Access gaps'},view,'setView')}</div>
 <div class="spread spacer">${pills(groups,field,'setGroup')}${fixed?'':`<a class="small" href="/api/ledger?run=${data.serial}">Export CSV ↓</a>`}</div>
 ${view==='access'?accessChanges(cur):view==='changes'?effects:startTable}
 ${view==='access'?'':view==='baseline'?baseRanking+'<p>¹ Margin divided by √household size. Job access and first choice use worker-months. Lease success uses search-months. A dash means no eligible agents.</p>':'<p>Baseline and bill columns are per-household means in the selected outcome. Membership is fixed before the bill. Each colored bar covers the entire group.</p>'}
 </section>
 <div class="grid4">${kpi('Jobs in December',delta(b.jobs-a.jobs),fmt(a.jobs)+' → '+fmt(b.jobs))}${kpi('New shortfalls',fmt(run.new_short),fmt(run.avoided)+' avoided a shortfall') }
 ${kpi('Business profit',delta(b.companies-a.companies,true),'All firms · after tax') }
 ${kpi('State balance',delta(b.treasury-a.treasury,true),'Excludes leave fund')}</div>
 <section class="card"><h2>Business and property owners</h2><p>Change in cash profit over the policy window. New businesses appear separately in Markets.</p>
 ${table(['Incumbents','Agents','Mean before','Mean after','Total Δ','Gained','Same','Lost'],run.actors.map(x=>`<tr><td>${x.group}</td><td>${x.n}</td><td>${money(x.base)}</td><td>${money(x.law)}</td><td>${delta(x.total,true)}</td><td>${x.won}</td><td>${x.tied}</td><td>${x.lost}</td></tr>`).join(''))}</section>
 ${uncertainty()}${footer()}`
}
function uncertainty(){
 const u=data.uncertainty
 if(!u)return '<p class="note">Single paired draw. Change the seed under Population & supply to test sensitivity.</p>'
 return `<section class="card"><h3>${u.seeds} paired runs · simulation noise</h3>
 ${table(['Change','Mean','Lowest','Highest','Std. error'],Object.entries({jobs:'December jobs',short:'Households short in December',temporary:'Temporary stays in December',avg_usd:'Mean margin ($)'}).map(([k,t])=>`<tr><td>${t}</td>${['mean','min','max','sem'].map(m=>'<td>'+fmt(u.measures[k][m])+'</td>').join('')}</tr>`).join(''))}
 <small>Only the random seed changes. These ranges exclude behavioral and survey uncertainty.</small></section>`
}
function footer(){return `<p class="subtle">Survey-informed synthetic agents · Simplified rules · Model estimates only · Maximum ledger error ${money(run.max_error,2)} · <button class="link" onclick="methods()">Methods and limitations</button></p>`}

function stop(){if(timer!==null){clearInterval(timer);timer=null}}
function play(){
 if(timer!==null){stop();markets();return}
 if(month===12)month=1
 timer=setInterval(()=>{month++;if(month>=12){month=12;stop()}markets()},1050);markets()
}
function markets(){
 const [a,b]=run.timelines.map(t=>t[month-1])
 const x=run.baseline_totals,y=run.policy_totals
 const rows=(obj,left,right,currency)=>table(['Measure','Base','Bill','Change'],Object.entries(obj).map(([k,t])=>`<tr><td>${t}</td><td>${nfmt(left[k],currency)}</td><td>${nfmt(right[k],currency)}</td><td>${delta(right[k]-left[k],currency,['short','closed','rent_late','homeless_temp','outbid','basket_missed'].includes(k)?-1:1)}</td></tr>`).join(''))
 const absSector=Object.entries({households:'Household cash',companies:'Firm cash',landlords:'Owner cash',deposits:'Escrow movement',treasury:'Treasury',leave_fund:'Leave fund',...(moneyMode()?{bank:'Banks · reserves less deposits',issuer:'Money issuer'}:run.industry?{bank:'Credit fund'}:{}),external:'External sector',residual:'Unmatched flow'})
 $('#stage').innerHTML=head('Markets in motion',`${fmt(run.labor_pool)} active job seekers · ${run.firms_start} initial employers · ${run.landlords} rental owners · ${y.entrants} new firms in bill`)+`
 <div class="card"><div class="row"><button class="primary" onclick="play()">${timer===null?'▶ Play':'Ⅱ Pause'}</button>
 <input aria-label="Simulation month" type="range" min="1" max="12" value="${month}" oninput="$('#monthLabel').textContent=months[Number(this.value)-1]" onchange="stop();month=Number(this.value);markets()">
 <b id="monthLabel">${months[month-1]}</b>${badge(month<run.config.start?'Shared history':'Policy active',month<run.config.start)}</div></div>
 <div class="grid4">${kpi('Job slots',fmt(b.openings),delta(b.openings-a.openings)+' vs base') }
 ${kpi('Outcompeted for jobs',fmt(b.outbid),delta(b.outbid-a.outbid,false,-1)+' with viable offers') }
 ${kpi('Missing a basket',fmt(b.basket_missed),delta(b.basket_missed-a.basket_missed,false,-1)+' vs base') }
 ${kpi('Temporary housing',fmt(b.homeless_temp),delta(b.homeless_temp-a.homeless_temp,false,-1)+' vs base')}</div>
 <div class="cols"><div class="card">${segmentChart()}<p>Firms change hiring and prices after sales, costs and vacancies. Workers rank offers. Employers retain their preferred applicants up to capacity.</p></div>
 <div class="card"><h3>${months[month-1]} · Monthly competition</h3>${rows({jobs:'Workers hired or retained',searching:'Without a job',contracts:'Leases signed',rent_late:'Rent overdue',closed:'Firms closed to date',short:'Households short'},a,b,false)}</div></div>
 <section class="card"><h2>Why tenants missed a lease</h2><p>Search outcomes from the effective month through December. A household may search more than once.</p>
 ${rows(Object.fromEntries(leaseReasons.slice(1).map((v,i)=>[i+1,v])),x.by_reason,y.by_reason,false)}
 <p>December retail concentration (HHI) · ${x.retail_hhi??'—'} → ${y.retail_hhi??'—'} on a 0–10,000 scale. All districts pooled. This is a market share measure.</p></section>
 <div class="cols"><section class="card"><h3>Public flows · ${months[month-1]}</h3>
 ${rows({income_tax:'Income tax',sales_tax:'Sales tax',corporate_tax:'Corporate tax',child_outlay:'Child benefit',senior_outlay:'Senior payments',resident_outlay:'Resident dividend',credits:'Payroll credit',treasury:'Net treasury',leave_fund:'Leave premiums'},a,b,true)}
 <p>Only modeled public cash flows enter the balance. A negative change requires funding or lower spending elsewhere.</p></section>
 <section class="card"><h3>Flow reconciliation · ${months[month-1]}</h3>
 ${table(['Sector','Baseline','With bill'],absSector.map(([k,t])=>`<tr><td>${t}</td><td>${money(a[k],2)}</td><td>${money(b[k],2)}</td></tr>`).join(''))}</section></div>${footer()}`
}
let inspectScore=''
const goals=[['household','All households'],['low_income','Lower incomes'],['landlords','Rental owners'],['companies','Companies'],['treasury','State budget'],['workers','Worker pay']]
function contest(){
 menu=data.menu?{...data.menu,values:[...data.menu.values]}:null
 const matched=menu&&Object.keys(menu.config).every(k=>menu.config[k]===run.config[k]||(!hasLaw()&&k==='start'))
 if(matched&&packageName(run.policy)==='Custom bill'){
 const h=run.groups[0].margin,l=run.groups.find(g=>g.group==='Under $35k').margin
 const a=run.baseline_totals,b=run.policy_totals
 menu.values.push({name:'Custom bill',won:h.won,lost:h.lost,household:h.change/100,low_income:l.change/100,landlords:(b.landlords-a.landlords)/100,companies:(b.companies-a.companies)/100,treasury:(b.treasury-a.treasury)/100,workers:(b.payroll-a.payroll)/100,jobs:b.jobs-a.jobs})
 }
 const note=menu?`${fmt(menu.config.households)} matched households · ${menu.values.length} options including the status quo · seed ${menu.config.seed} · ${months[menu.config.start-1]} start. ${matched?'Includes the last completed run.':'Reference menu only. Restore its population, supply and timing to include a custom bill.'}`:'No comparable reference menu loaded.'
 $('#stage').innerHTML=powerLinks()+`<p>${note}</p>
 <div class="note warn space">A weight sets how much a result matters to you. Choose 0 to ignore it or 2 to count it twice as much as 1. Moving these sliders reorders existing results. No proposal is applied.</div>
 <section class="card"><div class="spread"><h2>What matters to you?</h2>${detailBtn('power','How scores work')}${detailBtn('owners','Rental owners')}<button class="compact" onclick="weights=[1,1,1,1,1,1];contest()">Equal criteria</button></div>
 <div class="panel-menu weights space">${goals.map(([key,label],i)=>`<div class="line"><label for="w${i}">${label}</label><input id="w${i}" type="range" min="0" max="10" step=".1" value="${weights[i]}" oninput="weights[${i}]=Number(this.value);rank()"><b id="weight${i}"></b></div>`).join('')}</div>
 <p>Each objective is rescaled from 0 to 100 across this menu. Higher values are preferred. The score is a weighted mean. Giving extra weight to lower incomes counts them again by design.</p></section>
 <div id="ranking"></div>${footer()}`
 rank()
}
function rank(){
 const box=$('#ranking')
 goals.forEach((g,i)=>$('#weight'+i).textContent=weights[i].toFixed(1))
 if(!menu){box.innerHTML='<div class="card">Run the reference menu first with python -m policylab state --menu.</div>';return}
 const vals=menu.values
 const scales=goals.map(([key])=>{const v=vals.map(r=>r[key]);return [Math.min(...v),Math.max(...v)]})
 const points=vals.map(r=>goals.map(([k],i)=>{const [lo,hi]=scales[i];return hi===lo?50:100*(r[k]-lo)/(hi-lo)}))
 const sorted=w=>{
 const sum=w.reduce((x,y)=>x+y,0)
 if(!sum)return []
 return vals.map((r,j)=>({...r,score:w.reduce((s,v,i)=>s+v*points[j][i],0)/sum})).sort((a,b)=>b.score-a.score)
 }
 const results=sorted(weights)
 if(!results.length){box.innerHTML='<div class="card">Set at least one weight above zero.</div>';return}
 const index=Math.max(0,vals.findIndex(v=>v.name===(inspectScore||results[0].name)))
 const sample=vals[index],totalWeight=weights.reduce((a,b)=>a+b,0)
 const breakdown=`<section class="card"><div class="spread"><h2>How the score adds up</h2>
 <select aria-label="Inspect score" onchange="inspectScore=this.value;rank()">${optList(vals.map(v=>v.name),sample.name)}</select></div>
 <p>The lowest result gets 0 points, the highest gets 100. Multiply each score by its weight, then divide by the sum of weights (${fmt(totalWeight)}).</p>
 ${table(['Objective','Lowest','This option','Highest','Points','Weight','Contribution'],goals.map(([key,label],i)=>`<tr><td>${label}</td><td>${money(scales[i][0]*100,2)}</td><td>${money(sample[key]*100,2)}</td><td>${money(scales[i][1]*100,2)}</td><td>${fmt(points[index][i])}</td><td>${weights[i].toFixed(1)}</td><td>${fmt(points[index][i]*weights[i]/totalWeight)}</td></tr>`).join(''))}
 <p><b>${sample.name} · ${fmt(results.find(v=>v.name===sample.name).score)} / 100.</b> Values shown are rounded. The first two rows use mean budget changes per household, the rest use totals.</p></section>`
 const equal=sorted([1,1,1,1,1,1])[0], current=results[0]
 let flip=null
 for(let step=1;step<=100&&!flip;step++){
 for(let i=0;i<weights.length&&!flip;i++)for(const sign of [-1,1]){
 const w=weights.slice();w[i]=Math.round((w[i]+sign*step/10)*10)/10
 if(w[i]<0||w[i]>10)continue
 const next=sorted(w)[0]
 if(next&&next.name!==current.name){flip=`Changing only <b>${goals[i][1]}</b> from ${weights[i].toFixed(1)} to ${w[i].toFixed(1)} changes the choice to <b>${next.name}</b>. No smaller adjustment on the 0.1 grid changes the result.`;break}
 }}
 box.innerHTML=`<div class="card"><div class="eyebrow">Selected package · ${fmt(current.score)} / 100</div><h2 class="spacer">${current.name}</h2><p>With equal weights · ${equal.name}. Ties follow menu order.</p>
 <div class="note space">${flip||'No single priority can flip the outcome on this grid.'}</div>
 ${table(['Package','Score','Gained','Lost','Per home','Low income / home','Owners','Companies','State','Worker pay','Jobs Δ'],results.map(v=>`<tr class="${current.name===v.name?'picked':''}"><td>${fixed?esc(v.name):`<button class="link" onclick="useMenu(${vals.findIndex(t=>t.name===v.name)})">${v.name}</button>`}</td><td><b>${fmt(v.score)}</b></td><td>${fmt(v.won)}</td><td>${fmt(v.lost)}</td>${goals.map(([k])=>`<td>${money(v[k]*100)}</td>`).join('')}<td>${delta(v.jobs)}</td></tr>`).join(''))}
 <p>USD changes in the reference experiment. All and low-income households use the mean amount left per home. Rental owners, firms and the state use net cash flows. Job counts refer to December. Select a package to review its rules on your current population.</p></div>${breakdown}`
}
function useMenu(i){
 if(busy)return
 if(menu.values[i].name==='Custom bill'){clearWriting();draft={...run.policy};customCode=run.program||'';config.start=run.config.start;go(8);return}
 config.start=menu.config.start;selectPackage(menu.values[i].name)
}
function modal(title,content){
 const box=$('#modal')
 box.innerHTML=`<div class="spread"><h2>${esc(title)}</h2><button onclick="$('#modal').close()" class="compact">Close ×</button></div><div class="space">${content}</div>`
 if(!box.open)box.showModal()
 box.scrollTop=0
}
function terms(){
 const entries=Object.entries(changes(run.policy))
 modal('Simulated changes',codeBox(run.program)+(entries.length?table(['Instrument','Base','Bill','Basis'],entries.map(([k,v])=>`<tr><td>${data.rules[k].label}</td><td>${valueLabel(k,data.base[k])}</td><td>${valueLabel(k,v)}</td><td>${data.rules[k].citation||'Proposal'}</td></tr>`).join('')):run.program?'Monthly amounts in USD.':'Both branches use the same rules.'))
}
function methods(){
 modal('Methods and limits',`<h3>Data and scale</h3><p class="space">A synthetic 2026 economy draws from ${data.acs.cells} weighted cells built from ${fmt(data.acs.households)} occupied households in <a target="_blank" rel="noopener" href="https://www.census.gov/programs-surveys/acs/microdata/access.2024.html">2024 ACS PUMS</a>. Nominal survey amounts serve as starting proxies. One eligible adult per household competes for local jobs. Other earnings are external. The three districts, firms, assets, moving behavior and shocks are simulated.</p>
 <h3>Which effects count?</h3><p class="space">A matched household gains on budget margin if disposable income less required expenses rises. Unpaid bills count when due, including a reference price for an unpurchased basket. Deposits move funds into escrow. Cash alone can fall even if net funds are unchanged. Switching the outcome changes the definition of a gain. No single score measures well-being.</p>
 <h3>What drives competition?</h3><p class="space">Each month households shortlist employers, rentals and retailers. Hiring model · ${hiringChoices[run.config.hiring_model||0]}. Landlords screen affordability and draw lots. Stores compete on prices and distance. Financial losses affect vacancies, prices and closure. Every slot is assigned at most once.</p>
 <h3>Scope</h3><p class="space">The <a href="${data.statute_source}" target="_blank" rel="noopener">2026 Colorado code</a> provides context for ten simplified channels. Historical tax filings, city rules, administrative law, litigation, the full safety net and monetary policy are outside scope. No causal inference or prediction of actual outcomes. See docs/state-model.md.</p>`)
}

let searchRequest=0
function library(){
 const stat=data.statutes
 const linked=Object.entries(data.rules).filter(([k,r])=>r.citation)
 $('#stage').innerHTML=head('Colorado law library',`2026 Second Regular Session · ${stat.titles} titles + Constitution · ${fmt(stat.headings)} detected headings · ${linked.length} modeled channels`)+`
 <div class="card"><h2>Find a provision</h2><p>Search local English text by section or keywords. Unmapped provisions remain available for reading.</p>
 ${fixed?'<div class="note space">Full-text search is available when you launch the local app.</div>':`<form class="search space" onsubmit="findLaw(event)"><input aria-label="Search law" id="query" placeholder="38-12-904 or paid sick leave" value="${esc(query)}">
 <select id="book" aria-label="Title">${options({'':'All titles',...Object.fromEntries(stat.documents.map(d=>[d.book,d.title.split(' - ')[0]]))},book)}</select>
 <button class="primary">Search</button></form>
 <div id="results"></div>`}
 <small>Headings include repealed provisions. Reading blocks may include amendments, editor notes and cross-references. <a target="_blank" rel="noopener" href="${data.statute_source}">Original state edition ↗</a></small></div>
 <div class="card"><h2>Connected to the engine</h2><p>Selected parameters only. Open a row to inspect the scope and the source.</p>
 ${linked.map(([k,r])=>`<div class="hit"><div class="spread"><button class="link" onclick="ruleCard('${k}')">${r.label} · ${r.citation}</button>${badge(valueLabel(k,data.base[k]))}</div><p>${r.scope}</p></div>`).join('')}</div>
 <div class="card"><h2>Edition inventory</h2><p>Counts describe search headings, including constitutional articles. They are not counts of laws currently in force.</p>
 ${table(['Official title','Headings','Source file'],stat.documents.map(d=>`<tr><td>${esc(d.title)}</td><td>${fmt(d.headings)}</td><td><a href="${esc(d.url)}" target="_blank" rel="noopener">HTML ↗</a></td></tr>`).join(''))}</div>${footer()}`
 if(!fixed&&query)findLaw()
}
function ruleCard(k){
 const r=data.rules[k]
 modal(r.label,`${badge(r.citation||'Draft only')}<p class="space">${r.scope}</p>
 <p>Baseline · ${valueLabel(k,data.base[k])} &nbsp; / &nbsp; Current run · ${valueLabel(k,run.policy[k])}</p>
 <div class="wrap space">${fixed?'':`<button class="primary" onclick="editLaw('${k}')">Edit in bill</button>`}
 ${!fixed&&r.citation?`<button onclick="lookup('${k}')">Read source passage</button>`:''}
 ${r.url?`<a href="${r.url}" target="_blank" rel="noopener">Source title ↗</a>`:''}
 ${k==='wage'?`<a href="${data.wage_source}" target="_blank" rel="noopener">2026 CDLE rate ↗</a>`:''}</div>`)
}
function editLaw(k){
 $('#modal').close();focusRule=k;designMode='sliders';go(8)
}
async function lookup(k){
 try{
 const hits=await request('search?q='+encodeURIComponent(data.rules[k].citation))
 if(!hits.length)throw Error('No matching section')
 await showLaw(hits[0].rowid)
 }catch(e){toast(e.message)}
}
async function findLaw(event){
 event?.preventDefault()
 query=$('#query').value.trim();book=$('#book').value
 const box=$('#results'),num=++searchRequest
 box.textContent='Searching all indexed titles…'
 try{
 const hits=await request('search?q='+encodeURIComponent(query)+'&book='+encodeURIComponent(book))
 if(searchRequest!==num)return
 box.innerHTML=hits.length?small('Top '+hits.length+' reading blocks · up to 45 results')+hits.map(hit=>{
 const mapped=Object.values(data.rules).some(r=>r.citation&&r.citation===hit.citation)
 return `<div class="hit"><button class="link" onclick="showLaw(${hit.rowid})">${esc(hit.caption)}</button><div class="spread">${small('Source paragraph '+hit.paragraph)}${badge(mapped?'Partial model':'Reference only',!mapped)}</div></div>`
 }).join(''):'<p class="note space">No headings or text matched. Try fewer words or select all titles.</p>'
 }catch(e){box.textContent=e.message}
}
async function showLaw(id){
 try{
 const hit=await request('law?id='+id)
 const source=data.statutes.documents.find(d=>d.book===hit.book)
 const key=Object.keys(data.rules).find(k=>hit.citation&&data.rules[k].citation===hit.citation)
 modal(hit.citation||source.title,`<p>${esc(source.title)} · paragraph ${hit.paragraph} · <a target="_blank" rel="noopener" href="${source.url}">Original ↗</a></p>
 <div class="note space">${key?esc(data.rules[key].scope)+` <button class="link" onclick="editLaw('${key}')">Edit this parameter →</button>`:'Reference only. No causal mechanism has been encoded for this passage. The engine cannot execute raw legislative text.'}</div>
 <pre>${esc(hit.body)}</pre>`)
 }catch(e){toast(e.message)}
}
function journal(){
 const samples=Object.fromEntries(Object.entries(run.examples).map(([k,v])=>[v,comparing()?`Household #${v} · ${k}`:'Household #'+v]))
 if(!chosen)chosen=Number(Object.values(run.examples)[0]||1)
 if(!samples[chosen])samples[chosen]='Household #'+chosen
 $('#stage').innerHTML=contextTop('Household journal','Follow a single simulated family from job applications and leases to monthly payments. Each number is a record ID within this population.',false)+`
 <div class="card"><div class="spread"><h2>Choose a household</h2><button class="hintBtn" onclick="guideBook()">What do the numbers mean? ⓘ</button></div>
 <p class="space">${comparing()?'Budget examples use the middle household by change. Role and skill examples use the first matching record.':'The first example is a sample record. Choose any ID in the current population.'} One ID follows the same household in both paths. Select a month below to inspect its ledger.</p>
 <form class="wrap" onsubmit="event.preventDefault();readCase(Number($('#hid').value))">
 <select id="cases" aria-label="Example household" onchange="readCase(Number(this.value))">${options(samples,chosen)}</select>
 ${fixed?'':`<label>Household <input id="hid" style="width:92px" type="number" min="1" max="${run.config.households}" required value="${chosen}"></label><button class="primary compact">Open ID</button>`}
 </form></div><div id="case">Reading journals…</div>`
 if(caseData)showCase();else readCase(chosen)
}
async function readCase(id,atMonth=null){
 const num=++caseSerial
 try{
 const info=fixed?Object.values(data.examples).find(x=>x.profile.id===id):await request('household?id='+id+'&run='+data.serial)
 if(num!==caseSerial||page!==4)return
 caseData=info;chosen=id
 if($('#hid'))$('#hid').value=id
 if(!fixed&&$('#cases').options&&!Array.from($('#cases').options).some(o=>+o.value===id))$('#cases').add(new Option('Household #'+id,id))
 $('#cases').value=String(id)
 const [a,b]=info.paths
 let m=a.findIndex((r,i)=>r.employed!==b[i].employed||r.temp!==b[i].temp||r.missed!==b[i].missed)
 if(m<0)m=a.findIndex((r,i)=>r.margin!==b[i].margin||r.equity!==b[i].equity)
 caseMonth=atMonth??(comparing()?(m<0?run.config.start:m+1):scopeData.hi)
 showCase()
 }catch(e){toast(e.message)}
}
function showCase(){
 caseMonth=Math.min(scopeData.hi,Math.max(scopeData.lo,caseMonth))
 const {profile:h,paths:[a,b]}=caseData,m=caseMonth-1
 const x=a[m],y=b[m]
 const job=d=>d.job<0?'—':'Employer #'+(d.job+1)
 const narrative=d=>{
 let text=h.labor==='Outside modeled jobs'?'No worker in the simulated market.':d.first_employer<0?'No acceptable position.':
 `First choice employer #${d.first_employer+1} received ${d.firm_apps} applications for ${d.firm_slots} slots. ${d.job<0?'No job after '+d.applications+' applications.':'Hired by '+job(d)+' at '+money(d.wage,2)+'/h.'}`
 text+=' '+leaseReasons[d.lease_outcome]+'. '
 if(d.landlord>=0)text+='Rental owner #'+(d.landlord+1)+'. '
 text+=d.shop>=0?'Bought a basket from employer #'+(d.shop+1)+'.':'Unable to buy a basket.'
 for(const r of d.rivals||[]){
 const names=r.ids.map(id=>fixed?'Household #'+id:`<button class="link" onclick="readCase(${id},${d.month})">Household #${id}</button>`)
 const label=r.kind==='job'?'Workers placed at first choice employer #':'New tenants at first choice rental owner #'
 text+=`<br><b>${label}${r.target+1} · ${r.count}</b><br>${names.join(' · ')}${r.count>3?' and '+(r.count-3)+' more':''}`
 }
 return text
 }
 const ledger={opening:'Opening cash',wages:'Labor earnings',other_income:'External income',child_payment:'Child payments',dividend:'Resident dividend',senior_payment:'Senior payments',tax:'Personal tax',emp_fee:'Leave contribution',disposable:'Take-home income',escrow_out:'Deposit refunded',escrow_in:'New deposit',rent:'Lease rent billed',rent_paid:'Rent paid',fee:'New rent fee',prior_fees_paid:'Prior fees paid',outside_home:'Other housing cost',ordinary:'Basic expenses',shock:'Emergency bill',bills_paid:'Non-rent bills paid',shopping:'Retail purchase',sales_tax:'Sales tax',unmet:'Unpurchased basket',cash:'Cash remaining',escrow:'Refundable deposit',debt:'Unpaid balance',equity:'Net funds',margin:'Budget margin'}
 if(comparing()&&run.program){
 ledger.extra_worker='Additional worker payment';ledger.extra_levy='Of personal tax, new charge'
 }
 ledger.profit_pay='Employee profit share at month end'; ledger.owner_pay='Owner payments at month end'
 if(moneyMode()){
  ledger.other_income='Other income including direct issue'
  ledger.money_grant='Of which issuer transfers'
  ledger.startup_cash='Investment in new business'
 }
 if(!comparing())return baseCase(h,a,m,ledger,narrative)
 $('#case').innerHTML=`<article class="card"><h2>Household #${h.id} · ${h.tenure} · ${h.income}</h2><p>${h.labor} · ${h.size} people · ${h.children} children · ${h.district} district</p><details class="residentsInHome"><summary>Residents in this home</summary>${table(['Resident','Age','Sex','Race','Origin','Education','Disability'],caseData.members.map(p=>`<tr><td>Resident #${p.person} ${p.focal?'· job seeker':''}</td>${['age','sex','race','origin','education','disability'].map(k=>'<td>'+esc(p[k])+'</td>').join('')}</tr>`).join(''))}</details>
 ${table(['Month','Base job','Bill job','Base margin','Bill margin','Difference','Shortfall · base / bill'],a.slice(scopeData.lo-1,scopeData.hi).map(r=>{const i=r.month-1;return `<tr class="${i===m?'picked':''}"><td><button class="link" onclick="caseMonth=${i+1};showCase()">${months[i]}</button></td><td>${job(r)}</td><td>${job(b[i])}</td><td>${money(r.margin,2)}</td><td>${money(b[i].margin,2)}</td><td>${delta(b[i].margin-r.margin,true)}</td><td>${r.missed?'Yes':'No'} / ${b[i].missed?'Yes':'No'}</td></tr>`}).join(''))}
 <small>Choose a month to see the competing offers and payments below.</small></article>
 ${agentRecord(h,x,y)}<div class="cols"><div class="card"><h3>${months[m]} · Baseline</h3><p>${narrative(x)}</p></div><div class="card"><h3>${months[m]} · With bill</h3><p>${narrative(y)}</p></div></div>
 <article class="card"><div class="spread"><h2>${months[m]} · Budget ledger</h2><button class="link" onclick="terms()">View bill</button></div>
 ${table(['USD','Baseline','With bill','Difference'],Object.entries(ledger).map(([k,t])=>`<tr class="${x[k]===y[k]?'':'picked'}"><td>${t}</td><td>${money(x[k]??0,2)}</td><td>${money(y[k]??0,2)}</td><td>${money((y[k]??0)-(x[k]??0),2)}</td></tr>`).join(''))}
 <div class="note">Margin equals take-home income minus housing billed, new late fees, basic expenses, the emergency bill and the required retail basket. Closing net funds equal cash plus escrow minus unpaid balances. Paid amounts may settle prior debt.</div></article>`
}
