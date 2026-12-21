// Annual simulation has its own draft and never changes the 2026 journal.
const socExamples=[
 ['Лимит жилья','Запретить компаниям владеть более чем 100 жилыми объектами в пределах штата.'],
 ['Аренда','Ограничить рост аренды до 3% в год.'],['Дети','Платить $200 на ребенка ежемесячно.'],
 ['Пожилым','Платить $150 пенсионерам.'],['Дивиденд','Выплачивать $100 каждому жителю.'],
 ['Оплата труда','Установить минимальную ставку $20 в час.'],['Налоги','Установить подоходный налог 6%.'],
 ['Наследство','Ввести налог на наследство 10%.'],['Агитация','Ограничить расходы на агитацию до $5000.'],
 ['Прибыль','Установить налог на прибыль компаний 7%.'],['Доля сотрудников','Платить работникам 20% чистой прибыли.'],
 ['Малый бизнес','Установить субсидию малому бизнесу $250 за работника в месяц.'],
 ['Сверка','Установить сверку доходов и закупок 90%.'],['Госзакупки','Отстранить подрядчиков от госзакупок на 5 лет.'],
 ['Аудит','Установить расходы на расследования $30 на жителя в год.'],
 ['Контроль','Установить выявление нарушений 90%.'],['Штраф','Ввести штраф за незаконное обогащение 200%.'],
 ['Отстранение','Установить отстранение за коррупцию на 7 лет.'],
 ['Срок и доход','С 2028 по 2031 год платить $200 на ребенка при доходе семьи ниже $4500 в месяц.'],
 ['Пакет мер','Пакет: запретить компаниям владеть более 100 квартирами за 3 года. Установить выявление нарушений 85%.'],
 ['Компенсация аренды','Компенсировать аренду сверх 30% дохода семьи до $300 в месяц.'],
 ['Аренда по заявлению','Компенсировать аренду сверх 30% дохода семьи до $300 в месяц по заявлению.']
]
const socChannels={campaign:'Финансирование агитации',lobby:'Лоббирование',union:'Работа профсоюза',media:'Влияние СМИ'}
const socViews={...(typeof foundationView==='function'?{foundation:'Бюджет и надзор'}:{}),...(typeof recoveryView==='function'?{recovery:'Сады, курсы и банки'}:{}),...(typeof lifeView==='function'?{life:'Время и капитал'}:{}),...(typeof walletView==='function'?{wallets:'Вклады и цели'}:{}),...(typeof crisisView==='function'?{crisis:'Кризис и планы'}:{}),...(typeof workView==='function'?{work:'Работа и кредит'}:{}),...(typeof titleView==='function'?{titles:'История жилья',handoff:'Доходы семей'}:{}),execution:'Исполнение',audit:'Проверки',choice:'Решения агентов',production:'Предприятия и банки',election:'Выборы',parliament:'Парламент',debate:'После отказа',power:'Влияние',shadow:'Теневая экономика',justice:'Преступность и власть',market:'Рынок жилья',effects:'Последствия',families:'Семьи',legal:'Правовая карта',study:'20 прогонов'}
const socBranches={absent:'Без инициативы',base:'Только обсуждение',voted:'С голосованием',law:'Без голосования'}
const socPairs={discussion:'Обсуждение',implementation:'Исполнение',process:'Весь процесс',voteVsSchedule:'Голосование и сроки'}
const socDistrict=(o,i)=>esc(o.scope.layout.districts[i].local)
const socColors=['#187f80','#cd8329','#5166ae']
const socFields={owners:'Семьи в собственном жилье',corporate:'Жильё у компаний',mortgages:'Семьи с ипотекой',debt:'Остаток ипотек, $',kickbacks:'Откаты подрядчиков',undeclaredPay:'Скрытые зарплаты, $',favoredOrders:'Заказы за счёт связей, $',median:'Медиана капитала, $',investment:'Инвестиции семей, $',gini:'Индекс Джини',top10:'Доля верхних 10%, %',stressed:'Семьи с недоплатой',budget:'Бюджет нарастающим итогом, $',population:'Жители',homes:'Семьи',children:'Дети',couples:'Пары',divorces:'Разводы',divorcesWaiting:'Разъезд отложен',supportPaid:'Алименты выплачены, $',supportArrears:'Долг по алиментам, $',kinCare:'Дети под опекой родственников из другой семьи',publicCare:'Дети под опекой штата',careCost:'Расходы на опеку, $',sharedEstates:'Наследства с несколькими получателями',arrived:'Прибыли в штат',leftState:'Выехали из штата',entryWait:'Семьи без места для въезда',employees:'Занятые',domesticJobs:'Занятые в компаниях',plantsOpen:'Предприятия',sectorOutput:'Выпуск, партии',publicDebt:'Долг бюджета, $',crimes:'Нарушения',corruption:'Коррупция',evasion:'Уклонение от налогов',seniors:'Жители от 65 лет',opinion:'Поддержка проекта, %',campaign:'Агитация, $',lobby:'Лоббирование, $'}
// The same initial conditions are used on all four paths. A law can override
// a parameter from its effective date only.
const socAssumptions={
 oversight:['Выявление нарушений, %',55,0,100],
 audit:['Расследования, $ на жителя в год',10,0,500],
 fine:['Штраф, % от суммы',100,0,500],
 ban:['Отстранение от власти, лет',4,0,50],
 citizen:['Риск у граждан, % от исходного',100,0,500],
 official:['Риск у политиков, % от исходного',100,0,500],
 cooperative:['Фонд выкупа, $ на исходную семью',100000,0,1000000],
 mortgages:['Свободные деньги кредиторов, $ на семью',25000,0,1000000],
 offer:['Предложение кооператива, % оценки',90,0,100],
 takeup:['Готовность жильцов к выкупу, %',67,0,100],
 phase:['Срок продажи излишков, лет',1,1,25],
 land:['Свободные участки на 1 000 семей',150,0,2000],
 learning:['Вес нового опыта, %',55,0,100],
 peers:['Вес опыта знакомого, %',35,0,100],
 exports:['Спрос на экспорт, % исходного',100,25,160],
 imports:['Цены импорта, % исходных',100,50,250],
 orders:['Заказы штата, $ на человека в месяц',55,0,250],
 loanRate:['Базовая годовая ставка, %',8,0,36],
 creditSupply:['Лимиты бизнес-кредита, % исходных',100,0,200],
 payrollRisk:['Склонность скрывать зарплаты, % исходной',100,0,500],
 contractRisk:['Склонность к откатам, % исходной',100,0,500],
 crosscheck:['Сверка доходов и закупок, %',20,0,100],
 debar:['Отстранение подрядчика от закупок, лет',2,0,50],
 discipline:['Партийная дисциплина, %',65,0,100],
 agenda:['Исполнение инициатив депутатов',0,0,1],
 affiliate:['Создание дочерних компаний',0,0,1],
 filing:['Регистрация компании, $',25000,0,10000000],
 companies:['Жилищных компаний в начале',8,1,64],
 concentration:['Вес неравномерного распределения, %',100,0,100],
 divorce:['Разводы на 1 000 пар в год',15,0,200],
 maintenance:['Алименты на ребёнка, $ в месяц',300,0,3000],
 arrivals:['Заявки на въезд на 1 000 исходных семей в год',3,0,50],
 exits:['Выезд на 1 000 подходящих семей в год',3,0,50],
 ...(typeof titleView==='function'?{
 auction:['Покупка арендного жилья',0,0,1],
 investorFund:['Фонд кредитования компаний, $ на семью',5000,0,1000000],
 leverage:['Кредит до доли оценки, %',50,0,80],
 opaque:['Нераскрытые связи при регистрации, %',0,0,100]}:{}),
 ...(typeof workView==='function'?{
 hiringCycle:['Найм',0,0,2],funding:['Финансирование штата',0,0,1],
 publicLimit:['Лимит долга штата, $ на исходную семью',15000,0,1000000]}:{}),
 ...(typeof crisisView==='function'?{
 shockYear:['Начало спада, год',2030,2027,2076],shockYears:['Длительность, лет',2,1,50],
 shockDepth:['Глубина спада, %',0,0,100],rollover:['Продление долга, %',100,0,100],
 resolution:['Банки без капитала',0,0,2],safetyFund:['Внешний фонд, $ на исходную семью',100,0,1000000],
 planning:['Семейные планы',0,0,2]}:{}),
 ...(typeof walletView==='function'?{
 accountLimit:['Максимальный вклад на взрослого, $',0,0,1000000],
 panic:['Реакция вкладчиков, %',0,0,100],
 insuredLimit:['Лимит возмещения на человека, $',1000,0,1000000],
 insurancePool:['Страховой фонд, $ на исходную семью',300,0,1000000]}:{}),
 ...(typeof lifeView==='function'?{
 depositYears:['Срок вклада, лет',1,1,5],timeHours:['Часов на взрослого в месяц',0,0,240],
 studyHours:['Учёба в месяц, ч',40,1,120],careHours:['Уход за ребёнком в месяц, ч',30,0,120]}:{}),
 ...(typeof foundationView==='function'?{
 incomeLink:['Вес исходных доходов, %',0,0,100],
 incomeCycle:['Условия продления работы',3,0,3],
 purchaseMode:['Выкуп жилья',0,0,2],spendingPriority:['Порядок расходов',0,0,2],caseYears:['Перенос дел, лет',0,0,5]}:{}),
 ...(typeof recoveryView==='function'?{
 reopenYears:['Полных лет до открытия банка',0,0,5],courseScale:['Отдача от обучения',0,0,1],
 outlook:['Ожидания по работе',0,0,2],recentWeight:['Вес последнего года, %',50,1,100],
 courtMode:['Кто решает дело',0,0,2],courtShare:['Предел расходов на суд, % бюджета надзора',55,0,100],
 courtYears:['Срок на каждую инстанцию, лет',2,1,5],appealRate:['Доля обжалованных решений, %',40,0,100],
 wrongSuspect:['Риск ошибки опознания в одиночном деле гражданина, %',10,0,100],
 careMode:['Поддержка ухода',0,0,4],careWage:['Ставка работника, $ за час',20,1,100],
 careOverhead:['Материалы и помещение, $ за час ухода',2,1,50],careBudget:['Годовой лимит, $ на исходную семью',100,0,10000],
 nurseryHours:['Детский сад, ч на 100 семей',0,0,30000],nannyHours:['Няни, ч на 100 семей',0,0,30000],
 nurseryRate:['Сад, $ за час',6,1,100],nannyRate:['Няня, $ за час',14,1,100]}:{})
}
const socPresets={standard:['Исходные',{}],lowTakeup:['Мало желающих',{takeup:25}],noBuyer:['Без фонда выкупа',{cooperative:0}],creditStress:['Дефицит кредита',{mortgages:0}],threeYears:['Продажа за 3 года',{phase:3}],weak:['Слабый контроль',{oversight:10,audit:1}],strong:['Сильный контроль',{oversight:90,audit:30}],noCrime:['Без преступлений',{citizen:0,official:0}]}
const socLongPresets={standard:socPresets.standard,ownOnly:['Только свой опыт',{peers:0}],noLearning:['Без обучения на результатах',{peers:0,learning:0}],downturn:['Внешний спад',{exports:65,imports:150}],noLand:['Нет свободной земли',{land:0}],noCredit:['Нет новых бизнес-кредитов',{creditSupply:0}],noDeals:['Без сговора',{payrollRisk:0,contractRisk:0}],records:['Сверка 90%',{crosscheck:90}],recordsFunded:['Сверка и проверки',{crosscheck:90,audit:30}],legislature:['Инициативы депутатов',{agenda:1}]}
const socInitial=()=>Object.fromEntries(Object.entries(socAssumptions).map(([k,a])=>[k,a[1]]))
function socPreset(key) {
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...(socPresets[key]||socLongPresets[key])[1]}
 s.dirty=true;s.open=true;s.error='';socView()
}
function socParameters(s){
 const item=([k,[title,base,min,max]])=>`<label>${title}<input type="number" aria-label="${title}" min="${min}" max="${max}" step="1" value="${s.conditions[k]}" onchange="socState.conditions['${k}']=this.value===''?null:Number(this.value);socChanged()"></label>`
 const inputs=Object.entries(socAssumptions)
 return `<h3>Начальные условия</h3><div class="socExamples">${Object.entries({...socPresets,...socLongPresets}).map(([k,[name]])=>`<button onclick="socPreset('${k}')">${name}</button>`).join('')}</div>
 <p>Выбор сценария заменяет значения ниже для всех четырёх траекторий. Нажмите «Рассчитать». Для проверки отдельной реформы оставьте здесь исходные значения и измените текст закона.</p>
 ${debateSettings()}
 <div class="spread"><h3>Компенсация аренды</h3><div class="socExamples"><button type="button" onclick="reliefPreset()">Общий эксперимент 0.36</button><button type="button" onclick="reliefPreset(true)">Очередь заявлений · 0.37</button></div></div>
 <small>Примеры заменят проект. В обоих случаях семья может получить до $300 в месяц сверх 30% дохода. В 0.36 компенсация автоматическая. В 0.37 рассмотрение занимает от года, доступно 80 проверок на 1 000 исходных семей в год.</small>
 ${courtSettings(s,item)}
 ${outlookSettings(s,item)}
 ${typeof careSettings==='function'?careSettings(s,item):''}
 ${typeof foundationView==='function'?foundationSettings(s,item):''}
 ${typeof recoveryView==='function'?recoverySettings(s,item):''}
 ${typeof lifeView==='function'?lifeSettings(s,item):''}
 ${typeof walletView==='function'?walletSettings(s,item):''}
 ${typeof crisisView==='function'?crisisSettings(s,item):''}
 ${typeof workView==='function'?workSettings(s,item):''}
 ${typeof titleView==='function'?titleSettings(s,item):''}
 <h3>Парламент</h3><div class="socSettings"><label>Инициативы депутатов<select aria-label="Исполнение инициатив депутатов" onchange="socState.conditions.agenda=Number(this.value);socChanged()">${options({0:'Пробные голосования',1:'Исполнять принятые меры'},s.conditions.agenda)}</select></label>${item(['discipline',socAssumptions.discipline])}</div>
 <small>При исполнении депутаты могут со следующего года менять правила во всех четырёх ветках. Меры действуют два года. В ветке без инициативы депутатам доступны и те параметры, которые заняты вашим проектом в других ветках.</small>
 <h3>Семьи и миграция</h3><div class="socSettings">${['divorce','maintenance','arrivals','exits'].map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>Значения задают вероятности. Для въезда и разъезда нужно свободное жильё. Выезжают семьи, способные закрыть долги. Нулевые ставки въезда и выезда оставляют только переезды внутри штата.</small>
 <h3>Контроль и нарушения</h3><div class="socSettings">${inputs.slice(0,6).map(item).join('')}</div>
 <h3>Покупатели и кредит</h3><div class="socSettings">${inputs.slice(6,12).map(item).join('')}</div>
 <small>Капитал вносится один раз. Платежи по ипотеке снова доступны для кредитования. Процент выкупа меняется с отношением цены аренды к расходам на покупку.</small>
 <h3>Решения и производство</h3><div class="socSettings">${inputs.slice(12,19).map(item).join('')}</div>
 <small>При нулевом весе опыта остаются привычки, обычное развитие навыков и выбор по текущим обстоятельствам. Сценарий внешнего спада задаёт спрос 65% и цены импорта 150% на весь срок.</small>
 <h3>Теневая экономика</h3><div class="socSettings">${inputs.slice(19,23).map(item).join('')}</div>
 <small>Сверка создаёт дополнительные сигналы для проверок. Все виды нарушений конкурируют за один бюджет. Сценарий «Без сговора» исключает сделки работников с владельцами и откаты подрядчиков.</small>
 <h3>Общий контроль над жильём</h3><div class="socSettings">
 <label>Создание дочерних компаний<select aria-label="Создание дочерних компаний" onchange="socState.conditions.affiliate=Number(this.value);socChanged()">${options({0:'Выключено',1:'Разрешено'},s.conditions.affiliate)}</select></label>
 ${item(['filing',socAssumptions.filing])}${item(['companies',socAssumptions.companies])}${item(['concentration',socAssumptions.concentration])}</div>
 <p>При 0% начальные доли компаний близки к равным. При 100% действует заданное неравномерное распределение. Объекты одного исходного арендодателя передаются вместе, поэтому доли приблизительные.</p>
 <small>При лимите на каждую компанию семья может передать часть жилья новой дочерней компании. Для этого нужны деньги на регистрацию и $3 600 на первый год содержания. В конструкторе можно распространить лимит на всю группу.</small>`
}
const socYears=n=>({one:'год',few:'года',other:'лет',many:'лет'})[new Intl.PluralRules('ru').select(n)]
const socNum=(n,d=0)=>!Number.isFinite(n)?'—':Number(n||0).toLocaleString('ru-RU',{maximumFractionDigits:d})
const socDiff=(n,d=0)=>!Number.isFinite(n)?'—':Math.abs(n)<.5*10**(-d)?'0':(n>0?'+':'')+socNum(n,d)
const socCash=n=>n==null?'—':'$'+socNum(n)
const socCompact=n=>n==null?'—':Intl.NumberFormat('ru-RU',{notation:'compact',maximumFractionDigits:2}).format(n)
const socRow=cells=>'<tr>'+cells.map(c=>'<td>'+c+'</td>').join('')+'</tr>'
const socCard=(title,n,sub)=>`<div class="socK"><span>${title}</span><b>${n}</b><small>${sub}</small></div>`
const socLine=(t,c)=>`<div class="socLine"><span>${t}</span><strong>${c}</strong></div>`
const socSpecial=t=>/компенсировать аренду|cover rent above|сверку доходов|отстранить подрядчиков|cross-check rate|exclude contractors|расследован|выявление нарушений|отстранение за коррупцию|незаконное обогащение|investigation budget|illegal gain fine|detection rate|corruption disqualification|пакет:|package:|не более .*квартир|владеть|владение жиль|лимит .*(?:жил|квартир)|налог на наслед|расходы на агитацию|финансирование избирательных|corporate ownership|own(?:ing)? (?:over|more than)|inheritance tax|estate tax|campaign spending|residential (?:units|properties)/i.test(t)
let socState=null
function socInit(){
 if(!socState||data.serial!==socState.serial){
  socState={serial:data.serial,text:data.society?.proposal.text||socExamples[0][1],years:20,follow:1,branch:0,
   channels:Object.fromEntries(Object.keys(socChannels).map(k=>[k,true])),out:data.society||null,
   tab:'election',index:0,track:'law',editor:'text',law:null,catalog:data.society?.catalog,stress:data.society?.stressStudy,member:null,division:'initiative',shadowMetric:'favoredOrders',dealType:'all',deal:0,month:1,planMetric:'learnedChoices',productionMetric:'domesticJobs',conditions:socInitial(),crimeMetric:'illegalNet',marketMetric:'excess',field:'owners',confidence:95,dirty:false,loading:false,error:'',open:false}
 }
 return socState
}
function socNav(){
 $('#nav').innerHTML=`<button class="menuToggle" aria-label="Open navigation" onclick="sectionMenu()">${icon('menu',21)}</button>
 <button class="regionTrail" onclick="runDetails()">${coloradoFlag} Colorado <span>2026</span>${icon('down',14)}</button>
 <div class="runTools"><button class="toolBtn" onclick="socHelp()">${icon('info',17)}<span>О модели</span></button>
 ${fixed?badge('Офлайн',true):`<button class="toolBtn" onclick="go(13)">${icon('slider',17)}<span>Население</span></button>`}
 <button class="runAction" id="socExport" onclick="socExport()" disabled>${icon('export',17)} Выгрузить</button></div>`
}
function socHelp(){
 modal('Как читать результаты',`<div class="socBody"><h3>От декабря 2026 к 2076 году</h3>
 <p>Исходные жители, их навыки, жильё и счета приходят из выбранного расчёта. Далее семьи принимают решения ежегодно, а предприятия и банки ведут помесячные счета. Возраст внутри группы, родственные связи, структура холдингов и условия ипотеки заданы экспериментально. В 2026 году дополнительно оцениваем занятость других взрослых по возрастным данным ACS. После 65 лет неработающие получают пенсию.</p>
 <p>В начале считаем парой первых двух взрослых семьи с разницей в возрасте до 15 лет. При разводе дети остаются дома. Уехавший партнёр платит алименты из доступных денег. Дети без взрослых сохраняют отдельные счета под опекой родственника или штата. Остаток наследства после долгов и налога делится между известными живыми детьми. Старшему может перейти жильё с ипотекой в счёт его доли. Если получателя нет, остаток переходит в бюджет.</p>
 <p>Переезды через границу штата меняют состав жителей и объём денег в модели. Новая семья занимает свободный объект. После выезда семья больше не участвует в расчёте. Параметры семьи, миграции и начальных портфелей компаний можно менять в начальных условиях.</p>
 <h3>Конструктор</h3><p>Создайте общий пакет из каталога, задайте сроки и пороги по данным прошлого года. Повторные значения одного механизма разрешены в разные годы. Выплаты можно адресовать жителям выбранного района, арендаторам или собственникам. Для постепенного снижения задайте нижнюю и верхнюю границы месячного дохода. Нормы сохраняются в отдельный JSON.</p>
 <h3>Кто принимает решение</h3><p>Три вымышленные партии получают места пропорционально голосам по модельным районам. Каждые два года переизбираются Палата и часть Сената, раз в четыре года — губернатор. Голосование за проект проходит в год выборов до первого успеха. Для повышения налогов предусмотрен референдум. Судебное оспаривание и процедуры реальной кампании здесь не прогнозируются.</p>
 <p>Списки составляются из жителей соответствующих округов. На место кандидата влияют его планы, амбиции, навыки, опыт у власти и близость к позиции избирателей. Доказанная коррупция лишает должности. Внеочередная замена происходит в той же партии. Личная поддержка, мнение округа, партия, коалиция и лоббизм влияют на голос. Взятка меняет мнение только получателя в год выплаты.</p>
 <p>Депутаты выбирают одну инициативу в год из пяти заданных вариантов. По умолчанию голосование пробное. При включённом исполнении меняются и правила, и последующие решения избирателей и кандидатов. В этой модели все четыре ветки тогда включают самостоятельную работу парламента.</p>
 <p>Агитация финансируется из условных бюджетов организаций, отдельно от счетов семей. Доли ресурсов, идеология, интересы групп и отклик избирателей — допущения. Поддержка показывает среднюю склонность взрослых одобрить проект. Оценки по одному населению описывают один ход событий.</p>
 <h3>Что входит в сравнение</h3><p>«Без инициативы» сохраняет выборы и работу депутатов, исключая саму тему вашего проекта. «Только обсуждение» сохраняет политическую реакцию без исполнения. В двух других ветках проект вводится по графику или после успешного голосования. Во вкладке «Последствия» сравните даты и изменения по каждой паре.</p><p>Во всех ветках совпадают начальные условия и случайные события для одних и тех же людей. Суммы в долларах 2026 года. Заводы продолжают декабрьские счета, часть доходов семей поступает от внешних работодателей. Жильё, налоги на доходы жителей и наследство рассчитываются раз в год. При двух годах подряд с недоплатой основного долга жильё продаётся, семья становится арендатором. Бюджет начинается с результата 2026 года. Далее в него входят налог на доходы, выплаты, наследство, изъятия, штрафы и расходы контроля.</p><h3>Преступность и власть</h3><p>Доходы от имущественных преступлений, присвоения и взяток происходят из средств пострадавших семей, бюджета и жилищных компаний. Скрытые зарплаты уменьшают поступления в бюджет. Владельцы подрядчиков платят чиновникам из дивидендов. Приоритет в следующем году зависит от сохранения должности и наличия товара. Проверки требуют денег. Доказанное нарушение влечёт возврат средств и штраф в пределах денег семьи. Влияние взяток и обычный лоббизм учитываются отдельно. Частоты и поведенческие параметры экспериментальные.</p></div>`)
}

