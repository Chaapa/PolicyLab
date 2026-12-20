function agentRecord(h,x,y){
 const positions=caseData.positions||[], adaptive=run.config.behavior_model
 const cols=[['months_seeking','Prior months seeking work'],['months_at_job','Prior months at the same job'],['months_short','Prior shortfall streak'],['reservation','Minimum acceptable offer · per hour'],['continuity','Staying bonus in decision · per hour'],['price_priority','Shopping distance discount · %']]
 const rows=cols.map(([key,label])=>rowNumbers(label,...[x,y].map(r=>key==='continuity'?(r.personal_continuity??r[key]):r[key]),['reservation','continuity'].includes(key)))
 const capital=['company_result','rental_result','owner_pay','company_capital']
 return `<section class="card incAgent"><div class="spread"><h2>${months[x.month-1]} · Decisions and ownership</h2>${run.agents?`<button class="link" onclick="fromJournal(${h.id},${x.month})">Skills & chances →</button>`:''}<button class="link" onclick="go(17)">Who benefits? →</button></div>
 <div class="incLedgers"><div><h3>${adaptive?'Adaptive memory':'Fixed preferences'}</h3>
 ${h.labor==='Outside modeled jobs'?'<p>No worker in this household competes for local jobs.</p>':''}
 ${numbersTable('At the start of the month',h.labor==='Outside modeled jobs'?[rows[2],rows[5]]:rows)}
 <p>${adaptive?'Prior shortfalls and unemployment lower the offer threshold. Longer service makes the current job more attractive.':'The household keeps a fixed threshold and staying bonus.'} The bonus changes rankings only. ${run.config.shop_model?'The selected shopping rule overrides the distance discount.':''}</p></div>
 <div><h3>Portfolio</h3>
 ${positions.length?`<p>${positions.map(p=>`${p.kind} #${p.id} · ${p.percent}%${p.units!=null?' · '+p.units+' units':''}`).join('<br>')}</p>
 ${numbersTable('Amount',capital.map(k=>rowNumbers(benefitFields[k],x[k],y[k])))}
 <p>Cash payments arrive after purchases and can be spent next month. Retained earnings stay in the business.</p>`:'<p>This household holds no modeled business stakes.</p>'}
 <button class="link" onclick="go(14)">View agent assumptions →</button></div></div></section>`
}
function historyCheck(){
 const check=data.rentHistory
 const rows=check.rows,all=rows.flatMap(r=>[r.base,r.prediction,r.observed,r.minimum,r.maximum])
 const lo=Math.floor(Math.min(...all)/5000)*5000,hi=Math.ceil(Math.max(...all)/5000)*5000
 const pos=x=>100*(x-lo)/(hi-lo||1)
 const compare=check.mae<check.flatMae?'lower than':check.mae>check.flatMae?'higher than':'equal to'
 const direction=rows.every(r=>r.error<0)?'The model underestimated rent in both years.':rows.every(r=>r.error>0)?'The model overestimated rent in both years.':'The size and direction of the errors differ by year.'
 $('#stage').innerHTML=`<div class="pageTitle"><div class="eyebrow">Colorado &nbsp; / &nbsp; Historical check &nbsp; / &nbsp; 2022–24</div><h1>How close was the rent model?</h1>
 <p class="subtitle">Start with one year of survey data, simulate twelve months of leases and compare the result with the next survey.</p></div>
 <section class="card pastRent"><div class="spread"><h2>Monthly contract rent</h2><button class="link" onclick="rentCSV()">${icon('export',15)} CSV</button></div>
 <div class="pastLead"><strong>${money(check.mae,2)}</strong><span>mean absolute error across two years, ${compare} <b>${money(check.flatMae,2)}</b> if rent stayed flat.<br>${direction}</span></div>
 <div class="pastLegend"><span>● Observed</span><span>◆ Simulated</span><span>○ Flat benchmark</span></div>
 <div class="rentScale"><div>${Array.from({length:5},(_,i)=>`<span>${money(lo+(hi-lo)*i/4)}</span>`).join('')}</div></div>
 ${rows.map(r=>`<div class="rentRow"><b>${r.end}</b><div class="rentLine">
 <div class="rentGap" style="left:${Math.min(pos(r.observed),pos(r.prediction))}%;width:${Math.abs(pos(r.observed)-pos(r.prediction))}%"></div>
 <i class="rentFlat" style="left:${pos(r.base)}%" title="Flat estimate · ${money(r.base,2)}"></i>
 <i class="rentPrediction" style="left:${pos(r.prediction)}%" title="Sample mean · ${money(r.prediction,2)}"></i>
 <i class="rentObserved" style="left:${pos(r.observed)}%" title="ACS · ${money(r.observed,2)}"></i>
 </div><strong>${money(r.error,2)}</strong></div>`).join('')}
 <p>Survey-year dollars · Error equals the simulated mean minus the observed mean.</p>
 ${table(['Period','Flat benchmark','Simulated','Observed','Error','Range across seeds'],rows.map(r=>`<tr><td>${r.start} → ${r.end}</td><td>${money(r.base,2)}</td><td>${money(r.prediction,2)}</td><td>${money(r.observed,2)}</td><td>${money(r.error,2)}</td><td>${money(r.minimum)} – ${money(r.maximum)}</td></tr>`).join(''))}
 </section>
 <section class="card"><h2>What this check covers</h2>
 <p>For each starting year, the housing engine draws ${fmt(check.sample)} paying renter households with survey weights, ${check.seeds.length} times. Survey income stays fixed. The same experimental lease rules apply in both years. There is no 2026 population or active proposal in this test.</p>
 <p>We add the simulated change in mean rent to the initial survey mean. The final mean includes households with a lease. Temporary stays at the end account for ${rows.map(r=>pct(r.temporary)+' in '+r.end).join(' and ')}. The range measures random variation across samples only.</p>
 <p>The annual surveys cover different households. The test compares rent levels. It cannot establish the effect of a law or validate employment, ownership or voting behavior.</p>
 <h3>US Census Bureau · Colorado ACS 1-year PUMS</h3>
 <div class="wrap">${check.sources.map(s=>`<a href="https://www.census.gov/programs-surveys/acs/microdata/access.${s.year}.html" target="_blank" rel="noopener">${s.year} · ${fmt(s.records)} records ↗</a>`).join('')}</div>
 </section>`
}
function rentCSV(){
 const cols=['start','end','base','prediction','observed','error','flatError','minimum','maximum','temporary']
 saveCSV('Colorado-rent-check.csv',[cols.map((k,i)=>i<2?k:i===9?'temporary_pct':k+'_USD'),...data.rentHistory.rows.map(r=>cols.map((k,i)=>i<2||i===9?r[k]:r[k]/100))])
}
