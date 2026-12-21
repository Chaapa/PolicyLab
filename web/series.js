// Independent of the single-run editor. Each saved result owns its immutable design.
const repGroups={tenants:'Арендаторы',ownerFamilies:'Собственники',lowIncome:'Доход до $35 тыс.',businessFamilies:'Владельцы бизнеса',childFamilies:'Семьи с детьми в 2026 году'}
const repMetrics={...courtMetrics,...outlookMetrics,trainees:'Оплатили обучение',...(typeof foundationView==='function'?foundationMetrics:{}),...Object.fromEntries(Object.entries(repGroups).map(([k,v])=>[k,v+' · капитал, $'])),
 budget:'Баланс казны, $',owners:'Семьи в собственном жилье',stressed:'Семьи с недоплатой',population:'Население',
 income:'Доход семей до налогов, $',payroll:'Заработок всех работников, $',outsidePay:'У внешних работодателей, $',
 pensions:'Пенсии, $',continuedOther:'Прочие поступления из 2026 года, $',
 employees:'Занятые',domesticJobs:'Рабочие места в компаниях',plantsOpen:'Предприятия',corporate:'Жильё у компаний',
 debt:'Ипотечный долг, $',publicDebt:'Долг бюджета, $',rentMean:'Средняя аренда, $',aid:'Выплаты, $',tax:'Подоходный налог, $',
 rentClaim:'Компенсация аренды начислена, $',rentAid:'Компенсация аренды выплачена, $',rentDenied:'Сокращение компенсации бюджетом, $',
 rentEligible:'Семьи с начислением за аренду',rentFunded:'Получили компенсацию аренды',rentCovered:'Покрыто всё превышение, семей',
 rentQualified:'Подходят по условиям аренды',rentPotential:'По формуле до подачи заявления, $',rentApplicants:'Поступило заявлений',
 rentUnfiled:'Подходят, но не подали',rentReviewed:'Рассмотрено заявлений',rentRefused:'Отказов по заявлениям',
 rentWaiting:'Очередь на конец года',rentDeparted:'Закрыто при выбытии семей',rentCancelled:'Закрыто при отмене приёма',
 rentLate:'Решений по заявкам прошлых лет',rentIncomeChanged:'До решения изменился доход',rentUnitChanged:'До решения сменили жильё',
 rentIncomplete:'Отказов из-за неполных документов',
 divorces:'Разводы',supportPaid:'Алименты, $',careCost:'Опека, $',crimes:'Нарушения',defaults:'Взыскания жилья',built:'Построено за год',
 investorDebt:'Долг жилищных компаний, $',investorIssued:'Кредиты под залог, $',investorLoss:'Потери фонда компаний, $',
 investorSeized:'Взыскано у компаний',newSold:'Продано новостроек',housingGain:'Переоценка жилья, $',
 biggest:'Максимум у компании',groupLargest:'Максимум у группы',visibleExcess:'Превышение по данным реестра',
 groupExcess:'Фактическое превышение по группам',linksFound:'Обнаружено связей',servicing:'Расширение управления, $',
 retainedJobs:'Сохранили работодателя в январе',joblessMonths:'Месяцы без местной работы',displaced:'Увольнения при закрытии',
 rehired:'Повторные наймы',domesticPay:'Оплата в местных компаниях, $',productionCredit:'Выдано фирмам, $',
 bankLoss:'Потери по ипотеке, $',aidDenied:'Сокращение выплат, $',localDebt:'Штат должен местным банкам, $',
 emergencyDebt:'Внеплановый долг, $',governmentInterest:'Проценты штата, $',mortgageRetained:'Проценты в резерв ипотеки, $',
 stateDefault:'Списание долга штата, $',localWriteoff:'Потери местных банков по займам штату, $',
 bankFailures:'Случаи потери капитала',banksClosed:'Банков без новых операций',recapitalized:'Спасено банков сразу',
 banksReopened:'Повторно открыто банков',reopenDenied:'Ожидают финансирования',reopenSpent:'Повторное открытие, $',
 returnBase:'Семей со вкладом в год закрытия всех банков',returnPresent:'Из них ведут бюджет',returnSavers:'Снова со вкладом в этом году',returnEver:'Вернулись к вкладам хотя бы раз',
 nurseryUsed:'Детские сады, ч',nannyUsed:'Няни, ч',nurseryPaid:'Оплата детских садов, $',nannyPaid:'Оплата нянь, $',
 careBuyers:'Получили услуги ухода, семей',careWaiting:'Не хватило мест, семей',skillGain:'Прибавка к навыкам, баллы',skilled:'Повысили навык на курсе',
 careStaff:'Работники по уходу',careStaffHours:'Оплаченные смены ухода, ч',carePayroll:'Зарплаты работников по уходу, $',
 careInputs:'Помещения и материалы, $',careSurplus:'Остаток поставщиков, $',careBudget:'Лимит на уход, $',
 careAuthorized:'Доступно на уход, $',carePublic:'Расходы штата на уход, $',careUnused:'Неиспользованные средства на уход, $',
 careDiscount:'Скидки семьям, $',careExpansion:'Расширение услуг, $',careAdded:'Дополнительные часы ухода',
 careHelped:'Семьи со скидкой',careShortHomes:'Семьи с нехваткой ухода',careNoRequest:'Из них без заявки',
 bankAid:'Вложения внешнего фонда, $',plansMet:'Семей с целевым резервом',plansMissed:'Семей с пропущенным сроком',
 planExtra:'Дополнительные взносы семей, $',planChoices:'План изменил выбор, человек',investment:'Сбережения семей, $',
 depositors:'Вкладчики',placed:'На счетах в январе, $',rushClaims:'Запрошено досрочно, $',rushPaid:'Выдано досрочно, $',
 rushQueued:'Отложено до декабря, $',depositLoss:'Потери до страховки, $',claimedCover:'Требования к фонду, $',
 coverPaid:'Возмещено вкладчикам, $',uninsuredLoss:'Непокрытый убыток, $',saversHit:'Вкладчики с потерями',
 depositYield:'Проценты по вкладам, $',lifeBudget:'Доступно на цели семей, $',goalSpent:'Потрачено на цели, $',
 goalShort:'Семей с нехваткой бюджета на цели',goalSwitches:'Семей со сменой главной цели',
 schoolSpent:'Курсы из бюджета целей, $',homeSpent:'Собственные деньги на первый взнос, $',bufferSpent:'Пополнение резерва по плану, $',
 newDeposits:'Новые вклады, $',locked:'Остаток срочных вкладов, $',releasedEarly:'Возврат при смерти или выезде, $',
 retainedSavers:'Сохранили прошлогодний вклад',workStudents:'Совмещали работу с учёбой',timeRefused:'Не хватило времени на курс',
 careUsed:'Уход за детьми, ч',timeShort:'Не покрыто часов ухода',studyUsed:'Обучение, ч',workHours:'Работа по найму, ч',
 freeHours:'Свободное время, ч',timeBudget:'Общий бюджет времени, ч',wealthChange:'Изменение капитала семей, $',
 gained:'Капитал вырос у семей',fell:'Капитал снизился у семей',negative:'Семьи с отрицательным капиталом',
 newNegative:'Капитал стал отрицательным',endWealth:'Общий капитал семей, $',
 purchases:'Выкупы жилья за год',median:'Медиана капитала, $',gini:'Индекс Джини'}
