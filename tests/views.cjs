// Exercise rendered offline views using saved reports with no live server or third-party modules.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const path = require('node:path')

async function inspect(name) {
  const report = fs.readFileSync(path.join(__dirname, '../runs/colorado', name + '.html'), 'utf8')
  const script = report.slice(report.indexOf('<script>') + 8, report.lastIndexOf('</script>'))
  const nodes = new Map()
  function element(selector) {
    if (!nodes.has(selector)) nodes.set(selector, {
      innerHTML: '', classList: { add() {}, remove() {}, toggle() {} },
      showModal() { this.open = true }, close() { this.open = false }
    })
    return nodes.get(selector)
  }
  const context = vm.createContext({document: { querySelector: element, body: element('body') },
    scrollTo() {}, clearInterval() {}, clearTimeout() {}, setTimeout() {} })
  const run = text => vm.runInContext(text, context)
  const stage = () => element('#stage').innerHTML
  const verify = expression => {
    run(expression)
    for (const id of ['#stage', '#rail', '#voteArea', '#ranking', '#modal', '#case', '#powerSummary', '#govMap', '#govDetail', '#reportPlot', '#cohortResult', '#socResults']) {
      const bad = /NaN|undefined|[+-]?Infinity|Unable to start/.exec(element(id).innerHTML)
      assert.ok(!bad, name + ' · ' + expression + ' · ' + id + ' · ' + (bad || [''])[0])
    }
  }
  await run(script)
  assert.equal(run('comparing()'), ['report','benefits','agents','scale','economy','cycles'].includes(name))
  if(name==='society'){
    const social=()=>element('#socResults').innerHTML
    assert.match(stage(),/Общество и законы/)
    assert.equal(run('socState.out.scope.homes'),10000)
    assert.equal(run('socState.out.proposal.rules.cap'),100)
    assert.equal(run('socState.out.study.count'),20)
    for (const tab of run('Object.keys(socViews)')){
      verify('socTab('+JSON.stringify(tab)+')')
      for (const year of [0,1,7,18,20]){
        verify('socYear('+year+')')
        assert.doesNotMatch(social(),/NaN|undefined|[+-]?Infinity/)
      }
    }
    verify("socTab('election');socYear(0);socTab('parliament')")
    assert.equal(run("socState.track"),'voted')
    assert.match(social(),/Поимённые позиции/)
    assert.match(social(),/Пробное голосование/)
    assert.match(social(),/Выбор депутатов/)
    assert.equal(run('socState.out.scope.conditions.discipline'),run('socInitial().discipline'))
    assert.equal(run('socInitial().agenda'),0)
    for (const track of ['base','voted','law']){
      verify("socState.track='"+track+"';socState.division='initiative';socYear(2)")
      verify("socState.member=socState.out.paths[socState.track].rows[2].politics.governorPerson;socRender()")
      assert.match(social(),/Губернатор · весь штат/)
      assert.match(social(),/История инициатив/)
      assert.match(social(),/Личная поддержка/)
    }
    verify("socTab('power');socYear(20)")
    const decision=run('socState.out.paths.voted.rows.filter(r=>r.politics.vote).at(-1).politics')
    assert.match(social(),decision.actors.some(a=>a.flip)?/Исход меняют/:/Исключение одной группы/)
    assert.equal(run("socYears(3)"),'года')
    for(const [tab,field,metrics,label] of [['shadow','shadowMetric','socShadowMetrics',/Участники сделки/],['justice','crimeMetric','socJusticeMetrics',/Дела и участники/],['market','marketMetric','socMarketMetrics',/Остаток на стройку/],['production','productionMetric','socProductionMetrics',/Сверка за/],['choice','planMetric','socPlanMetrics',/История решений семьи/]]){
      for(const key of run('Object.keys('+metrics+')')){
        verify("socState."+field+"="+JSON.stringify(key)+";socTab("+JSON.stringify(tab)+");socYear(1)")
        assert.match(social(),label)
        assert.match(social(),/socPlot/)
      }
    }
    for(const kind of ['all','contract','payroll']){
      verify("socState.dealType="+JSON.stringify(kind)+";socTab('shadow');socYear(1)")
      assert.match(social(),/Влияние на закупки/)
      assert.match(social(),/socTrail/)
    }
    verify("socTab('choice');socYear(2)")
    assert.match(social(),/Свой опыт/)
    assert.match(social(),/Пример знакомого/)
    for(const i of [1,6,12]){
      verify('socState.month='+i+';socTab("production");socYear(7)')
      assert.ok(social().includes(run("socMonths[socState.month-1]")+' · 2033'))
      assert.match(social(),/Кредит и банкротства/)
    }
    for(const key of run('Object.keys(socFields)')){
      verify("socState.field="+JSON.stringify(key)+";socTab('effects')")
      assert.match(social(),/socPlot/)
    }
    for(const branch of ['base','voted','law'])verify('socState.track='+JSON.stringify(branch)+';socTab("families")')
    verify("socTab('legal')")
    assert.match(social(),/7-103-102/)
    await run('socSource(0)')
    assert.match(element('#modal').innerHTML,/General powers/)
    for(const level of [90,95,99])verify('socState.confidence='+level+';socTab("study")')
    assert.match(social(),/Проверка начальных условий/)
    assert.match(social(),/Проверка по доле собственников/)
    assert.match(social(),/Сверка доходов и закупок/)
    assert.match(social(),/Что меняют опыт, рынок и ресурсы/)
    assert.equal(run('Object.keys(socState.out.study.sensitivity).length'),8)
    verify('let exported;saveText=(n,t)=>exported=t;socFile(true)')
    assert.equal(run('exported').split('\n').length,64)
    for (const key of ['mortgageError','buildingError','crimeError','corruption','deferred']) assert.ok(run('exported').includes(key))
    verify('socLawFile()')
    assert.equal(JSON.parse(run('exported')).clauses[0].value,100)
    verify('socExecutionFile()')
    assert.equal(run('exported').split('\n').length,64)
    assert.match(run('exported'),/law,2027,1,cap,100,active/)
    verify("socTab('execution');socYear(1)")
    assert.match(social(),/Календарь норм/)
    assert.equal(run("Object.keys(socState.catalog.instruments).length"),18)
    const form=run("socLawFields({...socState,law:{version:1,clauses:[{key:'child',value:100,below:4000,taper:1500,district:'N',when:{metric:'stress',op:'gt',value:5}}]}})")
    assert.match(form,/Снижать с/)
    assert.match(form,/Условие за прошлый год/)
    assert.doesNotMatch(form,/undefined|NaN/)
    verify('socRollFile()')
    assert.match(run('exported'),/initiativeCast/)
    assert.equal(run('exported').split('\n').length,1+run('Object.values(socState.out.paths).flatMap(p=>p.rows.flatMap(r=>r.politics.roster)).length'))
    const [columns,...rolls]=run('exported').split('\r\n').map(line=>line.split(','))
    const flag=(record,name)=>record[columns.indexOf(name)]==='true'
    assert.ok(rolls.every(rec=>!flag(rec,'initiativeCast')))
    assert.ok(rolls.some(rec=>flag(rec,'cast')))
    assert.ok(rolls.every(rec=>!flag(rec,'cast')||rec[0]==='voted'))
    verify('socDealsFile()')
    assert.match(run('exported'),/partnerShare/)
    assert.equal(run('exported').split('\n').length,1+run('Object.values(socState.out.paths).flatMap(p=>p.rows.slice(1).flatMap(r=>r.jointCases)).length'))
    verify('socMonthsFile()')
    assert.equal(run("exported").split('\n').length,721)
    assert.match(run('exported'),/payroll_cents/)
    verify('socFile(false)')
    assert.equal(JSON.parse(run('exported')).paths.law.rows[1].forced,1972)
    verify("socHelp();go(22);go(23)")
    console.log("society · legislative references, power, elections, controls, generations and exports checked")
    return
  }
  if(name==='economy'||name==='cycles'){
    assert.match(stage(),/Test a shock/)
    assert.match(stage(),/Company books/)
    for (const label of run('Object.keys(run.industry.presets)')){
      await run('testEconomy('+JSON.stringify(label)+')')
      assert.equal(run('economyState().label'),label)
      assert.equal(run('industryMonth'),8)
      assert.equal(run('industryShock.gained+industryShock.lost+industryShock.same'),10000)
      assert.equal(run('industryShock.ledger.every(x=>x.residual===0)'),true)
      assert.match(stage(),/20 paired runs · 95% CI/)
      assert.equal(stage().includes('vs export slump alone'),['Public orders','Tight credit','Startup push'].includes(label))
      verify('selectIndustryMonth(1)')
      verify('selectIndustryMonth(12)')
    }
    for(const k of run('Object.keys(macroFields)'))verify("industryField='"+k+"';industryView()")
    verify("let result;saveText=(n,t)=>result=t;exportEconomy()")
    assert.equal(run('result').trim().split(/\r?\n/).length,25)
    assert.match(run('result'),/bank_equity/)
    verify("exportFactory()")
    assert.match(run('result'),/opening_stock/)
    verify("selectIndustryMode('proposal')")
    assert.match(stage(),/With proposal/)
    verify("selectIndustryMode('current')")
    assert.doesNotMatch(stage(),/Household budgets/)
    verify("selectIndustryMode('shock')")
    assert.match(stage(),/Household budgets/)
    if(name==='cycles'){
      assert.equal(run('run.industry.banks.length'),3)
      verify("selectEconomyLens('founders')")
      assert.match(stage(),/Resident businesses/)
      verify("founderFilter='new';industryView()")
      verify("selectEconomyLens('money')")
      assert.match(stage(),/Deposit liabilities/)
      assert.match(stage(),/Loan applications/)
      assert.match(stage(),/Cash changes across nine accounts/)
      verify("selectEconomyLens('markets')")
      assert.match(stage(),/Manufacturing/)
      verify("selectIndustryMode('current');go(20);loadSample('Started a business')")
      assert.match(stage(),/Started company #/)
      verify("showVenture(personHome.paths[0][personMonth-1].startup_id,personMonth)")
      assert.match(stage(),/owns 100%/)
      assert.match(run("answerQuestion('сколько было эмиссии')"),/Эмиссия/)
      assert.match(run("answerQuestion('сколько создано стартапов')"),/Основатели/)
    }
    verify("go(5);showAccounts('ledger')")
    verify("go(19)")
    if(name==='cycles'){
      assert.match(stage(),/Monthly cycles/)
      verify("setRecap(true)")
      assert.ok(run("pathRows.some(r=>r.paths[0].outside_equity>0)"))
      verify("cycleSeries='price_index';pathKey='policy_bp';pathView()")
      verify("exportMonths()")
      assert.equal(run('result').trim().split(/\r?\n/).length,61)
      verify("exportPath()")
      assert.match(run("result"),/price_index_jan100/)
      verify("setRecap(false)")
      assert.equal(run("pathRows.some(r=>r.paths[0].outside_equity>0)"),false)
    }
    verify("go(21)")
    assert.equal(run("scaleInfo().draws"),20)
    console.log(name+' · markets, credit, shocks, companies, household budgets and CSV checked')
    return
  }
  if(name==='scale'){
    assert.match(stage(),/Scale & precision/)
    assert.match(stage(),/Policy effects and significance/)
    assert.match(stage(),/5,000 households meet this tolerance/)
    assert.match(stage(),/Base · Outside/)
    assert.match(stage(),/5,000 homes pass against the larger reference/)
    assert.match(stage(),/seeds 142–161/)
    verify("scaleMeasure='budget';scaleView()")
    assert.match(stage(),/Keep 10,000 homes/)
    verify("scaleMeasure='career';scaleView()")
    assert.match(stage(),/20 independent draws/)
    assert.match(stage(),/64 \/ 64/)
    assert.equal(run("scaleInfo().panels.length"),4)
    assert.equal(run("scaleInfo().draws"),20)
    assert.match(stage(),/Adjusted p/)
    verify("baselineView=true;scaleView()")
    assert.match(stage(),/5,000 households meet this tolerance/)
    assert.equal(run("scaleFit(scaleInfo().panels[0])"),'Outside')
    assert.equal(run("scaleFit(scaleInfo().panels[1])"),'Unresolved')
    for (const k of run('Object.keys(scaleMeasures)')){
      for (const confidence of [90,95,99]){
        for(const b of [true,false]){
          verify("scaleMeasure='"+k+"';scaleLevel="+confidence+";baselineView="+b+";scaleView()")
          assert.ok(stage().includes(confidence+'% CI'))
          assert.equal(/Policy effects and significance/.test(stage()),!b)
        }
      }
    }
    verify("scaleLimits.budget=.01;scaleTarget.residents=3000000;scaleView()")
    assert.match(stage(),/No smaller size confirmed/)
    verify("let result;saveText=(n,t)=>result=t;exportStudy()")
    assert.match(run('result'),/adjusted_p/)
    assert.match(run('result'),/effect_gap/)
    verify("go(20)")
    assert.match(stage(),/Preference for routine/)
    assert.match(stage(),/5 years before January/)
    assert.match(stage(),/Skills before and after January/)
    verify("loadSample('Familiar routine')")
    assert.match(stage(),/Used familiar skills/)
    verify("agentSettings()")
    assert.match(element('#modal').innerHTML,/Routine influence/)
    verify("data.sampling=null;go(21)")
    assert.match(stage(),/single run/)
    console.log('scale · levels, gaps, projection, significance, history, habitual choice and CSV checked')
    return
  }
  if(name==='agents'){
    assert.equal(run('personId'),18000)
    assert.equal(run('personMonth'),3)
    assert.match(stage(),/Career outcomes by starting skill/)
    assert.match(stage(),/40\.04% chance/)
    assert.match(stage(),/Test different skills/)
    assert.match(run("agentAnswer('сколько работников получили повышение по службе?')"),/Получили повышение/)
    assert.match(run("agentAnswer('how many promotions?')"),/Total promotions/)
    assert.ok(run(`Object.values(data.examples).every(info=>info.members.every(p=>info.decisions.every(side=>
      side[p.person].every(r=>Object.entries(skillFactors(p,r)).every(([key,parts])=>
        (!p.focal && ['task_chance','promotion_chance'].includes(key))||
        previewChance(key,parts)===r[key.replace('_chance','_bp')])))))`))
    for (const [k,v] of Object.entries(run('({...currentPerson(),...personRow(personId,personMonth)})')))
      element('#try_'+k).value=v
    verify("skillExperiment()")
    assert.match(element('#skillPreview').innerHTML,/26\.43% · Pass/)
    element('#try_craft').value=0
    verify("previewSkills()")
    assert.match(element('#skillPreview').innerHTML,/26\.43% · Miss/)
    assert.equal(run('personRow(personId,personMonth).craft'),72)
    verify("let exportText;saveText=(n,t)=>exportText=t;exportAgent()")
    assert.equal(run('exportText').trim().split(/\r?\n/).length,25)
    assert.match(run('exportText'),/promotion_bp/)
    await run('agentToJournal()')
    assert.match(element('#case').innerHTML,/Skills & chances/)
    verify('fromJournal(chosen,caseMonth)')
    for(const label of run('sampleList()')){
      verify("loadSample("+JSON.stringify(label)+")")
      assert.match(stage(),/Resident #/)
      assert.equal(run('personId'),run('run.agents.examples['+JSON.stringify(label)+'].person'))
    }
    verify('agentSettings()')
    assert.match(element('#modal').innerHTML,/Personal draw/)
    verify("go(19);pathKey='promotions';pathView()")
    verify('baselineView=true;go(20)')
    assert.match(stage(),/Career outcomes by starting skill/)
    console.log('agents · person histories, odds, skill preview, raises, journal, questions and CSV checked')
    return
  }
  if(name==='benefits'){
    assert.match(stage(),/Who benefits\?/)
    verify("go(20)")
    assert.match(stage(),/Personal skill checks are off/)
    verify("go(17)")
    assert.ok(run('run.policy.sharing===2000 && run.config.payout===50 && run.config.behavior_model===1'))
    assert.ok(run('scopeData.beneficiaries.total.paths[1].profit_pay>0'))
    assert.equal(run('rolePreview().reduce((s,r)=>s+r.homes,0)'),10000)
    verify("powerSwitch('vote');setAdvocacy(-1,10)")
    assert.match(element('#voteArea').innerHTML,/without advocacy/)
    assert.ok(run('powerTrials().response.shift>0'))
    const shift=run('powerTrials().response.shift')
    verify("go(17);benefitField='purchasing_monthly';selectBenefit(0)")
    assert.match(stage(),/\$3,874.57/)
    assert.match(stage(),/assumed advocacy weight/)
    await run('setWindow(1,3)')
    assert.equal(run('powerTrials().response.shift'),shift)
    assert.equal(run('scopeData.beneficiaries.total.won'),0)
    verify("draft.sharing=3000;updateDecision()")
    assert.equal(run('powerTrials().response.shift'),0)
    verify("draft.sharing=2000;updateDecision();setTrialSource('records')")
    assert.ok(run('powerTrials().historical && !powerTrials().response'))
    verify("setTrialSource('votes');go(17);selectBenefit(1)")
    assert.match(stage(),/Employee profit share/)
    verify("go(18)")
    assert.match(stage(),/mean absolute error/)
    await run('setWindow(4,12,17)')
    verify("let output;saveText=(n,t)=>{output=t};exportBenefits()")
    assert.match(run('output'),/profit_pay_USD/)
    assert.match(run('output'),/purchasing_monthly_USD/)
    assert.match(run('output'),/tax_burden_pct/)
    assert.match(run("agentAnswer('who benefits?')"),/Worker and owner/)
    assert.match(run("agentAnswer('кому это выгодно?')"),/Работники с долей собственности/)
    verify("go(19);exportPath()")
    assert.match(stage(),/Through 2030/)
    assert.match(run('output'),/cumulative_mean_change_USD/)
    assert.match(run('output'),/^"2030","proposal","10000","42",/m)
    assert.equal(run('output').trim().split(/\r?\n/).length,11)
    assert.equal(run("pathRows.at(-1).cumulative_gain"),7530)
    for (const key of run('Object.keys(pathMetrics)')) verify("pathKey='"+key+"';pathView()")
    verify('go(18)')
    verify("rentCSV()")
    assert.match(run('output'),/2024/)
    verify("benefitCut='roles';selectBenefit(1);openHome(benefitPlan().focus.example)")
    assert.match(element('#case').innerHTML,/Decisions and ownership/)
    assert.match(element('#case').innerHTML,/Portfolio/)
    console.log('benefits · roles, political response, questions, journal, history, five-year path and CSV checked')
    return
  }
  if (name === 'authority') {
    assert.match(stage(), /Who decides in Colorado/)
    assert.match(element('#govDetail').innerHTML, /<h2>Governor<\/h2>/)
    assert.match(report, /data:image\/jpeg;base64,/)
    assert.match(report, /<symbol id="ph-pen-nib"/)
    verify("showInstitution('house')")
    assert.equal(run('govHistory.at(-1)'), 'governor')
    assert.equal((element('#govMap').innerHTML.match(/data-node=/g) || []).length, 4)
    verify('setGovOverview(true)')
    assert.equal((element('#govMap').innerHTML.match(/data-node=/g) || []).length, 20)
    verify("chooseVoteCase('review')")
    assert.equal(run('selectedAuthority'), 'district')
    assert.match(element('#govDetail').innerHTML, /Invalidated after a challenge/)
    verify("setGovOverview(false);chooseVoteCase('override')")
    assert.equal(run('selectedAuthority'), 'senate')
    assert.match(element('#govDetail').innerHTML, /Override · 24 of 35/)
    console.log('authority · offline entry, navigation, vote and review checked')
    return
  }
  assert.match(stage(), name === 'overview' ? /Colorado under current rules/ : /Who gains from the decision/)
  assert.match(stage(), /class="regionHero"/)
  assert.match(stage(), /class="wheel"/)
  assert.match(stage(), /class="signedTrack"/)
  assert.equal((element('#rail').innerHTML.match(/aria-current="page"/g) || []).length, 1)
  verify('go(17)')
  for(const key of run('Object.keys(benefitCuts)')){
    verify("benefitCut='"+key+"';benefitView();selectBenefit(0)")
    assert.match(stage(),/Household budget/)
  }
  for(const key of run('Object.keys(benefitFields)')){
    verify("benefitField='"+key+"';benefitScaleSet('mean');benefitScaleSet('total')")
  }
  for(const key of run('Object.keys(benefitRates)')){
    verify("benefitField='"+key+"';benefitView()")
    assert.match(stage(),/shares and living standards/)
  }
  verify("benefitField='purchasing_monthly';benefitView()")
  assert.equal(run("benefitDisplay(benefitField,null,true)"),'—')
  assert.equal(run("benefitDisplay('tax_burden_pct',0,true)"),'0.00 pp')
  verify('go(18)')
  assert.match(stage(),/2023 → 2024/)
  verify('go(19)')
  assert.match(stage(),/Through 2030/)
  assert.equal(run('pathRows.length'),5)
  assert.equal(stage().includes('With change'),name==='report')
  verify('go(6)')
  assert.match(stage(), /class="plotRow"/)
  verify('go(15)')
  assert.equal(run('Object.keys(indexSpecs).length'), 19)
  assert.equal(run('Object.values(indexSubjects).flatMap(v=>v[1]).length'), 19)
  assert.match(stage(), /How the state balance adds up/)
  assert.match(stage(), /Who receives the money/)
  for (const k of run('Object.keys(indexSpecs)')) {
    verify("selectIndicator('" + k + "')")
    assert.match(stage(), /indexPlot/)
    verify('reportTable=true;focusMonth(scopeData.lo)')
    assert.match(element('#reportPlot').innerHTML, /<table>/)
    verify('reportTable=false;focusMonth(scopeData.hi)')
  }
  for (const side of [0,1]) {
    const [taxes,cash,grants,balance]=run('fiscalRows('+side+')')
    assert.equal(taxes+cash+grants, balance)
  }
  verify("chooseSubject('choice');setIndexWeight('choice','jobs2',0)")
  assert.equal(run("indexStats('choice').last"),run("indexStats('shops2').last"))
  assert.equal(run("composite({x:null,y:10},{x:1,y:1})"),null)
  assert.equal(run("composite({x:null,y:10},{x:0,y:1})"),10)
  verify("resetIndex('choice');chooseSubject('stability');setIndexWeight('stability','working',2)")
  assert.match(stage(), /40% weight/)
  verify("resetIndex('stability');selectIndicator('real')")
  const paper=run("documentReport('')").split('</style>')[1]
  assert.doesNotMatch(paper,/onclick=|<script|NaN|undefined|[+-]?Infinity/)
  assert.match(paper,/printCover regionHero/)
  assert.match(paper,/Economic choice/)
  assert.equal(paper.includes('Why do residents gain or lose?'),name==='report')
  for (const key of run('Object.keys(cuts)')) assert.ok(run("dimensionGuide('"+key+"')").includes('How it affects'))
  for (const role of ['draft','court','analysis']) {
    assert.ok(run("modelSelect('"+role+"')").match(/<option/g).length>=2)
  }
  assert.match(run("agentMode.analysis='audit';agentAnswer('как изменилась покупательная способность?')"),/индекс цен × 100/)
  assert.match(run("agentAnswer('how did stability change?')"), /Weighted average/)
  assert.match(run("agentMode.analysis='brief';agentAnswer('price index')"), /Real take-home income/)
  verify('showRules()')
  for (const key of ['owners','sample','budget','cash','power']) verify("explain('" + key + "')")
  for (const key of ['income','ledger','market','state','welfare']) verify("accountTab='" + key + "';go(5)")
  for (const page of [6, 9, 1, 7, 3, 4, 2, 14]) verify('go(' + page + ')')
  for (const view of ['map','vote','news','court']) verify("powerSwitch('" + view + "')")
  verify("customCode='';draft={...data.base,wage:1700};powerSwitch('vote');setTrialSource('records')")
  verify("powerSwitch('map');showInstitution('house');chooseVoteCase('review')")
  verify("draft={...run.policy};powerSwitch('vote');chooseVoteCase('pass');setTrialSource('votes')")
  verify("go(6);groupBudget(-1);guideBook();yearHelp()")
  for (const key of run('Object.keys(cuts)')) verify("chooser='" + key + "';go(6);groupBudget(0)")
  for (const key of run('Object.keys(metricLabel)')) verify("indicator='" + key + "';go(6)")
  for (const key of run('Object.keys(dimensions)')) verify("openEvidence('" + key + "')")
  for (const key of run('Object.keys(assetNames)')) verify("assetKey='" + key + "';go(9)")
  for (const key of run('Object.keys(timelineLabels)')) verify("trendKey='" + key + "';go(1)")
  for (const k of run('Object.keys(data.windows)')) {
    verify("scopeData=data.windows['" + k + "'];go(5)")
    assert.match(stage(), /Where the money goes/)
    verify('go(15)')
    assert.match(stage(), /Monthly average/)
  }
  if (name === 'report') {
    verify('go(0);go(12);go(5);materialOnly=true;draw()')
    await run('setWindow(1,3)')
    assert.equal(run('scopeData.all.stats.margin.won + scopeData.all.stats.margin.lost'), 0)
    verify('baselineView=true;go(5)')
    assert.doesNotMatch(stage(), /Residents better off/)
  }
  console.log(name + ' · all saved intervals and views checked')
}
inspect('society').then(()=>inspect('overview')).then(() => inspect('report')).then(() => inspect('authority')).then(()=>inspect('benefits')).then(()=>inspect('agents')).then(()=>inspect('scale')).then(()=>inspect('economy')).then(()=>inspect('cycles')).catch(e => {
  console.error(e.message.slice(0, 350))
  process.exitCode = 1
})
