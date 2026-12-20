let conversation=[],reading=false
const askSamples=['Кому это выгодно?','Сколько работников получили повышение по службе?','Кто выигрывает по доходу?','У кого сосредоточен капитал?','Кто получает больше — работники или компании?','Как изменилась покупательная способность?', 'Какова стабильность системы?', 'Почему люди проиграли?', 'How much did the state collect?','Кто выигрывает по возрасту?']
function assistantView(){
 $('#stage').innerHTML=contextTop('Ask about results','Read the last completed run. Questions leave your laws and simulation untouched. Flow amounts are totals for the selected period.',false)+
 `<section class="card"><div class="spread"><h2>Ask a question</h2><button class="hintBtn" onclick="go(14)">${esc(agentModels.analysis||deskModes.analysis[agentMode.analysis])} ⓘ</button></div>
 <p>Ask in English or Russian about jobs, earnings, capital, group differences or voting. To change the economy, use Change law.</p>
 <form onsubmit="event.preventDefault();submitDesk()" class="deskForm">
 <textarea rows="3" maxlength="2000" id="deskInput" aria-label="Question" placeholder="Кто выигрывает по возрасту?" required></textarea>
 <div class="spread"><button id="askNow" class="primary" ${reading?'disabled':''}>Get answer →</button></div></form>
 <div class="deskChips">${askSamples.map((s,i)=>`<button onclick="$('#deskInput').value=askSamples[${i}];$('#deskInput').focus()">${s}</button>`).join('')}</div>
 <div id="conversation" aria-live="polite"></div></section>
 <div class="wrap"><button onclick="go(6)">Inspect group results</button><button onclick="designMode='text';go(8)">Write a new bill →</button></div>`
 showConversation()
}
function roleAnswer(compare,t){
 const {total,groups}=scopeData.beneficiaries
 const labels={'Worker only':'Только работники','Worker and owner':'Работники с долей собственности','Owner only':'Только владельцы','Neither role':'Прочие домохозяйства'}
 const value=g=>(compare?g.paths[1].margin-g.paths[0].margin:g.paths[0].margin)/g.homes
 const intro=compare?t('Homes with more left / less / unchanged ','У домохозяйств осталось больше / меньше / столько же ')+[total.won,total.lost,total.homes-total.won-total.lost].map(fmt).join(' / '):t('Homes above costs ','Домохозяйств с положительным остатком ')+fmt(total.paths[0].positive)+t(' of ',' из ')+fmt(total.homes)
 return intro+'. '+(compare?t('Mean change per home','Среднее изменение остатка на домохозяйство'):t('Mean left per home','Средний остаток на домохозяйство'))+' · '+
  [...groups.roles].sort((a,b)=>value(b)-value(a)).map(g=>t(g.label,labels[g.label])+' ('+fmt(g.homes)+') '+money(value(g),2)).join(' · ')
}
function answerQuestion(q){
 const ru=/[а-яё]/i.test(q),t=(en,r)=>ru?r:en
 const compare=comparing(),s=scopeData.all.stats.margin,h=scopeData.holdings[branch()]
 const signed=v=>(v>0?'+':'')+money(v,2)
 if(moneyMode()&&/эмисси|инфляц|денежн|ставк[аиу]|выдал[аи]? кредит|депозит|банк[аиу]?(?: |$)|money issue|inflation|banking|policy rate/.test(q)){
  const i=branch()
  return t('Direct issue to residents ','Эмиссия для жителей ')+money(flow('issuance',i))+t('. Outstanding deposits from lending ','. Депозиты, созданные кредитами на конец периода ')+money(atEnd('bank_money',i))+t('. Policy rate ','. Базовая ставка ')+bankRate(atEnd('policy_bp',i))+t('. Bundle index, January = 100 · ','. Индекс цены набора, январь = 100 · ')+macroNumber('price_index',atEnd('price_index',i))
 }
 if(moneyMode()&&/стартап|основа[лт]|откры[лт].*бизнес|предпринимат|founders?|startups?/.test(q)){
  const i=branch()
  return t('New firms in this period ','Новых компаний за период ')+fmt(flow('startups',i))+t('. Resident firms still active, including earlier starts ','. Работают на конец периода, включая открытые ранее, ')+fmt(atEnd('surviving_startups',i))+t('. Founders invested ','. Основатели вложили ')+money(flow('founder_cash',i))+t(' and received ',' и получили ')+money(flow('founder_pay',i))+t(' in dividends.',' дивидендов.')
 }
 if(/промышлен|производств|продукци|склад|запас[ыаов]|industr|supply chain|inventor|manufactur|что произв|output|кредит|loan|за[её]м|банк[аиу]?\b/.test(q)){
  if(!run.industry)return t('Open Economy to enable production and company finance.','Откройте Economy, чтобы включить производство и финансирование компаний.')
  const side=branch()
  return t('Lots made ','Произведено партий ')+fmt(flow('produced',side))+t('. Closing stock ','. На складе к концу периода ')+fmt(atEnd('stock',side))+t('. Company loans outstanding ','. Остаток кредитов компаний ')+money(atEnd('loans',side),2)+t('. Equipment purchases ','. Вложения в оборудование ')+money(flow('investment',side),2)+t('. See Economy for orders and credit.','. Заказы и кредиты можно проверить в Economy.')
 }
 if(/карьер|повышени[еяй].*(служб|должн)|получил[аи]? повышени[ея]([?!.]|$)|promot|career/.test(q)){
  if(!run.agents)return t('Open Agents and enable personal skill checks to simulate promotions.','Откройте Agents и включите индивидуальные навыки для расчёта повышений.')
  const a=run.agents.paths[branch()],test=a.checks.promotion
  const rules=branch()?t('Proposal','Предложение'):t('Current rules','Текущие правила')
  return rules+t(' · full year 2026. Workers promoted ',' · весь 2026 год. Получили повышение ')+fmt(a.advanced)+t('. Total promotions ','. Всего повышений ')+fmt(a.awards)+t('. Passed checks ','. Успешных проверок ')+fmt(test.successes)+t(' out of ',' из ')+fmt(test.trials)+t('. Promotion slots are limited. See Agents for individual odds and rolls.','. Число мест ограничено. В Agents видны шансы и результаты каждого работника.')
 }
 if(/^(who benefits|who gains|who wins|кому (это )?выгодно|кто (от этого )?(выиграет|выигрывает|выиграл))[\s?!.]*$|по ролям|by (economic )?role/.test(q))return roleAnswer(compare,t)
 const amount=k=>compare?money(flow(k,0))+' → '+money(flow(k,1))+' ('+signed(flow(k,1)-flow(k,0))+')':money(flow(k,0))
 if(/profit.shar|owner pay|выплат.*владельц|дел[ияи].*прибыл|прибыл.*работник|дол[яю].*прибыл/.test(q))return t('Employee profit share ','Работники получили из прибыли ')+amount('profit_pay')+t('. Cash distributed to business and rental owners ','. Владельцы компаний и арендного жилья получили ')+amount('owner_pay')+t('. The remaining profit stays in the businesses. See Who benefits? for the breakdown.','. Остаток прибыли остаётся в бизнесе. Разбивка по группам доступна в Who benefits?.')
 const dim=Object.entries({age:/возраст|молод|пенсион|age|senior/,race:/рас[аеуыо]|race|racial/,origin:/латино|происхож|hispanic|origin/,sex:/полу|мужчин|женщин|по пол|sex|male|women|men\b/,disability:/инвалид|disab/,education:/образован|education|college/,tenure:/арендатор|tenant|renter/,family:/дет[ьяией]|child|famil/,district:/район|district/,liquidity:/сбереж|saving/,labor:/по работ|by work/,income:/доход|income/}).find(([k,r])=>r.test(q))?.[0]
 if(/skin|color|цвет.*кож|оттен/.test(q))return t('Individual skin tone is unavailable. Groups → Skin tone bounds shows the range of possible results after a comparison.','В данных нет оттенка кожи. После сравнения в Groups → Skin tone bounds можно проверить диапазон возможных результатов.')
 if(/гендер|gender/.test(q))return t('Colorado Health Access Survey weighted adult shares. ','Доли взрослых в Colorado Health Access Survey. ')+run.society.gender.groups.map(g=>g.label+' '+pct(g.share)).join(' · ')
 if(/капитал|владе|собственност|накоплен|богатств|capital|ownership|wealth|who owns/.test(q))return t('At period end the top 10% in each market hold ','На конец периода доля верхних 10% в каждой категории составляет ')+pct(h.assets.cash.top10)+t(' of household cash, ',' денег домохозяйств, ')+pct(h.assets.capital.top10)+t(' of operating funds and ',' капитала компаний и ')+pct(h.assets.units.top10)+t(' of rental units. The groups differ.',' сдаваемого жилья. Это разные группы владельцев.')
 if(/сколько.*арендодател|откуда.*арендодател|how many.*owners|how many.*landlords/.test(q))return fmt(run.landlords)+t(' simulated rental owners. Target number of renters per owner ',' условных арендодателей. Целевое число квартир на одного владельца до добавления свободных ')+run.config.units_per_owner+t('. See Ownership for the district breakdown.','. Разбивка по районам есть в Ownership.')
 if(/почему|\bwhy\b/.test(q)&&compare&&/проигр|потер|хуже|lost|lose|worse/.test(q)){
 const x=scopeData.movement[materialOnly?'lostLarge':'lost']
 if(!x.n)return t('No losses in this selection.','В выбранном периоде потерь нет.')
 const names=['Трудовые доходы','Выплаты','Прочие доходы','Выплаты владельцам','Доля прибыли у работников','Налоги и взносы','Жильё','Остальные расходы']
 return t('Mean contributions per losing resident. ','Средний вклад в изменение бюджета одного проигравшего жителя. ')+Object.entries(x.parts).map(([k,v],i)=>(ru?names[i]:partsOfBudget[k])+' '+signed(v/x.n)).join(' · ')+t('. Household example #','. Пример домохозяйства №')+x.example
 }
 if(/вероятност|odds|probabilit|chance/.test(q)){
 const s=powerTrials();return t('Power scenario. Approved ','Сценарий Power. Одобрен ')+pct(s.approval)+t(', remains effective ',', действует ')+pct(s.force)+t('. These are conditional trials.','. Это условные сценарии проведения закона.')
 }
 if(/ветв|власт|решени|принима|вето|veto|authority|power|governor|legislat/.test(q)){
 if(!draftCount()||pendingText)return t('Open Power for the legislature, governor, electorate and courts. Draft a bill to test the vote.','Во вкладке Power показаны парламент, губернатор, избиратели и суды. Для проверки голосования добавьте закон.')
 const v=decision(civic,taxReferral())
 return t('Under the voting assumptions for your draft, ','При заданных голосах по текущему проекту ')+(v.pass?t('the bill takes effect. ','закон вступает в силу. '):t('the bill is blocked. ','закон заблокирован. '))+t('Final step — ','Последний этап — ')+v.decider
 }
 if(/бюджет штат|казн|собрал|налог|collect|tax|treasury|revenue|budget/.test(q))return t('Income tax ','Подоходный налог ')+amount('income_tax')+t(', sales tax ',', налог с продаж ')+amount('sales_tax')+t(', corporate tax ',', налог на прибыль ')+amount('corporate_tax')+t('. Net state balance ','. Баланс штата ')+amount('treasury')+'.'
 if(dim||/выигр|проигр|побед|жител|населен|результат|gained|winner|loser|who benefits|who wins|population|residents/.test(q)){
 const key=/зарплат|зарабат|earn|wage|salary/.test(q)?'wages':/пособ|выплат|benefit|transfer/.test(q.replace('who benefits',''))?'benefits':'margin'
 const stats=scopeData.groups[dim||'income'].map(r=>({label:r.label,x:r.stats[key]})).filter(r=>r.x&&r.x.n>=30)
 const n=x=>compare?x.meanB-x.meanA:x.meanA
 const metric=key==='wages'?t('pay per worker','зарплата на работника'):key==='benefits'?t('direct payments per person','прямые выплаты на человека'):t('money left per resident','остаток на жителя')
 const up=materialOnly?s.largeWin:s.won,down=materialOnly?s.largeLoss:s.lost
 const summary=key!=='margin'?'':compare?(materialOnly?t('Gains ≥ $100 / losses ≥ $100 / others ','Выигрыш от $100 / потеря от $100 / остальные '):t('Gain / lose / unchanged ','Выиграли / проиграли / без изменений '))+[up,down,s.n-up-down].map(fmt).join(' / '):t('Above expenses ','В плюсе после расходов ')+fmt(s.aboveA)+t(' of ',' из ')+fmt(s.n)
 return (summary?summary+'. ':'')+(compare?t('Mean change in ','Среднее изменение, '):t('Mean ','Среднее, '))+metric+t(' (groups of 30+). ',' (группы от 30 человек). ')+stats.sort((a,b)=>n(b.x)-n(a.x)).map(r=>r.label+' '+signed(n(r.x))).join(' · ')
 }
 if(/пособ|выплат|помощ|пенси|benefit|transfer/.test(q))return t('Total direct payments ','Прямые выплаты ')+amount('benefits')+t('. Child, senior, worker and resident payments ','. Детям, пожилым, работникам и всем жителям соответственно ')+['child_outlay','senior_outlay','worker_outlay','resident_outlay'].map(amount).join(' / ')+'.'
 if(/рабочи[хе] мест|занят|безработ|employment|jobs?|лишил|потерял[аи]? работ/.test(q))return t('Jobs filled at period end ','Занятых рабочих мест на конец периода ')+fmt(atEnd('jobs',0))+(compare?' → '+fmt(atEnd('jobs',1)):'')+t('. Participating workers ','. Участников рынка труда ')+fmt(run.labor_pool)+'.'
 if(/компан|фирм|профит|прибыл|работник|зарплат|государств|бизнес|profit|business|workers?|compan|wage|landlord|арендодател/.test(q))return t('Gross pay ','Зарплаты до вычетов ')+amount('payroll')+t(', company profit ',', прибыль компаний ')+amount('company_profit')+t(', rental profit ',', прибыль собственников ')+amount('rental_profit')+t(', state balance ',', бюджет штата ')+amount('treasury')+t('. These measures overlap.','. Эти показатели пересекаются.')
 return t('Try a question about income, jobs, profits, capital, transfers, taxes, group differences or voting.','Могу сравнить доходы, работу, прибыль, капитал, выплаты, налоги, группы и результаты голосования.')
}