const repModes={single:'Один закон',laws:'Два закона',assumptions:'Разные условия'}
const repFilters={all:'Все повторы',approved:'Одобрены к выбранному году',applied:'Применены к выбранному году'}
const repState={view:'one',serial:null,size:3000,count:5,seed:42,pinned:null,mode:'single',catalog:[],task:null,
 result:null,history:null,example:null,year:0,metric:'tenants',filter:'all',pair:'A.process',focus:1,detail:null,seedDetail:null,
 ticket:0,poll:null,message:'',busy:false,split:'control',historical:'rentBurden'}
function repNav(){
 const x=repState
 if(socState.serial!==x.serial){
  x.serial=socState.serial;x.size=run.config.households;x.seed=run.config.seed;x.pinned=null;x.mode='single'
 }
 return `<nav class="repNav" aria-label="Режим исследования">${Object.entries({one:'Один расчёт',many:'Серия прогонов',history:'Проверка по истории'}).map(([k,v])=>`<button aria-pressed="${x.view===k}" onclick="repEnter('${k}')">${v}</button>`).join('')}</nav>`
}
const repAPI=(action,body={})=>request('series',{action,...body})
const repWorking=()=>['running','pausing'].includes(repState.task?.status)
const repHere=()=>page===23&&repState.view!=='one'&&$('#repPane')
function repRentTerms(c){
 if(c.key!=='rent_aid')return ''
 return ' $/мес. сверх '+(c.burden??30)+'%'+(c.below?' · доход ниже $'+c.below:'')+(c.taper!=null?' · снижение с $'+c.taper:'')+' · '+rentProcedure(c)
}
const repName=d=>'text' in d?(d.text||'Текст не задан'):d.law.clauses.map(c=>`${socState.catalog?.instruments?.[c.key]?.label||c.key} ${c.value}${repRentTerms(c)}${c.phase?' · '+c.phase+' '+socYears(c.phase):''}${c.start?' с '+c.start:''}${c.end?' до '+c.end:''}`).join(' + ')
async function repEnter(view){
 const x=repState
 x.view=view;x.message=''
 socView()
 if(view==='one')return
 try{
  if(!x.history||!x.example){
   const assets=data.research||(fixed?{}:await request('research'))
   x.history=assets.validation;x.example=assets.repeats
   if(fixed&&x.example&&!x.result)repSetResult(x.example)
  }
  if(!fixed&&view==='many'){
   const list=await repAPI('list')
   x.catalog=list.entries
   if(!x.task&&list.current&&['running','pausing'].includes(list.current.status)){
    x.task=list.current
    repMonitor(++x.ticket)
   }
  }
 }catch(e){x.message=e.message}
 repPaint()
}
function repPaint(){
 if(!repHere())return
 const x=repState
 $('#repPane').innerHTML=x.view==='history'?repHistory():
    `${fixed?'':repEditor()}<div id="repJob">${repJob()}</div><div id="repReport">${repReport()}</div>`
}
function repFromEditor(){
 const s=socState
 return socCopy({draft:s.editor==='form'?{law:s.law}:{text:s.text},conditions:s.conditions,channels:s.channels})
}
function repPin(mode){
 const x=repState
 x.mode=mode;x.pinned=mode==='single'?null:repFromEditor()
 x.message='';repPaint()
}
function repOptions(){
 const x=repState,s=socState,b=repFromEditor()
 const plans=x.pinned?[socCopy(x.pinned),b]:[b]
 if(x.mode==='laws'){
  plans[0].conditions=b.conditions;plans[0].channels=b.channels
 }
 if(x.mode==='assumptions')b.draft=socCopy(plans[0].draft)
 return {plans,mode:x.mode,count:x.count,seed:x.seed,size:x.size,years:s.years,follow:s.follow,branch:s.branch}
}
function repEditor(){
 const x=repState,locked=x.busy||repWorking()||socState.loading
 const num=(key,title,a,b)=>`<label>${title}<input type="number" step="1" min="${a}" max="${b}" value="${x[key]??''}" onchange="repState.${key}=this.value===''?null:Number(this.value)"></label>`
 const a=x.pinned?.conditions,b=socState.conditions
 const debateInfo=x.mode==='assumptions'&&a?(a.discipline!==b.discipline?`<p>Партийная дисциплина · А — ${a.discipline}%, Б — ${b.discipline}%</p>`:'')+
  (a.agenda!==b.agenda?`<p>Исполнение инициатив депутатов · А — ${a.agenda?'вкл.':'выкл.'}, Б — ${b.agenda?'вкл.':'выкл.'}</p>`:''):''
 const courtInfo=x.mode==='assumptions'&&a&&a.courtMode!==b.courtMode?
  `<p>Правосудие · А — ${courtModes[a.courtMode]}, Б — ${courtModes[b.courtMode]}</p>`:''
 const outlookInfo=x.mode==='assumptions'&&a&&(a.outlook!==b.outlook||a.recentWeight!==b.recentWeight)?
  `<p>Прогноз работы · А — ${outlookModes[a.outlook]} (${a.recentWeight}%), Б — ${outlookModes[b.outlook]} (${b.recentWeight}%)</p>`:''
 const info=x.mode==='laws'?'Измените закон в редакторе выше. Он станет версией Б. Обе версии используют текущие условия и каналы.':
 'Измените условия или каналы выше. Вариант Б получит новые условия и тот же закон, что и А.'
 return `<section class="card repEditor"><div class="spread"><h2>Новая серия</h2><button class="link" ${x.busy||repWorking()||!x.example?'disabled':''} onclick="repExample()">Пример · 1 год против 5 лет</button></div>
 <div class="socSettings">${num('count','Повторов',1,100)}${num('seed','Первое начальное число',0,Number.MAX_SAFE_INTEGER-100)}${num('size','Семей в каждой выборке',100,15000)}</div>
 <p>Для каждого повтора начальное число увеличивается на один. Горизонт, ветка 2026 года и номер семьи берутся из «Условий». Все четыре траектории начинаются с одной и той же выборки.</p>
 <div class="repButtons">${x.pinned?`<button onclick="repPin('single')">Убрать вариант А</button>`:`<button onclick="repPin('laws')">Зафиксировать закон А</button><button onclick="repPin('assumptions')">Зафиксировать условия А</button>`}</div>
 ${x.pinned?`<div class="repSaved"><b>А · ${esc(repName(x.pinned.draft))}</b><p>${info}</p>${courtInfo}${debateInfo}${outlookInfo}${x.mode==='assumptions'&&x.pinned.conditions.careMode!==socState.conditions.careMode?`<p>Уход за детьми · А — ${careModes[x.pinned.conditions.careMode]}, Б — ${careModes[socState.conditions.careMode]}</p>`:''}</div>`:'<small>Без варианта А в серию попадёт текущий закон из редактора.</small>'}
 <div class="repButtons"><button class="primary" ${locked?'disabled':''} onclick="repAction('start')">${x.pinned?'Сравнить А и Б':'Запустить серию'}</button>
 <button ${locked?'disabled':''} onclick="document.getElementById('repFile').click()">Повторить из плана JSON</button>
 <input type="file" id="repFile" hidden accept=".json,application/json" onchange="repImport(this.files[0])"></div>
 ${x.catalog.length?`<label>Сохранённые серии<select aria-label="Сохранённые серии" onchange="if(this.value)repAction('open',this.value)" ${repWorking()?'disabled':''}><option value="">Выбрать серию…</option>${x.catalog.map(e=>`<option value="${esc(e.id)}">${esc(repModes[e.mode])} · ${e.count} × ${socNum(e.size)} · ${e.years} ${socYears(e.years)} · seed ${e.seed} · ${esc(e.title.slice(0,60))} · ${e.id.slice(0,6)}</option>`).join('')}</select></label>`:''}
 <small>Готовые повторы хранятся на этом компьютере. Повторный запуск того же плана использует их снова. Для новой выборки измените начальное число.</small></section>`
}
function repJob(){
 const x=repState,j=x.task
 const msg=x.message?`<p role="alert" class="note warn">${esc(x.message)}</p>`:''
 if(!j)return msg
 const label={running:'Расчёт идёт',pausing:'Останавливаем',paused:'Пауза',complete:'Готово',failed:'Серия прервана'}[j.status]
 const eta=j.eta==null?'Оценка времени после первого повтора':j.eta<60?'Осталось около '+j.eta+' с':'Осталось около '+Math.ceil(j.eta/60)+' мин'
 return msg+`<section class="card repJob"><div class="spread"><b>${label} · ${j.done} из ${j.count}</b><span>${j.seed!=null?'seed '+j.seed+' · ':''}${socNum(j.progress,1)}%</span></div>
 ${repWorking()&&j.done>(x.result?.rows.length||0)?`<button class="link" onclick="repRefresh()">Показать все готовые повторы</button>`:''}
 <progress max="100" value="${j.progress}" aria-label="Завершено"></progress>
 <div class="spread"><small>${repWorking()?eta:'На готовые повторы ушло '+socNum(j.seconds,1)+' с'} · ${j.id.slice(0,8)}</small>
 ${j.status==='running'?'<button onclick="repAction(\'pause\')">Остановить и сохранить</button>':(['paused','failed'].includes(j.status)?'<button onclick="repAction(\'resume\')">Продолжить</button>':'')}</div>
 ${j.error?`<p role="alert">${esc(j.error)}</p>`:''}</section>`
}
async function repImport(file){
 if(!file)return
 try{
  if(file.size>192000)throw Error('Выберите файл плана размером до 192 КБ.')
  const spec=JSON.parse(await file.text())
  await repAction('import',null,spec)
 }catch(e){repState.message=e.message;repPaint()}
}
async function repAction(action,id=null,spec=null){
 const x=repState
 if(fixed||x.busy)return
 const ticket=++x.ticket
 clearTimeout(x.poll)
 x.busy=true;x.message=''
 try{
  const args=action==='start'?{run:socState.serial,options:repOptions()}:action==='import'?{spec}:{id:id||x.task?.id}
  const job=await repAPI(action==='open'?'status':action,args)
  if(ticket!==x.ticket)return
  if(x.result?.id!==job.id){x.result=null;x.detail=null}
  x.task=job
  x.catalog=(await repAPI('list')).entries
 }catch(e){x.message=e.message}
 finally{x.busy=false;repPaint()}
 if(x.task)await repMonitor(ticket)
}
async function repRefresh(){
 const x=repState,j=x.task
 if(!j)return
 try{
  const result=await repAPI('result',{id:j.id})
  if(x.task?.id===j.id&&result.rows.length>(x.result?.rows.length||0)){
   if(x.result?.id===j.id)x.result=result
   else repSetResult(result)
   repPaint()
  }
 }catch(e){x.message=e.message;repPaint()}
}
async function repMonitor(ticket){
 const x=repState
 if(ticket!==x.ticket||!x.task)return
 try{
  const job=await repAPI('status',{id:x.task.id})
  if(ticket!==x.ticket)return
  const wasWorking=repWorking()
  x.task=job
  if(job.done&&(!repWorking()||!x.result||job.done===1)&&
     (x.result?.id!==job.id||x.result.rows.length!==job.done)){
   const out=await repAPI('result',{id:job.id})
   if(ticket!==x.ticket)return
   if(x.result?.id===out.id)x.result=out
   else repSetResult(out)
   repPaint()
  }else if(wasWorking!==repWorking())repPaint()
  else if(repHere()&&x.view==='many')$('#repJob').innerHTML=repJob()
  if(repWorking())x.poll=setTimeout(()=>repMonitor(ticket),850)
 }catch(e){x.message=e.message;repPaint();if(repWorking())x.poll=setTimeout(()=>repMonitor(ticket),4000)}
}
function repSetResult(out){
 const x=repState
 x.result=out;x.pair=out.spec.mode==='single'?'A.process':'BA.law';x.filter='all';x.year=out.spec.years
 x.metric='tenants';x.seedDetail=out.rows[0]?.seed;x.focus=out.spec.follow;x.detail=out.detail||null
 if(out.spec.mode==='laws'&&out.spec.plans.every(p=>p.draft.law?.clauses.some(c=>c.key==='rent_aid')))x.metric='rentAid'
 if(out.spec.mode==='assumptions'&&out.spec.plans[0].conditions.careMode!==out.spec.plans[1].conditions.careMode){
  x.pair='BA.absent';x.metric='timeShort';x.year=1
 }
 if(out.spec.mode==='assumptions'){
  const [a,b]=out.spec.plans.map(p=>p.conditions)
  if(a.discipline!==b.discipline||a.agenda!==b.agenda){
   x.pair='BA.voted';x.metric='owners'
  }else if(courtKeys.some(k=>a[k]!==b[k])){
   x.pair='BA.absent'
   x.metric=a.courtMode&&b.courtMode?'finalCases':'auditCost'
   x.year=Math.min(3,out.spec.years)
  }else if(a.outlook!==b.outlook||a.recentWeight!==b.recentWeight){
   x.pair='BA.absent'
   x.metric=a.outlook===b.outlook?'forecastError':a.outlook&&b.outlook?'careMoved':'trainees'
   x.year=Math.min(a.outlook===b.outlook?3:2,out.spec.years)
  }
 }
 if(x.detail)x.focus=x.detail.focus
}
function repExample(){
 const x=repState
 if(!x.example||x.busy||repWorking())return
 x.ticket++;x.task=null;x.message='';repSetResult(x.example);repPaint()
 $('#repReport')?.scrollIntoView?.({block:'start'})
}

