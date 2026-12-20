// Monthly monetary accounts and founder journals share the selected industry path.
const monetaryFields={
 price_index:['Bundle price index','index'],inflation_bp:['Monthly bundle inflation','rate'],
 policy_bp:['Policy rate','rate'],money_created:['New money in circulation'],bank_money:['Bank deposits created'],
 issuance:['Direct issue this month'],base_issued:['Cumulative direct issue'],credit_gap:['Unfunded loan requests'],
 startups:['Firms started','count'],closures:['Firms closed','count'],surviving_startups:['Active startups','count'],
 founder_cash:['Founder investment'],founder_pay:['Payouts to founders'],repaid:['Principal repaid'],interest:['Loan interest paid']
}
const additionalControls={money_issue:'Direct issue · $ / resident / month',startup_drive:'Startup probability · % of normal',rate_response:'Policy response · % of normal'}
Object.assign(shockNotes,{
 'Money issue':'The issuer pays each resident $200 a month from April through August. Firms respond to the purchases that follow.',
 'Fixed rate':'The policy rate stays at 8% from April through August. Each bank still sets its own spread.',
 'Startup push':'During the export slump, eligible households have three times their usual chance to start a business.'
})
const moneyMode=()=>run.config.economy_model===2
const bankRate=n=>(n/100).toFixed(2)+'%'
const signedRate=n=>(n>0?'+':'')+bankRate(n)
const economyLenses={money:'Banks & money',founders:'Founders',markets:'Markets'}
const topicIndicators={money:['price_index','policy_bp','bank_money','base_issued'],founders:['startups','surviving_startups','founder_cash','founder_pay'],markets:['produced','stock','jobs','loans']}
let economyLens='markets',founderFilter='all'
function bindMonetary(){
 for(const k in monetaryFields)delete macroFields[k]
 for(const k in additionalControls)delete macroControls[k]
 const active=moneyMode()
 if(active){
  Object.assign(macroFields,monetaryFields)
  Object.assign(macroControls,additionalControls)
 }
 macroFields.bank_equity=[active?'Bank equity':'Credit fund equity']
 macroControls.loan_rate=active?'Policy rate anchor · annual %':'Annual loan rate · %'
 economyLens=active?'money':'markets'
 industryField=active?'price_index':'jobs'
 founderFilter='all'
}
function selectEconomyLens(name,field){
 economyLens=name
 industryField=field||topicIndicators[name][0]
 industryView()
}
function lensPicker(){
 if(!moneyMode())return ''
 return `<div class="spread lensPicker"><div class="tabs">${Object.entries(economyLenses).map(([k,v])=>`<button class="${k===economyLens?'current':''}" onclick="selectEconomyLens('${k}')">${v}</button>`).join('')}</div>
 <span>${months[industryMonth-1]} 2026 · ${esc(economyState().label)}</span></div>`
}
function cyclePhase(x){
 if(!x.cycle_ready)return ['pending','No comparison']
 return x.cycle_bp>100?['rising','Expansion']:x.cycle_bp< -100?['falling','Contraction']:['steady','Stable']
}
function cycleStrip(s){
 const [style,name]=cyclePhase(s.x)
 const detail=s.x.cycle_ready?name+' · '+signedRate(s.x.cycle_bp):name
 return `<div class="cycleReadout"><div class="spread"><b>Output cycle</b><strong class="${style}">${months[industryMonth-1]} · ${detail}</strong></div>
 <div class="cycleStrip">${s.primary.map((x,i)=>{
  const [tone,label]=cyclePhase(x)
  return `<button class="${tone}" aria-label="${months[i]} · ${label}" title="${months[i]} · ${label}${x.cycle_ready?' · '+signedRate(x.cycle_bp):''}" aria-pressed="${industryMonth===i+1}" onclick="selectIndustryMonth(${i+1})">${months[i]}</button>`
 }).join('')}</div>
 <p>The last three months of physical output are compared with the previous three. Green marks growth above 1%, amber marks a decline over 1%. Grey months lack a comparison or lie within that range.</p></div>`
}
function inspectFactory(id){
 factoryId=Number(id);industryView()
 $('#firmBooks')?.scrollIntoView?.({behavior:'smooth',block:'start'})
}
function showVenture(id,m){
 const side=comparing()?'proposal':'current'
 go(22)
 industryMode=side;industryMonth=m;economyLens='founders';industryField='startups'
 inspectFactory(id)
}
function openFounder(home,at){
 go(20)
 loadPerson(home,0,at)
}
function founderLink(s,home,at){
 if(s.shock||!run.agents||(fixed&&!Object.values(run.examples).includes(home)))return '#'+home
 return `<button class="link" onclick="openFounder(${home},${at})">#${home} ↗</button>`
}
function companyRecord(values){
 return Object.fromEntries(run.industry.columns.map((k,i)=>[k,values[i]]))
}
function monetaryView(s){
 const a=s.x
 const banks=run.industry.banks
 const balances=banks.map((name,j)=>{
  const v=k=>a['b'+j+'_'+k]
  const share=a.loans?100*v('loans')/a.loans:0
  return `<article><div class="spread"><b>${name}</b><small>${v('clients')} borrowers</small></div>
   <strong>${industryMoney(v('loans'))}</strong><div class="bankShare"><i style="width:${share}%"></i></div>
   <div class="spread"><small>${pct(share)} of loans</small><span>${v('clients')?bankRate(v('rate')):'—'}</span></div></article>`
 }).join('')
 const lineItems={bank_cash:'Reserves',loans:'Loans',bank_money:'Deposit liabilities',bank_equity:'Equity',borrowed:'New lending',repaid:'Repaid principal',interest:'Interest income',defaulted:'Loan losses'}
 const bids=[]
 for(const [id,rows] of Object.entries(s.path.companies)){
  const values=rows.find(row=>row[0]===industryMonth)
  if(!values)continue
  const f=companyRecord(values)
  if(f.requested)bids.push({...f,id})
 }
 bids.sort((a,b)=>b.offers-a.offers||b.requested-a.requested)
 const quoteList=bids.map(f=>`<tr><td><button class="link" onclick="inspectFactory(${f.id})">#${f.id} ↗</button></td><td>${money(f.requested)}</td>${banks.map((_,j)=>{
   const q=f['offer_'+j]
   return `<td>${q<0?'—':f.lender===j+1&&f.borrowed?'<b class="bankPick">'+bankRate(q)+'</b>':bankRate(q)}</td>`
 }).join('')}<td>${money(f.borrowed)}</td></tr>`).join('')
 return `<section class="card monetaryView"><div class="spread"><h2>Money in circulation</h2>${badge(months[industryMonth-1]+' · since Jan',true)}</div>
 <div class="moneyMath"><div><span>Issued to residents</span><b>${industryMoney(a.base_issued)}</b></div><i>+</i>
 <div><span>Bank deposits</span><b>${industryMoney(a.bank_money)}</b></div><i>=</i><div><span>Total new money</span><b>${industryMoney(a.money_created)}</b></div></div>
 <p>${months[industryMonth-1]} · ${money(a.issuance)} issued directly, ${money(a.borrowed)} in new loans and ${money(a.repaid)} repaid. Loan write-offs reduce bank equity. Deposits created by those loans stay in circulation. This total excludes all opening money.</p>
 <div class="moneyInflation"><div><b>${money(a.bundle_price,2)} per bundle</b><p>${industryMonth===1?'January anchor':signedRate(a.inflation_bp)+' this month'} · ${signedRate(a.price_index-10000)} since January</p></div><div><b>${bankRate(a.policy_bp)} policy rate</b><p>Annual rate before bank spreads</p></div>
 <button onclick="industryField='inflation_bp';industryView()">Plot inflation</button></div>
 <details><summary>How money reaches prices</summary><p>Direct issue increases spendable household income independently of the state budget. Customers can buy extra bundles. Orders, inventories and import costs set next month’s quotes. The fixed bundle contains one lot from each industry, with January at 100. This index covers three modeled goods and services.</p>
 <p>The policy rate reacts to recent price growth and employment slack. A move of up to 1.25 percentage points a month adjusts the anchor. Loan rates include a bank spread and a risk premium. With adaptive behavior, higher rates encourage caution and defer some optional purchases. Output growth feeds into the next hiring decision.</p></details></section>
 <section class="card monetaryView"><div class="spread"><h2>Competing banks</h2>${badge('Loans outstanding · '+months[industryMonth-1],true)}</div>
 <div class="lenderGrid">${balances}</div><p>Rates are weighted by outstanding principal. Each lender has its own reserve and capital requirements. A borrower accepts the cheapest available line and keeps it until repayment. Active lines have floating rates.</p>
 <details open><summary>Loan applications · ${bids.length}</summary>${bids.length?table(['Firm','Requested',...banks,'Funded'],quoteList):'<p>No firms applied this month.</p>'}
 <p>Green shows the accepted offer. A dash means no offer was available. Unfunded requests total ${money(a.credit_gap,2)} after individual limits.</p></details>
 <details><summary>Balance sheets and monthly flows</summary>${table(['Item',...banks,'Total'],Object.entries(lineItems).map(([k,label])=>`<tr><td>${label}</td>${banks.map((_,j)=>`<td>${money(a['b'+j+'_'+k],2)}</td>`).join('')}<td>${money(a[k],2)}</td></tr>`).join(''))}
 <p>Bank equity equals reserves plus outstanding loans less deposit liabilities. Deposits here are balances created through lending. Tenant deposits have their own escrow account.</p></details></section>`
}
function founderView(s){
 const all=[]
 for(const [id,rows] of Object.entries(s.path.companies)){
  const first=companyRecord(rows[0])
  if(!first.founder||first.month>industryMonth)continue
  const hist=rows.filter(v=>v[0]<=industryMonth).map(companyRecord)
  const now=hist.at(-1)
  all.push({...now,id,born:first.month,paid:hist.reduce((v,r)=>v+r.distribution,0),stake:first.equity_in})
 }
 const rows=all.filter(f=>founderFilter==='all'||(founderFilter==='open'?!f.closed:founderFilter==='new'?f.born===industryMonth:f.closed)).reverse()
 return `<section class="card monetaryView"><div class="spread"><h2>Resident businesses</h2><select aria-label="Business status" onchange="founderFilter=this.value;industryView()">${options({all:'All startups',open:'Still active',closed:'Closed',new:'Opened this month'},founderFilter)}</select></div>
 <p>Through ${months[industryMonth-1]} · ${all.length} started · ${s.x.surviving_startups} still active · ${fmt(all.reduce((a,f)=>a+f.filled,0))} workers this month</p>
 ${rows.length?table(['Firm','Founder home','Opened','Chance / draw','Invested','Paid back to owner','Jobs','Status'],rows.map(f=>`<tr><td><button class="link" onclick="inspectFactory(${f.id})">#${f.id} ↗</button></td><td>${founderLink(s,f.founder,f.born)}</td><td>${months[f.born-1]}</td><td>${bankRate(f.founder_bp)} / ${bankRate(f.founder_roll)}</td><td>${money(f.stake)}</td><td>${money(f.paid)}</td><td>${f.filled}</td><td>${f.closed?'Closed':'Active'}</td></tr>`).join('')):'<p>No startups in this selection.</p>'}
 <p>Choose a firm to inspect its books. Paid amounts are cumulative founder dividends. A firm might employ people in its final month.</p>
 <details><summary>How a household becomes a founder</summary><p>Households need cash for initial stock and overhead after keeping a reserve. Initiative, craft, teamwork, routine, local market gaps and recent demand influence a seeded draw. Passing the draw qualifies a household for the local queue. A district must also have room for the new business.</p>
 <p>Founders own 100% and invest household cash. A new firm buys inputs before its first hiring month. When debt-free it can distribute 30% of positive profit above the required cash buffer. Founding is an investment, so it reduces liquid cash while leaving the household budget margin intact.</p></details></section>`
}
function cycleHistory(rows){
 if(!rows.length||!rows[0].paths[0].cycle)return ''
 const sides=comparing()?[0,1]:[0]
 const data=sides.map(i=>rows.flatMap(y=>y.paths[i].cycle.map(x=>({...x,year:y.year}))))
 const samples=data.flat().map(x=>x[cycleSeries])
 const top=Math.max(...samples),bottom=Math.min(...samples),spread=top-bottom||1
 const x=i=>84+692*i/(data[0].length-1),y=v=>18+154*(top-v)/spread
 const fields={produced:'Monthly output',jobs:'Employment',price_index:'Bundle price index',policy_bp:'Policy rate',bank_money:'Bank deposits created',startups:'New firms',closures:'Closures'}
 return `<section class="card monetaryView"><div class="spread"><h2>Monthly cycles</h2><div class="wrap"><select aria-label="Cycle indicator" onchange="cycleSeries=this.value;pathView()">${options(fields,cycleSeries)}</select><button onclick="exportMonths()">Monthly CSV ↓</button></div></div>
 <p>${data[0].length} months · Background follows three-month output growth under current rules. Green marks expansion and amber marks contraction beyond ±1%.</p>
 <svg class="cycleChart" viewBox="0 0 795 208" role="img" aria-label="${fields[cycleSeries]} over ${rows.length} years">
 ${data[0].map((r,i)=>{
 const tone=cyclePhase(r)[0],step=x(1)-x(0)
 return `<rect x="${x(i)-step/2}" y="10" width="${step+.1}" height="170" fill="${tone==='rising'?'#dff4e8':tone==='falling'?'#ffe9cf':'#f3f6f9'}"/>`
 }).join('')}
 ${[0,.5,1].map(f=>`<text x="69" y="${22+154*f}" text-anchor="end" fill="#435972" font-size="12">${macroNumber(cycleSeries,Math.round(top-f*(top-bottom)))}</text>`).join('')}
 ${data.map((a,j)=>`<polyline fill="none" stroke="${j?'#395994':'#08786f'}" stroke-width="2.3" stroke-dasharray="${j?'6 4':''}" points="${a.map((r,i)=>x(i)+','+y(r[cycleSeries])).join(' ')}"/>`).join('')}
 ${rows.map((r,i)=>i%Math.ceil(rows.length/8)?'':`<text x="${x(12*i)}" y="201" fill="#435972" font-size="13" text-anchor="middle">${r.year}</text>`).join('')}
 </svg><p>${comparing()?'Solid line for current rules · dashed line for the proposal. ':''}Shocks end in 2026. Debts, inventories, equipment, price history and surviving firms carry over.</p></section>`
}
let cycleSeries='produced'
function exportMonths(){
 const keys=Object.keys(pathRows[0].paths[0].cycle[0])
 const rows=[['year','path','private_recapitalization',...keys]]
 for(const r of pathRows.slice(0,pathLength))for(const i of (comparing()?[0,1]:[0]))
  for(const a of r.paths[i].cycle)rows.push([r.year,i?'proposal':'baseline',Number(pathRecap),...keys.map(k=>a[k])])
 saveCSV('Colorado-monthly-cycles.csv',rows)
}
