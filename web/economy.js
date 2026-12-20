let demKey='age', peopleMode='sim', statKey='job', econView='flows'
const dimensions={age:'Age',sex:'Sex',gender:'Gender',race:'Race',origin:'Hispanic origin',tone:'Skin tone',education:'Education',disability:'Disability'}
const compactCash=c=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',notation:'compact',maximumFractionDigits:2}).format(c/100)
const changeCash=v=>`<b class="${v===0?'dim':v>0?'up':'down'}">${v>0?'+':''}${compactCash(v)}</b>`
const dataRow=(label,base,bill,isMoney=true,good=1)=>`<tr><td>${label}</td><td>${nfmt(base,isMoney)}</td><td>${nfmt(bill,isMoney)}</td><td>${delta(bill-base,isMoney,good)}</td></tr>`
function peopleLinks(){
 return `<div class="topSwitch"><button class="${page===6&&peopleMode==='sim'?'selected':''}" onclick="peopleMode='sim';go(6)">Residents</button><button class="${page===6&&peopleMode==='survey'?'selected':''}" onclick="peopleMode='survey';go(6)">Survey evidence</button><button class="${page===0?'selected':''}" onclick="go(0)">Households</button></div>`
}
function populationView(){
 if(demKey==='gender'||demKey==='tone')return supplementaryView()
 const s=run.society,n=s.all.n
 const rows=s.groups[demKey],observed=data.evidence.groups[demKey]
 const isSurvey=peopleMode==='survey'
 const scope=`<div class="note">ACS records sex and separates race from Hispanic origin. Gender uses a separate Colorado survey. Skin tone shows uncertainty bounds. These group labels never set hiring, rental or price priorities. Age determines eligibility for age-based transfers.</div>`
 const controls='<div class="popControls">'+pills(dimensions,demKey,'setDem')+'</div>'
 if(isSurvey){
 const employment=statKey==='job'
 const label=x=>employment?pct(x):money(x*100)
 const gap=x=>employment?fmt(x)+' pp':money(x*100)
 $('#stage').innerHTML=peopleLinks()+head('What does the survey show?',`2024 ACS · Colorado · ${fmt(data.evidence.records)} respondents living in households · 80 replicate weights`)+`
 <section class="card"><div class="spread"><h2>Observed group differences</h2>${pills({job:'Employment',wage:'Wage income'},statKey,'setStat')}</div>
 <div class="space">${controls}</div><p>${employment?'Employed share of civilian adults aged 18+, including people outside the labor force.':'Mean annual wage and salary income per civilian adult aged 18+, including zero earnings. Survey-year USD.'}</p>
 ${table(['Group','Sample adults','Estimate','Everyone else','Gap','± 90% margin','Gap vs zero'],observed.map(r=>{
 const x=r[statKey]
 return `<tr><td>${r.label}</td><td>${fmt(r.n)}</td>${x?`<td>${label(x.mean)}</td><td>${label(x.other)}</td><td>${gap(x.gap)}</td><td>${gap(x.moe90)}</td><td>${badge(x.distinguishable?'Detectable':'Uncertain',!x.distinguishable)}</td>`:'<td colspan="5">Outside adult sample or too few observations</td>'}</tr>`
 }).join(''))}
 <p>Each gap compares the group with all other eligible adults. A detectable gap has a 90% interval excluding zero under the Census replicate-weight method. Unadjusted comparisons overlap and have no correction for multiple tests. Differences in age, hours and other factors may explain part of a gap.</p></section>
 <div class="card"><h2>From the survey to the model</h2>
 <p>Household income, tenure, children and labor participation set the starting mix. We sample residents by household type, role and age band. The employment statistic above covers a broader population than the single job seeker per participating home in Markets.</p>
 <p>Research guides the choice of groups. National studies describe differences by <a target="_blank" rel="noopener" href="https://www.bls.gov/opub/reports/race-and-ethnicity/2024/home.htm">race, ethnicity and sex</a>, <a target="_blank" rel="noopener" href="https://www.bls.gov/careeroutlook/2025/data-on-display/education-pays.htm">education</a> and <a target="_blank" rel="noopener" href="https://www.bls.gov/news.release/pdf/disabl.pdf">disability</a>. <a href="https://www.pewresearch.org/race-and-ethnicity/2021/11/04/majority-of-latinos-say-skin-color-impacts-opportunity-in-america-and-shapes-daily-life/" target="_blank" rel="noopener">Pew’s study of skin tone</a> uses a separate survey of Hispanic adults.</p>
 <p><a href="https://api.census.gov/data/2024/acs/acs1/pums/variables.html" target="_blank" rel="noopener">ACS variables ↗</a> &nbsp; <a href="https://www.census.gov/programs-surveys/acs/microdata/documentation/2024.html" target="_blank" rel="noopener">Survey weights and accuracy ↗</a></p>${scope}</div>`
 return
 }
 const sorted=rows.filter(r=>r.n>=30).slice().sort((a,b)=>b.change-a.change)
 const leader=sorted[0],last=sorted.at(-1)
 const max=Math.max(1,...rows.map(r=>Math.abs(r.change)))
 $('#stage').innerHTML=peopleLinks()+head('Who benefits?',`${fmt(n)} synthetic residents · ${months[run.config.start-1]}–Dec 2026 · ${packageName(run.policy)}`)+`
 <div class="grid4">${kpi('Gain per resident',delta(s.all.change,true),'Mean budget change') }${kpi('Gained',fmt(s.all.won),pct(100*s.all.won/n)+' of residents') }${kpi('Lost',fmt(s.all.lost),fmt(s.all.equal)+' unchanged') }${kpi('Cash beneficiaries',fmt(s.all.recipients),compactCash(s.all.benefits)+' paid out')}</div>
 <section class="card"><div class="spread">${controls}${fixed?'':`<a class="small" href="/api/residents?run=${data.serial}">Export residents CSV ↓</a>`}</div>
 <div class="space">${leader&&last!==leader?`<b>Highest mean change</b> · ${leader.label} &nbsp; ${delta(leader.change,true)} &nbsp;&nbsp; <b>Lowest</b> · ${last.label} &nbsp; ${delta(last.change,true)}`:''}</div>
 ${table(['Group','Residents','Share','ACS share¹','Mean change','Median','Gained','Same','Lost'],rows.map(r=>`<tr><td><b>${r.label}</b>${r.n<30?' *':''}</td><td>${fmt(r.n)}</td><td>${pct(r.n*100/n)}</td><td>${pct(observed.find(x=>x.label===r.label).population*100/data.evidence.population)}</td><td>${delta(r.change,true)}<div class="tinyBar"><i style="width:${100*Math.abs(r.change)/max}%;background:var(--${r.change<0?'loss':'gain'})"></i></div></td><td>${delta(r.median,true)}</td><td>${fmt(r.won)}</td><td>${fmt(r.equal)}</td><td>${fmt(r.lost)}</td></tr>`).join(''))}
 <p>Changes use each person's equal share of the home budget after expenses. ¹ Colorado 2024 ACS population in occupied housing units. * Groups under 30 residents are excluded from the headline comparison.</p></section>
 <section class="card"><h2>Income, transfers and shortfalls</h2>
 ${table(['Group','Take-home / mo','Recipients','Benefits total','Benefits / person','Taxes / person','Shortfall'],rows.map(r=>`<tr><td>${r.label}</td><td>${money(r.income)}</td><td>${fmt(r.recipients)}</td><td>${money(r.benefits)}</td><td>${money(r.per_person)}</td><td>${money(r.tax)}</td><td>${pct(r.short)}</td></tr>`).join(''))}
 <p>Cash benefits go to eligible individuals, including children. Take-home resources, personal and retail tax and worker premiums are shared within a home. Shortfalls count residents in a home with debt or a missed basket at least once. Payments and taxes cover the full comparison period.</p></section>
 <section class="card"><h2>Access to work</h2>
 ${table(['Group','Participants','Job access · base','With bill','Change, pp','Pay / month'],rows.map(r=>`<tr><td>${r.label}</td><td>${fmt(r.workers)}</td><td>${pct(r.base_job)}</td><td>${pct(r.job)}</td><td>${r.job==null?'—':delta(r.job-r.base_job)}</td><td>${r.pay==null?'—':money(r.pay)}</td></tr>`).join(''))}
 <p>Only focal job seekers compete. Pay includes months without work. Access means the share of their months with a position. A dash means no eligible participants.</p></section>${scope}${footer()}`
}
function setDem(key){demKey=key;populationView()}
function setStat(key){statKey=key;populationView()}
function changeEconomy(key){econView=key;economy()}
function economy(){
 const x=run.baseline_totals,y=run.policy_totals,s=run.society,a=s.base,b=s.bill,person=s.all
 const fields=[['Worker pay','payroll'],['Business profit','companies'],['Landlord profit','landlords'],['State balance','treasury'],['Resident margin','net']]
 const financial=fields.map(([title,k])=>({title,k,v:y[k]-x[k]}))
 const magnitude=Math.max(1,...financial.map(r=>Math.abs(r.v)))
 const positive=financial.filter(r=>r.v>0).sort((a,b)=>b.v-a.v)[0]
 const negative=financial.filter(r=>r.v<0).sort((a,b)=>a.v-b.v)[0]
 const changes=financial.map(({title,k,v})=>`<div class="diverge"><span>${title}</span><div class="railBar"><i style="${v<0?'right':'left'}:50%;width:${49*Math.abs(v)/magnitude}%;background:var(--${v<0?'loss':'gain'})"></i></div><b title="${money(v,2)}">${changeCash(v)}</b></div>`).join('')
 const lead=positive||negative?`${positive?'Largest gain · <b>'+positive.title+'</b> '+changeCash(positive.v):'No positive changes'} &nbsp; ${negative?'Largest loss · <b>'+negative.title+'</b> '+changeCash(negative.v):''}`:'Both scenarios produce identical sector results.'
 let details=''
 if(econView==='flows'){
 const accounts={households:'Residents’ cash',companies:'Business cash',landlords:'Property owners',treasury:'State treasury',leave_fund:'Public leave fund',deposits:'Deposit escrow',external:'Outside economy'}
 details=table(['Net cash flow','Baseline','With bill','Change'],Object.entries(accounts).map(([k,t])=>dataRow(t,a.accounts[k],b.accounts[k])).join(''))+'<p>Monthly cash movements summed across the policy window. The seven accounts balance to zero. Household cash includes spending and payments of previous debts. Opening capital for new firms enters at the fork.</p>'
 }else if(econView==='output'){
 details=table(['Market activity','Baseline','With bill','Change'],[dataRow('Gross sales',a.gross,b.gross),dataRow('External orders',x.exports,y.exports),dataRow('Local retail',x.consumption,y.consumption),dataRow('Goods inputs',x.inputs,y.inputs),dataRow('Sales less goods inputs',a.production,b.production),dataRow('Wage bill',x.payroll,y.payroll),dataRow('Pay per employed month',a.nominal_pay,b.nominal_pay),dataRow('Hours worked',x.worked,y.worked,false),dataRow('Mean basket before tax',a.basket,b.basket),dataRow('Mean monthly billed rent',a.average_rent,b.average_rent),dataRow('Operating firms in December',x.firms,y.firms,false),dataRow('Closures',x.closed,y.closed,false,-1)].join(''))+'<p>Firm sales cover external orders and local retail. The output proxy deducts goods inputs only and covers a fraction of the state economy. All totals refer to simulated agents.</p>'
 }else if(econView==='budget'){
 details=table(['Public flows','Baseline','With bill','Change'],[dataRow('Revenue',a.receipts,b.receipts),...Object.entries({income_tax:'Personal income tax',corporate_tax:'Corporate tax',sales_tax:'Sales tax',child_outlay:'Child allowance',senior_outlay:'Senior allowance',resident_outlay:'Universal dividend',credits:'Payroll credits',treasury:'Net treasury',leave_fund:'Separate leave fund'}).map(([k,t])=>dataRow(t,x[k],y[k]))].join(''))+'<p>The public balance covers modeled receipts and outlays. A deficit does not automatically trigger tax hikes, spending cuts or borrowing costs.</p>'
 }else{
 details=table(['Resident outcomes','Baseline','With bill','Change'],[dataRow('Take-home income',x.disposable,y.disposable),dataRow('Paid sick leave in payroll',a.paid_leave,b.paid_leave),dataRow('Direct cash benefits',x.benefits,y.benefits),dataRow('Personal taxes and premiums',a.taxes_paid,b.taxes_paid),dataRow('Median take-home per person',a.median,b.median),dataRow('Bottom 10% mean',a.poorest,b.poorest),dataRow('Top 10% mean',a.richest,b.richest),dataRow('Homes with a shortfall',a.short,b.short,false,-1),dataRow('Homes with closing debt',a.late,b.late,false,-1)].join(''))+`<p>Gini of shared disposable resources · ${a.gini?.toFixed(4)??'—'} → ${b.gini?.toFixed(4)??'—'}. Zero means equal resources. Each branch ranks people independently. These statistics cover the full policy window.</p>`
 }
 $('#stage').innerHTML=head('Colorado economy',`${packageName(run.policy)} · ${months[run.config.start-1]}–Dec 2026 · ${fmt(person.n)} people · ${fmt(run.firms_start)} firms · ${fmt(run.landlords)} landlords &nbsp; <button class="link" onclick="terms()">View bill</button>`)+`
 ${decisionBanner()}<div class="runStamp"><span>${fixed?'Saved report':data.elapsed?'Calculated in '+data.elapsed+' s':'Reference run'} · seed ${run.config.seed}</span>${fixed?'':`<button onclick="launch()" class="primary compact">▶ Run simulation</button>`}</div>
 <div class="grid4">${kpi('Resident gains',fmt(person.won),fmt(person.lost)+' lost · '+fmt(person.equal)+' unchanged') }
 ${kpi('Workers paid more',fmt(s.worker_won),fmt(s.worker_lost)+' paid less') }
 ${kpi('Cash benefits',compactCash(y.benefits),fmt(person.recipients)+' direct recipients') }
 ${kpi('State balance',compactCash(y.treasury),changeCash(y.treasury-x.treasury)+' vs base') }</div>
 <div class="sectorGrid"><section class="card"><div class="spread"><h2>Who gains ground?</h2>${badge('Change in USD')}</div>
 <div class="divergence">${changes}</div><div class="space">${lead}</div>
 <p>Payroll is gross. Profits and the treasury use net cash. Resident margin includes earnings and required spending. These measures overlap and cannot be summed or interpreted as political influence.</p></section>
 <section class="card"><h2>Where income goes</h2>
 <div class="shareBig">${pct(b.wages_pct)}</div><p>Payroll share of firm sales less goods inputs · ${pct(a.wages_pct)} at baseline.</p>
 <div class="metricLine"><span>People with higher margins</span><b>${pct(100*person.won/person.n)}</b></div>
 <div class="metricLine"><span>Positions in December</span><b>${fmt(y.jobs)} &nbsp; ${delta(y.jobs-x.jobs)}</b></div>
 <div class="metricLine"><span>Profitable companies</span><b>${b.positive_firms} / ${b.active_firms}</b></div>
 <div class="metricLine"><span>Firms closed</span><b>${y.closed} &nbsp; ${delta(y.closed-x.closed,false,-1)}</b></div>
 <button onclick="go(7)" class="link space">Who can pass or block the bill? →</button></section></div>
 <section class="card"><div class="spread"><h2>Economic accounts</h2>${pills({flows:'Cash flows',output:'Production',budget:'Government',citizens:'Living standards'},econView,'changeEconomy')}</div>${details}</section>
 <section class="card"><h2>Who earned more?</h2>
 ${table(['Group','Agents','Gained','Same','Lost','Total change'],[`<tr><td>Workers · wages</td><td>${fmt(run.labor_pool)}</td><td>${fmt(s.worker_won)}</td><td>${fmt(run.labor_pool-s.worker_won-s.worker_lost)}</td><td>${fmt(s.worker_lost)}</td><td>${delta(y.payroll-x.payroll,true)}</td></tr>`,...run.actors.map(x=>`<tr><td>${x.group} · profit</td><td>${x.n}</td><td>${x.won}</td><td>${x.tied}</td><td>${x.lost}</td><td>${delta(x.total,true)}</td></tr>`)].join(''))}
 <p>Only incumbents enter matched profit comparisons. ${y.entrants} new firms are included in aggregate cash flows. A higher wage can coincide with fewer months of work.</p></section>
 <div class="wrap"><button onclick="go(6)">Explore population →</button><button onclick="go(1)">Play monthly markets →</button><button onclick="go(2)">Compare reforms →</button></div>${footer()}`
}
