let calendarAnchor=0,rangeMode=false
let customCode='',proposalInput='',submittedText='',pendingText=false,preparedCopy=null,writing=false,formulaEdit=false
const hiringChoices={0:'Skill, proximity & continuity',1:'Interview lottery',2:'Skill first'}
const agentModels={draft:'',court:'',analysis:''}
let localModels=[],modelStatus='Connect to the local Ollama service to discover installed models.'
const draftCount=()=>Object.keys(changes(draft)).length+(customCode?customCode.split(/\r?\n/).filter(x=>x.trim()).length:0)
const codeBox=code=>code?`<pre class="codeBox">${esc(code)}</pre>`:''
const agentName=id=>({H:'Household',L:'Rental owner',F:'Company',P:'Resident'}[id[0]]||'Agent')+' #'+id.slice(1)
const lawPayload=()=>({text:submittedText,program:customCode,start:config.start,changes:changes(draft)})
function toggleRange(){calendarAnchor=0;rangeMode=!rangeMode;draw()}
function pickMonth(m){
 if(!rangeMode)return setWindow(m,m)
 if(!calendarAnchor){calendarAnchor=m;draw();return}
 setWindow(Math.min(calendarAnchor,m),Math.max(calendarAnchor,m))
}
function yearHelp(){
 modal('The 2026 calendar',`<h3>One year in detail</h3><p>The detailed Colorado model covers January through December 2026. Long run extends the same agents in a separate fixed-population stress test. The law library uses the 2026 edition. Starting households use 2024 American Community Survey cells. These monthly outcomes are simulated.</p>
 <h3>Reporting period</h3><p>Choose a month, quarter or the full year. A range includes both endpoints. Totals add payments over the period. Per month divides by the number of selected months. Stocks such as cash or jobs use the closing month.</p>
 <h3>Effective date</h3><p>Change law sets when the proposal begins. Both paths share the earlier months. Selecting those months should show zero impact. Changing a reporting period only changes the results on display.</p>
 <button class="link space" onclick="methods()">Data & assumptions →</button>`)
}
function guideBook(){
 const items=[['Overview','See the whole modeled population. A gain in a comparison is a larger budget margin for the same person over the same months.'],['Who benefits?','Compare work, ownership and cash payments by household. Select a row to trace a budget and inspect a portfolio.'],['Long run','Follow balances and household outcomes for several years while holding the composition fixed.'],['History check','Compare the rental model with later survey observations.'],['Reports','Inspect monthly purchasing power and stability, change weights, export CSV or a standalone report.'],['Groups','Choose who to compare. Overall covers all eligible people, including groups too small for a headline.'],['Ownership & Trends','See who holds balances at period end and how payments or jobs evolved each month.'],['Change law','Write a proposal or adjust a rule. Start test applies the checked edits assuming approval.'],['Power','Trace who can stop the draft, model a vote and run the economy under the outcome.'],['Laws','Look up a statute or inspect the existing assumptions attached to it.'],['Journal','Inspect one family’s monthly history. H271 means household #271. P, F and L refer to residents, companies and rental owners. These IDs distinguish simulated records within a run. A new seed can change who has a given number.'],['Ask','Ask about the completed results. Questions never apply changes.'],['Models','Choose how employers, shoppers and renters make decisions. Set up built-in assistants or local language models. Settings controls population, supply and seed.']]
 modal('How to use PolicyLab',items.map(([t,d])=>`<h3>${t}</h3><p class="space">${d}</p>`).join(''))
}
function clearWriting(){
 subjectFilter='auto';proposalInput='';submittedText='';customCode='';pendingText=false;preparedCopy=null;formulaEdit=false
}
function stageProposal(p){
 subjectFilter='auto';draft={...data.base,...p.changes};customCode=p.program;config.start=p.start
 submittedText=p.text;proposalInput=p.text||p.program;pendingText=false;preparedCopy=p;formulaEdit=false
 focusRule=Object.keys(p.changes)[0]||'wage';preset=packageName(draft)
}
async function startTest(){
 if(fixed||busy||writing)return
 if(pendingText){designMode='text';if(page!==8)go(8);return checkWriting()}
 if(!draftCount())return launch(true)
 if(page!==8)return go(8)
 await launch(false)
}
function reviewVote(){
 if(pendingText){designMode='text';go(8);return toast('Check the latest text before testing passage.')}
 powerSwitch('vote')
}
const sampleProposals=[
 ['Profit sharing','Distribute 20% of positive after-tax profit to employees'],
 ['Child benefit','Pay $180 per child if household income is below 4500'],
 ['Русский пример','Минимальная зарплата 20 долларов, пособие на ребёнка 200 долларов'],
 ['Income supplement','worker = min(300, max(0, 2500 - wages)) if month <= 9 else 0\nlevy = max(0, income - 8500) * 0.02'],
 ['Small firms','company = 120 * jobs if staff < 12 and capital < 60000 else 0']
]
function editCode(){
 formulaEdit=true;proposalInput=customCode;pendingText=true;designMode='text';designer();rail()
 $('#writeInput').focus()
}
function removeCode(){
 customCode='';submittedText='';proposalInput='';pendingText=false;formulaEdit=false;preparedCopy=null;preset=packageName(draft);designer();rail()
}
function chooseSample(i){
 proposalInput=sampleProposals[i][1];pendingText=true;formulaEdit=false;preparedCopy=null;designer();rail();$('#writeInput').focus()
}
function reviseText(s){
 proposalInput=s;pendingText=true;preparedCopy=null
 const hint=$('#writerStatus');if(hint)hint.innerHTML=''
 reviewDraft();rail()
}
function proposalWriter(){
 const reader=agentModels.draft||deskModes.draft[agentMode.draft]
 return `<section class="card writer">
 <div class="spread"><h2>${icon(8,19)} ${formulaEdit?'Edit monthly formulas':'Propose a law'}</h2><button class="hintBtn" onclick="go(14)">${esc(formulaEdit?'Formula checker':reader)} ⓘ</button></div>
 <p>${formulaEdit?'Keep the existing slider values and replace the formula schedule.':'Write in English, Russian or monthly formulas. Checking a new proposal replaces the current draft.'}</p>
 <textarea id="writeInput" rows="5" aria-label="Proposal text or formulas" maxlength="4000" placeholder="Pay $180 per child if household income is below 4500" oninput="reviseText(this.value)">${esc(proposalInput)}</textarea>
 <div class="spread"><button class="primary" id="checkWriting" onclick="checkWriting()" ${writing?'disabled':''}>${writing?'Checking…':'Check proposal'}</button>
 <button class="link" onclick="openDocument()">Draft document ↗</button></div>${formulaEdit?'':'<button class="link" onclick="socFromWriter()">Society & law · Elections and long-term effects →</button>'}
 <div id="writerStatus" role="status">${writingStatus()}</div>
 <div class="deskChips">${sampleProposals.map(([n],i)=>`<button onclick="chooseSample(${i})">${n}</button>`).join('')}</div>
 <details class="formulaHelp"><summary>Formula guide & available variables</summary>
 <p>Write one monthly USD rule for each target you need. A payment adds to any allowance set with the sliders. Use a single target once per line.</p>
 ${codeBox('child = 120 if income < 5000 else 0\nworker = min(200, wages * 0.08)\ncompany = 50 * jobs if staff < 8 else 0\nlevy = max(0, income - 7000) * 0.01')}
 <p><b>resident, child, senior, worker</b> pay each eligible person. Worker covers the employed participant in each home. <b>levy</b> charges the home once, capped at available gross income after ordinary income tax and leave premiums.</p>
 <p>Use income (gross), wages, opening cash, rent, debt, people, children, seniors, renter, employed and month (1–12).</p>
 <p><b>company</b> pays each open company. Use staff (reference size), jobs (filled), payroll, sales (local), capital, entrant and month.</p>
 <p>Use +, −, *, division by a positive constant, min, max, comparisons, and, or, not, and if … else. Each amount must be $0–$1,000,000. Only these numeric rules are interpreted.</p></details>
 ${pendingText?'<button class="link" onclick="discardInput()">Discard unchecked text</button>':''}
 </section>`
}
function discardInput(){pendingText=false;formulaEdit=false;preparedCopy=null;proposalInput=submittedText||customCode;designer();rail()}
function writingStatus(){
 const p=preparedCopy
 if(!p)return ''
 if(p.ready)return `<div class="note space"><b>Checked · ${esc(p.source)}</b><br>Review the amounts and eligibility in the draft before starting. Later edits to sliders take precedence over the original request.</div>`
 return `<div class="note warn space"><b>Needs a measurable rule</b><p>${esc(p.rejected.join(' / ')||'The proposed values already match current rules.')} No partial changes were applied.</p>
 <p>Keep this as a statement of purpose. Define its financial effects with controls or formulas. Only those terms will be simulated.</p>
 <button onclick="manualMapping()">Map the effects myself</button></div>`
}
function manualMapping(){
 submittedText=proposalInput;pendingText=false;preparedCopy=null;formulaEdit=false
 draft={...data.base};customCode='';designMode='sliders';focusRule='wage';designer();rail()
 toast('Purpose saved. Add specific effects using sliders or Edit formulas.')
}
async function checkWriting(){
 if(writing||busy)return
 const input=proposalInput,mode=formulaEdit,stage=JSON.stringify(lawPayload())
 if(!mode&&socSpecial(input))return socFromWriter()
 if(!input.trim())return toast('Enter a proposal or choose an example.')
 writing=true;pendingText=true;preparedCopy=null;designer();rail()
 try{
 const code=/^\s*(resident|child|senior|worker|company|levy)\s*=/.test(input)
 if(!mode&&!agentModels.draft&&agentMode.draft==='code'&&!code)throw Error('Use target = amount or choose the bilingual reader in Models.')
 const p=await request('prepare',!mode&&!agentModels.draft&&agentMode.draft==='code'?{program:input,start:config.start}:mode?{...lawPayload(),text:submittedText===customCode?'':submittedText,program:input}:{text:input,model:code?'':agentModels.draft,start:config.start,interpret:true})
 if(input!==proposalInput||mode!==formulaEdit||stage!==JSON.stringify(lawPayload()))return
 preparedCopy=p
 if(p.ready)stageProposal(p)
 }catch(e){toast(e.message)}
 finally{writing=false;if(page===8)designer();rail()}
}
function saveText(name,txt,mime="text/plain"){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:mime+';charset=utf-8'}))
 a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
let openCopy=null
async function openDocument(){
 try{
 const p=pendingText?(preparedCopy&&preparedCopy.start===config.start?preparedCopy:await request('prepare',{text:proposalInput,start:config.start})):await request('prepare',lawPayload())
 openCopy=p
 modal('Colorado · Proposed amendment',`<div class="note">${p.ready?'Research draft · No legal effect. Review scope and funding with counsel.':'Unmapped draft · No operative test until the terms are checked.'}</div>
 <div class="wrap space"><button class="primary" onclick="saveText('Colorado-2026-draft.txt',openCopy.document)">Download draft ↓</button>
 ${p.ready?`<button onclick="$('#modal').close();reviewVote()">Review in Power →</button>`:''}</div>
 <pre class="lawText">${esc(p.document)}</pre>`)
 }catch(e){toast(e.message)}
}

async function detectModels(){
 const button=$('#detectModels');button.disabled=true;button.textContent='Checking…'
 try{
 localModels=(await request('models')).models
 modelStatus=localModels.length?fmt(localModels.length)+' installed local models. Select a different model for each role below.':'No local models detected. The built-in agents are available.'
 }catch(err){modelStatus=err.message}
 if(page===14)modelsPage()
}

