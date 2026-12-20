let baselineView=true,scopeData,querySerial=0,intervalType='total',chooser='income',indicator='margin'
let groupOrder='mean',materialOnly=false,trendKey='payroll',trendStyle='monthly',assetKey='cash',shareCut='top10',accountTab='income'
const hasLaw=()=>!!run.program||Object.keys(changes(run.policy)).length>0
const comparing=()=>!baselineView&&hasLaw()
const branch=()=>comparing()?1:0
const currentSide=()=>comparing()?'B':'A'
const windowName=(l=scopeData.lo,h=scopeData.hi)=>months[l-1]+(h===l?'':'–'+months[h-1])+' 2026'
const periodsCount=()=>scopeData.hi-scopeData.lo+1
const unitDiv=()=>intervalType==='monthly'?periodsCount():1
const periodLabel=()=>intervalType==='monthly'?'Monthly average':'Period total'
const detailBtn=(k,title='How it works')=>`<button class="hintBtn" onclick="explain('${k}')">${title} ⓘ</button>`
const readMoney=v=>money(v,Math.abs(v)<10000?2:0)
const flow=(key,i=branch())=>run.timelines[i].slice(scopeData.lo-1,scopeData.hi).reduce((a,r)=>a+r[key],0)
const atEnd=(key,i=branch())=>run.timelines[i][scopeData.hi-1][key]
const metricLabel={margin:'Money left after expenses',disposable:'Take-home resources',wages:'Worker pay',taxes:'Taxes & premiums',housing:'Housing costs',needs:'Other essential costs',benefits:'Direct transfers',funds:'Closing net funds'}
const cuts={income:'Starting income',age:'Age',sex:'Sex',race:'Race',origin:'Origin · ACS survey',education:'Education',disability:'Disability',tenure:'Housing tenure',labor:'Work profile',family:'Children at home',liquidity:'Starting savings',district:'Simulated district'}
const assetNames={cash:'Household cash',capital:'Company capital',units:'Rental units',sales:'Retail sales'}
const timelineLabels={payroll:'Worker pay',company_profit:'Company profit',rental_profit:'Rental owner profit',owner_pay:'Payments to owners',profit_pay:'Employee profit share',treasury:'State balance',net:'Money left after expenses',benefits:'Direct transfers',consumption:'Retail sales',jobs:'Jobs filled',rent_collected:'Rent & fees collected',short:'Homes in shortfall',debt:'Unpaid debt',closed:'Closed companies',homeless_temp:'Temporary accommodation',income_tax:'Income tax',corporate_tax:'Corporate tax'}
const stockKeys=['jobs','short','closed','homeless_temp','debt']
const partsOfBudget={wages:'Worker pay',benefits:'Transfers shared at home',other_income:'Other earnings',owner_pay:'Payments to owners',profit_pay:'Employee profit share',taxes:'Taxes and premiums',housing:'Housing',needs:'Other essentials'}
function groupBudget(index){
 const row=index===-1?scopeData.all:scopeData.groups[chooser][index],m=row.stats.margin
 const divisor=row.n*unitDiv(),compare=comparing()
 const items=Object.entries(partsOfBudget).map(([k,name])=>{
 const cost=['taxes','housing','needs'].includes(k)
 const [a,b]=row.budget[k].map(v=>v/divisor*(cost?-1:1))
 return rowNumbers(name,a,b)
 })
 items.push(rowNumbers('<b>Money left</b>',m.meanA/unitDiv(),m.meanB/unitDiv()))
 modal(row.label+' · household budget',`<p>${fmt(row.n)} residents · ${windowName()} · ${periodLabel().toLowerCase()} per person</p>
 ${numbersTable('Budget component',items)}
 <p>These are shared amounts. Each person receives an equal fraction of their household’s earnings, payments and expenses. A negative item is a cost. Worker pay and direct transfers in the group selector instead follow the actual worker or recipient.</p>
 <div class="note space">${compare?`Median change · ${delta(m.medianChange/unitDiv(),true)}. ${fmt(m.won)} gained and ${fmt(m.lost)} lost including small changes.`:`${fmt(m.aboveA)} people have money left above expenses. ${fmt(m.belowA)} are below zero.`}</div>${detailBtn('budget','How the budget works')}`)
}
function showRules(){
 const base=Object.entries(data.rules).filter(([k,r])=>r.citation)
 modal('Colorado · baseline rules',`<p>Ten modeled rules apply from January. The library includes the rest of the code for reference. Select a row to inspect the scope and original source.</p>
 ${table(['Rule','Starting value','Section'],base.map(([k,r])=>`<tr><td><button class="link" onclick="ruleCard('${k}')">${r.label}</button></td><td>${valueLabel(k,data.base[k])}</td><td>${r.citation}</td></tr>`).join(''))}
 <p>New benefits, wage credits and additional firms begin at zero. Renewal increases have no modeled percentage ceiling.</p>`)
}