const socCopy=v=>JSON.parse(JSON.stringify(v))
const socStates={pending:'Ещё не началась',expired:'Срок истёк',inactive:'Не введена',unknown:'Нет наблюдения',active:'Действует',paused:'Условие не выполнено'}
function socDraft(mode){
 const s=socState
 if(s.loading||fixed)return
 if(mode==='empty')s.law={version:1,clauses:[{key:'child',value:null,start:2027}]}
 if(mode==='form'&&!s.law){
  if(!s.out?.proposal.law||s.dirty)return socRun(true,false,true)
  s.law=socCopy(s.out.proposal.law)
 }
 if(mode==='example')s.law={"version":1,"clauses":[{"key":"child","value":180,"start":2027,"end":2030,"below":6000,"taper":3600,"tenure":"tenant"},{"key":"child","value":120,"start":2031,"end":2035,"below":5500,"taper":3500},{"key":"crosscheck","value":85,"start":2027,"end":2036,"when":{"metric":"removed","op":"gte","value":1}},{"key":"audit","value":25,"start":2028,"end":2036,"when":{"metric":"budget","op":"gt","value":0}}]}
 s.editor=mode==='text'?'text':'form'
 s.error='';s.dirty=true;s.out=null;socView()
}
function socEdit(i,key,value){
 const s=socState,c=s.law.clauses[i]
 if(key==='procedure'){
  if(value==='file')c.applications={...s.catalog.applications}
  else delete c.applications
 }else if(key.startsWith('application.'))c.applications[key.slice(12)]=value
 else if(key==='start'&&value===null){c.start=null}
 else if(key==='key'){
  const {start,end,when}=c
  s.law.clauses[i]={key:value,value:null,start,end,when}
 }else if(key==='metric'){
  if(value)c.when={metric:value,op:'gte',value:0}
  else delete c.when
 }else if(key==='op'||key==='threshold')c.when[key==='op'?'op':'value']=value
 else if((value===null&&key!=='value')||value==='')delete c[key]
 else c[key]=value
 s.error='';socChanged()
 if(['key','metric','procedure'].includes(key))socView()
}
function socChangeList(i,action){
 const s=socState,rows=s.law.clauses
 if(action==='add'){
  const key=Object.keys(s.catalog.instruments).find(k=>!rows.some(r=>r.key===k))||'child'
  rows.push({key,value:null,start:2027})
 }else if(action==='copy'){
  const c=socCopy(rows[i])
  if(c.end&&c.end<2076){c.start=c.end+1;delete c.end}
  rows.splice(i+1,0,c)
 }else if(rows.length>1)rows.splice(i,1)
 s.dirty=true;s.error='';socView()
}
async function socImport(file){
 const s=socState
 if(!file||s.loading||fixed)return
 const ticket=s.ticket=(s.ticket||0)+1
 s.loading=true;s.error='';socView()
 try{
  if(file.size>48000)throw Error('Размер проекта превышает 48 КБ.')
  const law=JSON.parse(await file.text())
  const out=await request('society',{run:s.serial,law,preview:true})
  if(ticket!==s.ticket)return
  s.out=out;s.law=socCopy(out.proposal.law);s.catalog=out.catalog
  s.editor='form';s.dirty=false;s.tab='legal'
 }catch(e){if(ticket===s.ticket)s.error=e instanceof SyntaxError?'В файле нет корректного JSON.':e.message}
 finally{if(s.ticket===ticket){s.loading=false;if(page===23&&s===socState)socView()}}
}
function socLawFile(){
 saveText('PolicyLab-law.json',JSON.stringify(socState.out.proposal.law,null,2),'application/json')
}
function socLawFields(s){
 const cat=s.catalog
 const layout=Object.fromEntries(Object.entries(cat.instruments).map(([k,m])=>[k,m.label]))
 const metrics=Object.fromEntries(Object.entries(cat.metrics).map(([k,[name]])=>[k,name]))
 return `<div class="socClauses">${s.law.clauses.map((c,i)=>{
  const m=cat.instruments[c.key],when=c.when
  const label=t=>`Норма ${i+1} · ${esc(t)}`
  const field=(k,t,items,v=c[k])=>`<label>${esc(t)}<select aria-label="${label(t)}" onchange="socEdit(${i},'${k}',this.value)">${options(items,v??'')}</select></label>`
  const number=(k,t,min,max,step=1,v=c[k],hint='')=>`<label>${esc(t)}<input type="number" aria-label="${label(t)}" min="${min}" max="${max}" step="${step}" value="${v??''}" placeholder="${hint}" oninput="socEdit(${i},'${k}',this.value===''?null:Number(this.value))"></label>`
  const percent=when&&cat.metrics[when.metric][1]==='%'
  return `<section class="socClause"><div class="spread"><b>Норма ${i+1}</b><div class="wrap"><button class="link" aria-label="${label('Повторить')}" onclick="socChangeList(${i},'copy')">Повторить</button>
  <button class="link" aria-label="${label('Убрать')}" onclick="socChangeList(${i},'remove')" ${s.law.clauses.length===1?'disabled':''}>Убрать</button></div></div>
  <div class="socClauseRow">${field('key','Механизм',layout)}${number('value','Значение, '+m.unit,m.min,m.max,m.step,c.value,m.min+'–'+m.max)}
  ${number('start','С года',2027,2076,1,c.start??2027)}${number('end','По год включительно',2027,2076,1,c.end,'Без срока')}</div>
  ${m.benefit?`<div class="socClauseRow">${field('district','Район',{'':'Весь штат',...cat.districts})}${c.key==='rent_aid'?number('burden','Доля дохода, %',0,100,1,c.burden??30):field('tenure','Жильё',{'':'Любое',tenant:'В аренде',owner:'Собственное'})}${number('below','Доход ниже, $/мес.',1,1000000,1,c.below,'Без порога')}${number('taper','Снижать с, $/мес.',0,999999,1,c.taper,'Без снижения')}</div>
  <small>${c.key==='rent_aid'?'Лимит задаётся на семью арендаторов. Доля дохода определяет часть аренды, которую семья оплачивает сама. При снижении уменьшается лимит компенсации.':'При плавном снижении выплата уменьшается по прямой от полной суммы до нуля у порога дохода семьи.'}</small>`:''}
  ${c.key==='rent_aid'?`<div class="socClauseRow rentProcedure">${field('procedure','Порядок выплат',{auto:'Автоматически',file:'По заявлению'},c.applications?'file':'auto')}
  ${c.applications?`${number('application.takeup','Подают заявление, %',0,100,1,c.applications.takeup)}
  ${number('application.documents','Полный комплект, %',0,100,1,c.applications.documents)}
  ${number('application.delay','Ожидание, лет',0,10,1,c.applications.delay)}
  ${number('application.capacity','Проверок на 1 000 семей в год',0,1000,1,c.applications.capacity)}`:''}</div>
  ${c.applications?'<small>Одна открытая заявка на семью. Срок отсчитывается от подачи. Лимит зависит от исходного числа семей, округляем вниз. При нуле проверок очередь не движется.</small>':''}`:''}
  <div class="socClauseRow">${field('metric','Условие за прошлый год',{'':'Без условия',...metrics},when?.metric)}
  ${when?field('op','Сравнение',cat.operators,when.op)+number('threshold','Порог, '+cat.metrics[when.metric][1],when.metric==='budget'?-1e14:0,percent?100:1e14,percent ? .01 : 1,when.value):''}
  ${c.key==='cap'?number('phase','Срок продажи, лет',1,25,1,c.phase,'Из условий')+field('basis','Применять лимит',{company:'К каждой компании',controller:'К группе под общим контролем'},c.basis??'company'):''}</div></section>`
 }).join('')}</div>
 <div class="socClauseEnd"><button onclick="socChangeList(0,'add')">+ Добавить норму</button>
 <button onclick="socDraft('example')">Пример с выплатами и контролем</button>
 <button onclick="socRun(true)">Проверить</button><button class="primary" onclick="socRunOne()">${icon('play',15)} ${socMode()==='many'?'Один расчёт':'Рассчитать'}</button></div>`
}
function socClauseNotes(c,cat){
 const when=c.when
 return [(c.end?`${c.start??2027}–${c.end}`:`с ${c.start??2027} года без срока`),c.district&&esc(cat.districts[c.district]),
  c.key==='rent_aid'?'превышение над '+(c.burden??30)+'% дохода семьи':'',
  c.key==='rent_aid'?esc(rentProcedure(c)):'',
  c.tenure==='tenant'?'арендаторы':c.tenure==='owner'?'собственники':'',
  c.below&&'доход семьи ниже '+socCash(c.below)+'/мес.',c.taper!=null?'снижение с '+socCash(c.taper)+'/мес.':'',
  c.key==='cap'?(c.basis==='controller'?'общий контроль':'по каждой компании'):'',
  c.phase&&'на продажу '+c.phase+' '+socYears(c.phase),
  when&&`${esc(cat.metrics[when.metric][0])} ${cat.operators[when.op]} ${socNum(when.value,2)} ${esc(cat.metrics[when.metric][1])} за прошлый год`].filter(Boolean).join(' · ')
}
function socCapIndex(o){
 return o.paths.law.rows.findIndex(r=>r.politics.execution.some(e=>e.state==='active'&&o.proposal.law.clauses[e.index].key==='cap'))
}
function rentProcedure(c){
 const p=c.applications
 return p?`по заявлению · подают ${p.takeup}% · полные документы ${p.documents}% · ожидание от ${p.delay} г. · ${p.capacity} проверок на 1 000 семей в год`:'автоматически'
}
async function reliefPreset(filing=false){
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...foundationPreset,incomeLink:100,careMode:4,outlook:2,courtMode:2}
 s.editor='text';s.text=socExamples.find(([name])=>name===(filing?'Аренда по заявлению':'Компенсация аренды'))[1];s.law=null
 s.debateSettings=null;s.years=6;s.dirty=true;s.out=null;s.error='';s.open=false
 if(filing){
  if(!s.catalog)await socRun(true,false,true)
  if(!s.catalog||s.error)return
  s.editor='form';s.out=null;s.dirty=true
  s.law={version:1,clauses:[{key:'rent_aid',start:2027,burden:30,value:300,applications:{...s.catalog.applications,capacity:80}}]}
 }
 socView()
}
const rentStatuses={unfiled:'Не подали заявление',outside:'Нет права на выплату',waiting:'Ждут срока рассмотрения',
 backlog:'Ждут свободной проверки',contract:'Отказ · нет платной аренды',burden:'Отказ · нет превышения',
 target:'Отказ · нет права по условиям отбора',documents:'Отказ · неполные документы',approved:'Одобрено'}
function rentApplication(x){
 const v=x.application
 if(!v)return ''
 return socLine('Заявление',rentStatuses[v.status])+
  (v.filed?[
   socLine('Год подачи / первое рассмотрение возможно',v.filed+' / '+v.ready),
   socLine('Жильё при подаче → сейчас','№'+v.originalUnit+' → №'+v.unit),
   socLine('Годовой доход при подаче → сейчас',socCash(v.originalGross)+' → '+socCash(x.gross)),
   socLine('По формуле при подаче → сейчас',socCash(v.originalAmount)+' → '+socCash(v.potential))
  ].join(''):socLine('По формуле сейчас',socCash(v.potential)))
}
function rentOffice(r){
 const v=r.rentOffice
 if(!v)return ''
 const count=(label,n)=>socLine(label,socNum(n))
 const examples=fixed||socState.dirty||socState.loading||typeof lifeRun!=='function'?'':Object.entries(v.examples).map(([k,id])=>
  `<button onclick="lifeRun('inspect',${id})">${rentStatuses[k]} · №${id}</button>`).join('')
 return `<h3>Заявления за ${r.year} год</h3>
 <div class="socStats">
  ${socCard('Поступило',socNum(r.rentApplicants),'На начало года в очереди · '+socNum(v.opening))}
  ${socCard('Рассмотрено',socNum(r.rentReviewed),'Доступно проверок · '+socNum(v.capacity))}
  ${socCard('Одобрено',socNum(r.rentEligible),'Отказов · '+socNum(r.rentRefused))}
  ${socCard('Остались в очереди',socNum(r.rentWaiting),'Срок уже наступил · '+socNum(v.ready-r.rentReviewed))}
 </div>
 <div class="socGrid">
 <div class="socNorm"><h3>Кто ждёт и кто выбыл</h3>
 ${count('Подходят по условиям сейчас',r.rentQualified)}
 ${count('Подходят, но не подали',r.rentUnfiled)}
 ${count('Срок ещё не наступил',r.rentWaiting-v.ready+r.rentReviewed)}
 ${count('Срок наступил, проверок не хватило',v.ready-r.rentReviewed)}
 ${count('Закрыто при выбытии семей',r.rentDeparted)}
 ${count('Самая старая открытая заявка, лет',v.oldest)}</div>
 <div class="socNorm"><h3>Причины отказов</h3>
 ${count('Нет платной аренды',v.contract)}${count('Нет превышения',v.burden)}
 ${count('Не проходят отбор',v.target)}${count('Неполные документы',r.rentIncomplete)}
 <small>При нескольких причинах учитываем первую по этому списку.</small></div>
 <div class="socNorm"><h3>Что изменилось до решения</h3>
 ${count('Решений по заявкам прошлых лет',r.rentLate)}
 ${count('Изменился доход',r.rentIncomeChanged)}${count('Сменили жильё',r.rentUnitChanged)}
 ${count('Одобрили другую сумму',v.revised)}
 ${socLine('Среднее ожидание до решения, лет',r.rentReviewed?socNum(v.waitYears/r.rentReviewed,2):'—')}
 <small>Одна семья может сменить и доход, и жильё.</small></div>
 <div class="socNorm"><h3>По формуле в этом году</h3>
 ${socLine('Все подходящие семьи',socCash(r.rentPotential))}
 ${socLine('Без заявления',socCash(v.unfiledAmount))}
 ${socLine('В очереди',socCash(v.waitingAmount))}
 ${socLine('Без полного комплекта',socCash(v.incompleteAmount))}
 ${socLine('Одобрено до проверки бюджета',socCash(r.rentClaim))}</div>
 </div>
 <p>Проверяем самые старые из готовых заявок. При равной дате порядок задаёт жеребьёвка. Решение даёт выплату только на текущий год. За время ожидания долг не копится. После решения в следующем году можно обратиться снова.</p>
 ${examples?`<div class="socExamples">${examples}</div>`:''}`
}
function rentBreakdown(r){
 const a=r.rentAssessment
 if(!a)return ''
 const gap=a.gap
 const parts=[
  ['Выплачено',r.rentAid],
  ['Сокращено бюджетом',r.rentDenied],
  ...(r.rentOffice?[['Без заявки, в очереди или с неполными документами',r.rentPotential-r.rentClaim]]:[]),
  ['Сверх лимита или вне условий',gap-(r.rentPotential??r.rentClaim)]
 ]
 const selected=socState.lifeUseID?r.inspected?.rentAid:r.profile?.rentAid
 const examples=[selected,a.example].filter((v,j,all)=>v&&(!j||v.home!==all[0]?.home))
 const family=x=>{
  const label=x.home===selected?.home?'Выбранная семья':'Пример с наибольшим начислением'
  const why=x.application&&!['approved','outside'].includes(x.application.status)?rentStatuses[x.application.status]:!x.tenant?'Нет договора платной аренды':!x.gap?'Нет превышения в целых долларах':!x.ceiling?'Не проходит отбор или лимит снижен до нуля':x.paid<x.claim?'Бюджет сократил выплату':x.claim<x.gap?'Сработал лимит выплаты':'Превышение покрыто полностью'
  return `<div class="socNorm"><h3>${label} №${x.home}</h3>
   ${socLine('Аренда по договору за год',socCash(x.annual))}
   ${socLine('Годовой доход до налогов',socCash(x.gross))}
   ${socLine('Превышение над '+x.share+'% дохода',socCash(x.gap))}
   ${x.tenant?socLine('Годовой лимит после отбора',socCash(x.ceiling)):''}
   ${rentApplication(x)}
   ${socLine('Начислено / выплачено',socCash(x.claim)+' / '+socCash(x.paid))}
   <small>${why}</small>
   ${fixed||socState.dirty||typeof lifeRun!=='function'?'':`<div><button class="link" onclick="lifeRun('inspect',${x.home})">Бюджет семьи №${x.home} по годам →</button></div>`}</div>`
 }
 return `<div class="socStats">
  ${socCard('Платят аренду',socNum(a.tenants),'До сделок с жильём')}
  ${socCard('Сверх '+a.share+'% дохода',socNum(a.burdened),'По договору за год')}
  ${socCard('Получили выплату',socNum(r.rentFunded),'Из '+socNum(r.rentEligible)+' семей с начислением')}
  ${socCard('Полное покрытие',socNum(r.rentCovered),'Превышение погашено целиком')}
 </div>
 <div class="rentSplit">
  ${socLine('Превышение у всех арендаторов',socCash(gap))}
  ${gap?`<div class="rentBar" aria-hidden="true">${parts.map(([,v])=>`<span style="width:${100*v/gap}%"></span>`).join('')}</div>`:''}
  ${parts.map(([name,v])=>socLine(name,socCash(v)+(gap?' · '+socNum(100*v/gap,1)+'%':''))).join('')}
 </div>
 <p>Платим один раз на семью. Из годовой аренды вычитаем ${a.share}% дохода до налогов и округляем превышение вниз до целых долларов. До отбора годовой лимит равен ${socCash(a.maximum)}. Семья получает деньги до покупок жилья. Договор и последующие расходы могут измениться.</p>
 ${rentOffice(r)}
 <div class="socGrid">${examples.map(family).join('')}</div>`
}
function rentTimeline(rows){
 if(!rows.some(r=>r.rentOffice))return ''
 const history=rows.slice(1).map((r,i)=>{
  if(!r.rentOffice&&!r.rentCancelled)return ''
  const ready=r.rentOffice?r.rentOffice.ready-r.rentReviewed:0
  return socRow([`<button class="link" onclick="socYear(${i+1})">${r.year}</button>`,
   ...[rows[i].rentWaiting||0,r.rentApplicants,r.rentDeparted,r.rentCancelled,r.rentReviewed,
       r.rentRefused,r.rentWaiting,ready].map(n=>socNum(n))])
 }).join('')
 return `<details class="rentHistory"><summary>Движение очереди по годам</summary>
 ${table(['Год','На начало','Заявок','Выбыло','Отменено','Решений','Из них отказов','На конец','Из них пора проверить'],history)}
 <small>К очереди на начало года прибавляем новые заявки. Вычитаем выбытия, отмены и все решения, включая отказы. Остаток переходит в следующий год.</small></details>`
}
function rentPanel(o,i){
 const s=socState,r=o.paths[s.track].rows[i]
 const compare=Object.entries(socBranches).map(([k,label])=>{
  const v=o.paths[k].rows[i]
  return socRow([label,v.rentAssessment?'Действует':'—',socNum(v.rentFunded),socCash(v.rentAid),socNum(v.stressed),socCash(v.budget)])
 }).join('')
 const article=o.proposal.law.clauses[0],ceiling=article.value===300?600:300
 const actions=fixed||s.dirty||s.loading||typeof repEnter!=='function'||repWorking()||repState.busy||o.proposal.law.clauses.length!==1?'':`<div class="socExamples">
 <button onclick="rentCompare('ceiling')">Сравнить ${socCash(article.value)} и ${socCash(ceiling)}</button>
 <button onclick="rentCompare('targeting')">Сравнить ${article.below?'без отбора':'с отбором'} по доходу</button>
 <button onclick="rentCompare('procedure')">Сравнить ${article.applications?'с автоматической выплатой':'с подачей заявления'}</button></div>
 <small>В серии А — текущий проект, Б — изменённая копия в конструкторе. ${article.applications?'Автоматическая выплата убирает очередь.':'Для заявлений по умолчанию доступно 150 проверок на 1 000 семей в год.'} ${article.below?'При отмене отбора убираем оба порога дохода.':'При отборе лимит снижается с дохода $2 500 до нуля при $4 500 в месяц.'}</small>`
 return `<section class="card"><div class="spread"><h2>Компенсация аренды · ${r.year}</h2>
 <button onclick="rentFile()">Все ветки · CSV</button></div>
 ${r.rentCancelled?`<p>Закрыто заявок при остановке программы или переходе на автоматические выплаты · ${socNum(r.rentCancelled)}</p>`:''}
 ${r.rentAssessment?rentBreakdown(r):'<p>В выбранной ветке за этот год компенсация не начисляется. Срок и статус нормы указаны в календаре.</p>'}
 ${rentTimeline(o.paths[s.track].rows)}
 ${table(['Ветка','Норма','Получили, семей','Выплачено, $','С недоплатой','Бюджет, $'],compare)}
 <small>Недоплата учитывает все обязательные расходы семьи. Получение компенсации не гарантирует, что семья закроет все счета.</small>
 ${actions}</section>`
}
const rentApplicationTotals=['rentApplicants','rentReviewed','rentRefused','rentWaiting','rentUnfiled','rentPotential','rentQualified','rentDeparted','rentCancelled','rentLate','rentIncomeChanged','rentUnitChanged','rentIncomplete']
const rentOfficeFields=['opening','capacity','ready','contract','burden','target','revised','waitYears','oldest','waitingAmount','unfiledAmount','incompleteAmount']
function rentFile(){
 const o=socState.out
 const rows=[['path','year','active','share','maximum','tenants','burdened','gap','rentEligible','rentFunded','rentClaim','rentAid','rentDenied','rentCovered','stressed','budget',...rentApplicationTotals,...rentOfficeFields,'takeup','delay','checksPer1000','documents']]
 for(const [path,panel] of Object.entries(o.paths))for(const r of panel.rows.slice(1)){
  const a=r.rentAssessment
  const v=r.rentOffice,p=v?.policy
  rows.push([path,r.year,!!a,a?.share,a?.maximum,a?.tenants,a?.burdened,a?.gap,r.rentEligible,r.rentFunded,r.rentClaim,r.rentAid,r.rentDenied,r.rentCovered,r.stressed,r.budget,
   ...rentApplicationTotals.map(k=>r[k]),...rentOfficeFields.map(k=>v?.[k]),p?.takeup,p?.delay,p?.capacity,p?.documents])
 }
 saveText('PolicyLab-037-rent.csv',rows.map(r=>r.join(',')).join('\r\n'),'text/csv')
}
async function rentCompare(key){
 const s=socState
 if(fixed||s.loading||s.dirty||repState.busy||repWorking())return
 s.law=socCopy(s.out.proposal.law)
 s.editor='form'
 repPin('laws')
 const c=s.law.clauses[0]
 if(key==='procedure'){
  if(c.applications)delete c.applications
  else c.applications={...s.catalog.applications}
 }else if(key==='ceiling')c.value=c.value===300?600:300
 else if(c.below){delete c.below;delete c.taper}
 else{c.below=4500;c.taper=2500}
 s.dirty=true;s.out=null;s.error='';s.open=false
 await repEnter('many')
}
function socSchedule(o,i){
 const s=socState,path=o.paths[s.track],rows=path.rows,r=rows[i],clauses=o.proposal.law.clauses,cat=o.catalog
 if(s.track==='absent')return `<div class="spread socSub"><h2>Исполнение закона · ${r.year}</h2>${socTrack()}</div><section class="card"><h2>Проект не выдвигали</h2><p>Его нормы не обсуждаются и не занимают место в повестке. Депутатские инициативы доступны на общих условиях.</p>${socGoto('parliament',i,'К работе парламента')}</section>`
 const current=r.politics.execution
 const first=o.paths.voted.firstApplied
 const entry=(c,j)=>{
  const x=current[j],m=cat.instruments[c.key],a=x.state==='active'?r.benefits?.[c.key]:null
  const obs=x.observed==null?'—':socNum(x.observed,4)+' '+esc(cat.metrics[c.when.metric][1])
  return `<div class="socNorm"><div class="spread"><h3>${j+1}. ${esc(m.label)} · ${socNum(c.value,2)} ${esc(m.unit)}</h3><span class="${x.state==='active'?'socTag':'socPending'}">${socStates[x.state]}</span></div>
   <p>${socClauseNotes(c,cat)}</p>
   ${c.when?socLine('Наблюдение за '+(r.year-1)+' год',obs):''}
   ${a?socLine('Жителей / семей с начислением',socNum(a.people)+' / '+socNum(a.homes))+socLine('Получили деньги, семей',socNum(a.fundedHomes))+socLine('Начислено / выплачено за год',socCash(a.requested)+' / '+socCash(a.amount)):''}
   ${x.state==='active'&&c.key==='cap'?socLine('Выставлено / осталось без сделки',socNum(r.forced)+' / '+socNum(r.unsold)):''}
   <div class="socCalendar">${rows.slice(1).map((v,n)=>{
    const state=v.politics.execution[j].state
    return `<button aria-pressed="${v.year===r.year}" title="${v.year} · ${socStates[state]}" aria-label="Норма ${j+1} · ${v.year} · ${socStates[state]}" class="${state}" onclick="socYear(${n+1})">${v.year}</button>`
   }).join('')}</div></div>`
 }
 return `<div class="spread socSub"><h2>Исполнение закона · ${r.year}</h2>${socTrack()}</div>
 <div class="socStats">${socCard('Активные нормы',current.filter(x=>x.state==='active').length+' из '+clauses.length,socBranches[s.track])}
 ${socCard('Первое применение',path.firstApplied??'—','В выбранной ветке')}
 ${socCard('После голосования',first??'—',o.effective?'Одобрено для введения с '+o.effective:'Проект не принят')}
 ${socCard('Бюджет, $',socCompact(r.budget),'На конец года')}</div>
 ${clauses.some(c=>c.key==='rent_aid')?rentPanel(o,i):''}
 <section class="card"><div class="spread"><h2>Календарь норм</h2>${socGoto('legal',i,'Правовая карта')}</div>
 <p>Зелёный год означает применение нормы, янтарный — паузу из-за условия или отсутствия наблюдения. Серые годы вне срока или без введения закона. Выберите год, чтобы увидеть расчёт.</p>
 ${clauses.map(entry).join('')}
 <p>Все нормы проходят одно голосование. По каждому механизму избиратели оценивают текущую или ближайшую ставку. Условия проверяются заново в начале года по завершённому предыдущему году. Суммы адресных выплат рассчитываются по доходам текущего года до продаж жилья.</p></section>`
}
function socExecutionFile(){
 const o=socState.out
 const data=Object.entries(o.paths).flatMap(([path,d])=>d.rows.flatMap(r=>r.politics.execution.map(x=>{
  const c=o.proposal.law.clauses[x.index],a=x.state==='active'?r.benefits?.[c.key]:null
  return [path,r.year,x.index+1,c.key,c.value,x.state,c.when?.metric,c.when?.op,c.when?.value,x.observed,a?.people,a?.homes,a?.amount].join(',')
 })))
 saveText('PolicyLab-execution.csv',['path,year,clause,key,value,status,metric,op,threshold,observed,people,homes,amount',...data].join('\r\n'),'text/csv')
}

