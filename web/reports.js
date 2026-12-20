// Monthly indicators. All monetary values remain cents until display.
const indexSubjects={
 living:['Purchasing power',['real','prices','basket','capacity','income']],
 stability:['Stability',['stability','working','served','debtFree','firms']],
 choice:['Economic choice',['choice','jobs2','shops2','leases2']],
 finances:['Household finances',['net','freedom','housing','transfers','debt']]
}
const indexSpecs={
 real:['Real take-home income','$','Per resident, in January basket prices','Take-home income per resident divided by the basket index, multiplied by 100. An increase means residents can afford more of this product on average, before other expenses.'],
 prices:['Basket price index','index','Current rules in Jan 2026 = 100','100 × the current basket cost divided by its January cost under current rules. Both paths use the same starting price. A reading of 105 means the modeled item costs 5% more.'],
 basket:['Price after tax','$','One standard retail basket','Average amount paid for one nonfood basket, including sales tax, within each district. Districts retain their starting share of households. If a district has no purchases, the month is unavailable.'],
 capacity:['Baskets per person','×','Per resident, before other expenses','Average take-home income divided by the basket price. This is hypothetical buying capacity. Each household can actually buy at most one basket each month.'],
 income:['Take-home income','$','Per resident, current dollars','Household pay plus external income and modeled transfers, less personal tax and employee premiums, divided by the resident count.'],
 net:['Money left','$','Per resident, after expenses','Take-home income less expenses when due. Missing purchases still count at the reference price. A negative margin indicates a funding gap.'],
 freedom:['Free budget share','%','Share of take-home resources','100 × total money left after required expenses divided by total take-home income. This can fall below zero. Savings, credit and decisions about how to use the balance are outside the ratio.'],
 housing:['Housing burden','%','Share of take-home resources','Lease rent billed, new late fees and other housing expenses divided by total take-home income. The numerator includes both renters and owners.'],
 transfers:['Direct payments','$','Per resident, before sharing','State payments to residents, children, seniors and eligible workers divided by all residents. Employer credits are separate.'],
 debt:['Unpaid bills','$','Per resident at month end','Unsettled household bills, rent arrears and late fees divided by residents at month end. This excludes mortgages and financial loans.'],
 stability:['System stability','score','Continuity of work, trade, payments and firms','Weighted mean of the employment, purchase completion, debt-free household and original firm survival rates. It measures the fraction of activity sustained. Inspect the weakest month and the spread across months to judge volatility.'],
 working:['Work participation','%','Of modeled job seekers placed','Employed focal workers divided by the fixed pool of labor-market participants. One participating adult at most per home.'],
 served:['Purchases completed','%','Of households buying the basket','Households matched to a store divided by all households. Both affordability and available supply can limit access.'],
 debtFree:['Bills covered','%','Of households without unpaid bills','Share of households ending the month without unpaid bills, lease balances or late charges. Buying the retail basket is measured separately.'],
 firms:['Firm survival','%','Of original companies still open','Original firms operating at the end of the month divided by their January count. New entrants do not replace failed firms in this rate.'],
 choice:['Economic choice','score','Access to multiple feasible offers','A narrow economic freedom proxy. Weighted average of participants with two or more acceptable employers and households with two or more affordable stores. It measures options before allocation. Legal rights, trade and monetary institutions are outside this model.'],
 jobs2:['Choice of employer','%','Of job seekers with 2+ options','Share of participants with at least two acceptable employers with capacity in their sampled search. The employer can still select another worker.'],
 shops2:['Choice of store','%','Of households with 2+ options','Share of households with at least two affordable retailers with capacity after bills are settled, before checkout competition.'],
 leases2:['Choice of rental','%','Of applicants with 2+ options','Share of renter applicants with at least two affordable, eligible listings with vacancies. Only households seeking a lease count. Excluded from the composite because the population changes each month.']
}
const weightsByIndex={stability:{working:1,served:1,debtFree:1,firms:1},choice:{jobs2:1,shops2:1}}
let reportTopic='living',reportMeasure='real',reportPoint=0,reportTable=false
const meanDefined=values=>values.length&&values.every(Number.isFinite)?values.reduce((s,n)=>s+n,0)/values.length:null
function composite(row,weights){
 const use=Object.entries(weights).filter(([k,w])=>w>0)
 if(!use.length||use.some(([k])=>!Number.isFinite(row[k])))return null
 return use.reduce((s,[k,w])=>s+row[k]*w,0)/use.reduce((s,[k,w])=>s+w,0)
}
function indexValue(key,row){return weightsByIndex[key]?composite(row,weightsByIndex[key]):row[key]}
function indexRows(key,side=branch()){
 return run.indicators[side].slice(scopeData.lo-1,scopeData.hi).map(r=>indexValue(key,r))
}
function negligible(key,v){return Number.isFinite(v)&&Math.abs(v)<(indexSpecs[key][1]==='$' ? .5 : .005)}
function formatIndex(key,v,diff=false){
 if(!Number.isFinite(v))return '—'
 if(negligible(key,v))v=0
 const unit=indexSpecs[key][1],sign=diff&&v>0?'+':''
 if(unit==='$')return sign+money(v,2)
 const label={'%':diff?' pp':'%',score:diff?' pts':' / 100',index:diff?' pts':'','×':'×'}[unit]
 return sign+Number(v).toLocaleString('en-US',{maximumFractionDigits:2})+label
}
function indexStats(key){
 const series=indexRows(key),base=indexRows(key,0),last=series.at(-1),first=series[0],ref=comparing()?base.at(-1):series.length>1?first:null
 const delta=Number.isFinite(ref)&&Number.isFinite(last)?last-ref:null
 return {series,base,first,last,ref,delta}
}
function spark(values){
 const clean=values.filter(Number.isFinite)
 if(clean.length<2)return ''
 const low=Math.min(...clean),high=Math.max(...clean)
 const x=i=>i*128/(values.length-1),y=v=>high===low?16:28-24*(v-low)/(high-low)
 let d=''
 values.forEach((v,i)=>{if(Number.isFinite(v))d+=(Number.isFinite(values[i-1])?'L':'M')+x(i)+' '+y(v)})
 return `<svg viewBox="-1 0 131 32" preserveAspectRatio="none" class="spark" aria-hidden="true">${clean.length===values.length?`<path d="${d} L128 32H0Z" fill="currentColor" opacity=".065"/>`:''}<path vector-effect="non-scaling-stroke" d="${d}" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>`
}
function indexCards(keys,overview=false){
 const reference=comparing()?'vs current rules':periodsCount()>1?'vs '+months[scopeData.lo-1]:'single month'
 return `<div class="indicatorCards ${keys.length===4?'four':''}">${keys.map(k=>{
 const s=indexStats(k),isOn=!overview&&reportMeasure===k,flat=negligible(k,s.delta)
 return `<button class="indexTile ${isOn?'isOn':''}" aria-pressed="${isOn}" onclick="selectIndicator('${k}')">
 <span class="indicatorName">${indexSpecs[k][0]}</span><b>${formatIndex(k,s.last)}</b>
 <small>${s.delta==null?(periodsCount()===1&&!comparing()?'Monthly value':'Unavailable'):`${flat?'No change':formatIndex(k,s.delta,true)} ${reference}`}</small>${spark(s.series)}</button>`
 }).join('')}</div>`
}
function overviewIndicators(){
 return `<section class="summaryShelf"><div class="spread"><div><div class="eyebrow">Economic indicators · ${months[scopeData.hi-1]} 2026</div><h2>Prices, buying power & stability</h2></div>
 <button class="link" onclick="go(15)">Open report →</button></div>
 ${indexCards(['prices','real','choice','stability'],true)}
 <p>Latest month in the selection. Prices cover one modeled retail basket. Select a measure to see the series and calculation.</p></section>`
}
function selectIndicator(k){
 reportMeasure=k;reportPoint=0
 reportTopic=Object.keys(indexSubjects).find(t=>indexSubjects[t][1].includes(k))
 if(page!==15)go(15);else indicatorView()
}
function chooseSubject(t){reportTable=false;selectIndicator(indexSubjects[t][1][0])}
function focusMonth(m){
 reportPoint=m
 const box=$('#reportPlot')
 if(box)box.innerHTML=plotPanel(reportMeasure)
}
function reportGraph(k,base,values,lo,active,compare,staticView=false){
 const N=values.length,numbers=(compare?[...values,...base]:values).filter(Number.isFinite)
 if(!numbers.length)return '<p>No observations for this interval.</p>'
 let min=Math.min(...numbers),max=Math.max(...numbers)
 const diff=max-min,pad=diff ? .14*diff : Math.max(indexSpecs[k][1]==='$'?100:1,Math.abs(max)*.02)
 min=min-pad;max=max+pad
 if(min<0&&Math.min(...numbers)>=0)min=0
 if(['score','%'].includes(indexSpecs[k][1])&&max>100&&Math.max(...numbers)<=100)max=100
 const x=i=>N===1?408:85+i*642/(N-1),y=v=>197-(v-min)/(max-min)*160
 const label=v=>{
 const unit=indexSpecs[k][1],n=unit==='$'?v/100:v,span=(max-min)/(unit==='$'?100:1)
 const digits=span<.04?4:span<.4?3:span<40?2:span<400?1:0
 return (unit==='$'?'$':'')+n.toLocaleString('en-US',{maximumFractionDigits:digits})+(unit==='%'?'%':'')
 }
 let svg=`<svg class="indexPlot" viewBox="-22 0 782 242" role="group" aria-label="${indexSpecs[k][0]} by month">
 `
 for(let j=0;j<=4;j++){
 const v=min+(max-min)*j/4
 svg+=`<path d="M75 ${y(v)}H743" stroke="#d7e2e7" stroke-dasharray="3 4"/><text x="66" y="${y(v)+4}" text-anchor="end">${label(v)}</text>`
 }
 if(compare&&run.config.start>=lo&&run.config.start<lo+N){
 const q=x(run.config.start-lo)
 svg+=`<path d="M${q} 25V197" stroke="#ae743f" stroke-dasharray="5 5"/><text class="effective" x="${Math.min(q+4,615)}" y="16">Law · ${months[run.config.start-1]} 1</text>`
 }
 if(values.every(Number.isFinite)&&N>1)svg+=`<path d="M85 197 L${values.map((v,i)=>x(i)+' '+y(v)).join(' L')} L727 197Z" fill="#128c83" fill-opacity=".075"/>`
 function curve(list,color,style){
 let d=''
 list.forEach((v,i)=>{if(Number.isFinite(v))d+=(Number.isFinite(list[i-1])?'L':'M')+x(i)+' '+y(v)})
 return `<path d="${d}" fill="none" stroke="${color}" stroke-width="3" stroke-linejoin="round" ${style}/>`
 }
 if(compare)svg+=curve(base,'#536c9a','stroke-dasharray="6 6"')
 svg+=curve(values,'#007669','')
 for(let i=0;i<N;i++){
 const v=values[i],a=base[i],month=months[i+lo-1],on=i===active
 const title=month+' · '+(compare?formatIndex(k,a)+' → ':'')+formatIndex(k,v)
 if(on)svg+=`<path d="M${x(i)} 28V203" stroke="#97adb5"/>`
 svg+=`<g ${staticView?'':`tabindex="0" role="button" class="chartPoint" aria-label="${esc(title)}" onclick="focusMonth(${i+lo})" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();focusMonth(${i+lo})}"`}><title>${esc(title)}</title>
 ${compare&&Number.isFinite(a)?`<rect x="${x(i)-3}" y="${y(a)-3}" width="6" height="6" fill="#536c9a"/>`:''}
 ${Number.isFinite(v)?`<circle cx="${x(i)}" cy="${y(v)}" r="${on?6:3.8}" fill="${on?'#006c61':'white'}" stroke="#007669" stroke-width="2.2"/>`:''}
 <text x="${x(i)}" y="226" text-anchor="middle" class="${on?'activeTick':''}">${month}</text><rect x="${x(i)-24}" y="22" width="48" height="211" fill="transparent"/></g>`
 }
 return svg+'</svg>'
}
function reportSeriesTable(k,keys=[k]){
 const cols=keys.flatMap(key=>{const label=indexSpecs[key][0];return comparing()?[label+' · current',label+' · policy','Difference']:[label]})
 const rows=indexRows(k).map((_,i)=>{
 const num=scopeData.lo+i
 return `<tr><td>${months[num-1]} 2026</td>${keys.map(key=>{
 const a=indexValue(key,run.indicators[0][num-1]),b=indexValue(key,run.indicators[branch()][num-1])
 return (comparing()?`<td>${formatIndex(key,a)}</td>`:'')+`<td>${formatIndex(key,b)}</td>`+(comparing()?`<td>${formatIndex(key,Number.isFinite(b)&&Number.isFinite(a)?b-a:null,true)}</td>`:'')
 }).join('')}</tr>`
 }).join('')
 return table(['Month',...cols],rows)
}
function plotPanel(k,staticView=false){
 const s=indexStats(k),compare=comparing()
 const m=staticView||reportPoint<scopeData.lo||reportPoint>scopeData.hi?scopeData.hi:reportPoint
 const i=m-scopeData.lo,a=s.base[i],b=s.series[i],d=Number.isFinite(b)&&Number.isFinite(a)?b-a:null
 const valid=s.series.filter(Number.isFinite),min=Math.min(...valid),max=Math.max(...valid)
 const average=meanDefined(s.series)
 const at=run.indicators[branch()][m-1]
 const [title,unit,sub]=indexSpecs[k]
 return `<div class="spread"><div><h2>${title}</h2><p>${sub} · ${windowName()}</p></div>
 ${staticView?'':`<div class="tabs"><button class="${reportTable?'':'current'}" onclick="reportTable=false;focusMonth(${m})">Chart</button><button class="${reportTable?'current':''}" onclick="reportTable=true;focusMonth(${m})">Data</button></div>`}</div>
 <div class="reading"><b>${months[m-1]}</b><span class="lineA">${compare?'Current rules · '+formatIndex(k,a):''}</span><span class="lineB">${compare?'Policy · ':''}${formatIndex(k,b)}</span>${compare?`<span>Difference · ${formatIndex(k,d,true)}</span>`:''}
 ${k==='leases2'?`<span>${fmt(at.seekers)} applicants</span>`:k==='basket'||k==='prices'?`<span>${fmt(at.transactions)} purchases</span>`:''}</div>
 ${reportTable&&!staticView?reportSeriesTable(k):reportGraph(k,s.base,s.series,scopeData.lo,i,compare,staticView)}
 ${valid.length?`<div class="plotFoot"><div><small>Lowest · ${months[scopeData.lo-1+s.series.indexOf(min)]}</small><b>${formatIndex(k,min)}</b></div><div><small>Monthly average</small><b>${formatIndex(k,average)}</b></div><div><small>Highest · ${months[scopeData.lo-1+s.series.indexOf(max)]}</small><b>${formatIndex(k,max)}</b></div></div>`:'<p>No eligible records in this period.</p>'}
 <p class="chartNote">${!staticView&&!reportTable?'Choose a point to read a month. ':''}${compare?'Range statistics describe the policy path. ':''}${valid.length<s.series.length?'Missing months prevent a full-period average. ':''}${indexSpecs[k][3]}</p>`
}
function setIndexWeight(key,field,n){
 const w=weightsByIndex[key]
 if(!Object.hasOwn(w,field)||!Number.isInteger(n)||n<0||n>5)return
 if(n===0&&!Object.keys(w).some(k=>k!==field&&w[k]>0)){toast('Keep at least one component active.');return indicatorView()}
 w[field]=n;indicatorView()
}
function resetIndex(key){for(const k in weightsByIndex[key])weightsByIndex[key][k]=1;indicatorView()}
function compositePanel(key,staticView=false){
 const w=weightsByIndex[key],total=Object.values(w).reduce((a,b)=>a+b,0)
 const r=run.indicators[branch()][scopeData.hi-1]
 const defaultValue=composite(r,Object.fromEntries(Object.keys(w).map(k=>[k,1])))
 const selected=composite(r,w)
 return `<section class="card components"><div class="spread"><h2>Inside the ${key==='choice'?'choice':'stability'} score</h2>
 ${staticView?badge('Model assumptions',true):`<button class="link" onclick="resetIndex('${key}')">Equal weights</button>`}</div>
 <p>${months[scopeData.hi-1]} 2026 · Weighted mean, 0 to 100. Equal weights give ${formatIndex(key,defaultValue)}. Selected weights give ${formatIndex(key,selected)}. Weights only change the report.</p>
 ${Object.entries(w).map(([field,n])=>{
 const a=r[field],z=100*n/total
 return `<div class="componentLine"><div><b>${indexSpecs[field][0]}</b><small>${indexSpecs[field][2]}</small></div>
 <div><b>${pct(a)}</b><div class="hbar"><i style="width:${a||0}%"></i></div></div>
 <div>${staticView?'':`<input aria-label="${indexSpecs[field][0]} weight" type="range" min="0" max="5" step="1" value="${n}" oninput="this.nextElementSibling.textContent='Weight '+this.value" onchange="setIndexWeight('${key}','${field}',+this.value)">`}<small>${pct(z)} weight</small></div>
 <b>${a==null?'—':fmt(a*z/100)+' pts'}</b></div>`
 }).join('')}
 <p>${key==='choice'?'The model observes potential employers and stores. Rental alternatives are reported separately for movers. This local score covers only part of economic freedom.':'High average stability can coexist with a weak component. An open firm may still be unprofitable. The series describes simulated operations and cannot predict a crisis.'}</p></section>`
}

function fiscalRows(side){
 const amount=k=>flow(k,side)
 const taxes=amount('income_tax')+amount('corporate_tax')+amount('sales_tax')
 return [taxes,-amount('benefits'),-amount('credits')-(run.industry?amount('procurement')+amount('public_interest'):0),amount('treasury')]
}
function exactRow(label,a,b){
 return `<tr><td>${label}</td><td>${money(a,2)}</td>${comparing()?`<td>${money(b,2)}</td><td>${formatIndex('net',b-a,true)}</td>`:''}</tr>`
}
function reportAccounts(){
 const flows={net:'Residents · after expenses',payroll:'Workers · gross pay',company_profit:'Companies · cash profit',rental_profit:'Rental owners · cash profit',treasury:'State · net receipts'}
 const movements=Object.entries(flows).map(([k,label])=>({label,a:flow(k,0),b:flow(k,1)}))
 const up=movements.filter(r=>r.b>r.a).length,down=movements.filter(r=>r.b<r.a).length
 const movementsNote=up===5?'All five totals rise.':down===5?'All five totals fall.':!up&&!down?'The five totals are unchanged.':`Higher totals · ${up}. Lower totals · ${down}. Unchanged · ${5-up-down}.`
 const use=comparing(),assets=scopeData.holdings[branch()].assets
 const gains=scopeData.movement.won,losses=scopeData.movement.lost
 const named=[['wages','Worker pay'],['benefits','Payments shared at home'],['other_income','Other earnings'],['owner_pay','Owner payments'],['profit_pay','Employee profit share'],['taxes','Taxes and premiums'],['housing','Housing costs'],['needs','Other expenses']]
 const per=(x,v)=>x.n?formatIndex('net',v/x.n,true):'—'
 const sources=(x,sign)=>{
 if(!x.n)return ''
 const [k,t]=named.slice().sort(([a],[b])=>sign*(x.parts[b]-x.parts[a]))[0]
 return `<div><small>${sign===1?'Largest positive item for gainers':'Largest negative item for losers'}</small><b>${t} · ${per(x,x.parts[k])}</b></div>`
 }
 const split=use&&(gains.n||losses.n)?`<section class="card incidence"><h2>Why do residents gain or lose?</h2>
 <p>Mean contribution per resident over ${windowName()}. A positive entry adds to the budget, including when a cost falls.</p>
 <div class="driverPair">${sources(gains,1)}${sources(losses,-1)}</div>
 ${table(['Budget item','Gained · '+fmt(gains.n),'Lost · '+fmt(losses.n)],named.map(([k,t])=>`<tr><td>${t}</td><td>${per(gains,gains.parts[k])}</td><td>${per(losses,losses.parts[k])}</td></tr>`).join('')+`<tr class="picked"><td>Mean change</td><td>${per(gains,gains.total)}</td><td>${per(losses,losses.total)}</td></tr>`)}
 <p>Money is shared equally at home. The rows explain the accounting difference. Other changes in the market can affect the same items. Rounding can affect the last cent.</p></section>`:''
 return split+`<section class="card incidence"><div class="spread"><h2>Who receives the money?</h2>${badge(windowName())}</div>
 <p>${use?movementsNote+' ':''}These totals overlap. Gross pay also enters household budgets. Profit is cash remaining after modeled costs.</p>
 ${numbersTable('Period totals',movements.map(r=>exactRow(r.label,r.a,r.b)))}
 <h3>Who holds the assets in ${months[scopeData.hi-1]}?</h3>
 <p>The largest 10% of holders in each market own <b>${pct(assets.cash.top10)}</b> of household cash, <b>${pct(assets.capital.top10)}</b> of company operating capital and <b>${pct(assets.units.top10)}</b> of rental units. Each ranking uses its own holders. The ownership register assigns synthetic household stakes. Property values are outside the model.</p></section>`
}
function fiscalExplanation(){
 const a=fiscalRows(0),b=fiscalRows(1),active=branch()?b:a
 const names=['Tax receipts','Resident payments',run.industry?'Credits, grants, orders & interest':'Employer credits & grants','Net state balance']
 const residual=active[0]+active[1]+active[2]-active[3]
 return `<section class="card balanceSheet"><div class="spread"><h2>How the state balance adds up</h2>${badge(windowName())}</div>
 <p>The treasury collects personal, corporate and retail sales tax. Resident payments and business grants reduce its balance.</p>
 ${numbersTable('Period totals',names.map((n,i)=>exactRow(i===3?'<b>'+n+'</b>':n,a[i],b[i])))}
 <div class="balanceFormula">${money(active[0],2)} − ${money(-active[1],2)} − ${money(-active[2],2)} = <b>${money(active[3],2)}</b></div>
 <p>Reconciliation error · ${money(residual,2)}. The leave fund is separate. This partial budget omits most state services and opening reserves. A surplus can coincide with a loss for residents.</p></section>`
}
function indicatorHeadline(k){
 const {last,delta}=indexStats(k),title=indexSpecs[k][0]
 if(!Number.isFinite(last))return title+' is unavailable in '+months[scopeData.hi-1]+'.'
 if(delta==null)return title+' in '+months[scopeData.hi-1]+' · '+formatIndex(k,last)
 const equality=negligible(k,delta)
 const when=comparing()?'under the proposal in '+months[scopeData.hi-1]+' compared with current rules':'from '+months[scopeData.lo-1]+' to '+months[scopeData.hi-1]
 return title+' '+(equality?'shows no change at displayed precision':(delta>0?'is higher by ':'is lower by ')+formatIndex(k,Math.abs(delta),true).replace(/^\+/,''))+' '+when+'.'
}
function reportContext(){
 const w=scopeData.all.stats.margin,n=w.n
 const vals=comparing()?[['Gained',w.won,'#007669'],['Unchanged',n-w.won-w.lost,'#b5cbd6'],['Lost',w.lost,'#c0643a']]:[['Above expenses',w.aboveA,'#007669'],['Break even',n-w.aboveA-w.belowA,'#b5cbd6'],['Below expenses',w.belowA,'#c0643a']]
 const sum=comparing()?w.meanB-w.meanA:w.meanA
 return `<section class="card distribution"><div class="spread"><div><div class="eyebrow">Distribution · ${windowName()}</div><h2>${comparing()?'How many residents gain?':'Who covers expenses?'}</h2></div><b>${comparing()?'Mean change':'Mean margin'} · ${money(sum,2)} per resident</b></div>
 <div class="shares">${vals.map(([name,count,color])=>`<i style="background:${color};width:${100*count/n}%"></i>`).join('')}</div>
 <div class="shareLabels">${vals.map(([name,count,color])=>`<div><span><i class="swatch" style="background:${color}"></i>${name}</span><b>${fmt(count)} <small>${pct(100*count/n)}</small></b></div>`).join('')}</div>
 <p>Each of the ${fmt(n)} residents counts once for this period. Budget margin includes required expenses whether or not a bill was paid. ${comparing()?'All nonzero changes count here. A gain means a larger margin than under current rules, even if the person still has a deficit.':'Above expenses means the share of income exceeds the share of costs.'}</p></section>`
}
function reportDetails(){
 const a=run.config
 return `<section class="card sources"><h2>Scope & reproducibility</h2><p>Colorado · 2026 · ${fmt(a.households)} synthetic households · seed ${a.seed} · ${comparing()?'policy effective '+months[a.start-1]+' 1':'current rules'} · maximum accounting error ${money(run.max_error,2)}.</p>
 <p>Owner payout · ${a.payout}% / Ownership · ${marketOptions.ownership_model[2][a.ownership_model]} / Behavior · ${marketOptions.behavior_model[2][a.behavior_model]}. ${agentAssumptions(a)} Hiring · ${hiringChoices[a.hiring_model||0]} / Shopping · ${shopChoices[a.shop_model||0]} / Renting · ${rentChoices[a.lease_model||0]}. Accounts use the entire selected period. Index cards show the final month and each plotted observation is monthly.</p>
 <p>The real income calculation follows the approach of <a target="_blank" rel="noopener" href="https://www.bls.gov/cpi/factsheets/income.htm">BLS on constant-dollar income</a> applied to one simulated nonfood product. It cannot measure statewide inflation. Weights are modeling choices. See the <a target="_blank" rel="noopener" href="https://www.oecd.org/content/dam/oecd/en/publications/reports/2008/08/handbook-on-constructing-composite-indicators-methodology-and-user-guide_g1gh9301/9789264043466-en.pdf">OECD composite indicator handbook</a>. A national <a target="_blank" rel="noopener" href="https://www.fraserinstitute.org/sites/default/files/2026-11/economic-freedom-of-the-world-2026.pdf">economic freedom index</a> covers broader institutions.</p>
 <p>Population based on <a href="https://www.census.gov/programs-surveys/acs/microdata/access.2024.html" target="_blank" rel="noopener">2024 ACS public files</a>. Laws from the <a target="_blank" rel="noopener" href="${esc(data.statute_source)}">2026 Colorado law library</a>. Conditional scenarios with synthetic behavior. Historical checks cover contract rent only. The effects of this policy have no historical validation.</p></section>`
}
function reportTools(){
 return `<div class="reportTools"><button onclick="exportBrief()">${icon('export',15)} Save report</button><button onclick="exportMeasures()">${icon(15,15)} CSV</button><button onclick="printReport()">${icon('print',15)} Print / PDF</button></div>`
}
function reportPolicy(){
 if(!comparing())return ''
 return `<section class="card"><h2>Proposal · from ${months[run.config.start-1]} 1, 2026</h2>${Object.entries(changes(run.policy)).map(([k,v])=>`<p>${data.rules[k].label} · ${valueLabel(k,data.base[k])} → <b>${valueLabel(k,v)}</b></p>`).join('')}${codeBox(run.program)}</section>`
}
function reportSnapshot(){
 const keys=[reportMeasure,...Object.values(indexSubjects).map(s=>s[1][0]).filter(k=>k!==reportMeasure)]
 return `<div class="printCover regionHero">${alpineArt}<div class="regionIntro">
 <div class="eyebrow">PolicyLab &nbsp; / &nbsp; Colorado</div>
 <h1>Economic report</h1><p>${windowName()} · ${comparing()?'Proposed law vs current rules':'Current rules'}</p>
 <small>${fmt(scopeData.all.n)} simulated residents · Seed ${run.config.seed}</small></div></div>
 ${reportPolicy()}${decisionRecord?.serial===data.serial&&(!hasLaw()||comparing())?`<p class="note space">Decision · ${decisionRecord.v.pass?'Effective':'Blocked'} · ${decisionRecord.v.decider}</p>`:''}
 ${reportContext()}${reportAccounts()}${fiscalExplanation()}
 ${keys.map(k=>`<section class="card paperChart"><h3>${indicatorHeadline(k)}</h3>${plotPanel(k,true)}</section>${weightsByIndex[k]?compositePanel(k,true):''}`).join('')}
 <section class="card"><h2>Resident budgets by starting income</h2>
 ${table(['Starting income','Residents','Mean margin',...(comparing()?['Policy margin','Gained','Lost']:[])],[scopeData.all,...scopeData.groups.income].map(row=>{
 const s=row.stats.margin
 return `<tr class="${row===scopeData.all?'picked':''}"><td>${esc(row.label)}</td><td>${fmt(row.n)}</td><td>${money(s.meanA,2)}</td>${comparing()?`<td>${money(s.meanB,2)}</td><td>${fmt(s.won)}</td><td>${fmt(s.lost)}</td>`:''}</tr>`
 }).join(''))}</section>${cohortForPrint()}${reportDetails()}`
}
function documentReport(css){
 return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Colorado · ${windowName()} · PolicyLab</title><style>${css}</style></head>
 <body class="reportPaper"><main id="printRoot">${reportSnapshot()}</main></body></html>`
}
function fileTag(){return 'Colorado-2026-'+scopeData.lo+'-'+scopeData.hi+(comparing()?'-comparison':'-baseline')}
async function exportBrief(){
 if(cohortActive()&&!currentCohort()){await loadCohort();if(!currentCohort())return toast("Wait for the selected group to finish loading.")}
 saveText(fileTag()+'.html',documentReport($('style').textContent),'text/html')
}
function printReport(){
 if(cohortActive()&&!currentCohort())return toast("Review the selected group first.")
 const box=document.createElement('main');box.id='printRoot';box.innerHTML=reportSnapshot()
 document.body.append(box);document.body.classList.add('printing')
 try{window.print()}finally{box.remove();document.body.classList.remove('printing')}
}
function exportMeasures(){
 const rows=[['year','month','path','effective_month','seed','measure','unit','value','weights']]
 for(const side of (comparing()?[0,1]:[0]))for(const row of run.indicators[side].slice(scopeData.lo-1,scopeData.hi)){
 for(const [k,[name,unit]] of Object.entries(indexSpecs)){
 const x=indexValue(k,row),value=x==null?'':unit==='$'?x/100:x
 rows.push([2026,row.month,side?'proposal':'baseline',side?run.config.start:'',run.config.seed,name,unit==='$'?'USD':unit,value,weightsByIndex[k]?JSON.stringify(weightsByIndex[k]):''])
 }}
 saveCSV(fileTag()+'-monthly.csv',rows)
}
function saveCSV(name,rows){
 const text=rows.map(row=>row.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
 saveText(name,'\ufeff'+text,'text/csv')
}
function indicatorView(){
 const [name,keys]=indexSubjects[reportTopic],k=reportMeasure
 const group=reportTopic==='choice'||reportTopic==='stability'
 $('#stage').innerHTML=contextTop('Economic report','Follow purchasing power, market access and financial pressure across the selected months.',false)+
 `<div class="reportTop"><div class="tabs">${Object.entries(indexSubjects).map(([id,[label]])=>`<button class="${id===reportTopic?'current':''}" onclick="chooseSubject('${id}')">${label}</button>`).join('')}</div>${reportTools()}</div>
 <section class="reportIntro"><div class="eyebrow">${name} · ${months[scopeData.hi-1]} 2026</div><h2>${indicatorHeadline(k)}</h2></section>
 ${indexCards(keys)}
 <section class="card chartCard" id="reportPlot">${plotPanel(k)}</section>
 ${group?compositePanel(reportTopic):''}
 ${reportContext()}${cohortActive()?`<section class="card"><button class="link" onclick="go(16)">Edit selected group →</button><div id="cohortInReport">${cohortResult(true)}</div></section>`:''}${reportAccounts()}${fiscalExplanation()}
 <div class="wrap reportBottom"><button onclick="go(6)">Compare groups →</button><button onclick="go(1)">All monthly accounts →</button>${!fixed?'<button onclick="go(8)">Test a policy →</button>':''}</div>
 <p class="printNote">Saved reports include the selected chart, each topic’s main indicator, distribution, accounts and the active group. CSV includes every monthly indicator. Print to save as PDF.</p>
 ${reportDetails()}${footer()}`
 if(cohortActive()&&!currentCohort())loadCohort()
}