async function setWindow(lo,hi,next=null){
 if(lo>hi||lo<1||hi>12||busy)return
 calendarAnchor=0
 const serial=++querySerial,id=data.serial,was=page
 const status=$('#scopeStatus')
 if(status)status.textContent='Calculating…'
 try{
 const w=fixed?data.windows[lo+'-'+hi]:await request('window?run='+id+'&from='+lo+'&to='+hi)
 if(serial!==querySerial||data.serial!==id)return
 if(!w)throw Error('Start the local app for a custom date range.')
 scopeData=w;rangeMode=false;reportPoint=0;calendarOpen=false;cohortCache=null
 if(next!=null&&page===was)go(next);else draw()
 }catch(err){if(serial===querySerial){toast(err.message);draw()}}
}
function visitBase(){
 rangeMode=false;calendarAnchor=0;baselineView=true;groupOrder='mean'
 if(scopeData.lo!==1||scopeData.hi!==12)setWindow(1,12,5);else go(5)
}
function visitImpact(){
 if(!hasLaw())return
 rangeMode=false;calendarAnchor=0;baselineView=false;groupOrder='mean';setWindow(run.config.start,12,5)
}
function chooseYearPart(v){
 const [a,b]=v.split('-').map(Number)
 if(a&&b)setWindow(a,b)
}
let calendarOpen=false
function rangePicker(allowAverage=true){
 const w=scopeData,range=w.lo+'-'+w.hi
 const common={'1-12':'Full year','1-3':'Q1','4-6':'Q2','7-9':'Q3','10-12':'Q4'}
 const m=Object.fromEntries(months.map((t,i)=>[i+1,t+' 2026']))
 const first=calendarAnchor||w.lo,last=calendarAnchor||w.hi
 return `<section class="periodBox yearBox" aria-label="Reporting calendar">
 <div class="spread"><button class="monthTool" aria-label="Reporting period · ${windowName()}" onclick="calendarOpen=!calendarOpen;rangeMode=false;calendarAnchor=0;draw()" aria-expanded="${calendarOpen}" title="Choose a reporting period"><svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.7"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M16 3V8M8 3V8M3 11H21"/></svg><b id="scopeStatus" role="status">${calendarAnchor?months[calendarAnchor-1]+' 2026 · Choose end month':windowName()}</b> <span>${calendarOpen?'⌃':'⌄'}</span></button>
 <div class="wrap"><div class="tabs">${Object.entries(common).map(([v,t])=>`<button class="${!calendarAnchor&&v===range?'current':''}" onclick="chooseYearPart('${v}')">${t}</button>`).join('')}</div>
 ${allowAverage?pills({total:'Total',monthly:'Per month'},intervalType,'setIntervalType'):''}</div></div>
 <div class="calendarExtra" ${calendarOpen?'':'hidden'}><div class="monthGrid">${months.map((t,i)=>`<button title="${t} 2026" aria-label="${t} 2026" aria-pressed="${i+1>=first&&i+1<=last}" class="${comparing()&&i+1===run.config.start?'starts':''}" onclick="pickMonth(${i+1})">${t}</button>`).join('')}</div>
 <div class="spread">
 ${fixed?`<select aria-label="Period" onchange="chooseYearPart(this.value)">${options(Object.fromEntries(Object.keys(data.windows).map(k=>[k,windowName(...k.split('-').map(Number))])),range)}</select>`:`<div class="dateInputs"><label>From <select aria-label="From month" onchange="setWindow(+this.value,Math.max(+this.value,${w.hi}))">${options(m,w.lo)}</select></label><label>Through <select aria-label="Through month" onchange="setWindow(Math.min(+this.value,${w.lo}),+this.value)">${options(m,w.hi)}</select></label>
 <button class="link" onclick="toggleRange()">${rangeMode?'Cancel range':'Pick range'}</button></div>`}
 ${comparing()?`<button class="link small" onclick="setWindow(${run.config.start},12)">Since law took effect · ${months[run.config.start-1]} 1</button>`:''}
 <button class="hintBtn" onclick="yearHelp()">Why 2026? ⓘ</button></div>
 ${rangeMode?'<small>Choose the first and last month. Results still show '+windowName()+' until you finish.</small>':''}</div></section>`
}
function setIntervalType(v){intervalType=v;draw()}
function contextTop(title,description,average=true){
 const current=comparing()
 const notice=!current?'':scopeData.hi<run.config.start?'The entire selection is before implementation. All outcomes must match.':scopeData.lo<run.config.start?'The selected range includes shared months before the change.':''
 const heading=page===5?landscapeHeading():`<div class="pageTitle"><div class="spread"><h1>${title}</h1>${comparisonModes()}</div><p class="subtitle">${description}</p></div>`
 return heading+changesSummary()+rangePicker(average)+(notice?'<div class="note warn space">'+notice+'</div>':'')
}
function explain(key){
 const cfg=run.config,h=scopeData.holdings[branch()]
 const defs={
 sample:['How the population is built',`We draw ${fmt(cfg.households)} synthetic households from 64 weighted groups in the <a href="https://www.census.gov/programs-surveys/acs/microdata/access.2024.html" target="_blank" rel="noopener">2024 ACS public files</a>. Their members add up to ${fmt(scopeData.all.n)} residents. One adult per participating home competes for local jobs. Seed ${cfg.seed} fixes the random draws. These are sample counts, without state-wide extrapolation.`,`Companies are generated in 12 local job markets by splitting capacity into groups of 6, 8, 24, 45, 9, 15 and 55 positions, repeating until the remaining seats are allocated. Smaller final groups are allowed. The setting for job supply is ${cfg.job_supply}%.`],
 owners:['Where rental owners come from',`A rental owner is a simulated operator of one portfolio. The three districts are fictional. We sort renters within each district by starting rent. We divide the renter count by ${cfg.units_per_owner}, round down and keep at least one portfolio in each district. The actual units include spare capacity.`,
 table(['District','Renters','Owners'],Object.entries(scopeData.renters).map(([name,n])=>`<tr><td>${name}</td><td>${fmt(n)}</td><td>${Math.max(1,Math.floor(n/cfg.units_per_owner))}</td></tr>`).join('')),
 `This gives ${run.landlords} operators managing ${fmt(h.assets.units.total)} units. Monthly upkeep equals ${cfg.upkeep}% of each portfolio’s initial asking rent times its unit count, including empty units. Cash profit = rent and fees received − upkeep. Refundable deposits are held separately. Financing, property values, capital gains and additional taxes are omitted. Changing these assumptions changes who earns a profit.`],
 budget:['Money left after expenses','Gross wages + other earnings + cash transfers + employee profit shares + owner payments − employee premiums − personal and sales tax − housing billed − essential costs. A missed basket still counts as a need. Within a home, the balance is split equally across residents for distributional analysis.',
 'A positive balance leaves resources after needs. A shortfall can be covered from prior savings. In a comparison, a gain means the balance is higher than it was under the original rules for the same people and months. Even a person with a deficit can gain.'],
 cash:['Cash, assets and control','The cash chart counts each positive modeled balance once, including company operating capital. Deposits belong to tenants. The government balance and rental owners’ receipts start at zero in January. Households and firms have opening balances. These starting choices affect the shares.',
 'Company capital is unspent operating funds. Rental portfolios count housing units. There is no valuation of individual properties, mortgages, shareholdings, pension funds or public infrastructure. Who benefits? traces modeled claims to synthetic owners. Their allocation is a scenario assumption. Total state wealth remains unknown.'],
 public:['How public money is counted','State balance = modeled personal, sales and company tax receipts − cash benefits − small-company credits. The leave fund is separate. A cash surplus indicates net receipts, independent of formal authority. Only the modeled programs are counted.'],
 power:['How policy scores work','Each criterion uses the change from the same reference population. The worst value receives 0 and the best receives 100, with linear scaling in between. A constant criterion receives 50. The score is the weighted mean of those points. Equal scores follow menu order.',
 'Weights are your preferences, independent of votes. Giving extra weight to low incomes or pay deliberately overlaps with household outcomes. Expanding the option list can change the scale. Rental owners are ranked by cash profit after modeled upkeep.']
 }
 const [title,...parts]=defs[key]||defs.sample
 modal(title,parts.map(p=>p.startsWith('<div')?p:'<p class="space">'+p+'</p>').join('')+(key==='sample'?'<button onclick="explain(\'owners\')">Why this many rental owners?</button>':'')+(!fixed&&['owners','sample'].includes(key)?` <button class="primary" onclick="$('#modal').close();go(13)">Change assumptions</button>`:''))
}
function setTrend(k){trendKey=k;draw()}
function setCurve(v){trendStyle=v;draw()}
const narrowTrend=typeof matchMedia==='function'?matchMedia('(max-width: 550px)'):null
narrowTrend?.addEventListener?.('change',()=>{
 const frame=$('#stage .trendFrame')
 if(frame)frame.innerHTML=timeline(true)
})
function timeline(chartOnly=false){
 const k=trendKey,isStock=stockKeys.includes(k),mode=isStock&&trendStyle==='cumulative'?'monthly':trendStyle
 const cash=!isStock||k==='debt'
 const label=v=>cash?compactCash(v):fmt(v)
 const series=run.timelines.slice(0,comparing()?2:1).map(rows=>{
  const arr=rows.map(r=>r[k])
  if(mode==='quarter')return [0,3,6,9].map(i=>isStock?arr[i+2]:arr[i]+arr[i+1]+arr[i+2])
  return mode==='cumulative'?arr.map((_,i)=>arr.slice(0,i+1).reduce((a,b)=>a+b,0)):arr
 })
 const labels=mode==='quarter'?['Q1','Q2','Q3','Q4']:months
 const low=Math.min(...series.flat()),high=Math.max(...series.flat()),pad=Math.max(1,(high-low)*.18)
 const slim=narrowTrend?.matches
 const min=low-pad,max=high+pad,gap=600/(labels.length-1)
 const floor=slim?266:204,ticks=slim?3:4
 const X=i=>86+i*gap,Y=v=>floor-10-(v-min)/(max-min)*(floor-39)
 const coords=values=>values.map((v,i)=>X(i)+','+Y(v)).join(' ')
 let svg=`<svg class="trendSVG" viewBox="${slim?'-68 0 805 312':'-12 0 736 237'}" role="group" aria-label="Monthly trend"><defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#17b6a2" stop-opacity=".28"/><stop offset="1" stop-color="#23b28e" stop-opacity="0"/></linearGradient></defs>`
 const pos=m=>mode==='quarter'?Math.floor((m-1)/3):m-1
 const first=X(pos(scopeData.lo)),last=X(pos(scopeData.hi))
 svg+=`<rect x="${first-12}" y="18" width="${last-first+24}" height="${floor-18}" fill="${scopeData.lo===1&&scopeData.hi===12?'transparent':'#e9f8f6'}" rx="6"/>`
 for(let j=0;j<=ticks;j++){
 const v=min+(max-min)*j/ticks
 svg+=`<path d="M75 ${Y(v)} H708" stroke="#d7e4e6" stroke-dasharray="4 4"/><text x="66" y="${Y(v)+4}" text-anchor="end">${label(v)}</text>`
 }
 if(comparing()){
 const x=X(pos(run.config.start))
 svg+=`<path d="M${x} 18V${floor}" stroke="#bd873d" stroke-dasharray="3 3"/><text x="${Math.max(slim?142:91,Math.min(x,slim?613:657))}" y="${slim?21:14}" text-anchor="middle" fill="#955d18">${mode==='quarter'?'Starts '+months[run.config.start-1]:'New rule'}</text>`
 }
 series.forEach((v,j)=>{
 const main=j===series.length-1,c=main?'#00856b':'#627f9c'
 if(main)svg+=`<polygon points="${X(0)},${floor} ${coords(v)} ${X(v.length-1)},${floor}" fill="url(#wash)"/>`
 svg+=`<polyline points="${coords(v)}" fill="none" stroke="${c}" stroke-width="2.15" vector-effect="non-scaling-stroke" stroke-linejoin="round" ${main?'':'stroke-dasharray="6 5"'}/>`
 svg+=v.map((q,i)=>`<circle cx="${X(i)}" cy="${Y(q)}" r="4.3" stroke="white" stroke-width="1.5" fill="${c}"/>`).join('')
 })
 labels.forEach((t,i)=>{
 const start=mode==='quarter'?3*i+1:mode==='cumulative'?1:i+1,end=mode==='quarter'?3*i+3:i+1
 const tip=t+' · '+series.map(s=>cash?money(s[i],2):fmt(s[i])).join(' → ')
 const showLabel=!slim||mode==='quarter'||[0,2,4,6,8,11].includes(i)
 svg+=`<text text-anchor="middle" x="${X(i)}" y="${floor+(slim?34:22)}">${showLabel?t:''}</text><rect x="${X(i)-Math.min(gap/2,40)}" width="${Math.min(gap,80)}" y="21" height="${floor+12}" fill="transparent" style="cursor:pointer" onpointerenter="chartReading(this,true)" onpointerleave="chartReading(this,false)" onfocus="chartReading(this,true)" onblur="chartReading(this,false)" role="button" aria-label="${tip}" tabindex="0" onclick="setWindow(${start},${end})" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();setWindow(${start},${end})}"></rect>`
 })
 const chart=`${svg}</svg><span class="chartFloat" hidden></span>`
 if(chartOnly)return chart
 const active=series.at(-1),lowest=active.indexOf(Math.min(...active)),highest=active.indexOf(Math.max(...active))
 return `<div class="spread"><select aria-label="Trend metric" class="chartSelect" onchange="setTrend(this.value)">${options(timelineLabels,k)}</select>${pills(isStock?{monthly:'Month',quarter:'Quarter'}:{monthly:'Month',quarter:'Quarter',cumulative:'Year to date'},mode,'setCurve')}</div>
 <div class="legend spacer">${comparing()?'<span><i class="dash"></i>Current rules</span>':''}<span><i class="gain"></i>${comparing()?'With change':'Current rules'}</span><small>${isStock?'Period end':mode==='cumulative'?'Cumulative from January':'Period totals'}</small></div>
 <div class="trendFrame">${chart}</div><div class="spread small plotExtents"><span>Low · ${labels[lowest]} ${label(active[lowest])}</span><span>High · ${labels[highest]} ${label(active[highest])}</span></div>
 <p class="small">Select a point to inspect that period.${scopeData.lo!==1||scopeData.hi!==12?' Shading marks your selection.':''}</p>`
}
function rowNumbers(label,u,v,currency=true,good=1){
 const n=x=>currency?readMoney(x):fmt(x)
 return `<tr><td>${label}</td><td>${n(u)}</td>${comparing()?`<td>${n(v)}</td><td>${delta(v-u,currency,good)}</td>`:''}</tr>`
}
function numbersTable(name,rows){
 return table([name,'Current rules',...(comparing()?['With change','Difference']:[])],rows.join(''))
}
function extraAccounts(){
 const tables={
 market:[['gross','Gross sales'],['production','Sales less purchased inputs'],['wages_pct','Payroll / output','rate'],['basket','Mean basket price','unit'],['average_rent','Mean monthly rent billed','unit'],['paid_leave','Paid sick leave in payroll'],['active_firms','Companies open at any point','count'],['positive_firms','Companies earning a profit','count']],
 welfare:[['median','Median per person'],['poorest','Bottom tenth · mean per person'],['richest','Top tenth · mean per person'],['gini','Gini · concentration of take-home resources','ratio'],['taxes_paid','Personal, sales and employee deductions'],['employed','Workers employed at least once','count'],['short','Homes in shortfall at least once','count'],['late','Homes with debt at the end','count']],
 state:[['receipts','Total tax receipts'],['public_spending','Total benefits and credits']]
 }
 const [a,b]=scopeData.economy
 return (tables[accountTab]||[]).map(([k,title,type])=>{
 if(type==='rate'||type==='ratio'){
 const f=v=>v==null?'—':type==='ratio'?v.toFixed(3):pct(v)
 return `<tr><td>${title}</td><td>${f(a[k])}</td>${comparing()?`<td>${f(b[k])}</td><td>${a[k]==null||b[k]==null?'—':type==='ratio'?(b[k]-a[k]).toFixed(3):fmt(b[k]-a[k])+' pp'}</td>`:''}</tr>`
 }
 const divisor=type?1:unitDiv()
 return rowNumbers(title,a[k]/divisor,b[k]/divisor,type!=='count',k==='short'||k==='late'?-1:1)
 })
}
function sizeFilter(){
 return `<label class="small"><input type="checkbox" ${materialOnly?'checked':''} onchange="materialOnly=this.checked;draw()"> Count only changes ≥ $100 over selection</label>`
}
function residentHistory(){
 const compare=comparing(),rows=run.monthly_outcomes.slice(scopeData.lo-1,scopeData.hi),n=scopeData.all.n
 return `<section class="card"><div class="spread"><h2>${compare?'Who gains each month?':'Who covers expenses each month?'}</h2>${compare?sizeFilter():''}</div>
 <p>Each row covers one month. Select a month to inspect its groups. The same person can appear in several months.</p>
 ${table(['Month','Mean left · base','Above expenses',...(compare?['Mean left · new','Above expenses','Median Δ','Gained','Lost','Other']:['Below or at $0'])],rows.map(r=>{
 const up=materialOnly?r.largeWin:r.won,down=materialOnly?r.largeLoss:r.lost
 return `<tr><td><button class="link" onclick="setWindow(${r.month},${r.month},6)">${months[r.month-1]} →</button></td><td>${money(r.meanA)}</td><td>${pct(r.aboveA*100/n)}</td>
 ${compare?`<td>${money(r.meanB)}</td><td>${pct(r.aboveB*100/n)}</td><td>${delta(r.medianChange,true)}</td><td class="up">${fmt(up)}</td><td class="down">${fmt(down)}</td><td>${fmt(n-up-down)}</td>`:`<td>${fmt(n-r.aboveA)}</td>`}</tr>`
 }).join(''))}
 <p>Amounts are per person. ${compare?'Other includes zero changes and those below the chosen threshold. The threshold applies separately each month here.':''}</p></section>`
}
function flowsTable(){
 const metrics={welfare:{disposable:'Total take-home resources',benefits:'Direct transfers',net:'Money left after expenses'},income:{payroll:'Worker pay',company_profit:'Company profit',rental_profit:'Rental owner profit',owner_pay:'Payments to owners',profit_pay:'Employee profit share',treasury:'Net state receipts',net:'Residents after expenses'},
 market:{exports:'External sales',consumption:'Local retail sales',inputs:'Cost of goods',rent_collected:'Rent and fees paid',worked:'Hours worked',purchases:'Baskets purchased'},
 state:{income_tax:'Income tax',corporate_tax:'Corporate tax',sales_tax:'Sales tax',child_outlay:'Child allowance',senior_outlay:'Senior allowance',resident_outlay:'Resident dividend',worker_outlay:'Worker transfers',credits:'Employer credits & grants',treasury:'State balance',leave_fund:'Separate leave fund'},
 ledger:{households:'Household cash',companies:'Company cash',landlords:'Rental owner cash',deposits:'Deposit escrow',treasury:'State treasury',leave_fund:'Leave fund',external:'Outside economy',residual:'Unmatched flows'}}
 const tips={welfare:'Each person receives an equal share of their household’s take-home resources. Gini = 0 for equal shares and approaches 1 when resources concentrate. Counts refer to unique agents over the period.',income:'Pay is gross. Profits and the state balance are net. Earnings also enter residents’ budgets, so these rows overlap. Use the cash ledger to see non-overlapping flows.',market:'Sales include outside orders and local retail transactions. Output is sales minus purchased inputs. This partial economy omits many sectors. Ratios, unit prices and counts of companies use the full period.',state:'Net receipts subtract the simulated transfers and credits. The public leave fund is kept separate.',ledger:'Each transfer has a payer and recipient. These seven changes must sum to zero. Opening balances and new capital at entry are outside this flow table.'}
 if(run.industry){
  Object.assign(metrics.market,{local_sales:'Local household bundles',intermediate:'Supplier sales',procurement:'Public orders',investment:'Equipment purchases',interest:'Interest to the credit fund'})
  Object.assign(metrics.state,{procurement:'Public purchases',public_interest:'Interest on outstanding debt'})
  metrics.ledger={...metrics.ledger,bank:'Credit fund cash',residual:'Unmatched flows'}
  tips.ledger='Eight sector cash changes sum to zero. A negative treasury position represents borrowing. Loan write-offs reduce the credit fund’s equity.'
  tips.market='Sales include retail, local bundles, intermediate deliveries, procurement and exports. Subtracting inputs avoids counting local parts twice. The measure omits inventory valuation.'
  tips.state='The state pays benefits, grants, purchases and interest on its debt. The leave fund is separate.'
  if(moneyMode()){
   metrics.market.interest='Interest to banks'
   metrics.ledger={...metrics.ledger,bank:'Banks · reserves less deposits',issuer:'Money issuer'}
   tips.ledger='Nine accounts reconcile. A loan creates a bank deposit and a repayment cancels it. Direct issue is funded by the issuer. Founder investments move cash from households to firms.'
  }
 }
 return `<section class="card"><div class="spread"><h2>Where the money goes</h2>${pills({income:'Earnings',market:'Activity',welfare:'Living standards',state:'Government',ledger:'Cash ledger'},accountTab,'showAccounts')}</div>
 ${numbersTable(periodLabel(),Object.entries(metrics[accountTab]).map(([k,t])=>rowNumbers(t,flow(k,0)/unitDiv(),flow(k,1)/unitDiv(),!['worked','purchases'].includes(k))).concat(extraAccounts()))}
 <p>${tips[accountTab]}</p><div class="wrap spacer">${detailBtn('owners','Rental owners') }${detailBtn('public','Government')} <button class="hintBtn" onclick="modal('State balance',fiscalExplanation())">Reconcile the balance →</button></div></section>`
}
function showAccounts(k){accountTab=k;draw()}
function actorTable(){
 const s=scopeData.all.stats.wages
 const rows=[...(s?[{group:'Workers · gross pay',...s}]:[]),...scopeData.actors]
 return `<section class="card"><div class="spread"><h2>${comparing()?'Who earns more or less?':'Who earns a profit?'}</h2>${detailBtn('owners','Rental profit')}</div>
 ${table(['Group','Count',comparing()?'Mean change':'Mean earnings',comparing()?'Earn more':'Positive',comparing()?'Same':'Zero',comparing()?'Earn less':'Negative'],rows.map(r=>{
 const up=comparing()?r.won:r.aboveA,down=comparing()?r.lost:r.belowA
 return `<tr><td>${r.group}</td><td>${fmt(r.n)}</td><td>${comparing()?delta((r.meanB-r.meanA)/unitDiv(),true):money(r.meanA/unitDiv())}</td><td class="up">${fmt(up)}</td><td>${fmt(r.n-up-down)}</td><td class="down">${fmt(down)}</td></tr>`
 }).join(''))}
 <p>Worker pay is before tax. Companies and rental owners report cash profit after costs. Only companies present at the start are matched. Means use the selected period setting. Counts refer to distinct agents. All nonzero changes count here.</p></section>`
}
function groupSummary(){
 const rows=scopeData.groups.income.map(r=>({...r,s:r.stats.margin})).sort((a,b)=>comparing()?(b.s.meanB-b.s.meanA)-(a.s.meanB-a.s.meanA):b.s.meanA-a.s.meanA)
 const q=r=>comparing()?r.s.meanB-r.s.meanA:r.s.meanA
 const highest=Math.max(0,...rows.map(q)),lowest=Math.min(0,...rows.map(q))
 const span=highest-lowest||1,zero=100*(-lowest)/span
 return `<div class="spread"><h2>${comparing()?'Who benefits most?':'Who has the most left?'}</h2>${detailBtn('budget','Definition')}</div>
 <p>${comparing()?'Change in money left':'Money left'} per resident · ${periodLabel().toLowerCase()} · by starting household income</p>
 <div class="rankBars">${rows.map(r=>`<div><span>${r.label}</span><div class="signedTrack" style="--zero:${zero}%"><i style="background:var(--${q(r)<0?'loss':'gain'});margin-left:${zero+100*Math.min(q(r),0)/span}%;width:${100*Math.abs(q(r))/span}%"></i></div><b>${comparing()?delta(q(r)/unitDiv(),true):readMoney(q(r)/unitDiv())}</b></div>`).join('')}</div>
 <div class="spread"><b>Overall · ${readMoney(q({s:scopeData.all.stats.margin})/unitDiv())}</b><button class="link" onclick="chooser='income';indicator='margin';go(6)">Compare all groups →</button></div>`
}
function impactBreakdown(){
 const subset=key=>scopeData.movement[key+(materialOnly?'Large':'')]
 const up=subset('won'),down=subset('lost')
 if(!up.n&&!down.n)return '<div class="note space">No budget changes meet the selected threshold in this period.</div>'
 const cell=(group,k)=>group.n?delta((k==='total'?group.total:group.parts[k])/(group.n*unitDiv()),true):'—'
 const item=(group,label)=>group.n?`<div><b>${fmt(group.n)} residents ${label}</b>
 <p>${fmt(group.transferChanged)} lived in homes with changed payments and ${fmt(group.payChanged)} in homes with changed wages. These counts can overlap.</p>
 ${fixed?'':`<button class="link" onclick="openHome(${group.example})">Example · Household #${group.example} →</button>`}</div>`:''
 return `<section class="card"><h2>Why did some gain and others lose?</h2>
 <p>Mean contribution per resident · ${periodLabel().toLowerCase()} · ${windowName()}. A lower bill or tax adds money. The two columns follow different residents.</p>
 ${table(['Contribution','Gained · '+fmt(up.n),'Lost · '+fmt(down.n)],Object.entries({...partsOfBudget,total:'Overall change'}).map(([k,t])=>`<tr class="${k==='total'?'picked':''}"><td>${t}</td><td>${cell(up,k)}</td><td>${cell(down,k)}</td></tr>`).join(''))}
 <div class="cols">${item(up,'gained')}${item(down,'lost')}</div>
 <p>Even a targeted payment can shift who buys goods, which firms earn profits and who gets hired later. These entries reconcile the budget. A single row cannot establish the chain of causes. Examples use the middle household by per-person change for each column.</p></section>`
}
function overview(){
 const s=scopeData.all.stats.margin,n=s.n,d=unitDiv(),compare=comparing()
 const assets=scopeData.holdings[branch()]
 const contributions=Object.keys(partsOfBudget)
 const compNames=Object.values(partsOfBudget)
 const drivers=contributions.map((k,i)=>({name:compNames[i],v:(scopeData.components[k][1]-scopeData.components[k][0])*(['taxes','housing','needs'].includes(k)?-1:1)/d})).sort((a,b)=>Math.abs(b.v)-Math.abs(a.v))
 $('#stage').innerHTML=contextTop('Colorado under current rules','')+decisionBanner()+overviewStats()+`
 ${compare?`<div class="spread thresholdNote">${sizeFilter()}<span>Median change · ${delta(s.medianChange/d,true)} per person</span><button class="link" onclick="go(1)">See each month →</button></div>`:''}
 <div class="insightGrid"><section class="card timelinePanel">${timeline()}</section>${outcomeWheel()}</div>
 ${overviewIndicators()}
 <div class="wrap briefLinks"><button class="link" onclick="go(17)">Who benefits? →</button><button class="link" onclick="modal('State balance',fiscalExplanation())">How is the state balance calculated?</button><button class="link" onclick="go(15)">Reports & exports →</button></div>
 <section class="card incomePlot">${groupSummary()}</section>
 ${compare?`<section class="card"><div class="spread"><h2>What changed residents’ budgets?</h2>${detailBtn('budget','Calculation')}</div>
 <p>Contributions to the change across all residents. Lower costs add money back. Higher costs subtract it.</p>
 ${table(['Component','Contribution','Per resident'],drivers.map(r=>`<tr><td>${r.name}</td><td>${delta(r.v,true)}</td><td>${delta(r.v/n,true)}</td></tr>`).join('')+`<tr class="picked"><td><b>Combined change</b></td><td>${delta((s.b-s.a)/d,true)}</td><td>${delta((s.meanB-s.meanA)/d,true)}</td></tr>`)}
 <div class="spread"><span>Gains · ${changeCash(s.gains/d)} &nbsp; Losses · ${changeCash(-s.losses/d)} · all changes</span><button class="link" onclick="go(4)">Inspect an agent →</button></div></section>`:
 `<section class="guideStrip"><div><b>The top 10% of households hold ${pct(assets.assets.cash.top10)} of household cash.</b><p>Explore cash and rental units at the end of ${months[scopeData.hi-1]}, plus company sales for the selected months.</p></div><button onclick="go(9)">Explore ownership →</button></section>`}
 ${compare?impactBreakdown():''}${flowsTable()}${accountTab==='state'?fiscalExplanation():''}${actorTable()}
 <div class="wrap">${fixed?'':`<button class="primary" onclick="go(8)">${compare?'Adjust the proposal':'Test a new rule'} →</button>`}<button onclick="go(7)">Who decides?</button><button onclick="go(1)">Explore the year</button>${detailBtn('sample','Source data')}</div>
 ${compare&&scopeData.lo===run.config.start&&scopeData.hi===12?uncertainty():''}${footer()}`
}
function historyView(){
 const i=branch()
 const k=trendKey,stock=stockKeys.includes(k),cash=k==='debt'||!stock
 const v=run.timelines[i].slice(scopeData.lo-1,scopeData.hi)
 const vals=v.map(r=>r[k]),format=n=>cash?money(n):fmt(n)
 const peak=vals.indexOf(Math.max(...vals)),floor=vals.indexOf(Math.min(...vals))
 $('#stage').innerHTML=contextTop('The year in detail','Select a point to focus on a month. The table shows each month once.',false)+
 `<section class="card">${timeline()}</section>
 <div class="grid3">${kpi('Low · '+months[v[floor].month-1],format(vals[floor]),timelineLabels[k])}${kpi('High · '+months[v[peak].month-1],format(vals[peak]),timelineLabels[k])}${kpi(stock?'Closing value':'Total for selection',format(stock?vals.at(-1):flow(k)),windowName())}</div>
 ${residentHistory()}
 <section class="card"><h2>${timelineLabels[k]} · monthly detail</h2>
 ${table(['Month','Current rules',...(comparing()?['With change','Difference']:[]),'From prior month'],v.map((r,j)=>{
 const base=run.timelines[0][r.month-1][k],last=run.timelines[i][r.month-2]
 return `<tr><td>${months[r.month-1]}</td><td>${format(base)}</td>${comparing()?`<td>${format(r[k])}</td><td>${delta(r[k]-base,cash)}</td>`:''}<td>${last?delta(r[k]-last[k],cash):'—'}</td></tr>`
 }).join(''))}<p>Prior-month changes follow the displayed path. The policy comparison always uses the same calendar month.</p>
 ${comparing()?'<button class="link space" onclick="month=scopeData.hi;go(12)">Play both markets month by month →</button>':''}</section>${footer()}`
}
function openEvidence(key){
 demKey=key||'age';go(11)
}
function rankingPlot(rows,rank,div,compare,cost,caption){
 const values=rows.map(r=>rank(r.s)/div)
 const low=Math.min(0,...values),high=Math.max(0,...values),span=high-low||1
 const zero=-100*low/span
 if(!values.length)return '<div class="note space">No residents qualify for this measure in the selected period.</div>'
 if(values.length===1)return ''
 if(Math.max(...values)===Math.min(...values))return '<div class="note space">All eligible groups have the same value for this selection.</div>'
 const metric={mean:'Mean',median:'Median',total:'Group total'}[groupOrder]
 return `<div class="rankGroup">
 <div class="spread"><h3>${compare?metric+' change':metric} · ${metricLabel[indicator].toLowerCase()}</h3>
 <small>${caption} · ${cost?'Lower is better':'Higher is better'}</small></div>
 <div class="groupPlot">${rows.map((r,i)=>{
 const v=values[i],favorable=(cost?-1:1)*v>0
 const c=!compare&&v>=0?'#4881bc':favorable?'#099883':'#df7556'
 const amount=Math.abs(v)>=10000000?compactCash(v):readMoney(v)
 return `<button class="plotRow" onclick="groupBudget(${r.index})" aria-label="Inspect ${esc(r.label)} · ${amount}">
 <span>${esc(r.label)}${r.s.n<30?' *':''}</span>
 <span class="signedTrack" style="--zero:${zero}%"><i style="background:${c};margin-left:${zero+100*Math.min(v,0)/span}%;width:${100*Math.abs(v)/span}%"></i></span>
 <b>${compare&&v>0?'+':''}${amount}</b></button>`
 }).join('')}</div></div>`
}
function groupView(){
 const compare=comparing(),cost=['taxes','housing','needs'].includes(indicator),sign=cost?-1:1,div=indicator==='funds'?1:unitDiv()
 const caption=indicator==='funds'?'Closing balance':periodLabel()
 const numeric=metric=>groupOrder==='median'?metric['median'+currentSide()]:groupOrder==='total'?metric[comparing()?'b':'a']:metric['mean'+currentSide()]
 const rank=s=>compare?(groupOrder==='total'?s.b-s.a:groupOrder==='median'?s.medianChange:s.meanB-s.meanA):numeric(s)
 const rows=scopeData.groups[chooser].map((r,index)=>({...r,index,s:r.stats[indicator]})).filter(r=>r.s).sort((a,b)=>sign*(rank(b.s)-rank(a.s)))
 const leader=rows.find(r=>r.s.n>=30),worst=rows.filter(r=>r.s.n>=30).at(-1)
 function counts(s){
 const up=materialOnly?s.largeWin:s.won,down=materialOnly?s.largeLoss:s.lost
 return sign>0?[up,down]:[down,up]
 }
 const intro=compare?'Compare the same people before and after the rule change.':'Rank groups under the current rules. Each resident receives an equal share of their home’s budget.'
 const active=scopeData.all.stats[indicator],wage=indicator==='wages'
 $('#stage').innerHTML=contextTop('Outcomes by group',intro,indicator!=='funds')+
 `${cohortLaunch()}<section class="card"><div class="wrap filters"><label>Group by<select aria-label="Group by" onchange="chooser=this.value;groupView()">${options(cuts,chooser)}</select></label>
 <label>Measure<select aria-label="Outcome" onchange="indicator=this.value;groupView()">${options(metricLabel,indicator)}</select></label>
 <label>Rank by<select aria-label="Rank by" onchange="groupOrder=this.value;groupView()">${options({mean:'Mean',median:'Median',total:'Group total'},groupOrder)}</select></label></div>
 ${dimensionGuide(chooser)}${rankingPlot(rows,rank,div,compare,cost,caption)}<div class="leaderPair">${leader&&worst&&leader!==worst&&rank(leader.s)!==rank(worst.s)?`<b>${compare?'Most favorable change':cost?'Lowest cost':'Highest value'} · ${leader.label}</b> &nbsp; ${money(rank(leader.s)/div,2)} &nbsp;&nbsp; ${compare?'Least favorable':cost?'Highest cost':'Lowest value'} · ${worst.label} &nbsp; ${money(rank(worst.s)/div,2)}`:'No distinct ranking among groups with at least 30 observations.'}</div>
 <div class="spread"><h3>${metricLabel[indicator]} · ${caption.toLowerCase()}</h3>
 ${compare?sizeFilter():''}</div>
 ${table(compare?['Group','N','Base mean','New mean','Mean Δ','Median Δ','Total Δ','Gained','Same¹','Lost']:['Group','N','Mean','Median','Total','Above $0','Zero','Below $0'],[...(active?[{label:wage?'Overall · workers':'Overall · residents',s:active,index:-1}]:[]),...rows].map(({label,s,index})=>{
 const [up,down]=counts(s)
 return `<tr class="${s===active?'picked':''}"><td>${index==null?`<b>${label}</b>`:`<button class="link" onclick="groupBudget(${index})">${label} →</button>`}${s.n<30?' *':''}</td><td>${fmt(s.n)}</td><td>${readMoney(s.meanA/div)}</td>
 ${compare?`<td>${readMoney(s.meanB/div)}</td><td>${delta((s.meanB-s.meanA)/div,true,sign)}</td><td>${delta(s.medianChange/div,true,sign)}</td><td>${changeCash((s.b-s.a)/div)}</td><td class="up">${fmt(up)}</td><td>${fmt(s.n-up-down)}</td><td class="down">${fmt(down)}</td>`:
 `<td>${readMoney(s.medianA/div)}</td><td>${compactCash(s.a/div)}</td><td>${fmt(s.aboveA)}</td><td>${fmt(s.n-s.aboveA-s.belowA)}</td><td>${fmt(s.belowA)}</td>`}</tr>`
 }).join(''))}
 <p>Select a group to see its budget breakdown. ${wage?'Workers include one participating adult per eligible home, with zero pay in months without work.':indicator==='benefits'?'Benefits count payments made directly to each eligible resident.':'Amounts are shared equally within each home.'} ${cost?'Lower expenses rank first. ':''}${compare?'Median Δ is the median of individual changes. ¹ Same includes differences below the selected threshold. ':''}* Fewer than 30 observations. Small groups are excluded from the headline.</p>
 <div class="wrap space"><button onclick="exportGroups()">Export selection ↓</button>${detailBtn('budget','Calculation')}</div></section>
 <section class="card"><h2>Work and financial pressure</h2>${table(['Group','Workers','Months with work',...(compare?['Change, pp']:[]),'Residents in shortfall',...(compare?['Change, pp']:[])],[{...scopeData.all,label:'Overall'},...scopeData.groups[chooser]].map(r=>`<tr><td>${r.label}</td><td>${fmt(r.workers)}</td><td>${pct(r['jobs'+currentSide()])}</td>${compare?'<td>'+(r.workers?delta(r.jobsB-r.jobsA):'—')+'</td>':''}<td>${pct(100*r['short'+currentSide()]/r.n)}</td>${compare?'<td>'+delta((r.shortB-r.shortA)*100/r.n,false,-1)+'</td>':''}</tr>`).join(''))}
 <p>Employment covers participating worker-months. Shortfalls count residents exposed to unpaid bills or an unpurchased basket at least once. Changes are in percentage points.</p></section>
 <section class="card"><h3>What do the underlying surveys say?</h3><p>Observed Colorado data and separate sensitivity analyses use different populations. Open a source to see how each group was defined.</p>
 <div class="wrap space"><button onclick="openEvidence('age')">Survey evidence</button><button onclick="openEvidence('gender')">Gender</button><button onclick="openEvidence('tone')">Skin tone bounds</button>
 ${compare?'<button onclick="go(0)">Household detail · implementation to Dec</button>':''}</div></section>${footer()}`
}
function exportGroups(){
 const heading=['from','through','group','label','measure','unit','N','base_mean','base_median','base_total',...(comparing()?['bill_mean','bill_median','bill_total','median_change','gained','lost','threshold_usd']:[])]
 const div=indicator==='funds'?1:unitDiv()
 const rows=[{...scopeData.all,label:'Overall'},...scopeData.groups[chooser]].filter(r=>r.stats[indicator]).map(r=>{
  const s=r.stats[indicator],f=v=>(v/div/100).toFixed(2),u=materialOnly?s.largeWin:s.won,d=materialOnly?s.largeLoss:s.lost,cost=['housing','taxes','needs'].includes(indicator)
  return [scopeData.lo,scopeData.hi,chooser,r.label,indicator,indicator==='funds'?'closing_USD':intervalType+'_USD',s.n,f(s.meanA),f(s.medianA),f(s.a),...(comparing()?[f(s.meanB),f(s.medianB),f(s.b),f(s.medianChange),cost?d:u,cost?u:d,materialOnly?100:0]:[])]
 })
 const text=[heading,...rows].map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+text],{type:'text/csv;charset=utf-8'}))
 a.download='CO-2026-'+scopeData.lo+'-'+scopeData.hi+'-'+chooser+'-'+indicator+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function assetChoice(key){assetKey=key;wealthView()}