function socFromWriter(){
 const s=socInit()
 s.editor='text';s.text=proposalInput||socExamples[0][1];s.dirty=true;s.out=null;s.error='';s.loading=false
 s.ticket=(s.ticket||0)+1
 go(23);socRun(true)
}
function socMonthly(){
 proposalInput=socState.text;pendingText=true;formulaEdit=false;designMode='text';preparedCopy=null;go(8)
}
function socChoose(i){
 const s=socInit()
 s.editor='text';s.text=socExamples[i][1];s.dirty=true;s.out=null;s.error='';s.index=0;s.tab='election'
 socView();socRun(true)
}
function socChanged(){
 let s=socInit();s.dirty=true;s.error=''
 $('#socResults').innerHTML='<p class="socWait">Условия изменены. Проверьте проект или запустите расчёт.</p>'
 if($('#socExport'))$('#socExport').disabled=true
}
const socMode=()=>typeof repNav==='function'?repState.view:'one'
function socRunOne(){
 if(typeof repNav==='function')repState.view='one'
 return socRun()
}
async function socRun(preview=false,parliament=false,convert=false,stress=false,inspect=null){
 const s=socInit()
 if(s.loading||fixed)return
 s.ticket=(s.ticket||0)+1
 const ticket=s.ticket,position=[s.track,s.index]
 s.loading=true;s.error='';s.dirty=false;s.out=null;s.open=false
 socView()
 try{
  const out=await request('society',{run:s.serial,...(s.editor==='form'?{law:s.law}:{text:s.text}),years:s.years,follow:s.follow,branch:s.branch,channels:s.channels,conditions:s.conditions,preview,...(inspect?{inspect}:{})})
  if(ticket!==s.ticket)return
  s.out=out;s.catalog=out.catalog
  if(out.stressStudy)s.stress=out.stressStudy
  if(convert&&out.proposal.law){s.law=socCopy(out.proposal.law);s.editor='form'}
  const production=out.proposal.terms.some(t=>['business','hiring','sharing','wage'].includes(t.key))
  const shadow=out.proposal.terms.some(term=>['crosscheck','debar'].includes(term.key))
  const justice=out.proposal.terms.some(term=>['oversight','audit','fine','ban'].includes(term.key))
  s.tab=out.paths?(shadow?'shadow':justice?'justice':production?'production':'election'):'legal';s.index=out.paths&&(shadow||justice||production)?Math.min(s.years,out.proposal.start-2026):0;s.track='law';s.month=1
  if(out.paths&&stress){
   s.tab='audit';s.track='law';s.index=1
  }else if(out.paths&&s.editor==='form'&&!parliament){
   s.tab='execution';s.index=Math.min(s.years,out.proposal.start-2026)
  }else if(out.paths&&(parliament||s.conditions.agenda)){
   s.tab='parliament';s.track=parliament?position[0]:'voted';s.index=parliament?Math.min(position[1],s.years):0
  }
  if(out.paths&&s.conditions.auction&&!parliament&&!stress){s.tab='titles';s.index=s.years}
  if(out.paths&&(s.conditions.hiringCycle||s.conditions.funding)&&!parliament&&!stress&&!s.conditions.auction){s.tab='work';s.index=1}
  if(out.paths&&!parliament&&!stress&&typeof crisisView==='function'&&crisisActive(s.conditions)){
   s.tab='crisis';s.index=Math.min(s.years,s.conditions.shockYear-2026)
   s.crisisPage=(s.conditions.planning&&!s.conditions.shockDepth&&s.conditions.rollover===100)?1:0
  }
  if(out.paths&&!parliament&&!stress&&typeof walletView==='function'&&(s.conditions.accountLimit||s.conditions.planning===2)){
   s.tab='wallets';s.walletPage=s.conditions.accountLimit?0:2
   s.index=s.conditions.accountLimit&&(s.conditions.shockDepth||s.conditions.rollover<100)?Math.min(s.years,s.conditions.shockYear-2026):1
  }
  if(out.paths&&!parliament&&!stress&&typeof lifeView==='function'&&(s.conditions.timeHours||(s.conditions.accountLimit&&s.conditions.depositYears>1))){
   s.tab='life';s.lifePage=s.conditions.timeHours?1:2;s.index=Math.min(2,s.years)
  }
  if(out.paths&&!parliament&&!stress&&typeof recoveryView==='function'&&recoveryActive(s.conditions)){
   s.tab='recovery';s.recoveryPage=s.conditions.timeHours&&(s.conditions.nurseryHours||s.conditions.nannyHours)?0:s.conditions.courseScale&&s.conditions.timeHours?1:2
   s.index=s.recoveryPage===2?recoveryBankYear(out.paths[s.track].rows):Math.min(2,s.years)
  }
  if(out.paths&&!parliament&&!stress&&!inspect&&typeof foundationView==='function'&&foundationActive(s.conditions)){
   s.tab='foundation';s.track='law';s.index=1
  }
  if(out.paths&&!parliament&&!stress&&!inspect&&s.conditions.incomeLink){
   s.tab='handoff';s.track='law';s.index=1
  }
  if(out.paths&&!parliament&&!stress&&!inspect&&s.conditions.careMode){
   s.tab='recovery';s.recoveryPage=0;s.track='absent';s.index=1
  }
  if(out.paths&&!parliament&&!stress&&!inspect){
   s.planMetric='learnedChoices'
   s.crimeMetric='illegalNet'
   s.debateKind='repeat';s.debatePositions=false;s.debatePerson=null
   if(out.proposal.terms.some(t=>t.key==='rent_aid')&&s.debateSettings!==s.conditions){
    s.tab='execution';s.track='law'
    const first=out.paths.law.rows.findIndex(v=>v.rentAssessment)
    s.index=first>0?first:Math.min(s.years,Math.min(...out.proposal.law.clauses.filter(c=>c.key==='rent_aid').map(c=>c.start??2027))-2026)
   }else if(s.debateSettings===s.conditions){
    s.tab='debate';s.track='voted';s.index=(out.debate[0]?.year||2026)-2026
   }else if(s.conditions.courtMode){
    s.tab='justice';s.track='absent';s.index=Math.min(s.conditions.courtMode===2?3:2,s.years);s.crimeMetric='finalCases'
   }else if(s.conditions.outlook&&s.conditions.timeHours){
    s.tab='choice';s.track='absent';s.index=Math.min(2,s.years);s.planMetric='reconsidered'
   }
  }
  s.lifePick='focus';s.lifeUseID=!!inspect
  s.titleUnit=null;s.titleFirm=null;s.titleKind='all';s.titlePage=0
  s.member=null;s.division='initiative'
  s.dealType='all';s.deal=0;s.shadowMetric=out.proposal.rules.crosscheck!=null?'payrollTax':'favoredOrders'
  s.productionMetric=({business:'corporateTax',sharing:'profitSharing',hiring:'newFirms'})[out.proposal.terms[0]?.key]||'domesticJobs'
  s.field=({campaign:'campaign',income:'budget',child:'budget',dividend:'budget',senior:'budget',inherit:'budget',rent_growth:'stressed',rent_aid:'stressed',wage:'employees'})[out.proposal.terms[0]?.key]||'owners'
 }catch(e){if(ticket===s.ticket)s.error=e.message}
 finally{if(s.ticket===ticket){s.loading=false;if(page===23&&s===socState)socView()}}
}
function socView(){
 const s=socInit()
 if(!fixed&&!s.out&&!s.loading&&!s.error&&!s.dirty)return socRun()
 const locked=s.loading?'disabled':'',last=2026+s.years
 const saved=fixed?'Сохранённый расчёт':'Годовая модель'
 const editor=fixed?`<section class="card socComposer"><strong>${esc(s.text)}</strong><p>Для нового предложения запустите локальное приложение.</p></section>`:
 `<section class="card socComposer"><fieldset ${locked}>
 <div class="socMode"><button aria-pressed="${s.editor==='text'}" onclick="if(socState.editor!=='text')socDraft('text')">Текст закона</button>
 <button aria-pressed="${s.editor==='form'}" onclick="if(socState.editor!=='form')socDraft('form')">Конструктор</button>
 ${s.editor==='text'&&s.law?'<button class="link" onclick="socRun(true,false,true)">Перенести текст в конструктор</button>':''}
 ${s.editor==='text'&&!s.law&&s.catalog&&!s.out?.proposal.ready?'<button class="link" onclick="socDraft(\'empty\')">Начать с нуля</button>':''}
 <button class="link" onclick="document.getElementById('socLoadLaw').click()">Загрузить JSON</button>
 <input hidden type="file" id="socLoadLaw" accept=".json,application/json" onchange="socImport(this.files[0])"></div>
 ${s.editor==='form'?socLawFields(s):`<div class="socCompose"><textarea id="socInput" rows="2" maxlength="2000" aria-label="Текст проекта" oninput="socState.text=this.value;socChanged()">${esc(s.text)}</textarea>
 <button onclick="socRun(true)">Проверить</button><button class="primary" onclick="socRunOne()">${icon('play',15)} ${socMode()==='many'?'Один расчёт':'Рассчитать'}</button></div>
 <div class="socExamples"><span>Примеры</span>${socExamples.map(([name,t],i)=>`<button aria-pressed="${s.text===t}" onclick="socChoose(${i})">${name}</button>`).join('')}</div>`}
 <details ${s.open?'open':''} ontoggle="if(socState)socState.open=this.open"><summary>Условия · ${s.years} ${socYears(s.years)} · Семья №${s.follow} · Каналы влияния ${Object.values(s.channels).filter(Boolean).length} из 4</summary>
 <div class="socSettings"><label>Лет после 2026<input aria-label="Срок в годах" type="number" min="1" max="50" value="${s.years}" onchange="socState.years=Number(this.value);socChanged()"></label>
 <label>Семья в начале расчёта<input aria-label="Номер семьи" type="number" min="1" max="${run.config.households}" value="${s.follow}" onchange="socState.follow=Number(this.value);socChanged()"></label>
 <label>Баланс на декабрь<select onchange="socState.branch=Number(this.value);socChanged()">${options(hasLaw()?{0:'Исходные правила',1:'После поправок 2026'}:{0:'Исходные правила'},s.branch)}</select></label></div>
 <div class="wrap">${Object.entries(socChannels).map(([k,label])=>`<label><input type="checkbox" ${s.channels[k]?'checked':''} onchange="socState.channels['${k}']=this.checked;socChanged()"> ${label}</label>`).join('')}</div>${socParameters(s)}</details>
 </fieldset></section>`
 $('#stage').innerHTML=`<div class="socBody" lang="ru"><div class="spread socHeading"><div><div class="eyebrow">${esc(s.out?.scope?.name||'Colorado')} · PolicyLab ${typeof repNav==='function'?(typeof foundationView==='function'?'0.37':typeof recoveryView==='function'?'0.29':typeof lifeView==='function'?'0.28':typeof walletView==='function'?'0.27':typeof crisisView==='function'?'0.26':typeof workView==='function'?'0.25':typeof titleView==='function'?'0.24':'0.23'):'· Перезапустите сервер для новых функций'}</div><h1>Общество и законы</h1></div>
 <div class="socCaption"><b>${socNum(run.config.households)} семей · seed ${run.config.seed}</b><small>${saved} · 2026–${last}</small></div></div>
 ${typeof repNav==='function'?repNav():''}${socMode()==='history'||(fixed&&socMode()==='many')?'':editor}
 <div id="repPane"></div><div id="socResults" aria-live="polite"></div></div>`
 socRender()
 if(typeof repPaint==='function')repPaint()
}
function socTab(tab){
 const s=socState
 if(['work','crisis','wallets','life','recovery','foundation'].includes(tab)&&!s.index)s.index=1
 if(tab==='titles'&&!s.index)s.index=s.years
 if(['execution','audit','effects','families','shadow','justice','market','production','choice'].includes(tab)&&!s.index)s.index=tab==='families'?s.years:1
 if(tab==='debate'){
  s.track='voted'
  const rounds=s.out.debate||[]
  if(!rounds.some(r=>r.year===s.index+2026))s.index=(rounds[0]?.year||2026)-2026
 }
 if(tab==='parliament'&&['election','power'].includes(s.tab)){s.track='voted';s.division='yes';s.member=null}
 s.tab=tab;socRender()
}
function socYear(index){
 socState.index=Math.max(0,Math.min(socState.years,+index));socRender()
}
function socRender(){
 const s=socState,o=s.out
 const root=$('#socResults')
 root.hidden=socMode()==='history'||(socMode()==='many'&&!s.error&&(!o||!!o.paths||s.dirty))
 if($('#socExport'))$('#socExport').disabled=!o||s.dirty||socMode()!=='one'
 if(s.loading){root.innerHTML=`<div class="socWait"><span></span> Проверяем проект и готовим сравнение…</div>`;return}
 if(s.error){root.innerHTML=`<div role="alert" class="note warn">${esc(s.error)}</div>`;return}
 if(!o||s.dirty){root.innerHTML='<div class="socWait">Изменения ожидают расчёта.</div>';return}
 if(!o.paths){root.innerHTML=socLegal(o.proposal,true);return}
 const i=s.index,year=i+2026,last=s.years
 const tabs=Object.entries(socViews).filter(([k])=>k!=='study'||o.study).map(([k,name])=>`<button aria-pressed="${s.tab===k}" onclick="socTab('${k}')">${name}</button>`).join('')
 const line=`<div class="socYears"><b>${year}</b><button aria-label="Предыдущий год" onclick="socYear(${i-1})" ${!i?'disabled':''}>‹</button>
 <input type="range" min="0" max="${last}" step="1" value="${i}" aria-label="Год сравнения" oninput="this.parentElement.firstElementChild.textContent=2026+Number(this.value)" onchange="socYear(this.value)">
 <button aria-label="Следующий год" onclick="socYear(${i+1})" ${i===last?'disabled':''}>›</button>
 <select aria-label="Выбрать год" onchange="socYear(this.value)">${Array.from({length:last+1},(_,x)=>`<option value="${x}" ${i===x?'selected':''}>${2026+x}${o.paths.voted.rows[x].politics.vote?' · решение по проекту':''}</option>`).join('')}</select></div>`
 const views={...(typeof foundationView==='function'?{foundation:foundationView}:{}),...(typeof recoveryView==='function'?{recovery:recoveryView}:{}),...(typeof lifeView==='function'?{life:lifeView}:{}),...(typeof walletView==='function'?{wallets:walletView}:{}),...(typeof crisisView==='function'?{crisis:crisisView}:{}),...(typeof workView==='function'?{work:workView}:{}),...(typeof titleView==='function'?{titles:titleView,handoff:incomeView}:{}),execution:socSchedule,audit:socAudit,choice:socDecisions,production:socIndustry,election:socElection,parliament:socParliament,debate:socDebate,power:socPower,shadow:socShadow,justice:socJustice,market:socMarket,effects:socEffects,families:socFamilies,study:socStudy,legal:()=>socLegal(o.proposal,false)}
 root.innerHTML=`<div class="socTabs">${tabs}</div>${['study','legal','handoff','debate'].includes(s.tab)||s.tab==='recovery'&&recoveryCurrent(o)===3?'':line}${views[s.tab](o,i)}<p class="socFoot">Синтетическое население и вымышленные участники · <button class="link" onclick="socHelp()">Допущения и ограничения</button></p>`
}
function socLegal(p,preview){
 return `<section class="card"><div class="spread"><h2>${p.ready?'Как будет исполнен проект':'Расчёт недоступен'}</h2>
 ${preview&&p.ready?'<button class="primary" onclick="socRunOne()">Рассчитать последствия →</button>':''}</div>
 ${p.gaps.length?`<div class="note warn"><b>Проект целиком остановлен.</b>${p.gaps.map(g=>`<p>«${esc(g.clause)}» — ${esc(g.reason)}</p>`).join('')}${p.needs.length?`<p>Близкие механизмы · ${p.needs.map(esc).join(', ')}</p>`:''}</div>`:''}
 ${p.monthly?.length?`<p>В годовой модели этого механизма нет. Близкие правила в <button class="link" onclick="socMonthly()">редакторе 2026 года</button> · ${p.monthly.map(esc).join(", ")}.</p>`:""}${p.terms.map((t,i)=>`<div class="socRule"><h3>${esc(t.label)} · ${socNum(t.value/((['rent_growth','income','inherit','wage','business','sharing'].includes(t.key))?100:1),2)} ${esc(t.unit)}</h3><p>${esc(t.mechanism)}</p>${p.structured?`<small>${socClauseNotes(p.law.clauses[i],socState.catalog)}</small>`:''}</div>`).join('')}
 ${p.ready?`<p><b>${p.package?'Пакет мер':'Предложение'}</b> · с ${p.start} года${p.end?' по '+p.end+' включительно':''}. При более позднем одобрении — с января следующего года.</p>
 ${p.modifiers.phase?`<p>Срок продажи излишков · ${p.modifiers.phase} ${socYears(p.modifiers.phase)}.</p>`:''}
 ${p.terms.filter(t=>p.modifiers[t.key+'_below']).map(t=>`<p>${esc(t.label)} · если месячный доход семьи строго меньше ${socCash(p.modifiers[t.key+'_below'])}.</p>`).join('')}`:''}
 ${p.groups.length?`<p><b>Кого затронет</b> · ${p.groups.map(esc).join(', ')}</p>`:'<p>Нельзя надёжно определить участников и прогноз последствий.</p>'}
 ${p.ready?`<p>Комитет → Палата → Сенат → ${p.ballot?'референдум':'губернатор или преодоление вето'}. Это модель процедуры. Правовые риски требуют отдельной проверки.</p>`:''}</section>
 <section class="card"><h2>Положения для проверки</h2><p>Связи найдены по теме и механизму в <a href="${esc(p.archive)}" target="_blank" rel="noopener">архиве Колорадо за 2026 год</a>. Это ориентиры для чтения. Они не подтверждают законность предложения или наличие такого запрета.</p>
 ${p.sources.map((v,i)=>`<div class="socSource"><button class="link" onclick="socSource(${i})">${esc(v.ref)} ↗</button><div><b>${esc(v.reason)}</b><small>${esc(v.title)}</small></div></div>`).join('')}</section>`
}
async function socSource(i){
 const v=socState.out.proposal.sources[i]
 try{
  const text=v.excerpt||(await request('law?id='+v.id)).body
  modal(v.ref,`<p>${esc(v.reason)} · <a target="_blank" rel="noopener" href="${esc(v.url)}">Оригинал ↗</a></p>${v.excerpt?'<p>Начало раздела из сохранённого архива.</p>':''}<pre>${esc(text)}</pre>`)
 }catch(e){toast(e.message)}
}

