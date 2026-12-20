// Exercise offline research pages. --live <port> also checks the local series endpoints.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path')
const assert=require('node:assert/strict')
const port=process.argv[2]==='--live'?Number(process.argv[3]):0
const base='http://127.0.0.1:'+port
const nodes=new Map()
function element(k){
  if(!nodes.has(k))nodes.set(k,{innerHTML:'',classList:{add(){},remove(){},toggle(){}},showModal(){this.open=true},close(){this.open=false}})
  return nodes.get(k)
}
const context=vm.createContext({document:{querySelector:element,body:element('body')},
  fetch:(u,o)=>fetch(base+u,o),location:{hash:'#society'},scrollTo(){},clearInterval(){},clearTimeout(){},
  setTimeout:port?setTimeout:()=>{},performance})
const run=s=>vm.runInContext(s,context)
const check=(selector,pattern)=>{
  const html=element(selector).innerHTML
  assert.ok(pattern.test(html),selector+' missing '+String(pattern)+' · '+html.slice(0,180))
  assert.doesNotMatch(html,/undefined|NaN|Infinity|role="alert"/)
}
const sleep=n=>new Promise(r=>setTimeout(r,n))
async function until(s){
  for(let i=0;i<800;i++){
    if(run(s))return
    if(run('repState.message||repState.task?.error'))throw Error(run('repState.message||repState.task.error'))
    await sleep(120)
  }
  throw Error('Timed out waiting for '+s)
}
async function main(){
  const source=port?await(await fetch(base)).text():fs.readFileSync(path.join(__dirname,'../runs/colorado/society.html'),'utf8')
  await run(source.slice(source.indexOf('<script>')+8,source.lastIndexOf('</script>')))
  if(port)await until('socState&&!socState.loading')
  check('#stage',/Серия прогонов/)
  assert.equal(run('socState.error'),'')
  await run("repEnter('history')")
  for(const period of ['fit','control','diagnostic']){
    for(const k of run('Object.keys(repHistoryNames)')){
      run("repHistorical('split','"+period+"');repHistorical('historical','"+k+"')")
      check('#repPane',/Средняя абсолютная ошибка/)
      check('#repPane',/Исходные доли/)
    }
  }
  run("let saved;saveText=(n,t)=>saved=t;repExport('history')")
  assert.equal(run("saved.split('\\n').length"),55)
  await run("repEnter('many')")
  run('repExample()')
  check('#repPane',/Семья №136/)
  check('#repPane',/Где меняется знак/)
  assert.equal(run('repState.result.rows.length'),8)
  run("repExport('detail')")
  assert.match(run('saved'),/flow_wages/)
  assert.match(run('saved'),/end_savings/)
  assert.doesNotMatch(run('saved'),/\[object Object\]|undefined|NaN|Infinity/)
  assert.ok(run("saved.split('\\n').every(r=>r.split(',').length===saved.split('\\n')[0].split(',').length)"))
  check('#repPane',/В ветке с голосованием/)
  const chartFor=values=>run(`repChart([{panels:{[repState.pair]:${JSON.stringify(values)}.map(v=>({delta:{[repState.metric]:v}}))}}])`)
  for(const sample of [[-1,100],[-100,1],[-1,1],[0,0],[0,1],[-1,0]]){
    const labels=[...chartFor(sample).matchAll(/<text x="(\d+)" y="([\d.]+)" text-anchor="end">/g)]
    assert.equal(labels.length,new Set([0,...sample]).size)
    for(const [i,a] of labels.entries())for(const b of labels.slice(i+1))
      assert.ok(a[1]!==b[1]||Math.abs(Number(a[2])-Number(b[2]))>=17,'Overlapping chart labels')
  }
  for(const pair of run('Object.keys(repPairNames(repState.result.spec))')){
    run("repReportField('pair','"+pair+"')")
    for(const filter of ['approved','applied','all']){
      run("repReportField('filter','"+filter+"');repReportField('year',0)")
      check('#repReport',/Результаты к 2026 году/)
      run("repReportField('year',10)")
      check('#repReport',/Результаты к 2036 году/)
    }
  }
  for(const k of run('Object.keys(repMetrics)')){
    run("repReportField('metric','"+k+"')")
    check('#repReport',/Где меняется знак/)
  }
  const stat=JSON.parse(run("JSON.stringify(repStats([-7,null,3,5,0]))"))
  assert.equal(stat.median,1.5)
  assert.equal(stat.mean,.25)
  assert.deepEqual([stat.up,stat.down,stat.same,stat.missing],[2,1,1,1])
  run("repExport('csv')")
  assert.equal(run("saved.split('\\n').length"),1057)
  assert.match(run('saved'),/matched_tenants/)
  assert.match(run('saved'),/42,BA.law,2036/)
  run("repExport('spec')")
  assert.equal(JSON.parse(run('saved')).plans[1].draft.law.clauses[0].phase,5)
  await run("repEnter('one')")
  assert.equal(element('#socResults').hidden,false)
  run("socTab('foundation');socYear(0)")
  check('#socResults',/Первый год расчёта/)
  for(const path of ['absent','base','voted','law']){
    run("socState.track='"+path+"';socYear(1)")
    check('#socResults',/Очередь расследований/)
  }
  run('foundationCSV()')
  assert.equal(run("saved.split('\\n').length"),1+4*run('socState.years'))
  assert.match(run('saved'),/lateRestored/)
  assert.doesNotMatch(run('saved'),/undefined|NaN|Infinity/)
  run("socTab('handoff');incomeAnnualExport()")
  check('#socResults',/Резкие изменения дохода/)
  assert.equal(run("saved.split('\\n').length"),1+4*run('socState.years'))
  assert.match(run('saved'),/externalTotal,comparable,largeChanges/)
  assert.doesNotMatch(run('saved'),/undefined|NaN|Infinity/)
  if(!port)return
  await run("repEnter('many')")
  run("socState.years=3;repState.size=500;repState.count=3;repState.seed=71;socState.text=socExamples[0][1].replace('100','10');repPin('laws');socState.text=socExamples[1][1]")
  await run("repAction('start')")
  if(run('repState.message'))throw Error(run('repState.message'))
  // Replaying the same specification can immediately return a completed checkpoint.
  if(run("repState.task.status!=='complete'")){
    await run("repAction('pause')")
    await until("['paused','complete'].includes(repState.task?.status)")
    if(run("repState.task.status==='paused'"))await run("repAction('resume')")
  }
  await until("repState.task?.status==='complete'&&repState.result?.rows.length===3")
  assert.equal(run('repState.result.spec.plans.length'),2)
  await run("repSelectDetail(71,12)")
  assert.equal(run('repState.detail.focus'),12)
  run("repExport('detail')")
  assert.equal(run("saved.split('\\n').length"),9)
  run("repExport('spec')")
  const spec=run('saved'),id=run('repState.result.id')
  context.file={size:spec.length,text:async()=>spec}
  await run('repImport(file)')
  assert.equal(run('repState.result.id'),id)
  assert.equal(run('repState.task.status'),'complete')
  run("repPin('assumptions');socState.conditions.divorce=90")
  assert.equal(run('repOptions().plans[0].conditions.divorce'),15)
  assert.equal(run('repOptions().plans[1].conditions.divorce'),90)
  await run("repAction('start')")
  await until("repState.task?.status==='complete'&&repState.result?.spec.mode==='assumptions'&&repState.result?.rows.length===3")
  check('#repPane',/Разводы на 1 000 пар/)
  assert.equal(run('repState.message'),'')
  await run("repEnter('one')")
  run("socState.years=3;foundationSet()")
  assert.equal(run("socState.conditions.purchaseMode"),2)
  await run("socRunOne()")
  assert.equal(run('socState.error'),'')
  assert.equal(run('socState.tab'),'foundation')
  run("socYear(3)")
  check('#socResults',/Сначала надзор/)
  assert.ok(run("Object.entries(foundationPreset).every(([k,v])=>socState.out.scope.conditions[k]===v)"))
  run("socTab('justice')")
  check('#socResults',/Из прошлых лет проверено/)
  run("foundationSet(100)")
  await run("socRunOne()")
  assert.equal(run('socState.error'),'')
  assert.equal(run('socState.tab'),'handoff')
  for(const path of ['absent','base','voted','law']){
    run("socState.track='"+path+"';socYear(1)")
    check('#socResults',/Без получателя или источника/)
    check('#socResults',/Продление, недели и уход/)
    check('#socResults',/Сколько поступает извне/)
    assert.ok(run("socState.out.paths."+path+".rows[1].continuedOther>0"))
  }
  run('incomeExport()')
  assert.match(run('saved'),/openPay,openPension,openOther,unassigned,continuedOther/)
  run('incomeAnnualExport()')
  assert.match(run('saved'),/absent,2027,100,3,/)
  assert.doesNotMatch(run('saved'),/undefined|NaN|Infinity/)
  run("socTab('recovery');recoveryOpen(0);recoveryCSV('coverage')")
  check('#socResults',/Кто обеспечил уход/)
  const care=run('saved').split(/\r?\n/)
  assert.equal(care.length,1+4*run('socState.years'))
  for(const record of care.slice(1)){
    const [need,home,nursery,nanny,unmet]=record.split(',').slice(2,7).map(Number)
    assert.ok(need>0)
    assert.equal(need,home+nursery+nanny+unmet)
  }
  run('socState.conditions.incomeCycle=0')
  await run('socRunOne()')
  assert.equal(run('socState.error'),'')
  check('#socResults',/Как в 0\.31/)
  run('incomeAnnualExport()')
  assert.match(run('saved'),/absent,2027,100,0,/)
  run('carePreset()')
  check('#stage',/Общий эксперимент 0.32/)
  assert.equal(run('socState.conditions.careMode'),4)
  await run('socRunOne()')
  assert.equal(run('socState.error'),'')
  assert.equal(run('socState.tab'),'recovery')
  assert.equal(run('socState.track'),'absent')
  for(const path of ['absent','base','voted','law']){
    run("socState.track='"+path+"';socYear(1)")
    check('#socResults',/Кто оплатил уход/)
    check('#socResults',/Остаток поставщиков/)
  }
  run("recoveryCSV('coverage')")
  const [fields,...rows]=run("saved").split(/\r?\n/).map(x=>x.split(','))
  assert.equal(rows.length,12)
  for(const row of rows){
    const val=k=>Number(row[fields.indexOf(k)])
    assert.equal(val('paid')+val('carePublic'),val('receipts'))
    assert.equal(val('carePayroll')+val('careInputs')+val('careSurplus'),val('receipts'))
    assert.equal(val('careUnused')+val('carePublic'),val('careAuthorized'))
    assert.equal(val('careStaffHours')*5,val('nurseryHours')+val('nannyHours')*5)
  }
  run("recoveryCSV('districts')")
  assert.match(run('saved'),/staffHoursPerMonth,addedPerMonth,payroll,inputs,familyPaid,discount,expansion/)
  assert.doesNotMatch(run('saved'),/undefined|NaN|Infinity/)
  await run("recoveryRun('policy',3)")
  assert.equal(run('socState.error'),'')
  check('#socResults',/Скидка 50%/)
  await run('compareCare()')
  assert.equal(run('repOptions().plans[0].conditions.careMode'),1)
  assert.equal(run('repOptions().plans[1].conditions.careMode'),3)
  assert.ok(run("Object.entries(repOptions().plans[0].conditions).every(([k,v])=>k==='careMode'||v===repOptions().plans[1].conditions[k])"))
  check('#repPane',/Уход за детьми · А/)
  await run("repAction('start')")
  await until("repState.task?.status==='complete'&&repState.result?.spec.plans[1]?.conditions.careMode===3")
  assert.equal(run("repState.metric"),'timeShort')
  assert.equal(run("repState.pair"),'BA.absent')
  check('#repPane',/Персонал без поддержки/)
  check('#repPane',/Скидка 50%/)
  run("repReportField('metric','carePublic')")
  check('#repReport',/Расходы штата на уход/)
  check('#repReport',/Персонал без поддержки/)
  check('#repReport',/Скидка 50%/)
}
main().then(()=>console.log('Series, filters, historical checks and exports OK'+(port?' · live pause, resume, replay and family OK':''))).catch(e=>{console.error(e.stack.slice(0,900));process.exitCode=1})
