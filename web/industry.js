// Monthly production, orders, capital and credit. Shock previews keep the policy run intact.
const macroFields={
 jobs:['Workers employed','count'],produced:['Output','lots'],stock:['Unsold inventory','lots'],
 foreign_orders:['External orders','lots'],export_units:['Exports delivered','lots'],input_gap:['Output lost to input shortages','lots'],
 bundle_price:['Three-lot bundle price','unit'],local_sales:['Household orders filled locally'],intermediate:['Trade between firms'],
 procurement:['Public procurement'],exports:['Export revenue'],imported:['Imported inputs'],trade_balance:['Modeled trade balance'],
 value_added:['Sales less purchased inputs'],company_profit:['Company cash profit'],investment:['Equipment purchases'],
 loans:['Business loans outstanding'],borrowed:['New credit'],defaulted:['Loans written off'],bank_equity:['Credit fund equity'],
 treasury:['State balance'],public_debt:['Public debt'],payroll:['Payroll'],short:['Homes with a shortfall','count'],net:['Aggregate budget margin']
}
const macroControls={export_demand:'External orders · % of normal',import_cost:'Imported input price · % of normal',public_orders:'Public orders · $ / resident / month',credit_supply:'Credit limits · % of normal',loan_rate:'Annual loan rate · %',reinvest:'Invested share of profit · %'}
const shockNotes={
 'Export slump':'Outside orders fall 25% from April through August.',
 'Imported inputs +60%':'Imported production inputs cost 60% more from April through August.',
 'Tight credit':'The export slump coincides with a 90% cut in credit limits and a 22% annual rate setting.',
 'Public orders':'During the export slump, the monthly public order budget rises from $55 to $165 per resident.'
}
let industryRun=null,industryMonth=8,industryField='jobs',industryMode='current',factoryId=1,industryShock=null,industryTitle='',industryLoading=false
const industryMoney=x=>Math.abs(x)>=100000000?money(x/1000000,2)+'m':Math.abs(x)>=100000?money(x/1000,1)+'k':money(x,2)
const macroNumber=(k,x)=>k==='price_index'?(x/100).toFixed(2):['inflation_bp','policy_bp'].includes(k)?bankRate(x):['lots','count'].includes(macroFields[k]?.[1])?fmt(x):industryMoney(x)
const industryDiff=(k,x)=>(x>0?'+':x<0?'−':'')+(['inflation_bp','policy_bp'].includes(k)?(Math.abs(x)/100).toFixed(2)+' pp':macroNumber(k,Math.abs(x)))
function economyState(){
 const shock=industryMode==='shock'&&industryShock
 const side=industryMode==='proposal'?1:0
 const base=run.timelines[0],primary=shock?shock.ledger:run.timelines[side]
 const path=shock?shock.path:run.industry.paths[side]
 const label=shock?industryTitle:side?'With proposal':'Current rules'
 const controls=shock?shock.settings:run.industry.settings
 const at=industryMonth-1
 return {base,primary,path,label,controls,x:primary[at],ref:base[at],compare:!!(side||shock),shock}
}
function describeEconomy(c){
 const changes=Object.keys(macroControls).filter(k=>c[k]!==run.industry.defaults[k])
 const words={export_demand:'outside orders',import_cost:'import costs',public_orders:'public budget',credit_supply:'credit limits',loan_rate:moneyMode()?'rate anchor':'interest rate',reinvest:'reinvestment',startup_drive:'startup chance',money_issue:'direct issue',rate_response:'policy response'}
 return changes.length?months[c.shock_start-1]+'–'+months[c.shock_end-1]+' · '+changes.map(k=>words[k]+' '+(['public_orders','money_issue'].includes(k)?'$'+c[k]+'/resident':c[k]+'%')).join(' · '):'Normal orders, costs and credit all year'
}
function selectIndustryMode(mode){
 industryMode=mode
 if(mode!=='shock')baselineView=mode!=='proposal'
 industryView()
}
function economySetup(){
 const ref=run.industry
 const c=industryShock?.settings||ref.settings
 const monthList=Object.fromEntries(months.map((v,i)=>[i+1,v]))
 modal('Economic conditions',`<p>Preview a temporary change under current laws. On other dates the economy uses normal settings. Both runs use identical opening residents, firms and random draws.</p>
 <form onsubmit="event.preventDefault();customEconomyShock()"><div class="econInputs">
 ${[['shock_start','First month'],['shock_end','Last month']].map(([k,l])=>`<label>${l}<select id="econ_${k}">${options(monthList,c[k])}</select></label>`).join('')}
 ${Object.entries(macroControls).map(([k,l])=>{
 const [lo,hi]=ref.controls[k]
 return `<label>${l}<input required type="number" step="1" min="${lo}" max="${hi}" id="econ_${k}" value="${c[k]}"><small>${lo}–${hi} · normal ${ref.defaults[k]}</small></label>`
 }).join('')}</div>
 <div class="spread space"><button type="button" class="link" onclick="for(const [k,v] of Object.entries(run.industry.defaults))$('#econ_'+k).value=v">Restore normal values</button>
 <button type="submit" class="primary">Run preview</button></div></form>`)
}
function customEconomyShock(){
 const controls=Object.fromEntries(Object.keys(run.industry.controls).map(k=>[k,Number($('#econ_'+k).value)]))
 if(controls.shock_end<controls.shock_start)return toast('Choose a last month on or after the first month.')
 $('#modal').close()
 testEconomy('Custom shock',controls)
}
async function testEconomy(label,controls=null){
 if(busy||industryLoading)return
 const c=controls||{...run.industry.defaults,...run.industry.presets[label]}
 const id=data.serial,source=run
 const dialog=$('#progressDialog')
 if(!fixed){
  busy=true;industryLoading=true
  dialog.innerHTML=`<h2>${esc(label)}</h2><p>Replaying the same ${fmt(run.config.households)} households under current laws…</p><progress></progress>`
  dialog.showModal()
 }
 try{
  const result=fixed?data.shocks[label]:await request('shock',{run:id,controls:c})
  if(run!==source||!result)return
  industryShock=result;industryTitle=label;industryMode='shock';industryMonth=c.shock_end
  if(moneyMode()){
   economyLens=({'Startup push':'founders','Money issue':'money','Fixed rate':'money','Tight credit':'money','Public orders':'markets','Export slump':'markets','Imported inputs +60%':'markets'})[label]||economyLens
   industryField=({'Startup push':'startups','Money issue':'price_index','Fixed rate':'policy_bp','Tight credit':'loans','Public orders':'jobs','Export slump':'jobs','Imported inputs +60%':'imported'})[label]||industryField
   founderFilter='all'
  }
  const p=result.path,loanIndex=run.industry.columns.indexOf('borrowed')
  const loans=rows=>rows.reduce((s,x)=>s+x[loanIndex],0)
  factoryId=Number(Object.keys(p.companies).sort((a,b)=>loans(p.companies[b])-loans(p.companies[a]))[0])
  if(page===22)industryView()
 }catch(err){toast(err.message)}
 finally{if(!fixed){busy=false;industryLoading=false;dialog.close();rail()}}
}
async function useEconomy(settings){
 if(fixed||busy)return
 if(hasLaw()&&!rolePreview())return toast('Restore or run the edited draft before replacing the economy.')
 const id=data.serial,before=config,side=baselineView
 config={...run.config,economy_model:run.config.economy_model||2,...settings}
 if(!hasLaw())config.start=before.start
 await launch(!hasLaw())
 if(data.serial===id){config=before;return}
 baselineView=side;marketDraft=null;go(22)
}
function industryChart(s){
 const k=industryField,m=industryMonth-1
 const values=[...s.base,...s.primary].map(v=>v[k])
 const high=Math.max(...values),low=Math.min(...values)
 const extra=Math.max((high-low)*.12,Math.abs(high)*.005,1)
 const max=high+extra,min=low-extra
 const x=i=>98+i*64,y=v=>20+(max-v)*165/(max-min)
 const series=(rows,color,dash='')=>`<polyline fill="none" stroke="${color}" stroke-width="${dash?2:3}" stroke-dasharray="${dash}" stroke-linejoin="round" points="${rows.map((r,i)=>x(i)+','+y(r[k])).join(' ')}"/>
 ${rows.map((r,i)=>`<circle cx="${x(i)}" cy="${y(r[k])}" r="${i===m?6:3}" fill="${color}" stroke="white" stroke-width="1.5"><title>${months[i]} · ${macroNumber(k,r[k])}</title></circle>`).join('')}`
 const band=s.shock||describeEconomy(s.controls)!==describeEconomy(run.industry.defaults)
 return `<section class="card economyChart">
 <div class="spread"><h2>Monthly activity</h2><select aria-label="Economic indicator" onchange="industryField=this.value;industryView()">${options(Object.fromEntries(Object.entries(macroFields).map(([key,v])=>[key,v[0]])),k)}</select></div>
 <div class="econLegend">${s.compare?'<span>┄ Current rules</span>':''}<b>● ${esc(s.label)}</b>${band?'<span>▧ Selected months</span>':''}<small>${macroFields[k][1]==='lots'?'Physical lots':macroFields[k][1]==='count'?'Count':macroFields[k][1]==='rate'?'Percent':k==='price_index'?'Jan = 100':'Current USD'}</small></div>
 <svg viewBox="0 0 840 207" role="img" aria-label="${macroFields[k][0]} from January to December">
 ${band?`<rect x="${x(s.controls.shock_start-1)-27}" y="12" width="${64*(s.controls.shock_end-s.controls.shock_start)+54}" height="183" rx="5" fill="#fff3db"/>`:''}
 ${[0,.25,.5,.75,1].map(f=>`<path d="M92 ${20+165*f}H824" stroke="#dce6e9"/><text x="82" y="${24+165*f}" text-anchor="end" fill="#536679" font-size="12">${macroNumber(k,Math.round(max-f*(max-min)))}</text>`).join('')}
 <path d="M${x(m)} 10V196" stroke="#95b5b7" stroke-dasharray="3 4"/>
 ${s.compare?series(s.base,'#587690','6 5'):''}${series(s.primary,'#087a69')}
 ${s.primary.map((r,i)=>`<rect x="${x(i)-30}" width="60" height="205" fill="transparent" style="cursor:pointer" onclick="selectIndustryMonth(${i+1})"><title>${months[i]} · ${macroNumber(k,r[k])}</title></rect>`).join('')}</svg>
 <div class="econMonths">${months.map((label,i)=>`<button aria-label="Inspect ${label}" aria-pressed="${i===m}" onclick="selectIndustryMonth(${i+1})">${label}</button>`).join('')}</div>
 <div class="econFocus"><span>${months[m]} · ${macroFields[k][0]}</span><b>${macroNumber(k,s.x[k])}</b>${s.compare?`<small>${industryDiff(k,s.x[k]-s.ref[k])} vs current rules</small>`:''}</div>
 ${moneyMode()?cycleStrip(s):''}</section>`
}
function selectIndustryMonth(monthNumber){
 industryMonth=monthNumber;industryView()
}
function industryCards(s){
 const items=topicIndicators[economyLens]
 return `<div class="econKpis">${items.map(k=>`<button class="${k===industryField?'picked':''}" onclick="industryField='${k}';industryView()"><span>${macroFields[k][0]}</span>
 <b>${macroNumber(k,s.x[k])}</b><small>${s.compare?industryDiff(k,s.x[k]-s.ref[k])+' vs current':months[industryMonth-1]+' · '+(macroFields[k][1]||'USD')}</small></button>`).join('')}</div>`
}
function sectorView(s){
 const rows=s.path.sectors.filter(r=>r.month===industryMonth)
 const channels=[['retail_units','Retail'],['home_units','Bundles'],['intermediate_units','Inputs'],['public_units','Public'],['export_units','Exports'],['stock','Closing stock'],['scrap','Scrapped']]
 return `<section class="card sectorView"><div class="spread"><h2>Who bought the output?</h2>${badge(months[industryMonth-1]+' · lots',true)}</div>
 <div class="econKeys">${channels.map(([,label],i)=>`<span><i class="lot${i}"></i>${label}</span>`).join('')}</div>
 ${rows.map(r=>{
  const available=r.opening_stock+r.produced
  return `<div class="econSector"><div class="spread"><b>${run.industry.names[r.sector]}</b><span>${fmt(r.opening_stock)} carried + ${fmt(r.produced)} made</span></div>
  <div class="lotBar">${channels.map(([k,label],i)=>`<i title="${label} · ${fmt(r[k])}" class="lot${i}" style="width:${100*r[k]/Math.max(1,available)}%"></i>`).join('')}</div>
  <div class="econParts">${channels.filter(([k])=>r[k]).map(([k,label])=>`<span>${label} <b>${fmt(r[k])}</b></span>`).join('')}</div></div>`
 }).join('')}
 <details><summary>Suppliers, costs and profit</summary>
 ${table(['Industry','Active','Jobs','Price / lot','Inputs','Supplier sales','Profit','Loans'],rows.map(r=>`<tr><td>${run.industry.names[r.sector]}</td><td>${fmt(r.firms-r.closed)}</td><td>${fmt(r.filled)}</td><td>${money(r.quote,2)}</td>${['inputs','intermediate','profit','loans'].map(k=>`<td>${industryMoney(r[k])}</td>`).join('')}</tr>`).join(''))}
 <p>Materials supply manufacturing. Manufacturing supplies business services. Business services supply materials. Each lot of input supports up to five output lots next month. Firms import part of their inputs and any shortage. One retail sale uses three lots. A household bundle uses one from each sector.</p></details></section>`
}
function exportFactory(){
 const rows=economyState().path.companies[factoryId]
 saveCSV('Colorado-company-'+factoryId+'-2026.csv',[run.industry.columns,...rows])
}
function companyView(s){
 const register=s.path.companies
 if(!register[factoryId])factoryId=Number(Object.keys(register)[0])
 const row=register[factoryId].find(x=>x[0]===industryMonth)
 const select=Object.fromEntries(Object.entries(register).map(([id,a])=>[id,'#'+id+' · '+run.industry.names[a[0][1]]]))
 const title=`<div class="spread"><h2>Company books</h2><div class="wrap"><select aria-label="Company" onchange="factoryId=Number(this.value);industryView()">${options(select,factoryId)}</select><button onclick="exportFactory()">Company CSV ↓</button></div></div>`
 if(!row)return `<section class="card" id="firmBooks">${title}<p>This firm was not yet operating in ${months[industryMonth-1]}.</p></section>`
 const f=Object.fromEntries(run.industry.columns.map((k,i)=>[k,row[i]]))
 const sold=f.retail_units+f.home_units+f.intermediate_units+f.public_units+f.export_units
 const sales=f.revenue+f.local_sales+f.intermediate+f.procurement+f.exports
 const lines=(label,items,unit=x=>money(x,2))=>`<div><h3>${label}</h3>${items.map(([l,v])=>`<div class="econLine"><span>${l}</span><b>${unit(v)}</b></div>`).join('')}</div>`
 return `<section class="card" id="firmBooks">${title}
 <p>${months[industryMonth-1]} · ${f.closed?'Closed':'Operating'} · ${fmt(f.filled)} workers · ${money(f.quote,2)} per lot · CSV amounts in cents</p>
 ${f.founder?`<p>Household #${f.founder} owns 100% · Started ${months[register[factoryId][0][0]-1]} · ${bankRate(f.founder_bp)} chance · ${bankRate(f.founder_roll)} draw</p>`:''}
 ${f.lender?`<p>${run.industry.banks[f.lender-1]} · ${bankRate(f.loan_bp)} annual rate · Interest charged on opening debt at ${bankRate(f.charge_bp)}</p>`:''}
 <div class="econBooks">
 ${lines('Goods · lots',[['Opening stock',f.opening_stock],['Produced',f.produced],['Delivered',-sold],['Scrapped',-f.scrap],['Closing stock',f.stock]],fmt)}
 ${lines('Inputs · lots',[['Opening inputs',f.opening_supplies],['Used',-f.supplies_used],['Bought',f.inputs_bought],['Lost on closure',-f.lost_inputs],['Closing inputs',f.supplies]],fmt)}
 ${lines('Operating result',[['Sales',sales],['Subsidies',f.subsidy],['Wages & contributions',-f.payroll-f.contribution],['Supplies & overhead',-f.inputs-f.fixed],['Interest',-f.interest],['Tax & profit share',-f.corporate_tax-f.shared],['Cash profit',f.profit]])}
 ${lines('Cash',[['Opening cash',f.opening_cash],...(f.equity_in?[['Founder capital',f.equity_in]]:[]),['Cash profit',f.profit],['Net borrowing',f.borrowed-f.repaid],['Equipment',-f.investment],['Owner payout',-f.distribution],['Collateral sold',f.collateral],['Closing cash',f.capital]])}
 ${lines('Business credit',[['Opening debt',f.debt_open],['Borrowed',f.borrowed],['Repaid',-f.repaid],['Written off',-f.defaulted],['Closing debt',f.loans]])}
 ${lines('Receipts',[['Retail & bundles',f.revenue+f.local_sales],['Suppliers to firms',f.intermediate],['Public orders',f.procurement],['Exports',f.exports],['Sales',sales]])}
 </div></section>`
}
function industryAccounts(s){
 const sources={exports:'Exports',imported:'Imported inputs',imported_final:'Imported bundles',investment:'Imported equipment',trade_balance:'Modeled trade balance',procurement:'Public purchases',public_interest:'Interest on public debt',public_cash:'Public cash',public_debt:'Public debt',borrowed:'New business credit',interest:'Interest to credit fund',defaulted:'Write-offs',loans:'Loans outstanding',bank_cash:'Credit fund cash',bank_equity:'Credit fund equity',collateral:'External collateral sold'}
 const flows={households:'Households',companies:'Companies',landlords:'Landlords',deposits:'Deposits',treasury:'State',leave_fund:'Leave fund',external:'Outside sector',bank:'Credit fund',residual:'Unexplained difference'}
 if(moneyMode()){
  Object.assign(sources,{interest:'Interest to banks',bank_cash:'Bank reserves',bank_money:'Deposit liabilities',bank_equity:'Bank equity',base_issued:'Cumulative direct issue'})
  delete flows.residual
  Object.assign(flows,{deposits:'Tenant escrow',bank:'Banks · reserves less deposits',issuer:'Money issuer',residual:'Unexplained difference'})
 }
 const ledger=(heading,list)=>table([heading,...(s.compare?['Current rules',esc(s.label),'Change']:[esc(s.label)])],Object.entries(list).map(([k,l])=>`<tr><td>${l}</td>${(s.compare?[s.ref[k],s.x[k],s.x[k]-s.ref[k]]:[s.x[k]]).map(v=>`<td>${money(v,2)}</td>`).join('')}</tr>`).join(''))
 return `<section class="card"><div class="spread"><h2>Finance & trade</h2>${badge(months[industryMonth-1]+' · '+money(s.x.residual,2)+' unexplained',!!s.x.residual)}</div>
 <p>Trade covers exports less imports of production inputs, household bundles and machinery. ${moneyMode()?'The issuer funds household transfers. Bank flows include the change in deposit liabilities.':'Credit fund equity equals available cash plus outstanding loans at face value.'}</p>
 <details><summary>Trade, public finances and business credit</summary>${ledger('Item',sources)}</details>
 <details><summary>Cash changes across ${moneyMode()?'nine':'eight'} accounts</summary>${ledger('Sector',flows)}</details></section>`
}
function shockEvidence(s){
 const study=data.stress
 const effects=study?.effects[industryTitle]
 if(!s.shock)return ''
 if(!effects)return '<p>This preview shows one draw. No matching repeated study is available.</p>'
 const additional=study.additional[industryTitle]
 const indicators={august_jobs:'August employment',december_jobs:'December employment',job_months:'Job-months in 2026',august_short:'Homes with a shortfall in August',public_orders_usd:'Annual public purchases',state_balance_usd:'Annual state balance',written_off_usd:'Annual loan write-offs'}
 if(moneyMode())Object.assign(indicators,{august_index_bp:'August index · points',december_index_bp:'December index · points',august_rate_bp:'August rate · pp',new_firms:'Startups this year',surviving:'Startups active in December',issue_usd:'Direct money issue',optional_usd:'Discretionary purchases',borrowing_usd:'New bank lending'})
 const cell=(k,r)=>{
  const show=n=>k.endsWith('_usd')?industryMoney(n*100):k.endsWith('_bp')?(n/100).toFixed(2):fmt(n)
  return `<td><b>${show(r.mean)}</b> <small>${r.low==null?'No variation observed':'['+show(r.low)+', '+show(r.high)+']'}</small></td>`
 }
 return `<section class="card econEvidence"><div class="spread"><h2>How stable is the result?</h2>${badge(study.draws+' paired runs · 95% CI',true)}</div>
 <p>${esc(s.label)} · Average changes across seeds ${study.first}–${study.last}. The chart above follows seed ${run.config.seed} alone.</p>
 ${table(['Change','vs normal conditions',...(additional?['vs export slump alone']:[])],Object.entries(indicators).map(([k,l])=>`<tr><td>${l}</td>${cell(k,effects[k])}${additional?cell(k,additional[k]):''}</tr>`).join(''))}
 <p>Each interval describes uncertainty in a mean across synthetic populations, holding assumptions fixed. The intervals are pointwise. Real-world uncertainty and multiple comparisons are outside this calculation.</p></section>`
}
function shockCases(s){
 if(!s.shock)return ''
 const a=s.shock
 const job=v=>v<0?'—':'#'+(v+1)
 return `<section class="card"><div class="spread"><h2>Household budgets</h2>${badge('Annual change',true)}</div>
 ${bar({won:a.gained,lost:a.lost,tied:a.same},true)}
 <div class="econParts"><span>Higher margin <b>${fmt(a.gained)}</b></span><span>Unchanged <b>${fmt(a.same)}</b></span><span>Lower margin <b>${fmt(a.lost)}</b></span></div>
 <p>A larger margin can reflect spending cuts. These two examples show the extremes of the annual change. Choose a month above to inspect their accounts.</p>
 ${table(['Home',months[industryMonth-1],'Employer','Wages','Benefits',...(moneyMode()?['Direct issue','Invested','Owner pay']:[]),'Ordinary costs','Debt','Monthly margin','Annual change'],a.cases.map(c=>c.paths.map((path,i)=>{
  const r=path[industryMonth-1]
  return `<tr><td>#${c.home}</td><td>${i?esc(s.label):'Current rules'}</td><td>${job(r.job)}</td>${['wages','benefits',...(moneyMode()?['money_grant','startup_cash','owner_pay']:[]),'ordinary','debt','margin'].map(k=>`<td>${money(r[k])}</td>`).join('')}<td>${i?money(c.change):'—'}</td></tr>`
 }).join('')).join(''))}</section>`
}
function exportEconomy(){
 const s=economyState(),keys=Object.keys(s.x)
 const rows=(label,a)=>a.map(r=>[label,...keys.map(k=>r[k])])
 saveCSV('Colorado-economy-2026.csv',[['series',...keys],...(s.compare?rows('Current rules',s.base):[]),...rows(s.label,s.primary)])
}
function industryView(){
 if(!run.industry){
  $('#stage').innerHTML=head('Economy','Linked industries are off.')+`<section class="card"><p>Trace production, financing and household spending through the year. ${fixed?'Open economy.html to compare four saved scenarios.':'Run the model with linked industries to preview a shock.'}</p>${fixed?'':'<button class="primary" onclick="useEconomy({})">Enable linked industries</button>'}</section>`
  return
 }
 if(run!==industryRun){
  bindMonetary()
  industryRun=run;industryMonth=8;factoryId=1;industryMode=hasLaw()&&!baselineView?'proposal':'current'
  industryTitle=moneyMode()?'Money issue':'Export slump';industryShock=fixed&&data.shocks?.[industryTitle]
  if(industryShock)industryMode='shock'
 }
 const s=economyState(),normal=describeEconomy(run.industry.defaults)
 const modes={current:'Current rules',...(hasLaw()?{proposal:'With proposal'}:{}),...(industryShock?{shock:'Preview'}:{})}
 const tabs=Object.entries(modes).map(([k,v])=>`<button class="${industryMode===k?'current':''}" onclick="selectIndustryMode('${k}')">${v}</button>`).join('')
 const altered=describeEconomy(run.industry.settings)!==normal
 $('#stage').innerHTML=`<div class="economyPage">
 <div class="pageTitle"><div class="spread"><h1>Economy</h1><div class="wrap">${Object.keys(modes).length>1?'<div class="tabs">'+tabs+'</div>':''}<button onclick="exportEconomy()" title="Monthly ledger in cents, lots and counts">Year CSV ↓</button></div></div>
 <p>Colorado · 2026 · ${fmt(run.config.households)} synthetic households · ${esc(describeEconomy(run.industry.settings))}</p></div>
 <section class="card econStress"><div class="spread"><h2>Test a shock</h2>${fixed?badge('Saved scenarios',true):'<button class="link" onclick="economySetup()">Custom shock →</button>'}</div>
 <div class="wrap">${Object.keys(run.industry.presets).map(label=>`<button aria-pressed="${!!s.shock&&industryTitle===label}" onclick="testEconomy('${label}')">${label}</button>`).join('')}</div>
 <p>${s.shock?esc(shockNotes[industryTitle]||describeEconomy(s.controls))+' · Preview under current laws. Your draft stays unchanged.':'Replay the same residents and firms under current laws. Presets replace economic settings for the year.'}</p>
 ${fixed?'':`<div class="wrap">${s.shock?'<button class="primary" onclick="useEconomy(industryShock.settings)">Apply to model</button>':''}${altered?'<button onclick="useEconomy(run.industry.defaults)">Restore normal conditions</button>':''}</div>`}</section>
 ${lensPicker()}${industryCards(s)}${industryChart(s)}
 ${economyLens==='money'?monetaryView(s):economyLens==='founders'?founderView(s):sectorView(s)}
 ${shockEvidence(s)}${shockCases(s)}${companyView(s)}${industryAccounts(s)}
 <div class="spread"><p>Monthly ledger CSV uses cents, lots and counts. Each line shows one synthetic economy.</p>
 <div class="wrap"><button onclick="go(20)">Agents</button><button onclick="go(19)">Long run</button><button onclick="go(21)">Scale & precision</button></div></div></div>`
}
