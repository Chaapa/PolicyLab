// Annual funding, investigation cohorts and housing applications.
const foundationPreset={
 hiringCycle:2,auction:1,agenda:1,funding:1,resolution:1,reopenYears:1,planning:2,
 accountLimit:2000,depositYears:3,insurancePool:60,timeHours:180,careHours:60,
 nurseryHours:750,nannyHours:300,courseScale:1,purchaseMode:2,spendingPriority:2,caseYears:3
}
const foundationPriority=['После выплат','Пропорционально','Сначала надзор']
const foundationPurchase=['Как в 0.29 · бонус к цели','Без бонуса · 2,4%','Сравнение с арендой']
const foundationActive=c=>!!(c.purchaseMode||c.spendingPriority||c.caseYears)
const incomeModes=['Как в 0.31','Продление внешней работы','Продление и рабочие недели','Продление, недели и уход']
const foundationMetrics={
 purchaseEligible:'Проходят условия выкупа',purchaseApplicants:'Заявки жильцов',cheaperToBuy:'Семей, которым доступен выкуп дешевле аренды',
 auditRequested:'Лимит надзора, $',auditReserve:'Зарезервировано, $',auditAvailable:'Доступно на надзор, $',auditCost:'Потрачено на надзор, $',
 casesReported:'Новые сигналы',investigated:'Проверено новых',convicted:'Доказано новых',pendingCases:'Осталось в очереди',
 expiredCases:'Срок истёк',unavailableCases:'Выбыло из-за смерти или выезда',lateInvestigated:'Проверено из очереди',
 lateConvicted:'Обвинительные решения по прошлым делам',lateRestored:'Возвращено по старым делам, $',latePublicRestored:'Из них в казну, $',
 lateFines:'Штрафы по старым делам, $',lateRemoved:'Отстранено по старым делам',warningCount:'Сигналы напряжения в экономике'
}
const foundationWarnings={
 noInvestigations:'Есть сигналы, расследований нет',courtExpired:'Срок истёк до суда или пересмотра',casesExpired:'Закрыты дела без проверки',unfundedAid:'Выплаты профинансированы частично или не состоялись',
 emergencyDebt:'Задействован экстренный долг',stateDefault:'Списание долга штата',noBanks:'Закрыты все банки',
 massArrears:'У половины семей или больше недоплата',incomeShift:'Общий доход изменился минимум на четверть за год'
}
function foundationSettings(s,item){
 const select=(k,labels)=>`<label>${socAssumptions[k][0]}<select aria-label="${socAssumptions[k][0]}" onchange="socState.conditions['${k}']=Number(this.value);socChanged()">${options(labels,s.conditions[k])}</select></label>`
 return `<div class="spread"><h3>Переход от доходов 2026 года</h3><button type="button" onclick="foundationSet(100)">Общий эксперимент 0.31.1</button></div>
 <div class="socSettings">${item(['incomeLink',socAssumptions.incomeLink])}${select('incomeCycle',incomeModes)}</div>
 <small>При весе 0% продление отключено. При положительном весе каждый следующий режим добавляет одно условие. Внешнюю работу можно продлить со второго года. Число рабочих недель влияет на график и оплату. Учёт ухода требует включённого расписания. Кнопка 0.31.1 включает все три изменения и вес 100%.</small>
 <div class="spread"><h3>Бюджет, надзор и жильё</h3><button type="button" onclick="foundationSet()">Общий эксперимент 0.30</button></div>
 <div class="socSettings">${select('spendingPriority',foundationPriority)}${item(['caseYears',socAssumptions.caseYears])}${select('purchaseMode',foundationPurchase)}</div>
 <small>Кнопка заменит начальные условия и сохранит ваш проект. Включатся торги, найм в течение года, инициативы депутатов, лимит долга, вклады, планы, расписание, уход, обучение и возврат банков. Перенос дел на 0 лет закрывает непроверенные сигналы сразу.</small>`
}
function foundationSet(incomeLink=0){
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...foundationPreset,incomeLink}
 s.open=true;s.dirty=true;s.error=''
 socView()
}
function foundationCSV(){
 const o=socState.out,c=o.scope.conditions
 const metrics=['tax','aidRequested','aid','aidDenied','publicDebt','stateDefault','purchases','owners','homes','creditDenied',...Object.keys(foundationMetrics)]
 const rows=[['path','year','spendingPriority','caseYears','purchaseMode',...metrics,'warnings'].join(',')]
 for(const [path,panel] of Object.entries(o.paths)){
  for(const r of panel.rows.slice(1))rows.push([path,r.year,c.spendingPriority,c.caseYears,c.purchaseMode,...metrics.map(k=>r[k]),r.warnings.join('|')].join(','))
 }
 saveText('PolicyLab-030.csv',rows.join('\r\n'),'text/csv')
}
function foundationView(o,i){
 const s=socState,c=o.scope.conditions,rows=o.paths[s.track].rows,r=rows[i]
 const header=`<div class="spread socSub"><h2>Бюджет и надзор · ${r.year}</h2>${socTrack()}</div>`
 if(!i)return header+`<section class="card">Это исходные условия. ${socGoto('foundation',1,'Первый год расчёта')}</section>`
 const prev=rows[i-1].pendingCases||0
 const flagged=rows.slice(1).filter(y=>y.warningCount>0)
 const checked=r.investigated+r.lateInvestigated
 const oldCases=(r.courtMode?[]:r.lateCases).map(x=>socRow([x.year,x.person,socCash(x.amount),x.proved?'Доказано':'Не доказано',socCash(x.returned),socCash(x.fine)]))
 const line=k=>socLine(foundationMetrics[k],socNum(r[k]))
 const alerts=r.warnings.map(k=>foundationWarnings[k]).join(' · ')
 const grid=Object.entries(o.paths).map(([path,x])=>{
  const y=x.rows[i]
  return socRow([socBranches[path],socCash(y.aid),socCash(y.auditCost),socNum(y.investigated+y.lateInvestigated),socNum(y.pendingCases),socNum(y.purchases),socCash(y.publicDebt)])
 })
 return header+`<section class="card">
 <div class="spread"><h3>${foundationPriority[c.spendingPriority]} · перенос до ${c.caseYears} лет</h3>
 <button onclick="foundationCSV()">Все годы и ветки · CSV</button></div>
 ${!fixed&&!foundationActive(c)?'<button class="primary" onclick="foundationSet()">Настроить общий эксперимент 0.30</button>':''}
 <p>${c.funding?'Конверт выплат и проверок с учётом лимита долга — '+socCash(Math.max(0,r.fundingCash+r.issueLimit))+'.':'Лимит долга отключён. Выплаты не ограничены.'}
 Надзор финансируется из собранных налогов. Остаток резерва сохраняется в казне.</p>
 </section>
 <div class="socStats">${socCard('Выплаты',socCash(r.aid),'Запрошено '+socCash(r.aidRequested))}
 ${socCard('На надзор',socCash(r.auditAvailable),'Резерв '+socCash(r.auditReserve))}
 ${socCard('Проверено дел',socNum(checked),'Из очереди '+socNum(r.lateInvestigated))}
 ${socCard('Остались в очереди',socNum(r.pendingCases),r.oldestCase?'Самый ранний сигнал · '+r.oldestCase:'Нет отложенных дел')}</div>
 <div class="socGrid">
 <section class="card"><h2>Деньги за год</h2>
 ${socLine('Подоходный налог после недоимки',socCash(r.tax-r.evasionLoss))}
 ${socLine('Недофинансировано выплат',socCash(r.aidDenied))}
 ${socLine('Лимит надзора',socCash(r.auditRequested))}
 ${socLine('Расход по $1 500 за дело',socCash(r.auditCost-(r.courtCost||0)))}
 ${r.courtMode?socLine('Суд и пересмотр',socCash(r.courtCost)):''}
 ${socLine('Возврат по прошлым делам',socCash(r.lateRestored))}
 ${socLine('Из него в казну',socCash(r.latePublicRestored))}
 ${socLine('Штрафы по прошлым делам',socCash(r.lateFines))}
 ${socLine('Долг на конец года',socCash(r.publicDebt))}</section>
 <section class="card"><h2>Очередь расследований</h2>
 ${socLine('На начало года',socNum(prev))}${line('casesReported')}${line('investigated')}${line('lateInvestigated')}
 ${line('expiredCases')}${line('unavailableCases')}${line('pendingCases')}
 ${r.courtMode?socLine('Передано в суд',socNum(r.courtFiled))+socGoto('justice',i,'Суд и исполнение решений'):socLine('Доказано новых / прошлых',socNum(r.convicted)+' / '+socNum(r.lateConvicted))}
 <p>Сначала рассматриваются старые сигналы. Без решения по делу нет санкций.</p></section></div>
 ${oldCases.length?`<section class="card"><h2>Из прошлых лет · первые ${oldCases.length} проверок</h2>
 ${table(['Год сигнала','Житель','Сумма','Решение','Возврат','Штраф'],oldCases)}</section>`:''}
 <section class="card"><h2>Выкуп жилья · ${foundationPurchase[c.purchaseMode]}</h2>
 ${socLine('Подходят по доходу и взносу',socNum(r.purchaseEligible))}${socLine('Из них платёж ниже аренды',socNum(r.cheaperToBuy))}
 ${socLine('Заявки / не хватило кредита / сделки',[r.purchaseApplicants,r.creditDenied,r.purchases].map(x=>socNum(x)).join(' / '))}
 <p>${['При планировании с конкурирующими целями жилищная цель добавляет 18 п. п.','Вероятность заявки одинакова у всех подходящих семей.','Вероятность заявки при равных платежах равна 2,4%. Чем дешевле владение относительно аренды, тем выше вероятность.'][c.purchaseMode]}
 Вынужденные продажи по закону используют отдельное правило выкупа.</p></section>
 <section class="card"><h2>Что требует внимания · ${r.year}</h2>
 <p class="${alerts?'note warn':''}">${alerts||'В этом году заданные условия предупреждений не сработали.'}</p>
 <div class="socExamples">${flagged.map(x=>`<button onclick="socYear(${x.year-2026})" aria-pressed="${x.year===r.year}">${x.year} · ${x.warningCount}</button>`).join('')}</div>
 <small>Предупреждения описывают наблюдаемые события и не меняют ход расчёта. Балансы проверяются отдельно.</small></section>
 <section class="card"><h2>Все ветки в ${r.year} году</h2>
 ${table(['Ветка','Выплаты','Надзор','Проверено','Очередь','Выкупы','Долг'],grid)}</section>`
}