function socCycle(o,i){
 const rows=o.paths.voted.rows.slice(0,i+1)
 return rows.findLast(r=>r.politics.vote).politics
}
const socParty=(o,n)=>`<span class="socParty" style="--party:${socColors[n]}">${o.parties[n]}</span>`
const socGoto=(tab,i,label)=>`<button class="link" onclick="socState.index=${i};socTab('${tab}')">${label} →</button>`
function socOutcome(o){
 const last=o.scope.years+2026
 if(o.proposal.structured&&o.effective)return o.paths.voted.firstApplied?'Первое применение в '+o.paths.voted.firstApplied:'Одобрен, применения пока нет'
 if(o.effective&&o.proposal.end&&o.proposal.end<last)return 'Действовал с '+o.effective+' по '+o.proposal.end
 return o.effective?o.effective>last?'Вступит в силу в '+o.effective:'Действует с '+o.effective:'Не принят'
}
function socElection(o,i){
 const v=o.paths.voted.rows[i].politics,r=socCycle(o,i),c=r.checks.at(-1)
 const verdict=r.passed?'Проект принят':'Проект отклонён'
 const control=v.alliance.map(k=>o.parties[k]).join(' + ')
 const capYear=socCapIndex(o),cap=capYear>=0
 const instant=o.paths.law.rows[cap?capYear:Math.min(o.scope.years,o.proposal.start-2026)]
 const leg=o.paths.voted.rows.findLast(row=>row.politics.vote).year
 const chamber=(title,counts)=>`<div class="socChamber"><div class="spread"><b>${title}</b><small>${counts.reduce((x,y)=>x+y,0)} мест</small></div>
 <div class="socChairs">${counts.map((n,k)=>n?`<span style="flex:${n};background:${socColors[k]}">${n}</span>`:'').join('')}</div></div>`
 return `<section class="socGrid">
 <div class="card socVote"><div class="spread"><span class="eyebrow">Решение · ${r.year}</span><span class="socSignal ${r.passed?'good':''}">${verdict}</span></div>
 <h2>${r.passed?'Одобрение получено':c.name==='Комитет'?'Комитет остановил проект':'Недостаточно голосов · '+c.name}</h2>
 <p>${c.name==='Подпись губернатора'?'Решение губернатора':`${c.value} за · необходимо ${c.need}`} · Поддержка взрослых ${socNum(r.support,1)}%</p>
 <div class="socSteps">${r.checks.map(q=>`<div class="${q.ok?'ok':'no'}"><b>${q.ok?'✓':'×'}</b><span>${esc(q.name)}</span><strong>${q.name==='Подпись губернатора'?(q.ok?'Подписано':'Вето'):socNum(q.value)+' за при пороге '+socNum(q.need)}</strong></div>`).join('')}</div>
 <div class="socEnd"><b>Итог к ${2026+o.scope.years} году · ${socOutcome(o).toLowerCase()}</b>${socGoto('power',r.year-2026,'Кто повлиял')}</div>
 </div>
 <div class="card"><div class="spread"><h2>Расстановка сил</h2><small>${v.year}</small></div>
 <p>Губернатор · ${socParty(o,v.governor)}</p>
 ${chamber('Палата',v.house)}${chamber('Сенат',v.senate)}
 <div class="socKey">${o.parties.map((_,k)=>socParty(o,k)).join('')}</div>
 ${socLine('Коалиция',control)}
 ${socLine('Поимённые позиции',socGoto('parliament',i,'Парламент · '+v.year))}</div>
 </section>
 <div class="socStats">${socCard('Поддержка · '+v.year,socNum(v.support,1)+'%',socDiff(v.support-v.prior,1)+' п. п. за год')}
 ${socCard('Право голоса',socNum(v.electorate),v.election?'Явка '+socNum(100*v.turnout/Math.max(1,v.electorate),1)+'%':'Между выборами')}
 ${socCard('Агитация', '$'+socCompact(v.funding.reduce((a,b)=>a+b,0)),v.election?'Все участники':'В этом году выборов нет')}
 ${socCard(cap?'К продаже в '+instant.year:'Бюджет в '+instant.year+', $',cap?socNum(instant.forced):socCompact(instant.budget),socGoto('effects',instant.year-2026,'Без голосования'))}</div>
 <section class="card"><div class="spread"><h2>Выборы и повторное рассмотрение</h2>${leg!==r.year?socGoto('election',leg-2026,'К последнему голосованию'):''}</div>
 <p>Смена состава каждые два года. После принятия повторного голосования по проекту нет. Поддержка показывает среднюю склонность взрослых одобрить норму.</p>
 ${table(['Год','Явка','Поддержка','Губернатор','Коалиция','Решение'],o.paths.voted.rows.filter(x=>x.politics.election).map(row=>{
 const x=row.politics
 return socRow([`<button class="link" onclick="socYear(${row.year-2026})">${row.year}</button>`,socNum(100*x.turnout/Math.max(1,x.electorate),1)+'%',socNum(x.support,1)+'%',socParty(o,x.governor),
 x.alliance.map(k=>o.parties[k]).join(' + '),x.vote?(x.passed?'Принят':'Отказ · '+x.checks.at(-1).name):o.proposal.end&&row.year>o.proposal.end?'Срок истёк':o.effective&&row.year<o.effective?'Ожидает начала':o.effective?'Уже действует':'Срок истёк'])
 }).join(''))}
 </section>`
}

const socMeasure=(o,key)=>{
 const m=o.amendments[key]
 return `${esc(m.label)} · ${socNum(key==='income'?m.value/100:m.value,2)} ${esc(m.unit)}`
}
const socSeatName=(o,member)=>member.district<0?'Губернатор':member.seat<=o.scope.layout.districts.reduce((sum,d)=>sum+d.house,0)?'Палата':'Сенат'
const socVoteSeen=(o,v,m,other)=>{
 const bill=other?v.initiative:v
 if(!bill||!(other?o.scope.conditions.agenda:v.formal))return false
 const office=socSeatName(o,m)
 return m.committee||bill.checks.some(c=>c.name===(office==='Губернатор'?'Подпись губернатора':office))
}
const socPosition=(m,key)=>m[key]==null?'без позиции':m[key]?'за':'против'
function socSponsor(person,index){
 socState.member=person
 if(index!=null)socYear(index)
 else socRender()
 const section=$(index==null?'#socSeats':'#socResults')
 if(section?.scrollIntoView)section.scrollIntoView({block:'start'})
}
const socDecision=(o,v,m,other)=>{
 if(!other&&v.support==null)return 'Проект не выдвигали'
 const k=other?'initiative':'yes'
 if(other&&!v.initiative)return 'Нет инициативы'
 return (socVoteSeen(o,v,m,other)?'Голос · ':'Позиция · ')+socPosition(m,k)
}
function socLegislate(){
 const s=socState
 if(s.loading||fixed)return
 s.conditions.agenda=s.conditions.agenda?0:1
 return socRun(false,true)
}
const debateEffects={districtEffect:'Мнение округа',personalEffect:'Личное мнение',partyEffect:'Партия и коалиция',
 lobbyEffect:'Лоббизм',illicitEffect:'Скрытая выплата',clipping:'Границы 0–100%'}
const debateReasons={
 score:['Только оценка','При прежнем случайном числе изменение вероятности уже меняет голос. Замены одного числа недостаточно.'],
 draw:['Только случайное число','При прежней вероятности новое случайное число уже меняет голос. Одного изменения оценки недостаточно.'],
 either:['Достаточно любого','И новая вероятность со старым числом, и новое число со старой вероятностью меняют голос.'],
 joint:['Нужны оба','По отдельности ни изменение вероятности, ни новое число не меняют голос. Вместе они дают другой результат.']
}
const debateVote=v=>v==null?'Нет голоса':v?'За':'Против'
const debateCast=m=>m.old_cast&&m.new_cast
const debateOutcome=(passed,stage)=>passed?'Принят':'Отказ · '+esc(stage)
function debateSettings(){
 if(typeof foundationView!=='function')return ''
 return `<div class="spread"><h3>Повторное голосование</h3><button type="button" onclick="courtPreset(true)">Общий эксперимент 0.35</button></div>
 <small>Шесть лет в условиях 0.34. Проект сохраняется. В разделе «После отказа» видно, кто сменил голос и что изменилось бы при первом внесении в том же году. Для примера выберите «Лимит жилья».</small>`
}
function debateMember(person,year){
 const s=socState
 s.track='voted';s.division='yes';s.member=person;s.index=year-2026
 socTab('parliament')
}
async function debateCompare(key){
 if(fixed||repState.busy||repWorking()||socState.loading||socState.dirty)return
 repPin('assumptions')
 const a=repState.pinned.conditions
 a[key]=a[key]?0:key==='agenda'?1:65
 await repEnter('many')
}
function debateFile(){
 const o=socState.out
 const fields=['person','reason','freshVote',...Object.keys(debateEffects),
  ...['old_','new_'].flatMap(t=>['seat','party','district','committee','cast','yes','chance','draw'].map(k=>t+k))]
 const rows=[['seed','previous','year','comparison','sameTerms','bothVoted',...fields]]
 for(const d of o.debate)for(const kind of ['repeat','history']){
  for(const m of d[kind].changes)rows.push([o.scope.seed,kind==='repeat'?d.previous:d.year,d.year,kind,d.sameTerms,debateCast(m),...fields.map(k=>m[k]??'')])
 }
 saveText('PolicyLab-035-members.csv',rows.map(r=>r.join(',')).join('\r\n'))
}
function debateTotals(records){
 const fields=['previous','year','sameTerms','passed','freshPassed','tested','different']
 const keys=Object.keys(records[0].event.repeat).filter(k=>k!=='changes')
 const rows=[['seed','plan',...fields,...['repeat','history'].flatMap(t=>keys.map(k=>t+'_'+k))]]
 for(const {seed,plan,event:d} of records)rows.push([seed,plan,...fields.map(k=>d[k]),...['repeat','history'].flatMap(t=>keys.map(k=>d[t][k]))])
 saveText('PolicyLab-035-votes.csv',rows.map(r=>r.join(',')).join('\r\n'))
}
function debatePerson(o,d,m,history){
 const value=k=>socNum(100*m[k],4)+'%'
 const name=history?'Первое внесение':d.previous
 const state=t=>debateVote(m[t+'yes'])+(m[t+'cast']?'':' · позиция')
 const office=t=>socSeatName(o,{seat:m[t+'seat'],district:m[t+'district']})+' · '+m[t+'seat']
 const rows=Object.entries(debateEffects).filter(([k])=>k!=='clipping'||m[k])
 const max=Math.max(.01,...rows.map(([k])=>Math.abs(m[k])))
 const trail=t=>socRow([t==='old_'?name:d.year,office(t),socParty(o,m[t+'party']),socDistrict(o,m[t+'district']),value(t+'chance'),value(t+'draw'),state(t)])
 return `<div class="socMember"><div class="spread"><h3>Житель №${m.person}</h3>
 <button class="link" onclick="debateMember(${m.person},${d.year})">Показать в парламенте →</button></div>
 ${table(['Вариант','Место','Партия','Округ','Вероятность «за»','Случайное число','Итог'],trail('old_')+trail('new_'))}
 <div class="socGrid"><div><h3>${debateReasons[m.reason][0]}</h3><p>${debateReasons[m.reason][1]}</p>
 ${socLine('Новая вероятность, прежнее число',debateVote(m.old_draw<m.new_chance))}
 ${socLine('Прежняя вероятность, новое число',debateVote(m.new_draw<m.old_chance))}
 ${history?'':socLine('Первое внесение в '+d.year+' году',debateVote(m.freshVote))}
 <small>Значение ниже вероятности даёт «за». При равенстве получается «против». Проверяем до округления.</small></div>
 <div><h3>Почему изменилась вероятность</h3>
 <div class="debateBars">${rows.map(([k,label])=>`<div><span>${label}</span><div><i class="${m[k]<0?'down':'up'}" style="width:${50*Math.abs(m[k])/max}%"></i></div><b>${socDiff(m[k],3)}</b></div>`).join('')}</div>
 ${socLine('Итого, п. п.',socDiff((m.new_chance-m.old_chance)*100,3))}
 <small>Вклад в оценку дан в процентных пунктах. Один фактор может усилить другой или компенсировать его.</small></div></div></div>`
}
function socDebate(o,i){
 const s=socState,rounds=o.debate||[],votes=o.paths.voted.rows.map(r=>r.politics).filter(v=>v.formal)
 const heading='<div class="spread socSub"><h2>После отказа</h2>'+socGoto('election',i,'Ход голосования')+'</div>'
 const c=o.scope.conditions
 const actions=fixed||s.dirty?'':`<div class="socExamples">
 <button onclick="debateCompare('discipline')">Сравнить ${c.discipline?'без партийной дисциплины':'с дисциплиной 65%'}</button>
 <button onclick="debateCompare('agenda')">Сравнить ${c.agenda?'без исполнения инициатив депутатов':'с исполнением инициатив депутатов'}</button></div>`
 if(!rounds.length){
  const reason=!votes.length?'Голосования по проекту не было.':votes[0].passed?'Проект приняли при первом голосовании в '+votes[0].year+' году.':
   'Проект отклонили в '+votes[0].year+' году. До конца расчёта или истечения срока проекта повторного голосования не было.'
  return heading+`<section class="card"><h3>Нет пары голосований</h3><p>${reason}</p>${actions}</section>`
 }
 const d=rounds.find(r=>r.year===i+2026)||rounds[0]
 const history=s.debateKind==='history',r=history?d.history:d.repeat
 const positions=!!s.debatePositions
 const members=r.changes.filter(m=>debateCast(m)!==positions)
 const pick=members.find(m=>m.person===s.debatePerson)||members.find(m=>m.freshVote!=null&&m.freshVote!==m.new_yes)||members[0]
 const stage=history?debateOutcome(d.freshPassed,d.freshStop):'Отказ · '+esc(d.previousStop)
 const before=history?'Первое внесение в '+d.year:d.previous
 return heading+`<section class="card">
 <div class="spread"><h2>Кто изменил голос</h2><div class="socExamples">
 <button onclick="debateFile()">Поимённо · CSV</button>
 <button onclick="debateTotals(socState.out.debate.map(event=>({seed:socState.out.scope.seed,plan:'voted',event})))">Все повторы · CSV</button></div></div>
 <div class="socTerm">${rounds.map(x=>`<button aria-pressed="${d===x}" onclick="socYear(${x.year-2026})">${x.previous} → ${x.year} · ${x.passed?'принят':'отказ'}</button>`).join('')}</div>
 <div class="socMode"><button aria-pressed="${!history}" onclick="socState.debateKind='repeat';socRender()">Между голосованиями</button>
 <button aria-pressed="${history}" onclick="socState.debateKind='history';socRender()">Если внести впервые в ${d.year} году</button></div>
 <p>${history?'Слева расчёт для ветки, где проект до этого года не появлялся. Справа повторное голосование. Проект, дата и случайное число для каждого человека совпадают. История выборов, состав парламента и условия жизни могут отличаться.':'Сравниваем два последовательных голосования в ветке «С голосованием». За это время могли измениться условия жизни, состав парламента и случайные числа.'}</p>
 ${!history&&!d.sameTerms?'<p class="note warn">Между голосованиями изменились обсуждаемые параметры проекта по расписанию. Сравнение включает это изменение.</p>':''}
 <div class="socGrid">${socLine(before,stage)}${socLine((history?'Повторное внесение · ':'')+d.year,debateOutcome(d.passed,d.stop))}</div>
 <div class="socStats">${socCard('Голосовали оба раза',r.matched,'Сопоставлены по номеру жителя')}
 ${socCard('Сменили голос',r.changed,'На «за» · '+r.toYes+' / на «против» · '+r.toNo)}
 ${socCard('Добавилось голосующих',r.entered,'Из них новых в парламенте · '+r.newMembers)}
 ${socCard('Перестали голосовать',r.exited,'Покинули парламент · '+r.formerMembers)}</div>
 ${socLine('Голосов «за» среди участников',r.previousYes+' → '+r.yes)}
 ${socLine('За счёт смены голоса / состава голосующих',socDiff(r.toYes-r.toNo)+' / '+socDiff(r.enteredYes-r.exitedYes))}
 <small>Член комитета учитывается один раз. В подсчёт входят депутаты и сенаторы только на достигнутых этапах. Состав голосующих меняется также из-за этапа отказа. Для принятия проекта нужен отдельный результат каждой стадии.</small>
 ${!history?`<p>Из ${r.changed} сменивших голос на первом внесении в ${d.year} году могли бы проголосовать ${d.tested}. У ${d.different} из них голос отличался бы от повторного. Для остальных, кто не участвовал в контрольном голосовании, сравнение недоступно.</p>`:''}
 ${actions}</section>
 <section class="card"><h2>${positions?'Изменения расчётных позиций':'Изменения голосов поимённо'}</h2>
 <div class="socTerm"><button aria-pressed="${!positions}" onclick="socState.debatePositions=false;socRender()">Голосовали оба раза · ${r.changed}</button>
 <button aria-pressed="${positions}" onclick="socState.debatePositions=true;socRender()">Хотя бы один этап не достигнут · ${r.changedPositions-r.changed}</button></div>
 ${positions?'<p>Это расчётные позиции одних и тех же людей. В итог смены голосов они не включены.</p>':`<div class="socKey">${Object.entries(debateReasons).map(([k,[label]])=>`<span>${label} · <b>${r[k]}</b></span>`).join('')}</div>`}
 ${pick?`<label>Выбрать участника <select aria-label="Участник повторного голосования" onchange="socState.debatePerson=Number(this.value);socRender()">${members.map(m=>`<option value="${m.person}" ${m===pick?'selected':''}>№${m.person} · ${debateVote(m.old_yes)} → ${debateVote(m.new_yes)} · ${debateReasons[m.reason][0]}</option>`).join('')}</select></label>
 ${debatePerson(o,d,pick,history)}`:`<p>${positions?'Других изменений позиции нет.':r.matched?'У сопоставимых участников голос не менялся.':'Нет участников, голосовавших в обоих вариантах.'}</p>`}
 </section>`
}
function socParliament(o,i){
 const s=socState,rows=o.paths[s.track].rows,v=rows[i].politics,a=v.initiative,enabled=o.scope.conditions.agenda
 const voters=v.roster,chairs=v.house.reduce((x,y)=>x+y,0),senators=v.senate.reduce((x,y)=>x+y,0)
 const chosen=voters.find(m=>m.person===s.member)||voters.find(m=>m.person===a?.sponsor)||voters[0]
 const active=Object.keys(v.current)
 const focus=a&&`<button class="link" onclick="socSponsor(${a.sponsor})">Житель №${a.sponsor}</button>`
 const adopted=rows.filter(r=>r.politics.initiative?.enacted&&r.year<=v.year).length
 const renewal=a&&active.includes(a.key)
 const all=rows.filter(r=>r.politics.initiative)
 const status=b=>enabled?(b.passed?'Принята':'Отклонена'):(b.passed?'Прошла бы':'Не прошла бы')
 const ballot=a&&a.checks.map(q=>`<div class="${q.ok?'ok':'no'}"><b>${q.ok?'✓':'×'}</b><span>${esc(q.name)}</span><strong>${q.name==='Подпись губернатора'?(q.ok?'Подписано':'Вето'):socNum(q.value)+' за при пороге '+socNum(q.need)}</strong></div>`).join('')
 const groups=[['Палата',1,chairs],['Сенат',chairs+1,senators],['Губернатор',chairs+senators+1,1]]
 const absent=s.track==='absent',key=absent||s.division==='initiative'&&a?'initiative':'yes'
 const seats=new Map(voters.map(m=>[m.seat,m]))
 const panel=groups.map(([name,first,n])=>{
  const members=voters.filter(m=>m.seat>=first&&m.seat<first+n)
  const yes=members.filter(m=>m[key]).length
  return `<div class="socSeatGroup"><h3>${name} <small>${absent&&!a?'Нет голосования':yes+' за · '+(members.length-yes)+' против'}${n>members.length?' · вакансий '+(n-members.length):''}</small></h3>
   <div class="socSeats">${Array.from({length:n},(_,j)=>{
    const m=seats.get(j+first)
    if(!m)return '<button disabled title="Вакансия" aria-label="Вакансия">·</button>'
    const label=`Место ${m.seat} · №${m.person} · ${o.parties[m.party]} · ${socPosition(m,key)}${m.committee?' · комитет':''}`
    return `<button aria-label="${label}" title="${label}" aria-pressed="${chosen===m}" class="${m[key]?'yes':'no'}${m.committee?' committee':''}" onclick="socState.member=${m.person};socRender()">${m[key]==null?'·':m[key]?'+':'−'}</button>`
   }).join('')}</div></div>`
 }).join('')
 const details=m=>`<div class="socMember"><div class="spread">${socParty(o,m.party)}<small>Место ${m.seat} · ${m.tenure} ${socYears(m.tenure)} во власти</small></div>
 <h3>Житель №${m.person}${m.person===a?.sponsor?' · автор инициативы':''}</h3>
 <p>${socSeatName(o,m)}${m.committee?' и комитет':''} · ${m.district<0?'весь штат':socDistrict(o,m.district)}</p>
 ${socLine('Ваш проект',socDecision(o,v,m,false))}${socLine('Инициатива депутатов',socDecision(o,v,m,true))}
 ${absent?'':`<h3>Что влияет на позицию по вашему проекту</h3>
 <small>Личная поддержка и мнение округа задают исходную вероятность. Партия, лоббизм и взятки сдвигают её на указанное число процентных пунктов.</small>
 ${socLine('Личная поддержка / округ',socNum(m.personal,1)+'% / '+socNum(m.support,1)+'%')}
 ${socLine('Партия и коалиция',socDiff(m.line,2)+' п. п.')}
 ${socLine('Лоббизм / скрытая взятка',socDiff(v.pressure,2)+' / '+socDiff(m.payment,2)+' п. п.')}
 ${socLine('Вероятность «за»',socNum(m.probability,2)+'%')}
 <small>При расчёте для этого жителя выпало ${socNum(m.draw,2)} из 100. Значение ниже вероятности даёт позицию «за».</small>`}
 <div class="socTerm">${rows.map((r,j)=>r.politics.roster.some(x=>x.person===m.person)?`<button aria-label="Житель №${m.person} в ${r.year} году" aria-pressed="${j===i}" onclick="socState.member=${m.person};socYear(${j})">${r.year}</button>`:'').join('')}</div></div>`
 return `<div class="spread socSub"><h2>Парламент · ${v.year}</h2>${socTrack()}</div>
 ${o.debate?.length?socGoto('debate',i,'Кто сменил голос после отказа'):''}
 <section class="socGrid">
 <div class="card socVote"><div class="spread"><span class="eyebrow">${enabled?'Решение по инициативе':'Пробное голосование'}</span>${a?`<span class="socSignal ${a.passed?'good':''}">${status(a)}</span>`:''}</div>
 ${a?`<h2>${renewal?'Продление · ':''}${socMeasure(o,a.key)}</h2><p>${focus} · ${o.parties[a.party]} · ${socDistrict(o,a.district)}</p>
 <div class="socSteps">${ballot}</div>`:'<h2>Нет инициативы</h2><p>Депутаты не выдвинули доступную меру.</p>'}
 <div class="socEnd"><b>${!enabled?'Решения не меняют правила':a?.enacted?'Срок действия · '+a.start+'–'+a.end+' гг.':renewal?'Мера действует до конца '+v.year+' года':'Новая мера не принята'}</b>
 ${fixed?'':`<button class="link" onclick="socLegislate()">${enabled?'Выключить':'Включить'} и пересчитать</button>`}</div></div>
 <div class="card"><h2>Выбор депутатов</h2>
 ${a?`<div class="socBars socNominations">${Object.entries(a.nominations).sort((a,b)=>b[1]-a[1]).map(([k,n])=>`<div><span>${esc(o.amendments[k].label)}</span><div><i style="width:${100*n/Math.max(1,...Object.values(a.nominations))}%"></i></div><b>${n}</b></div>`).join('')}</div>`:''}
 <p>Депутаты могут выдвинуть по одной мере. При выборе они учитывают нужды округа, интересы своей семьи и партии, состояние бюджета и выявленные дела. На голосование идёт самая популярная мера.</p>
 ${socLine('Действует в '+v.year,active.map(k=>socMeasure(o,k)).join('<br>')||'Нет мер депутатов')}
 <small>${enabled?'Всего принято мер к концу '+v.year+' года · '+adopted+'. Срок действия каждой составляет два года со следующего января.':'Чтобы решения меняли экономику во всех четырёх ветках, включите исполнение инициатив в условиях расчёта.'} ${absent?'Ваш проект не занимает место в повестке.':'Параметры вашего проекта зарезервированы.'}</small></div></section>
 <section class="card" id="socSeats"><div class="spread socSub"><h2>Поимённые позиции</h2><select aria-label="Проект на схеме мест" onchange="socState.division=this.value;socRender()">${options(absent?{initiative:'Инициатива депутатов'}:a?{yes:'Ваш проект',initiative:'Инициатива депутатов'}:{yes:'Ваш проект'},key)}</select></div>
 <p>${absent&&!a?'Нет инициативы для голосования. ':key==='initiative'?enabled?'Рассмотрение инициативы. ':'Пробное рассмотрение инициативы. ':v.formal?'Голосование по вашему проекту. ':'Оценка позиций по вашему проекту без голосования. '}Выберите место, чтобы увидеть историю жителя. «+» означает поддержку, «−» означает несогласие. Черта внизу отмечает членов комитета. Голос засчитан только на состоявшемся этапе.</p>
 <div class="socRoster"><div>${panel}</div>${chosen?details(chosen):'<p>Все места вакантны.</p>'}</div></section>
 <section class="card"><h2>Партии и округа</h2><p>Сторонники меняют позицию партии со временем. На новых выборах кандидатам помогает совпадение публичных позиций с мнением округа. Партийная дисциплина в этом расчёте составляет ${o.scope.conditions.discipline}%.</p>
 ${table(['Партия','Сторонники','Линия партии, п. п.','Палата','Сенат','В комитете'],o.parties.map((_,k)=>socRow([socParty(o,k),socNum(v.supporters[k]),socDiff(v.platform[k],1),v.house[k],v.senate[k],voters.filter(m=>m.party===k&&m.committee).length])).join(''))}
 <small>Места показаны по итогам распределения. Если нет подходящего кандидата, место остаётся вакантным. В этом году занято ${v.officeholders} из ${chairs+senators+1} должностей вместе с губернатором.</small></section>
 <section class="card"><h2>История инициатив</h2><p>${enabled?'Даты отмечают срок действия каждой принятой меры.':'Показаны пробные решения. Действие этих мер в расчёте отключено.'}</p>
 ${all.length?table(['Год','Мера','Автор','Выдвинули','Решение','Срок'],all.map(r=>{
 const b=r.politics.initiative
 return socRow([`<button class="link" onclick="socSponsor(${b.sponsor},${r.year-2026})">${r.year}</button>`,socMeasure(o,b.key),'№'+b.sponsor,b.nominations[b.key],status(b),b.enacted?b.start+'–'+b.end:'—'])
 }).join('')):'<p>Инициатив за выбранный период нет.</p>'}</section>`
}
function socRollFile(){
 const o=socState.out
 const data=Object.entries(o.paths).flatMap(([path,d])=>d.rows.flatMap(({year,politics:v})=>v.roster.map(m=>{
 const a=v.initiative
 return {path,year,seat:m.seat,person:m.person,party:m.party,district:m.district,tenure:m.tenure,committee:m.committee,personal:m.personal,support:m.support,partyShift:m.line,lobby:v.pressure,bribe:m.payment,probability:m.probability,draw:m.draw,position:m.yes,cast:socVoteSeen(o,v,m,false),measure:a?.key,value:a?.value,sponsor:a?.sponsor,initiativePosition:m.initiative,initiativeCast:socVoteSeen(o,v,m,true),enacted:a?.enacted,start:a?.enacted?a.start:null,end:a?.enacted?a.end:null}
 })))
 const fields=Object.keys(data[0]||{path:0,year:0,seat:0,person:0})
 saveText('PolicyLab-parliament.csv',[fields.join(','),...data.map(r=>fields.map(k=>r[k]??'').join(','))].join('\r\n'),'text/csv')
}

