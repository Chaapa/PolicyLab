// Compare simulated routes, seeded passage, news interventions and historical replay.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const ctx={data:{history:JSON.parse(fs.readFileSync('data/regions/US/CO/laws/session-2025.json','utf8')),
 rules:{wage:{domain:'Work'},child:{domain:'Budget'}},base:{}},changes:x=>x,draft:{wage:1800},
 customCode:'child = 75',pendingText:false,draftCount:()=>1,config:{seed:42}}
const run=code=>vm.runInContext(code,ctx)
vm.createContext(ctx)
for(const name of ['institutions','council','session'])run(fs.readFileSync('web/'+name+'.js','utf8'))
const summary=(patch={},risk={},seed=5,news=0)=>ctx.trialSummary({...run('civic'),...patch},false,{...run('risk'),...risk},seed,news)
const a=summary(),b=summary()
assert.deepEqual(a,b)
assert.equal(a.passed+Object.values(a.losses).reduce((x,y)=>x+y,0),5000)
assert.ok(a.passed<a.approved && a.approved<a.n)
assert.ok(summary({}, {},5,3).passed>a.passed)
assert.equal(summary({},{release:0}).approved,0)
assert.equal(summary({route:'initiative'},{qualify:0}).approved,0)
assert.equal(summary({},{challenge:100,adverse:100}).passed,0)
assert.equal(summary({},{release:100,spread:0,veto:0,challenge:0}).passed,5000)
assert.equal(summary({house:32},{release:100,spread:0,veto:0}).passed,0)
assert.equal(summary({},{release:100,spread:0,veto:100}).passed,0)
assert.equal(summary({overrideH:44,overrideS:24},{release:100,spread:0,veto:100,challenge:0}).passed,5000)
assert.equal(run("decision({...civic,route:'initiative',titleDenied:true},false).pass"),false)
assert.equal(run("decision({...civic,court:'stay'},false).enacted"),true)
assert.equal(run("decision({...civic,court:'stay'},false).pass"),false)
assert.equal(run('Object.keys(authority).length'),20)
assert.ok(run('edges.every(([a,b])=>authority[a]&&authority[b])'))
assert.equal(run('edges.length'),27)
assert.equal(run('new Set(edges.map(([a,b])=>[a,b].sort().join(" "))).size'),27)
const institutions=run('Object.keys(authority).sort()')
const {govLinks,govOther}=run('({govLinks,govOther})')
assert.deepEqual(run('Object.keys(govMeta).sort()'),institutions)
const html=fs.readFileSync('web/index.html','utf8')
for(const {symbol} of run('Object.values(govMeta)'))assert.ok(html.includes('id="ph-'+symbol+'"'))
for(const narrow of [false,true]){
 const full=ctx.govPositions('house',true,narrow)
 assert.deepEqual(Object.keys(full).sort(),[...institutions])
 assert.equal(new Set(Object.values(full).map(String)).size,20)
 for(const name of institutions){
  const links=govLinks(name),focus=ctx.govPositions(name,false,narrow)
  assert.deepEqual(ctx.govPositions(name,true,narrow),full)
  assert.deepEqual(Object.keys(focus).sort(),[name,...links.map(link=>govOther(link,name))].sort())
  for(const [x,y] of Object.values(focus))assert.ok(x>0&&x<100&&y>0&&y<100)
  run('selectedAuthority="'+name+'"')
  for(const [a,b] of links){
   for(const [all,positions] of [[true,full],[false,focus]]){
    const w=narrow?335:565
    const point=key=>{
     const [x,y]=positions[key]
     return {key,x:x*w/100,y:y*6,r:18,bottom:y*6+40}
    }
    const line=ctx.govConnector(point(a),point(b),all,narrow,w)
    assert.doesNotMatch(line.path,/undefined|NaN|Infinity/)
    assert.ok(line.x>0&&line.x<w&&line.y>0&&line.y<600)
   }
  }
 }
}
for(const [key,[,patch]] of Object.entries(run('manualCases'))){
 const decision=ctx.decision({...run('civic'),...patch},false)
 const steps=ctx.govPath(decision)
 assert.ok(steps.every(s=>institutions.includes(s.key)))
 assert.equal(steps.at(-1).state,decision.pass?'pass':'stop')
 assert.equal(steps.some(s=>s.key==='effect'),decision.pass)
 if(key==='override')assert.equal(steps.map(s=>s.key).join(','),'committee,house,senate,governor,house,senate,effect')
 if(key==='veto')assert.equal(steps.at(-1).key,'house')
}
assert.ok(run("peerBills().tags.includes('Children & Domestic Matters')"))
assert.ok(run("peerBills().tags.includes('Labor & Employment')"))
assert.equal(run('new Set(peerBills().pool.map(x=>x.id)).size'),run('peerBills().pool.length'))
const hist=run("trialSource='records';powerTrials()")
assert.equal(hist.historical,true)
assert.deepEqual(hist,run('powerTrials()'))
assert.ok(run("peerBills().pool.some(b=>b.id===powerTrials().sample.reference)"))
assert.equal(run("subjectFilter='all';peerBills().signed"),476)
assert.equal(run("subjectFilter='all';peerBills().veto"),11)
assert.equal(run("customCode='levy = 50';sessionEnabled()"),false)
assert.equal(run("newsVotes={a:1,b:1,c:1,d:1,e:1,f:1};newsShift()"),5)
const groups=[{label:'A',homes:90,won:50,lost:20},{label:'B',homes:10,won:0,lost:10}]
assert.equal(ctx.coalitionStats(groups,10,{}).shift,2)
assert.equal(ctx.coalitionStats(groups,10,{A:0,B:5}).shift,-10)
assert.equal(ctx.coalitionStats(groups,10,{A:0,B:0}).shift,0)
assert.equal(ctx.coalitionStats(groups,0,{}).shift,0)
console.log('Trial routes, outcomes, references and support shifts checked')
