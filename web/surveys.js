let sensitivityGroup='latino',sensitivityShare=15
function supplementaryView(){
 const sections=peopleLinks()+head(demKey==='gender'?'Gender in Colorado':'Skin tone and uncertainty','Supplementary analysis · distinct survey populations')
 const coverage=comparing()?`<div class="note space">Policy effects · ${months[run.config.start-1]}–Dec 2026 · entire implementation period</div>`:`<div class="note space">Run a comparison to see how group assumptions affect the distribution of gains.</div>`
 const controls=`<div class="card popControls">${pills(dimensions,demKey,'setDem')}</div>`
 if(demKey==='gender'){
 const g=run.society.gender
 $('#stage').innerHTML=sections+controls+`<section class="card"><div class="spread"><h2>Colorado Health Access Survey</h2>${badge('Observed · 2025')}</div>
 <p>${fmt(g.adults)} adults with known age · complete-sample population weights. Survey gender categories are distinct from the ACS sex variable.</p>
 ${table(['Reported group','Sample','Adult share','Employment','Age 18–34','35–54','55+'],g.groups.map(r=>`<tr><td>${r.label}</td><td>${fmt(r.n)}</td><td>${pct(r.share)}</td><td>${pct(r.employment)}</td>${r.age_weights.map(w=>'<td>'+pct(w*100)+'</td>').join('')}</tr>`).join(''))}
 <p>Employment includes self-employment and employees including military service. Nonresponses to employment are excluded from that rate. Small samples have substantial uncertainty. <a target="_blank" rel="noopener" href="https://www.coloradohealthinstitute.org/research/download-2025-chas-data">Public file and dictionary ↗</a></p></section>
 ${coverage} ${comparing()?`<section class="card"><div class="spread"><h2>What would age composition alone imply?</h2>${badge('Scenario')}</div><p>We reweight the simulated outcomes for three age bands using each group's estimated age mix. Within each band all groups receive the same average. No individual gender is assigned.</p>
 ${table(['Age mix of group','Mean margin change','Share gaining','Direct transfers / adult'],g.groups.map(r=>`<tr><td>${r.label}</td><td>${r.change==null?'—':delta(r.change,true)}</td><td>${pct(r.gain)}</td><td>${r.benefit==null?'—':money(r.benefit,2)}</td></tr>`).join(''))}
 <div class="note">This calculation measures sensitivity to the age mix only. It cannot estimate a gender effect, discrimination or the real outcomes of any gender group.</div></section>`:''}${footer()}`
 }else{
 $('#stage').innerHTML=sections+controls+`<section class="card"><h2>How much can we learn without linked data?</h2>
 <p>Neither linked Colorado input supplies individual skin tone. For a hypothetical group of a specified size, compare the smallest and largest possible changes consistent with the completed run. No skin tone is assigned to anyone.</p>
 ${coverage}${comparing()?`<div class="space">${pills({latino:'Hispanic adults',all:'All adults'},sensitivityGroup,'setSensitivityGroup')}</div>
 <label for="scenarioPct">Assumed group share</label><div class="scenarioInput"><input type="range" id="scenarioPct" min="1" max="100" step="1" value="${sensitivityShare}" oninput="sensitivityShare=Number(this.value);bounds()"><b id="chosenPct"></b></div>
 <div id="bounds"></div><p>The lower and upper bounds take the lowest and highest budget changes possible for a group of that size. The observed data cannot tell where the group falls within the interval.</p>`:''}</section>
 <div class="card"><h3>Why start at 15%?</h3><p>In a <a target="_blank" rel="noopener" href="https://www.pewresearch.org/race-and-ethnicity/2021/11/04/majority-of-latinos-say-skin-color-impacts-opportunity-in-america-and-shapes-daily-life/">2021 Pew survey of U.S. Hispanic adults</a>, 15% selected tones 5–10 and 80% selected 1–4 on its scale. This nationwide comparison provides an adjustable example. Colorado prevalence and group membership remain unknown.</p></div>${footer()}`
 if(comparing())bounds()
 }
}
function setSensitivityGroup(v){sensitivityGroup=v;supplementaryView()}
function bounds(){
 $('#chosenPct').textContent=sensitivityShare+'%'
 const pool=run.society.unknown[sensitivityGroup],r=pool.values[sensitivityShare-1]
 $('#bounds').innerHTML=r?`<p>${fmt(r.n)} of ${fmt(pool.n)} simulated adults</p><div class="grid3 space">${kpi('Lowest mean',money(r.lower,2),'Budget change per adult') }${kpi('Highest mean',money(r.upper,2),'Budget change per adult') }${kpi('Number gaining',fmt(r.fewest)+' – '+fmt(r.most),'Full possible range')}</div>`:'No matching adults in this draw.'
}