async function submitDesk(){
 if(reading||busy)return
 const value=$('#deskInput').value.trim(),model=agentModels.analysis
 if(!value)return
 const source=windowName()+' · '+(comparing()?packageName(run.policy):'Current rules')+' · seed '+run.config.seed+' · '+fmt(run.config.households)+' homes'
 const facts=agentAnswer(value.toLowerCase().replaceAll('ё','е'))
 const line={value,source,answer:facts}
 reading=true;$('#askNow').disabled=true
 try{
 if(model){
 const summary=['jobs','payroll','company_profit','rental_profit','treasury','benefits'].map(k=>k+' '+(k==='jobs'?fmt(atEnd(k)):money(flow(k)))).join(' / ')
 line.comment=(await request('advice',{job:'analysis',model,text:[source,summary,facts,value].join('\n')})).answer
 line.model=model
 }
 }catch(e){line.comment=e.message}
 conversation.push(line);if(conversation.length>20)conversation.shift()
 reading=false
 if(page===10){$('#deskInput').value='';$('#askNow').disabled=false;showConversation()}
}
function showConversation(){
 $('#conversation').innerHTML=conversation.map(({value,source,answer,model,comment})=>`<div class="bubbleMe">${esc(value)}</div><div class="bubbleAnswer"><small>${esc(source)}</small><div>${esc(answer)}</div>${comment?`<p><b>${esc(model||'Local model')}</b> · ${esc(comment)}</p>`:''}</div>`).join('')
 $('#conversation').scrollTop=$('#conversation').scrollHeight
}
