let designMode='text',focusRule='wage'
const ruleExamples={
 wage:[1600,1800,2000,2500],sharing:[500,1000,2000,5000],sick:[0,40,80,120],premium:[0,50,100,150],
 income:[0,350,500,600],business:[300,500,600,800],sales:[0,200,350,400],
 deposit:[0,50,100,150],screen:[0,100,150,300],late:[0,1],frequency:[6,18,24,36],rent_growth:[0,200,300,500],
 child:[100,200,300,500],hiring:[100,250,350,500],dividend:[50,75,150,300],senior:[100,200,250,500],entry:[5,10,20,50]
}
const scenarioNotes={
 'Workers and tenants':'How much of a pay increase stays in renters’ pockets?',
 'Higher wage floor':'Which workers gain pay, and do companies keep hiring?',
 'Tenant protection':'Can more renters secure a lease? Check owner profits too.',
 'Tax shift':'Who keeps more after a lower income tax and higher sales and corporate taxes?',
 'Family budget':'Compare families with children against other households.',
 'Small business support':'Do credits for filled jobs improve hiring and firm survival?',
 'Market entry':'Does adding competitors disperse sales and profits?',
 'Resident dividend':'Compare a universal cash payment with the cost of higher income tax.',
 'Senior support':'Do payments to older adults offset costs for other residents?',
 'No sales tax':'Is spending affected when the modeled retail tax disappears?',
 'Rent freeze':'Track renewals and the balance between owners and renters.',
 'Child payment only':'Isolate a monthly transfer without a tax increase.',
 'No leave premiums':'Compare wage deductions, company profits and the leave fund.',
 'More paid leave':'Measure how paid absences affect take-home pay and costs.', 'Worker profit sharing':'Distribute 20% of positive after-tax profit equally among employees. See what stays in the business.'
}
const extraScenarios={'No sales tax':{sales:0},'Rent freeze':{rent_growth:0},'Child payment only':{child:200},'No leave premiums':{premium:0},'More paid leave':{sick:96},'Worker profit sharing':{sharing:2000}}
function setDesigner(mode){designMode=mode;designer()}
function selectRule(key){focusRule=key;designer()}
function setRule(key,val){
 const r=data.rules[key]
 if(!Number.isFinite(val))return
 const v=Math.max(r.low,Math.min(r.high,Math.round(val)))
 draft[key]=v;preset=packageName(draft)
 if(key===focusRule&&$('#lawAmount')){
 $('#lawAmount').value=v/scale(key);$('#ruleRange').value=v/scale(key)
 $('#lawLabel').textContent=valueLabel(key,v)
 }
 const tag=$('#badge_'+key)
 if(tag){tag.innerText=valueLabel(key,v);tag.parentElement.classList.toggle('edited',v!==data.base[key])}
 if(key==='late'&&key===focusRule)designer()
 else reviewDraft()
 rail()
}
function resetDraft(){clearWriting();draft={...data.base};preset='No change';designer();rail()}
function stageOption(i){
 const name=Object.keys(scenarioNotes)[i]
 if(data.presets[name])return selectPackage(name)
 clearWriting();draft={...data.base,...extraScenarios[name]}
 preset=packageName(draft);designMode='sliders';focusRule=Object.keys(extraScenarios[name])[0];go(8)
}
function scenarioView(){
 return `<p class="space">Each example replaces the draft. You can edit every value before starting the simulation.</p><div class="scenarioGrid">${Object.entries(scenarioNotes).map(([name,note],i)=>{
 const entries=Object.entries(data.presets[name]||extraScenarios[name])
 return `<article class="card"><h3>${name}</h3><p>${note}</p><div class="scenarioLines">${entries.map(([key,v])=>`<div class="railLine"><span>${data.rules[key].label}</span><b>${valueLabel(key,data.base[key])} → ${valueLabel(key,v)}</b></div>`).join('')}</div>
 <button onclick="stageOption(${i})">Review scenario →</button></article>`
 }).join('')}</div>`
}
function ruleEditor(){
 const k=focusRule,r=data.rules[k],factor=scale(k),start=data.base[k],v=draft[k]
 const categories={Work:'Work',Tax:'Taxes',Housing:'Housing',Budget:'Payments',Competition:'Competition'}
 const keys=Object.keys(data.rules).filter(t=>data.rules[t].domain===r.domain)
 const step=k==='wage'?50:factor===100?10:r.unit.startsWith('USD')?25:['deposit','screen'].includes(k)?10:1
 const suffix={bp:'%',switch:'',months:'months','hours/year':'hours / year','cents/hour':'$ / hour'}[r.unit]??r.unit.replaceAll('/',' / ')
 const buttonGroup=`<div class="wrap quick">${ruleExamples[k].map(a=>`<button class="${r.unit==='switch'&&v===a?'active':''}" onclick="setRule('${k}',${a})">${valueLabel(k,a)}</button>`).join('')}<button class="link" onclick="setRule('${k}',${start})">Reset rule</button></div>`
 return `<section class="card ruleEditor"><div class="spread"><h2>Choose a rule</h2>${pills(categories,r.domain,'ruleSection')}</div>
 <div class="ruleChoices">${keys.map(key=>`<button onclick="selectRule('${key}')" class="${key===k?'active':''} ${draft[key]!==data.base[key]?'edited':''}">${data.rules[key].label}<b id="badge_${key}">${valueLabel(key,draft[key])}</b></button>`).join('')}</div>
 <div class="spread"><div><div class="eyebrow">Current · ${valueLabel(k,start)}</div><h2>${r.label}</h2></div>
 <button class="hintBtn" onclick="ruleCard('${k}')">Source & coverage ⓘ</button></div>
 <p>${r.scope}</p>
 ${r.unit==='switch'?buttonGroup:`<div class="amountLine"><div id="lawLabel">${valueLabel(k,v)}</div><div class="adjust">
 <button aria-label="Decrease" onclick="setRule('${k}',draft['${k}']-${step})">−</button>
 <input id="lawAmount" aria-label="Exact value" type="number" step="${1/factor}" min="${r.low/factor}" max="${r.high/factor}" value="${v/factor}" onchange="this.value===''?this.value=draft['${k}']/${factor}:setRule('${k}',Number(this.value)*${factor})">
 <button aria-label="Increase" onclick="setRule('${k}',draft['${k}']+${step})">+</button>
 <small>${suffix}</small></div></div>
 <input type="range" id="ruleRange" aria-label="${r.label}" min="${r.low/factor}" max="${r.high/factor}" step="${1/factor}" value="${v/factor}" oninput="setRule('${k}',Number(this.value)*${factor})">
 <div class="spread small"><span>${valueLabel(k,r.low)}</span><span>${valueLabel(k,r.high)}</span></div>
 ${buttonGroup}`}</section>`
}
function ruleSection(domain){selectRule(Object.keys(data.rules).find(k=>data.rules[k].domain===domain))}
function reviewDraft(){
 const entries=Object.entries(changes(draft)),n=draftCount()
 const date=Object.fromEntries(months.map((t,i)=>[i+1,t+' 1, 2026']))
 $('#draftSummary').innerHTML=`<div class="spread"><h2>${pendingText?'Check your proposal':n?'Review '+n+(n===1?' change':' changes'):'Ready to test'}</h2>
 ${n||proposalInput||pendingText?'<button class="link" onclick="resetDraft()">Clear draft</button>':''}</div>
 ${pendingText?'<p class="note warn">New text is waiting for review. The terms below are from your last checked draft.</p>':''}
 ${entries.map(([k,v])=>`<div class="draftLine"><button class="link" onclick="editDraft('${k}')">${data.rules[k].label}</button><span>${valueLabel(k,data.base[k])} → <b>${valueLabel(k,v)}</b></span><button aria-label="Remove ${data.rules[k].label}" class="compact" onclick="setRule('${k}',data.base['${k}'])">×</button></div>`).join('')}
 ${submittedText?`<details class="purpose"><summary>Original purpose</summary><p>${esc(submittedText)}</p></details>`:''}
 ${customCode?codeBox(customCode)+'<div class="wrap"><button class="link" onclick="editCode()">Edit formulas</button><button class="link" onclick="removeCode()">Remove formulas</button></div>':''}
 ${n?'':small('With no changes you can rerun current rules. Edit a value or write a proposal to compare two paths.')}
 <div class="launchRow"><label>Law takes effect <select aria-label="Effective from" onchange="config.start=Number(this.value);reviewDraft()">${options(date,config.start)}</select></label></div>
 <p class="small">${n?'Same residents in both paths. Identical events until '+months[config.start-1]+'. The test assumes approval.':'The baseline covers Jan–Dec 2026.'} About ${fmt(estimated(!n))} s · ${fmt(config.households)} households · seed ${config.seed}.</p>
 <div class="actionStack"><button class="primary" onclick="startTest()">${pendingText?'Check proposal first':n?'Start test · Compare':'Start test · Current rules'} →</button>
 ${!customCode?'<button onclick="editCode()">Add monthly formulas</button>':''}
 <button onclick="openDocument()">View amendment</button>
 <button onclick="reviewVote()">Power · Test passage →</button></div>
 <div class="wrap space"><button class="link" onclick="saveBill()" ${n&&!pendingText?'':'disabled'}>Save bill</button>
 <button class="link" onclick="document.getElementById('loadFile').click()">Open bill</button><input id="loadFile" type="file" accept=".json" hidden onchange="loadBill(this.files[0])"></div>`
}
function editDraft(k){focusRule=k;setDesigner('sliders')}
function designer(){
 $('#stage').innerHTML=head('Change law','Write a proposal, adjust a rule or open an example. Check the terms, then test the effects or send the draft to Power for a vote.')+
 `<div class="designSwitch">${pills({text:'Write or code',sliders:'Adjust a rule',scenarios:'Examples'},designMode,'setDesigner')}</div>
 <div class="draftGrid"><div>${designMode==='sliders'?ruleEditor():designMode==='scenarios'?scenarioView():proposalWriter()}</div>
 <section class="card" id="draftSummary"></section></div>${footer()}`
 reviewDraft()

}
const assumptions={
 households:['Households',100,15000,1,10000,'Keep every household together. The number of individual agents depends on family sizes.'],
 balanced:['Balance population groups',0,1,1,1,'1 covers all 64 survey groups with proportional quotas and at least one home per group. 0 draws each household independently.'],
 training_years:['Years of prior training',0,10,1,5,'Prepare skills and work experience before January. Set 0 for the original fast-learning model. Requires personal skills.'],
 habit_strength:['Influence of routine, %',0,100,1,75,'Higher values make residents who prefer familiarity less likely to try new techniques after training.'],
 job_supply:['Job openings, % of reference',65,145,1,100,'Scales initial job capacity. Firms compete for one worker per participating home.'],
 rental_supply:['Rental units per 100 renters',100,155,1,105,'Vacant units affect new leases, rents paid and missed matches.'],
 units_per_owner:['Renter households per rental owner',2,100,1,12,'Target portfolio size before vacancies. Each district rounds its number of operators down, with at least one per active rental market.'],
 upkeep:['Rental operating costs, %',0,150,1,42,'Share of initial asking rent charged for every unit, occupied or vacant. Try 100% to stress owner profits.'],
 seed:['Random seed',0,99999999,1,42,'Use the same number to reproduce a population. A different number redraws people, firms and events.']
}
function settingsView(){
 $('#stage').innerHTML=head('Model settings','Change how the economy is built. These assumptions are separate from legislation.')+
 `<form onsubmit="event.preventDefault();rebuildModel()" class="card">
 <div class="spread"><h2>Starting conditions</h2><button type="button" class="link" onclick="go(14)">Models & agents</button><button type="button" class="link" onclick="resetAssumptions()">Restore defaults</button></div>
 <div class="setting"><div><label for="agentTarget"><b>Approximate resident count</b></label><p class="small">Estimate using the current average household size. The simulator always generates whole households.</p></div>
 <div class="adjust"><button type="button" class="link" onclick="go(21)">Scale & precision</button><input id="agentTarget" name="agentTarget" type="number" step="1" min="1" max="100000" oninput="budgetHomes(this.value)"></div></div>
 ${Object.entries(assumptions).map(([k,[name,min,max,step,def,info]])=>`<div class="setting"><div><label for="num_${k}"><b>${name}</b></label><p class="small">${info} Default · ${fmt(def)}</p></div>
 <div class="adjust">${k==='seed'?'':`<input aria-label="${name} slider" id="range_${k}" type="range" min="${min}" max="${max}" step="${step}" value="${run.config[k]}" oninput="document.getElementById('num_${k}').value=this.value;previewSettings()">`}
 <input type="number" id="num_${k}" min="${min}" max="${max}" required step="1" value="${run.config[k]}" oninput="previewSettings('${k}')"></div></div>`).join('')}
 <div class="note space">Rebuilding starts a new 2026 baseline. It replaces the last comparison and preserves the draft.</div>
 <div class="wrap"><button type="submit" class="primary">Simulate current rules →</button><span class="small" id="newEstimate"></span><button type="button" class="link" onclick="go(5)">Cancel</button></div></form>
 ${detailBtn('sample','Population method')} ${detailBtn('owners','Rental market assumptions')}${footer()}`
 previewSettings()
}
function budgetHomes(value){
 if(!value)return
 const count=Math.max(100,Math.min(15000,Math.round(Number(value)*run.config.households/scopeData.all.n)))
 $('#num_households').value=count
 $('#range_households').value=count
 previewSettings('agentTarget')
}
function previewSettings(key){
 if(key&&$('#range_'+key))$('#range_'+key).value=$('#num_'+key).value
 const h=Number($('#num_households').value)
 const people=Math.round(h*scopeData.all.n/run.config.households)
 if(!key||key==='households')$('#agentTarget').value=people
 $('#newEstimate').textContent='About '+fmt(people)+' residents · '+fmt(h)+' homes · '+fmt(Math.max(.2,(data.rate||4)*(.12+.88*h/10000)*12/21))+' seconds'
}
function resetAssumptions(){
 for(const [k,v] of Object.entries(assumptions)){$('#num_'+k).value=v[4];previewSettings(k)}
}
async function rebuildModel(){
 const current=config
 config={...config,...Object.fromEntries(Object.keys(assumptions).map(k=>[k,Number($('#num_'+k).value)]))}
 const id=data.serial
 await launch(true)
 if(id===data.serial)config=current
}