function socPower(o,i){
 const r=socCycle(o,i),p=o.paths.voted.rows[i].politics,f=o.paths.voted.rows[i].firms
 const turns=r.actors.filter(a=>a.flip).map(a=>a.name)
 const focus=r.actors.toSorted((a,b)=>Math.abs(b.change)-Math.abs(a.change))[0]
 const action=turns.length?'Исход меняют '+turns.join(', ').toLowerCase()+'.':'Исключение одной группы не меняет итог.'
 return `<section class="card"><div class="spread"><h2>Кто влияет на решение · ${r.year}</h2>${r.year!==p.year?socGoto('power',r.year-2026,'К голосованию'):''}</div>
 <p>${action} Для каждой строки повторяем выборы и рассмотрение без участия этой группы с теми же случайными событиями. Разность равна результату со всеми участниками минус результат без этой группы.</p>
 ${table(['Группа','Отношение','Поддержка, п. п.','За в Палате, Δ','За в Сенате, Δ','Без группы'],r.actors.map(x=>socRow([x.name,x.disabled?'Отключена':x.stance>0?'За':x.stance<0?'Против':'Нейтрально',
 `<span class="socImpact"><i style="width:${Math.min(100,Math.abs(x.change)*100/Math.max(.01,Math.abs(focus.change)))}%;background:${x.change<0?'#c06c42':'#17897e'}"></i></span> ${socDiff(x.change,2)}`,socDiff(x.seats),socDiff(x.senators),`<b class="${x.flip?'socPivot':''}">${x.without?'Принят':'Отказ'}</b>`])).join(''))}
 <small>Голоса в палатах — расчёт возможного голосования, даже если проект остановлен раньше. Эффекты групп пересекаются и не складываются.</small></section>
 <section class="card"><h2>Агитация и лоббирование · ${r.year}</h2><p>Профсоюз объединяет ${socNum(r.members)} работников. Охват СМИ — ${socNum(r.audience)} взрослых. Изменение шанса поддержки законодателем за счёт лоббирования и скрытых выплат — ${socDiff(r.pressure,2)} п. п.</p>
 ${table(['Участник','Число¹','Ресурс, $',...o.parties,'Лоббизм, $'],r.actors.map(x=>socRow([x.name,socNum(x.n),socNum(x.budget),...x.contributions.map(n=>socNum(n)),socNum(x.lobby)])).join(''))}
 <small>¹ По строкам указаны взрослые арендаторы, члены профсоюза, компании, семьи с бизнесом, взрослые собственники и аудитория СМИ. Расходы в пользу партий — модельная независимая агитация. СМИ влияют через охват. Ресурс — доступный бюджет, без списания со счетов семей.</small></section>
 <section class="card"><h2>Расклад по партиям · ${r.year}</h2>
 ${table(['Партия','Голоса за список','Агитация, $','Палата · за / мест','Сенат · за / мест'],o.parties.map((x,k)=>socRow([socParty(o,k),socNum(r.votes[k]),socNum(r.funding[k]),r.partyYes[1][k]+' / '+r.house[k],r.partyYes[2][k]+' / '+r.senate[k]])).join(''))}</section>
 <section class="card"><h2>Контроль над жильём · ${p.year}</h2><p>Показана ветка с голосованием. В стоимости активов учтены деньги и оценка объектов. Контроль закреплён за одной семьёй в каждом синтетическом холдинге.</p>
 ${socCompanies(f)}</section>`
}
function socCompanies(f){
 return table(['Компания','Контроль','Объекты 2026','Сейчас','Куплено','Активы, $','От продаж, $'],f.map(x=>socRow([x.name,(x.controller?'Семья №'+x.controller:'Внешний')+(x.disclosed===false?' · связь скрыта':''),socNum(x.initial),socNum(x.units),socNum(x.acquired),socNum(x.value),socNum(x.proceeds)])).join(''))
}
function socChart(o,key,i){
 const groups=Object.keys(socBranches),colors=['#7854ac','#587187','#c67827','#087e71']
 const all=groups.flatMap(k=>o.paths[k].rows.map(r=>r[key])).filter(Number.isFinite)
 if(!all.length)return '<p>Для этого показателя ещё нет наблюдений.</p>'
 const min=Math.min(...all),max=Math.max(...all)
 const x=j=>84+640*j/o.scope.years,y=v=>max===min?93:161-137*(v-min)/(max-min)
 const series=(k,j)=>{
  let d='',pen=false
  const rows=o.paths[k].rows
  for(const [t,row] of rows.entries()){
   if(!Number.isFinite(row[key])){pen=false;continue}
   d+=(pen?'L':'M')+x(t)+' '+y(row[key])+' ';pen=true
  }
  const dot=Number.isFinite(rows[i][key])?`<circle r="4" fill="${colors[j]}" cx="${x(i)}" cy="${y(rows[i][key])}"/>`:''
  return `<path d="${d}" fill="none" stroke="${colors[j]}" stroke-width="3" ${k==='voted'?'stroke-dasharray="6,4"':k==='base'?'stroke-dasharray="2,4"':''}/>${dot}`
 }
 return `<svg class="socPlot" viewBox="0 0 760 204" role="img" aria-label="${socFields[key]||socExtra[key]}">
 ${(max===min?[min]:[min,(min+max)/2,max]).map(v=>`<path stroke="#d7e3ed" stroke-dasharray="3,4" d="M84 ${y(v)} H724"/><text x="74" y="${y(v)+4}" text-anchor="end">${key==='gini'?socNum(v,4):socCompact(v)}</text>`).join('')}
 <path stroke="#8da8b2" stroke-dasharray="3,3" d="M${x(i)} 14 V172"/>
 ${[3,0,1,2].map(j=>series(groups[j],j)).join('')}
 ${Array.from(new Set([0,Math.floor(o.scope.years/2),o.scope.years])).map(n=>`<text x="${x(n)}" y="188" text-anchor="middle">${2026+n}</text>`).join('')}</svg>
 <div class="socKey">${groups.map((k,j)=>`<span class="socParty" style="--party:${colors[j]}">${socBranches[k]} · <b>${socNum(o.paths[k].rows[i][key],key==='gini'?5:1)}</b></span>`).join('')}</div>`
}
const outlookModes=['Без прогноза','Цена времени на курс','Курс и распределение ухода']
const outlookMetrics={forecastPeople:'Взрослые с историей работы',forecastHours:'Ожидали отработать, ч',
 observedHours:'Отработали по факту, ч',forecastError:'Сумма абсолютных ошибок, ч',courseAtRisk:'Курс мог вытеснить работу',
 reconsidered:'Сменили приоритет из-за цены времени',choseWork:'Из них выбрали работу',
 careAdjusted:'Изменилось время ухода, человек',careMoved:'Перераспределено часов ухода'}
function outlookPreset(){
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...foundationPreset,incomeLink:100,careMode:4,outlook:2}
 s.years=4;s.open=true;s.dirty=true;s.error=''
 socView()
}
function outlookSettings(s,item){
 if(typeof foundationView!=='function')return ''
 return `<div class="spread"><h3>Работа, учёба и уход за детьми</h3><button type="button" onclick="outlookPreset()">Общий эксперимент 0.33</button></div>
 <div class="socSettings">
 <label>Как учитывать ожидаемую работу<select aria-label="Как учитывать ожидаемую работу" onchange="socState.conditions['outlook']=Number(this.value);socChanged()">${options(outlookModes,s.conditions.outlook)}</select></label>
 ${item(['recentWeight',socAssumptions.recentWeight])}</div>
 <small>Кнопка 0.33 задаёт четыре года, условия 0.32 с адресной помощью и прогноз для курса и ухода. Проект закона сохраняется. Прогноз работает при ненулевом бюджете времени. Первая запись появляется в конце 2027 года. Вес 100% оставляет только последний год.</small>`
}
async function compareOutlook(mode){
 if(fixed||repState.busy||repWorking()||socState.loading||socState.dirty)return
 repPin('assumptions')
 const a=repState.pinned.conditions
 if(mode==='recent')a.recentWeight=100
 else a.outlook=mode
 await repEnter('many')
}
function outlookPerson(o,x){
 const plan=i=>o.plans[i]
 const change=x.without===x.chosen?'Приоритет сохранился · '+plan(x.chosen):plan(x.without)+' → '+plan(x.chosen)
 const bar=(label,h)=>`<div><span>${label}</span><div><i style="width:${100*h/(12*o.scope.conditions.timeHours)}%"></i></div><b>${socNum(h)} ч</b></div>`
 const cost=!x.eligible?'Курс недоступен по времени или условиям выбора.':x.lost?
 `По предварительному расписанию курс мог вытеснить ${socNum(x.lost)} ч работы. Это ${socCash(x.cost)} за год. Оценка учёбы снижена на ${socNum(x.penalty,2)} балла.`:'Курс не уменьшал ожидаемое время работы.'
 return `<h3>Житель №${x.person} · Семья №${x.household}</h3>
 ${x.observations?`<div class="socBars socPlanBars">${bar('Прогноз работы',x.forecast)}${bar('Факт за год',x.observed)}</div><div class="socGrid"><div>
 ${socLine('Лет наблюдений',x.observations)}
 ${socLine('Доступно до записи на курс',socNum(x.available)+' ч')}
 ${socLine('Ожидаемый заработок',socCash(x.pay))}
 </div><div>${socLine('Продолжительность курса',socNum(12*o.scope.conditions.studyHours)+' ч')}
 ${socLine('Факт минус прогноз',socDiff(x.observed-x.forecast)+' ч')}
 ${socLine('Изменение ухода при тех же курсах',socDiff(x.careChange)+' ч')}</div></div>
 <p>${cost} <b>${change}</b>. ${x.enrolled?'Курс оплачен.':x.chosen===1?'До оплаты курса дело не дошло.':''}</p>`:
 `<p>Нет завершённого года наблюдений. Поправка за время не применяется. За этот год отработано ${socNum(x.observed)} ч.${x.careChange?' Изменение ухода из-за прогнозов других членов семьи · '+socDiff(x.careChange)+' ч.':''}</p>`}`
}
function outlookSummary(o,r){
 if(!r.outlook)return o.scope.conditions.outlook?'<p class="note">Задайте ненулевой месячный бюджет времени в условиях, чтобы включить прогноз.</p>':''
 const c=o.scope.conditions,x=r.outlookCase
 const compare=fixed||typeof repNav!=='function'||o.scope.years<2?'':`<div class="repButtons">
 <button onclick="compareOutlook(0)">Сравнить с режимом без прогноза</button>
 ${c.outlook===2?'<button onclick="compareOutlook(1)">Проверить распределение ухода</button>':''}
 ${c.recentWeight<100&&o.scope.years>=3?`<button onclick="compareOutlook('recent')">Сравнить с памятью за один год</button>`:''}</div>`
 return `<section class="card"><div class="spread"><h2>Сколько стоит время на учёбу</h2><button onclick="outlookCSV()">Решения по годам · CSV</button></div>
 <p>${outlookModes[r.outlook]} · вес последнего года ${c.recentWeight}%</p>
 ${r.forecastPeople?`<div class="socGrid"><div><h3>До выбора курса</h3>
 ${socLine('Прогноз получили',socNum(r.forecastPeople))}
 ${socLine('Курс мог вытеснить работу',socNum(r.courseAtRisk))}
 ${socLine('Передумали учиться',socNum(r.reconsidered))}
 ${socLine('Из них выбрали работу',socNum(r.choseWork))}
 </div><div><h3>По итогам года</h3>
 ${socLine('Оплатили курс',socNum(r.trainees))}
 ${socLine('Средняя ошибка по модулю',socNum(r.forecastError/r.forecastPeople,1)+' ч')}
 ${socLine('Изменили долю ухода',socNum(r.careAdjusted))}
 ${socLine('Передали друг другу',socNum(r.careMoved)+' ч')}</div></div>
 <p>Для проверки выбора убираем только поправку за потерянный заработок. Для проверки ухода сохраняем оплаченные курсы и сравниваем два способа делить часы в семье. Каждый переданный час учитывается один раз.</p>
 ${x?`<div class="eyebrow">Пример за выбранный год</div>${outlookPerson(o,x)}`:''}
 <small>Прогноз учитывает обычную работу за прошлые годы. Стройка и смены по уходу уже заняли время до выбора курса. Оценка упущенного заработка не списывается со счёта. Положительное изменение ухода означает, что взрослый взял больше часов на себя.</small>`:
 `<p>Ещё нет законченных годовых расписаний. В первом году решения совпадают с расчётом без прогноза.</p>${o.scope.years>1?socGoto('choice',2,'Перейти к первому прогнозу'):'Задайте срок не меньше двух лет.'}`}
 ${compare}</section>`
}
function outlookCSV(){
 const o=socState.out,rows=[]
 const metrics=[...Object.keys(outlookMetrics),'trainees','skillGain','studyUsed','workHours','careUsed','timeShort','freeHours','payroll']
 const fields=['person','household','observations','forecast','pay','observed','available','eligible','lost','cost','penalty','without','chosen','enrolled','careChange']
 const keys=['path','year','outlook','recentWeight',...metrics,...fields.map(k=>'focus_'+k)]
 for(const [path,panel] of Object.entries(o.paths))for(const r of panel.rows.slice(1)){
  const x=r.profile?.decision?.outlook
  rows.push([path,r.year,r.outlook,o.scope.conditions.recentWeight,...metrics.map(k=>r[k]),...fields.map(k=>x?.[k]??'')])
 }
 saveText('PolicyLab-033-decisions.csv',[keys,...rows].map(row=>row.join(',')).join('\r\n'))
}
const socPlanMetrics={learnedChoices:'Изменили приоритет из-за опыта',peerChoices:'На решение повлиял знакомый',priorityChanges:'Сменили приоритет',trainees:'Оплатили обучение',retrained:'Сменили профессию',newFirms:'Открыли бизнес',investorPurchases:'Покупки инвесторов',tuition:'Оплата курсов, $',ventureCash:'Вложено в бизнес, $'}
const socProductionMetrics={domesticJobs:'Рабочие места в компаниях',sectorOutput:'Выпуск, партии',plantsOpen:'Действующие предприятия',newFirms:'Открытия',plantClosures:'Закрытия',price:'Цена корзины, $',firmCredit:'Долг компаний, $',businessDefaults:'Долг при банкротстве, $',recovered:'Возвращено за счёт залога, $',ownerPayments:'Дивиденды, $',profitSharing:'Доля работников, $',publicDebt:'Долг бюджета, $',governmentInterest:'Обслуживание долга, $',corporateTax:'Налог на прибыль, $',exportSales:'Экспорт, $',importsPaid:'Импорт, $'}
const socIndustryNames=['Материалы','Производство','Деловые услуги']
const socMonths=['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь']
const socMoneyCents=v=>v==null?'—':(v<0?'−':'')+'$'+socNum(Math.abs(v)/100,2)
const socBalances={households:'Семьи и их накопления',production:'Предприятия',banks:'Банки',treasury:'Бюджет',housing:'Жилищные компании',mortgages:'Ипотечные кредиторы',buyouts:'Фонд выкупа',development:'Счёт строительства',outside:'Внешние контрагенты',fractions:'Остаток при округлении'}
function socDecisions(o,i){
 const path=o.paths[socState.track], r=path.rows[i], f=r.profile, d=f?.decision
 const title=`<div class="spread socSub"><h2>Решения агентов · ${r.year}</h2>${socTrack()}</div>`
 if(!i)return title+`<section class="card"><p>Первый выбор совершается в начале 2027 года. Прошлого опыта в новой системе решений у жителей ещё нет.</p>${socGoto('choice',1,'Первый выбор')}</section>`
 const choices=r.strategies, eligible=choices.reduce((a,b)=>a+b,0)
 const what=['Приоритет при поиске вакансии и собеседовании.','Курс за $1 200 развивает навык и позволяет сменить отрасль.','Большая доля свободных денег идёт в инвестиционный фонд.','Семья рассматривает покупку с учётом доходности и свободных денег.','Житель оценивает рынок и возможность внести собственный капитал.','При отборе на свободную должность у добровольца преимущество.']
 const role=d?o.plans[d.plan]:''
 const score=(n,active)=>active?`<b class="socWinner">${n}</b>`:n
 const trace=d?`<section class="card"><div class="spread"><h2>Житель №${f.person} · ${role}</h2><span class="socTag">${socIndustryNames[d.sector]}</span></div>
 <p>Семья №${f.household} · ${socDistrict(o,f.district)} · Горизонт планирования ${d.years} ${socYears(d.years)}. ${what[d.plan]}</p>
 <div class="socTraits">${[['Амбиции',d.ambition],['Честность',d.honesty],['Склонность к риску',d.risk]].map(([label,v])=>`<div><span>${label} <b>${socNum(v,1)} / 100</b></span><i><em style="width:${v}%"></em></i></div>`).join('')}</div>
 ${table(['Вариант','Оценка','Свой опыт','Пример знакомого',...(o.scope.conditions.planning?['План семьи']:[]),...(d.timeCost?['Цена времени']:[]),'Итого, баллы'],o.plans.map((label,j)=>socRow([score(label,d.plan===j),...(d.base[j]===null?['Недоступно','—','—',...(o.scope.conditions.planning?['—']:[]),...(d.timeCost?['—']:[]),'—']:[socNum(d.base[j],2),socDiff(d.memory[j],2),socDiff(d.social[j],2),...(o.scope.conditions.planning?[socDiff(d.strategy[j],2)]:[]),...(d.timeCost?[socDiff(d.timeCost[j],2)]:[]),score(socNum(d.scores[j],2),d.plan===j)])])).join(''))}
 <small>Выбирается максимальная оценка среди доступных вариантов. В неё входят местная ситуация, цели, привычка и случайные возможности. ${d.contact?'Учитывается результат жителя №'+d.contact+' за прошлый год.':'Прошлого результата знакомого пока нет.'} Значения округлены.</small>
 ${d.outlook?`<details><summary>Прогноз и решение выбранного жителя</summary>${outlookPerson(o,d.outlook)}</details>`:''}
 <div class="socGrid"><div><h3>Чем закончился год</h3>
 ${socLine('Место работы',d.employed?f.employer?'Предприятие №'+f.employer:'Внешний работодатель':'Без работы')}
 ${socLine('Заработок жителя',socCash(d.wage))}${socLine('Оценка результата',socDiff(d.reward)+' баллов')}
 </div><div><h3>Имущество семьи</h3>
 ${socLine('Открыли предприятие',f.opened?'№'+f.opened+' · '+socCash(f.stake):'—')}
 ${socLine('Доля в предприятиях',socCash(f.business))}${socLine('Сдают объектов',f.rentalUnits)}</div></div>
 <p>Выбор сделан в начале года. Оценка результата влияет на следующие решения. Номер исходной семьи меняется в условиях.</p></section>`:`<section class="card">В выбранной линии нет взрослого участника с решением за этот год.</section>`
 return title+`<div class="socStats">${socCard('Взрослые',socNum(eligible),'Выбрали приоритет') }${socCard('Изменили выбор',socNum(r.learnedChoices),'По оценкам прошлых решений') }${socCard('Сменили профессию',socNum(r.retrained),'Прошли курс · '+socNum(r.trainees))}${socCard('Открыли бизнес',socNum(r.newFirms),'Вложено $'+socCompact(r.ventureCash))}</div>
 ${outlookSummary(o,r)}
 ${trace}
 <section class="card"><h2>Что выбрали взрослые</h2><div class="socBars socPlanBars">${choices.map((n,j)=>`<div><span>${o.plans[j]}</span><div><i style="width:${100*n/Math.max(1,...choices)}%"></i></div><b>${socNum(n)}</b></div>`).join('')}</div>
 <p>Приоритет меняет действия в этом году. Фактический результат зависит от рынка, бюджета семьи и конкурентов. Из добровольцев на политические должности к концу года на постах находятся ${r.politics.volunteersSeated} из ${r.politics.volunteers}.</p>
 ${socLine('Сменили приоритет за год',socNum(r.priorityChanges))}${socLine('Пример знакомого поменял решение',socNum(r.peerChoices))}
 <small>Чтобы проверить влияние прошлого опыта, убираем оценки прежних решений самого человека и знакомого, затем отдельно оценку знакомого. Поправка за время на курс в этих сравнениях остаётся прежней.</small></section>
 ${socTrend(o,i,r.outlook?{...socPlanMetrics,...outlookMetrics}:socPlanMetrics,'planMetric')}
 <section class="card"><h2>История решений семьи №${o.scope.follow}</h2>${r.outlook?`<p>Прогноз и факт включают часы обычной работы за год. У каждого жителя своя история наблюдений.</p>`:''}
 ${table(['Год','Житель','Приоритет','Отрасль',...(r.outlook?['Прогноз, ч','Факт, ч','Учёба, ч','Уход, ч']:[]),'Заработок, $','Результат'],path.rows.slice(1,i+1).map(row=>{
 const q=row.profile,j=q?.decision,x=j?.outlook,diary=q?.calendar?.people.find(p=>p.person===q.person)
 return j?socRow([`<button class="link" onclick="socYear(${row.year-2026})">${row.year}</button>`,q.person,o.plans[j.plan],socIndustryNames[j.sector], ...(r.outlook?[x?.observations?socNum(x.forecast):'—',socNum(x?.observed),diary?socNum(12*diary.study):'—',diary?socNum(12*diary.care):'—']:[]),socNum(j.wage),socDiff(j.reward)]):''
 }).join(''))}${socGoto('families',i,'Наследство и капитал семьи')}</section>`
}

