// Build printable examples with the same report templates as the live workbench.
// Run after the reference Colorado run and the two interactive HTML snapshots.
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const assert = require('node:assert/strict')
const {execFileSync} = require('node:child_process')
const root = path.resolve(__dirname, '..')
const dir = path.join(root, 'runs/colorado')
const interpreter = process.argv[2] || path.join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')

// Read the same residents, payments and job matches as the saved simulation.
function exampleGroup(filters, lo, hi) {
  const script = `
import json
import sys
import pandas as pd
from pathlib import Path
from policylab.state.agents import Experiment
from policylab.state.engine import Run, Panel
from policylab.state.periods import custom_cohort
from policylab.state.policy import BASE

folder = Path("runs/colorado")
manifest = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
def table(name):
    return pd.read_parquet(folder/(name+".parquet"))
def branch(name):
    return Panel(*(table(name+"_"+field) for field in ("households","firms","landlords")),
                 pd.read_csv(folder/(name+"_ledger.csv")))
run = Run(Experiment(**manifest["config"]), BASE.amend(manifest["bill"]), table("synthetic_households"),
          branch("baseline"), branch("bill"), table("synthetic_residents"), manifest["program"])
out = custom_cohort(run, int(sys.argv[1]), int(sys.argv[2]), json.loads(sys.argv[3]))
print(json.dumps(out, allow_nan=False, ensure_ascii=True))
`
  return JSON.parse(execFileSync(interpreter, ['-c', script, lo+'', hi+'', JSON.stringify(filters)], {cwd:root,encoding:'utf8'}))
}

async function makeReport(source, stem) {
  const raw = fs.readFileSync(path.join(dir,source+'.html'), 'utf8')
  const body = raw.slice(raw.indexOf('<script>')+8,raw.lastIndexOf('</script>'))
  const nodes = new Map()
  const get = k => {
    if (!nodes.has(k)) nodes.set(k, {innerHTML:'',classList:{add(){},remove(){},toggle(){}}})
    return nodes.get(k)
  }
  const context = vm.createContext({document:{querySelector:get,body:get('body')},scrollTo(){},
    clearInterval(){},clearTimeout(){},setTimeout(){},css:raw.split('<style>')[1].split('</style>')[0]})
  const run = text => vm.runInContext(text,context)
  await run(body)
  assert.equal(run('comparing()'), source==='report')
  if(source==='report'){
    run("cohortFilters={age:['25–34'],tenure:['Renter'],family:['With children']};cohortName='Young renters with children'")
    context.sample=exampleGroup(run('cohortFilters'),run('scopeData.lo'),run('scopeData.hi'))
    assert.ok(context.sample.focus.n>0)
    assert.equal(context.sample.n,run('scopeData.all.n'))
    run('cohortCache={key:cohortKey(),result:sample}')
  }
  const doc=run('documentReport(css)')
  const content=doc.split('</style>')[1]
  assert.doesNotMatch(content,/NaN|undefined|[+-]?Infinity|<script|onclick=/)
  assert.match(content,/System stability/)
  assert.match(content,/How the state balance adds up/)
  if(source==='report')assert.match(content,/Young renters with children/)
  fs.writeFileSync(path.join(dir,stem+'.html'),doc)
  const csv=run('let csvText;saveText=(n,t)=>{csvText=t};exportMeasures();csvText')
  assert.equal(csv.split('\r\n').length,1+run('periodsCount()*Object.keys(indexSpecs).length*(comparing()?2:1)'))
  fs.writeFileSync(path.join(dir,stem+'.csv'),csv)
  if(source==='report'){
    const group=run('groupCSV();csvText')
    assert.doesNotMatch(group,/NaN|undefined|Infinity/)
    fs.writeFileSync(path.join(dir,stem+'-group.csv'),group)
  }
  console.log(stem,run('windowName()'),run('indicatorHeadline("real")'),run('scopeData.all.stats.margin.won'),run('scopeData.all.stats.margin.lost'))
}
makeReport('overview','economic-outlook').then(()=>makeReport('report','policy-impact')).catch(err=>{
  console.error(err.message.slice(0,650));process.exitCode=1
})
