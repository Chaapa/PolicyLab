let conversation=[],reading=false
const askSamples=['Кто выигрывает по доходу?','У кого сосредоточен капитал?','Кто получает больше — работники или компании?','How much did the state collect?','Кто выигрывает по возрасту?']
const billSamples=['Минимальная зарплата 20 долларов, пособие на ребёнка 200 долларов','Пенсионерам $250, налог на прибыль 5,5%','Rent growth 2%, deposit 1 month']
function deskForm(bill){
 return `<section class="card"><h2>${bill?'Describe the new rule':'Ask about this period'}</h2>
 <p>${bill?'Use target values, one change per clause. The reader will list the rules it recognized before you add them.':'Choose an example or type a question in English or Russian. This local reader looks up measured outcomes.'}</p>
 <form onsubmit="event.preventDefault();submitDesk()" class="deskForm">
 <input type="hidden" id="deskMode" value="${bill?'bill':'question'}">
 <textarea rows="3" maxlength="2000" id="deskInput" aria-label="${bill?'New bill':'Question'}" placeholder="${bill?'Например, выплачивать каждому жителю $100 в месяц':'Кто выигрывает по возрасту?'}" required></textarea>
 <div class="spread">${bill&&data.local_model?'<label><input id="useModel" type="checkbox"> Use local Ollama to parse</label>':''}
 <button id="askNow" class="primary" ${reading?'disabled':''}>${bill?'Check bill':'Get answer'} →</button></div></form>
 <div class="deskChips">${(bill?billSamples:askSamples).map((s,i)=>`<button onclick="sampleDesk(${bill},${i})">${s}</button>`).join('')}</div>
 <div id="conversation" aria-live="polite"></div></section>`
}
function textDraft(){return deskForm(true)}
function assistantView(){
 $('#stage').innerHTML=contextTop('Ask about results','Answers use the selected period and the last completed run. Amounts are period totals unless stated otherwise.',false)+deskForm(false)+
 `<div class="wrap"><button onclick="go(6)">Inspect group results</button><button onclick="designMode='text';go(8)">Write a new bill →</button></div>`
 showConversation()
}
function sampleDesk(bill,i){
 $('#deskInput').value=(bill?billSamples:askSamples)[i]
 $('#deskInput').focus()
}
function answerQuestion(q){
 const ru=/[а-яё]/i.test(q),t=(en,r)=>ru?r:en
 const compare=comparing(),s=scopeData.all.stats.margin,h=scopeData.holdings[branch()]
 const signed=v=>(v>0?'+':'')+money(v,2)
 const amount=k=>compare?money(flow(k,0))+' → '+money(flow(k,1))+' ('+signed(flow(k,1)-flow(k,0))+')':money(flow(k,0))
 const dim=Object.entries({age:/возраст|молод|пенсион|age|senior/,race:/рас[аеуыо]|race|racial/,origin:/латино|происхож|hispanic|origin/,sex:/полу|мужчин|женщин|по пол|sex|male|women|men\b/,disability:/инвалид|disab/,education:/образован|education|college/,tenure:/арендатор|tenant|renter/,family:/дет[ьяией]|child|famil/,district:/район|district/,liquidity:/сбереж|saving/,labor:/по работ|by work/,income:/доход|income/}).find(([k,r])=>r.test(q))?.[0]
 if(/skin|color|цвет.*кож|оттен/.test(q))return t('Individual skin tone is unavailable. Groups → Skin tone bounds shows the range of possible results after a comparison.','В данных нет оттенка кожи. После сравнения в Groups → Skin tone bounds можно проверить диапазон возможных результатов.')
 if(/гендер|gender/.test(q))return t('Colorado Health Access Survey weighted adult shares. ','Доли взрослых в Colorado Health Access Survey. ')+run.society.gender.groups.map(g=>g.label+' '+pct(g.share)).join(' · ')
 if(/капитал|владе|собственност|накоплен|богатств|capital|ownership|wealth|who owns/.test(q))return t('At period end the top 10% in each market hold ','На конец периода доля верхних 10% в каждой категории составляет ')+pct(h.assets.cash.top10)+t(' of household cash, ',' денег домохозяйств, ')+pct(h.assets.capital.top10)+t(' of operating funds and ',' капитала компаний и ')+pct(h.assets.units.top10)+t(' of rental units. The groups differ.',' сдаваемого жилья. Это разные группы владельцев.')
 if(/сколько.*арендодател|откуда.*арендодател|how many.*owners|how many.*landlords/.test(q))return fmt(run.landlords)+t(' simulated rental owners. Target number of renters per owner ',' условных арендодателей. Целевое число квартир на одного владельца до добавления свободных ')+run.config.units_per_owner+t('. See Ownership for the district breakdown.','. Разбивка по районам есть в Ownership.')
 if(/ветв|власт|решени|принима|вето|veto|authority|power|governor|legislat/.test(q)){
 if(!Object.keys(changes(draft)).length)return t('Open Power for the legislature, governor, electorate and courts. Draft a bill to test the vote.','Во вкладке Power показаны парламент, губернатор, избиратели и суды. Для проверки голосования добавьте закон.')
 const v=decision(civic,taxReferral())
 return t('Under the voting assumptions for your draft, ','При заданных голосах по текущему проекту ')+(v.pass?t('the bill takes effect. ','закон вступает в силу. '):t('the bill is blocked. ','закон заблокирован. '))+t('Final step — ','Последний этап — ')+v.decider
 }
 if(/бюджет штат|казн|собрал|налог|collect|tax|treasury|revenue|budget/.test(q))return t('Income tax ','Подоходный налог ')+amount('income_tax')+t(', sales tax ',', налог с продаж ')+amount('sales_tax')+t(', corporate tax ',', налог на прибыль ')+amount('corporate_tax')+t('. Net state balance ','. Баланс штата ')+amount('treasury')+'.'
 if(dim||/выигр|проигр|побед|жител|населен|результат|gained|winner|loser|who benefits|who wins|population|residents/.test(q)){
 const key=/зарплат|зарабат|earn|wage|salary/.test(q)?'wages':/пособ|выплат|benefit|transfer/.test(q)?'benefits':'margin'
 const stats=scopeData.groups[dim||'income'].map(r=>({label:r.label,x:r.stats[key]})).filter(r=>r.x&&r.x.n>=30)
 const n=x=>compare?x.meanB-x.meanA:x.meanA
 const metric=key==='wages'?t('pay per worker','зарплата на работника'):key==='benefits'?t('direct payments per person','прямые выплаты на человека'):t('money left per resident','остаток на жителя')
 const up=materialOnly?s.largeWin:s.won,down=materialOnly?s.largeLoss:s.lost
 const summary=key!=='margin'?'':compare?(materialOnly?t('Gains ≥ $100 / losses ≥ $100 / others ','Выигрыш от $100 / потеря от $100 / остальные '):t('Gain / lose / unchanged ','Выиграли / проиграли / без изменений '))+[up,down,s.n-up-down].map(fmt).join(' / '):t('Above expenses ','В плюсе после расходов ')+fmt(s.aboveA)+t(' of ',' из ')+fmt(s.n)
 return (summary?summary+'. ':'')+(compare?t('Mean change in ','Среднее изменение, '):t('Mean ','Среднее, '))+metric+t(' (groups of 30+). ',' (группы от 30 человек). ')+stats.sort((a,b)=>n(b.x)-n(a.x)).map(r=>r.label+' '+signed(n(r.x))).join(' · ')
 }
 if(/пособ|выплат|помощ|пенси|benefit|transfer/.test(q))return t('Total direct payments ','Прямые выплаты ')+amount('benefits')+t('. Child, senior and resident payments ','. Детям, пожилым и всем жителям соответственно ')+['child_outlay','senior_outlay','resident_outlay'].map(amount).join(' / ')+'.'
 if(/рабочи[хе] мест|занят|безработ|employment|jobs?|лишил|потерял[аи]? работ/.test(q))return t('Jobs filled at period end ','Занятых рабочих мест на конец периода ')+fmt(atEnd('jobs',0))+(compare?' → '+fmt(atEnd('jobs',1)):'')+t('. Participating workers ','. Участников рынка труда ')+fmt(run.labor_pool)+'.'
 if(/компан|фирм|профит|прибыл|работник|зарплат|государств|бизнес|profit|business|workers?|compan|wage|landlord|арендодател/.test(q))return t('Gross pay ','Зарплаты до вычетов ')+amount('payroll')+t(', company profit ',', прибыль компаний ')+amount('companies')+t(', rental profit ',', прибыль собственников ')+amount('landlords')+t(', state balance ',', бюджет штата ')+amount('treasury')+t('. These measures overlap.','. Эти показатели пересекаются.')
 return t('Try a question about income, jobs, profits, capital, transfers, taxes, group differences or voting.','Могу сравнить доходы, работу, прибыль, капитал, выплаты, налоги, группы и результаты голосования.')
}