function socIndustry(o,i){
 const s=socState,r=o.paths[s.track].rows[i]
 const title=`<div class="spread socSub"><h2>Предприятия и банки · ${r.year}</h2>${socTrack()}</div>`
 if(!i)return title+`<section class="card"><p>${o.scope.continued?'Исходный расчёт передал декабрьские компании, запасы и кредитные договоры.':'Для исходного расчёта без отраслей созданы начальные запасы и банки.'} С января 2027 года обновляются занятость, производство и платежи.</p>${socGoto('production',1,'К первому году')}</section>`
 const m=r.months[s.month-1]
 const flows=(items,labels)=>Object.entries(labels).map(([k,v])=>socLine(v,socMoneyCents(items[k]))).join('')
 const banks=['Valley Mutual','Summit Commercial','Frontier Credit']
 const item=k=>socMoneyCents(m[k])
 return title+`<div class="socStats">${socCard('Работают в компаниях',socNum(r.domesticJobs),'В конце декабря')}${socCard('Предприятия',socNum(r.plantsOpen),'Открыто '+r.newFirms+' · Закрыто '+r.plantClosures)}${socCard('Корзина в декабре',socCash(r.price),'Три отрасли')}${socCard('Долг бюджета','$'+socCompact(r.publicDebt),'Проценты за год $'+socCompact(r.governmentInterest))}</div>
 <section class="card"><div class="spread"><h2>Месяц в экономике штата</h2><select aria-label="Месяц производства" onchange="socState.month=Number(this.value);socRender()">${socMonths.map((label,j)=>`<option value="${j+1}" ${j+1===s.month?'selected':''}>${label}</option>`).join('')}</select></div>
 <div class="socMonthChart">${r.months.map((v,j)=>`<button aria-label="${socMonths[j]} · выпуск ${v.output}" aria-pressed="${m===v}" onclick="socState.month=${v.month};socRender()"><i style="height:${Math.max(1,106*v.output/Math.max(1,...r.months.map(x=>x.output)))}px"></i><span>${socMonths[j].slice(0,3)}</span></button>`).join('')}</div>
 <div class="socGrid"><div><h3>${socMonths[s.month-1]} · ${r.year}</h3>
 ${socLine('Выпуск, партии',socNum(m.output))}${socLine('Не выпущено из-за сырья',socNum(m.gap))}${socLine('Остаток на складах',socNum(m.stock))}${socLine('Рабочие места',socNum(m.jobs))}${socLine('Зарплаты',item('payroll'))}${socLine('Доля работников в прибыли',item('shared'))}${socLine('Ставка в модели',socNum(m.rate/100,2)+'%')}</div>
 <div><h3>Денежные потоки за месяц</h3>
 ${flows(m,{households:'Семьи',plants:'Компании',banks:'Банки',government:'Бюджет',outside:'Внешние контрагенты'})}
 ${socLine('Расхождение',item('error'))}</div></div>
 <small>Здесь показаны платежи за производство, товары и кредит. Ниже в годовой сверке добавлены жильё, начисления семьям, расследования и другие операции.</small></section>
 ${socTrend(o,i,socProductionMetrics,'productionMetric')}
 <section class="card"><div class="spread"><h2>Кредит и банкротства</h2>${typeof workView==='function'?'<button class="link" onclick="workOpen(1)">Финансирование и бюджет →</button>':''}</div>
 ${table(['Банк','Деньги, $','Займы штату, $','Кредиты фирмам, $','Депозиты, $','Капитал, $','Состояние'],r.lenders.map((v,j)=>socRow([banks[j],...[v.cash??v.reserves,v.notes??0,v.loans,v.deposits,v.capital].map(z=>socNum(z/100,2)),v.capital>0?'Работает':'Нет капитала'])).join(''))}
 <div class="socGrid"><div>${socLine('Новые кредиты за год',socCash(r.productionCredit))}${socLine('Не профинансировано',socCash(r.unfilledCredit))}${socLine('Остаток долга',socCash(r.firmCredit))}</div>
 <div>${socLine('Долг при банкротстве',socCash(r.businessDefaults))}${socLine('Получено за залог',socCash(r.recovered))}${socLine('Убыток кредиторов',socCash(r.businessDefaults-r.recovered))}</div></div>
 <small>Банки оценивают выручку, оборудование и запасы. Отдельно учтено ${socCash(r.collateralRecovery)} внешнего покрытия непогашенных операционных расходов при закрытии.</small></section>
 <section class="card"><h2>Предприятия с крупнейшим штатом</h2>
 ${table(['№','Отрасль','Осн. семья','Штат','Деньги, $','Долг, $','Прибыль до налога, $','Дивиденды, $'],r.companies.map(v=>socRow([v.id,socIndustryNames[v.sector],v.home||'Внешняя',v.workers,socNum(v.cash),socNum(v.debt),socNum(v.result),socNum(v.dividend)])).join(''))}
 <p>На крупнейшее предприятие приходится ${socNum(r.portfolioShare,2)}% штатных мест. Вакансии входят в это число.</p>
 <h3>Новые предприятия</h3>
 ${r.founders.length?table(['№','Основатель','Семья','Отрасль','Вклад, $','Долг, $','К декабрю'],r.founders.map(v=>socRow([v.id,v.person,v.owner,socIndustryNames[v.sector],socNum(v.cost),socNum(v.debt),v.closed?'Закрыто':'Работает'])).join('')):'<p>В этом году новых предприятий нет.</p>'}
 <small>До десяти примеров. Каждый основатель вложил деньги семьи, первая закупка сырья проходит до найма.</small></section>
 <section class="card"><h2>Сверка за ${r.year} год</h2><p>Плюс означает приток, минус — отток. Внешние операции включают торговлю, доходы у других работодателей и платежи по сделкам с внешними собственниками.</p>
 <div class="socGrid"><div>${flows(r.sectors,Object.fromEntries(Object.entries(socBalances).slice(0,5)))}</div><div>${flows(r.sectors,Object.fromEntries(Object.entries(socBalances).slice(5)))}</div></div>
 ${r.stateDefault?flows(r.sectors,{localNotes:'Списание требований местных банков',externalNotes:'Списание внешних требований'}):''}
 ${r.continuedOther?flows(r.sectors,{outsideIncome:'Источник прочих поступлений семей'}):''}
 ${r.bankAid?flows(r.sectors,{bankCapital:'Пополнение капитала банков',outsideCapital:'Взнос внешнего фонда'}):''}
 ${r.depositLoss||r.depositYield?flows(r.sectors,{accountAdjustment:'Списания вкладов за вычетом дохода по вкладам',insuranceFund:'Выплаты страхового фонда'}):''}
 ${socLine('Расхождение за год',socMoneyCents(r.sectorError))}
 <div class="socGrid"><div>${socLine('Налог на прибыль',socCash(r.corporateTax))}${socLine('Субсидии компаниям',socCash(r.support))}${socLine('Заказы штата',socCash(r.orders))}</div>
 <div>${socLine('Оборот экспорта',socCash(r.exportSales))}${socLine('Импорт',socCash(r.importsPaid))}${socLine('Зарплаты у внешних работодателей',socCash(r.outsidePay))}</div></div>
 <button class="link" onclick="socMonthsFile()">Все месяцы и ветки · CSV ↓</button></section>`
}
function socMonthsFile(){
 const rows=Object.entries(socState.out.paths).flatMap(([path,v])=>v.rows.slice(1).flatMap(r=>r.months.map(row=>({path,year:r.year,...row}))))
 const names=Object.keys(rows[0])
 const cents=new Set(['households','plants','banks','government','outside','error','payroll','shared','loans','loss','recovered','denied','lent','repaid','imported','exports','rescue','publicInterest'])
 const labels=names.map(k=>cents.has(k)?k+'_cents':k==='rate'?'rate_bp':k==='price'?'price_usd':k)
 saveText('PolicyLab-months.csv',[labels.join(','),...rows.map(r=>names.map(k=>r[k]).join(','))].join('\r\n'),'text/csv')
}

const socJusticeMetrics={evasion:'Налоговые нарушения',evasionLoss:'Недоплата налога, $',crimes:'Все нарушения',corruption:'Коррупционные эпизоды',bribes:'Взятки',illegalNet:'Не возвращено по новым делам, $',civilianLoss:'Ущерб семьям до возвратов, $',publicLoss:'Потери бюджета до возвратов, $',bribeCash:'Выплачено взяток, $',investigated:'Новые расследования',convicted:'Доказано в год нарушения',removed:'Отстранённые политики',auditCost:'Расходы на надзор, $',justiceNet:'Итог для бюджета, $'}
const socMarketMetrics={investorDebt:'Долг жилищных компаний, $',investorIssued:'Кредиты под залог за год, $',newSold:'Продано новостроек',housingGain:'Переоценка жилья, $',groupLargest:'Максимум у группы',hiddenBySplit:'Разница между прямым и общим лимитом',reassigned:'Передано дочерним компаниям',structureCost:'Расходы на дочерние компании, $',buyouts:'Выкупы жильцами',unsold:'Без сделки за год',excess:'Сверх лимита на конец года',creditDenied:'Отказы из-за нехватки кредита',defaults:'Взыскание жилья',topInvestor:'Крупнейший частный портфель',biggest:'Крупнейшая компания',rentMean:'Средняя аренда в месяц, $',pool:'Остаток фонда, $',credit:'Доступно для ипотеки, $',built:'Построено за год',deferred:'Отложили переезд из-за дефицита жилья',development:'Остаток на стройку, $',constructionCost:'Строительство за год, $'}
const socShadowMetrics={undeclaredPay:'Скрытые зарплаты, $',payrollTax:'Недоплата с зарплат, $',payrollBack:'Возвращено налогов в год сделки, $',payrollCases:'Соглашения по зарплате',kickbacks:'Откаты подрядчиков',kickbackCash:'Сумма откатов, $',kickbackBack:'Изъято откатов в год сделки, $',linkedProved:'Сговоры, доказанные в том же году',extraSignals:'Новые сигналы после сверки',repeatDeals:'Повторные сделки',favoredFirms:'Подрядчики с приоритетом',favoredOrders:'Заказы за счёт связей, $',barredFirms:'Компании под запретом',blockedOrders:'Неразмещённые заказы, $'}
const socCaseVerdicts={trial:'Передано в суд',proved:'Доказано',dismissed:'Не доказано',unfunded:'Нет средств',hidden:'Нет сигнала'}
const socDealKinds={all:'Все сделки',contract:'Откаты подрядчиков',payroll:'Сокрытие зарплаты'}
function socShadow(o,i){
 const s=socState,rows=o.paths[s.track].rows,r=rows[i]
 const heading=`<div class="spread socSub"><h2>Теневая экономика · ${r.year}</h2>${socTrack()}</div>`
 if(!i)return heading+`<section class="card"><p>Сделки начинаются после первого расчёта зарплат и закупок.</p>${socGoto('shadow',1,'Перейти к 2027 году')}</section>`
 const status=x=>x.status==='unfunded'&&o.scope.conditions.caseYears?'В очереди':socCaseVerdicts[x.status]
 const list=r.jointCases.filter(x=>s.dealType==='all'||x.kind===s.dealType)
 const pick=Math.min(s.deal,Math.max(0,list.length-1)),x=list[pick]
 const intro=`<div class="socStats">
 ${socCard('Скрытые зарплаты','$'+socCompact(r.undeclaredPay),socNum(r.payrollCases)+' соглашений')}
 ${socCard('Откаты',socCash(r.kickbackCash),socNum(r.kickbacks)+' платежей чиновникам')}
 ${socCard('Доказано в год сделки',socNum(r.linkedProved),'Из '+socNum(r.payrollCases+r.kickbacks)+' сделок')}
 ${socCard('Заказы за счёт связей','$'+socCompact(r.favoredOrders),'Поставщиков с приоритетом · '+r.favoredFirms)}</div>`
 const detail=()=>{
  if(!x)return '<p>По выбранному фильтру в этом году нет сделок.</p>'
  const tender=x.kind==='contract',next=rows[i+1]?.tenderAwards.find(a=>a.firm===x.business)
  const outcome=x.until?'Компания исключена из закупок с '+(r.year+1)+' по '+x.until+' год включительно.':
   x.status==='proved'?'Связь раскрыта. Преимущество отменено.':!rows[i+1]?'Следующий год за пределами расчёта.':
   next?'За счёт приоритета в '+(r.year+1)+' году добавилось заказов на '+socCash(next.extra)+'.':'К началу следующего года связь с должностным лицом утрачена.'
  return `<div class="socTrail"><div><small>${tender?'Владелец подрядчика':'Работник'}</small><b>Житель №${tender?x.partner:x.person}</b>
  <span>Семья №${tender?x.owner:x.household} · ${tender?'заказы '+socCash(x.orders):'скрыто '+socCash(x.wages)}</span></div>
  <div><small>${tender?'Откат':'Удержанный налог'}</small><b>${socCash(x.amount)}</b><span>Фирма №${x.business}${x.repeat?' · повторно':''}</span></div>
  <div><small>${tender?'Должностное лицо':'Владелец фирмы'}</small><b>Житель №${tender?x.person:x.partner}</b>
  <span>Семья №${tender?x.household:x.owner} · ${tender?esc(o.parties[x.party]):'доля '+socCash(x.partnerShare)}</span></div></div>
  <p><b>${status(x)}</b>${x.matched?' · сигнал поступил при сверке':''}. Возвращено в казну ${socCash(x.returned)}, штрафы ${socCash(x.fine)}.
  ${tender?outcome:'Из удержанного налога работнику приходилось '+socCash(x.amount-x.partnerShare)+', владельцу '+socCash(x.partnerShare)+'.'}</p>`
 }
 return heading+intro+`<section class="card"><div class="spread"><h2>Участники сделки</h2>
 <select aria-label="Вид сделки" onchange="socState.dealType=this.value;socState.deal=0;socRender()">${options(socDealKinds,s.dealType)}</select></div>
 ${list.length?`<select class="socDealPicker" aria-label="Выбрать сделку" onchange="socState.deal=Number(this.value);socRender()">${list.map((item,k)=>`<option value="${k}" ${k===pick?'selected':''}>${item.kind==='contract'?'Откат':'Зарплата'} · фирма №${item.business} · ${socCash(item.amount)} · ${status(item)}</option>`).join('')}</select>`:''}
 ${detail()}<small>Показаны все откаты и до 12 соглашений по зарплатам за год. В итогах учтены все сделки.</small>
 ${r.courtMode?`<p>Здесь показаны новые сделки и платежи в год сделки. Поздние возвраты и штрафы входят в общие итоги суда за год окончательного решения.</p>${socGoto('justice',i,'К судебным решениям')}`:''}
 <button class="link" onclick="socDealsFile()">Выборка сделок по годам · CSV ↓</button></section>
 <div class="socGrid"><section class="card"><h2>Зарплаты и налоги</h2>
 ${socLine('Удержано из начисленного налога',socCash(r.payrollTax))}${socLine('Получили работники',socCash(r.payrollTax-r.ownerCut))}
 ${socLine('Получили владельцы',socCash(r.ownerCut))}${socLine('Возвращено в бюджет',socCash(r.payrollBack))}
 ${socLine('Не взыскано в год сделки',socCash(r.payrollTax-r.payrollBack))}
 <p>Зарплата уже выплачена предприятием. Участники делят экономию на налоге. Эта сумма входит в общую недоплату налогов.</p></section>
 <section class="card"><h2>Влияние на закупки</h2>
 ${socLine('Оплачено поставщикам',socCash(r.orders))}${socLine('Из них за счёт связей',socCash(r.favoredOrders))}
 ${socLine('Под запретом в этом году',socNum(r.barredFirms))}${socLine('Новые отстранения со следующего года',socNum(r.newBans))}
 ${socLine('Не закуплено из-за запретов',socCash(r.blockedOrders))}
 <p>Заказы по связям измерены относительно обычного распределения тех же партий. Каждый чиновник влияет только на свою долю. Откат оплачивает владелец из дивидендов.</p></section></div>
 <section class="card"><h2>Проверки и последствия</h2>
 <div class="socGrid"><div>${socLine('Охват сверкой',r.crosscheck+'%')}${socLine('Дополнительные сигналы',socNum(r.extraSignals))}
 ${socLine('Новые сигналы без проверки в этом году',socNum(r.casesReported-r.investigated))}</div>
 <div>${socLine('Повторные соглашения',socNum(r.repeatDeals))}${socLine('Изъято откатов',socCash(r.kickbackBack))}
 ${socLine('Штрафы за сговор',socCash(r.linkedFines))}</div></div>
 ${socGoto('justice',i,'Все нарушения и бюджет проверок')}
 ${r.tenderAwards.length?`<details><summary>Заказы и санкции по поставщикам · ${r.tenderAwards.length}</summary>${table(['Фирма','Статус','Заказы, $','Из них по связям, $'],r.tenderAwards.map(a=>socRow([a.firm,a.barred?'Отстранена':'Приоритет',socNum(a.orders,2),socNum(a.extra,2)])).join(''))}</details>`:''}</section>
 ${socTrend(o,i,socShadowMetrics,'shadowMetric')}`
}
function socDealsFile(){
 const keys=['kind','business','person','household','partner','owner','office','wages','orders','amount','partnerShare','repeat','matched','status','returned','fine','until']
 const entries=Object.entries(socState.out.paths).flatMap(([path,v])=>v.rows.slice(1).flatMap(r=>r.jointCases.map(c=>[path,r.year,...keys.map(k=>c[k]??'')].join(','))))
 saveText('PolicyLab-deals-sample.csv',[['path','year',...keys].join(','),...entries].join('\r\n'),'text/csv')
}

