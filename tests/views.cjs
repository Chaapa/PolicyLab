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
    for (const id of ['#stage', '#rail', '#voteArea', '#ranking', '#modal', '#case', '#powerSummary', '#govMap', '#govDetail', '#reportPlot', '#cohortResult']) {
      const bad = /NaN|undefined|[+-]?Infinity|Unable to start/.exec(element(id).innerHTML)
      assert.ok(!bad, name + ' · ' + expression + ' · ' + id + ' · ' + (bad || [''])[0])
    }
  }
  await run(script)
  assert.equal(run('comparing()'), name === 'report')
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
inspect('overview').then(() => inspect('report')).then(() => inspect('authority')).catch(e => {
  console.error(e.message.slice(0, 350))
  process.exitCode = 1
})