async function submitDesk(){
 if(reading||busy)return
 const value=$('#deskInput').value.trim(),mode=$('#deskMode').value
 if(!value)return
 const q=value.toLowerCase().replaceAll('ё','е')
 const question=mode==='question'
 const line={value,mode,source:question?windowName()+' · '+(comparing()?packageName(run.policy):'Current rules')+' · seed '+run.config.seed+' · '+fmt(run.config.households)+' homes':'Draft · Colorado 2026'}
 reading=true;$('#askNow').disabled=true
 try{
 if(question)line.answer=answerQuestion(q)
 else line.proposal=await request('draft',{text:value,model:!!$('#useModel')?.checked})
 }catch(e){line.answer=e.message}
 conversation.push(line)
 if(conversation.length>20)conversation.shift()
 reading=false
 if($('#askNow')){if($('#deskMode').value===mode)$('#deskInput').value='';$('#askNow').disabled=false;showConversation()}
}
function showConversation(){
 $('#conversation').innerHTML=conversation.map(({value,source,answer,proposal,mode},i)=>{
 if((page===8)!==(mode==='bill'))return ''
 let reply=answer?esc(answer):''
 if(proposal){
 const entries=Object.entries(proposal.changes)
 reply=`<small>${esc(proposal.mode)}</small>`
 if(entries.length)reply+=table(['Change','Baseline','Proposal'],entries.map(([k,v])=>`<tr><td>${data.rules[k].label}</td><td>${valueLabel(k,data.base[k])}</td><td>${valueLabel(k,v)}</td></tr>`).join(''))
 if(proposal.rejected.length||!entries.length)reply+=`<div class="note warn">Could not map this proposal fully. Unresolved text · ${esc(proposal.rejected.join(' / ')||value)}. Use target amounts from Adjust a rule and submit again. Nothing applied.</div>`
 else reply+=`<p class="small">A new bill starts from current law. Adding keeps other draft edits. Review the parsed terms before running.</p><div class="wrap"><button class="primary compact" onclick="applyDesk(${i},'review')">Review new draft →</button><button onclick="applyDesk(${i},'add')">Add to draft</button><button onclick="applyDesk(${i},'vote')">Test passage</button></div>`
 }
 return `<div class="bubbleMe">${esc(value)}</div><div class="bubbleAnswer"><small>${esc(source)}</small><div>${reply}</div></div>`
 }).join('')
 $('#conversation').scrollTop=$('#conversation').scrollHeight
}
function applyDesk(i,mode){
 const parsed=conversation[i].proposal
 if(parsed.rejected.length||busy)return
 draft={...(mode==='add'?draft:data.base),...parsed.changes}
 preset=packageName(draft);rail(true)
 if(mode==='vote')go(7)
 else{focusRule=Object.keys(parsed.changes)[0];designMode='sliders';go(8);toast('Draft ready. Review the values before running.')}
}
