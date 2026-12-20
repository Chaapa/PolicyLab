// Banks returning to service, childcare and course outcomes.
const careModes=['Места без расчёта персонала · 0.31.1','Персонал без поддержки','Дополнительные места','Скидка 50%','Оплата недостающих часов']
const careFields=['careMode','careWage','careOverhead','careStaff','careStaffHours','carePayroll','careInputs','careSurplus','careBudget','careAuthorized','carePublic','careUnused','careDiscount','careExpansion','careAdded','careHelped','careShortHomes','careNoRequest']
function carePreset(){
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...foundationPreset,incomeLink:100,careMode:4}
 s.open=true;s.dirty=true;s.error=''
 socView()
}
function careSettings(s,item){
 if(typeof foundationView!=='function')return ''
 const mode=s.conditions.careMode||0
 return `<div class="spread"><h3>Оплата ухода за детьми</h3><button type="button" onclick="carePreset()">Общий эксперимент 0.32</button></div>
 <div class="socSettings">
 <label>Поддержка ухода<select aria-label="Поддержка ухода" onchange="socState.conditions['careMode']=Number(this.value);socChanged()">${options(careModes,mode)}</select></label>
 ${['careWage','careOverhead','careBudget'].map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>Кнопка 0.32 включает расписание, найм и адресную помощь. Закон сохраняется. При учёте персонала тарифы ниже задают минимальную цену. Фактическая цена зависит от ставки и стоимости материалов. Штат оплачивает открытие дополнительных мест, половину тарифа или только часы, на которые у семьи нет ни времени, ни средств. Оплата проходит до ежегодных выплат.</small>`
}
function recoverySettings(s,item){
 const fields=['nurseryHours','nurseryRate','nannyHours','nannyRate','reopenYears']
 return `<h3>Сады, курсы и банки</h3><div class="socSettings">
 ${fields.map(k=>item([k,socAssumptions[k]])).join('')}
 <label>Отдача от обучения<select aria-label="Отдача от обучения" onchange="socState.conditions['courseScale']=Number(this.value);socChanged()">${options(['Одинаковая для всех курсов','Зависит от часов учёбы'],s.conditions.courseScale)}</select></label></div>
 <small>Часы сада и нянь указаны за месяц на 100 исходных семей района. Для ухода и курсов включите расписание ниже. Нулевой срок отключает повторное открытие банка. При сроке от 1 до 5 лет выберите процедуру закрытия и размер внешнего фонда в «Кризисе и планах».</small>`
}
const recoveryActive=c=>!!(c.careMode||c.reopenYears||c.nurseryHours||c.nannyHours||c.courseScale)
const recoveryCases={base:'Без открытия',restart:'Открытие через год',nursery:'Добавлен сад',both:'Сад и няня',short:'Курс по 20 ч',scaled:'Навык по часам'}
const recoveryPairs={restart:'Открытие банков',nursery:'Детские сады',nanny:'Няни',hours:'Длительность курса',scale:'Отдача от часов'}
const recoveryFields=['banksClosed','banksReopened','reopenDenied','reopenSpent','bankAid','safetyOpening','safetyLeft','returnYear','returnBase','returnPresent','returnSavers','returnEver','depositors','newDeposits','careBuyers','careWaiting','careNeeded','careUsed','timeShort','nurseryUsed','nannyUsed','nurseryPaid','nannyPaid','careReceipts','trainees','skilled','skillGain','workStudents','studyUsed','workHours']
function recoveryBankYear(rows){
 const first=rows.findIndex(r=>r.banksReopened)
 const failed=rows.findIndex(r=>r.bankFailures)
 return first>0?first:failed>0?failed:rows.length-1
}
function recoveryOpen(k){
 const s=socState
 if(k===2&&s.recoveryPage!==2&&!s.lifeUseID)s.index=recoveryBankYear(s.out.paths[s.track].rows)
 s.recoveryPage=k
 socTab('recovery')
}
async function recoveryRun(mode,id){
 const s=socState
 if(s.loading||fixed)return
 const c=s.conditions,prior=s.beforeRecovery,track=s.track,year=s.index||1,page=s.recoveryPage||0
 let focus=s.lifeUseID?s.out?.scope.inspect:null
 const demo=mode==='example'||mode==='custom'
 if(mode==='restore'){
  if(!prior)return
  Object.assign(s,socCopy(prior.state))
  focus=prior.focus
 }else if(mode==='inspect')focus=id
 else{
  if(!prior)s.beforeRecovery={focus,state:socCopy({conditions:c,text:s.text,editor:s.editor,law:s.law,track,years:s.years,index:year,channels:s.channels,branch:s.branch,follow:s.follow})}
  if(demo){
   if(mode==='example'){s.text='Платить $500 каждому жителю';s.law=null;s.editor='text';focus=null}
   s.years=Math.max(s.years,10)
   Object.assign(c,{depositYears:3,timeHours:180,studyHours:20,careHours:60,accountLimit:2000,
    panic:100,insuredLimit:500,insurancePool:60,planning:2,hiringCycle:2,funding:1,publicLimit:15000,
    shockYear:2030,shockYears:2,shockDepth:65,rollover:66,resolution:1,safetyFund:100,
    careMode:0,nurseryHours:750,nannyHours:300,nurseryRate:6,nannyRate:14,courseScale:1,reopenYears:1})
  }else if(mode==='policy')c.careMode=id
  else if(mode==='nanny')c.nannyHours=c.nannyHours?0:300
  else if(mode==='nursery')c.nurseryHours=c.nurseryHours?0:750
  else if(mode==='study')c.studyHours=c.studyHours===20?40:20
  else if(mode==='scale')c.courseScale=1-c.courseScale
  else if(mode==='restart')c.reopenYears=c.reopenYears?0:1
  else if(mode==='fund')c.safetyFund=c.safetyFund===250?100:250
 }
 await socRun(false,false,false,false,focus)
 if(s!==socState||!s.out?.paths)return
 s.track=mode==='restore'?prior.state.track:mode==='example'?'law':track
 s.index=mode==='restore'?prior.state.index:demo?2:year
 s.recoveryPage=demo||mode==='restore'?0:page
 if(mode==='restore')delete s.beforeRecovery
 socTab('recovery')
}
function recoveryIntro(c,page){
 const saved=socState.beforeRecovery,active=recoveryActive(c)||!!saved
 const button=(mode,title,cls='')=>`<button class="${cls}" onclick="recoveryRun('${mode}')">${title}</button>`
 const controls=page===0&&c.timeHours?
 button('nursery',c.nurseryHours?'Без детского сада':'Включить сад')+button('nanny',c.nannyHours?'Без няни':'Добавить няню'):
 page===1&&c.timeHours?button('study',c.studyHours===20?'Курс по 40 ч':'Курс по 20 ч')+button('scale',c.courseScale?'Равная отдача':'Отдача по часам'):
 page===2&&c.resolution?button('restart',c.reopenYears?'Без повторного открытия':'Открытие через год')+(c.reopenYears?button('fund',c.safetyFund===250?'Фонд по $100':'Фонд по $250'):''):''
 if(fixed)return `<section class="card recIntro"><p>Для собственных расчётов запустите Start-PolicyLab.cmd. В сохранённом отчёте доступны результаты эксперимента и планы А/Б.</p></section>`
 const info=active?`${c.timeHours?'Расписание · '+c.timeHours+' ч в месяц':'Расписание выключено'} · ${c.reopenYears&&c.resolution?'Внешний фонд по '+socCash(c.safetyFund)+' на семью':'Повторное открытие отключено'}`:
 'Сколько времени освободит платный уход за детьми?'
 return `<section class="card recIntro"><div class="eyebrow">${active?'Условия расчёта':'Пример · с 2027 года'}</div><h3>${info}</h3>
 ${active?'':'<p>Семьи распределяют 180 часов в месяц между работой, детьми и учёбой. В 2030 году начинается спад. Банки могут вернуться к работе через год после закрытия.</p>'}
 <div class="repButtons">${active&&controls?controls:button('example','Пример с садом и няней','primary')+button('custom','Применить к моему закону')}
 ${saved?button('restore','Вернуть мои условия'):''}</div>
 ${active&&controls?'<small>Кнопки пересчитывают все годы и четыре ветки.</small>':'<small>Оба варианта задают кризис, три цели, вклады, страхование, платный уход и курсы по 20 ч. Срок от 10 лет. В примере проект предусматривает выплату $500 в месяц каждому жителю.</small>'}
 ${(c.nurseryHours||c.nannyHours||c.courseScale)&&!c.timeHours?'<p>Для расчёта ухода и курсов укажите часы на взрослого в «Условиях».</p>':''}
 ${c.reopenYears&&!c.resolution?'<p>Для повторного открытия выберите процедуру закрытия банков в «Условиях».</p>':''}</section>`
}
function recoveryCurrent(o){
 return socState.recoveryPage??(!recoveryActive(o.scope.conditions)&&o.recoveryStudy?3:0)
}
function recoveryView(o,i){
 const s=socState,c=o.scope.conditions,rows=o.paths[s.track].rows,r=rows[i]
 const page=recoveryCurrent(o)
 const names=['Уход за детьми','Отдача от курсов','Возвращение банков',...(o.recoveryStudy?['Шесть сценариев']:[])]
 const title=`<div class="spread socSub"><h2>Сады, курсы и банки${page===3?'':' · '+r.year}</h2>${page===3?'':socTrack()}</div>`
 if(c.reopenYears==null)return title+'<p>Запустите сервер версии 0.29.</p>'
 const menu=`<div class="socMode workMenu">${names.map((n,j)=>`<button aria-pressed="${j===page}" onclick="recoveryOpen(${j})">${n}</button>`).join('')}</div>`
 const body=page===3&&o.recoveryStudy?recoveryStudy(o.recoveryStudy):!i?`<section class="card">Годовые итоги начинаются в 2027 году. ${socGoto('recovery',1,'Первый отчёт')}</section>`:
 page===2?recoveryBanks(c,rows,i):page===1?recoveryCourses(c,r,rows):recoveryCare(c,r)
 return title+recoveryIntro(c,page)+menu+body+(page===3||!i?'':`<div class="repButtons"><button onclick="recoveryCSV('totals')">Сводка по годам · CSV</button>
 <button onclick="recoveryCSV('banks')">Банки · CSV</button>
 ${c.timeHours?`<button onclick="recoveryCSV('family')">${s.lifeUseID?'Семья №'+o.scope.inspect:'Выбранная семья'} · CSV</button>`:''}
 ${r.providers?`<button onclick="recoveryCSV('districts')">Поставщики · CSV</button>`:''}</div>
 <small>В выгрузке все годы и четыре ветки. Столбцы с окончанием Cents указаны в центах, остальные суммы в долларах. Пример семьи попадёт в выгрузку после закрепления.</small>`)
}
function recoveryReceipt(a,id,example=false){
 const buy=a.paidCare||{},nursery=buy.nursery,nanny=buy.nanny
 const hours=[a.people.reduce((s,p)=>s+p.care,0),nursery?.hours||0,nanny?.hours||0,a.short]
 const labels=['Взрослые семьи','Детский сад','Няня','Не покрыто']
 const fee=(nursery?.fee||0)+(nanny?.fee||0)
 return `<section class="card recReceipt"><div class="eyebrow">${example?'Пример из расчёта':'Выбранный бюджет'} · Семья №${id}</div>
 <div class="spread"><h2>${socNum(a.need)} ч ухода в месяц</h2><strong>${socCash(fee)} за год</strong></div>
 ${a.need?`<div class="walletStrip" aria-hidden="true">${hours.map((h,j)=>`<i class="walletPart${j}" style="width:${100*h/a.need}%"></i>`).join('')}</div>
 <div class="walletKey">${labels.map((n,j)=>`<div><span><i class="walletPart${j}"></i>${n}</span><b>${socNum(hours[j])} ч</b></div>`).join('')}</div>`:'<p>Уход за детьми в этом году не требуется.</p>'}
 ${nursery&&a.need?table(['Услуга','Запрошено, ч/мес.','Получено, ч/мес.','Семья за год, $','Скидка за год, $'],[nursery,nanny].map((x,j)=>socRow([labels[j+1],x.requested,x.hours,socNum(x.fee),socNum(x.subsidy||0)])).join('')):''}
 ${a.people.map(p=>socLine('Житель №'+p.person,'Уход '+p.care+' ч · Учёба '+p.study+' ч в месяц')).join('')}
 ${example&&!fixed?`<button class="link" onclick="recoveryRun('inspect',${id})">Закрепить семью №${id} →</button>`:
 `<div class="repButtons"><button onclick="lifeOpen(1)">Расписание взрослых</button><button onclick="socState.lifePick='focus';lifeOpen(0)">Расходы и капитал</button>
 ${socState.lifeUseID?'<button class="link" onclick="socState.lifeUseID=false;socRender()">Снять закрепление</button>':''}</div>`}</section>`
}
function recoveryCoverage(r){
 const hours=[r.careUsed,r.nurseryUsed,r.nannyUsed,r.timeShort]
 const labels=['Взрослые в семье','Детский сад','Няня','Не покрыто']
 const share=h=>r.careNeeded?100*h/r.careNeeded:0
 return `<section class="card"><div class="spread"><h2>Кто обеспечил уход в ${r.year} году</h2>
 <button onclick="recoveryCSV('coverage')">Все годы и ветки · CSV</button></div>
 ${r.careNeeded?`<p>Всем семьям штата требовалось <b>${socNum(r.careNeeded)} ч</b> ухода за год.</p>
 <div class="walletStrip" aria-hidden="true">${hours.map((h,j)=>`<i class="walletPart${j}" style="width:${share(h)}%"></i>`).join('')}</div>
 <div class="walletKey">${labels.map((n,j)=>`<div><span><i class="walletPart${j}"></i>${n}</span><b>${socNum(hours[j])} ч · ${socNum(share(hours[j]),1)}%</b></div>`).join('')}</div>
 <p>После распределения часов без полного ухода остались <b>${socNum(r.careShortHomes)} семей</b>. Из них без заявки с доступной оплатой — ${socNum(r.careNoRequest)}.</p>
 <small>Очередь учитывает заявки, которые семья могла оплатить с учётом поддержки. Взрослые могут закрыть часть очереди своими часами.</small>`:'<p>В этом году потребность в уходе равна нулю.</p>'}
 </section>`
}
async function compareCare(){
 if(fixed||repState.busy||repWorking()||socState.loading||socState.dirty)return
 repPin('assumptions')
 repState.pinned.conditions.careMode=1
 await repEnter('many')
}
function careAccounts(r){
 if(!r.careMode)return ''
 const bar=r.careBudget?100*r.carePublic/r.careBudget:0
 const family=r.nurseryPaid+r.nannyPaid
 return `<section class="card recProviders">
 <div class="spread"><h2>Кто оплатил уход</h2><strong>${careModes[r.careMode]}</strong></div>
 <div class="socGrid">
 <div><h3>Бюджет штата</h3>
 ${socLine('Годовой лимит',socCash(r.careBudget))}
 ${socLine('Доступно с учётом долга',socCash(r.careAuthorized))}
 ${socLine('Израсходовано',socCash(r.carePublic))}
 <div class="crisisProgress"><i style="width:${bar}%"></i></div>
 ${socLine('Не использовано из доступного',socCash(r.careUnused))}
 ${socLine('Открытие мест',socCash(r.careExpansion))}
 ${socLine('Дополнительные часы',socNum(r.careAdded))}
 ${socLine('Скидки для '+socNum(r.careHelped)+' семей',socCash(r.careDiscount))}
 </div>
 <div><h3>Сады и няни</h3>
 ${socLine('От семей',socCash(family))}
 ${socLine('От штата',socCash(r.carePublic))}
 ${socLine('Получено всего',socCash(r.careReceipts))}
 ${socLine('Зарплаты',socCash(r.carePayroll))}
 ${socLine('Помещения и материалы',socCash(r.careInputs))}
 ${socLine('Остаток поставщиков',socCash(r.careSurplus))}
 ${socLine('Расхождение',socCash(r.careReceipts-r.carePayroll-r.careInputs-r.careSurplus))}
 </div></div>
 <p><b>${socNum(r.careStaff)} работников</b> отработали ${socNum(r.careStaffHours)} ч за год по ${socCash(r.careWage)} в час. Их заработок вошёл в доходы семей. Эти часы заняты в личных расписаниях.</p>
 <small>В расчёте один работник сада обслуживает группу из пяти детей, няня — одного ребёнка. Общий персонал района сначала занимает смены в более дешёвой услуге. Тариф покрывает зарплату и ${socCash(r.careOverhead)} расходов за час на ребёнка. Временное место требует ещё столько же.</small>
 ${fixed?'':`<div class="repButtons">${careModes.slice(1).map((label,i)=>`<button ${i+1===r.careMode?'disabled':''} onclick="recoveryRun('policy',${i+1})">${label}</button>`).join('')}</div><small>Кнопка меняет только поддержку ухода и пересчитывает все годы и ветки.</small>`}
 ${!fixed&&typeof repEnter==='function'&&r.careMode>1?`<div class="repButtons"><button onclick="compareCare()" ${repWorking()||repState.busy?'disabled':''}>Сравнить с режимом без поддержки</button></div><small>В серии прогонов вариант А получит тот же персонал без субсидий. Вариант Б сохранит текущую программу. Выберите число повторов и нажмите «Сравнить А и Б».</small>`:''}
 </section>`
}
function recoveryCare(c,r){
 const t=lifeTarget(r),a=t?.calendar,example=r.careCase
 if(!c.timeHours)return '<section class="card"><h3>Расписание выключено</h3><p>Для распределения ухода укажите часы на взрослого в «Условиях» или запустите пример.</p></section>'
 const bought=r.nurseryUsed+r.nannyUsed
 const cards=`<div class="socStats">${socCard('Получили уход',socNum(r.careBuyers),'Семей за год')}
 ${socCard('Купили часов',socNum(bought),'Сад и няня за год')}
 ${socCard('Не хватило мест',socNum(r.careWaiting),'Семей с неполной заявкой')}
 ${socCard('Не покрыто уходом',socNum(r.timeShort)+' ч','После распределения часов')}</div>${recoveryCoverage(r)}${careAccounts(r)}`
 const show=example&&example.household!==t?.household&&!socState.lifeUseID
 const receipt=show?recoveryReceipt(example,example.household,true):''
 const selected=a?recoveryReceipt(a,t.household):'<section class="card">У выбранной семьи в этом году нет расписания. Выберите другой год или бюджет.</section>'
 if(!r.providers)return cards+`<section class="card"><h3>Уход силами семьи</h3><p>Для покупки услуг укажите часы сада или няни в расчёте на 100 исходных семей района.</p></section>`+selected
 const supplier=(k,label)=>{
  const b=r.providers[k],sum=x=>x.reduce((s,n)=>s+n,0),used=sum(b.used),limit=sum(b.capacity)
  return `<div><h3>${label} · ${socCash(b.rate)} в час</h3>
   <div class="spread"><span>${socNum(used)} из ${socNum(limit)} ч в месяц</span><strong>${limit?socNum(100*used/limit,1)+'%':'Нет мест'}</strong></div>
   <div class="crisisProgress"><i style="width:${limit?100*used/limit:0}%"></i></div>
   ${socLine('Заявки за месяц',socNum(sum(b.demand))+' ч')}${socLine('Выручка за год',socCash(sum(b.receipts)))}</div>`
 }
 return cards+receipt+(show?`<details class="card recDetails"><summary>Выбранная семья${t?' №'+t.household:''}</summary>${selected}</details>`:selected)+
 `<section class="card recProviders"><div class="spread"><h2>Загрузка по всему штату</h2><b>${socCash(r.careReceipts)} за год</b></div>
 <div class="socGrid">${supplier('nursery','Сад')+supplier('nanny','Няня')}</div>
 <details class="recDetails"><summary>Свободные часы по районам</summary>
 ${table(['Район','Сад, ч/мес.','Няни, ч/мес.','Получено за год, $'],r.providers.nursery.used.map((_,j)=>{
 const a=r.providers.nursery,b=r.providers.nanny
 return socRow([j+1,socNum(a.capacity[j]-a.used[j]),socNum(b.capacity[j]-b.used[j]),socNum(a.receipts[j]+b.receipts[j])])
 }).join(''))}</details>
 <p>Сады принимают детей от 2 до 5 лет включительно. Няни доступны до 18 лет. Один оплаченный час покрывает час ухода за одним ребёнком. Более дешёвую услугу семья пробует первой.</p>
 <small>Приоритет у семей, которым не хватит своих часов даже без работы и учёбы, затем у семей с одним взрослым. Неполная заявка означает, что семье достались не все запрошенные часы. Остальное могут покрыть сами взрослые. ${r.careMode?'Если работников не хватает, часть мест остаётся недоступной.':'Поставщики услуг учитываются отдельно от местного рынка труда.'}</small>
 ${socLine('Потребность за год',socNum(r.careNeeded)+' ч')}${socLine('Уход силами семьи',socNum(r.careUsed)+' ч')}
 ${socLine('Расхождение часов',socNum(r.careNeeded-r.careUsed-bought-r.timeShort))}${socLine('Расхождение оплаты и выручки',socCash(r.nurseryPaid+r.nannyPaid+(r.carePublic||0)-r.careReceipts))}</section>`
}
function recoveryCourses(c,r,rows){
 const t=lifeTarget(r),learners=t?.calendar?.people.filter(p=>p.study)||[]
 const avg=x=>x.trainees?socNum(x.skillGain/x.trainees,2):'—'
 const example=r.timeCase
 return `<div class="socStats">${socCard('Прошли курс',socNum(r.trainees),'Человек за год')}
 ${socCard('Повысили навык',socNum(r.skilled),'До 100 баллов')}
 ${socCard('Баллов на курс',avg(r),'Средняя прибавка')}
 ${socCard('Учились и работали',c.timeHours?socNum(r.workStudents):'—',c.timeHours?'За год':'Расписание выключено')}</div>
 <section class="card"><h2>${c.timeHours?'Занятия по '+c.studyHours+' ч в месяц':'Курсы без расписания'}</h2>
 <p>${r.courseScale?`При 40 часах в месяц курс даёт от 2 до 6 баллов до ограничения по навыку. Множитель для ${c.studyHours} ч равен ${socNum(Math.min(c.studyHours,80)/40,3)}. Дробные баллы округляются случайно, с сохранением среднего. После 80 ч отдача не растёт.`:
 'Длительность занятий не меняет прибавку от курса. Базовая прибавка составляет от 2 до 6 баллов, пока навык не достиг 100.'}</p>
 <small>Плата за курс составляет $1 200. ${c.timeHours?'Обучение занимает 12 месяцев. Навык обновляется после декабрьской зарплаты.':'Без расписания квалификация меняется до найма.'} Каждый балл увеличивает потенциальный годовой заработок на $410. Фактический заработок зависит от работы и часов.</small>
 ${socLine('Внесено за обучение',socCash(r.tuition))}${socLine('Итого получено баллов',socNum(r.skillGain))}
 ${learners.length?learners.map(p=>socLine('Житель №'+p.person+' · семья №'+p.household,'+'+p.gain+' · потенциал +'+socCash(410*p.gain))).join(''):c.timeHours?'<p>В выбранной семье за этот год нет учащихся.</p>':''}</section>
 ${example&&!learners.some(p=>p.person===example.person)?lifeClock(example,true):''}
 <section class="card"><h3>Обучение по годам</h3>${table(['Год','Прошли курс','Совмещали','Баллы','На курс'],rows.slice(1).map((x,j)=>socRow([`<button class="link" onclick="socYear(${j+1})">${x.year}</button>`,socNum(x.trainees),c.timeHours?socNum(x.workStudents):'—',socNum(x.skillGain),avg(x)])).join(''))}</section>`
}
function recoveryState(b){
 if(b.reopened)return ['back','Открыт повторно']
 if(b.closed)return b.reopenReady?['off','Не хватило фонда']:b.failed?['off','Закрыт в декабре']:['off','Закрыт ранее']
 if(b.injection)return ['back','Спасён сразу']
 return b.capital>0?['on','Работает']:['off','Нет капитала']
}
function recoveryBanks(c,rows,i){
 const r=rows[i],pct=r.returnBase?100*r.returnEver/r.returnBase:0
 const cell=(x,j)=>{
  const labels=x.lenders.map((b,k)=>crisisNames[k]+' · '+recoveryState(b)[1])
  const text=x.year+' · '+labels.join(', ')
  return `<button aria-pressed="${j+1===i}" aria-label="${text}" title="${text}" onclick="socYear(${j+1})"><b>${x.year}</b>
  ${x.lenders.map(b=>`<span class="${recoveryState(b)[0]}">${({on:'●',off:'×',back:'↗'})[recoveryState(b)[0]]}</span>`).join('')}</button>`
 }
 return `<div class="socStats">${socCard('Закрыты в декабре',r.banksClosed+' из 3','Потеряли капитал · '+r.bankFailures)}
 ${socCard('Открылись снова',r.banksReopened,'Ждут денег · '+r.reopenDenied)}
 ${socCard('На открытие за год',socMoneyCents(Math.round(r.reopenSpent*100)),'Из внешнего фонда')}
 ${socCard('Вернулись к вкладам',r.returnBase?socNum(pct,1)+'%':'—',r.returnBase?socNum(r.returnEver)+' из '+socNum(r.returnBase):'Нет группы для сравнения')}</div>
 <section class="card recHistory"><div class="spread"><h2>Состояние банков в декабре</h2>${socGoto('crisis',i,'Кризис и долг')}</div>
 <div class="recGrid"><div><b>Год</b>${crisisNames.map(k=>`<span>${k}</span>`).join('')}</div>
 <div class="recBankYears">${rows.slice(1).map(cell).join('')}</div></div>
 <small>● Работает　× Закрыт или нет капитала　↗ Получил помощь или открылся снова. Выберите год, чтобы проверить расчёты.</small>
 ${table(['Банк','Статус','Полных лет простоя','Цель, $','Взнос, $','Капитал в декабре, $'],r.lenders.map((b,k)=>socRow([crisisNames[k],recoveryState(b)[1],b.idleYears,socNum(b.targetCapital/100,2),socNum(b.injection/100,2),socNum(b.capital/100,2)])).join(''))}
 <div class="socGrid"><div>${socLine('Фонд в январе',socMoneyCents(r.safetyOpening))}${socLine('Срочная помощь',socMoneyCents(Math.round(r.bankAid*100)-Math.round(r.reopenSpent*100)))}</div>
 <div>${socLine('Повторное открытие',socMoneyCents(Math.round(r.reopenSpent*100)))}${socLine('Остаток фонда',socMoneyCents(r.safetyLeft))}</div></div>
 <p>${c.reopenYears&&c.resolution?`Минимальный простой в полных годах · ${c.reopenYears}. Фонд восстанавливает капитал до исходной величины. ${c.resolution===2?'Сначала идёт срочная помощь. ':''}Приоритет у банков с меньшей потребностью в деньгах. Фонд не пополняется. Новые вклады и кредиты доступны с января после открытия.`:
 'Повторное открытие выключено. Чтобы разрешить его, выберите процедуру закрытия банка и срок от 1 до 5 полных лет.'}</p></section>
 <section class="card"><div class="spread"><h2>Кто снова открыл вклад</h2>${c.accountLimit?`<button class="link" onclick="lifeOpen(2)">Сроки вкладов →</button>`:''}</div>
 ${!c.accountLimit?'<p>Личные вклады выключены.</p>':r.returnYear?
 `<p>В ${r.returnYear} году все три банка впервые завершили год закрытыми. Смотрим на семьи со вкладом в январе того года. Состав семьи со временем может измениться.</p>
 ${socLine('Исходная группа',socNum(r.returnBase))}${socLine('Бюджет действует до сих пор',socNum(r.returnPresent))}
 ${socLine('Есть вклад в январе выбранного года после закрытия',socNum(r.returnSavers))}${socLine('Вернулись хотя бы раз',socNum(r.returnEver))}
 <div class="crisisProgress"><i style="width:${pct}%"></i></div><small>Доля считается от всех семей исходной группы. Потери по прежним вкладам повторное открытие не возмещает.</small>`:
 '<p>К этому году ещё не было декабря, когда все три банка закрыты. Группа для расчёта возврата пока не сформирована.</p>'}
 </section>`
}
function recoveryStudy(d){
 const a=d.summary,keys=Object.keys(recoveryCases)
 const cell=(k,keys,digits=1)=>keys.map(x=>socNum(a[k][x],digits))
 const earned=(k,x)=>socNum(a[k][x]/a[k].tracked,1)
 const change=(x,y,k)=>(a[x][k]-a[y][k])/a[x].tracked
 return `<section class="card recStudy"><div class="eyebrow">Отдельное исследование · 2027–2036 · Без голосования</div>
 <h2>Шесть сценариев на одних и тех же выборках</h2>
 <p>Пять выборок по ${socNum(d.size)} семей. Проект предусматривает выплату $500 на жителя в месяц. В 2030–2031 годах спрос падает, продлить можно до 66% долга штата. Каждая следующая строка меняет одно условие.</p>
 <div class="socStats">${socCard('Вернулись к вкладам',socNum(a.restart.returnedPct,1)+'%','После полного закрытия')}
 ${socCard('Сад · часы работы',socDiff(change('nursery','restart','panelHours'),1),'На взрослого за 10 лет')}
 ${socCard('Няня · часы ухода',socDiff(change('both','nursery','panelCare'),1),'На взрослого за 10 лет')}
 ${socCard('Баллы за 20 ч/мес.',socNum(a.scaled.pointsPerCourse,2),'При отдаче по часам')}</div>
 ${table(['Сценарий','Закрыто банков','Вернулись, %','Уход, млн $','Не покрыто, ч','Баллов на курс','С недоплатой'],keys.map(k=>socRow([recoveryCases[k],...cell(k,['banksClosed','returnedPct']),socNum((a[k].nurseryPaid+a[k].nannyPaid)/1e6,2),socNum(a[k].timeShort,1),socNum(a[k].pointsPerCourse,2),socNum(a[k].stressed,1)])).join(''))}
 <small>Банки и семьи с недоплатой на конец 2036 года. Оплата и нехватка ухода суммарно за десять лет. Средние по пяти выборкам. Доля вернувшихся объединяет семьи со вкладом в год первого полного закрытия в каждой выборке, где оно произошло.</small>
 <p>Во второй строке внешний фонд по $100 на исходную семью восстановил в среднем ${socNum(a.restart.banksReopened,1)} банка. В группе с полным закрытием вклад снова открыли ${socNum(Math.round(a.restart.returnEver*d.seeds.length))} из ${socNum(Math.round(a.restart.returnBase*d.seeds.length))} семей.</p></section>
 <section class="card"><h3>Как изменилось положение ${socNum(d.panel)} взрослых</h3>
 <p>Это одни и те же жители, которым в 2026 году было от 18 до 64 лет, которые жили с детьми и остались в модели во всех шести вариантах. На каждого показана сумма за десять лет.</p>
 ${table(['Сценарий','Уход, ч','Работа, ч','Начислено, $','Прирост навыка'],keys.map(k=>socRow([recoveryCases[k],...['panelCare','panelHours','panelWages','panelSkill'].map(x=>earned(k,x))])).join(''))}
 <p>Сад стоит $6 в час, няня $14. Изначально учёба занимает 40 ч в месяц. В пятой строке курс короче при той же отдаче, в последней прибавка к навыку зависит от часов. Зарплата приведена до налогов и оплаты ухода.</p>
 <div class="repButtons">${Object.entries(recoveryPairs).map(([k,n])=>`<button onclick="recoveryPair('${k}')">${n} · план А/Б</button>`).join('')}</div>
 <small>Для повторения скачайте план и выберите «Серия прогонов → Повторить из плана JSON». Результаты этой вкладки не зависят от редактора.</small></section>`
}
function recoveryPair(k){
 saveText('PolicyLab-'+k+'-029.json',JSON.stringify(socState.out.recoveryStudy.pairs[k],null,2))
}
function recoveryCSV(mode){
 const rows=[]
 for(const [path,panel] of Object.entries(socState.out.paths)){
  for(const r of panel.rows.slice(1)){
   const head={path,year:r.year}
   if(mode==='coverage'){
    rows.push({...head,careNeeded:r.careNeeded??0,unpaidHours:r.careUsed,nurseryHours:r.nurseryUsed,
     nannyHours:r.nannyUsed,unmetHours:r.timeShort,waitingFamilies:r.careWaiting,buyers:r.careBuyers,
     paid:r.nurseryPaid+r.nannyPaid,receipts:r.careReceipts,workHours:r.workHours,...Object.fromEntries(careFields.map(k=>[k,r[k]??0]))})
   }else if(mode==='banks'){
    r.lenders.forEach((b,j)=>rows.push({...head,bank:j+1,closed:+b.closed,failed:+b.failed,idleYears:b.idleYears,
     ready:+b.reopenReady,reopened:+b.reopened,targetCents:b.targetCapital,injectionCents:b.injection,capitalCents:b.capital,
     newDepositsCents:b.saverNew||0,loansIssuedCents:b.advances}))
   }else if(mode==='districts'){
    for(const [provider,b] of Object.entries(r.providers||{})){
     b.capacity.forEach((capacity,j)=>rows.push({...head,district:j+1,provider,capacity,requested:b.demand[j],hoursPerMonth:b.used[j],hourlyRate:b.rate,receipts:b.receipts[j],
      staffHoursPerMonth:b.shifts?.[j]??0,addedPerMonth:b.added?.[j]??0,payroll:b.payroll?.[j]??0,inputs:b.inputs?.[j]??0,
      familyPaid:b.paid?.[j]??b.receipts[j],discount:b.discount?.[j]??0,expansion:(b.added?.[j]||0)*12*(r.careOverhead||0)}))
    }
   }else if(mode==='family'){
    const f=lifeTarget(r),a=f?.calendar
    if(!a)continue
    const b=a.paidCare||{}
    rows.push({...head,household:f.household,monthlyNeed:a.need,monthlyHome:a.people.reduce((s,p)=>s+p.care,0),monthlyShort:a.short,
     monthlyNursery:b.nursery?.hours||0,monthlyNanny:b.nanny?.hours||0,nurseryPaid:b.nursery?.fee||0,nannyPaid:b.nanny?.fee||0,
     nurseryDiscount:b.nursery?.subsidy||0,nannyDiscount:b.nanny?.subsidy||0,
     students:a.people.filter(p=>p.study).length,skillGain:a.people.reduce((s,p)=>s+p.gain,0)})
   }else{
    const row={...head}
    for(const k of [...recoveryFields,...careFields])row[k==='safetyOpening'||k==='safetyLeft'?k+'Cents':k]=r[k]
    rows.push(row)
   }
  }
 }
 const keys=Object.keys(rows[0]||{path:null,year:null,household:null})
 saveText('PolicyLab-032-'+mode+'.csv',[keys.join(','),...rows.map(row=>keys.map(k=>row[k]??'').join(','))].join('\r\n'))
}
