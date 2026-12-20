// Distinct households, assigned before the two paths diverge.
const benefitCuts={roles:'Work & ownership',assets:'Type of stake',income:'Starting income',tenure:'Housing',family:'Children',liquidity:'Starting savings',district:'District'}
const benefitFields={margin:'Money left after costs',disposable:'Take-home resources',wages:'Gross worker pay',profit_pay:'Employee profit share',other_income:'External income',benefits:'Public transfers',taxes:'Taxes & premiums',housing:'Housing costs',needs:'Other essential costs',owner_pay:'Cash paid to owners',company_result:'Company profit share',rental_result:'Rental profit share',retained:'Retained profit share',company_capital:'Closing company capital',funds:'Closing net funds',debt:'Closing debt'}
const stakeMode=()=>marketOptions.ownership_model[2][run.config.ownership_model]
const benefitIndicators={
 income_share_pct:['Income share','Share of all take-home resources received by this group over the selected months.'],
 funds_share_pct:['Share of positive net funds','Cash plus deposits less debt at the end of the last month. This share uses positive balances only and excludes real estate and business stakes.'],
 tax_burden_pct:['Tax burden','Income and sales taxes plus employee premiums, divided by gross household receipts including transfers and distributions.'],
 transfers_monthly:['Public transfers per resident','Direct public payments divided by residents and months, before other spending.'],
 purchasing_monthly:['Purchasing power per resident','Monthly take-home income per resident at January basket prices. The index covers one retail basket with a fixed district mix.'],
 moved_up_pct:['Moved up in net funds','Share of homes ending in a higher fifth of the net funds distribution than at the start of January. Tied balances share a rank.'],
 moved_down_pct:['Moved down in net funds','Share ending in a lower fifth of the net funds distribution than at the start of January. Ranks can fall while cash rises.'],
 secure_pct:['No shortfalls','Share of homes with no unpaid bills or missed purchases in any selected month.']
}
const benefitRates=Object.fromEntries(Object.entries(benefitIndicators).map(([k,v])=>[k,v[0]]))
const benefitUnit=k=>k.endsWith('_pct')?'%':'USD per month'
function benefitDisplay(key,v,change=false){
 if(!Number.isFinite(v))return '—'
 if(key.endsWith('_monthly')&&Math.abs(v)>=.5)return (change&&v>0?'+':'')+money(v,2)
 if(!key.endsWith('_pct'))return benefitCash(v,change)
 const prefix=v<0?'−':change&&v>0?'+':''
 return prefix+(v&&Math.abs(v)<.005?'&lt;0.01':Math.abs(v).toFixed(2))+(change?' pp':'%')
}
const shareOf=(v,total)=>total>0?pct(v*100/total):'—'
let benefitCut='roles',benefitField='margin',benefitScale='mean',benefitFocus=''
function benefitMetric(g,i,k=benefitField){
 if(benefitIndicators[k])return g.paths[i][k]
 return g.paths[i][k]/(benefitScale==='mean'?g.homes:1)
}
function groupAmount(g){
 const a=benefitMetric(g,0),b=benefitMetric(g,branch())
 return Number.isFinite(a)&&Number.isFinite(b)?(comparing()?b-a:a):null
}
function benefitCash(v,signed=false){
 const val=Math.abs(v)
 if(val>0&&val<.5)return (v<0?'−':signed?'+':'')+'&lt;$0.01'
 const amount=val>=10000000?compactCash(val):money(val, val<100000?2:0)
 return (v<0?'−':signed&&v>0?'+':'')+amount
}
function benefitScaleSet(v){benefitScale=v;benefitView()}
function benefitPlan(){
 const b=scopeData.beneficiaries
 const rows=b.groups[benefitCut].map((g,index)=>({g,index,v:groupAmount(g)}))
 rows.sort((a,b)=>(a.v===null)-(b.v===null)||b.v-a.v)
 const focus=rows.find(({g})=>g.label===benefitFocus) || rows[0]
 return {b,rows,focus:focus.g}
}
function selectBenefit(i){
 benefitFocus=scopeData.beneficiaries.groups[benefitCut][i].label
 benefitView()
 $('#role'+i)?.focus?.({preventScroll:true})
}
function benefitPlot(rows,focus){
 const values=rows.map(r=>r.v).filter(Number.isFinite)
 const hi=Math.max(0,...values),lo=Math.min(0,...values)
 const span=(hi-lo)||1,origin=-lo/span*100
 const baseline=!comparing()
 const cost=['taxes','debt','housing','needs','tax_burden_pct','moved_down_pct'].includes(benefitField)
 const metric=benefitIndicators[benefitField],unit=benefitUnit(benefitField)
 const closing=/^(moved_|funds_share)|^(funds|debt|company_capital)$/.test(benefitField)
 return `<section class="card incidencePlot">
 <div class="spread"><h2>${baseline?'Under current rules':'Change from current rules'}</h2><button class="link" onclick="exportBenefits()">${icon('export',15)} CSV</button></div>
 <div class="incControls">
 <label>Group by<select aria-label="Group by" onchange="benefitCut=this.value;benefitFocus='';benefitView()">${options(benefitCuts,benefitCut)}</select></label>
 <label>Measure<select aria-label="Household measure" onchange="benefitField=this.value;benefitFocus='';benefitView()"><optgroup label="Household and business accounts">${options(benefitFields,benefitField)}</optgroup><optgroup label="Shares and living standards">${options(benefitRates,benefitField)}</optgroup></select></label></div>
 <div class="spread incUnit">${metric?`<b>${unit==='%'&&!baseline?'Percentage points':unit}</b>`:pills({mean:'Per home',total:'Group total'},benefitScale,'benefitScaleSet')}<small>${closing?'End of '+months[scopeData.hi-1]:windowName()}${metric?'':' · USD'}</small></div>
 ${metric?`<p class="incDefinition">${metric[1]}${values.length<rows.length?' A dash indicates missing prices or a zero denominator.':''}</p>`:''}
 <div class="incBars">${rows.map(({g,index,v})=>{
 const w=100*Math.abs(v)/span
 return `<button class="incRow" id="role${index}" aria-pressed="${g===focus}" onclick="selectBenefit(${index})"><span><strong>${esc(g.label)}</strong><small>${fmt(g.homes)} homes</small></span>
 <span class="incTrack" style="--origin:${origin}%"><i style="left:${Math.max(0,origin-(v<0?w:0))}%;width:${w}%;background:${(v<0)!==cost?'#d86f4a':'#008878'}"></i></span>
 <b>${benefitDisplay(benefitField,v,!baseline)}</b>${icon('chevron',14)}</button>`
 }).join('')}</div>
 <div class="incHint">${benefitCut==='roles'?'Worker means someone in the modeled job market, including job seekers. Owner means a home with a stake in a firm or rental business.':'Each household belongs to exactly one row. Group membership stays fixed in both paths.'} ${cost?'Lower is favorable on this measure.':''} Select a row to inspect the group.</div></section>`
}
function shareLine(label,v,total,color){
 const width=total>0?Math.max(0,Math.min(100,v*100/total)):0
 return `<div class="incFraction"><span>${label}</span><b>${shareOf(v,total)}</b><div><i style="width:${width}%;background:${color}"></i></div></div>`
}
function benefitSummary(group,total){
 const isCompare=comparing(),curr=group.paths[branch()],all=total.paths[branch()]
 const n=group.homes,a=group.paths[0],change=curr.margin-a.margin
 const canOpen=!fixed||Object.values(run.examples).includes(group.example)
 const near=isCompare?group.won:curr.positive
 const line=isCompare?`${fmt(group.won)} gained · ${fmt(group.lost)} lost · ${fmt(n-group.won-group.lost)} unchanged`:`${fmt(curr.positive)} of ${fmt(n)} homes covered costs with money to spare`
 return `<aside class="card incDetail"><div class="eyebrow">Selected group · ${fmt(group.residents)} residents</div>
 <h2>${esc(group.label)}</h2>
 <div class="incHero"><strong>${shareOf(near,n)}</strong><span>${isCompare?'had more left after costs':'had money left after costs'}</span></div>
 <div class="incOutcome">${line}</div>
 <div class="incPair"><div><small>${isCompare?'Mean change':'Mean left'} per home</small><b>${benefitCash((isCompare?change:curr.margin)/n,isCompare)}</b></div>
 <div><small>${isCompare?'Median change':'Median left'}</small><b>${benefitCash(isCompare?group.medianChange:curr.median,isCompare)}</b></div></div>
 <h3>Share of the sample</h3>
 ${shareLine('Households',n,total.homes,'#9bacc3')}
 ${shareLine('Take-home income',curr.disposable,all.disposable,'#098879')}
 ${shareLine('Company capital¹',curr.company_capital,all.company_capital,'#426dba')}
 ${shareLine('Rental units',group.units,total.units,'#aa8045')}
 <p>¹ Closing capital in locally held firms.</p>
 ${canOpen?`<button class="link" onclick="openHome(${group.example})">Example household #${group.example} ${icon('arrow',15)}</button>`:''}</aside>`
}
function benefitContext(g){
 const stats=Object.keys(benefitRates).map(k=>{
  const [a,b]=g.paths.map(p=>p[k])
  const difference=a==null||b==null?null:b-a
  return `<tr class="${benefitField===k?'picked':''}"><td>${benefitRates[k]}</td><td>${benefitDisplay(k,a)}</td>${comparing()?`<td>${benefitDisplay(k,b)}</td><td>${benefitDisplay(k,difference,true)}</td>`:''}</tr>`
 })
 let politics=''
 if(benefitCut==='roles'&&comparing()){
  const r=politicalResponse(),role=r.rows.find(x=>x.label===g.label)
  const active=role&&r.strength&&r.mass&&!sessionEnabled()
  const message=active?`This group has ${shareOf(role.weight*g.homes,r.mass)} of the assumed advocacy weight. Its contribution to the vote shift is ${benefitDisplay('vote_pct',r.strength*role.weight*(role.won-role.lost)/r.mass,true)}.`:'Group influence is off for this comparison.'
  politics=`<div class="incVoice"><div><b>Political influence · hypothetical</b><p>${message} The vote model uses the full proposal period. Weights are user assumptions.</p></div><button onclick="powerSwitch('vote')">Test group influence</button></div>`
 }
 return `<section class="card incStandards"><h2>${esc(g.label)} · shares and living standards</h2>
 ${numbersTable('Measure',stats)}
 <p>Dollar figures are monthly averages per resident. Purchasing power uses January basket prices. Net funds include deposits and subtract debt. We compare each home’s rank in fifths from January opening to ${months[scopeData.hi-1]} closing. Select a measure in the chart above for its definition.</p>
 ${politics}</section>`
}
function benefitLedger(g){
 const s=g.paths[branch()],n=benefitScale==='mean'?g.homes:1
 const rows=keys=>keys.map(k=>{
 const cost=['taxes','housing','needs'].includes(k)
 const [x,y]=g.paths.map(r=>r[k]*(cost?-1:1)/n)
 return `<tr class="${['margin','retained'].includes(k)?'picked':''}"><td>${benefitFields[k]}</td><td>${money(x,2)}</td>${comparing()?`<td>${money(y,2)}</td><td>${money(y-x,2)}</td>`:''}</tr>`
 })
 return `<section class="card incAccounts"><div class="spread"><h2>${esc(g.label)} · where the money went</h2>${badge((benefitScale==='mean'?'Per household':'Group total')+' · '+windowName(),true)}</div>
 <div class="incLedgers"><div><h3>Household budget</h3>
 ${numbersTable('USD',rows(['wages','profit_pay','other_income','benefits','owner_pay','taxes','housing','needs','margin']))}
 <p>${comparing()?`${fmt(g.crossedUp)} homes moved out of a deficit and ${fmt(g.crossedDown)} moved into one. Gains totaled ${benefitCash(g.gain)} and losses totaled ${benefitCash(g.loss)} across the group.`:`${fmt(s.short)} homes had an unpaid bill or missed an essential purchase in at least one month.`}</p></div>
 <div><h3>Business interests</h3>
 ${numbersTable('USD',rows(['company_result','rental_result','owner_pay','retained']))}
 <p>Profit shares include losses. Subtract the cash paid to owners to get retained profit. Only the payout enters the household budget. Amounts are rounded for display.</p>
 <div class="incPositions"><b>${fmt(g.stakes)}</b> company stakes <b>${fmt(g.units)}</b> rental units</div></div></div></section>`
}
function canTrySharing(){
 return !fixed&&data.serial===0&&!draftCount()&&!pendingText&&!proposalInput&&!marketDraft
}
async function trySharing(){
 if(!canTrySharing()||busy)return
 const previous={draft,config}
 draft={...data.base,sharing:2000}
 config={...run.config,start:4,agent_model:0,training_years:0,balanced:0,economy_model:0,behavior_model:1,ownership_model:1,payout:50}
 await launch(false)
 if(data.serial===0){
  draft=previous.draft;config=previous.config;rail()
  return
 }
 benefitCut='roles';benefitField='margin';benefitScale='mean';benefitFocus=''
 go(17)
}
function benefitView(){
 const {b,rows,focus}=benefitPlan(),all=b.total.paths[branch()],outside=b.outside[branch()]
 const owners=b.groups.roles.filter(g=>g.label==='Owner only'||g.label==='Worker and owner').reduce((n,g)=>n+g.homes,0)
 $('#stage').innerHTML=contextTop('Who benefits?','Compare household budgets with what the same households own. Choose a group to follow the money.',false)+
 `${canTrySharing()?`<section class="card incTrial"><div><h2>What if employees shared the profits?</h2>
 <p>From April, split 20% of positive after-tax profit among employees. This 0.10 example uses simplified exports and turns off personal skill checks. Both paths use adaptive decisions, ownership weighted by starting cash and a 50% owner payout target.</p></div>
 <button class="primary" onclick="trySharing()">Run profit-sharing example ${icon('arrow',15)}</button></section>`:''}
 <div class="incLayout">${benefitPlot(rows,focus)}${benefitSummary(focus,b.total)}</div>
 ${benefitLedger(focus)}
 ${benefitContext(focus)}
 <section class="card incFoot"><div class="spread"><h2>How ownership was assigned</h2><button class="link" onclick="go(14)">Models & agents ${icon('arrow',15)}</button></div>
 <p>${stakeMode()} · ${fmt(owners)} of ${fmt(b.total.homes)} households hold stakes. ${marketOptions.ownership_model[3][run.config.ownership_model]} The register is synthetic and fixed before any proposal. Company stakes split 70 / 30 and rental portfolios have one owner each.</p>
 <p>${run.config.payout}% payout target · ${money(all.owner_pay,2)} distributed. ${money(all.retained,2)} retained. ${outside.capital||outside.profit?`New firms have external owners. Their ${money(outside.profit,2)} profit and ${money(outside.capital,2)} capital are excluded from household shares.`:''} Operating capital excludes negative balances. It does not measure market wealth or political influence.</p>
 <div class="wrap"><button onclick="go(9)">Asset concentration</button><button onclick="go(7)">Who decides?</button>${benefitCut==='roles'&&comparing()?'':`<button onclick="powerSwitch('vote')">Test group influence</button>`}<button onclick="go(18)">Check historical rents</button><button onclick="go(19)">Long run</button></div></section>`+footer()
}
function exportBenefits(){
 const {b}=benefitPlan()
 const keys=Object.keys(benefitFields),rates=Object.keys(benefitRates)
 const rows=[['period','dimension','group','homes','residents','rental_units','path','seed','ownership','payout_pct','behavior',...keys.map(k=>k+'_USD'),...rates.map(k=>k.endsWith('_pct')?k:k+'_USD'),'homes_short','homes_above_costs','homes_gained','homes_lost']]
 for(const [key,groups] of Object.entries(b.groups))for(const g of groups)for(const i of (comparing()?[0,1]:[0])){
 const s=g.paths[i]
 rows.push([windowName(),key,g.label,g.homes,g.residents,g.units,i?'proposal':'baseline',run.config.seed,stakeMode(),run.config.payout,run.config.behavior_model,...keys.map(k=>s[k]/100),...rates.map(k=>k.endsWith('_pct')||s[k]==null?s[k]:s[k]/100),s.short,s.positive,i?g.won:'',i?g.lost:''])
 }
 saveCSV(fileTag()+'-beneficiaries.csv',rows)
}
