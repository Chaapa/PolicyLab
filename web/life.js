// Yearly household ledgers, working students and multi-year balances.
const lifeLabels={
 nursery:'Оплата детского сада',nanny:'Оплата няни',transitions:'Наследство, переезды и состав семьи',wages:'Зарплата и работа на стройке',pensions:'Пенсии',continuedOther:'Прочие поступления из 2026 года',
 tax:'Подоходный налог и сборы',grants:'Выплаты штата',tuition:'Оплата курсов',returns:'Доходность сбережений',
 market:'Покупки у предприятий',ownerPay:'Дивиденды предприятий',venture:'Открытие фирмы',
 support:'Алименты и опека',justice:'Нарушения, возвраты и штрафы',propertyTrade:'Расчёты при сделках с жильём',
 bills:'Остальные расходы и старые счета',rent:'Оплаченная аренда',principal:'Погашение ипотеки',
 interest:'Проценты по ипотеке',rentIncome:'Арендный доход и дивиденды',vacancy:'Содержание пустующего жилья',
 foreclosure:'Деньги после взыскания',depositInterest:'Проценты по вкладам',depositLoss:'Потери вкладчиков',
 insurance:'Страховое возмещение',business:'Стоимость долей предприятий',dwelling:'Стоимость своего жилья',
 investments:'Арендные объекты и доли компаний',mortgage:'Изменение ипотечного долга',arrears:'Изменение недоплаты',
 cash:'Свободные деньги',security:'Залог за жильё',fund:'Инвестиционный резерв',savings:'Срочные вклады'
}
const lifeSigned=v=>v<0?'−$'+socNum(-v):v>0?'+$'+socNum(v):'$0'
const lifeCurrency=v=>v<0?'−$'+socNum(-v):socCash(v)
function lifeSettings(s,item){
 return `<h3>Время и капитал</h3><div class="socSettings">
 ${['depositYears','timeHours','studyHours','careHours'].map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>Ноль часов на взрослого отключает расписание. Время учёбы и ухода делится с работой. До шести лет ребёнку требуется вдвое больше часов. Срок действует при ненулевом лимите вклада.</small>`
}
function lifeOpen(n){
 socState.lifePage=n
 socTab('life')
}
function lifePick(name){
 socState.lifePick=name
 socRender()
}
async function lifeRun(mode,id){
 const s=socState
 if(s.loading||fixed)return
 const track=s.track,i=s.index||1,page=s.lifePage||0,c=s.conditions,original=s.beforeLife
 const pinned=s.lifeUseID?s.out?.scope?.inspect:null
 if(mode==='restore'){
  if(!original)return
  Object.assign(s,original)
  delete s.beforeLife
 }else if(mode!=='inspect'){
  if(!original)s.beforeLife=socCopy({conditions:c,text:s.text,editor:s.editor,law:s.law,years:s.years,index:i,track})
  if(mode==='demo'||mode==='custom'){
   if(mode==='demo'){s.text='Платить $500 каждому жителю';s.law=null;s.editor='text'}
   s.years=Math.max(s.years,6)
   Object.assign(c,{depositYears:3,timeHours:180,studyHours:40,careHours:30,accountLimit:2000,
    panic:100,insuredLimit:500,insurancePool:60,planning:2,hiringCycle:2,funding:1,publicLimit:15000,
    shockYear:2030,shockYears:2,shockDepth:65,rollover:66,resolution:1})
  }else if(mode==='clock')c.timeHours=c.timeHours?0:180
  else if(mode==='term')c.depositYears=c.depositYears===1?3:1
  else if(mode==='study')c.studyHours=c.studyHours===20?40:20
 }
 await socRun(false,false,false,false,mode==='inspect'?id:mode==='restore'?null:pinned)
 if(s!==socState||!s.out?.paths)return
 const demo=mode==='demo'||mode==='custom'
 s.tab='life';s.track=mode==='restore'?original.track:mode==='demo'?'law':track
 s.index=mode==='restore'?original.index:demo?2:i
 s.lifePage=demo?1:mode==='restore'||mode==='inspect'||page===3?0:page
 socRender()
}
function lifeSetup(c){
 const key=(mode,title,cls='')=>`<button class="${cls}" onclick="lifeRun('${mode}')">${title}</button>`
 const active=c.timeHours||c.depositYears>1&&c.accountLimit
 const schedule=c.timeHours?`${c.timeHours} ч в месяц · курс ${c.studyHours} ч · уход ${c.careHours} ч на ребёнка`:'Расписание выключено'
 const term=c.accountLimit?`вклад до ${socCash(c.accountLimit)} · срок в годах ${c.depositYears}`:'личные вклады отключены'
 return `<section class="card lifeTop"><div class="eyebrow">Семейный бюджет · ${term}</div>
 <h3>${active?schedule:'Сколько времени остаётся на работу и учёбу?'}</h3>
 ${fixed?'<p>В сохранённом примере доступны расчёт капитала и пять сценариев. Для изменения условий запустите приложение.</p>':
 `<div class="repButtons">${active?
 key('clock',c.timeHours?'Отключить расписание':'Включить расписание','primary')+(c.timeHours?key('study',c.studyHours===20?'Курс по 40 ч':'Курс по 20 ч'):'')+
 (c.accountLimit?key('term',c.depositYears===1?'Вклад на 3 года':'Вклад на год'):''):
 key('demo','Пример с работой и учёбой','primary')+key('custom','Применить к моему закону')}
 ${socState.beforeLife?key('restore','Вернуть мои условия'):''}</div>
 ${active?'':'<small>Оба варианта включат 180 ч в месяц, три цели, вклады на 3 года, страхование, повторный найм, лимит долга и спад с паникой в 2030–2031 годах. Срок от 6 лет. В примере каждый житель получает $500 в месяц по проекту.</small>'}`}</section>`
}
function lifeView(o,i){
 const s=socState,c=o.scope.conditions,rows=o.paths[s.track].rows,r=rows[i],page=s.lifePage||0
 const head=`<div class="spread socSub"><h2>Время и капитал · ${r.year}</h2>${socTrack()}</div>`
 if(c.timeHours==null)return head+'<p>Запустите сервер версии 0.28.</p>'
 if(!i)return head+`<section class="card">Первый годовой отчёт появится в декабре 2027 года. ${socGoto('life',1,'Открыть отчёт')}</section>`
 const tabs=['Капитал семьи','Время взрослых','Срок вкладов',...(o.lifeStudy?['Пять сценариев']:[])]
 const body=page===3&&o.lifeStudy?lifeStudy(o.lifeStudy):page===2?lifeTerm(c,r,rows):page===1?lifeCalendar(c,r):lifeMoney(o,r,rows)
 return head+lifeSetup(c)+`<div class="socMode workMenu">${tabs.map((t,j)=>`<button aria-pressed="${page===j}" onclick="lifeOpen(${j})">${t}</button>`).join('')}</div>`+body+
 (page===3?'':`<div class="repButtons"><button onclick="lifeExport('wealth')">Капитал семьи · CSV</button>
 ${c.timeHours?'<button onclick="lifeExport(\'time\')">Помесячный график · CSV</button>':''}
 <button onclick="lifeExport('totals')">Сводка по годам · CSV</button></div><small>Все четыре ветки с 2027 года. Деньги в долларах, время в часах. Выгружается выбранная семья. Примеры других семей показаны отдельно.</small>`)
}
function lifeTarget(r){
 return socState.lifeUseID?r.inspected:r.profile
}
function lifeBalance(r){
 return socState.lifeUseID?r.inspected:r.profile?.balance
}
function lifeBridge(b){
 const ordered=Object.entries(b.flows).filter(([,n])=>n).sort((a,v)=>Math.abs(v[1])-Math.abs(a[1]))
 const max=Math.abs(ordered[0]?.[1]||1)
 const bar=([k,v])=>`<div class="lifeItem"><span>${lifeLabels[k]}</span><div class="lifeBar" aria-hidden="true"><i class="${v>0?'plus':'minus'}" style="width:${Math.abs(v)*50/max}%"></i></div><b class="${v>0?'lifeUp':'lifeDown'}">${lifeSigned(v)}</b></div>`
 const lines=ordered.slice(0,6).map(bar).join('')
 const extra=ordered.length>6?`<details><summary>Остальные статьи (${ordered.length-6})</summary>${ordered.slice(6).map(bar).join('')}</details>`:''
 const check=b.change-Object.values(b.flows).reduce((a,v)=>a+v,0)
 const status=!b.active?'Семейный бюджет закрыт':!b.opened?'Новая семья':b.closing<0?'Долги выше активов':b.change<0?'Капитал снизился':b.change?'Капитал вырос':'Без изменений'
 return `<section class="card lifeBridge"><div class="spread"><h2>Семья №${b.household}</h2><span class="crisisState ${b.closing<0?'off':''}">${status}</span></div>
 <div class="lifeTotals">${[['На начало года',lifeCurrency(b.opening)],['Изменение',lifeSigned(b.change)],['На конец года',lifeCurrency(b.closing)]].map(([label,v])=>`<div>${label}<b>${v}</b></div>`).join('')}</div>
 <h3>Что изменило капитал</h3>${lines||'<p>За год движения средств не было.</p>'}${extra}
 ${socLine('Расхождение при сверке',lifeCurrency(check))}
 <small>Показаны вклады статей в изменение капитала. Покупка жилья уменьшает деньги, но добавляет актив и может увеличить долг. Переводы между наличными, резервом и вкладом сами по себе капитал не меняют.</small>
 <details><summary>Активы и долги на начало и конец года</summary>
 ${table(['Статья','В начале, $','В конце, $','Изменение, $'],Object.keys(b.end).map(k=>socRow([({mortgage:'Ипотечный долг',arrears:'Просроченные счета'})[k]||lifeLabels[k],socNum(b.start[k]),socNum(b.end[k]),socDiff(b.end[k]-b.start[k])])).join(''))}
 <small>Долги вычтены из стоимости активов и показаны со знаком минус.</small></details></section>`
}
function lifeUseFocus(){
 socState.lifeUseID=false
 lifePick('focus')
}
function lifeMoney(o,r,rows){
 const s=socState,pick=s.lifePick||'focus',family=lifeBalance(r)
 const b=pick==='focus'?family:r[pick]||family
 const id=s.lifeUseID?o.scope.inspect:family?.household||o.scope.follow
 const max=rows[rows.length-1].lastHome
 const picker=(mode,label,v)=>v?`<button aria-pressed="${pick===mode}" onclick="lifePick('${mode}')">${label} · №${v.household}</button>`:''
 const lookup=(i,label)=>fixed?'':`<button class="link" onclick="lifeRun('inspect',${i})">${label} →</button>`
 const list=rows.slice(1).map(t=>[t.year,lifeBalance(t)]).filter(([,a])=>a)
 return `<div class="socStats">${socCard('Капитал вырос',socNum(r.gained),'Семей за год')}
 ${socCard('Капитал снизился',socNum(r.fell),'Семей за год')}
 ${socCard('Долги выше активов',socNum(r.negative),'Перешли в минус · '+socNum(r.newNegative))}
 ${socCard('Изменение у всех',lifeSigned(r.wealthChange),'Включая новые и закрытые бюджеты')}</div>
 <section class="card"><div class="spread"><h3>${s.lifeUseID?'Закреплён бюджет №'+id:'Следуем за составом выбранной семьи'}</h3>
 ${s.lifeUseID?'<button class="link" onclick="lifeUseFocus()">Вернуться к наблюдаемому жителю</button>':''}</div>
 ${fixed?'':`<form class="lifeLookup" onsubmit="event.preventDefault();lifeRun('inspect',Number(this.elements.home.value))">
 <label>Номер семьи <input type="number" aria-label="Номер семейного бюджета" name="home" min="1" max="${max}" required value="${id}"></label>
 <button type="submit">Проследить этот бюджет</button></form>
 <small>Номера от 1 до ${socNum(max)} за весь период. Новые семьи получают номер при создании. В разных ветках состав семьи с одним номером может отличаться.</small>`}
 <div class="repButtons">${picker('focus','Выбранная семья',family)}${picker('riseCase','Наибольший рост',r.riseCase)}${picker('dropCase','Наибольшее снижение',r.dropCase)}</div>
 ${pick!=='focus'&&b?lookup(b.household,'Закрепить бюджет №'+b.household+' за все годы'):''}
 </section>
 ${b?lifeBridge(b):'<section class="card">У выбранной семьи в этом году нет отдельного бюджета. Ниже показаны доступные годы.</section>'}
 ${pick==='focus'&&lifeTarget(r)?.rentAid?`<section class="card"><div class="spread"><h3>Компенсация аренды в составе выплат</h3>${socGoto('execution',s.index,'К расчёту компенсации')}</div>
 ${rentApplication(lifeTarget(r).rentAid)}
 ${socLine('Начислено',socCash(lifeTarget(r).rentAid.claim))}
 ${socLine('Выплачено семье',socCash(lifeTarget(r).rentAid.paid))}
 <small>Эта сумма уже входит в строку «Выплаты штата».</small></section>`:''}
 <section class="card"><h3>История ${s.lifeUseID?'бюджета №'+id:'выбранной семьи'}</h3>
 ${list.length?table(['Год','Семья','В начале, $','В конце, $','Изменение, $'],list.map(([year,a])=>
 socRow([`<button class="link" onclick="socState.lifePick='focus';socYear(${year-2026})">${year}</button>`,a.household,socNum(a.opening),socNum(a.closing),socDiff(a.change)])).join('')):'<p>В выбранной ветке такой бюджет не зарегистрирован.</p>'}
 <small>Рост и снижение за год сравниваются у семей с действующим бюджетом в оба декабря. Переход к отрицательному капиталу означает, что в начале года активы покрывали долги, а в декабре долги превысили активы. Статус банкротства модель не присваивает.</small></section>`
}
function lifeCompare(a,b){
 const keys=[...new Set([...Object.keys(a.flows),...Object.keys(b.flows)])]
 const diff=k=>(a.flows[k]||0)-(b.flows[k]||0)
 const changes=keys.filter(diff).sort((k,j)=>Math.abs(diff(j))-Math.abs(diff(k)))
 return `<details class="lifeCompare"><summary>Из чего сложилась разница в капитале</summary>
 ${socLine('Разница на начало года',lifeSigned(a.opening-b.opening))}
 ${changes.map(k=>socLine(lifeLabels[k],lifeSigned(diff(k)))).join('')}
 ${socLine('Разница на конец года',lifeSigned(a.closing-b.closing))}
 <small>Знак соответствует выбранному направлению сравнения. Разница на начало года учитывает все предыдущие годы.</small></details>`
}
const lifeTimeNames=['Работа','Стройка','Учёба','Уход','Болезнь','Остаток']
function lifeMonth(p,i){
 const a=[p.worked[i]+(p.providerHours||0),p.site,p.study,p.care,p.absent[i]]
 return [...a,p.monthly-a.reduce((s,n)=>s+n,0)]
}
function lifeClock(p,example){
 const months=p.worked.map((_,j)=>lifeMonth(p,j))
 const sums=lifeTimeNames.map((_,j)=>months.reduce((s,row)=>s+row[j],0))
 const total=12*p.monthly
 return `<section class="card lifeClock"><div class="eyebrow">${example?'Пример совмещения':'Выбранный бюджет'} · Семья №${p.household}</div>
 <div class="spread"><h2>Житель №${p.person}</h2><b>${socNum(total)} ч за год</b></div>
 <p>${p.study?`Курс занимает ${p.study} ч в месяц. Прирост навыка после расчёта декабрьской зарплаты · +${p.gain||0}.`:p.refused?'На курс не хватило времени. Плата за обучение не списана.':'В этом году без курса.'}
 ${p.external?'Работает за пределами местных предприятий. ':''}Заработок за год ${socCash(p.wage)}. ${p.providerHours?`Из них ${socCash(p.providerPay)} за работу по уходу, ${p.providerHours} ч в месяц.`:''}</p>
 <div class="walletStrip" aria-hidden="true">${sums.map((v,j)=>`<i class="lifeTime${j}" style="width:${100*v/total}%"></i>`).join('')}</div>
 <div class="walletKey lifeKey">${sums.map((n,j)=>`<div><span><i class="lifeTime${j}"></i>${lifeTimeNames[j]}</span><b>${socNum(n)} ч</b></div>`).join('')}</div>
 <details><summary>Все 12 месяцев</summary>
 ${table(['Месяц',...lifeTimeNames,'Всего'],months.map((a,j)=>socRow([j+1,...a,p.monthly])).join(''))}
 <small>Часы болезни включают оплаченные и неоплаченные пропуски. Рабочие часы приведены без пропусков.</small></details>
 ${example&&!fixed?`<button class="link" onclick="lifeRun('inspect',${p.household})">Проследить бюджет семьи №${p.household} →</button>`:''}</section>`
}
function lifeCalendar(c,r){
 const a=lifeTarget(r)?.calendar
 if(!c.timeHours)return `<section class="card"><h2>Расписание выключено</h2><p>Чтобы увидеть совместное расписание, задайте часы на взрослого в условиях или запустите пример. Курс длится год, а наём и заработок зависят от оставшегося времени.</p></section>`
 const other=r.timeCase&&!a?.people.some(p=>p.person===r.timeCase.person)
 return `<div class="socStats">${socCard('Учились и работали',socNum(r.workStudents),'Всего на курсе · '+socNum(r.timeStudents))}
 ${socCard('Не хватило времени',socNum(r.timeRefused),'Не начали курс')}
 ${socCard('Разделили уход',socNum(r.careShared),'Семей с несколькими помощниками')}
 ${socCard('Не покрыто уходом',socNum(r.timeShort)+' ч','За год по всем семьям')}</div>
 ${other?lifeClock(r.timeCase,true):''}
 ${a?`<section class="card"><h3>Уход за детьми в выбранной семье</h3>
 ${socLine('Потребность за месяц',socNum(a.need)+' ч')}${socLine('Распределено между взрослыми',socNum(a.people.reduce((v,p)=>v+p.care,0))+' ч')}
 ${a.paidCare?.nursery?socLine('Детский сад и няня',socNum(a.paidCare.nursery.hours+a.paidCare.nanny.hours)+' ч'):''}

 ${socLine('Осталось без покрытия',socNum(a.short)+' ч')}<small>Сначала семья оставляет время на уход. Если взрослый поступил на курс, остальные распределяют уход с учётом его занятости. Оставшиеся часы доступны для работы.</small></section>`:''}
 ${a?.people.length?a.people.map(p=>lifeClock(p,false)).join(''):'<section class="card">У выбранной семьи в этом году нет расписания взрослых.</section>'}
 <section class="card"><h3>Годовой бюджет времени всех взрослых</h3><div class="socGrid">
 <div>${socLine('Работа по найму',socNum(r.workHours)+' ч')}${socLine('Стройка',socNum(r.siteHours)+' ч')}${socLine('Пропуски по болезни',socNum(r.awayHours)+' ч')}</div>
 <div>${socLine('Учёба',socNum(r.studyUsed)+' ч')}${socLine('Уход',socNum(r.careUsed)+' ч')}${socLine('Свободное время',socNum(r.freeHours)+' ч')}</div></div>
 ${socLine('Всего',socNum(r.timeBudget)+' ч')}<small>В расчёт входят часы, доступные для этих занятий. Сон и личные дела за пределами бюджета.</small></section>`
}
function lifeTerm(c,r,rows){
 if(!c.accountLimit)return `<section class="card"><h2>Личные вклады отключены</h2><p>Задайте в условиях сумму на взрослого и срок от 1 до 5 лет или откройте пример с работой и учёбой.</p></section>`
 const people=lifeTarget(r)?.accounts||[]
 const timeline=rows.slice(1).flatMap(t=>(lifeTarget(t)?.accounts||[]).filter(a=>a.placed).map(a=>[t.year,a]))
 return `<div class="socStats">${socCard('Из прошлого года','$'+socCompact(r.depositOpening),'До смены состава семей')}
 ${socCard('Новые вклады','$'+socCompact(r.newDeposits),'В январе')}
 ${socCard('Осталось в банках','$'+socCompact(r.locked),socNum(r.lockedSavers)+' вкладчиков')}
 ${socCard('Убыток после страховки','$'+socCompact(r.uninsuredLoss),socNum(r.saversHit)+' чел.')}</div>
 <section class="card"><div class="spread"><h2>Срочные счета ${socState.lifeUseID?'семьи №'+socState.out.scope.inspect:'выбранной семьи'}</h2><button class="link" onclick="walletOpen(1)">Очередь и страхование →</button></div>
 ${people.length?people.map(a=>`<div class="lifeTerm"><div class="spread"><b>Житель №${a.person}</b><span>${a.bank?crisisNames[a.bank-1]:'Нет открытого банка'}</span></div>
 ${a.placed?`<p>${a.carried?'Продолжается вклад':'Открыт вклад'} на ${socCash(a.placed)} с погашением в декабре ${a.due} года.</p>
 <div class="crisisProgress"><i style="width:${100*(1-(a.due-r.year)/c.depositYears)}%"></i></div>
 ${socLine('Получено с учётом процентов и страховки',socCash(a.early+a.principal+a.paid+a.interest))}
 ${socLine('Сохранено на следующий год',socCash(a.locked))}${socLine('Потеря',socCash(a.net))}`:'<p>В этом году у жителя нет вклада.</p>'}</div>`).join(''):'<p>Счетов за этот год нет.</p>'}
 <small>Вклад следует за владельцем при смене семьи. Досрочная заявка закрывает счёт до конца года. Выплаченные проценты доступны отдельно. При смерти владельца или отъезде вклад возвращается до окончательного семейного расчёта.</small></section>
 <section class="card"><h3>Движение вкладов по всему штату</h3>
 ${socLine('В начале года',socCash(r.depositOpening))}${socLine('Выплачено при смерти или выезде',lifeSigned(-r.releasedEarly))}
 ${socLine('Внесено в январе',lifeSigned(r.newDeposits))}${socLine('Возвращено досрочно',lifeSigned(-r.rushPaid))}
 ${socLine('Возвращено в декабре',lifeSigned(-r.matured))}${socLine('Списано банками до возмещения',lifeSigned(-r.depositLoss))}
 ${socLine('В конце года',socCash(r.locked))}${socLine('Расхождение',socCash(r.depositOpening-r.releasedEarly+r.newDeposits-r.rushPaid-r.matured-r.depositLoss-r.locked))}</section>
 <section class="card"><h3>История счетов выбранной семьи за весь период</h3>
 ${timeline.length?table(['Год','Житель','Погашение','Было, $','Новый, $','Вернул банк, $','Страховка, $','Потеря, $','Остаток, $'],timeline.map(([y,a])=>socRow([`<button class="link" onclick="socYear(${y-2026})">${y}</button>`,a.person,a.due,...[a.carried,a.fresh,a.early+a.principal,a.paid,a.net,a.locked].map(n=>socNum(n))])).join('')):'<p>В выбранной семье за этот период не было вкладов.</p>'}</section>`
}
function lifeStudy(d){
 const labels={annual:'Годовой вклад',term:'Вклад на 3 года',joint:'Расписание',short:'Курс по 20 ч',care:'Уход по 60 ч'}
 const a=d.summary,pairs={term:'Срок вклада',time:'Расписание',course:'Часы учёбы',care:'Уход за детьми'}
 return `<section class="card"><div class="eyebrow">Отдельное исследование · 2027–2036</div>
 <h2>Пять сценариев семейного бюджета</h2>
 <p>Пять выборок по ${socNum(d.size)} семей. Проект выплаты $500 на жителя действует без голосования. Во всех сценариях включены три цели, страхование и спад с паникой в 2030–2031 годах.</p>
 ${table(['Сценарий','В банках в конце 2027, $','Потери после страховки, $','Капитал в минусе','С недоплатой'],Object.keys(labels).map(k=>socRow([labels[k],...['heldFirst','uninsuredLoss','negative','stressed'].map(field=>socNum(a[k][field],1))])).join(''))}
 <small>Средние потери за десять лет. Число семей с отрицательным капиталом и недоплатой на конец 2036 года. Во всех вариантах к этому моменту три банка закрыты для новых операций.</small>
 <h3>Как семья делит 180 часов в месяц</h3>
 ${table(['Сценарий','Курсы','Учились и работали','Не хватило времени на курс','Не покрыто часов ухода'],['joint','short','care'].map(k=>socRow([labels[k],...['trainees','workStudents','timeRefused','timeShort'].map(field=>socNum(a[k][field],1))])).join(''))}
 <p>В сценарии с расписанием учёба занимает 40 ч, уход за ребёнком 30 ч в месяц. В следующих двух строках меняется одно условие. Курсы разной длительности дают одинаковую прибавку к навыку. Одного человека можно учесть в нескольких годах.</p>
 <div class="repButtons">${Object.keys(pairs).map(k=>`<button onclick="lifePair('${k}')">${pairs[k]} · план А/Б</button>`).join('')}</div>
 <small>Результаты не зависят от проекта в редакторе. Скачайте план и выберите «Серия прогонов → Повторить из плана JSON».</small></section>`
}
function lifePair(k){
 saveText('PolicyLab-'+k+'-029.json',JSON.stringify(socState.out.lifeStudy.pairs[k],null,2))
}
function lifeExport(mode){
 const rows=[]
 for(const [path,panel] of Object.entries(socState.out.paths)){
  for(const r of panel.rows.slice(1)){
   const t=lifeTarget(r),b=lifeBalance(r),head={path,year:r.year}
   if(mode==='totals'){
    const names=['startWealth','endWealth','wealthChange','wealthError','matchedHomes','gained','fell','unchanged','negative','newNegative',
     'depositOpening','releasedEarly','newDeposits','placed','matured','locked','depositYield','uninsuredLoss','timeBudget','workHours','siteHours','studyUsed','careUsed','timeShort','awayHours','freeHours','timeStudents','workStudents','timeRefused','nurseryUsed','nannyUsed','nurseryPaid','nannyPaid','skillGain','skilled','banksReopened','reopenSpent','returnBase','returnEver']
    rows.push({...head,...Object.fromEntries(names.map(k=>[k,r[k]]))})
   }else if(mode==='time'){
    for(const p of t?.calendar?.people||[])for(let i=0;i<12;i++){
     const [work,site,study,care,away,free]=lifeMonth(p,i)
     const row={...head,household:p.household,person:p.person,month:i+1,budget:p.monthly,work:work-(p.providerHours||0),site,study,care,away,free}
     if(p.providerHours!=null)row.providerHours=p.providerHours
     rows.push(row)
    }
   }else{
    const row={...head,household:b?.household,active:b?.active,opening:b?.opening,change:b?.change,closing:b?.closing}
    if(t?.rentAid)Object.assign(row,{rentContract:t.rentAid.annual,rentGap:t.rentAid.gap,rentClaim:t.rentAid.claim,rentAid:t.rentAid.paid})
    for(const [k,v] of Object.entries(t?.rentAid?.application||{}))row['application_'+k]=v
    for(const field of ['start','end','flows'])for(const [k,v] of Object.entries(b?.[field]||{}))row[field+'_'+k]=v
    rows.push(row)
   }
  }
 }
 const keys=rows.length?[...new Set(rows.flatMap(r=>Object.keys(r)))]:['path','year','household','person','month','budget','work','site','study','care','away','free']
 saveText('PolicyLab-life-'+mode+'.csv',[keys.join(','),...rows.map(r=>keys.map(k=>r[k]??'').join(','))].join('\r\n'))
}
