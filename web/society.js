// Annual simulation has its own draft and never changes the 2026 journal.
const socExamples=[
 ['Лимит жилья','Запретить компаниям владеть более чем 100 жилыми объектами в пределах штата.'],
 ['Аренда','Ограничить рост аренды до 3% в год.'],['Дети','Платить $200 на ребенка ежемесячно.'],
 ['Пожилым','Платить $150 пенсионерам.'],['Дивиденд','Выплачивать $100 каждому жителю.'],
 ['Оплата труда','Установить минимальную ставку $20 в час.'],['Налоги','Установить подоходный налог 6%.'],
 ['Наследство','Ввести налог на наследство 10%.'],['Агитация','Ограничить расходы на агитацию до $5000.']
]
const socChannels={campaign:'Финансирование агитации',lobby:'Лоббирование',union:'Работа профсоюза',media:'Влияние СМИ'}
const socViews={election:'Выборы',power:'Влияние',effects:'Последствия',families:'Семьи',legal:'Правовая карта',study:'20 прогонов'}
const socBranches={base:'Без реформы',law:'Сразу с 2027',voted:'После голосования'}
const socRoles=['Север','Центр','Юг'],socColors=['#187f80','#cd8329','#5166ae']
const socFields={owners:'Семьи в собственном жилье',corporate:'Жильё у компаний',mortgages:'Семьи с ипотекой',debt:'Остаток ипотек, $',median:'Медиана капитала, $',investment:'Инвестиции семей, $',gini:'Индекс Джини',top10:'Доля верхних 10%, %',stressed:'Семьи с недоплатой',budget:'Бюджет нарастающим итогом, $',population:'Жители',homes:'Семьи',children:'Дети',employees:'Занятые',seniors:'Жители от 65 лет',opinion:'Поддержка проекта, %',campaign:'Агитация, $',lobby:'Лоббирование, $'}
const socNum=(n,d=0)=>n==null?'—':Number(n).toLocaleString('ru-RU',{maximumFractionDigits:d})
const socDiff=(n,d=0)=>n==null?'—':(n>0?'+':'')+socNum(n,d)
const socCash=n=>n==null?'—':'$'+socNum(n)
const socCompact=n=>n==null?'—':Intl.NumberFormat('ru-RU',{notation:'compact',maximumFractionDigits:2}).format(n)
const socRow=cells=>'<tr>'+cells.map(c=>'<td>'+c+'</td>').join('')+'</tr>'
const socCard=(title,n,sub)=>`<div class="socK"><span>${title}</span><b>${n}</b><small>${sub}</small></div>`
const socLine=(t,c)=>`<div class="socLine"><span>${t}</span><strong>${c}</strong></div>`
const socSpecial=t=>/владеть|владение жиль|лимит .*(?:жил|квартир)|налог на наслед|расходы на агитацию|финансирование избирательных|corporate ownership|own(?:ing)? (?:over|more than)|inheritance tax|estate tax|campaign spending|residential (?:units|properties)/i.test(t)
let socState=null
function socInit(){
 if(!socState||data.serial!==socState.serial){
  socState={serial:data.serial,text:data.society?.proposal.text||socExamples[0][1],years:20,follow:1,branch:0,
   channels:Object.fromEntries(Object.keys(socChannels).map(k=>[k,true])),out:data.society||null,
   tab:'election',index:0,track:'law',field:'owners',confidence:95,dirty:false,loading:false,error:'',open:false}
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
 <p>Исходные жители, их навыки, жильё и счета приходят из выбранного расчёта. Далее работает годовая модель. Возраст внутри группы, родственные связи, структура холдингов и условия ипотеки заданы экспериментально. Возраст выхода из занятости — 66 лет.</p>
 <p>У семей совместное имущество. Старший ребёнок в другой семье может принять жильё с ипотекой, если он снимает жильё в том же районе и хватает средств на налог. Иначе он получает остаток от продажи после погашения долга. Если получателя нет, остаток переходит в бюджет. Стартовые ресурсы семьи влияют на обучение и занятость детей.</p>
 <h3>Кто принимает решение</h3><p>Три вымышленные партии получают места пропорционально голосам в трёх модельных районах. Каждые два года переизбираются Палата и часть Сената, раз в четыре года — губернатор. Голосование за проект проходит в год выборов до первого успеха. Для повышения налогов предусмотрен референдум. Судебное оспаривание и процедуры реальной кампании здесь не прогнозируются.</p>
 <p>Агитация финансируется из условных бюджетов организаций, отдельно от счетов семей. Доли ресурсов, идеология, интересы групп и отклик избирателей — допущения. Поддержка показывает среднюю склонность взрослых одобрить проект. Оценки по одному населению описывают один ход событий.</p>
 <h3>Что входит в сравнение</h3><p>Во всех ветках совпадают начальные условия и случайные события для одних и тех же людей. Суммы в долларах 2026 года. Годовой расчёт упрощает занятость и расходы, не повторяет помесячные торги и не моделирует дефолт по ипотеке. Бюджет включает только перечисленные в модели налоги, выплаты и невостребованное наследство.</p></div>`)
}
function socFromWriter(){
 const s=socInit()
 s.text=proposalInput||socExamples[0][1];s.dirty=true;s.out=null;s.error='';s.loading=false
 s.ticket=(s.ticket||0)+1
 go(23);socRun(true)
}
function socMonthly(){
 proposalInput=socState.text;pendingText=true;formulaEdit=false;designMode='text';preparedCopy=null;go(8)
}
function socChoose(i){
 const s=socInit()
 s.text=socExamples[i][1];s.dirty=true;s.out=null;s.error='';s.index=0;s.tab='election'
 socView();socRun(true)
}
function socChanged(){
 let s=socInit();s.dirty=true;s.error=''
 $('#socResults').innerHTML='<p class="socWait">Условия изменены. Проверьте проект или запустите расчёт.</p>'
 if($('#socExport'))$('#socExport').disabled=true
}
async function socRun(preview=false){
 const s=socInit()
 if(s.loading||fixed)return
 s.ticket=(s.ticket||0)+1
 const ticket=s.ticket
 s.loading=true;s.error='';s.dirty=false;s.out=null;s.open=false
 socView()
 try{
  const out=await request('society',{run:s.serial,text:s.text,years:s.years,follow:s.follow,branch:s.branch,channels:s.channels,preview})
  if(ticket!==s.ticket)return
  s.out=out;s.tab=out.paths?'election':'legal';s.index=0;s.track='law'
  s.field=({campaign:'campaign',income:'budget',child:'budget',dividend:'budget',senior:'budget',inherit:'budget',rent_growth:'stressed',wage:'employees'})[out.proposal.terms[0]?.key]||'owners'
 }catch(e){if(ticket===s.ticket)s.error=e.message}
 finally{if(s.ticket===ticket){s.loading=false;if(page===23&&s===socState)socView()}}
}
function socView(){
 const s=socInit()
 if(!fixed&&!s.out&&!s.loading&&!s.error&&!s.dirty)return socRun()
 const locked=s.loading?'disabled':'',last=2026+s.years
 const saved=fixed?'Сохранённый расчёт':'Годовая модель'
 const editor=fixed?`<section class="card socComposer"><strong>${esc(s.text)}</strong><p>Для нового предложения запустите локальное приложение.</p></section>`:
 `<section class="card socComposer"><fieldset ${locked}><div class="socCompose"><textarea id="socInput" rows="2" maxlength="2000" aria-label="Текст проекта" oninput="socState.text=this.value;socChanged()">${esc(s.text)}</textarea>
 <button onclick="socRun(true)">Проверить</button><button class="primary" onclick="socRun()">${icon('play',15)} Рассчитать</button></div>
 <div class="socExamples"><span>Примеры</span>${socExamples.map(([name,t],i)=>`<button aria-pressed="${s.text===t}" onclick="socChoose(${i})">${name}</button>`).join('')}</div>
 <details ${s.open?'open':''} ontoggle="if(socState)socState.open=this.open"><summary>Условия · ${s.years} лет · Семья №${s.follow} · Каналы влияния ${Object.values(s.channels).filter(Boolean).length} из 4</summary>
 <div class="socSettings"><label>Лет после 2026<input aria-label="Срок в годах" type="number" min="1" max="50" value="${s.years}" onchange="socState.years=Number(this.value);socChanged()"></label>
 <label>Семья в начале расчёта<input aria-label="Номер семьи" type="number" min="1" max="${run.config.households}" value="${s.follow}" onchange="socState.follow=Number(this.value);socChanged()"></label>
 <label>Баланс на декабрь<select onchange="socState.branch=Number(this.value);socChanged()">${options(hasLaw()?{0:'Исходные правила',1:'После поправок 2026'}:{0:'Исходные правила'},s.branch)}</select></label></div>
 <div class="wrap">${Object.entries(socChannels).map(([k,label])=>`<label><input type="checkbox" ${s.channels[k]?'checked':''} onchange="socState.channels['${k}']=this.checked;socChanged()"> ${label}</label>`).join('')}</div></details>
 </fieldset></section>`
 $('#stage').innerHTML=`<div class="socBody" lang="ru"><div class="spread socHeading"><div><div class="eyebrow">Colorado · PolicyLab 0.15</div><h1>Общество и законы</h1></div>
 <div class="socCaption"><b>${socNum(run.config.households)} семей · seed ${run.config.seed}</b><small>${saved} · 2026–${last}</small></div></div>
 ${editor}<div id="socResults" aria-live="polite"></div></div>`
 socRender()
}
function socTab(tab){
 const s=socState
 if(['effects','families'].includes(tab)&&!s.index)s.index=tab==='effects'?1:s.years
 s.tab=tab;socRender()
}
function socYear(index){
 socState.index=Math.max(0,Math.min(socState.years,+index));socRender()
}
function socRender(){
 const s=socState,o=s.out
 const root=$('#socResults')
 if($('#socExport'))$('#socExport').disabled=!o||s.dirty
 if(s.loading){root.innerHTML=`<div class="socWait"><span></span> Проверяем проект и готовим сравнение…</div>`;return}
 if(s.error){root.innerHTML=`<div role="alert" class="note warn">${esc(s.error)}</div>`;return}
 if(!o||s.dirty){root.innerHTML='<div class="socWait">Изменения ожидают расчёта.</div>';return}
 if(!o.paths){root.innerHTML=socLegal(o.proposal,true);return}
 const i=s.index,year=i+2026,last=s.years
 const tabs=Object.entries(socViews).filter(([k])=>k!=='study'||o.study).map(([k,name])=>`<button aria-pressed="${s.tab===k}" onclick="socTab('${k}')">${name}</button>`).join('')
 const line=`<div class="socYears"><b>${year}</b><button aria-label="Предыдущий год" onclick="socYear(${i-1})" ${!i?'disabled':''}>‹</button>
 <input type="range" min="0" max="${last}" step="1" value="${i}" aria-label="Год сравнения" oninput="this.parentElement.firstElementChild.textContent=2026+Number(this.value)" onchange="socYear(this.value)">
 <button aria-label="Следующий год" onclick="socYear(${i+1})" ${i===last?'disabled':''}>›</button>
 <select aria-label="Выбрать год" onchange="socYear(this.value)">${Array.from({length:last+1},(_,x)=>`<option value="${x}" ${i===x?'selected':''}>${2026+x}${o.paths.voted.rows[x].politics.vote?' · голосование':''}</option>`).join('')}</select></div>`
 const views={election:socElection,power:socPower,effects:socEffects,families:socFamilies,study:socStudy,legal:()=>socLegal(o.proposal,false)}
 root.innerHTML=`<div class="socTabs">${tabs}</div>${['study','legal'].includes(s.tab)?'':line}${views[s.tab](o,i)}<p class="socFoot">Синтетическое население и вымышленные участники · <button class="link" onclick="socHelp()">Допущения и ограничения</button></p>`
}
function socLegal(p,preview){
 return `<section class="card"><div class="spread"><h2>${p.ready?'Как будет исполнен проект':'Расчёт недоступен'}</h2>
 ${preview&&p.ready?'<button class="primary" onclick="socRun()">Рассчитать последствия →</button>':''}</div>
 ${p.gaps.length?`<div class="note warn"><b>Проект целиком остановлен.</b>${p.gaps.map(g=>`<p>«${esc(g.clause)}» — ${esc(g.reason)}</p>`).join('')}${p.needs.length?`<p>Близкие механизмы · ${p.needs.map(esc).join(', ')}</p>`:''}</div>`:''}
 ${p.monthly?.length?`<p>В годовой модели этого механизма нет. Близкие правила в <button class="link" onclick="socMonthly()">редакторе 2026 года</button> · ${p.monthly.map(esc).join(", ")}.</p>`:""}${p.terms.map(t=>`<div class="socRule"><h3>${esc(t.label)} · ${socNum(t.value/((t.unit.startsWith('%')||t.key==='wage')?100:1),2)} ${esc(t.unit)}</h3><p>${esc(t.mechanism)}</p></div>`).join('')}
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
 return o.effective?o.effective>last?'Вступит в силу в '+o.effective:'Действует с '+o.effective:'Не принят'
}
function socElection(o,i){
 const v=o.paths.voted.rows[i].politics,r=socCycle(o,i),c=r.checks.at(-1)
 const verdict=r.passed?'Проект принят':'Проект отклонён'
 const control=v.alliance.map(k=>o.parties[k]).join(' + ')
 const instant=o.paths.law.rows[1],cap=o.affected!=null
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
 ${socLine('Коалиция',control)}</div>
 </section>
 <div class="socStats">${socCard('Поддержка · '+v.year,socNum(v.support,1)+'%',socDiff(v.support-v.prior,1)+' п. п. за год')}
 ${socCard('Право голоса',socNum(v.electorate),v.election?'Явка '+socNum(100*v.turnout/Math.max(1,v.electorate),1)+'%':'Между выборами')}
 ${socCard('Агитация', '$'+socCompact(v.funding.reduce((a,b)=>a+b,0)),v.election?'Все участники':'В этом году выборов нет')}
 ${socCard(cap?'Продажа сверх лимита':'Бюджет в 2027, $',cap?socNum(instant.forced):socCompact(instant.budget),socGoto('effects',1,'Если ввести сразу'))}</div>
 <section class="card"><div class="spread"><h2>Выборы и повторное рассмотрение</h2>${leg!==r.year?socGoto('election',leg-2026,'К последнему голосованию'):''}</div>
 <p>Смена состава каждые два года. После принятия повторного голосования по проекту нет. Поддержка показывает среднюю склонность взрослых одобрить норму.</p>
 ${table(['Год','Явка','Поддержка','Губернатор','Коалиция','Решение'],o.paths.voted.rows.filter(x=>x.politics.election).map(row=>{
 const x=row.politics
 return socRow([`<button class="link" onclick="socYear(${row.year-2026})">${row.year}</button>`,socNum(100*x.turnout/Math.max(1,x.electorate),1)+'%',socNum(x.support,1)+'%',socParty(o,x.governor),
 x.alliance.map(k=>o.parties[k]).join(' + '),x.vote?(x.passed?'Принят':'Отказ · '+x.checks.at(-1).name):'Уже действует'])
 }).join(''))}
 </section>`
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
 <section class="card"><h2>Агитация и лоббирование · ${r.year}</h2><p>Профсоюз объединяет ${socNum(r.members)} работников. Охват СМИ — ${socNum(r.audience)} взрослых. Изменение шанса поддержки законодателем за счёт лоббирования до ограничений — ${socDiff(r.pressure,2)} п. п.</p>
 ${table(['Участник','Число¹','Ресурс, $',...o.parties,'Лоббизм, $'],r.actors.map(x=>socRow([x.name,socNum(x.n),socNum(x.budget),...x.contributions.map(n=>socNum(n)),socNum(x.lobby)])).join(''))}
 <small>¹ По строкам указаны взрослые арендаторы, члены профсоюза, компании, семьи с бизнесом, взрослые собственники и аудитория СМИ. Расходы в пользу партий — модельная независимая агитация. СМИ влияют через охват. Ресурс — доступный бюджет, без списания со счетов семей.</small></section>
 <section class="card"><h2>Расклад по партиям · ${r.year}</h2>
 ${table(['Партия','Голоса за список','Агитация, $','Палата · за / мест','Сенат · за / мест'],o.parties.map((x,k)=>socRow([socParty(o,k),socNum(r.votes[k]),socNum(r.funding[k]),r.partyYes[1][k]+' / '+r.house[k],r.partyYes[2][k]+' / '+r.senate[k]])).join(''))}</section>
 <section class="card"><h2>Контроль над жильём · ${p.year}</h2><p>Показана ветка с голосованием. В стоимости активов учтены деньги и оценка объектов. Контроль закреплён за одной семьёй в каждом синтетическом холдинге.</p>
 ${socCompanies(f)}</section>`
}
function socCompanies(f){
 return table(['Компания','Контроль','Объекты 2026','Сейчас','Куплено','Активы, $','От продаж, $'],f.map(x=>socRow([x.name,x.controller?'Семья №'+x.controller:'Внешний',socNum(x.initial),socNum(x.units),socNum(x.acquired),socNum(x.value),socNum(x.proceeds)])).join(''))
}
function socChart(o,key,i){
 const groups=Object.keys(socBranches),colors=['#647a90','#087e71','#c67827']
 const all=groups.flatMap(k=>o.paths[k].rows.map(r=>r[key])).filter(x=>x!=null)
 const min=Math.min(...all),max=Math.max(...all)
 const x=j=>84+640*j/o.scope.years,y=v=>max===min?93:161-137*(v-min)/(max-min)
 return `<svg class="socPlot" viewBox="0 0 760 204" role="img" aria-label="${socFields[key]}">
 ${(max===min?[min]:[min,(min+max)/2,max]).map(v=>`<path stroke="#d7e3ed" d="M84 ${y(v)} H724"/><text x="74" y="${y(v)+4}" text-anchor="end">${key==='gini'?socNum(v,4):socCompact(v)}</text>`).join('')}
 <path stroke="#8da8b2" stroke-dasharray="3,3" d="M${x(i)} 14 V172"/>
 ${groups.map((k,j)=>{
 let d=o.paths[k].rows.map((r,t)=>`${t?'L':'M'}${x(t)} ${y(r[key])}`).join(' ')
 return `<path d="${d}" fill="none" stroke="${colors[j]}" stroke-width="3" ${j===2?'stroke-dasharray="6,4"':''}/><circle r="4" fill="${colors[j]}" cx="${x(i)}" cy="${y(o.paths[k].rows[i][key])}"/>`
 }).join('')}
 ${Array.from(new Set([0,Math.floor(o.scope.years/2),o.scope.years])).map(n=>`<text x="${x(n)}" y="188" text-anchor="middle">${2026+n}</text>`).join('')}</svg>
 <div class="socKey">${groups.map((k,j)=>`<span class="socParty" style="--party:${colors[j]}">${socBranches[k]} · <b>${socNum(o.paths[k].rows[i][key],key==='gini'?5:1)}</b></span>`).join('')}</div>`
}
function socTrack(){
 return `<select aria-label="Ветка расчёта" onchange="socState.track=this.value;socRender()">${options(socBranches,socState.track)}</select>`
}
function socEffects(o,i){
 const s=socState,r=o.paths[s.track].rows[i],u=o.paths.base.rows[i],d=o.paths.law.rows[i],v=o.paths.voted.rows[i]
 const n=o.paths.law.rows[1],cap=o.affected!=null
 const changes=socDiff(n.owners-o.paths.base.rows[1].owners)
 return `<section class="card"><div class="spread"><h2>Три траектории</h2><select aria-label="Показатель графика" onchange="socState.field=this.value;socRender()">${options(socFields,s.field)}</select></div>
 <p>К концу ${2026+o.scope.years} года · ${socOutcome(o).toLowerCase()}. До вступления в силу ветка с голосованием совпадает с исходной.</p>
 ${socChart(o,s.field,i)}</section>
 ${cap?`<section class="card"><h2>Что будет при введении в 2027 году</h2>
 <p>Из ${socNum(n.forced)} объектов сверх лимита жильцы выкупят ${socNum(n.buyouts)}, остальные ${socNum(n.coop)} перейдут кооперативу. Аренда сохраняется. Внешнему покупателю потребуется ${socCash(n.cooperativeCost)}.</p>
 <p>Изменение числа семей в собственном жилье относительно обычного года — <b>${changes}</b>. В обеих ветках часть семей покупает жильё самостоятельно.</p></section>`:''}
 <section class="card"><h2>Сравнение · ${r.year}</h2>
 ${table(['Показатель','Без реформы','Сразу с 2027','После голосования','Δ после голосования'],Object.entries(socFields).map(([k,name])=>{
 const places=k==='gini'?5:1
 return socRow([name,...[u,d,v].map(row=>socNum(row[k],places)),socDiff(v[k]-u[k],places)])
 }).join(''))}
 <small>Капитал семьи включает жильё за вычетом ипотеки, долю бизнеса, накопления, залог и инвестиции за вычетом долгов. Для Джини и доли верхних 10% отрицательный капитал считается нулевым.</small></section>
 <section class="card"><div class="spread"><h2>Жильё и денежные потоки · ${r.year}</h2>${socTrack()}</div>
 ${i?`<div class="socGrid"><div>${socLine('Обязательные продажи',socNum(r.forced))}${socLine('Из них выкупы жильцами',socNum(r.buyouts))}${socLine('Внешний кооператив',socCash(r.cooperativeCost))}${socLine('Новые покупки компаний',socNum(r.acquired))}${socLine('Средняя аренда в месяц',socCash(r.rentMean))}</div><div>
 ${socLine('Выдано ипотеки',socCash(r.issued))}${socLine('Погашено и закрыто',socCash(r.amortized+r.retired))}${socLine('Подоходный налог',socCash(r.tax))}${socLine('Выплаты жителям',socCash(r.aid))}${socLine('Налог на наследство',socCash(r.inheritTax))}</div></div>`:'<p>Итоги 2026 года служат отправной точкой.</p>'}
 ${socCompanies(r.firms)}<small>Выручка от продаж и покупки в таблице накоплены с 2027 года.</small></section>`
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
 <div class="socGrid"><div><h3>Жители по районам</h3>${r.regions.map((n,j)=>socLine(socRoles[j],socNum(n))).join('')}</div>
 <div><h3>Жители по поколениям</h3>${r.generations.map((n,j)=>socLine(j===0?'Взрослые 2026 года':j===1?'Дети первого поколения':'Поколение '+(j+1),socNum(n))).join('')}</div></div></section>
 <section class="card"><h2>Семья №${o.scope.follow} и её потомки</h2>
 <p>${f?`В ${r.year} году семья №${f.household} · ${f.adults} взр. · ${f.children} дет. · ${socRoles[f.district]} · объект №${f.unit} · ${title(f.owner)}`:'В этой линии не осталось наблюдаемых членов семьи.'}</p>
 <p>Прослеживаем первого взрослого и после его смерти старшего из живых детей. Измените номер начальной семьи в условиях расчёта.</p>
 ${table(['Год','Житель','Возраст','Семья','Доход, $','Ипотека, $','Фонд, $','Капитал, $','Квинтиль'],path.rows.slice(0,i+1).map(x=>{
 const p=x.profile
 return p?socRow([x.year,p.person??'—',p.age??'—',p.household,socNum(p.income),socNum(p.loan),socNum(p.fund),socNum(p.wealth),p.rank]):''
 }).join(''))}</section>
 <section class="card"><h2>Наследование и мобильность</h2><p>За весь период к ${r.year} году ${socNum(sum('heirs'))} переходов имущества между семьями на ${socCash(sum('inherited'))}. Из них ${socNum(sum('inheritedUnits'))} с переходом права на жильё. В бюджет поступило ${socCash(sum('inheritTax'))} налога на наследство.</p>
 <p>В строках — положение родительской семьи, в столбцах — нынешнее положение выросших детей 25–44 лет, живущих отдельно. Квинтиль 1 соответствует нижним 20% по капиталу, 5 — верхним 20%.</p>
 ${moved?table(['От родителей ↓','1','2','3','4','5'],r.mobility.map((row,k)=>socRow([k+1,...row.map(n=>socNum(n))])).join('')):'<p>Пока нет выросших детей с отдельным бюджетом.</p>'}
 ${ancestry.length?`<details><summary>Переходы между семьями · первые ${ancestry.length}</summary>${table(['Год','От семьи','К семье','Чистая сумма, $','Объект №','Бизнес, $','Налог, $'],ancestry.map(a=>socRow([a.year,a.source,a.recipient,socNum(a.amount),a.unit??'—',socNum(a.business),socNum(a.tax)])).join(''))}</details>`:''}</section>`
}
function socStudy(o){
 const t=o.study,ci=socState.confidence,m=t.intervals[ci]
 const labels={forced:'Продажи сверх лимита',buyouts:'Выкупы жильцами',coop:'Передачи кооперативу',ownerGain:'Δ семей в собственном жилье'}
 const rows=items=>Object.entries(items).map(([k,label])=>{
 const est=m[k],places=k.includes('gini')?5:1
 return socRow([label,socNum(est.mean,places),est.low==null?'—':socNum(est.low,places)+' … '+socNum(est.high,places)])
 }).join('')
 return `<section class="card"><div class="spread"><h2>Лимит в 100 объектов</h2><select aria-label="Доверительный уровень" onchange="socState.confidence=Number(this.value);socRender()">${options({90:'90% ДИ',95:'95% ДИ',99:'99% ДИ'},ci)}</select></div>
 <p>В ${t.adopted} из ${t.count} прогонов правило успело вступить в силу к 2046 году. Сравнение охватывает 20 населений по 10 000 семей, seed 42–61. Для каждого использованы одни и те же события во всех трёх ветках.</p>
 <h3>Введение в 2027 году</h3>${table(['Показатель','Среднее',ci+'% ДИ'],rows(labels))}
 ${['law','voted'].map(k=>`<h3>${socBranches[k]} · изменение к 2046 году</h3>${table(['Показатель','Среднее',ci+'% ДИ'],rows(Object.fromEntries(Object.keys(socFields).filter(key=>m[k+'_'+key]).map(key=>[k+'_'+key,socFields[key]]))))}`).join('')}
 <p>Отдельные интервалы Стьюдента для средних по симуляциям. Они не учитывают погрешность допущений и не показывают шансы реального принятия закона.</p></section>`
}
function socExport(){
 const o=socState.out
 const entries=['<button onclick="socFile(false)">Проект, источники и результаты · JSON</button>']
 if(o.paths)entries.push('<button onclick="socFile(true)">Все годы и ветки · CSV</button>')
 modal('Сохранить эксперимент','<div class="wrap">'+entries.join('')+'</div>')
}
function socFile(csv){
 const o=socState.out
 if(!csv)return saveText('PolicyLab-society.json',JSON.stringify(o,null,2),'application/json')
 const records=Object.entries(o.paths).flatMap(([path,d])=>d.rows.map(r=>{
 const x=r.politics||{}
 return {path,...Object.fromEntries(Object.entries(r).filter(([k,v])=>v==null||['number','boolean'].includes(typeof v))),
          support:x.support,turnout:x.election?x.turnout:null,vote:x.vote,passed:x.vote?x.passed:null,
          houseYes:x.vote?x.lower:null,senateYes:x.vote?x.upper:null}
 }))
 const names=Array.from(new Set(records.flatMap(Object.keys)))
 saveText('PolicyLab-society.csv',[names.join(','),...records.map(r=>names.map(k=>r[k]??'').join(','))].join('\r\n'),'text/csv')
}
