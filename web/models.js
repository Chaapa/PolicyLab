const shopChoices={0:'Price & distance',1:'Lowest price first',2:'Nearest store first'}
const rentChoices={0:'Rent, location & deposit',1:'Lowest rent first',2:'Lowest deposit first'}
const deskModes={
 draft:{reader:'English & Russian reader',code:'Formula validator'},
 court:{review:'Legal checklist',finance:'Funding review',both:'Legal & funding review'},
 analysis:{answer:'Direct answer',audit:'Answer with calculation',brief:'Economic briefing'}
}
const agentMode={draft:'reader',court:'both',analysis:'answer'}
const modelNotes={
 draft:{reader:'Translate explicit English or Russian amounts and conditional transfers. Check the resulting terms before running.',code:'Accept only monthly formula rules. Plain language cannot silently change rates.'},
 court:{review:'Flag legal scope, filing, drafting, funding and referendum questions.',finance:'Estimate fixed monthly obligations and show which items require a simulated budget.',both:'See the legal questions together with the fiscal exposure of flat payments.'},
 analysis:{answer:'Read the selected period, policy and measure from the last run.',audit:'Explain the chosen indicator using the current inputs. Other questions include margin and treasury calculations.',brief:'Add the selected month’s price, purchasing power and stability summary to answers.'}
}
const marketOptions={
 economy_model:['Production','Firm economy',{0:'Simplified exports',1:'Linked industries',2:'Banks & startups'},['Retail capacity follows staffing and outside customers buy productive hours.','Firms trade materials, carry inventory, sell against orders, invest and borrow from a limited credit fund.','Residents start companies. Three banks compete to fund them. The policy rate responds to jobs and prices. Use Economy to test direct money issue.']],
 agent_model:['Individuals','Personal skills',{0:'Reference economy',1:'Probabilistic agents'},['Use the original market rules without individual skill checks.','Each resident has skills and a peer. Learning, task results and limited promotions change future opportunities and pay.']],
 behavior_model:['Households','Decision strategy',{0:'Fixed preferences',1:'Adaptive memory'},['Keep the same wage threshold and continuity bonus through the year.','Unemployment and recent shortfalls lower the wage threshold. Tenure increases loyalty. A missed need shifts the default shopping rule toward price.']],
 ownership_model:['Ownership','Ownership allocation',{0:'Equal draw',1:'Weighted by cash',2:'Top tenth by cash'},['Every household has the same chance per draw. The register keeps owners fixed across both paths.','Draw owners in proportion to opening cash in whole dollars plus one.','Draw only from the tenth of homes with the most starting cash. This is a concentration stress test.']],
 payout:['Owner payments','Original owners’ payout',{0:'Retain all',25:'Pay 25%',50:'Pay 50%',75:'Pay 75%',100:'Pay 100%'},Object.fromEntries([0,25,50,75,100].map(v=>[v,v?'Distribute '+v+'% of positive monthly profits after purchases, limited by available funds. Owners can spend the payment next month.':'Retain earnings at original businesses. Resident-founded firms use a separate 30% payout when profitable and debt-free.']))],
 hiring_model:['Employers','Hiring',hiringChoices,['Favor incumbents, then combine skill, interview score and proximity.','Rank job candidates by a seeded interview draw without the employer continuity bonus.','Rank by skill first. Resolve ties with the interview score and proximity.']],
 shop_model:['Shoppers','Shopping',shopChoices,['Consider the amount including sales tax together with travel cost.','Choose the lowest affordable receipt. Break ties by distance.','Choose the closest affordable store. Break ties by price.']],
 lease_model:['Renters','Rental choice',rentChoices,['Balance asking rent, distance and the required deposit.','Prefer the smallest monthly rent among eligible listings.','Prefer the smallest upfront deposit among eligible listings.']]
}
let marketDraft=null
function setMarketMode(k,v){
 marketDraft[k]=Number(v);modelsPage()
}
function restoreMarkets(){
 marketDraft=Object.fromEntries(Object.keys(marketOptions).map(k=>[k,k==='economy_model'?2:Number(k==='agent_model'||k==='behavior_model')]));modelsPage()
}
async function runMarkets(base){
 if(busy||fixed||(!base&&(!draftCount()||pendingText)))return
 const before=config,id=data.serial
 config={...config,...marketDraft}
 await launch(base)
 if(id===data.serial)config=before
 else marketDraft=null
}
function modelSelect(job){
 const modes=Object.entries(deskModes[job]).map(([id,t])=>['builtin-'+id,t])
 const local=Array.from(new Set([...localModels,agentModels[job]].filter(Boolean))).map(s=>['model-'+s,s+' · Ollama'])
 return `<select aria-label="${job} model" onchange="pickDeskMode('${job}',this.value)">${options(Object.fromEntries([...modes,...local]),agentModels[job]?'model-'+agentModels[job]:'builtin-'+agentMode[job])}</select>`
}
function pickDeskMode(job,v){
 agentModels[job]=v.startsWith('model-')?v.slice(6):''
 if(!agentModels[job])agentMode[job]=v.slice(8)
 modelsPage()
}
function modelsPage(){
 if(!marketDraft)marketDraft=Object.fromEntries(Object.keys(marketOptions).map(k=>[k,config[k]||0]))
 const edited=Object.keys(marketOptions).filter(k=>marketDraft[k]!==run.config[k])
 const title={draft:'Drafting agent',court:'Review agent',analysis:'Analysis agent'}
 const href={draft:'go(8)',court:"powerSwitch('court')",analysis:'go(10)'}
 const links={draft:'Change law',court:'Court & cases',analysis:'Ask'}
 $('#stage').innerHTML=head('Models & agents','Change how people compete for work, shops and homes. Choose a separate assistant for each policy task.')+
 `<section class="card modelDeck"><div class="spread"><div><div class="eyebrow">01 / Economic behavior</div><h2>Market decisions</h2><button class="link" onclick="go(20)">Agent profiles & chances →</button></div>${badge(fmt(run.config.households)+' homes · Seed '+run.config.seed,true)}</div>
 <p>The economic choices below apply to both paths on the next run. The same population faces the same draws.</p>
 ${Object.entries(marketOptions).map(([k,[who,label,opts,descriptions]])=>{
 const v=marketDraft[k],current=run.config[k]||0
 return `<div class="marketRow"><div><h3>${icon({economy_model:22,agent_model:20,hiring_model:'work',shop_model:'shop',lease_model:'home',ownership_model:'scale',payout:'wallet',behavior_model:6}[k])} ${who}</h3><div class="liveModel">Current · ${opts[current]}</div></div><div><select aria-label="${label} model" ${fixed?'disabled':''} onchange="setMarketMode('${k}',this.value)">${options(opts,v)}</select><p>${descriptions[v]}</p></div></div>`
 }).join('')}
 ${fixed?'<p>Open the live application to change behavior.</p>':`<div class="spread"><div class="wrap"><button class="link" onclick="restoreMarkets()">Use defaults</button><button class="link" onclick="go(13)">Population & supply</button></div>
 <div class="wrap"><button class="${!draftCount()?'primary':''}" onclick="runMarkets(true)">Run new baseline</button>${draftCount()&&!pendingText?'<button class="primary" onclick="runMarkets(false)">Run with draft →</button>':''}</div></div>
 <p>${edited.length?edited.length+' pending market settings. Use a button above to apply them.':'Current settings match this run.'} Rebuilding the baseline preserves the draft and replaces the previous comparison.</p>`}
 </section>
 ${fixed?'':`<section class="card modelDeck"><div class="eyebrow">02 / Policy tools</div><h2>Assistant roles</h2>
 <p>These choices take effect immediately in this tab. The built-in methods run on this computer without downloads. They use explicit rules and calculations.</p>
 ${Object.keys(deskModes).map(job=>`<div class="marketRow"><div><h3>${title[job]}</h3><button class="link" onclick="${href[job]}">${links[job]} →</button></div><div>${modelSelect(job)}<p>${agentModels[job]?'Uses this installed language model. Review the generated response.':modelNotes[job][agentMode[job]]}</p></div></div>`).join('')}
 <div class="note"><div class="spread"><b>Optional language models</b><button class="compact" id="detectModels" onclick="detectModels()">Find local models</button></div><p>${esc(modelStatus)} Only models listed by Ollama on 127.0.0.1:11434 are offered.</p></div></section>`}
 <section class="card modelDeck"><div class="eyebrow">03 / Evidence and checks</div><h2>What produces the result?</h2>
 <div class="modelSources">${[
 ['Population','Weighted household cells and conditional draws generate the synthetic residents.','How sampling works',"explain('sample')"],
 ['Votes & news','The manual procedure, vote trials or 2025 topic replay determine whether the proposal applies. News has no effect unless you assign one.','Choose procedure',"powerSwitch('vote')"],
 ['Settlement','Each payment has a counterparty. The largest cash mismatch is '+money(run.max_error,2)+'.','Inspect accounts',"accountTab='ledger';go(5)"],
 ['Past rents','Compare the rental engine with two later Colorado surveys.','Check history','go(18)'],
 ['Ownership','Trace profit and separate owner payments from retained earnings.','Who benefits?', 'go(17)'],
 ['Indicators','The monthly model produces receipt prices and income. You can edit index weights without rebuilding the economy.','View calculations','go(15)']
 ].map(([n,d,l,f])=>`<div><h3>${n}</h3><p>${d}</p><button class="link" onclick="${f}">${l} →</button></div>`).join('')}</div></section>${footer()}`
}
function fundingAssessment(p){
 const rows=scopeData.groups.age
 const counts={child:rows.find(x=>x.label==='Under 18')?.n||0,senior:rows.filter(x=>['65–74','75+'].includes(x.label)).reduce((s,r)=>s+r.n,0),dividend:scopeData.all.n}
 let total=0
 const items=Object.entries(counts).filter(([k,n])=>p.changes[k]).map(([k,n])=>{
 const cost=p.changes[k]*n*100;total+=cost
 return `<tr><td>${data.rules[k].label}</td><td>${fmt(n)}</td><td>${money(cost)}</td></tr>`
 })
 return `<div class="checkItem"><h3>Fixed grant exposure</h3>
 ${items.length?table(['Program','Recipients','Each month'],items.join(''))+`<p>Fixed payments through December · <b>${money(total*(13-p.start))}</b> across ${13-p.start} months in this sample.</p>`:'<p>No flat child, senior or resident allowance is staged.</p>'}
 <p>Only flat payments set with the controls are counted. Conditional formulas, wage credits and tax responses need a full paired run. Review the state balance in Reports before drawing funding conclusions.</p></div>`
}
function questionIndicator(q){
 if(/устойчив|стабиль|stabil|resilien/.test(q))return 'stability'
 if(/свобод.*(бюджет|доход)|free budget/.test(q))return 'freedom'
 if(/свобод|выбор|freedom|choice/.test(q))return 'choice'
 if(/индекс цен|инфляц|price index|inflation/.test(q))return 'prices'
 if(/корзин|basket/.test(q))return 'basket'
 if(/покупате|реальн.*доход|purchasing|real income|buying power/.test(q))return 'real'
 if(/(?:^|[^а-я])цен(?:[аыоуе]|$|\s)|price/.test(q))return 'prices'
 if(/долг|debt/.test(q))return 'debt'
 if(/housing burden|расход.*жиль/.test(q))return 'housing'
 return ''
}
function explainIndicator(key,ru){
 const t=(a,b)=>ru?b:a
 const row=run.indicators[branch()][scopeData.hi-1],s=indexStats(key)
 if(!Number.isFinite(s.last))return t('Insufficient observations for this month.','За этот месяц недостаточно наблюдений.')
 const display=k=>formatIndex(k,row[k])
 const weighted=weightsByIndex[key]
 if(weighted){
 const titles={working:'Занятость',served:'Покупки',debtFree:'Без просрочек',firms:'Действующие компании',jobs2:'Выбор работы',shops2:'Выбор магазина'}
 const terms=Object.entries(weighted).filter(([k,n])=>n)
 const total=terms.reduce((s,[k,n])=>s+n,0)
 return t('Weighted average','Средневзвешенная оценка')+' · '+terms.map(([k,n])=>t(indexSpecs[k][0],titles[k])+' '+display(k)+' × '+n+'/'+total).join(' + ')+' ≈ '+formatIndex(key,s.last)
 }
 if(key==='real')return t('Take-home income ÷ price index × 100','Доход после вычетов ÷ индекс цен × 100')+' · '+display('income')+' ÷ '+display('prices')+' × 100 ≈ '+display('real')
 if(key==='prices')return t('Basket price ÷ January reference × 100','Цена корзины ÷ базовая цена января × 100')+' · '+display('basket')+' ÷ '+money(run.indicators[0][0].basket,2)+' × 100 ≈ '+display('prices')
 if(key==='basket')return fmt(row.transactions)+t(' purchases including sales tax, weighted by initial household shares across the three districts.',' покупок с налогом. Средние цены трёх районов взвешены по начальным долям домохозяйств.')
 if(key==='debt')return t('Unpaid bills ÷ residents','Просроченные счета ÷ число жителей')+' · '+money(row.debt*scopeData.all.n,2)+' ÷ '+fmt(scopeData.all.n)+' ≈ '+display(key)
 return t('Share of take-home income','Доля дохода после вычетов')+' · '+money(row[key]*row.income/100,2)+' ÷ '+display('income')+' × 100 ≈ '+display(key)
}
function indicatorAnswer(q,ru){
 const t=(a,b)=>ru?b:a
 const names={prices:'Цены',real:'Реальная покупательная способность на жителя',basket:'Цена корзины',choice:'Свобода выбора',stability:'Устойчивость',freedom:'Свободная часть бюджета',housing:'Доля расходов на жильё',debt:'Долг на человека'}
 const key=questionIndicator(q)
 if(!key)return ''
 const s=indexStats(key)
 const ref=comparing()?t(' under current rules',' при текущих правилах'):t(' in the first selected month',' в первом выбранном месяце')
 const note=key==='choice'?t('Measures feasible employers and stores.','Учитывает доступный выбор работодателей и магазинов.'):key==='stability'?t('Based on work, purchases, bills and firms.','Учитывает занятость, покупки, оплату счетов и выживание компаний.'):['prices','basket','real'].includes(key)?t('One simulated retail basket.','Используется одна модельная корзина.'):'' 
 return (ru?names[key]:indexSpecs[key][0])+' · '+months[scopeData.hi-1]+' 2026 · '+formatIndex(key,s.last)+(s.ref!=null?t(' compared with ',' в сравнении с ')+formatIndex(key,s.ref)+ref:'')+'. '+note
}
function agentAnswer(q){
 const ru=/[а-яё]/i.test(q),t=(en,r)=>ru?r:en,mode=agentModels.analysis?'answer':agentMode.analysis
 const answer=indicatorAnswer(q,ru)||answerQuestion(q)
 if(mode==='brief')return [answer,indicatorAnswer('prices',ru),indicatorAnswer('purchasing',ru),indicatorAnswer('stability',ru)].filter((x,i,a)=>a.indexOf(x)===i).join('\n')
 if(mode==='audit'){
 const key=questionIndicator(q)
 if(key)return answer+'\n'+explainIndicator(key,ru)
 const b=fiscalRows(branch()),m=scopeData.all.stats.margin,n=m.n,x=comparing()?m.b:m.a
 return answer+'\n'+t('State balance · ','Баланс штата · ')+money(b[0],2)+' − '+money(-b[1],2)+' − '+money(-b[2],2)+' = '+money(b[3],2)+'\n'+t('Mean margin · ','Средний остаток · ')+money(x,2)+' ÷ '+fmt(n)+' = '+money(x/n,2)
 }
 return answer
}
