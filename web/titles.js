// The journal preserves every transfer in event order, even within one year.
const titleKinds={tenant:'Выкуп жильцом',buyout:'Выкуп кооперативом',listed:'Продажа по оценке',
 bid:'Торги',newSale:'Продажа новостройки',build:'Строительство',estateSale:'Продажа из наследства',
 mergerSale:'Продажа при объединении семей',exitSale:'Продажа при выезде',released:'Освобождение жилья',
 inherit:'Наследование',unclaimed:'Нет местного наследника',division:'Раздел имущества',
 merge:'Объединение семей',exit:'Выезд владельца',reunion:'Собственник живёт в квартире',
 affiliate:'Передача дочерней компании',foreclosure:'Взыскание у семьи',seizure:'Взыскание у компании'}
function titleSettings(s,item){
 return `<h3>Торги и залог</h3><div class="socSettings">
 <label>Покупка арендного жилья<select aria-label="Покупка арендного жилья" onchange="socState.conditions.auction=Number(this.value);socChanged()">${options({0:'По оценке · исходные условия',1:'Торги с залогом'},s.conditions.auction)}</select></label>
 ${['investorFund','leverage','opaque'].map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>На торгах компании могут получить кредит под залог покупки. Для покупок без кредита задайте нулевой фонд. Доля нераскрытых связей действует при создании дочерних компаний в обоих режимах. Сверка даёт шанс обнаружить их со следующего года.</small>`
}
function titleOwner(code){
 if(!code)return '—'
 const k=code.slice(1)
 return {outside:'Внешний инвестор',free:'Бесплатное жильё',coop:'Кооператив'}[code]||
    ({C:'Компания №',H:'Семья №',L:'Арендодатель №'}[code[0]]+k)
}
function titleSource(m){
 if(!m.price)return m.after?'Переход с долгом':'Без оплаты'
 if(m.kind==='build')return 'Фонд строительства'
 if(m.kind==='buyout')return 'Фонд выкупа'
 if(m.kind==='foreclosure'||m.kind==='seizure'||m.buyer==='coop')return 'Внешняя оплата'
 if(m.kind==='tenant')return m.borrowed?'Взнос и ипотека':'Средства семьи'
 return m.borrowed?'Средства компании и кредит':m.buyer.startsWith('C')?'Средства компании':'Средства семьи'
}
function titleData(path,i){
 const j=path.titles,owners=j.opening.owner.slice(),firms=path.rows[i].firms
 const units=firms.map(()=>[]),moves=[],flows=firms.map(f=>({initial:f.initial,in:0,out:0}))
 for(const y of j.years.slice(1,i+1)){
   for(const m of y.moves){
    if((owners[m.unit-1]??null)!==m.seller)throw Error('Нарушена история объекта №'+m.unit)
    if(m.seller?.startsWith('C'))flows[Number(m.seller.slice(1))-1].out++
    if(m.buyer.startsWith('C'))flows[Number(m.buyer.slice(1))-1].in++
    owners[m.unit-1]=m.buyer
    moves.push({year:y.year,...m})
   }
 }
 owners.forEach((v,u)=>{if(v.startsWith('C'))units[Number(v.slice(1))-1].push(u+1)})
 const ok=owners.length===path.rows[i].units&&flows.every((a,k)=>a.initial+a.in-a.out===firms[k].units&&units[k].length===firms[k].units)
 return {units,owners,moves,flows,ok}
}
function titleShow(unit){
 const s=socState,max=s.out.paths[s.track].rows[s.index].units
 if(!Number.isInteger(unit)||unit<1||unit>max){toast('Укажите номер от 1 до '+max);return}
 s.titleUnit=unit;socRender();$('#titleUnit')?.scrollIntoView?.({block:'start'})
}
function titlePick(k,v){
 const s=socState
 s[k]=v
 if(k!=='titlePage')s.titlePage=0
 socRender()
}
async function titleToggle(){
 const s=socState
 if(s.loading||fixed)return
 const track=s.track,year=s.index
 s.conditions.auction=1-s.conditions.auction
 await socRun()
 if(s===socState&&s.out?.paths){
  s.tab='titles';s.track=track;s.index=year||s.years;socRender()
  $('#socResults')?.scrollIntoView?.({block:'start'})
 }
}
function titleFirm(path,i,data,k){
 const s=socState,r=path.rows[i],f=r.firms[k],flow=data.flows[k],y=path.titles.years[i]
 const lots=data.units[k]
 const mark=lots.reduce((a,id)=>a+y.price[id-1],0)
 const links=[]
 for(let id=k+1;id;id=r.firms[id-1].parent){
  links.push('№'+id)
  if(links.length>r.firms.length)throw Error('Цикл в реестре')
 }
 const family=f.controller?'Семья №'+f.controller:'Внешний владелец'
 const unitButton=u=>`<button class="link" onclick="titleShow(${u})">№${u}</button>`
 return `<section class="card titleFirm"><div class="spread"><h2>Портфель компании</h2>
 <select aria-label="Выбрать компанию" onchange="titlePick('titleFirm',this.value===''?null:Number(this.value))">
 <option value="">Крупнейшая на выбранный год</option>${r.firms.map((a,j)=>`<option value="${j}" ${s.titleFirm===j?'selected':''}>№${j+1} · ${esc(a.name)} · ${a.units} шт.</option>`).join('')}</select></div>
 <div class="titleFlow"><div><span>${esc(f.name)} · на старте</span><strong>${socNum(flow.initial)}</strong></div>
 <div><span>Получено</span><strong>+${socNum(flow.in)}</strong></div>
 <div><span>Передано</span><strong>−${socNum(flow.out)}</strong></div>
 <div><span>На конец ${r.year}</span><strong>${socNum(f.units)}</strong></div></div>
 <div class="socGrid"><div>${socLine('Оценка объектов',socCash(mark))}${socLine('Деньги на счетах',socCash(f.cash))}${socLine('Остаток кредита',socCash(f.debt))}${socLine('Чистые активы',socCash(f.value))}</div>
 <div>${socLine('Простой',socNum(f.vacant)+' из '+socNum(f.units))}${socLine('Штатная ёмкость',socNum(f.capacity)+' объектов')}${socLine('Доплата за управление',socCash(f.service))}${socLine('Долг за обслуживание филиала',socCash(f.adminDue))}</div></div>
 <p><b>${links.join(' → ')} → ${family}</b> · ${f.disclosed?'Связь раскрыта':'Связь скрыта от регулятора'}</p>
 ${f.parent?`<small>Материнская компания №${f.parent} владеет ${f.share}% капитала и ${f.votes}% голосов. Остальное принадлежит тому же конечному владельцу напрямую.</small>`:''}
 <details><summary>Все объекты компании · ${lots.length}</summary><div class="titleLots">${lots.map(unitButton).join('')||'У компании нет жилья.'}</div></details>
 <div class="repButtons"><button onclick="titleExport('company',${k})">История компании CSV</button>
 ${lots.length?`<button onclick="titleShow(${lots[0]})">Открыть объект №${lots[0]}</button>`:''}</div></section>`
}
function titleUnit(path,i,data,unit){
 const j=path.titles,idx=unit-1,year=2026+i,max=data.owners.length
 const form=`<form class="titleLookup" onsubmit="titleShow(Number(this.elements.unit.value));return false">
 <label>Объект № <input type="number" aria-label="Номер объекта" name="unit" min="1" max="${max}" required value="${unit}"></label>
 <button type="submit">Найти</button></form>`
 if(idx>=max)return `<section class="card" id="titleUnit">${form}<p>В ${year} году такого номера ещё нет. Выберите более поздний год или номер до ${max}.</p></section>`
 const history=data.moves.filter(m=>m.unit===unit)
 let owner=j.opening.owner[idx],prev,rows=''
 for(const y of j.years.slice(0,i+1)){
  if(idx>=y.price.length)continue
  const deals=history.filter(m=>m.year===y.year)
  for(const m of deals)owner=m.buyer
  const start=prev??deals.find(m=>m.kind==='build')?.value
  const gain=start==null?'—':socDiff(y.price[idx]-start)
  rows+=socRow([y.year,titleOwner(owner),deals.map(m=>titleKinds[m.kind]).join(' · ')||(y.year===2026?'На старте':'—'),socNum(y.price[idx]),gain,socNum(y.debt[idx])])
  prev=y.price[idx]
 }
 const eventRows=history.map(m=>socRow([m.year,titleKinds[m.kind],titleOwner(m.seller),titleOwner(m.buyer),
   titleSource(m),...['price','cash','borrowed','before','after','paid','loss','bids','second'].map(k=>socNum(m[k]))])).join('')
 const last=j.years[i]
 return `<section class="card" id="titleUnit"><div class="spread"><h2>Объект №${unit}</h2>${form}</div>
 <div class="socStats">${socCard('Владелец',titleOwner(owner),'Конец '+year)}${socCard('Оценка',socCash(last.price[idx]),'В долларах 2026 года')}
 ${socCard('Долг по объекту',socCash(last.debt[idx]),'На конец года')}${socCard('События',history.length,'С 2027 года')}</div>
 <h3>Как переходило право собственности</h3>
 ${history.length?table(['Год','Событие','От кого','Кому','Источник средств','Цена, $','Свои, $','Кредит, $','Долг до, $','Долг после, $','Погашено, $','Списано, $','Заявки','Вторая цена, $'],eventRows):'<p>Смена владельца не зарегистрирована.</p>'}
 <small>Задолженность до и после сделки показана на момент передачи. Платежи по графику меняют остаток к декабрю. У наследования и передач внутри группы цена равна нулю.</small>
 <h3>Оценка и долг по годам</h3>${table(['Год','Владелец','События','Оценка, $','Переоценка, $','Долг, $'],rows)}
 <div class="repButtons"><button onclick="titleExport('unit',${unit})">История объекта CSV</button></div>
 <small>Переоценка показывает изменение стоимости с прошлого декабря либо с момента постройки. Доход от аренды в неё не входит. После 2026 года номера новостроек сопоставимы только внутри выбранной ветки.</small></section>`
}
function titleView(o,i){
 const s=socState,path=o.paths[s.track],r=path.rows[i],c=o.scope.conditions
 if(!path.titles)return '<p>Пересчитайте эксперимент в текущей версии.</p>'
 const data=titleData(path,i)
 const k=r.firms[s.titleFirm]?s.titleFirm:r.firms.findIndex(f=>f.units===r.biggest)
 const kind=s.titleKind||'all'
 const moves=data.moves.filter(m=>kind==='all'||(kind==='credit'?m.borrowed>0:kind==='secured'?m.borrowed>0&&m.buyer.startsWith('C'):m.kind===kind)).reverse()
 const limit=12,pages=Math.ceil(moves.length/limit),page=Math.max(0,Math.min(pages-1,s.titlePage||0))
 const focus=moves.find(m=>m.borrowed&&m.buyer.startsWith('C'))||moves.find(m=>m.borrowed)||moves[0]
 const unit=s.titleUnit??focus?.unit??data.units[k][0]??1
 const recent=moves.slice(page*limit,(page+1)*limit)
 const labels={all:'Все события',credit:'Все покупки в кредит',secured:'Кредиты компаний',...titleKinds}
 const totals=`<div class="socStats">${socCard('Объектов жилья',socNum(r.units),data.ok?'Портфели сверены':'Ошибка сверки') }${socCard('События с 2027 г.',socNum(data.moves.length),'Все смены и постройки')}
 ${socCard('Купили компании',socNum(r.acquired??0),'За выбранный год')}${socCard('Залоговый долг',socCash(r.investorDebt),'У жилищных компаний')}</div>`
 const ledger=`<section class="card titleLedger"><div class="spread"><h2>Журнал до конца ${r.year} года</h2>
 <select aria-label="Вид события" onchange="titlePick('titleKind',this.value)">${options(labels,kind)}</select></div>
 <p>Показано ${recent.length} из ${socNum(moves.length)}. Нажмите номер объекта, чтобы увидеть всю его историю.</p>
 ${recent.length?table(['Объект','Год','Событие','Продавец или источник','Получатель','Цена, $','Свои, $','Кредит, $'],recent.map(m=>socRow([
 `<button class="link" onclick="titleShow(${m.unit})">№${m.unit} →</button>`,m.year,titleKinds[m.kind],titleOwner(m.seller),titleOwner(m.buyer),socNum(m.price),socNum(m.cash),socNum(m.borrowed)])).join('')):'<p>В этом периоде подходящих событий нет.</p>'}
 <div class="spread"><div class="repButtons">${pages>1?`<button ${page?'':'disabled'} onclick="titlePick('titlePage',${page-1})">Назад</button> ${page+1} / ${pages} <button ${page+1<pages?'':'disabled'} onclick="titlePick('titlePage',${page+1})">Далее</button>`:''}</div>
 <button onclick="titleExport()">Все события CSV</button></div></section>`
 return `<div class="spread socSub"><h2>История жилья · ${r.year}</h2>${socTrack()}</div>
 <section class="card titleMode"><div class="spread"><div><div class="eyebrow">${c.auction?'Торги с залогом':'Исходные условия · по оценке'}</div>
 <p>${c.auction?'Лучшая обеспеченная заявка выигрывает. Кредит покрывает только нехватку своих средств.':'При равной цене из доступных покупателей выбирает жребий. Компании платят своими деньгами.'}</p></div>
 ${fixed?'<small>Для торгов запустите локальное приложение.</small>':`<button class="primary" onclick="titleToggle()">${c.auction?'Пересчитать без торгов':'Запустить торги с залогом'}</button>`}</div></section>
 ${totals}${titleFirm(path,i,data,k)}${titleUnit(path,i,data,unit)}${ledger}
 ${i?titleFinance(r,c):''}${titleResearch(o.propertyStudy)}`
}
function titleFinance(r,c){
 return `<section class="card"><h2>Финансирование и контроль · ${r.year}</h2>
 <div class="socGrid"><div><h3>Сделки за год</h3>${socLine('Выставлено объектов',socNum(r.listed))}${socLine('Заявки покупателей',socNum(r.offers))}
 ${socLine('Конкуренция за объект',socNum(r.contested))}${socLine('Сверх начальной цены',socCash(r.premium))}
 ${socLine('Новостроек продано на торгах',socNum(r.newSold))}${socLine('Строителям от торгов и жильцов',socCash(r.newProceeds+r.builderSales))}
 ${socLine('Изменение оценок всего жилья',socCash(r.housingGain))}</div>
 <div><h3>Залоговые кредиты компаний</h3>${socLine('Выдано',socCash(r.investorIssued))}${socLine('Погашено по графику',socCash(r.investorPrincipal))}
 ${socLine('При продаже или взыскании',socCash(r.saleRecovery+r.seizedRecovery))}${socLine('Получено процентов',socCash(r.investorInterest))}
 ${socLine('Взыскано объектов',socNum(r.investorSeized))}${socLine('Потери основного долга',socCash(r.investorLoss))}
 ${socLine('Остаток фонда кредитования',socCash(r.facility))}</div></div>
 <small>${c.auction?`Кредит до ${c.leverage}% оценки на 20 лет под 5% годовых. После двух недоплат по основному долгу объект продаётся внешнему инвестору за 85% оценки. Ставки и условия заданы в модели.`:'В исходном режиме торги и залоговое кредитование компаний выключены.'} Переоценка учитывается отдельно от зарплат и арендной выручки.</small>
 <h3>Общий контроль</h3>
 <div class="socGrid"><div>${socLine('Лимит',r.capValue==null?'—':r.capValue+(r.consolidated?' на группу':' на компанию'))}${socLine('Самая крупная группа',socNum(r.groupLargest))}
 ${socLine('Скрытые связи',socNum(r.linksHidden))}${socLine('За год обнаружено',socNum(r.linksFound))}</div>
 <div>${socLine('Сверх лимита у отдельных компаний',socNum(r.directExcess))}${socLine('У групп по раскрытым данным',socNum(r.visibleExcess))}
 ${socLine('У групп по фактическим связям',socNum(r.groupExcess))}${socLine('По действующему правилу',socNum(r.excess))}</div></div>
 <small>Суммы превышений рассчитаны по всем компаниям. При общем лимите регулятор объединяет только подтверждённые связи. Если лимита нет, превышение равно нулю.</small></section>`
}
const titleCaseNames={reference:'По оценке',auction:'Торги и кредит',cash:'Торги без кредита компаний',tight:'Без начального резерва ипотеки',low:'Готовность жильцов 25%',split:'Разрешено дробление',visible:'Группы с 2032 · связи раскрыты',opaque:'Группы с 2032 · связи скрыты при регистрации'}
function titleResearch(study){
 if(!study)return ''
 const rows=Object.entries(titleCaseNames).map(([k,name])=>{
   const a=study.property.filter(v=>v.case===k)
   return socRow([name,...a.map(v=>socNum(v.owners,1)),socDiff(a[2].owners-a[0].owners,1),socDiff((a[2].debt-a[0].debt)/1e6,2)])
 })
 return `<section class="card"><div class="eyebrow">Отдельное исследование · 120 траекторий</div><h2>Как срок продажи влияет на выкуп жилья</h2>
 <p>Лимит 80 объектов, закон вводится без голосования. Среднее число семей в собственном жилье к 2036 году по пяти выборкам из 3 000 исходных семей. Последние две колонки сравнивают пять лет с одним годом.</p>
 ${table(['Условия','1 год','3 года','5 лет','Семьи · разница','Ипотека · разница, млн $'],rows.join(''))}
 <small>Кроме первой строки во всех сценариях действуют торги. В двух последних строках до 2032 года можно создавать дочерние компании, затем действует общий лимит на группу. Данные этого примера не зависят от вашего проекта.</small></section>`
}
function titleExport(mode='all',id){
 const s=socState
 const keys=['year','unit','kind','seller','buyer','price','cash','borrowed','before','after','paid','loss','value','bids','second','reserve','forced','owner','debt','revaluation']
 const lines=['path,'+keys.join(',')]
 const paths=mode==='all'?Object.entries(s.out.paths):[[s.track,s.out.paths[s.track]]]
 for(const [key,p] of paths){
  const selected=(code,u)=>mode==='unit'?u===id:code==='C'+(id+1)
  const owners=p.titles.opening.owner.slice()
  let previous
  const push=record=>lines.push([key,...keys.map(k=>record[k]??'')].join(','))
  for(const y of p.titles.years){
   if(mode!=='all'&&y.year>2026+s.index)break
   const builds=new Map()
   for(const m of y.moves){
    owners[m.unit-1]=m.buyer
    if(m.kind==='build')builds.set(m.unit,m.value)
    if(mode==='all'||selected(m.seller,m.unit)||selected(m.buyer,m.unit))push({...m,year:y.year})
   }
   if(mode!=='all')owners.forEach((code,u)=>{
    if(!selected(code,u+1))return
    const prior=previous?.price[u]??builds.get(u+1)
    push({year:y.year,unit:u+1,kind:previous?'closing':'opening',owner:code,
      debt:y.debt[u],value:y.price[u],revaluation:prior==null?null:y.price[u]-prior})
   })
   previous=y
  }
 }
 saveText('PolicyLab-titles-'+mode+'.csv',lines.join('\r\n'),'text/csv')
}
const incomeGroups={accounts:'Бюджет семьи сохранился',tenants:'Платят аренду оба года',stable:'Те же арендаторы и состав семьи',fixedJobs:'Те же люди работают'}
const incomeParts={prior:'Доход в 2026',focal:'Основной работник',other:'Другие поступления',gross:'Доход в 2027',local:'Местная работа, включая уход',external:'Внешние работодатели',site:'Работа на стройке',pension:'Пенсии',
 openPay:'Остальной заработок',openPension:'Пенсионные поступления',openOther:'Прочие поступления',unassigned:'Без получателя или источника',continuedOther:'Сохранившиеся прочие поступления'}