function shareChoice(key){shareCut=key;wealthView()}
function wealthView(){
 const [a,b]=scopeData.holdings,h=scopeData.holdings[branch()],k=assetKey,obj=h.assets[k]
 const amount=x=>k==='units'?fmt(x):compactCash(x)
 const labels={residents:'Household cash',business:'Company operating capital',owners:'Rental owner proceeds',state:'State treasury',fund:'Leave fund',escrow:'Tenant deposits held in escrow'}
 const legend={cash:'Money held by households, excluding refundable deposits. Household debt is shown separately.',capital:'Opening operating capital plus retained cash profits. Companies with negative balances contribute zero to the share calculation.',units:'Units controlled by each simulated rental operator, including vacancies. Units are a physical count. No property values are assumed.',sales:'Share of consumer transactions in dollars, before sales tax. Sales are a flow over the selected months.'}
 const cuts={top1:'Top 1%',top10:'Top 10%',top50:'Top 50%'}
 $('#stage').innerHTML=contextTop('Who holds the assets?','Compare cash balances and the distribution of rental units. The model does not value property, shares or public infrastructure.',false)+
 `<div class="grid4">${Object.entries(assetNames).map(([key,title])=>kpi(title,pct(h.assets[key].top10),'Held by the top 10% · '+(key==='sales'?'period sales':'period end'))).join('')}</div>
 <section class="card"><div class="spread"><h2>Concentration</h2>${pills(cuts,shareCut,'shareChoice')}</div><div class="space">${pills(assetNames,assetKey,'assetChoice')}</div>
 <div class="shareBig">${pct(obj[shareCut])}</div>
 <p>${cuts[shareCut]} · ${fmt(Math.ceil(obj.n*({top1:.01,top10:.1,top50:.5})[shareCut]))} of ${fmt(obj.n)} holders · ${amount(obj.total)} in total</p>
 <div class="bar thick"><i class="gain" style="width:${obj[shareCut]||0}%"></i><i class="same" style="flex:1"></i></div><p>${legend[k]} Gini · ${obj.gini==null?'—':obj.gini.toFixed(3)}. Zero means equal shares. Values near one indicate concentration.</p>
 ${comparing()?`<div class="note space">Current rules · ${pct(a.assets[k][shareCut])} &nbsp; With change · ${pct(b.assets[k][shareCut])} &nbsp; ${a.assets[k][shareCut]==null||b.assets[k][shareCut]==null?'':fmt(b.assets[k][shareCut]-a.assets[k][shareCut])+' percentage points'}. Each path ranks its own holders.</div>`:''}
 ${table(['Largest holders','Amount','Share'],obj.leaders.map(r=>`<tr><td>${r.id[0]==='H'&&!fixed?`<button class="link" onclick="openHome(${+r.id.slice(1)})">${agentName(r.id)} →</button>`:agentName(r.id)}</td><td>${amount(r.value)}</td><td>${pct(r.share)}</td></tr>`).join(''))}
 <p>Numbers distinguish simulated agents of the same type. Open a household to see its journal. Top fractions round the holder count up. Ties follow the agent ID. A dash means no positive balance.</p>
 <div class="wrap spacer"><button class="link" onclick="go(17)">Household stakes →</button>${detailBtn('owners','Why this many rental owners?')}${detailBtn('cash','Asset definitions')}</div></section>
 <section class="card"><h2>Who controls available funds in ${months[scopeData.hi-1]}?</h2>
 <p>These are positive closing balances. Residents and companies start with money. State and rental owner accounts begin at zero in January. The balances do not measure total wealth or political power.</p>
 ${table(['Account','Current rules',...(comparing()?['With change','Difference']:[]),'Share'],Object.entries(labels).map(([key,t])=>`<tr><td>${t}</td><td>${compactCash(a.pools[key].amount)}</td>${comparing()?`<td>${compactCash(b.pools[key].amount)}</td><td>${changeCash(b.pools[key].amount-a.pools[key].amount)}</td>`:''}<td>${pct(h.pools[key].share)}</td></tr>`).join(''))}
 <div class="note space">Positive balances · ${compactCash(h.total)}. Separately, unpaid household obligations total ${compactCash(h.debt)}. Negative operating and government balances total ${compactCash(h.deficits)}. The balances carry forward from January even when you select a shorter window.</div>
 <button onclick="go(7)">Who can approve a law? →</button></section>${footer()}`
}
function openHome(id){chosen=id;caseData=null;go(4)}
function baseCase(h,a,m,ledger,narrative){
 const x=a[m]
 $('#case').innerHTML=`<article class="card"><h2>Household #${h.id} · ${h.tenure} · ${h.income}</h2><p>${h.labor} · ${h.size} people · ${h.district} district</p>
 ${table(['Month','Employer','Take-home','Money left','Cash','Debt'],a.slice(scopeData.lo-1,scopeData.hi).map(r=>{const i=r.month-1;return `<tr class="${m===i?'picked':''}"><td><button class="link" onclick="caseMonth=${i+1};showCase()">${months[i]}</button></td><td>${r.job<0?'—':'Employer #'+(r.job+1)}</td><td>${money(r.disposable,2)}</td><td>${money(r.margin,2)}</td><td>${money(r.cash,2)}</td><td>${money(r.debt,2)}</td></tr>`}).join(''))}</article>
 ${agentRecord(h,x,x)}<section class="card"><h2>${months[m]} · Current rules</h2><p>${narrative(x)}</p>
 ${table(['Payment or balance','USD'],Object.entries(ledger).map(([k,t])=>`<tr><td>${t}</td><td>${money(x[k],2)}</td></tr>`).join(''))}${detailBtn('budget')}</section>`
}
