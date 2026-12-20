let demKey='age', statKey='job'
const dimensions={age:'Age',sex:'Sex',gender:'Gender',race:'Race',origin:'Hispanic origin',tone:'Skin tone',education:'Education',disability:'Disability'}
const compactCash=c=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',notation:'compact',maximumFractionDigits:2}).format(c/100)
const changeCash=v=>`<b class="${v===0?'dim':v>0?'up':'down'}">${v>0?'+':''}${compactCash(v)}</b>`

function peopleLinks(){
 return `<div class="topSwitch"><button class="${page===6?'selected':''}" onclick="go(6)">Group outcomes</button><button class="${page===11?'selected':''}" onclick="openEvidence('age')">Survey evidence</button>${comparing()?`<button class="${page===0?'selected':''}" onclick="go(0)">Household detail · ${months[run.config.start-1]}–Dec</button>`:''}</div>`
}
function populationView(){
 if(demKey==='gender'||demKey==='tone')return supplementaryView()
 const observed=data.evidence.groups[demKey]
 const scope=`<div class="note">ACS records sex and separates race from Hispanic origin. Gender uses a separate Colorado survey. Skin tone shows uncertainty bounds. These group labels never set hiring, rental or price priorities. Age determines eligibility for age-based transfers.</div>`
 const controls='<div class="popControls">'+pills(dimensions,demKey,'setDem')+'</div>'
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
}
function setDem(key){demKey=key;populationView()}
function setStat(key){statKey=key;populationView()}