const incomeYearKeys=['income','payroll','outsidePay','pensions','continuedOther']
function incomeYears(o){
 const rows=o.paths[socState.track].rows.slice(1)
 const details=rows.map(r=>{
  const outside=r.outsidePay+r.pensions+r.continuedOther
  const share=r.income?socNum(100*outside/r.income,2)+'%':'—'
  return socRow([r.year,...incomeYearKeys.map(k=>socNum(r[k])),share])
 }).join('')
 return `<section class="card"><div class="spread"><h2>Сколько поступает извне</h2><button onclick="incomeAnnualExport()">Все годы и ветки · CSV</button></div>
 <p>Все семьи штата, включая приехавших. Суммы в долларах за год до налогов. В общий заработок уже входит работа на внешних работодателей.</p>
 <details><summary>Доходы за ${rows.length} ${socYears(rows.length)} · доля внешних источников</summary>
 ${table(['Год','Доход','Заработок','Из него внешний','Пенсии','Прочие','Извне, %'],details)}</details>
 <small>Доля внешних источников включает внешнюю зарплату, пенсии и прочие поступления. Это часть дохода семей. Торговля, кредиты и перемещение капитала учитываются отдельно.</small></section>`
}
function incomeView(o){
 const s=socState,x=o.paths[s.track].rows[1].incomeBridge
 const key=s.incomeGroup||'fixedJobs',a=x[key]
 const weight=o.scope.conditions.incomeLink||0
 const mode=o.scope.conditions.incomeCycle||0
 const before=weight?['focal','openPay','openPension','openOther','unassigned','prior']:['focal','other','prior']
 const after=['local','external','site','pension',...(weight?['continuedOther']:[]),'gross']
 const group=(b,n)=>`<div class="socGrid"><div><h3>Декабрь 2026 · за весь год</h3>
 ${before.map(k=>socLine(incomeParts[k],n?socCash(b[k]/n):'—')).join('')}</div>
 <div><h3>Годовой расчёт · 2027</h3>${after.map(k=>socLine(incomeParts[k],n?socCash(b[k]/n):'—')).join('')}</div></div>`
 const studies=o.propertyStudy?.income
 const selected=b=>b.n?socDiff(b.growth/b.n):'—'
 const breakdown=b=>table(['Группа','Семей','2026, $','2027, $','Разница, $'],Object.entries(incomeGroups).map(([k,label])=>{
   const t=b[k];return socRow([label,socNum(t.n),...['prior','gross'].map(v=>t.n?socNum(t[v]/t.n):'—'),selected(t)])
 }).join(''))
 return `<div class="spread socSub"><h2>Доходы семей · 2026 → 2027</h2>${socTrack()}</div>
 <section class="card"><div class="spread"><h2>Что изменилось в первый год</h2>
 <select aria-label="Группа семей" onchange="titlePick('incomeGroup',this.value)">${options(incomeGroups,key)}</select></div>
 <div class="socStats">${socCard('Семей в группе',socNum(a.n),'Исходные счета')}${socCard('Среднее изменение, $',selected(a),'За год до налогов')}
 ${socCard('Работают в 2026',socNum(a.employedBefore),'Включая оценку занятости')}${socCard('Работают в 2027',socNum(a.employedAfter),'На конец года')}</div>
 ${group(a,a.n)}
 ${typeof workView==='function'?'<button class="link" onclick="workOpen(2)">Сравнить договоры, часы и ставки →</button>':''}
 <p>Вес исходных доходов · <b>${weight}%</b>. ${weight?'Состав поступлений за 2026 год оценён по группам семей из обследования ACS. Суммы без получателя или источника остаются в 2026 году. Местный труд оплачивается по договору, внешний заработок учитывает непрерывность работы.':'В 2026 году прочие поступления объединены на уровне семьи. В 2027 году модель заново рассчитывает заработки взрослых и пенсии.'}</p>
 ${weight?`<p><b>${incomeModes[mode]}</b>. ${mode?'С 2028 года работник, прошедший отбор, может сохранить внешнюю работу. ':''}${mode>=2?'График на полный год учитывает число отработанных недель в обследовании. ':''}${mode>=3?(o.scope.conditions.timeHours?'Для ухода за детьми взрослые сначала используют часы, свободные от прежних смен.':'Расписание отключено. Уход за детьми не влияет на рабочий график.'):''}</p>`:''}
 ${breakdown(x)}
 <small>Группы вложены. Для арендаторов нужен положительный доход в обоих годах. В последней строке проверяется занятость каждого человека на конец обоих лет. Смена дохода может отражать сам переход между моделями.</small>
 <div class="repButtons"><button onclick="incomeExport()">Разложение по веткам CSV</button></div></section>
 <section class="card"><h2>Резкие изменения дохода</h2>
 <p>Доход вырос или упал как минимум вдвое у ${socNum(x.largeChanges)} из ${socNum(x.comparable)} семей с тем же составом и занятостью${x.comparable?' · <b>'+socNum(100*x.largeChanges/x.comparable,2)+'%</b>':''}.</p>
 <small>Здесь учитываются все виды жилья. Нужен положительный доход в 2026 году. Падение до нуля в 2027 году тоже считается. Фильтр группы выше на этот расчёт не влияет.</small></section>
 ${incomeYears(o)}
 <section class="card"><h2>Исходная семья №${o.scope.follow}</h2>
 ${x.focus?group(x.focus,1)+`<p>Состав семьи ${x.focus.stable?'сохранился':'изменился'}. Изменение дохода за год <b>${socDiff(x.focus.growth)} $</b>.</p>`:'<p>Семья больше не ведёт отдельный бюджет в штате.</p>'}
 <small>Для просмотра другой семьи укажите её номер в условиях и запустите расчёт. Поступления от продажи жилья, переоценка, дополнительные пособия и инвестиции не входят в эти суммы.</small></section>
 ${studies?`<section class="card"><div class="eyebrow">Отдельное исследование · без инициативы · вес 0%</div><h2>20 выборок по 10 000 исходных семей</h2>${breakdown(studies)}
 <p>В группе с теми же работающими людьми среднее изменение заработка основного работника составило ${socDiff((studies.fixedJobs.primaryWages-studies.fixedJobs.focal)/studies.fixedJobs.n)} $. Остальная разница связана с переходом от прочих поступлений к заработкам остальных членов семьи и пенсиям.</p>
 <small>Каждая сопоставимая семья имеет одинаковый вес. Результаты этой таблицы фиксированы и не меняются при выборе проекта.</small></section>`:''}`
}
function incomeAnnualExport(){
 const o=socState.out,lines=['path,year,incomeLink,incomeCycle,'+incomeYearKeys.join(',')+',externalTotal,comparable,largeChanges']
 for(const [path,p] of Object.entries(o.paths))for(const r of p.rows.slice(1)){
  lines.push([path,r.year,o.scope.conditions.incomeLink,o.scope.conditions.incomeCycle,...incomeYearKeys.map(k=>r[k]),
   r.outsidePay+r.pensions+r.continuedOther,r.incomeComparable??'',r.incomeJumps??''].join(','))
 }
 saveText('PolicyLab-income-annual.csv',lines.join('\r\n'),'text/csv')
}
function incomeExport(){
 const x=socState.out.paths,keys=Object.keys(x.law.rows[1].incomeBridge.accounts)
 const lines=['path,group,'+keys.join(',')]
 for(const [key,p] of Object.entries(x))for(const g of Object.keys(incomeGroups)){
  const obj=p.rows[1].incomeBridge[g]
  lines.push([key,g,...keys.map(k=>obj[k])].join(','))
 }
 saveText('PolicyLab-income-2027.csv',lines.join('\r\n'),'text/csv')
}