function repStats(values){
 const a=values.filter(Number.isFinite).sort((a,b)=>a-b),n=a.length
 const q=p=>{const i=(n-1)*p;return n?a[Math.floor(i)]+(a[Math.ceil(i)]-a[Math.floor(i)])*(i-Math.floor(i)):null}
 return {n,missing:values.length-n,mean:n?a.reduce((a,b)=>a+b,0)/n:null,median:q(.5),lo:q(.1),hi:q(.9),
 min:a[0]??null,max:a[n-1]??null,up:a.filter(v=>v>0).length,down:a.filter(v=>v<0).length,same:a.filter(v=>v===0).length}
}
function repPairNames(spec){
 const names={}
 for(const letter of (spec.mode==='single'?['A']:['A','B'])){
  for(const [k,v] of Object.entries(socPairs))names[letter+'.'+k]=(letter==='A'?'А':'Б')+' · '+v
 }
 if(spec.mode!=='single')for(const [k,v] of Object.entries(socBranches))names['BA.'+k]='Б − А · '+v
 return names
}
function repLabel(key){
 const [slot,name]=key.split('.')
 if(slot==='BA')return 'Версия Б − версия А · '+socBranches[name].toLowerCase()
 const [a,b]={discussion:['base','absent'],implementation:['law','base'],process:['voted','absent'],voteVsSchedule:['voted','law']}[name]
 return socBranches[a]+' − '+socBranches[b].toLowerCase()
}
function repSubset(rows,pair,year,filter){
 if(filter==='all')return rows
 return rows.filter(r=>pair.split('.')[0].split('').every(k=>{
  const y=r.dates[k][filter]
  return y!=null&&y<=2026+year
 }))
}
function repChange(k,v){
 return socDiff(v,k==='gini'?5:2)
}
function repReportField(key,v){
 const x=repState
 x[key]=v
 if(key==='pair'){x.detail=x.result.detail?.pair===v?x.result.detail:null;x.filter='all'}
 if(key==='year'||key==='filter'||key==='pair'){
  const subset=repSubset(x.result.rows,x.pair,x.year,x.filter)
  if(!subset.some(r=>r.seed===x.seedDetail)){x.seedDetail=subset[0]?.seed;x.detail=null}
  if(x.result.detail?.pair===x.pair&&subset.some(r=>r.seed===x.result.detail.seed))x.detail=x.result.detail
 }
 $('#repReport').innerHTML=repReport()
}
function repChart(rows){
 const {year,metric,pair}=repState
 if(!rows.length)return ''
 const stats=rows[0].panels[pair].map((_,i)=>repStats(rows.map(r=>r.panels[pair][i].delta[metric])))
 const valid=stats.filter(s=>s.n)
 if(!valid.length)return '<p>Нет наблюдений по выбранному показателю.</p>'
 const low=Math.min(0,...valid.map(s=>s.min)),high=Math.max(0,...valid.map(s=>s.max))
 const x=i=>90+640*i/(stats.length-1),y=t=>high===low?93:161-138*(t-low)/(high-low)
 // Keep the zero label on the opposite side when it would cover a limit.
 const zeroOnRight=low<0&&high>0&&Math.min(y(low)-y(0),y(0)-y(high))<17
 let line='',pen=false
 const spans=stats.map((s,i)=>{
  if(!s.n){pen=false;return ''}
  line+=(pen?'L':'M')+x(i)+' '+y(s.mean)+' ';pen=true
  return `<g><title>${2026+i} · ${repChange(metric,s.mean)} · ${s.n} повт.</title><line x1="${x(i)}" x2="${x(i)}" y1="${y(s.min)}" y2="${y(s.max)}" stroke="#91bfc4" stroke-width="5" stroke-linecap="round"/><circle cx="${x(i)}" cy="${y(s.mean)}" r="${i===year?5:3}" fill="${i===year?'#c37813':'#086b67'}"/></g>`
 }).join('')
 return `<svg class="socPlot" viewBox="0 0 760 204" role="img" aria-label="${repMetrics[metric]} · среднее и диапазон">
 ${[...new Set([high,low,0])].map(v=>`<path d="M88 ${y(v)} H730" stroke="${v===0?'#889aa9':'#d7e3ed'}" stroke-dasharray="4,4"/><text x="${v===0&&zeroOnRight?750:78}" y="${y(v)+4}" text-anchor="end">${metric==='gini'?socNum(v,5):socCompact(v)}</text>`).join('')}
 <path stroke="#b4853e" stroke-dasharray="3,3" d="M${x(year)} 13 V172"/>
 <path stroke="#086b67" stroke-width="2.5" d="${line}" fill="none"/>${spans}
 ${[...new Set([0,Math.floor(stats.length/2),stats.length-1])].map(i=>`<text x="${x(i)}" y="190" text-anchor="middle">${2026+i}</text>`).join('')}</svg>
 <small>Линия показывает среднее, вертикальные отрезки — от минимума до максимума. Для всех лет на графике взяты повторы, отобранные на ${2026+year} год.</small>`
}
function repDebateRows(rows,year){
 return rows.flatMap(r=>Object.entries(r.debate||{}).flatMap(([plan,events])=>
  events.filter(d=>d.year<=year).map(event=>({seed:r.seed,plan,event}))))
}
function repDebateFile(){
 const x=repState
 debateTotals(repDebateRows(repSubset(x.result.rows,x.pair,x.year,x.filter),2026+x.year))
}
function repDebate(rows,year,spec){
 if(!rows.length||!rows[0].debate)return ''
 const records=repDebateRows(rows,year)
 const byPlan=spec.plans.map((_,j)=>{
  const plan=j?'B':'A'
  const rounds=records.filter(r=>r.plan===plan).map(r=>r.event)
  const sum=f=>rounds.reduce((n,d)=>n+f(d),0)
  return socRow([j?'Б':'А',rounds.filter(d=>d.previous===2026).length+' из '+rows.length,rounds.length,
   sum(d=>d.repeat.changed)+' из '+sum(d=>d.repeat.matched),sum(d=>d.repeat.draw),
   sum(d=>d.history.changed)+' из '+sum(d=>d.history.matched),sum(d=>+(d.passed!==d.freshPassed))])
 }).join('')
 return `<section class="card"><div class="spread"><h2>После отказа · по ${year} год</h2>
 ${records.length?'<button onclick="repDebateFile()">Голосования · CSV</button>':''}</div>
 ${records.length?table(['План','Выборки с повторным голосованием','Повторные голосования','Сменили голос / участвовали оба раза','Только случайное число','Другой голос при первом внесении / сопоставимы','Изменился исход'],byPlan):
 '<p>В выбранных повторах к этому году нет повторных голосований.</p>'}
 <small>Здесь учитывается ветка с голосованием в каждой выбранной выборке. Суммируем пары голосований до указанного года. Один человек может встретиться в нескольких парах. В последних двух столбцах сравниваем с первым внесением в тот же год. Планы могут различаться по числу ранних отказов.</small>
 ${records.some(r=>!r.event.sameTerms)?'<p class="note warn">В некоторых парах обсуждаемые параметры изменились по расписанию.</p>':''}</section>`
}
function repReport(){
 const x=repState,o=x.result
 if(!o?.rows.length)return fixed?'<section class="card">Загружаем пример…</section>':''
 const {year:i,pair,metric,filter}=x,year=2026+i,{spec,rows}=o
 const subset=repSubset(rows,pair,i,filter)
 const snapshot=r=>r.panels[pair][i]
 const stat=k=>repStats(subset.map(r=>snapshot(r).delta[k]))
 const groups=Object.keys(repGroups),s=stat(metric)
 const rate=(letter,k)=>rows.filter(r=>r.dates[letter][k]!=null&&r.dates[letter][k]<=year).length
 const plan=(p,j)=>`<div><b>${j?'Б':'А'} · ${esc(repName(p.draft))}</b><div class="socKey"><span>В ветке с голосованием</span>${[['approved','Одобрены'],['effective','Вступили в силу'],['applied','Применены']].map(([key,title])=>`<span>${title} · ${rate(j?'B':'A',key)} из ${rows.length}</span>`).join('')}</div></div>`
 const fixedExample=fixed||x.example?.id===o.id&&!x.task
 const diff=spec.mode==='assumptions'?Object.keys(spec.plans[0].conditions).filter(k=>spec.plans[0].conditions[k]!==spec.plans[1].conditions[k]).map(k=>k==='courtMode'?'Правосудие · '+courtModes[spec.plans[0].conditions[k]]+' → '+courtModes[spec.plans[1].conditions[k]]:k==='outlook'?'Прогноз работы · '+outlookModes[spec.plans[0].conditions[k]]+' → '+outlookModes[spec.plans[1].conditions[k]]:k==='careMode'?'Поддержка ухода · '+careModes[spec.plans[0].conditions[k]]+' → '+careModes[spec.plans[1].conditions[k]]:socAssumptions[k][0]+' · '+spec.plans[0].conditions[k]+' → '+spec.plans[1].conditions[k]).concat(Object.keys(socChannels).filter(k=>spec.plans[0].channels[k]!==spec.plans[1].channels[k]).map(k=>socChannels[k]+' · '+(spec.plans[0].channels[k]?'вкл. → выкл.':'выкл. → вкл.'))):[]
 const subsetDate=r=>Object.values(r.dates).map(d=>d.approved??'—').join(' / ')
 const direction=groups.includes(metric)||['owners','median','employees','domesticJobs'].includes(metric)?1:['stressed','defaults','crimes','publicDebt','timeShort','careShortHomes'].includes(metric)?-1:0
 const details=subset.map(r=>{
  const v=snapshot(r),id=v.examples[metric]??spec.follow
  return socRow([r.seed,subsetDate(r),repChange(metric,v.delta[metric]),groups.includes(metric)?socNum(v.matched[metric])+' / '+socNum(r.groups[metric]):'—',
    fixedExample?'—':`<button class="link" onclick="repSelectDetail(${r.seed},${id})">Семья №${id} →</button>`])
 }).join('')
 const outlook=spec.plans.some(p=>p.conditions.outlook)
 const judicial=spec.plans.some(p=>p.conditions.courtMode)
 const selected=[metric,...(judicial?['auditCost','investigated','pendingCases','trialPending','appealPending','trialExpired','appealHeard','corrected','introduced','finalCases','wrongFinal','falseAcquittals','uncollected']:outlook?['trainees','skillGain','studyUsed','workHours','payroll','reconsidered','choseWork','careMoved','timeShort','freeHours','forecastError']:['tenants','ownerFamilies','lowIncome','businessFamilies','childFamilies','budget','owners','stressed','domesticJobs','plantsOpen']).filter(k=>k!==metric)]
 return `<section class="card"><div class="spread"><div><div class="eyebrow">${fixedExample?'Пример · ':''}${repModes[spec.mode]} · ${rows.length} из ${spec.count} повторов · ${socNum(spec.config.households)} семей · ${o.id.slice(0,8)}</div>
 <h2>Результаты к ${year} году</h2></div><div class="repButtons"><button onclick="repExport('spec')">План JSON</button><button onclick="repExport('rows')">Результаты JSON</button><button onclick="repExport('csv')">Все годы CSV</button></div></div>
 <div class="repSaved">${spec.plans.map(plan).join('')}${diff.length?`<small>${esc(diff.join(' · '))}</small>`:''}</div>
 ${judicial?'<p>Судебные показатели относятся к выбранному году. В режиме решения следователя судебных стадий нет, их счётчики равны нулю. Проверки и общий расход надзора доступны в обоих режимах.</p>':''}
 <div class="socSettings"><label>Сравнение<select onchange="repReportField('pair',this.value)">${options(repPairNames(spec),pair)}</select></label>
 <label>Повторы в расчёте<select onchange="repReportField('filter',this.value)">${options(repFilters,filter)}</select></label>
 <label>Год<select onchange="repReportField('year',Number(this.value))">${options(Object.fromEntries(Array.from({length:spec.years+1},(_,j)=>[j,j+2026])),i)}</select></label></div>
 <p><b>${repLabel(pair)}</b> · включено ${subset.length} из ${rows.length}. ${filter==='all'?'Отбора по результату голосования нет.':'Отбор по результату голосования может изменить состав выборки. '+(pair.startsWith('BA')?'Обе версии должны пройти отбор.':'')}</p>
 <div class="socStats repCohorts">${groups.map(k=>{
   const g=stat(k),n=subset.reduce((a,r)=>a+snapshot(r).matched[k],0),base=subset.reduce((a,r)=>a+r.groups[k],0)
   return socCard(repGroups[k],repChange(k,g.mean),`Капитал, $ · ${socNum(n)} из ${socNum(base)} семей`)
 }).join('')}</div>
 <div class="socGrid">${socLine('Баланс казны, $',repChange('budget',stat('budget').mean))}${socLine('Занятые в компаниях',repChange('domesticJobs',stat('domesticJobs').mean))}</div>
 <small>Группы определены в декабре 2026 года и могут пересекаться. В каждой паре сравниваем капитал тех же исходных семей, сохранивших отдельный бюджет в обеих ветках. Затем усредняем результаты повторов с равным весом. Группа низкого дохода получает меньше $35 000 в исходном году.</small></section>
 ${repDebate(subset,year,spec)}
 <section class="card"><div class="spread"><h2>Где меняется знак</h2><select aria-label="Показатель серии" onchange="repReportField('metric',this.value)">${options(repMetrics,metric)}</select></div>
 <div class="socStats">${socCard('Среднее',repChange(metric,s.mean),'Медиана · '+repChange(metric,s.median))}${socCard(direction?'Улучшения / ухудшения':'Рост / снижение',direction<0?s.down+' / '+s.up:s.up+' / '+s.down,'Без изменений · '+s.same)}${socCard('Нет данных',socNum(s.missing),'Из '+subset.length+' повторов')}${socCard('Оба знака',s.n?(s.up&&s.down?'Да':'Нет'):'—','Проверяем выбранный год')}</div>
 ${repChart(subset)}
 ${table(['Разность за '+year,'Среднее','Медиана','Мин.','Макс.','Рост / без изм. / снижение','Пропуски'],selected.map(k=>{
   const v=stat(k)
   return socRow([`<button class="link" onclick="repReportField('metric','${k}')">${repMetrics[k]}</button>`,...[v.mean,v.median,v.min,v.max].map(n=>repChange(k,n)),[v.up,v.same,v.down].join(' / '),v.missing])
 }).join(''))}
 <small>Знак указывает направление изменения. Для капитала рост означает выигрыш, для долгов и числа недоплат улучшению соответствует снижение. Разброс относится к случайным выборкам при заданных условиях.</small></section>
 <section class="card"><h2>Отдельные повторы · ${year}</h2><p>${repMetrics[metric]}. Годы одобрения показаны в порядке А, Б. ${fixedExample?'Ниже приведён один сохранённый пример.':'Для групп предложена семья с наибольшим по модулю изменением капитала. Можно выбрать другую.'}</p>
 ${subset.length?table(['Начальное число','Одобрение','Разница','Семьи в обеих / исходно','Пример'],details):'<p>Ни один повтор не прошёл отбор. Выберите другой год или все повторы.</p>'}
 ${fixedExample||!subset.length?'':`<div class="repButtons"><label>Повтор <select aria-label="Начальное число повтора" onchange="repState.seedDetail=Number(this.value)">${optList(subset.map(r=>r.seed),x.seedDetail)}</select></label>
 <label>Исходная семья <input type="number" min="1" max="${spec.config.households}" value="${x.focus}" onchange="repState.focus=Number(this.value)"></label>
 <button onclick="repSelectDetail(repState.seedDetail,repState.focus)">Проследить платежи</button></div>`}
 ${fixedExample&&!x.detail?`<button class="link" onclick="repExample()">Открыть сохранённую семью в сравнении Б − А по графику</button>`:''}
 <div id="repDetail">${repDetailView()}</div></section>`
}

