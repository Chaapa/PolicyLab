// Pure geography and coverage checks. No browser, network or dependencies required.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const root = path.join(__dirname, '../web')
const geometry = JSON.parse(fs.readFileSync(path.join(root, 'map.json'), 'utf8'))
const code = fs.readFileSync(path.join(root, 'geography.js'), 'utf8')
const api = vm.runInNewContext(code + '\n;({ regionIndex, validSelection, modelSelection, combinedBounds, searchRegions })')
const active = [{id:'US-CO', name:'Colorado', year:2026}]
const catalog = api.regionIndex(geometry, active)
assert.equal(catalog.regions.size, geometry.states.length + geometry.world.length)
assert.equal(catalog.families.get('USA').length, 51)
assert.equal(catalog.regions.get('US-CO').model.year, 2026)
assert.throws(() => api.regionIndex({...geometry,states: [...geometry.states,geometry.states[0]]}, active), /Duplicate/)
for (const [q,key] of [['  колорадо ','US-CO'],['USA','USA'],['США','USA'],['New Mexico','US-NM'],['WY','US-WY'],['utah','US-UT'],['Япония','JPN']]) {
  assert.equal(api.searchRegions(q,catalog)[0].id,key)
}
assert.equal(api.searchRegions('',catalog)[0].id,'US-CO')
assert.equal(api.searchRegions('zzz non existent',catalog).length,0)
const saved = ['US-UT','US-CO','US-CO', 'US-WY','missing','USA',null,'CAN']
const selected = api.validSelection(saved, catalog)
assert.deepEqual([...selected],['US-UT','US-CO','US-WY','CAN'])
assert.equal(api.validSelection('US-CO',catalog).size,0)
assert.equal(api.validSelection([],catalog).size,0)
const plan = api.modelSelection(selected,catalog)
assert.deepEqual(Array.from(plan.ready,x=>x.id),['US-CO'])
assert.deepEqual(Array.from(plan.waiting,x=>x.id),['US-UT','US-WY','CAN'])
const hypothetical = api.regionIndex(geometry,[...active,{id:'US-UT',name:'Utah',year:2026}])
assert.equal(api.modelSelection(selected,hypothetical).ready.length,2)
assert.equal(api.modelSelection(selected,catalog).ready.length,1)
assert.equal(api.combinedBounds([]),null)
const areas=Array.from(selected,key=>catalog.regions.get(key))
const box=api.combinedBounds(areas)
for (const item of areas) {
  assert.ok(item.bounds[0]>=box[0] && item.bounds[1]>=box[1])
  assert.ok(item.bounds[2]<=box[2] && item.bounds[3]<=box[3])
}
const us=geometry.views.USA
for (const state of geometry.states){
  if (state.code==='AK'||state.code==='HI') continue
  assert.ok(state.x>=us[0] && state.x<=us[2] && state.y>=us[1] && state.y<=us[3],state.id)
}
console.log('Map checks passed for bilingual search, selected regions, shared bounds and coverage')
