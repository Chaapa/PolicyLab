// Work, household income and credit share the same branch and December close.
const workModes=['Ежегодное распределение','Сохранение договоров','Договоры и повторный найм']
function workSettings(s,item){
 return `<h3>Работа и кредит</h3><div class="socSettings">
 <label>Найм<select aria-label="Найм" onchange="socState.conditions.hiringCycle=Number(this.value);socChanged()">${options(workModes,s.conditions.hiringCycle)}</select></label>
 <label>Финансирование штата<select aria-label="Финансирование штата" onchange="socState.conditions.funding=Number(this.value);socChanged()">${options({0:'Исходные условия',1:'Лимит долга и годовые займы'},s.conditions.funding)}</select></label>
 ${item(['publicLimit',socAssumptions.publicLimit])}</div>
 <small>Договоры сохраняют декабрьскую ставку и график при наличии подходящего места. С повторным наймом поиск продолжается после января. Лимит действует на обычные займы. Обязательные расходы сверх лимита финансируются дороже. В этом сценарии ипотечные проценты пополняют резерв.</small>`
}
function workOpen(page){
 socState.workPage=page
 socTab('work')
}
async function workRun(active){
 const s=socState
 if(s.loading||fixed)return
 const track=s.track,year=s.index
 s.conditions.hiringCycle=active?2:0
 s.conditions.funding=active?1:0
 await socRun()
 if(s===socState&&s.out?.paths){
  s.track=track;s.index=year||1;s.tab='work';socRender()
 }
}
function workView(o,i){
 const s=socState,c=o.scope.conditions,r=o.paths[s.track].rows[i],page=s.workPage||0
 const title=`<div class="spread socSub"><h2>Работа и кредит · ${r.year}</h2>${socTrack()}</div>`
 if(c.hiringCycle==null)return title+'<p>Для нового раздела запустите версию 0.25.</p>'
 if(!i)return title+`<section class="card"><p>Декабрь 2026 года задаёт договоры, остатки кредитов и баланс бюджета на старте.</p>${socGoto('work',1,'Открыть 2027 год')}</section>`
 const active=c.hiringCycle===2&&c.funding===1
 const menu=['Занятость','Банки и бюджет',...(o.workStudy?['Сравнение режимов']:[])]
 return title+`<section class="card titleMode"><div class="spread">
 <div><div class="eyebrow">${workModes[c.hiringCycle]}</div>
 <p>${c.funding?'Лимит обычного долга '+socCash(r.publicLimit)+' · ипотечные проценты остаются в резерве':'Внешнее финансирование без лимита · ипотечные проценты уходят внешнему кредитору'}</p></div>
 ${fixed?'<small>Для изменения условий запустите локальное приложение.</small>':`<button class="primary" onclick="workRun(${!active})">${active?'Вернуть условия труда и кредита 0.24':'Запустить повторный найм и лимит долга'}</button>`}
 </div></section>
 <div class="socMode workMenu">${menu.map((v,k)=>`<button aria-pressed="${page===k}" onclick="workOpen(${k})">${v}</button>`).join('')}</div>
 ${page===2&&o.workStudy?workReport(o.workStudy):page===1?workBanks(r,i):workCalendar(r,i,c)}
 <div class="repButtons"><button onclick="workExport('months')">Занятость по месяцам CSV</button><button onclick="workExport('banks')">Банки по годам CSV</button>
 <button onclick="workExport('budget')">Финансирование CSV</button></div>
 <small>В выгрузке все годы после 2026 и четыре ветки текущего расчёта. Денежные потоки в файлах банков и занятости указаны в центах, цена корзины и бюджетная таблица в долларах.</small>`
}
function workCalendar(r,i,c){
 const m=r.months[socState.month-1],num=k=>socNum(m[k])
 const peak=Math.max(1,...r.months.map(x=>Math.max(x.displaced,x.rehired)))
 const bars=r.months.map((v,j)=>`<button aria-label="${socMonths[j]} · уволено ${v.displaced}, повторный найм ${v.rehired}" aria-pressed="${m===v}" onclick="socState.month=${v.month};socRender()">
 <div><i style="height:${v.displaced*89/peak}px"></i><i style="height:${v.rehired*89/peak}px"></i></div><span>${socMonths[j].slice(0,3)}</span></button>`).join('')
 return `<div class="socStats">${socCard('Сохранили работодателя',socNum(r.retainedJobs),'При распределении в январе')}
 ${socCard('Потеряли работу',socNum(r.peopleLost),'Человек при закрытии фирм')}
 ${socCard('Нашли работу снова',socNum(r.peopleBack),'Хотя бы один раз за год')}
 ${socCard('Без местной работы',socNum(r.joblessMonths),'Месяцев у всех соискателей')}</div>
 <section class="card"><div class="spread"><h2>Увольнения и повторный найм</h2>${socGoto('production',i,'Выпуск и зарплаты')}</div>
 <div class="workLegend"><span>Увольнения при закрытии · ${socNum(r.displaced)}</span><span>Повторные наймы · ${socNum(r.rehired)}</span></div>
 <div class="socMonthChart workBars">${bars}</div>
 <div class="socGrid"><div><h3>${socMonths[m.month-1]} · рабочие места</h3>
 ${socLine('Вышли на работу',num('jobs'))}${socLine('Мест до подбора',num('vacancies'))}
 ${socLine('Потеряли работу в конце месяца',num('displaced'))}${socLine('Наняты после закрытия',num('rehired'))}</div>
 <div><h3>Оплата за месяц</h3>${socLine('Отработано часов',num('hours'))}${socLine('Оплачено часов болезни',num('paidLeave'))}
 ${socLine('Зарплаты',socMoneyCents(m.payroll))}${socLine('Участие в прибыли',socMoneyCents(m.shared))}</div></div>
 <small>${c.hiringCycle===2?'Со следующего месяца после закрытия можно занять свободное место в своём районе и отрасли. Январский набор предшествует подсчёту вакансий.':c.hiringCycle===1?'Действующие договоры сохраняются, следующий подбор состоится в январе.':'Каждый январь все места распределяются заново. По 150 часов на работающего в месяц. Вакансии внутри года не рассчитываются.'}
 Наверху каждый человек учтён один раз. На графике показаны события. Месяцы без местной работы включают ожидание открытия фирмы. Внешние работники исключены.</small></section>
 ${workClosure(r.closureCase)}
 <section class="card"><div class="spread"><h2>Выживаемость новых предприятий</h2>${socGoto('handoff',i,'Доходы семей')}</div>
 ${table(['Год открытия','Срок','Открыто','В работе','Сохранились'],r.survival.map(v=>socRow([r.year-v.age,v.age+' '+socYears(v.age),v.opened||'—',v.opened?v.alive:'—',v.opened?socNum(v.alive*100/v.opened,1)+'%':'—'])).join(''))}
 <small>Отслеживаются фирмы, открытые семьями с 2027 года. Прочерк означает, что для этого срока пока нет предприятий.</small></section>`
}
function workClosure(x){
 if(!x)return ''
 return `<section class="card"><div class="eyebrow">Крупнейшее увольнение за год · ${socMonths[x.month-1]}</div>
 <h2>Фирма №${x.firm} закрылась, работу потеряли ${socNum(x.jobs)} чел.</h2>
 <p>Работник №${x.person} · семья №${x.home}. Последняя зарплата от закрывшейся фирмы начислена до увольнения.</p>
 <div class="workRoute">${x.months.map((v,j)=>`<div class="${j+1===x.month?'lost':v.firm?'employed':''}"><span>${socMonths[j].slice(0,3)}</span><b>${v.firm?'№'+v.firm:'—'}</b><span>${socCash(Math.round(v.pay/100))}</span></div>`).join('')}</div>
 <small>В каждой ячейке указаны работодатель и выплата с долей прибыли в целых долларах. Отдельная работа на стройке сюда не входит.</small>
 <div class="socGrid"><div><h3>Семья за год</h3>${socLine('Доход',socCash(x.income))}${socLine('Начислено налогов',socCash(x.tax))}
 ${socLine('Выплаты',socCash(x.aid))}${socLine('Просроченные счета',socCash(x.arrears))}</div>
 <div><h3>Кредит закрывшейся фирмы</h3>${socLine('Остаток',socMoneyCents(x.principal))}${socLine('Возвращено за счёт залога',socMoneyCents(x.recovered))}
 ${socLine('Потеря банка',socMoneyCents(x.principal-x.recovered))}</div></div>
 <small>Показана одна семья из этой фирмы. Годовой итог включает другие события и заработки всей семьи.</small></section>`
}