const courtModes=['Решение следователя','Суд без апелляции','Суд с апелляцией']
const courtKeys=['courtMode','courtShare','courtYears','appealRate','wrongSuspect']
const courtMetrics={
 courtLimit:'Предел расходов на суд, $',courtCost:'Потрачено на суд, $',trialCost:'Первая инстанция, $',appealCost:'Пересмотр, $',
 courtFiled:'Передано в суд',mistakenFiled:'Ошибок опознания',trialHeard:'Рассмотрено в первой инстанции',firstConvicted:'Первичных обвинительных решений',
 wrongFirst:'Осуждены по ошибке в первой инстанции',firstErrors:'Ошибок первой инстанции',trialPending:'Ожидают суда',trialExpired:'Истёк срок суда',trialUnavailable:'Выбыли до суда',
 appealFiled:'Подано жалоб',defenceAppeals:'Жалоб защиты',appealHeard:'Рассмотрено жалоб',appealPending:'Ожидают пересмотра',
 appealExpired:'Истёк срок обжалования без рассмотрения',appealUnavailable:'Выбыли до пересмотра',reversed:'Решение изменено',
 corrected:'Исправлено ошибок',introduced:'Новых ошибок при пересмотре',wrongCleared:'Оправданы ошибочно осуждённые',
 appealErrorsBefore:'Ошибок до пересмотра',appealErrorsAfter:'Ошибок после пересмотра',
 finalCases:'Окончательных решений',finalConvicted:'Окончательных обвинительных решений',wrongFinal:'Ошибочно осуждены окончательно',
 falseAcquittals:'Оправданы виновные',wrongFines:'Взыскано с невиновных, $',delayYears:'Сумма сроков до решения, лет',
 restitutionDue:'Назначено к возврату, $',fineDue:'Назначено штрафов, $',uncollected:'Не взыскано, $',courtBans:'Запреты на контракты по суду'
}
function courtPreset(afterRejection=false){
 const s=socInit()
 if(s.loading||fixed)return
 s.conditions={...socInitial(),...foundationPreset,incomeLink:100,careMode:4,outlook:2,courtMode:2}
 s.debateSettings=afterRejection?s.conditions:null
 s.years=6;s.open=true;s.dirty=true;s.error=''
 socView()
}
function courtSettings(s,item){
 if(typeof foundationView!=='function')return ''
 return `<div class="spread"><h3>Суд и исполнение решений</h3><button type="button" onclick="courtPreset()">Общий эксперимент 0.34</button></div>
 <div class="socSettings">
 <label>Кто решает дело<select aria-label="Кто решает дело" onchange="socState.conditions['courtMode']=Number(this.value);socChanged()">${options(courtModes,s.conditions.courtMode)}</select></label>
 ${courtKeys.slice(1).map(k=>item([k,socAssumptions[k]])).join('')}</div>
 <small>Кнопка 0.34 задаёт шесть лет и включает суд с апелляцией в условиях 0.33. Текст закона сохраняется. Суд получает часть общего бюджета надзора. Жалобы рассматриваются первыми. Каждый этап начинается со следующего года. Пока идёт пересмотр, взысканий и запретов нет.</small>`
}
async function compareCourt(){
 if(fixed||repState.busy||repWorking()||socState.loading||socState.dirty)return
 repPin('assumptions')
 repState.pinned.conditions.courtMode=socState.conditions.courtMode===2?1:0
 await repEnter('many')
}
function courtCSV(){
 const o=socState.out,c=o.scope.conditions
 const metrics=['casesReported','investigated','lateInvestigated','pendingCases','expiredCases','unavailableCases','auditAvailable','auditCost',
  ...Object.keys(courtMetrics),'lateRestored','latePublicRestored','lateFines','lateRemoved','justiceNet']
 const rows=[['path','year',...courtKeys,...metrics]]
 for(const [path,panel] of Object.entries(o.paths))for(const r of panel.rows.slice(1))
  rows.push([path,r.year,...courtKeys.map(k=>c[k]),...metrics.map(k=>r[k])])
 saveText('PolicyLab-034-justice.csv',rows.map(row=>row.join(',')).join('\r\n'))
}
function courtSummary(o,i,r){
 if(!r.courtMode)return ''
 const c=o.scope.conditions,previous=o.paths[socState.track].rows[i-1]
 const n=x=>socNum(x),appeals=r.courtMode===2
 const mean=r.finalCases?socNum(r.delayYears/r.finalCases,2)+' г.':'пока нет решений'
 const queue=(name,k,added)=>socRow([name,previous[k+'Pending']||0,added,r[k+'Heard'],r[k+'Expired'],r[k+'Unavailable'],r[k+'Pending'],socCash(r[k+'Cost'])])
 const outcome=x=>x?'Осуждён':'Оправдан'
 const examples=r.courtCases.map(x=>socRow([x.year,x.filed,x.actor,x.person+(x.mistaken?' · ошибка':''),x.trial+' · '+outcome(x.first),
  x.appeal?x.appeal+' · '+outcome(x.proved):x.proved==null?'Ждёт пересмотра':'Без жалобы',socCash(x.amount),socCash(x.returned),socCash(x.fine)])).join('')
 return `<section class="card">
 <div class="spread"><h2>${courtModes[r.courtMode]} · ${r.year}</h2><button onclick="courtCSV()">Итоги по годам · CSV</button></div>
 <div class="socStats">
 ${socCard('Окончательных решений',n(r.finalCases),'Средний срок от сигнала · '+mean)}
 ${socCard('Обвинительных',n(r.finalConvicted),'Ошибочно осуждены · '+n(r.wrongFinal))}
 ${socCard('Оправдательных',n(r.finalCases-r.finalConvicted),'Оправданы виновные · '+n(r.falseAcquittals))}
 ${socCard('Не взыскано',socCash(r.uncollected),'Взыскано · '+socCash(r.lateRestored+r.lateFines))}</div>
 <h3>Движение дел за год</h3>
 ${table(['Этап','Было','Поступило','Рассмотрели','Истёк срок','Выбыли','Осталось','Расход'],
 queue('Суд','trial',r.courtFiled)+(appeals?queue('Апелляция','appeal',r.appealFiled):''))}
 <p>В суд передают и новые, и дела прошлых лет. Слушания начинаются со следующего года. На каждый этап даётся до ${c.courtYears} лет. Если срок истёк или обвиняемый выбыл, дело закрывается без санкций.</p>
 ${!fixed&&!socState.dirty?`<button onclick="compareCourt()">${appeals?'Сравнить с судом без апелляции':'Сравнить с решением следователя'}</button>`:''}
 </section>
 <div class="socGrid">
 <section class="card"><h3>${appeals?'Что изменил пересмотр':'Первая инстанция'}</h3>
 ${socLine('Ошибок опознания при передаче в суд',n(r.mistakenFiled))}
 ${socLine('Ошибок первой инстанции',n(r.firstErrors)+' из '+n(r.trialHeard))}
 ${appeals?`${socLine('Жалобы защиты / обвинения',n(r.defenceAppeals)+' / '+n(r.appealFiled-r.defenceAppeals))}
 ${socLine('Ошибок в тех же '+n(r.appealHeard)+' делах до и после пересмотра',n(r.appealErrorsBefore)+' → '+n(r.appealErrorsAfter))}
 ${socLine('Исправлено / внесено ошибок',n(r.corrected)+' / '+n(r.introduced))}
 ${socLine('Снято ошибочных обвинительных решений',n(r.wrongCleared))}`:''}
 <small>Модель знает, кто совершил нарушение. Суд может как осудить другого человека, так и оправдать виновного. Состав рассмотренных дел зависит от очереди.</small></section>
 <section class="card"><h3>Исполнение решений</h3>
 ${socLine('Назначено к возврату / возвращено',socCash(r.restitutionDue)+' / '+socCash(r.lateRestored))}
 ${socLine('Назначено штрафов / взыскано',socCash(r.fineDue)+' / '+socCash(r.lateFines))}
 ${socLine('В том числе с невиновных',socCash(r.wrongFines))}
 ${socLine('Запреты на контракты',n(r.courtBans))}
 ${socLine('Суд потратил / лимит',socCash(r.courtCost)+' / '+socCash(r.courtLimit))}
 <small>Взыскание происходит один раз после окончательного решения. Если денег не хватает, остаток не переносится в долг.</small></section></div>
 <section class="card"><h3>Судебные решения по делам</h3>
 ${examples?table(['Сигнал','Передача','Нарушитель','Обвиняемый','Суд','Апелляция','Сумма','Возврат','Штраф'],examples)+'<small>До 12 примеров. Сначала показаны пересмотры с изменением решения и ошибки опознания. Итоги выше учитывают все дела.</small>':'<p>В этом году слушаний не было.</p>'}
 </section>`
}
const socExtra={...socShadowMetrics,...socPlanMetrics,...outlookMetrics,...courtMetrics,...socProductionMetrics,...socJusticeMetrics,...socMarketMetrics}
function socTrend(o,i,keys,field){
 const s=socState
 return `<section class="card"><div class="spread"><h2>Сравнение траекторий</h2><select aria-label="Динамика показателя" onchange="socState.${field}=this.value;socRender()">${options(keys,s[field])}</select></div>
 ${socChart(o,s[field],i)}<small>Одинаковые исходные семьи и случайные события. Прочерк означает отсутствие измерения за этот год.</small></section>`
}
function socJustice(o,i){
 const s=socState,rows=o.paths[s.track].rows,r=rows[i],c=o.scope.conditions
 const caption=`<div class="spread socSub"><h2>Преступность и власть · ${r.year}</h2>${socTrack()}</div>`
 if(!i)return caption+`<section class="card"><p>По итогам выборов назначено ${r.politics.officeholders} человек. Первые данные о нарушениях появятся в 2027 году.</p>${socGoto('justice',1,'К первому году')}</section>`
 const civilBack=r.restored-r.publicRestored+r.lateRestored-r.latePublicRestored,missing=r.crimes-r.casesReported
 const sum=k=>rows.slice(1,i+1).reduce((a,b)=>a+b[k],0)
 const status={trial:'Передано в суд',proved:'Доказано',dismissed:'Не доказано',unfunded:c.caseYears?'В очереди':'Нет средств',hidden:'Нет сигнала'}
 const steps=[['Нарушения',r.crimes],['Поступил сигнал',r.casesReported],['Проверено',r.investigated],...(r.courtMode?[]:[['Доказано',r.convicted]])]
 const districts=o.scope.layout.districts,lower=districts.reduce((n,d)=>n+d.house,0),upper=districts.reduce((n,d)=>n+d.first+d.second,0)
 const subject=x=>x.office?(x.office===lower+upper+1?'Губернатор':x.office>lower?'Сенатор':'Депутат')+' · '+o.parties[x.party]:'Житель'
 return caption+`
 ${courtSummary(o,i,r)}
 <div class="socStats">${socCard('Нарушения',socNum(r.crimes),socNum(r.civilianCases)+' со стороны граждан')}${socCard('Коррупция',r.corruption,'Взяток и откатов · '+(r.bribes+r.kickbacks))}${socCard('Отстранены',r.removed,'За весь срок · '+sum('removed'))}${socCard('Не возвращено','$'+socCompact(r.illegalNet),'По новым делам')}</div>
 <div class="socGrid">
 <section class="card"><h2>${r.courtMode?'Новые сигналы и проверки':'От нарушения до решения'}</h2>
 <div class="socBars">${steps.map(([label,n])=>`<div><span>${label}</span><div><i style="width:${100*n/Math.max(1,r.crimes)}%"></i></div><b>${socNum(n)}</b></div>`).join('')}</div>
 <p>Без сигнала · ${missing}. Новых без проверки в этом году · ${r.casesReported-r.investigated}.${r.courtMode?' После проверки дело передают в суд.':' Недостаточно доказательств · '+(r.investigated-r.convicted)+'.'}</p>
 ${socLine('Бюджет надзора',socCash(r.auditAvailable))}${socLine('Потрачено по $1 500 за дело',socCash(r.auditCost-(r.courtCost||0)))}
 ${o.scope.conditions.caseYears?socLine('Из прошлых лет проверено',socNum(r.lateInvestigated))+socLine('В очереди на конец года',socNum(r.pendingCases))+socGoto('foundation',i,'Бюджет и ход дел'):''}
 <small>Наблюдатель видит все события. Избиратели узнают о доказанных нарушениях.</small></section>
 <section class="card"><h2>Куда ушли деньги</h2><p>Потоки за ${r.year} год в долларах 2026 года.</p>
 ${socLine('От пострадавших семей',socCash(r.civilianLoss))}${socLine('Возвращено семьям',socCash(civilBack))}
 ${socLine('Недоплата налогов · '+r.evasion+' случаев',socCash(r.evasionLoss))}${socLine('Присвоено из казны',socCash(r.embezzlement))}${socLine('Взятки из касс компаний',socCash(r.bribeCash))}${socLine('Откаты из дивидендов',socCash(r.kickbackCash))}
 ${socLine('Возвращено и изъято в казну',socCash(r.publicRestored+r.latePublicRestored))}${socLine('Собрано штрафов',socCash(r.fines+r.lateFines))}
 ${socLine('Итог для бюджета с расходами',socDiff(r.justiceNet)+' $')}
 <small>У нарушителей осталось за весь срок ${socCash(sum('illegalNet')-sum('lateRestored'))} до штрафов. Сумма штрафов за тот же период — ${socCash(sum('fines')+sum('lateFines'))}.</small></section></div>
 ${socGoto('shadow',i,'Посмотреть скрытые выплаты и заказы')}${socTrend(o,i,r.courtMode?{...courtMetrics,...socJusticeMetrics}:socJusticeMetrics,'crimeMetric')}
 <section class="card"><h2>Дела и участники</h2><p>До 12 эпизодов за год. В начале списка — дела выбранной семьи и политиков. Участники вымышлены.</p>
 ${r.cases.length?table(['Получатель','Житель / семья','Источник','Доход, $','Возврат, $','Штраф, $','Итог'],r.cases.map(x=>socRow([subject(x),x.person+' / '+x.household,x.kind==='contract'?'Подрядчик №'+x.business:x.kind==='payroll'?'Зарплата · фирма №'+x.business:x.sponsor?'Компания «'+x.sponsor+'»':x.office?'Бюджет':x.kind==='tax'?'Недоплата налога':'Семья №'+x.victim,socNum(x.amount),socNum(x.returned),socNum(x.fine),status[x.status]])).join('')):'<p>В этом году эпизодов нет.</p>'}
 <div class="socGrid"><div><h3>Последствия для власти</h3><p>Отстранение после доказанной коррупции. Дальше партия теряет поддержку. Эффект затухает с каждым годом.</p>
 ${socLine('Занято должностей',r.politics.officeholders)}${socLine('Губернатор',r.politics.governorPerson?'Житель №'+r.politics.governorPerson:'—')}${socLine('Средняя поправка за скрытые взятки',socDiff(r.politics.illicitPressure,3)+' п. п.')}</div>
 <div><h3>Условия этого года</h3>${socLine('Выявление',r.oversight+'%')}${socLine('Штраф',r.sanction+'%')}${socLine('Оценка риска наказания агентами',socNum(r.realizedRisk,2)+'%')}
 <small>Базовый риск граждан · ${c.citizen}%. Политиков · ${c.official}%. Это множители исходных частот.</small></div></div></section>`
}

function socTryStress(key){
 const s=socState
 if(s.loading||fixed)return
 const preset=s.stress.scenarios[key]
 s.law={version:1,clauses:socCopy(preset.clauses)}
 s.editor='form';s.conditions={...socInitial(),...preset.settings}
 s.years=s.stress.years;s.channels=Object.fromEntries(Object.keys(socChannels).map(k=>[k,true]))
 s.branch=0
 return socRun(false,false,false,true)
}
function socStressResults(t){
 if(!t)return ''
 const cases=Object.entries(t.scenarios)
 return `<section class="card"><div class="spread"><h2>Проверка на разных населениях</h2><small>${cases.length*t.seeds.length} экспериментов</small></div>
 <p>Отдельная серия для Колорадо. В каждом сценарии ${t.seeds.length} населений по ${socNum(t.homes)} семей, по ${t.years} лет. В таблице приведены средние при введении закона без голосования. Лимит в жилищных сценариях составляет 80 объектов.</p>
 ${table(['Сценарий','Макс. у фирмы','Макс. у группы','Скрыто дроблением','Без покупателя','Макс. у группы в 2029','Фирм создано за период'],cases.map(([k,a])=>{
  const label=fixed?esc(a.title):`<button class="link" onclick="socTryStress('${k}')">${esc(a.title)}</button>`
  return socRow([label,...['firstDirect','firstGroup','firstHidden','firstUnsold','group2029','newAffiliates'].map(v=>k==='deficit'?'—':socNum(a.averages[v],1))])
 }).join(''))}
 <small>Первые четыре показателя относятся к 2027 году. Дробление показывает разницу между превышением по группам и по прямым собственникам. В строке перехода к общему контролю группы получают два года до смены правила.</small>
 <h3>Деньги и нарушения за десять лет</h3>
 ${table(['Сценарий','Расходы на дочерние фирмы, $','Проверки','Коррупция','Откаты','Не возвращено до штрафов, $','Долг бюджета в конце, $'],cases.map(([k,a])=>socRow([esc(a.title),...['structureCost','investigated','corruption','kickbacks','illegalNet','debt'].map(v=>socNum(a.averages[v],1))])).join(''))}
 ${fixed?'':`<p>Нажмите название сценария в первой таблице для нового расчёта на текущем населении. Это заменит проект и начальные условия. Серия выше останется прежней.</p>`}
 <small>В сценарии без денег на проверки повышены риски для чиновников и подрядчиков. При выплате каждому отключены новые кредиты фирмам. Сценарии проверяют поведение симулятора в заданных условиях.</small></section>`
}
function socAudit(o,i){
 const s=socState,path=o.paths[s.track],r=path.rows[i],status=path.audit
 const heading=`<div class="spread socSub"><h2>Проверки · ${r.year}</h2>${socTrack()}</div>`
 const cards=`<div class="socStats">${socCard('Сверки за весь период',socNum(status.total),socNum(status.months)+' месяцев расчётов')}
 ${socCard('Обход прямого лимита',socNum(status.gaps),'Лет с разницей по группам')}
 ${socCard('Без покупателя',socNum(status.shortages),'Лет с непроданными объектами')}
 ${socCard('Долг бюджета',socNum(status.deficits),'Лет с отрицательным балансом')}</div>`
 const summary=`<section class="card"><h2>Что именно сверено</h2>
 <p>Сопоставляем денежные проводки с изменением остатков, реестр жилья с числом объектов, продажи с платежами покупателей, нарушения с возвратами, а должности и голоса с поимёнными решениями. Сверяем численность жителей с рождениями, смертями и миграцией, число детей с данными об опеке, начисления алиментов с выплатами и остатками долга. Проверяем исключение отстранённых подрядчиков и исполнение норм по календарю.</p>
 <small>При несовпадении расчёт прерывается. Успешная сверка подтверждает внутреннюю согласованность. Реалистичность поведения и соответствие реальным данным требуют отдельных проверок.</small></section>`
 const results=socStressResults(o.stressStudy||s.stress)
 if(!i)return heading+cards+`<section class="card"><h2>Исходный год</h2><p>Годовые проверки начинаются в 2027 году.</p>${socGoto('audit',1,'К первому году')}</section>`+summary+results
 const cfg=o.scope.conditions
 const basis=r.capValue==null?'Лимит не действует':r.consolidated?'По группе под общим контролем':'По каждой компании отдельно'
 const totals=new Map()
 for(const f of r.firms)if(f.controller){
  const g=totals.get(f.controller)||{n:0,units:0,largest:0}
  g.n++;g.units+=f.units;g.largest=Math.max(g.largest,f.units);totals.set(f.controller,g)
 }
 const owners=[...totals].sort((a,b)=>b[1].units-a[1].units)
 return heading+cards+`<section class="card"><div class="spread"><h2>Прямое и общее владение</h2>${socGoto('market',i,'Рынок жилья')}</div>
 <p>${basis}${r.capValue==null?'':' · '+socNum(r.capValue)+' объектов'}. ${cfg.affiliate?'Владельцы могут создавать дочерние компании. Регистрация стоит '+socCash(cfg.filing)+', ежегодное содержание — $3 600.':'Создание дочерних компаний отключено в условиях.'}</p>
 <div class="socGrid"><div>${socLine('Максимум у одной компании',socNum(r.biggest))}${socLine('Максимум у группы',socNum(r.groupLargest))}
 ${socLine('Превышение по компаниям',r.capValue==null?'—':socNum(r.directExcess))}${socLine('Превышение по группам',r.capValue==null?'—':socNum(r.groupExcess))}
 ${socLine('Разница в числе объектов',r.capValue==null?'—':socNum(r.hiddenBySplit))}</div>
 <div>${socLine('Создано дочерних компаний',socNum(r.newAffiliates))}${socLine('Передано им объектов',socNum(r.reassigned))}
 ${socLine('Регистрация и содержание',socCash(r.structureCost))}${socLine('Не оплачено за содержание',socCash(r.managementDue))}
 ${socLine('Взыскано / начислено по лимиту',socCash(r.complianceFines)+' / '+socCash(r.complianceDue))}</div></div>
 ${r.hiddenBySplit>0&&!r.consolidated?`<p class="note warn">При общем контроле под лимит дополнительно попало бы ${socNum(r.hiddenBySplit)} объектов. При действующем правиле это само по себе не считается нарушением.</p>`:''}
 ${owners.length?table(['Контролирующая семья','Компаний','Макс. у одной','Всего жилья','Сверх общего лимита'],owners.map(([id,g])=>socRow(['№'+id,socNum(g.n),socNum(g.largest),socNum(g.units),r.capValue==null?'—':socNum(Math.max(0,g.units-r.capValue))])).join('')):'<p>Нет компаний с известным контролем.</p>'}
 <small>Суммируются только компании с общей контролирующей семьёй. Неизвестные собственники считаются отдельно. Личное жильё и частные инвестиции семьи в лимит компаний не входят.</small></section>
 <section class="card"><h2>Где не хватило ресурсов</h2><div class="socGrid"><div>
 ${socLine('Объекты без покупателя',socNum(r.unsold))}${socLine('Отказано в ипотеке',socNum(r.creditDenied))}${socLine('Не взыскано штрафов за превышение',socCash(r.unpaidCompliance))}
 ${socLine('Баланс бюджета',socCash(r.budget))}</div><div>
 ${socLine('Новые сигналы без проверки в этом году',socNum(r.casesReported-r.investigated))}${socLine('Откаты подрядчиков',socNum(r.kickbacks))}
 ${socLine('Невозвращённый доход до штрафов',socCash(r.illegalNet))}${socLine('Вакансии во власти',socNum(1+r.politics.house.concat(r.politics.senate).reduce((a,b)=>a+b,0)-r.politics.officeholders))}</div></div>
 <small>Дефицит средств может оставить объекты у прежних владельцев, а сообщения о нарушениях без проверки. Такие результаты сохраняются в расчёте.</small></section>`+summary+results
}

function socMarket(o,i){
 const s=socState,r=o.paths[s.track].rows[i],c=o.scope.conditions,initial=o.paths.base.rows[0]
 const caption=`<div class="spread socSub"><h2>Рынок жилья · ${r.year}</h2>${o.paths[s.track].titles?socGoto('titles',i,'История жилья'):''}${socTrack()}</div>`
 const scale=`<p>В начале ${socNum(initial.corporate)} объектов у ${initial.firms.length} компаний. ${o.affected==null?'Лимит не задан.':'По начальному портфелю и первой ставке сверх лимита '+socNum(o.affected)+' ('+socNum(100*o.affected/Math.max(1,initial.corporate),1)+'%).'} Крупнейшая компания владеет ${socNum(initial.biggest)} объектами (${socNum(100*initial.biggest/Math.max(1,initial.corporate),1)}% корпоративного фонда). Вес неравномерного распределения · ${o.scope.conditions.concentration}%.</p>`
 if(!i)return caption+`<section class="card">${scale}${socCompanies(r.firms)}${socGoto('market',1,'Первый год')}</section>`
 return caption+`<div class="socStats">${socCard('К продаже за год',socNum(r.forced),'Включая прошлые обязательства')}${socCard('Купили жильцы',socNum(r.buyouts),'Из обязательных продаж')}${socCard('Кооператив',socNum(r.coop),socCash(r.cooperativeCost))}${socCard('Без сделки',socNum(r.unsold),'Остаются у владельца')}</div>
 <section class="card">${scale}
 <div class="socGrid"><div><h3>Исполнение закона</h3>
 ${socLine('Действующий лимит',r.capValue==null?'—':socNum(r.capValue)+(r.consolidated?' на группу':' на компанию'))}
 ${socLine('Крупнейшая группа',socNum(r.groupLargest))}
 ${socLine('Разница по группам',socGoto('audit',i,socNum(r.hiddenBySplit)+' объектов'))}
 ${socLine('Сверх лимита на конец года',socNum(r.excess))}${socLine('Последний год исполнения',r.deadline??'—')}
 ${socLine('Взыскано с компаний',socCash(r.complianceFines))}${socLine('Остаток фонда выкупа',socCash(r.pool))}
 <small>Выкуп за ${c.offer}% оценки. Исходная готовность жильцов · ${c.takeup}%. По истечении срока непроданное жильё остаётся на балансе. Начисляется до $1 200 за объект в год.</small></div>
 <div><h3>Деньги кредиторов</h3>${socLine('Ипотека выдана',socCash(r.issued))}${socLine('Не хватило кредита',socNum(r.creditDenied))}${socLine('Взыскано объектов',r.defaults)}${socLine('Потери кредиторов',socCash(r.bankLoss))}${socLine('Осталось для выдачи',socCash(r.credit))}</div></div></section>
 ${socTrend(o,i,socMarketMetrics,'marketMetric')}
 <section class="card"><h2>Хватает ли жилья для новых семей</h2>
 <p>Сначала заселяются свободные объекты в районе. Стройку кооператив оплачивает из накопленной выручки по аренде за вычетом расходов. Если средств не хватает, молодой житель остаётся с семьёй и может попробовать снова.</p>
 <div class="socGrid"><div>${socLine('Начали жить отдельно',socNum(r.departures))}${socLine('Отложили переезд',socNum(r.deferred))}${socLine('Построено за год',socNum(r.built))}${socLine('Пустует на конец года',socNum(r.units-r.homes))}</div>
 <div>${socLine('Стройка за год',socCash(r.constructionCost))}${socLine('Поступило от аренды',socCash(r.retainedRent))}${socLine('Содержание пустого жилья',socCash(r.coopVacancy))}${socLine('Остаток на стройку',socCash(r.development))}</div></div>
 <div class="socGrid"><div>${socLine('Свободные участки',socNum(r.land))}${socLine('Материалы со складов, партии',socNum(r.materialLots))}${socLine('Оплата строительных работ',socCash(r.sitePay))}</div><div>
 ${socLine('Нет финансирования',r.blocked.funding)}${socLine('Нет участка',r.blocked.land)}${socLine('Нет рабочих',r.blocked.labour)}${socLine('Не хватает материалов',r.blocked.inputs)}</div></div>
 <small>Затраты на пустующие объекты у компаний · ${socCash(r.firmVacancy)}. У частных инвесторов · ${socCash(r.privateVacancy)}. Фонд выкупа ведётся отдельно.</small></section>
 <section class="card"><h2>Кто скупает жильё</h2><p>Компании и частные инвесторы конкурируют за выставленные объекты. Высокая цена, расходы на управление и нехватка ликвидных средств сокращают спрос.</p>
 <div class="socGrid"><div>${socLine('Куплено компаниями',r.acquired)}${socLine('Частными инвесторами',r.investorPurchases)}${socLine('Было несколько покупателей',r.contested)}</div><div>
 ${socLine('Объектов у семей-инвесторов',r.holdings)}${socLine('Самый крупный частный портфель',r.topInvestor)}${socLine('Крупнейшая компания',r.biggest)}</div></div>
 ${socCompanies(r.firms)}<small>Покупки компаний и выручка от продаж в таблице приведены с начала 2027 года.</small></section>`
}
function socTrack(){
 return `<select aria-label="Ветка расчёта" onchange="socState.track=this.value;socRender()">${options(socBranches,socState.track)}</select>`
}
function socComparison(o,i,field){
 const votes=o.paths.voted.rows.filter(r=>r.politics.formal)
 const precision=field==='gini'?5:1
 return `<div class="socStats">${Object.entries(socPairs).map(([k,name])=>{
   const pair=o.comparisons[k],year=pair.firstDifference[field],value=pair.rows[i].delta[field]
   const sub=value==null?'Нет сопоставимых данных':year&&year<=2026+i?'Первое различие в '+year:'Пока без изменений'
   return socCard(name,socDiff(value,precision),socBranches[pair.left]+' − '+socBranches[pair.right]+'<br>'+sub)
 }).join('')}</div>
 <p>Показаны разницы за ${2026+i} год. Без инициативы проект не попадает в повестку. В ветке «Только обсуждение» сохраняется реакция избирателей и партий. Отказ или перенос срока меняет результат голосования относительно введения по графику.</p>
 <div class="socKey"><b>Внесение · ${o.introduced}</b><span>Голосований · ${votes.length}</span><span>Одобрение · ${o.approved??'нет'}</span><span>Введение после голосования · ${o.effective??'—'}</span><span>Первое применение · ${o.paths.voted.firstApplied??'—'}</span></div>
 ${socGoto('parliament',i,'Состав парламента')} <button class="link" onclick="socComparisonFile()">Разницы по годам · CSV ↓</button>`
}
function socComparisonFile(){
 const o=socState.out,lines=['comparison,left,right,year,metric,delta,firstDifference,introduced,approved,effective,firstApplied']
 for(const [name,c] of Object.entries(o.comparisons))for(const r of c.rows)for(const field of Object.keys(socFields)){
  lines.push([name,c.left,c.right,r.year,field,r.delta[field],c.firstDifference[field],o.introduced,o.approved,o.effective,o.paths.voted.firstApplied].join(','))
 }
 saveText('PolicyLab-comparisons.csv',lines.join('\r\n'),'text/csv')
}
function socEffects(o,i){
 const s=socState,r=o.paths[s.track].rows[i],u=o.paths.base.rows[i],d=o.paths.law.rows[i],v=o.paths.voted.rows[i]
 const first=socCapIndex(o),n=o.paths.law.rows[first],cap=first>=0
 const changes=n?socDiff(n.owners-o.paths.base.rows[first].owners):'—'
 return `<section class="card"><div class="spread"><h2>Четыре траектории</h2><select aria-label="Показатель графика" onchange="socState.field=this.value;socRender()">${options(socFields,s.field)}</select></div>
 <p>К концу ${2026+o.scope.years} года · ${socOutcome(o).toLowerCase()}. До первого применения ветка с голосованием совпадает по экономическим правилам с веткой «Только обсуждение».</p>
 ${socChart(o,s.field,i)}${socComparison(o,i,s.field)}</section>
 ${cap?`<section class="card"><h2>Что будет при введении в ${n.year} году</h2>
 <p>Из ${socNum(n.forced)} объектов, подлежащих продаже в этом году, жильцы выкупят ${socNum(n.buyouts)}, ${socNum(n.coop)} перейдут кооперативу. Без сделки останутся ${socNum(n.unsold)}. Аренда сохраняется. Внешнему покупателю потребуется ${socCash(n.cooperativeCost)}.</p>
 <p>Изменение числа семей в собственном жилье относительно обсуждения без введения — <b>${changes}</b>. В обеих ветках часть семей покупает жильё самостоятельно.</p></section>`:''}
 <section class="card"><h2>Как меняется состав власти · ${r.year}</h2>
 ${table(['Траектория','Явка','Губернатор',...o.parties.map((_,k)=>socParty(o,k))],Object.entries(socBranches).map(([key,name])=>{
   const p=o.paths[key].rows[i].politics
   return socRow([name,p.election?socNum(100*p.turnout/Math.max(1,p.electorate),1)+'%':'—',socParty(o,p.governor),...p.house.map((seats,j)=>seats+' / '+p.senate[j])])
 }).join(''))}
 <small>У каждой партии показаны места в Палате и Сенате. Явка указана только для года выборов. Первые две строки показывают, что меняет само обсуждение.</small></section>
 <section class="card"><h2>Сравнение · ${r.year}</h2>
 ${table(['Показатель',...Object.values(socBranches),'Весь процесс − без инициативы'],Object.entries(socFields).map(([k,name])=>{
 const places=k==='gini'?5:1
 return socRow([name,...[o.paths.absent.rows[i],u,v,d].map(row=>socNum(row[k],places)),socDiff(o.comparisons.process.rows[i].delta[k],places)])
 }).join(''))}
 <p>В декабре 2026 года учтено ${socNum(o.paths.base.rows[0].primaryJobs)} рабочих мест в помесячном расчёте. Вместе с оценкой остальных работающих взрослых по возрастным группам — ${socNum(o.paths.base.rows[0].employees)}. Далее часть занятых работает в местных предприятиях с помесячным расчётом. Заработки остальных относятся к внешним поступлениям.</p>
 ${o.scope.branch?`<p>Декабрь после поправок. Продолжены параметры ${Object.keys(o.scope.carried).join(', ')}. Формулы · ${o.scope.schedules.join(', ')||'—'}. Только в исходном балансе · ${o.scope.skipped.join(', ')||'—'}.</p>`:''}
 <small>Капитал семьи включает жильё за вычетом ипотеки, долю бизнеса, накопления, залог и инвестиции за вычетом долгов. Для Джини и доли верхних 10% отрицательный капитал считается нулевым.</small></section>
 <section class="card"><div class="spread"><h2>Жильё и денежные потоки · ${r.year}</h2>${socTrack()}</div>
 ${i?`<div class="socGrid"><div>${socLine('Обязательные продажи',socNum(r.forced))}${socLine('Из них выкупы жильцами',socNum(r.buyouts))}${socLine('Внешний кооператив',socCash(r.cooperativeCost))}${socLine('Новые покупки компаний',socNum(r.acquired))}${socLine('Средняя аренда в месяц',socCash(r.rentMean))}</div><div>
 ${socLine('Выдано ипотеки',socCash(r.issued))}${socLine('Погашено и закрыто',socCash(r.amortized+r.retired))}${socLine('Подоходный налог',socCash(r.tax))}${socLine('Выплаты жителям',socCash(r.aid))}${socLine('Налог на наследство',socCash(r.inheritTax))}</div></div>`:'<p>Итоги 2026 года служат отправной точкой.</p>'}
 ${socCompanies(r.firms)}<small>Выручка от продаж и покупки в таблице накоплены с 2027 года.</small></section>`
}

