// Personal settlement histories use the active legislative path and the common year.
const walletGoals=['Нет текущей цели','Резерв','Учёба','Своё жильё']
const walletWaves=['Без заявки','Первая волна','Вторая волна']
function walletSettings(s,item){
 return `<h3>Вклады и цели</h3><div class="socSettings">
 ${['accountLimit','panic','insuredLimit','insurancePool'].map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>Нулевой вклад отключает личные счета. Страховой фонд вносится один раз. Чтобы распределять деньги на резерв, учёбу и жильё, выберите этот режим в «Семейных планах» ниже.</small>`
}
function walletOpen(page){
 socState.walletPage=page
 socTab('wallets')
}
async function walletRun(mode){
 const s=socState,c=s.conditions
 if(s.loading||fixed)return
 const preset=mode==='example'||mode==='current'
 const original=s.beforeWallet,track=s.track,year=s.index,page=s.walletPage||0
 if(mode==='restore'){
  if(!original)return
  Object.assign(s,original)
  delete s.beforeWallet
 }else{
  if(!original)s.beforeWallet=socCopy({conditions:c,text:s.text,editor:s.editor,law:s.law,years:s.years,index:year,track})
  if(preset){
   if(mode==='example'){s.text='Платить $500 каждому жителю';s.law=null;s.editor='text'}
   s.years=Math.max(6,s.years)
   Object.assign(c,{accountLimit:2000,panic:100,insuredLimit:500,insurancePool:60,planning:2,hiringCycle:2,
                    funding:1,publicLimit:15000,shockYear:2030,shockYears:2,shockDepth:65,rollover:66,resolution:1})
  }else if(mode==='goals')c.planning=c.planning===2?1:2
  else if(mode==='panic'){
   if(c.panic)s.lastPanic=c.panic
   c.panic=c.panic?0:s.lastPanic||100
  }else if(mode==='insurance'){
   if(c.insuredLimit)s.lastCover=c.insuredLimit
   c.insuredLimit=c.insuredLimit?0:s.lastCover||500
  }
 }
 await socRun()
 if(s!==socState||!s.out?.paths)return
 s.track=mode==='restore'?original.track:mode==='example'?'law':track
 s.index=mode==='restore'?original.index||1:preset?4:year||1
 s.walletPage=mode==='goals'?2:preset||mode==='restore'||page===3?0:page
 s.tab='wallets';socRender()
}
function walletSetup(c){
 const run=(mode,label,primary=false)=>`<button class="${primary?'primary':''}" onclick="walletRun('${mode}')">${label}</button>`
 const active=c.accountLimit>0
 const actions=active?run('panic',c.panic?'Пересчитать без паники':'Включить панику',true)+
  run('insurance',c.insuredLimit?'Убрать страховку':'Включить страховку'):
  run('current','Проверить мой закон',true)+run('example','Пример паники с выплатой $500')
 return `<section class="card crisisIntro">
 <div class="eyebrow">${active?'Личные счета · срок в годах '+c.depositYears:'Личные вклады отключены'}</div>
 ${active?`<h3>Вклад до ${socCash(c.accountLimit)} · ${c.insuredLimit?'возмещение до '+socCash(c.insuredLimit):'без страховки'}</h3>
 <p>Реакция вкладчиков ${c.panic}% · фонд ${socCash(c.insurancePool)} на исходную семью · ${['годовой выбор','план резерва','три цели семьи'][c.planning]}. ${c.shockDepth?'Спад '+c.shockDepth+'% в '+c.shockYear+'–'+(c.shockYear+c.shockYears-1)+' годах.':'Спад отключён.'}</p>`:
 `<h3>Хватит ли денег, если вкладчики придут одновременно?</h3>
 <p>Проверьте, как банк возвращает деньги в две волны и сколько потеряет конкретный вкладчик. Для учебного примера выберите выплату $500 в месяц каждому жителю.</p>`}
 ${fixed?'<small>В разделе «Шесть сценариев» доступны готовые результаты. Для своего расчёта запустите приложение.</small>':
 `<div class="repButtons">${actions}${run('goals',c.planning===2?'Оставить только резерв':'Включить три цели')}
 ${socState.beforeWallet?run('restore','Вернуть мои условия'):''}</div>
 ${active?'':`<small>Обе проверки включат три цели, повторный найм, лимит долга $15 000 на семью и закрытие банков. В 2030–2031 годах спад 65%, продление до 66%. Срок не менее 6 лет. Условия вкладов и страховки заменятся параметрами примера. Первый вариант сохранит ваш закон.</small>`}`}
 </section>`
}
function walletView(o,i){
 const s=socState,rows=o.paths[s.track].rows,r=rows[i],c=o.scope.conditions,page=s.walletPage||0
 const heading=`<div class="spread socSub"><h2>Вклады и цели · ${r.year}</h2>${socTrack()}</div>`
 if(c.accountLimit==null)return heading+'<p>Запустите версию 0.27.</p>'
 if(!i)return heading+`<section class="card">Первый годовой вклад можно открыть в январе 2027 года. ${socGoto('wallets',1,'Открыть 2027 год')}</section>`
 const tabs=['Счета жителей','Очередь и фонд','Цели семьи',...(o.walletStudy?['Шесть сценариев']:[])]
 const choices=`<div class="socMode workMenu">${tabs.map((t,j)=>`<button aria-pressed="${j===page}" onclick="walletOpen(${j})">${t}</button>`).join('')}</div>`
 const body=page===3&&o.walletStudy?walletStudy(o.walletStudy):page===2?walletFamily(rows,i,c):
   c.accountLimit?walletStats(r,rows)+(page===1?walletBanks(r,i):walletPeople(r,rows)):
   `<section class="card"><h2>Как устроен вклад</h2><p>После обязательных расходов и планов семьи взрослый может разместить часть свободных денег. В январе он выбирает, снимать ли вклад досрочно. В декабре банк начисляет доступные проценты и возвращает остаток при наступлении срока или досрочном запросе. Убыток после возмещения уменьшает деньги семьи.</p>
   ${o.walletStudy?'<button class="link" onclick="walletOpen(3)">Посмотреть результаты шести сценариев →</button>':''}</section>`
 return heading+walletSetup(c)+choices+body+(page===3?'':`<div class="repButtons">
 <button onclick="walletExport('totals')">Вклады и цели · CSV</button>
 <button onclick="walletExport('family')">${socState.lifeUseID?'Счета бюджета №'+o.scope.inspect:'Счета выбранной семьи'} · CSV</button>
 <button onclick="workExport('banks')">Банки · CSV</button></div><small>Все четыре ветки с 2027 года. Счета семей и цели в долларах, банковские суммы в центах.</small>`)
}
function walletStats(r,rows){
 const peak=rows.slice(1).reduce((a,b)=>a.uninsuredLoss>=b.uninsuredLoss?a:b)
 const rush=rows.slice(1).reduce((a,b)=>a.rushQueued>=b.rushQueued?a:b)
 const jump=(t,label)=>`<button class="link" onclick="socYear(${t.year-2026})">${label} · ${t.year} →</button>`
 return `<div class="socStats">
 ${socCard('Вкладчики',socNum(r.depositors),'На счетах в январе $'+socCompact(r.placed))}
 ${socCard('Остались в очереди',socNum(r.waiting),'До декабря $'+socCompact(r.rushQueued))}
 ${socCard('Возместил фонд','$'+socCompact(r.coverPaid),'Требования $'+socCompact(r.claimedCover))}
 ${socCard('Потери после страховки','$'+socCompact(r.uninsuredLoss),socNum(r.saversHit)+' чел.')}</div>
 <div class="repButtons">${rush.rushQueued?jump(rush,'Самая крупная очередь в долларах'):''}${peak.uninsuredLoss?jump(peak,'Наибольший убыток'):''}</div>`
}
function walletTarget(r){
 return typeof lifeTarget==='function'?lifeTarget(r):r.profile
}
function walletPeople(r,rows){
 const f=walletTarget(r),a=f?.accounts||[],x=r.accountCase
 const label=b=>b.bank?crisisNames[b.bank-1]:'Нет открытого банка'
 const bar=b=>{
  const parts=[b.early,b.principal,b.paid,b.net,b.locked||0]
  return `<div class="walletStrip" aria-hidden="true">${parts.map((n,j)=>`<i class="walletPart${j}" style="width:${100*n/b.placed}%"></i>`).join('')}</div>`
 }
 const story=!x?`<section class="card"><h2>В этом году нет новых вкладов</h2><p>${r.lenders.every(b=>b.closed)?'Банки прекратили новые операции.':'Нет доступных вкладов из свободных денег семей.'} Выберите другой год на шкале.</p></section>`:
 `<section class="card"><div class="eyebrow">${r.saversHit?'Крупнейшая непокрытая потеря':r.waiting?'Крупнейшая отложенная сумма':'Пример вклада за год'} · семья №${x.household}</div>
 <div class="spread"><h2>Житель №${x.person} · ${label(x)}</h2><span class="crisisState ${x.net?'off':''}">${walletWaves[x.wave]}</span></div>
 <p>На счёте ${socCash(x.placed)}. ${x.wave?'Вкладчик запросил всю сумму. До декабря осталось получить '+socCash(x.placed-x.early)+'.':'Досрочного запроса не было.'}</p>
 ${bar(x)}
 <div class="walletKey">${['Выдано сразу','Возврат в декабре','Возместил фонд','Потеря',...(x.locked?['Осталось в банке']:[])].map((t,j)=>`<div><span><i class="walletPart${j}"></i>${t}</span><b>${socCash([x.early,x.principal,x.paid,x.net,x.locked][j])}</b></div>`).join('')}</div>
 <div class="socGrid"><div>${socLine('Потеря до страхования',socCash(x.loss))}${socLine('Заявлено фонду',socCash(x.claim))}</div>
 <div>${socLine('Проценты сверх вклада',socCash(x.interest))}${socLine('Семья получила всего',socCash(x.early+x.principal+x.paid+x.interest))}</div></div>
 <button class="link" onclick="walletOpen(1)">Проверить очередь и фонд →</button></section>`
 const family=`<section class="card"><h2>${f?'Счета семьи №'+f.household:'Выбранная семья'}</h2>
 ${a.length?table(['Житель','Банк','Заявка','В январе, $','Сразу, $','В декабре, $','Страховка, $','Потеря, $','Проценты, $','Остаток, $'],a.map(b=>socRow(['№'+b.person,label(b),b.placed?walletWaves[b.wave]:'—',...[b.placed,b.early,b.principal,b.paid,b.net,b.interest,b.locked].map(v=>socNum(v))])).join('')):'<p>В выбранной линии нет взрослых вкладчиков за этот год.</p>'}
 <small>Нулевая сумма означает, что вклад не открывали. ${socState.lifeUseID?'Счета относятся к закреплённому бюджету в разделе «Время и капитал». Для целей семьи используется наблюдаемый житель из условий.':'Измените номер семьи в условиях, чтобы проследить другую историю.'}</small>
 ${a.length?walletHistory(rows,r,f):''}</section>`
 return story+family
}
function walletHistory(rows,r,f){
 const series=rows.filter(t=>t.year<=r.year&&walletTarget(t)?.household===f.household&&walletTarget(t).accounts?.length)
 return `<h3>Движение денег в этой семье</h3>${table(['Год','В январе, $','Забрали досрочно, $','Вернул банк в декабре, $','Компенсация, $','Потеряли, $','Остаток, $'],series.map(t=>{
 const list=walletTarget(t).accounts
 return socRow([`<button class="link" onclick="socYear(${t.year-2026})">${t.year}</button>`,...['placed','early','principal','paid','net','locked'].map(k=>socNum(list.reduce((a,b)=>a+b[k],0)))])
 }).join(''))}<small>В таблице учтена основная сумма вклада. Проценты за выбранный год показаны отдельно.</small>`
}
function walletBanks(r,i){
 const c=socMoneyCents
 return `<section class="card"><div class="spread"><h2>Две волны снятия денег</h2>${socGoto('crisis',i,'Долг штата')}</div>
 <p>Сначала вкладчики реагируют на новости и очередь прошлого года. Затем остальные видят долю клиентов своего банка, уже запросивших деньги. Каждая волна делит доступные средства пропорционально сумме заявок.</p>
 <div class="walletBanks">${r.lenders.map((b,k)=>{
  const demand=b.firstClaims+b.laterClaims,wait=demand-b.withdrawn
  return `<div><div class="spread"><b>${crisisNames[k]}</b><span class="crisisState ${b.closed?'off':''}">${b.closed?'Закрыт':b.injection?'Восстановлен':b.capital<=0?'Нет капитала':'Открыт'}</span></div>
  ${socLine('Вкладчики',socNum(b.clients))}${socLine('На счетах',c(b.saverStart))}${socLine('В том числе новые',c(b.saverNew))}
  ${socLine('Куплено облигаций',c(b.purchasedNotes))}${socLine('Доступно сразу',c(b.queueCash))}
  ${socLine('Первая волна',c(b.firstClaims))}${socLine('Вторая волна',c(b.laterClaims))}
  <div class="walletStrip"><i class="walletPart0" style="width:${demand?100*b.withdrawn/demand:0}%"></i><i class="walletPart3" style="width:${demand?100*wait/demand:0}%"></i></div>
  ${socLine('Выдано сразу',c(b.withdrawn))}${socLine('Ждали до декабря',c(wait))}
  ${socLine('Убыток после страховки',c(b.writeDown-b.insurance))}</div>`
 }).join('')}</div>
 <small>Статус банка относится к концу года. До погашения займов штату вложенные в них деньги нельзя выдать вкладчикам.</small></section>
 <section class="card"><div class="spread"><h2>Декабрьский расчёт</h2><button class="link" onclick="workOpen(1)">Баланс банков →</button></div>
 <div class="socGrid"><div><h3>Вклады</h3>
 ${socLine('Осталось после очереди',socCash(r.placed-r.rushPaid))}${socLine('Банки вернули в декабре',socCash(r.matured))}
 ${socLine('До следующего года',socCash(r.locked))}${socLine('Потери до возмещения',socCash(r.depositLoss))}${socLine('Проценты отдельно',socCash(r.depositYield))}
 </div><div><h3>Страховой фонд</h3>
 ${socLine('Остаток в январе',socCash(r.coverStart))}${socLine('Лимит на человека',socCash(r.insuredLimit))}
 ${socLine('Требования в пределах лимита',socCash(r.claimedCover))}${socLine('Выплачено',socCash(r.coverPaid))}
 ${socLine('Остаток на следующий год',socCash(r.coverLeft))}</div></div>
 <p>Из потерь ${socCash(r.depositLoss-r.claimedCover)} превышают лимиты возмещения. Ещё ${socCash(r.claimedCover-r.coverPaid)} не покрыл фонд из-за нехватки денег. Поддержка капитала банка оплачивается отдельно, до расчётов с вкладчиками.</p>
 ${socLine('Расхождение по основной сумме вкладов',socCash(r.placed-r.rushPaid-r.matured-r.coverPaid-r.uninsuredLoss-r.locked))}
 </section>`
}
function walletGoalCard(household,x,title){
 const sum=a=>a.reduce((s,v)=>s+v,0)
 return `<section class="card"><div class="eyebrow">${title}</div><div class="spread">
 <h2>Семья №${household} · срок до конца ${x.deadline} года</h2><span class="crisisState">${walletGoals[x.primary]}</span></div>
 <p>После обычных расходов и старых счетов доступно ${socCash(x.available)}. На три цели выделено ${socCash(sum(x.budget))}. ${x.changed?'Семья сменила главную цель.':''}</p>
 <div class="walletBudget">${x.need.map((n,j)=>`<div><div class="spread"><b>${walletGoals[j+1]}</b>${x.primary===j+1?'<span>Главная цель</span>':''}</div>
 <div class="crisisProgress"><i style="width:${n?100*x.budget[j]/n:0}%"></i></div>
 ${socLine('Нужно',socCash(n))}${socLine('Выделено',socCash(x.budget[j]))}
 ${socLine('Потрачено',socCash(x.spent[j]))}</div>`).join('')}</div>
 ${socLine('На сколько не хватило бюджета',socCash(x.short))}${socLine('Из выделенной суммы осталось',socCash(sum(x.budget)-sum(x.spent)))}
 <small>Полосы показывают долю цели, обеспеченную деньгами. Учёба требует выбора взрослого, покупка жилья зависит от предложения и ипотеки. Обычные накопления учитываются отдельно.</small></section>`
}
function walletFamily(rows,i,c){
 const r=rows[i],f=r.profile,x=r.goalCase
 if(c.planning!==2)return `<section class="card"><h2>Резерв, учёба и своё жильё</h2><p>Семья выбирает, на что сначала направить свободные деньги. После просрочки растёт приоритет резерва. При отсутствии работы важнее становится обучение. Арендаторы могут копить на первый взнос. Для сравнения включите три цели.</p>
 ${socGoto('choice',i,'Текущий выбор жителей')}</section>`
 return `<div class="socStats">${socCard('Не хватило на все цели',socNum(r.goalShort),'Семей в начале года')}
 ${socCard('Сменили приоритет',socNum(r.goalSwitches),'Семей с новой главной целью')}
 ${socCard('Выделено','$'+socCompact(r.reserved),'Без повторного счёта')}
 ${socCard('Потрачено','$'+socCompact(r.goalSpent),'На три цели за год')}</div>
 ${f?.goals?walletGoalCard(f.household,f.goals,'Выбранная семья'):'<section class="card">У выбранной семьи в этом году нет действующего плана.</section>'}
 ${x&&x.household!==f?.household?walletGoalCard(x.household,x,'Пример нехватки денег на несколько целей'):''}
 <section class="card"><div class="spread"><h2>Как распределились приоритеты</h2>${socGoto('choice',i,'Решения взрослых')}</div>
 ${table(['Цель','Главная у семей','Семей с расходами','Потрачено, $'],r.priorities.map((n,j)=>socRow([walletGoals[j+1],socNum(n),socNum([r.bufferGoals,r.schoolGoals,r.homeGoals][j]),socNum([r.bufferSpent,r.schoolSpent,r.homeSpent][j])])).join(''))}
 <small>В расходах на жильё показаны собственные деньги сверх возвращённого залога. В резерве показан дополнительный взнос по плану.</small>
 <button class="link" onclick="crisisOpen(1)">История резерва семьи →</button></section>`
}
function walletStudy(d){
 const labels={control:'Без вкладов',calm:'Вклады без паники',run:'Паника',insured:'Паника и страховка',goals:'Страховка и три цели',rescue:'Страховка и помощь банкам'}
 const a=d.summary
 return `<section class="card"><div class="eyebrow">Отдельное исследование · 2027–2036</div>
 <h2>Шесть сценариев на одинаковых выборках</h2>
 <p>По ${socNum(d.size)} исходных семей в каждой из ${d.seeds.length} выборок. Везде действует проект ежемесячной выплаты $500 каждому жителю. В 2030–2031 годах спад 65%, продление долга до 66%. Последние два сценария отдельно меняют вариант со страховкой.</p>
 ${table(['Условия','Ждали до декабря, $','Потери до страховки, $','Возмещено, $','Потеряли, $','Банков закрыто'],Object.entries(labels).map(([k,label])=>socRow([label,...['rushQueued','depositLoss','coverPaid','uninsuredLoss','banksClosed'].map(t=>socNum(a[k][t],1))])).join(''))}
 <p>Для варианта с паникой и страховкой фонд исчерпан в ${a.insured.exhausted} из ${d.seeds.length} выборок. В среднем ${socCash(a.insured.depositLoss-a.insured.claimedCover)} превышали лимит на человека, на выплату ещё ${socCash(a.insured.claimedCover-a.insured.coverPaid)} не хватило денег фонда.</p>
 <h3>Как изменились решения семей</h3>
 ${table(['При страховке','Оплачено курсов','Семей в своём жилье','Семей с недоплатой'],['insured','goals'].map((k,j)=>socRow([j?'Три цели':'Только резерв',...['trainees','owners','stressed'].map(t=>socNum(a[k][t],1))])).join(''))}
 <small>Средние по выборкам. Суммы и курсы за десять лет, число закрытых банков, владельцев и семей с недоплатой на конец 2036 года. Эти результаты не зависят от выбранного выше проекта. Каждый вариант использует синтетическое население.</small>
 <div class="repButtons">${Object.entries({panic:'Паника',insurance:'Страховка',goals:'Три цели',rescue:'Поддержка банков'}).map(([k,name])=>`<button onclick="walletPair('${k}')">${name} · план А/Б</button>`).join('')}</div>
 <small>Чтобы повторить сравнение, скачайте JSON и откройте «Серия прогонов → Повторить из плана JSON» в локальном приложении.</small></section>`
}
function walletPair(k){
 saveText('PolicyLab-'+k+'-027.json',JSON.stringify(socState.out.walletStudy.pairs[k],null,2))
}
function walletExport(mode){
 const data=[]
 const fields=['depositors','depositOpening','releasedEarly','newDeposits','locked','placed','rushPeople','rushClaims','rushPaid','waiting','rushQueued','matured','depositLoss','claimedCover','coverStart','coverPaid','coverLeft','uninsuredLoss','saversHit','depositYield','banksClosed','lifeBudget','reserved','goalSpent','goalShort','goalSwitches','schoolSpent','homeSpent','bufferSpent']
 const columns=['person','bank','carried','fresh','due','locked','placed','wave','early','principal','interest','loss','claim','paid','net']
 for(const [path,panel] of Object.entries(socState.out.paths)){
  for(const r of panel.rows.slice(1)){
   const f=mode==='family'?walletTarget(r):r.profile,x=f?.goals
   if(mode==='family'){
    const accounts=f?.accounts?.length?f.accounts:[{}]
    for(const a of accounts)data.push({path,year:r.year,household:f?.household,...Object.fromEntries(columns.map(k=>[k,a[k]]))})
   }else{
    const row={path,year:r.year,...Object.fromEntries(fields.map(k=>[k,r[k]])),household:f?.household,primary:x?.primary,available:x?.available}
    for(const [j,label] of ['reserve','school','home'].entries())for(const k of ['need','budget','spent'])row[label+'_'+k]=x?.[k]?.[j]
    data.push(row)
   }
  }
 }
 const keys=Object.keys(data[0])
 saveText('PolicyLab-savings-'+mode+'-usd.csv',[keys.join(','),...data.map(row=>keys.map(k=>row[k]??'').join(','))].join('\r\n'))
}
