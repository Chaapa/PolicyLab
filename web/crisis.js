// The same year and branch drive the timeline, creditors and household ledger.
const crisisModes=['Без процедуры закрытия','Закрытие для новых операций','Внешний фонд и закрытие']
const crisisActive=c=>c.shockDepth>0||c.rollover<100||c.resolution>0||c.planning>0
const crisisNames=['Valley Mutual','Summit Commercial','Frontier Credit']
function crisisSettings(s,item){
 const select=(key,values)=>`<label>${socAssumptions[key][0]}<select aria-label="${socAssumptions[key][0]}" onchange="socState.conditions['${key}']=Number(this.value);socChanged()">${options(values,s.conditions[key])}</select></label>`
 return `<h3>Кризис и планы</h3><div class="socSettings">
 ${['shockYear','shockYears','shockDepth','rollover'].map(k=>item([k,socAssumptions[k]])).join('')}
 ${select('resolution',crisisModes)}${item(['safetyFund',socAssumptions.safetyFund])}
 ${select('planning',['Годовой выбор','План резерва на 2–5 лет','Резерв, учёба и жильё'])}</div>
 <small>Глубина спада уменьшает внешний спрос и лимит кредита фирмам, импорт дорожает. Продление ниже 100% ограничивает новые обычные займы долей прошлогоднего долга. Для этого включите лимит долга штата ниже. Фонд вносится один раз.</small>`
}
function crisisOpen(page){
 socState.crisisPage=page
 socTab('crisis')
}
async function crisisRun(mode){
 const s=socState
 if(s.loading||fixed)return
 const track=s.track,year=s.index
 if(mode==='restore'){
  if(!s.beforeCrisis)return
  const original=s.beforeCrisis
  Object.assign(s,original)
  delete s.beforeCrisis
  await socRun()
  if(s===socState&&s.out?.paths){s.tab='crisis';s.track=original.track;s.index=original.index||1;s.crisisPage=0;socRender()}
  return
 }
 if(!s.beforeCrisis){
  s.beforeCrisis=socCopy({conditions:s.conditions,years:s.years,text:s.text,editor:s.editor,law:s.law,track,index:year})
 }
 const preset=mode==='example'||mode==='current'
 if(preset){
  if(mode==='example'){
   s.editor='text';s.text='Платить $500 каждому жителю';s.law=null
  }
  s.years=Math.max(6,s.years)
  Object.assign(s.conditions,{hiringCycle:2,funding:1,shockYear:2030,shockYears:2,shockDepth:65,
                               rollover:10,resolution:1,planning:1})
 }else if(mode==='fund')s.conditions.resolution=s.conditions.resolution===2?1:2
 else if(mode==='plan')s.conditions.planning=s.conditions.planning?0:1
 await socRun()
 if(s===socState&&s.out?.paths){
  s.track=mode==='example'?'law':track;s.index=preset?4:year||1
  s.tab='crisis';s.crisisPage=mode==='plan'?1:0;socRender()
 }
}
function crisisView(o,i){
 const s=socState,c=o.scope.conditions,rows=o.paths[s.track].rows,r=rows[i],page=s.crisisPage||0
 const title=`<div class="spread socSub"><h2>Кризис и планы · ${r.year}</h2>${socTrack()}</div>`
 if(c.shockDepth==null)return title+'<p>Для нового раздела запустите версию 0.26.</p>'
 if(!i)return title+`<section class="card">Остатки за декабрь 2026 года переходят в первый год расчёта. ${socGoto('crisis',1,'Открыть 2027 год')}</section>`
 const menu=['Долг и банки','Резерв семьи',...(o.crisisStudy?['Пять сценариев']:[])]
 return title+crisisScenario(c,r)+`<div class="socMode workMenu">${menu.map((label,j)=>`<button aria-pressed="${page===j}" onclick="crisisOpen(${j})">${label}</button>`).join('')}</div>
 ${page===2&&o.crisisStudy?crisisCompare(o.crisisStudy):page===1?crisisFamily(o,rows,i):crisisDebt(c,rows,i)}
 ${page===2?'':`<div class="repButtons"><button onclick="crisisExport()">Кризис и резерв · CSV</button><button onclick="workExport('banks')">Балансы банков · CSV</button></div>
 <small>Все годы с 2027-го и четыре ветки текущего расчёта. В первой таблице суммы в долларах, в банковской таблице в центах.</small>`}`
}
function crisisScenario(c,r){
 const active=crisisActive(c),canStart=!c.shockDepth&&c.rollover===100,end=c.shockYear+c.shockYears-1
 const status=r.shock||r.rollRestricted?'Идёт кризис':c.shockDepth||c.rollover<100?(r.year<c.shockYear?'До начала спада':r.year>end?'После спада':'Без ограничения'):'Без спада'
 const action=(key,label,primary=false)=>`<button class="${primary?'primary':''}" onclick="crisisRun('${key}')">${label}</button>`
 return `<section class="card crisisIntro"><div class="eyebrow">${active?status:'Исходные условия'}</div>
 ${active?`<h3>${crisisModes[c.resolution]} · ${c.planning?'Семьи планируют резерв':'Годовые решения'}</h3>
 <p>${c.shockYear}–${end} · спад ${c.shockDepth}% · ${!c.funding?'лимит долга отключён':c.rollover===100?'обычный лимит долга':'продление до '+c.rollover+'% долга'}. ${c.resolution===2||c.resolution&&c.reopenYears?'Внешний фонд · '+socCash(c.safetyFund)+' на исходную семью.':''}</p>
 ${c.rollover<100&&!c.funding?'<p class="note warn">Для ограничения продления включите финансирование с лимитом в разделе «Работа и кредит».</p>':''}
 ${c.shockYear>2026+socState.years&&(c.shockDepth||c.rollover<100)?'<p>Начало спада за пределами выбранного срока.</p>':''}`:
 `<h3>Выдержат ли банки списание долга штата?</h3>
 <p>Проверьте спад на 65% в 2030–2031 годах. Доступно продление до 10% долга. У банков без капитала прекращаются новые операции. Семьи планируют резерв.</p>`}
 ${fixed?'<small>Вкладка «Пять сценариев» доступна без сервера. Для своих условий запустите локальное приложение.</small>':
 `<div class="repButtons">${active?action('fund',c.resolution===2?'Без срочной помощи':'Со срочной помощью',true):action('current','Запустить спад для моего закона',true)}
 ${active&&canStart?action('current','Запустить спад для моего закона'):''}
 ${canStart?action('example','Пример с выплатой $500'):''}
 ${action('plan',c.planning?'Отключить планы':'Включить планы семей')}
 ${socState.beforeCrisis?action('restore','Вернуть мой расчёт'):''}</div>
 ${canStart?'<small>Для спада включатся повторный найм, лимит долга, закрытие банков без поддержки и планы семей. Срок составит минимум 6 лет. Пример временно заменит проект ежемесячной выплатой каждому жителю.</small>':''}`}</section>`
}
function crisisTimeline(rows,i){
 const max=Math.max(1,...rows.slice(1).flatMap(r=>[r.publicDebt,r.stateDefault]))
 const bars=rows.slice(1).map((r,j)=>{
  const label=`${r.year} · долг ${socCash(r.publicDebt)}, списано ${socCash(r.stateDefault)}, закрыто банков ${r.banksClosed}`
  return `<button type="button" class="${r.shock||r.rollRestricted?'stressYear':''}" aria-pressed="${j+1===i}" aria-label="${label}" title="${label}" onclick="socYear(${j+1})">
  <span><i style="height:${r.publicDebt?Math.max(2,98*r.publicDebt/max):0}px"></i><i style="height:${r.stateDefault?Math.max(2,98*r.stateDefault/max):0}px"></i></span>
  <b>${r.year}</b></button>`
 }).join('')
 return `<section class="card"><div class="spread"><h2>Долг и списания по годам</h2><div class="crisisLegend"><span>Долг в декабре</span><span>Списано за год</span></div></div>
 <div class="crisisPlot">${bars}</div><small>Выберите год на графике. Верх шкалы · ${max===1&&!rows.some(r=>r.publicDebt||r.stateDefault)?'нет долга':socCash(max)}. Светлая заливка выделяет годы спада или ограничения займов.</small></section>`
}
function crisisDebt(c,rows,i){
 const r=rows[i],money=socMoneyCents
 const explain=r.stateDefault?'Штату не хватило доходов и доступного продления, чтобы погасить старые займы. Кредиторы разделили убыток по доле в долге.':
  r.rollRestricted?r.noteOpening?'Старый долг удалось погасить или продлить.':'На начало года у штата не было долга для списания.':
  'Ограничение продления в этом году не действует.'
 return `<div class="socStats">
 ${socCard('Списание долга','$'+socCompact(r.stateDefault),r.stateDefault?'Дефолт в декабре':'Без дефолта')}
 ${socCard('Потери местных банков','$'+socCompact(r.localWriteoff),'По займам штату')}
 ${socCard('Закрыты для новых сделок',r.banksClosed+' из 3','Спасено сразу · '+r.recapitalized+' · Открыто вновь · '+(r.banksReopened||0))}
 ${socCard('Семьи с недоплатой',socNum(r.stressed),'Из '+socNum(r.homes)+' семей')}</div>
 ${crisisTimeline(rows,i)}
 <section class="card"><div class="spread"><h2>Расчёты штата за ${r.year} год</h2>${socGoto('work',i,'Работа и кредит')}</div>
 <p>${explain}</p>
 <div class="socGrid"><div><h3>Как изменился долг</h3>
 ${socLine('Долг на начало года',socCash(r.noteOpening))}${socLine('Новые займы сверх старого долга',socCash(r.publicDraw))}
 ${socLine('Погашено из средств штата',socCash(r.publicRepaid))}${socLine('Списано местными банками',socCash(r.localWriteoff))}
 ${socLine('Списано внешними кредиторами',socCash(r.externalWriteoff))}${socLine('Долг на конец года',socCash(r.publicDebt))}
 </div><div><h3>Ограничения и выплаты</h3>
 ${socLine('Обычный лимит',c.funding?socCash(r.publicLimit):'Без лимита')}
 ${socLine('С учётом продления',c.funding?socCash(r.issueLimit):'Без лимита')}
 ${socLine('Обязательные расходы сверх лимита',socCash(r.emergencyDebt))}
 ${socLine('Проценты за год',money(Math.round(r.governmentInterest*100)))}
 ${socLine('Выплачено семьям',socCash(r.aid))}${socLine('Недофинансировано выплат',socCash(r.aidDenied))}
 </div></div>
 <p>Параметры на этот год · спрос на экспорт ${r.exportDemand}%, цена импорта ${r.importCost}%, кредит фирмам ${r.creditAvailable}% от базовых значений.</p>
 <small>Новый дефицит по обязательным расходам сверх лимита покрывает внешний кредитор. Списание уменьшает обязательства и стоимость требований кредиторов. Проценты уплачены до списания.</small></section>
 <section class="card"><div class="spread"><h2>Какие банки сохранили капитал</h2>${socGoto('production',i,'Счета предприятий')}</div>
 ${table(['Банк','До списания, $','Потеря, $','Взнос фонда, $',...(c.accountLimit?['Списание вкладов, $','Доход вкладчикам, $']:[]),'Капитал в декабре, $','Новые операции'],r.lenders.map((b,j)=>{
 const decision=b.reopened?'Снова работает с января':b.closed?b.failed?'Закрыт в декабре':'Закрыт ранее':b.injection?'Восстановлен':b.capital<=0?'Нет капитала':'Открыт'
 return socRow([crisisNames[j],...[b.capital+b.noteLoss-b.injection-(b.writeDown||0)+(b.saverYield||0),b.noteLoss,b.injection,...(c.accountLimit?[b.writeDown,b.saverYield]:[]),b.capital].map(v=>socNum(v/100,2)),`<span class="crisisState ${b.closed||b.capital<=0?'off':''}">${decision}</span>`])
 }).join(''))}
 ${c.resolution===2||c.resolution&&c.reopenYears?`<div class="socGrid"><div>${socLine('Внешний фонд в январе',money(r.safetyOpening))}${socLine('Потрачено за год',money(Math.round(r.bankAid*100)))}</div><div>${socLine('Остаток фонда',money(r.safetyLeft))}${socLine('Восстановили сразу',r.recapitalized)}${socLine('Открыли после простоя',r.banksReopened||0)}</div></div>`:''}
 <p>${c.resolution?'При нулевом или отрицательном капитале в декабре банк прекращает выдачу кредитов и покупку облигаций. Старые кредиты продолжают обслуживаться.':'Отдельной процедуры закрытия нет. Банк может снова выдавать кредиты при восстановлении капитала и ликвидности.'}
 ${c.resolution===2?'Фонд начинает с наименее затратного восстановления. Если на полный взнос денег нет, банк закрывается для новых операций.':''}</p>
 ${c.reopenYears?'<button class="link" onclick="socState.recoveryPage=2;socTab(\'recovery\')">Повторные открытия и вкладчики →</button>':''}
 ${c.accountLimit?'<button class="link" onclick="walletOpen(1)">Потери и возмещения по вкладам →</button>':'<small>Личные вклады отключены. Обязательства по кредитам фирм учитываются общей суммой.</small>'}</section>`
}
function crisisFamily(o,rows,i){
 const r=rows[i],f=r.profile,x=f?.reserve
 if(!o.scope.conditions.planning)return `<section class="card"><h2>Планирование резерва выключено</h2>
 <p>В исходном режиме взрослые выбирают приоритет на год. С планом семья задаёт сумму на 2–5 лет и оценивает, сколько ещё нужно накопить. Просроченные счета могут повысить цель до девяти месяцев обычных расходов.</p>
 ${socLine('Сбережения всех семей в декабре',socCash(r.investment))}${socGoto('choice',i,'Как выбирают приоритет')}</section>`
 const reasons=['Прежняя цель','Новый план','Новый срок','После недоплаты','Изменился состав семьи']
 const history=rows.slice(1,i+1).filter(t=>t.profile?.reserve&&t.profile.household===f?.household&&t.profile.reserve.started===x?.started)
 const card=!x?'<section class="card"><p>У выбранной семьи в этом году нет действующего плана. Ниже показан итог всех семей.</p></section>':`<section class="card">
 <div class="spread"><h2>Семья №${f.household} · ${x.started}–${x.dueYear}</h2><span class="crisisState ${f.fund<x.target&&x.dueYear===r.year?'off':''}">${f.fund>=x.target?'Цель достигнута':x.dueYear===r.year?'Срок пропущен':'Идёт накопление'}</span></div>
 <p>${reasons[x.reason]} · резерв на ${x.monthsNeeded} мес. обычных расходов без жилья.</p>
 <div class="spread"><strong>${socCash(f.fund)} из ${socCash(x.target)}</strong><span>${socNum(100*f.fund/x.target,1)}%</span></div>
 <div class="crisisProgress"><i style="width:${Math.min(100,100*f.fund/x.target)}%"></i></div>
 <div class="socGrid"><div>${socLine('После изменений состава семьи',socCash(x.fundStart))}
 ${socLine('Доход от вложений',socMoneyCents(x.fundReturn*100))}${socLine('Снято на оплату счетов',socCash(x.fundDraw))}</div><div>
 ${socLine('Обычный взнос',socCash(x.saved-x.extra))}${socLine('Дополнительно по плану',socCash(x.extra))}${socLine('До цели осталось',socCash(Math.max(0,x.target-f.fund)))}</div></div>
 ${f.decision?`<p>Житель №${f.person} выбрал «${o.plans[f.decision.plan]}». Поправка за план к оценке сбережений составила ${socDiff(f.decision.strategy[2],2)} балла. ${socGoto('choice',i,'Все оценки')}</p>`:''}
 <h3>История текущего плана</h3>
 ${table(['Год','Изменение','Цель, $','Внесено, $','Снято, $','В декабре, $'],history.map(t=>{
  const a=t.profile.reserve
  return socRow([`<button class="link" onclick="socYear(${t.year-2026})">${t.year}</button>`,reasons[a.reason],...[a.target,a.saved,a.fundDraw,t.profile.fund].map(v=>socNum(v))])
 }).join(''))}
 <small>Показаны только прошедшие годы выбранного плана одной семьи. Годовой взнос ограничен свободными средствами. Рыночная доходность может быть отрицательной.</small></section>`
 return `<div class="socStats">${socCard('Накопили резерв',socNum(r.plansMet),'Из '+socNum(r.plans)+' семей с планом')}
 ${socCard('Пропустили срок',socNum(r.plansMissed),'Срок наступил у '+socNum(r.plansDue))}
 ${socCard('Пересмотрели цель',socNum(r.plansRevised),'Без переноса срока')}
 ${socCard('Изменили приоритет',socNum(r.planChoices),'Взрослых с учётом плана')}</div>${card}
 <section class="card"><h2>Все семьи за ${r.year} год</h2><div class="socGrid"><div>
 ${socLine('Резерв после семейных переходов',socCash(r.fundOpening))}
 ${socLine('Доход от вложений',socMoneyCents(r.returns*100))}${socLine('Снято на оплату счетов',socCash(r.fundDrawn))}
 </div><div>${socLine('Взносы',socCash(r.fundSaved))}${socLine('В том числе по плану',socCash(r.planExtra))}
 ${socLine('Сбережения в декабре',socCash(r.investment))}</div></div>
 <p>Вычисляем выбор каждого взрослого дважды, с учётом плана и без него. Опыт, знакомые и доступные возможности в этой проверке одинаковы.</p></section>`
}
function crisisCompare(d){
 const labels={control:'Без спада',slump:'Спад',freeze:'Спад и лимит продления',rescue:'Лимит и внешний фонд',plans:'Лимит и планы семей'}
 const s=d.summary
 return `<section class="card"><div class="eyebrow">Отдельное исследование · 2027–2036</div>
 <h2>Пять сценариев на одних и тех же семьях</h2>
 <p>По ${socNum(d.size)} семей в каждой из ${d.seeds.length} выборок. Во всех сценариях с 2027 года действует выплата $500 в месяц каждому жителю. При нехватке средств штат сокращает выплаты.</p>
 ${table(['Условия','Списано за 10 лет, $','Банков закрыто к 2036','Взносы фонда, $','Выдано фирмам, $','Семей с недоплатой в 2036'],Object.entries(labels).map(([k,label])=>{
  const v=s[k]
  return socRow([label,...[v.stateDefault,v.banksClosed,v.aidCents/100,v.creditCents/100,v.stressed].map(t=>socNum(t,1))])
 }).join(''))}
 <small>Средние по выборкам. В 2030–2031 годах глубина спада 65%. В последних трёх строках штат может продлить до 10% долга. Внешний фонд и семейные планы проверены по отдельности.</small>
 <h3>Кому потребовалась помощь</h3>
 <p>В сценарии с ограниченным продлением банки теряли капитал в ${s.freeze.affected} из ${d.seeds.length} выборок. В отдельном варианте с фондом за десять лет восстановлено в среднем ${socNum(s.rescue.recapitalized,1)} банка на выборку.</p>
 <p>В варианте с планированием к 2036 году в среднем ${socNum(s.plans.plansMet,1)} из ${socNum(s.plans.plans,1)} семей с планами накопили целевой резерв. Разница по числу семей с недоплатой относительно того же ограничения без планов составила ${socDiff(s.plans.stressed-s.freeze.stressed,1)}.</p>
 ${d.pairs?`<div class="repButtons"><button onclick="crisisPair('rescue')">Проверить фонд · план А/Б</button>
 <button onclick="crisisPair('plans')">Проверить накопления · план А/Б</button></div>
 <p>Скачайте JSON и откройте «Серия прогонов → Повторить из плана JSON» в локальном приложении. Вариант А в обоих файлах включает спад и ограничение продления.</p>`:''}
 <small>Это результаты заданных сценариев на синтетических данных. Выбранные выше год, закон и ветка эту таблицу не меняют.</small></section>`
}
function crisisPair(key){
 saveText('PolicyLab-'+key+'-026.json',JSON.stringify(socState.out.crisisStudy.pairs[key],null,2))
}
function crisisExport(){
 const data=[]
 const fields=['year','shock','exportDemand','importCost','creditAvailable','rolloverRate','issueLimit','noteOpening','publicDraw','publicRepaid','stateDefault','localWriteoff','externalWriteoff','publicDebt','aidDenied','bankFailures','banksClosed','recapitalized','bankAid','stressed','plans','plansMet','plansDue','plansMissed','plansRevised','planChoices','planExtra','fundOpening','returns','fundDrawn','fundSaved','investment']
 for(const [path,panel] of Object.entries(socState.out.paths)){
  for(const r of panel.rows.slice(1)){
   const f=r.profile,x=f?.reserve
   data.push({path,...Object.fromEntries(fields.map(k=>[k,r[k]])),safetyLeftUsd:r.safetyLeft/100,
     household:f?.household,started:x?.started,due:x?.dueYear,target:x?.target,opening:x?.fundStart,
     earned:x?.fundReturn,draw:x?.fundDraw,saved:x?.saved,extra:x?.extra,fund:f?.fund})
  }
 }
 const keys=Object.keys(data[0])
 saveText('PolicyLab-crisis-usd.csv',[keys.join(','),...data.map(row=>keys.map(k=>row[k]??'').join(','))].join('\r\n'))
}