const socFamilyCases={
 wardCases:['Опека вне дома',{'child':'Ребёнок','home':'Семья','guardian':'Опекун','trusteeHome':'Семья опекуна','unit':'Жильё №','loan':'Ипотека, $'}],
 divorceCases:['Раздел имущества',{'source':'Семья','destination':'Новая семья','leaver':'Уехал','partner':'Остался','amount':'Передано, $','homeEquity':'Доля в жилье, $','mortgage':'Ипотека, $','arrears':'Передано долгов, $'}],
 supportCases:['Алименты',{'child':'Ребёнок','payer':'Плательщик','source':'От семьи','recipient':'В семью','due':'Начислено, $','paid':'Выплачено, $','remaining':'Остаток долга, $'}],
 estateCases:['Доли наследников',{'source':'От семьи','recipient':'В семью','person':'Наследник','coheirs':'Всего наследников','amount':'Доля, $','tax':'Налог, $','unit':'Жильё №','propertyEquity':'В счёт доли, $','business':'Бизнес, $'}]
}
function socFamilyFile(){
 const fields=[...new Set(Object.values(socFamilyCases).flatMap(([,cols])=>Object.keys(cols)))]
 const lines=[['path','year','event',...fields].join(',')]
 for(const [path,panel] of Object.entries(socState.out.paths))for(const r of panel.rows){
  for(const key of Object.keys(socFamilyCases))for(const c of r[key]||[]){
   lines.push([path,r.year,key,...fields.map(k=>c[k])].join(','))
  }
 }
 saveText('PolicyLab-families.csv',lines.join('\r\n'),'text/csv')
}
function socTransitions(r,i){
 const events=Object.entries(socFamilyCases).map(([key,[title,cols]])=>{
  const cases=r[key]||[]
  if(!cases.length)return ''
  return `<details><summary>${title} · ${cases.length} записей</summary>${table(Object.values(cols),cases.map(c=>socRow(Object.keys(cols).map(k=>
   k==='guardian'&&c[k]==null?'Штат':cols[k].endsWith('$')?socNum(c[k]):c[k]??'—'))).join(''))}</details>`
 }).join('')
 return `<section class="card"><h2>Дети и опека · ${r.year}</h2>
 <div class="socGrid"><div>${socLine('Взрослый в семье',socNum(r.residentCare))}${socLine('Родственник из другой семьи',socNum(r.kinCare))}${socLine('Опека штата',socNum(r.publicCare))}</div>
 <div>${socLine('Семьи без взрослых',socNum(r.trustHomes))}${socLine('Чистый капитал этих семей',socCash(r.trustAssets))}${socLine('Остаток ипотеки',socCash(r.trustDebt))}</div></div>
 <p>Под внешней опекой жильё, долг и сбережения остаются на счёте семьи ребёнка. Штат выделяет $6 900 в год на ребёнка. ${i?'Расходы за год · '+socCash(r.careCost):''}</p></section>
 <section class="card"><h2>Семьи и миграция · ${r.year}</h2>
 <div class="socStats">${socCard('Пары',socNum(r.couples),'На конец года')}${socCard('Разводы',socNum(r.divorces),'Разъезд отложен · '+socNum(r.divorcesWaiting))}
 ${socCard('Прибыли в штат',socNum(r.arrived),'Семьи · '+socNum(r.enterHomes))}${socCard('Выехали из штата',socNum(r.leftState),'Семьи · '+socNum(r.exitHomes))}</div>
 ${i?`<div class="socGrid"><div><h3>Раздел имущества</h3>${socLine('Деньги и фонды',socCash(r.splitAssets))}${socLine('Передано арендных объектов',socNum(r.splitRentals))}${socLine('Не хватило для равного раздела',socCash(r.equityGap))}${socLine('Наследства с несколькими получателями',socNum(r.sharedEstates))}</div>
 <div><h3>Алименты</h3>${socLine('Детей с назначенными выплатами',socNum(r.ordersForChildren))}${socLine('Начислено за год',socCash(r.supportDue))}${socLine('Выплачено с учётом старых долгов',socCash(r.supportPaid))}${socLine('Остаток долга',socCash(r.supportArrears))}${socLine('Списано при закрытии',socCash(r.supportClosed))}</div></div>
 <small>Дети остаются в исходном доме вместе с одним из взрослых. Дом и ипотека сохраняются за этой семьёй. Сумма, которой не хватило для выравнивания долей, показана справочно.</small>
 <h3>Переезды через границу штата</h3>
 <div class="socGrid"><div>${socLine('Жители, приехавшие после 2026 года',socNum(r.firstGenerationArrivals))}${socLine('Семьям не хватило жилья для въезда',socNum(r.entryWait))}${socLine('Ввезли денег',socCash(r.entryCash))}</div>
 <div>${socLine('Погашено ипотек при выезде',socCash(r.exitLoan))}${socLine('Закрыто других долгов',socCash(r.exitBills))}${socLine('Вывезли после расчётов',socCash(r.exitCash))}</div></div>`:'<p>Переезды, разводы и выплаты рассчитываются с 2027 года.</p>'}
 ${events?`<h3>Примеры за ${r.year} год</h3><p>До 20 записей каждого вида за год. Люди, семьи и жильё указаны по номерам.</p>${events}`:''}
 <button class="link" onclick="socFamilyFile()">Семейные события за все годы · выборка CSV ↓</button></section>`
}
function socFamilies(o,i){
 const path=o.paths[socState.track], r=path.rows[i], f=r.profile
 const title=id=>id>=0?'Аренда · '+r.firms[id].name:({'-1':'Кооператив','-2':'В собственности','-3':'Частная аренда','-4':'Без платы'})[id]
 const ancestry=path.inheritances.filter(x=>x.year<=r.year)
 const moved=r.mobility.flat().reduce((a,b)=>a+b,0)
 const sum=k=>path.rows.slice(1,i+1).reduce((a,b)=>a+b[k],0)
 return `<section class="card"><div class="spread"><h2>Поколения · ${r.year}</h2>${socTrack()}</div>
 <div class="socStats">${socCard('Жители',socNum(r.population),'Дети · '+socNum(r.children))}
 ${socCard('Семьи',socNum(r.homes),'Съехались · '+socNum(r.families??0))}
 ${socCard('Рождения',socNum(r.births??0),'Смерти · '+socNum(r.deaths??0))}
 ${socCard('Сменили район',socNum(r.migrants??0),'Семьи · '+socNum(r.moved??0))}</div>
 <div class="socGrid"><div><h3>Жители по районам</h3>${r.regions.map((n,j)=>socLine(socDistrict(o,j),socNum(n))).join('')}</div>
 <div><h3>Жители по поколениям</h3>${r.generations.map((n,j)=>socLine(j===0?'Исходные и прибывшие взрослые':j===1?'Дети первого поколения':'Поколение '+(j+1),socNum(n))).join('')}</div></div></section>
 ${socTransitions(r,i)}
 <section class="card"><h2>Семья №${o.scope.follow} и её потомки</h2>
 <p>${f?`В ${r.year} году семья №${f.household} · ${f.adults} взр. · ${f.children} дет. · ${socDistrict(o,f.district)} · объект №${f.unit} · ${title(f.owner)}`:path.subjectLeft?'Наблюдаемый житель выехал из штата.':'В этой линии не осталось наблюдаемых членов семьи.'}</p>
 ${f?`<div class="socGrid"><div>${socLine('Партнёр жителя',f.spouse==null?'—':'№'+f.spouse)}${socLine('Опекуны детей',f.guardians.map(n=>n==null?'Штат':'№'+n).join(', ')||'—')}</div><div>${socLine('Долг перед детьми семьи',socCash(f.supportArrears))}${socLine('Получено в наследство',socCash(f.inherited))}</div></div>`:''}
 ${f?`<div class="socGrid"><div>${socLine('Инвестиционные объекты семьи',f.rentalUnits)}${socLine('Чистый ущерб семье за всё время',socCash(f.crimeLoss))}</div><div>${socLine('Невозвращённый доход жителя',socCash(f.proceeds))}${socLine('Штрафы жителя',socCash(f.fines))}${socLine('Участие в сговоре за все годы',socNum(f.agreements))}</div></div>`:''}
 <p>Прослеживаем первого взрослого и после его смерти старшего из живых детей. Измените номер начальной семьи в условиях расчёта.</p>
 ${table(['Год','Житель','Возраст','Семья','Доход, $','Ипотека, $','Фонд, $','Капитал, $','Квинтиль'],path.rows.slice(0,i+1).map(x=>{
 const p=x.profile
 return p?socRow([x.year,p.person??'—',p.age??'—',p.household,socNum(p.income),socNum(p.loan),socNum(p.fund),socNum(p.wealth),p.rank]):''
 }).join(''))}</section>
 <section class="card"><h2>Наследование и мобильность</h2><p>К ${r.year} году распределено ${socNum(sum('heirs'))} долей наследства на ${socCash(sum('inherited'))}. Из них ${socNum(sum('inheritedUnits'))} с переходом права на жильё. В бюджет поступило ${socCash(sum('inheritTax'))} налога на наследство.</p>
 <p>В строках — положение родительской семьи, в столбцах — нынешнее положение выросших детей 25–44 лет, живущих отдельно. Квинтиль 1 соответствует нижним 20% по капиталу, 5 — верхним 20%.</p>
 ${moved?table(['От родителей ↓','1','2','3','4','5'],r.mobility.map((row,k)=>socRow([k+1,...row.map(n=>socNum(n))])).join('')):'<p>Пока нет выросших детей с отдельным бюджетом.</p>'}
 ${ancestry.length?`<details><summary>Доли наследников · первые ${ancestry.length}</summary>${table(['Год','От семьи','К семье','Чистая сумма, $','Объект №','Бизнес, $','Налог, $'],ancestry.map(a=>socRow([a.year,a.source,a.recipient,socNum(a.amount),a.unit??'—',socNum(a.business),socNum(a.tax)])).join(''))}</details>`:''}</section>`
}
function socChecks(t) {
 const a=t.sensitivity,h=t.history
 const lines=keys=>Object.entries(socPresets).map(([k,[name]])=>socRow([name,...keys.map(key=>socNum(a[k].averages[key],1))])).join('')
 return `<section class="card"><h2>Проверка начальных условий</h2>
 <p>Один закон, восемь наборов условий. Каждый проверен на одних и тех же 20 выборках семей. В таблицах — средние за 2027 год при немедленном исполнении.</p>
 <h3>Контроль и нарушения</h3>
 ${table(['Условия','Нарушения','Коррупция','Проверки','Доказано','Отстранены','Осталось у нарушителей, $','Проверки, $'],lines(['crimes','corruption','investigated','convicted','removed','illegalNet','auditCost']))}
 <p>Слабый контроль — 10% выявления и $1 на жителя. Сильный — 90% и $30. После возврата незаконного дохода штраф учитывается отдельно. Эти числа описывают эксперимент.</p>
 <h3>Рынок жилья</h3>
 ${table(['Условия','Выкупы','Кооператив','Без сделки','Сверх лимита','Отказ в кредите','Фонд потратил, $'],lines(['buyouts','coop','unsold','excess','creditDenied','cooperativeCost']))}
 <p>Вариант с малым спросом задаёт 25% исходной готовности. Дефицит кредита обнуляет начальный резерв. Погашенные долги пополняют его. При поэтапной продаже часть обязательств ещё не наступила.</p></section>
 <section class="card"><h2>Что меняют опыт, рынок и ресурсы</h2>
 <p>Средние на тех же 20 выборках в ветке «Только обсуждение». Занятость, число фирм и капитал измерены на конец 2046 года. Открытия, закрытия, строительство и отложенные переезды суммированы за 20 лет.</p>
 ${table(['Условия','Занятые в компаниях','Предприятия','Открыто','Закрыто','Построено','Отложено','Медиана капитала, $'],Object.entries(socLongPresets).map(([k,[name]])=>socRow([name,...['domesticJobs','plantsOpen','newFirms','plantClosures','built','deferred','median'].map(metric=>socNum(t.longRuns[k].averages[metric],1))])).join(''))}
 <small>Без обучения выключены поправки за прошлые результаты и советы знакомых. При внешнем спаде экспортный спрос падает до 65%, импортные цены растут до 150%. Каждый вариант меняет только указанные условия.</small></section>
 <section class="card"><h2>Семьи за 20 лет</h2>
 <p>Среднее по 20 выборкам в ветке «Только обсуждение». Считаем события и выплаты за всё время с 2027 по 2046 год.</p>
 ${table(['Условия','Въехали','Выехали','Разводы','Алименты, $','Расходы на опеку, $','Наследства с несколькими получателями'],Object.entries(socLongPresets).map(([k,[name]])=>socRow([name,...['arrived','leftState','divorces','supportPaid','careCost','sharedEstates'].map(metric=>socNum(t.longRuns[k].averages[metric],1))])).join(''))}
 <small>Частоты разводов и заявок на переезд во всех вариантах одинаковые. Реализованные переезды зависят от занятости жилья и возможности рассчитаться с долгами.</small></section>
 <section class="card"><h2>Сверка доходов и закупок</h2>
 <p>Средние суммы и число случаев за 20 лет без жилищной реформы. Каждый вариант начинается с тех же семей. Сверка находит новые сигналы, а возможность проверить их зависит от бюджета.</p>
 ${table(['Условия','Сговоры по зарплатам','Налог не возвращён, $','Откаты','По связям, $','Доказано сговоров','Все проверки, $','Всего не возвращено, $'],['standard','noDeals','records','recordsFunded'].map(k=>{
 const m=t.longRuns[k].averages
 return socRow([socLongPresets[k][0],...[m.payrollCases,m.payrollTax-m.payrollBack,m.kickbacks,m.favoredOrders,m.linkedProved,m.auditCost,m.illegalNet].map(v=>socNum(v,1))])
 }).join(''))}
 <small>Исходный охват сверкой составляет 20%, бюджет проверок $10 на человека. Последняя строка сочетает 90% сверки с бюджетом $30. Последний столбец включает все виды нарушений до штрафов.</small></section>
 <section class="card"><h2>Самостоятельные решения парламента</h2>
 <p>На тех же 20 населениях сравниваем исполнение инициатив с пробными голосованиями без жилищной реформы. Учитываем только меры, которые успели вступить в силу к концу 2046 года.</p>
 ${table(['Режим','Принято мер','Лет с мерами','Семьи с недоплатой','Бюджет, $','Заказы по связям, $'],['standard','legislature'].map(k=>socRow([k==='standard'?'Пробные голосования':'Исполнение',...['enacted','sessionsWithLaw','stressed','budget','favoredOrders'].map(key=>socNum(t.longRuns[k].averages[key],2))])).join(''))}
 <small>Средние значения по населению. Семьи и бюджет показаны за последний год, заказы суммированы за весь период.</small></section>
 <section class="card"><h2>Дробление собственности и дефицит ресурсов</h2><p>В отдельной серии проверены общий контроль над жильём, невозможность выкупа, дефицит бюджета и отсутствие денег на проверки.</p>${socGoto('audit',1,'Открыть проверки')}</section>
 <section class="card"><h2>Проверка по доле собственников</h2>
 <p>К доле семей в собственном жилье в каждом исходном обследовании Колорадо прибавляем среднее годовое изменение в ветке «Только обсуждение» (${socDiff(h.drift,2)} п. п.). Сравниваем с очередной выборкой ACS.</p>
 ${table(['Год','До, %','Расчёт, %','Наблюдение, %','Ошибка, п. п.'],h.rows.map(r=>socRow([r.year,socNum(r.start,2),socNum(r.estimate,2),socNum(r.actual,2),socDiff(r.error,2)])).join(''))}
 <p>Средняя абсолютная ошибка — ${socNum(h.mae,2)} п. п., при неизменной доле — ${socNum(h.flatMae,2)} п. п. ${Math.abs(h.mae-h.flatMae)<1e-8?'Оба способа дали одинаковую среднюю ошибку.':h.mae>h.flatMae?'В этой проверке сохранение исходной доли точнее.':'В этой проверке перенос модельного изменения точнее.'} Две пары лет позволяют оценить переносимость одной величины. Преступность и коррупция по этим данным не проверялись.</p></section>`
}
function socStudy(o){
 const t=o.study,ci=socState.confidence,m=t.intervals[ci]
 const labels={forced:'Продажи сверх лимита',buyouts:'Выкупы жильцами',coop:'Передачи кооперативу',ownerGain:'Δ семей в собственном жилье'}
 const rows=items=>Object.entries(items).map(([k,label])=>{
 const est=m[k],places=k.includes('gini')?5:1
 return socRow([label,socNum(est.mean,places),est.low==null?'—':socNum(est.low,places)+' … '+socNum(est.high,places)])
 }).join('')
 return `<section class="card"><div class="spread"><h2>Лимит в 100 объектов</h2><select aria-label="Доверительный уровень" onchange="socState.confidence=Number(this.value);socRender()">${options({90:'90% ДИ',95:'95% ДИ',99:'99% ДИ'},ci)}</select></div>
 <p>В ${t.adopted} из ${t.count} прогонов правило успело вступить в силу к 2046 году. Сравнение охватывает 20 населений по 10 000 семей, seed 42–61. Для каждого использованы одни и те же события во всех четырёх ветках.</p>
 <h3>Введение в 2027 году</h3>${table(['Показатель','Среднее',ci+'% ДИ'],rows(labels))}
 ${Object.entries({discussion:'Обсуждение − без инициативы',law:'По графику − только обсуждение',voted:'С голосованием − только обсуждение',process:'С голосованием − без инициативы'}).map(([k,label])=>`<h3>${label} · изменение к 2046 году</h3>${table(['Показатель','Среднее',ci+'% ДИ'],rows(Object.fromEntries(Object.keys(socFields).filter(key=>m[k+'_'+key]).map(key=>[k+'_'+key,socFields[key]]))))}`).join('')}
 <p>Отдельные интервалы Стьюдента для средних по симуляциям. Они не учитывают погрешность допущений и не показывают шансы реального принятия закона.</p></section>${socChecks(t)}`
}
function socExport(){
 const o=socState.out
 const entries=['<button onclick="socFile(false)">Проект, источники и результаты · JSON</button>']
 if(o.proposal.law)entries.push('<button onclick="socLawFile()">Проект для конструктора · JSON</button>')
 if(o.paths&&o.proposal.terms.some(t=>t.key==='rent_aid'))entries.push('<button onclick="rentFile()">Компенсация аренды · CSV</button>')
 if(o.paths?.law.titles)entries.push('<button onclick="titleExport()">Переходы собственности · CSV</button>','<button onclick="incomeExport()">Доходы 2026–2027 · CSV</button>')
 if(o.paths&&o.scope.conditions.hiringCycle!=null)entries.push('<button onclick="workExport(\'banks\')">Банки и кредиты · CSV</button>','<button onclick="workExport(\'budget\')">Финансирование штата · CSV</button>')
 if(o.paths)entries.push('<button onclick="socFamilyFile()">Семейные события · выборка CSV</button>','<button onclick="socComparisonFile()">Сравнения по годам · CSV</button>','<button onclick="socExecutionFile()">Исполнение по нормам · CSV</button>','<button onclick="socFile(true)">Все годы и ветки · CSV</button>','<button onclick="socMonthsFile()">Все месяцы и ветки · CSV</button>','<button onclick="socDealsFile()">Выборка сделок · CSV</button>','<button onclick="socRollFile()">Парламент и голоса · CSV</button>')
 modal('Сохранить эксперимент','<div class="wrap">'+entries.join('')+'</div>')
}
function socFile(csv){
 const o=socState.out
 if(!csv)return saveText('PolicyLab-society.json',JSON.stringify(o,null,2),'application/json')
 const records=Object.entries(o.paths).flatMap(([path,d])=>d.rows.map(r=>{
 const x=r.politics||{}
 return {path,...Object.fromEntries(Object.entries(r).filter(([k,v])=>v==null||['number','boolean'].includes(typeof v))),
          proposalPresent:path!=='absent',support:x.support,turnout:x.election?x.turnout:null,vote:x.formal,passed:x.formal?x.passed:null,
          houseYes:x.formal?x.lower:null,senateYes:x.formal?x.upper:null,
          initiative:x.initiative?.key,sponsor:x.initiative?.sponsor,enacted:x.initiative?.enacted,
          ...Object.fromEntries(Object.keys(o.amendments).map(k=>['active_'+k,x.current[k]]))}
 }))
 const names=Array.from(new Set(records.flatMap(Object.keys)))
 saveText('PolicyLab-society.csv',[names.join(','),...records.map(r=>names.map(k=>r[k]??'').join(','))].join('\r\n'),'text/csv')
}