async function repSelectDetail(seed,focus){
 const x=repState,o=x.result,key=x.pair
 if(fixed||!o||!repSubset(o.rows,key,x.year,x.filter).some(r=>r.seed===seed))return
 x.seedDetail=seed;x.focus=focus
 const ticket=x.detailTicket=(x.detailTicket||0)+1
 const current=()=>repHere()&&x.view==='many'&&x.result?.id===o.id&&ticket===x.detailTicket&&
   x.pair===key&&repSubset(x.result.rows,key,x.year,x.filter).some(r=>r.seed===seed)&&$('#repDetail')
 if(!current())return
 x.detail=null
 $('#repDetail').innerHTML='<p class="socWait">Воспроизводим выбранную экономику…</p>'
 try{
  const result=await repAPI('detail',{id:o.id,seed,pair:key,focus})
  if(current()){x.detail=result;$('#repReport').innerHTML=repReport()}
 }catch(e){if(current())$('#repDetail').innerHTML=`<p role="alert">${esc(e.message)}</p>`}
}
function repDetailView(){
 const x=repState,d=x.detail
 if(!d)return ''
 const name=k=>(k.startsWith('A.')?'А':'Б')+' · '+socBranches[k.split('.')[1]]
 const title=v=>v>=0?'Компания №'+(v+1):({'-1':'Кооператив','-2':'Своё','-3':'Частная аренда','-4':'Бесплатно'})[v]
 const row=(v,label)=>v?socRow([label,v.unit,title(v.owner),...['gross','tax','aid','rent','purchase','borrowed','principal','loan','arrears','wealth'].map(k=>socNum(v[k]))]):`<tr><td>${label}</td><td colspan="12">Исходная семья больше не ведёт отдельный счёт в штате.</td></tr>`
 const r=d.years[x.year]
 return `<div class="repSaved"><div class="spread"><h3>Семья №${d.focus} · seed ${d.seed}</h3><button onclick="repExport('detail')">Платежи CSV</button></div>
 <p>${repLabel(d.pair)} · ${d.groups.map(k=>repGroups[k]).join(' · ')||'Прочие семьи'}.</p>
 <p>В ${r.year} году разница в капитале составила <b>${repChange('tenants',r.delta)} $</b>. ${d.pair!==x.pair?'В офлайн-примере для этой семьи сохранено сравнение Б и А по графику.':''}</p>
 ${table(['Ветка','Жильё №','Владелец','Доход','Налог','Выплаты','Аренда','Цена выкупа','Выдано ипотеки','Погашено','Остаток ипотеки','Недоплата','Капитал'],row(r.left,name(d.left))+row(r.right,name(d.right)))}
 ${typeof lifeCompare==='function'&&r.left?.balance&&r.right?.balance?lifeCompare(r.left.balance,r.right.balance):''}
 <small>Доллары 2026 года. Налог показан по начислению. Покупки учитывают выкуп жильцом. В строке приведены отдельные платежи и остатки, капитал также включает бизнес и другие активы. Прочерк означает отсутствие данных.</small>
 ${table(['Год','Капитал слева, $','Капитал справа, $','Разница, $'],d.years.map(v=>socRow([`<button class="link" onclick="repReportField('year',${v.year-2026})">${v.year}</button>`,socNum(v.left?.wealth),socNum(v.right?.wealth),socDiff(v.delta)])).join(''))}</div>`
}
const repHistoryNames={ownership:'Семьи в собственном жилье',vacancy:'Пустующее жильё',rentBurden:'Аренда от 30% дохода',employment:'Занятые среди взрослых',children:'Жители младше 18 лет',seniors:'Жители от 65 лет'}
const repHistoryNotes={
 ownership:'В числителе семьи, владеющие жильём с ипотекой и без неё. Знаменатель — все занятые жилые объекты.',
 vacancy:'Пустующие объекты среди всех жилых объектов. В модели доступность свободного жилья зависит от строительства, выезда и освобождения квартир.',
 rentBurden:'Доля платящих арендаторов с положительным доходом, у которых годовая договорная аренда составляет не менее 30% дохода до налогов. Коммунальные услуги в числитель не добавляются.',
 employment:'В обследовании учитываются гражданские лица от 18 лет в обычных домохозяйствах. Модель учитывает всех работающих взрослых без отдельной категории военной службы.',
 children:'Доля жителей обычных домохозяйств младше 18 лет. Используются веса людей.',
 seniors:'Доля жителей обычных домохозяйств от 65 лет. Используются веса людей.'}
