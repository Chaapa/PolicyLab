// A horizon always belongs to the completed run, never an edited draft.
const pathMetrics={mean:'Mean left per home',median:'Median left per home',short:'Homes in shortfall',jobs:'Jobs filled',debt:'Unpaid debt',funds:'Net household funds',above:'Homes above costs',capital:'Operating capital',closed:'Closed companies',profit_pay:'Employee profit share',treasury:'State balance'}
let pathKey='mean', pathLength=5, pathRows=[], pathToken=0, pathWorking=false, pathRun=null
const pathCounts=['short','jobs','above','closed','promotions','reviews','lessons','produced','stock','startups','closures','surviving_startups','weak_banks']
let pathRecap=false
function setRecap(enabled){
 if(pathWorking||!moneyMode())return
 pathRecap=enabled
 pathRows=fixed?(enabled?data.recapitalized:data.horizon):[]
 pathKey='bank_equity'
 pathView()
 if(!fixed)calculatePath()
}
const amountPath=(x,key=pathKey)=>pathCounts.includes(key)?fmt(x):['price_index','policy_bp'].includes(key)?macroNumber(key,x):benefitCash(x)
function bindPath(){
 if(pathRun!==run){
  const industry={produced:'Output in lots',stock:'Unsold lots',loans:'Business loans outstanding',investment:'Equipment purchases',machines:'Equipment after depreciation',value_added:'Sales less purchased inputs',trade_balance:'Modeled trade balance',defaulted:'Loan losses',interest:'Firm interest expense',procurement:'Public purchases',public_debt:'Public debt',bank_equity:'Credit fund equity'}
  for(const [k,v] of Object.entries(industry)){if(run.industry)pathMetrics[k]=v;else delete pathMetrics[k]}
  const financial={price_index:'Bundle index · Jan 2026 = 100',policy_bp:'Policy rate',bank_money:'Bank deposits created',base_issued:'Cumulative direct issue',money_created:'New money in circulation',startups:'New resident firms',closures:'New closures',surviving_startups:'Active startups',issuance:'Direct issue',borrowed:'Bank lending',repaid:'Principal repaid',founder_cash:'Founder investments',founder_pay:'Founder payouts'}
  Object.assign(financial,{outside_equity:'Private capital injected',weak_banks:'Banks with depleted equity'})
  for(const [k,v] of Object.entries(financial)){if(moneyMode())pathMetrics[k]=v;else delete pathMetrics[k]}
  if(moneyMode())pathMetrics.bank_equity='Bank equity'
 }
 if(pathRun!==run){const extra={lessons:'Skills improved',reviews:'Promotion checks',promotions:'Promotions awarded'};for(const k in extra){if(run.agents)pathMetrics[k]=extra[k];else delete pathMetrics[k]} if(!pathMetrics[pathKey])pathKey='mean'
  pathToken++;pathWorking=false;pathRun=run
  pathRows=fixed?data.horizon:[]
  pathRecap=false
  pathLength=5
 }
}
async function calculatePath(){
 bindPath()
 if(fixed||pathWorking||busy)return
 const token=++pathToken, original=run, id=data.serial
 pathWorking=true
 pathView()
 try{
  while(pathRows.length<pathLength && token===pathToken && run===original && page===19){
   const row=await request('horizon',{run:id,years:pathRows.length+1,recapitalize:pathRecap})
   if(token!==pathToken || original!==run)return
   if(row.year!==2026+pathRows.length)throw Error('The active population changed. Reopen Long run.')
   pathRows.push(row)
   if(page===19)pathView()
  }
 }catch(e){if(token===pathToken)toast(e.message)}
 finally{if(token===pathToken){pathWorking=false;if(page===19)pathView()}}
}
function pathChart(rows){
 const sides=comparing()?[0,1]:[0]
 const vals=rows.flatMap(r=>sides.map(i=>r.paths[i][pathKey]))
 const bottom=Math.min(...vals),top=Math.max(...vals),span=top-bottom||1
 const x=i=>30+640*i/Math.max(1,rows.length-1)
 const y=v=>top===bottom?104:182-156*(v-bottom)/span
 const ends=rows.length===1?[0]:[0,rows.length-1]
 return `<section class="card pathChart"><div class="spread"><h2>${pathMetrics[pathKey]}</h2><select aria-label="Long run measure" onchange="pathKey=this.value;pathView()">${options(pathMetrics,pathKey)}</select></div>
 <div class="pastLegend"><span>● Current rules</span>${comparing()?'<span>● With proposal</span>':''}<small>Range · ${amountPath(bottom)} to ${amountPath(top)}</small></div>
 <svg role="img" aria-label="Annual paths for ${pathMetrics[pathKey]}. The table below lists exact amounts." viewBox="0 0 700 222">
 ${[26,65,104,143,182].map(v=>`<path d="M30 ${v}H670" stroke="#dee6ee"/>`).join('')}
 ${bottom<0&&top>0?`<path d="M30 ${y(0)}H670" stroke="#8f9da8" stroke-dasharray="4 4"/>`:''}
 ${sides.map(i=>{
 const color=i?'#395994':'#08786f'
 const coords=rows.map((r,j)=>x(j)+','+y(r.paths[i][pathKey])).join(' ')
 return `<polyline points="${coords}" fill="none" stroke="${color}" stroke-width="3" stroke-linejoin="round" ${i?'stroke-dasharray="7 3"':''}/>
 ${rows.map((r,j)=>`<circle cx="${x(j)}" cy="${y(r.paths[i][pathKey])}" r="${i?3.5:5}" fill="${color}"><title>${r.year} · ${i?'Proposal':'Current'} · ${amountPath(r.paths[i][pathKey])}</title></circle>`).join('')}`
 }).join('')}
 ${rows.map((r,j)=>ends.includes(j)||(j%Math.ceil(rows.length/7)===0&&j<rows.length-Math.ceil(rows.length/12))?`<text x="${x(j)}" y="211" fill="#435972" text-anchor="middle" font-size="13">${r.year}</text>`:'').join('')}
 </svg><p>${['debt','jobs','funds','capital','closed','stock','loans','machines','bank_equity','public_debt','price_index','policy_bp','bank_money','base_issued','money_created','surviving_startups','weak_banks'].includes(pathKey)?'Each point is a December closing value.':pathKey==='short'?'Each home with at least one missed bill or basket counts once per year.':'Each point covers January through December.'} ${comparing()?'The dashed line shows the proposal.':''}</p></section>`
}
function exportPath(){
 const keys=Object.keys(pathMetrics)
 const headers=['year','path','homes','seed','private_recapitalization',...keys.map(k=>pathCounts.includes(k)||k==='policy_bp'?k:k==='price_index'?'price_index_jan100':k+'_USD'),'ledger_error_cents','gained','lost','cumulative_gained','cumulative_lost','cumulative_mean_change_USD']
 const rows=[headers]
 for(const r of pathRows.slice(0,pathLength))for(const i of (comparing()?[0,1]:[0])){
  const d=r.paths[i]
  rows.push([r.year,i?'proposal':'baseline',run.config.households,run.config.seed,Number(pathRecap),...keys.map(k=>pathCounts.includes(k)||k==='policy_bp'?d[k]:d[k]/100),d.error,...(i?[r.gained,r.lost,r.cumulative_gain,r.cumulative_loss,r.cumulative_mean/100]:['','','','',''])])
 }
 saveCSV('Colorado-annual-paths.csv',rows)
}
function pathView(){
 bindPath()
 const rows=pathRows.slice(0,pathLength),last=rows.at(-1),comp=comparing()
 const value=v=>pathCounts.includes(pathKey)||['price_index','policy_bp'].includes(pathKey)?amountPath(v):money(v,2)
 const rerun=`<label>Horizon <select aria-label="Years to simulate" ${pathWorking?'disabled':''} onchange="pathLength=+this.value;pathView()">${options({2:'2 years',5:'5 years',10:'10 years',25:'25 years',50:'50 years'},pathLength)}</select></label>`
 const action=pathWorking?`<button onclick="pathToken++;pathWorking=false;pathView()">Stop after this year</button>`:rows.length<pathLength?`<button class="primary" onclick="calculatePath()">${rows.length?'Continue':'Simulate'} to ${2025+pathLength}</button>`:''
 $('#stage').innerHTML=`<div class="pageTitle"><div class="spread"><h1>Long run</h1>${comparisonModes()}</div><p class="subtitle">Follow the same ${fmt(run.config.households)} households, employers and rental portfolios beyond 2026. Each year starts with the previous December’s balances.</p></div>${changesSummary()}
 <section class="card pathIntro"><div class="spread"><h2>Fixed population stress test</h2>${badge('Experimental',true)}</div>
 <p>${moneyMode()?'Households keep their ages and can start firms throughout the simulation. Credit, deposits and inventories carry over. Economic shocks apply only in the selected months of 2026.':'Agents keep their ages, roles and ownership. No new entrants after the initial reform.'} There are no births, migration or inheritance. Wages, job matches, rents, purchases, cash and debts respond each month. Long horizons expose drift under those assumptions. They cannot forecast a future population.</p>
 ${moneyMode()?`<div class="spread recapPanel"><b>Bank capital</b><div class="tabs"><button class="${!pathRecap?'current':''}" ${pathWorking?'disabled':''} onclick="setRecap(false)">No new equity</button><button class="${pathRecap?'current':''}" ${pathWorking?'disabled':''} onclick="setRecap(true)">Private recapitalization</button></div></div>
 <p>Banks with depleted equity stop issuing new loans. ${pathRecap?'Each January from 2027, outside investors restore these banks to opening equity. The external account pays the full amount.':'Existing loans continue to settle. Losses can keep banks out of the market.'}</p>
 ${last?table(['Through '+last.year,'Banks with depleted equity','Total injected','Annual lending'],(comp?[0,1]:[0]).map(i=>`<tr><td>${i?'Proposal':'Current rules'}</td><td>${last.paths[i].weak_banks} / 3</td><td>${money(rows.reduce((n,r)=>n+r.paths[i].outside_equity,0))}</td><td>${money(last.paths[i].borrowed)}</td></tr>`).join('')):''}`:''}
 <div class="spread"><div class="wrap">${fixed?'Saved five-year path. Open the local app for other horizons.':rerun+action}</div>${last?'<button class="link" onclick="exportPath()">Annual CSV ↓</button>':''}</div>
 ${pathWorking?`<div class="pathStatus" role="status">Simulating ${2026+rows.length} · ${rows.length} of ${pathLength} complete<progress value="${rows.length}" max="${pathLength}"></progress></div>`:''}</section>
 ${last?`<div class="grid3">
 ${kpi('Through '+last.year,comp?benefitCash(last.cumulative_mean,true):amountPath(last.paths[0].mean,'mean'),comp?'Cumulative change per home':'Mean left per home · final year')}
 ${kpi(comp?'More left overall':'Above costs',fmt(comp?last.cumulative_gain:last.paths[0].above),comp?'Homes ahead over the full horizon':'Homes in the final year')}
 ${kpi(comp?'Less left overall':'In shortfall',fmt(comp?last.cumulative_loss:last.paths[0].short),comp?'Homes behind over the full horizon':'Missed a bill or basket this year')}
 </div>${cycleHistory(rows)}${pathChart(rows)}
 <section class="card"><h2>Year by year</h2>
 ${table(['Year','Current rules',...(comp?['With change','Difference','Gained','Lost']:[]),'Cash error'],rows.map(r=>{
 const [a,b]=r.paths.map(s=>s[pathKey])
 return `<tr><td>${r.year}</td><td>${value(a)}</td>${comp?`<td>${value(b)}</td><td>${value(b-a)}</td><td>${fmt(r.gained)}</td><td>${fmt(r.lost)}</td>`:''}<td>${money(Math.max(...r.paths.map(x=>x.error)),2)}</td></tr>`
 }).join(''))}
 <p>${comp?'Gained and lost count annual household budget changes, regardless of the selected measure. The totals above compare each household’s cumulative margin once. ':''}The cash error is the largest monthly mismatch. Each year resets leave and tax counters. Formulas use the calendar month again. Nominal amounts have no inflation adjustment.</p></section>`:''}`
}