function workBanks(r,i){
 const c=socMoneyCents
 const list=items=>Object.entries(items).map(([k,label])=>socLine(label,socCash(r[k]))).join('')
 const banks=['Valley Mutual','Summit Commercial','Frontier Credit']
 const limited=r.publicLimit!=null
 return `<div class="socStats">${socCard('Запрошено выплат','$'+socCompact(r.aidRequested),'По всем программам')}
 ${socCard('Выплачено','$'+socCompact(r.aid),'Получили семьи')}
 ${socCard('Сокращено','$'+socCompact(r.aidDenied),'За выбранный год')}
 ${socCard('Долг бюджета','$'+socCompact(r.publicDebt),'На конец декабря')}</div>
 <section class="card"><h2>Как профинансированы расходы</h2>
 <div class="socGrid"><div><h3>Выплаты жителям</h3>
 ${list({fundingCash:'Баланс перед выплатами',aidRequested:'Запрошено',aid:'Получили семьи',aidDenied:'Сокращено'})}
 ${socLine('Потолок обычного долга',limited?socCash(r.publicLimit):'Без лимита')}${r.rollRestricted?socLine('Доступно с учётом продления',socCash(r.issueLimit)):''}</div>
 <div><h3>Долг на конец года</h3>
 ${list({noteOpening:'Долг на начало года',publicDraw:'Новые займы сверх старого долга',publicRepaid:'Погашено из средств штата',stateDefault:'Списано кредиторами',regularDebt:'Обычный долг',emergencyDebt:'Обязательные расходы сверх лимита'})}</div></div>
 <p>${limited?'Для обычных займов установлен общий лимит. При нехватке средств все программы выплат сокращаются пропорционально, без переноса на следующий год. Местные банки вкладывают только свободные деньги. Остаток финансируется извне. Обязательные расходы сверх лимита оплачивает отдельный внешний кредитор.':'Дефицит полностью покрывает внешний кредитор. Выплаты не сокращаются.'}</p>
 <div class="socGrid"><div>${list({localDebt:'У местных банков',outsideDebt:'У внешних кредиторов'})}</div>
 <div>${socLine('Проценты за год',c(Math.round(r.governmentInterest*100)))}${socLine('В том числе местным банкам',c(Math.round(r.localInterest*100)))}</div></div>
 <small>${limited?'Срок займов один год. На долг прошлого декабря начисляется 4% годовых в пределах лимита и 8% сверх него. При продлении в декабре кредиторы распределяют новый объём между собой.':'Начисляется 4% годовых на текущий дефицит по месяцам.'} Отрицательный баланс казны означает долг. Ставки заданы для эксперимента.</small></section>
 <section class="card"><div class="spread"><h2>Баланс банков</h2>${socGoto('production',i,'Предприятия')}</div>
 ${table(['Банк','Деньги, $','Займы штату, $','Кредиты фирмам, $','Депозиты, $','Капитал, $','Расхождение, $'],r.lenders.map((b,j)=>socRow([banks[j],...[b.cash,b.notes,b.loans,b.deposits,b.capital,b.cash+b.notes+b.loans-b.deposits-b.capital].map(v=>socNum(v/100,2))])).join(''))}
 ${r.stateDefault||r.bankFailures||r.banksClosed?'<button class="link" onclick="crisisOpen(0)">Списание долга и судьба банков →</button>':''}
 <h3>Движение денег и кредитов за год</h3>
 ${table(['Банк','Выдано фирмам, $','Погашено, $','Проценты фирм, $','Проценты штата, $','Возврат по залогу, $','Чистый убыток по кредитам, $'],r.lenders.map((b,j)=>socRow([banks[j],...[b.advances,b.repayments,b.receipts,b.coupon,b.recovery,b.losses-b.recovery].map(v=>socNum(v/100,2))])).join(''))}
 <small>До погашения займов штату вложенные деньги недоступны для выдачи кредитов фирмам. Прибыль банка учитывает проценты и невозмещённые потери.</small></section>
 <section class="card"><div class="spread"><h2>Ипотечный резерв</h2>${socGoto('titles',i,'Сделки')}</div>
 <div class="socGrid"><div>${list({credit:'Свободно в декабре',issued:'Новые ипотеки',amortized:'Погашено по графику',mortgageRecovered:'Возвращено за счёт залога'})}</div>
 <div>${list({mortgageInterest:'Получено процентов',mortgageRetained:'Из них осталось в резерве',bankLoss:'Потери при взыскании'})}${socLine('Отказов из-за нехватки денег',socNum(r.creditDenied))}</div></div>
 <small>Отдельный фонд выдаёт ипотеку на 30 лет под 5% годовых. Основной долг возвращается в резерв. ${limited?'Полученные проценты доступны с нового года.':'Проценты уходят внешнему кредитору.'}</small></section>`
}
function workReport(d){
 const x=d.stress,group=d.income.common
 return `<section class="card"><div class="eyebrow">Отдельное исследование · Колорадо · 2026–2027</div>
 <h2>Что изменилось у одних и тех же арендаторов</h2>
 <p>${socNum(group.reset.n)} семей в 20 выборках по 10 000. Проверили состав семьи, аренду и занятость каждого человека на конец обоих лет во всех трёх расчётах без инициативы.</p>
 ${table(['Режим','У прежнего работодателя','Δ зарплаты основного работника, $','Δ прочих доходов, $','Δ дохода семьи, $'],['reset','contracts','monthly'].map((key,j)=>{const v=group[key];return socRow([workModes[j],socNum(v.sameFirm)+' из '+socNum(v.employed),...['main','rest','growth'].map(k=>socDiff(v[k]/v.n))])}).join(''))}
 <small>Доход показан в среднем на семью. Столбец о работодателе учитывает основных работников, занятых в декабре 2026 года. Во всех режимах прочие доходы 2026 года заменяются заработками остальных членов семьи и пенсиями.</small>
 <h3>Из чего сложилась разница в зарплате</h3>
 ${table(['Режим','Ставка декабря, $','Оплаченные часы, $','Смена ставки, $','Остаток, $','Вся разница, $'],['reset','contracts','monthly'].map((key,j)=>{
   const v=group[key]
   return socRow([workModes[j],...['timingCents','hourCents','rateCents','remainingCents'].map(k=>socDiff(v[k]/100/v.n,2)),socDiff(v.main/v.n,2)])
 }).join(''))}
 <small>Для основных работников с местной работой на конец обоих лет пересчитали часы 2026 года по ставке декабря, затем заменили часы и ставку на фактические в 2027 году. Остаток включает стройку, долю прибыли, округления и изменения у тех, для кого нет двух декабрьских ставок. Вклад каждой части усреднён по всем семьям в таблице.</small>
 <h3>Спад экспорта и удорожание импорта</h3>
 ${table(['Найм','Месяцы без местной работы','Увольнения','Повторные наймы','Занятые в конце 2036','Фирмы, пережившие 5 лет'],['annual','monthly'].map((k,j)=>socRow([j?'Ежемесячный':'В январе',...['joblessMonths','displaced','rehired','employees'].map(field=>socNum(x[k][field],1)),socNum(x[k].alive5*100/x[k].opened5,1)+'%'])).join(''))}
 <h3>Выплата $2 500 в месяц каждому жителю</h3>
 ${table(['Финансирование','Запрошено, $','Выплачено, $','Сокращено, $','Долг к концу 2036, $','Сверх лимита, $'],['unlimited','limited','noNotes'].map((k,j)=>socRow([['Без лимита','До $15 000 на семью','Без обычных займов'][j],...['aidRequested','aid','aidDenied','publicDebt','emergencyDebt'].map(field=>socNum(x[k][field]))])).join(''))}
 <small>Два последних сравнения усреднены по пяти выборкам из 3 000 исходных семей. Потоки суммируются за 2027–2036 годы. При спаде нет инициативы. В сценарии выплат закон действует без голосования, новые кредиты фирмам отключены. Эти результаты фиксированы и не зависят от открытого проекта.</small></section>`
}
function workExport(kind){
 const data=[]
 for(const [path,panel] of Object.entries(socState.out.paths)){
  for(const r of panel.rows.slice(1)){
   const common={path,year:r.year}
   if(kind==='banks')r.lenders.forEach((v,j)=>data.push({...common,bank:j+1,...v}))
   else if(kind==='months')r.months.forEach(v=>data.push({...common,...v}))
   else data.push({...common,...Object.fromEntries(['budget','aidRequested','aid','aidDenied','fundingCash','publicLimit','issueLimit','stateDefault','localWriteoff','externalWriteoff','noteOpening','publicDraw','publicRepaid','regularDebt','emergencyDebt','localDebt','outsideDebt','governmentInterest','localInterest','credit','issued','creditDenied','amortized','mortgageInterest','mortgageRetained','mortgageRecovered','bankLoss'].map(k=>[k,r[k]]))})
  }
 }
 const keys=Object.keys(data[0])
 saveText('PolicyLab-'+kind+(kind==='budget'?'-usd':'-cents')+'.csv',[keys.join(','),...data.map(row=>keys.map(k=>row[k]??'').join(','))].join('\r\n'))
}