function repHistory(){
 const x=repState,h=x.history
 if(!h)return `<section class="card"><p>${esc(x.message||'Загружаем результаты проверки…')}</p></section>`
 const k=x.historical,m=h.summary[k],part=x.split
 const modes={control:'Контроль · 2017–2019',fit:'Настройка · 2014–2016',diagnostic:'Диагностика · 2022–2024'}
 const scores=Object.entries(repHistoryNames).map(([field,name])=>{
   const v=h.summary[field][part],d=v.model-Math.min(v.flat,v.trend)
   return socRow([`<button class="link" onclick="repHistorical('historical','${field}')">${name}</button>`,...['model','flat','trend','adjusted'].map(n=>socNum(v[n],3)),`<span class="repScore ${d>0?'loss':'gain'}">${d>1e-8?'Хуже на ':d< -1e-8?'Лучше на ':'Равно '}${socNum(Math.abs(d),3)}</span>`])
 }).join('')
 const sample=h.rows.filter(r=>r.metric===k&&r.split===part)
 return `<section class="card"><div class="spread"><div><div class="eyebrow">Колорадо · ACS PUMS · 11 обследований</div><h2>Проверка по истории</h2></div>
 <button onclick="repExport('history')">Все годы CSV</button></div>
 <p>К наблюдаемой доле прошлого года прибавляем среднее изменение за первый год в 20 экономиках без инициативы. Проверяем, насколько результат близок к следующему обследованию. Исторические экономики заново не строились.</p>
 <div class="repButtons">${Object.entries(modes).map(([a,b])=>`<button aria-pressed="${a===part}" onclick="repHistorical('split','${a}')">${b}</button>`).join('')}</div>
 <h3>Средняя абсолютная ошибка, п. п.</h3>
 ${table(['Показатель','Модель','Прошлый год','Простой тренд','С настройкой','Модель и лучшая база'],scores)}
 <small>Меньшая ошибка лучше. Для всех столбцов взяты одни и те же ${m[part].count} перехода с двумя предшествующими годами. Простой тренд повторяет последнее годовое изменение. В столбце «С настройкой» модельное изменение умножается на коэффициент, подобранный за 2014–2016 годы.</small>
 </section><section class="card"><div class="spread"><h2>${repHistoryNames[k]}</h2><select aria-label="Исторический показатель" onchange="repHistorical('historical',this.value)">${options(repHistoryNames,k)}</select></div>
 <p>${repHistoryNotes[k]}</p><div class="socKey"><b>Модельное изменение · ${socDiff(m.drift,3)} п. п.</b><b>Коэффициент · ${socNum(m.factor,2)}</b></div>
 ${table(['Год','Наблюдение, %','Модель, %','Ошибка, п. п.','Прошлый год, %','Тренд, %','С настройкой, %'],sample.map(r=>socRow([r.year,socNum(r.actual,3),socNum(r.model,3),socDiff(r.modelError,3),socNum(r.flat,3),socNum(r.trend,3),socNum(r.adjusted,3)])).join(''))}
 <p>Ошибку считаем как расчёт минус наблюдение. Для 2014 и 2022 годов отсутствует предыдущая непрерывная пара. Эти строки исключены из общей оценки. Данные 2020 года пропущены. Годы после перерыва отделены, поскольку население модели построено на ACS 2024 года.</p>
 <small>Три контрольных перехода дают ограниченную проверку. Выборы, коррупция, миграция и последствия конкретного закона здесь не проверяются.</small></section>
 <section class="card"><h2>Источники и объём выборки</h2>
 <p><a href="https://www.census.gov/programs-surveys/acs/microdata/documentation.html" target="_blank" rel="noopener">Документация Бюро переписи США</a> · Записи после отбора и взвешенные доли для выбранного показателя. Ссылки открывают исходные ZIP.</p>
 ${table(['Год','Записей','Взвешенная доля, %','Жильё','Люди'],h.panel.map(r=>socRow([r.year,socNum(r.values[k].sample),socNum(r.values[k].share,3),...['h','p'].map(a=>`<a href="${esc(r.sources[a].url)}">ACS ${r.year} · ZIP</a>`)])).join(''))}
 <button onclick="repExport('sources')">Исходные доли и проверки JSON</button></section>`
}
function repHistorical(key,v){
 repState[key]=v;repPaint()
}
function repExport(kind){
 const x=repState,o=x.result
 const json=(name,v)=>saveText('PolicyLab-'+name+'.json',JSON.stringify(v,null,2),'application/json')
 if(kind==='spec')return json('series-plan',o.spec)
 if(kind==='rows')return json('series',o)
 if(kind==='sources')return json('validation',x.history)
 const out=[]
 if(kind==='history')out.push(...x.history.rows)
 if(kind==='detail'){
  const d=x.detail
  for(const yr of d.years)for(const side of ['left','right']){
    const {balance,rentApplication,...values}=yr[side]||{}
    const row={seed:d.seed,household:d.focus,year:yr.year,path:d[side],live:yr[side]!=null,...values}
    for(const [k,v] of Object.entries(rentApplication||{}))row['application_'+k]=v
    if(balance){
     row.opening=balance.opening
     row.change=balance.change
     for(const [k,v] of Object.entries(balance.flows))row['flow_'+k]=v
     for(const [k,v] of Object.entries(balance.end))row['end_'+k]=v
    }
    out.push(row)
  }
 }
 if(kind==='csv'){
  for(const r of o.rows)for(const [pair,records] of Object.entries(r.panels))for(const [i,v] of records.entries()){
   const row={seed:r.seed,pair,year:2026+i}
   for(const [slot,d] of Object.entries(r.dates))for(const k of ['approved','effective','applied'])row[slot+'_'+k]=d[k]
   Object.assign(row,v.delta)
   for(const k in v.matched){row['matched_'+k]=v.matched[k];row['opening_'+k]=r.groups[k]}
   out.push(row)
  }
 }
 if(!out.length)return
 const keys=[...new Set(out.flatMap(Object.keys))]
 saveText('PolicyLab-'+(kind==='csv'?'series':kind)+'.csv',[keys.join(','),...out.map(r=>keys.map(k=>r[k]??'').join(','))].join('\r\n'),'text/csv')
}
