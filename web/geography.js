// IDs and bounds stay independent of the current view, selection order and model coverage.
function regionIndex(geometry, models) {
 const available=new Map(models.map(r=>[r.id,r]))
 const regions=new Map(), families=new Map()
 for(const item of [...geometry.world,...geometry.states]){
  const itemKey=item.id
  if(regions.has(itemKey))throw Error('Duplicate region '+itemKey)
  const info={...item, model:available.get(itemKey)}
  regions.set(itemKey,info)
  if(item.parent){
   if(!families.has(item.parent))families.set(item.parent,[])
   families.get(item.parent).push(info)
  }
 }
 return {available, regions, families}
}
function validSelection(ids, catalog){
 return new Set((Array.isArray(ids)?ids:[]).filter(key=>catalog.regions.has(key)&&!catalog.families.has(key)))
}
function modelSelection(ids, catalog){
 const ready=[],waiting=[]
 for(const key of ids){
  const r=catalog.regions.get(key)
  if(r)(r.model?ready:waiting).push(r)
 }
 return {ready,waiting}
}
function combinedBounds(regions){
 if(!regions.length)return null
 const [x0,y0,x1,y1]=regions[0].bounds
 return regions.reduce((a,{bounds:b})=>[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])],[x0,y0,x1,y1])
}
function searchRegions(text,catalog){
 const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim()
 const q=normalize(text)
 if(!q)return [...catalog.regions.values()].filter(r=>r.model||catalog.families.has(r.id)).sort((a,b)=>Number(!!b.model)-Number(!!a.model))
 return [...catalog.regions.values()].map(item=>{
  const keys=[item.name,item.local,item.code,item.id,item.short,...(item.id==='USA'?['US','США','Америка']:[])].filter(Boolean).map(normalize)
  const score=keys.includes(q)?0:keys.some(w=>w.startsWith(q))?1:keys.some(w=>w.includes(q))?2:3
  return {item,score}
 }).filter(r=>r.score<3).sort((a,b)=>a.score-b.score||Number(!!b.item.parent)-Number(!!a.item.parent)||a.item.name.localeCompare(b.item.name)).map(r=>r.item)
}
const atlasIcons={
 search:'<circle cx="10.6" cy="10.6" r="6.8"/><path d="m16 16 5 5"/>',
 scale:'<path d="m3 7 9-4 9 4-9 4zM3 12l9 4 9-4M3 17l9 4 9-4"/>',
 globe:'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
 region:'<path d="m3 5 6-2 6 3 6-2v15l-6 2-6-3-6 2zM9 3v15M15 6v15"/>',
 target:'<path d="M8 4H4v4M16 4h4v4M4 16v4h4M16 20h4v-4"/><circle cx="12" cy="12" r="3"/>',
 plus:'<path d="M5 12h14M12 5v14"/>',minus:'<path d="M5 12h14"/>',
 close:'<path d="m6 6 12 12M6 18 18 6"/>',up:'<path d="m6 15 6-6 6 6"/>',
 check:'<path d="m4 12 5 5L20 6"/>',arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>'
}
const geoIcon=(k,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round">${atlasIcons[k]}</svg>`
const bounded=(x,a,b)=>Math.max(a,Math.min(x,b))

function createAtlas(geometry, models, openModel){
 const catalog=regionIndex(geometry,models)
 const {regions,families,available}=catalog
 const root=$('#atlas'), storeKey='policylab.regions.v1'
 let chosen=new Set()
 try{chosen=validSelection(JSON.parse(localStorage.getItem(storeKey)),catalog)}catch{}
 const camera={x:0,y:0,s:1,w:0,h:0}
 let focus='USA',showStates=null,animation=null,drawFrame=null,currentMenu='',dragged=false,searchIndex=-1
 const gestures=new Map(), activeLabels=new Map(), landNodes=new Map()
 const levelFor=r=>r.parent?'State':families.has(r.id)?'Zoom to states':'Country / territory'
 const labelFor=r=>r.model?'Model ready':families.has(r.id)?'Zoom to states':'Map only'
 const titleFor=r=>families.has(r.id)?'Zoom to '+r.name:r.name
 const land=r=>`<path d="${r.path}" fill-rule="evenodd" vector-effect="non-scaling-stroke"
 data-region="${r.id}" class="territory ${r.parent?'subregion':'country'}"
 role="button" aria-label="${esc(titleFor(r))}" ${families.has(r.id)?'':'aria-pressed="false"'}
 tabindex="${families.has(r.id)||r.model?'0':'-1'}"/>`
 const layers=geometry.world.map(land).join('')+`<g id="stateLayer">${geometry.states.map(land).join('')}</g>`
 const grid=[]
 for(let lon=-540;lon<=540;lon+=5)grid.push('M'+((lon+180)/.36)+' 0V1000')
 for(let lat=-85;lat<=85;lat+=5)grid.push('M-1000 '+(500-500*Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)+'H2000')
 $('#atlasLabel').innerHTML=`<h1 class="atlasTitle">Select regions</h1>
 <div class="geoSearch"><label for="regionSearch">${geoIcon('search')}</label><input id="regionSearch" autocomplete="off" type="search" aria-label="Search regions" placeholder="Search regions" role="combobox" aria-controls="geoMatches" aria-autocomplete="list" aria-expanded="false">
 <kbd>/</kbd><div id="geoMatches" class="mapMenu" role="listbox" hidden></div></div>
 <span class="atlasStatus"><i></i>${models.length===1?esc(models[0].name)+' ready':models.length+' models available'}</span>`
 root.innerHTML=`<div class="mapCanvas" id="mapCanvas">
 <svg id="regionMap" aria-label="Region map" role="group" tabindex="0" aria-describedby="geoInstruction">
 <defs>
 <linearGradient id="territoryShade" x2="0.35" y2="1"><stop stop-color="#487995"/><stop offset="1" stop-color="#355a78"/></linearGradient>
 <linearGradient id="activeShade" x2=".35" y2="1"><stop stop-color="#96f1ca"/><stop offset="1" stop-color="#51d6bd"/></linearGradient>
 <pattern id="topoLines" x="0" y="0" width="4.25" height="3.3" patternUnits="userSpaceOnUse" patternTransform="rotate(-27)">
 <rect width="4.25" height="3.3" fill="#74dfbf"/>
 <path d="M-1 .4 Q.25 -.2 1.4 .3T3.4 .7T5 .5 M-1 1.15Q.25 .55 1.4 1.05T3.4 1.45T5 1.25 M-1 1.9Q.25 1.3 1.4 1.8T3.4 2.2T5 2 M-1 2.65Q.25 2.05 1.4 2.55T3.4 2.95T5 2.75" stroke="#fff" stroke-opacity=".27" stroke-width=".046" fill="none"/></pattern>
 </defs><g id="worldPlane"><path class="meridians" d="${grid.join('')}" vector-effect="non-scaling-stroke"/>${layers}</g>
 <g id="geoNames" aria-hidden="true"></g>
 </svg>
 <span class="srOnly" id="geoInstruction">Click to add or remove regions. Drag to move. Use the search field to select a region with the keyboard.</span>
 <div class="mapLegend"><span><i class="modelDot"></i>Model ready</span><span><i class="selectionDot"></i>Selected</span><span><i></i>Map only</span></div>
 <div class="zoomStack">
 <button aria-label="Zoom in" data-zoom="1.55">${geoIcon('plus',20)}</button>
 <button aria-label="Zoom out" data-zoom="0.645">${geoIcon('minus',20)}</button>
 <button aria-label="Fit selection" id="fitSelection" data-view="selection">${geoIcon('target',20)}</button></div>
 <div id="geoTip" hidden></div><div class="mapAttribution"><span id="distanceBar"></span><a target="_blank" rel="noopener" href="https://www.naturalearthdata.com/">Natural Earth</a></div>
 </div>
 <div class="selectionDock" aria-label="Map controls">
 <div class="scaleWrap"><button id="scaleButton" data-menu="scales" aria-controls="scaleOptions" aria-expanded="false">${geoIcon('scale')} Scales ${geoIcon('up',14)}</button>
 <div class="mapMenu" id="scaleOptions" hidden></div></div>
 <div id="selectionBar"></div>
 <div id="selectionList" class="mapMenu" hidden></div>
 </div>
 <div class="srOnly" id="geoStatus" role="status" aria-live="polite"></div>`
 const canvas=$('#mapCanvas'), svg=$('#regionMap'), plane=$('#worldPlane'), names=$('#geoNames'), tip=$('#geoTip')
 const search=$('#regionSearch'), searchMenu=$('#geoMatches')
 for(const node of plane.querySelectorAll('[data-region]'))landNodes.set(node.dataset.region,node)
 const selectedItems=()=>[...chosen].map(k=>regions.get(k))
 const extent=key=>key==='selection'?combinedBounds(selectedItems()):geometry.views[key]||regions.get(key)?.bounds
 const isMap=()=>!root.hidden
 function frameFor(key){
  const box=extent(key)||geometry.views.USA
  const {w,h}=camera,small=w<670,whole=key==='world',national=key==='USA'
  const marginX=small?22:whole?26:64
  const marginY=whole?24:small?35:32
  const ratio=Math.min(Math.max(100,w-2*marginX)/Math.max(.5,box[2]-box[0]),Math.max(100,h-2*marginY)/Math.max(.5,box[3]-box[1]))
  return {x:(box[0]+box[2])/2,y:(box[1]+box[3])/2,s:Math.min(190,ratio*(national||whole?1:.8))}
 }
 function moveTo(cam){
  const {w,h}=camera
  const s=bounded(cam.s,frameFor('world').s,190)
  const padX=Math.min(500,w*.33/s),padY=Math.min(395,h*.32/s)
  Object.assign(camera,{s,x:bounded(cam.x,padX-8,1000-padX+8),y:bounded(cam.y,padY,1000-padY)})
  if(!drawFrame)drawFrame=requestAnimationFrame(paint)
 }
 function flyTo(key, instant=false){
  if(!extent(key))return
  const start={...camera},end=frameFor(key)
  focus=key
  cancelAnimationFrame(animation)
  tip.hidden=true
  if(instant||matchMedia('(prefers-reduced-motion: reduce)').matches){moveTo(end);return}
  const began=performance.now()
  function tick(time){
   const t=bounded((time-began)/360,0,1),k=1-(1-t)**3
   moveTo({x:start.x+(end.x-start.x)*k,y:start.y+(end.y-start.y)*k,s:start.s*Math.pow(end.s/start.s,k)})
   if(t<1)animation=requestAnimationFrame(tick)
  }
  animation=requestAnimationFrame(tick)
 }
 function resize(){
  if(!isMap())return
  camera.w=canvas.clientWidth;camera.h=canvas.clientHeight
  if(!camera.w||!camera.h)return
  if(focus)flyTo(focus,true);else moveTo(camera)
 }
 function zoomAt(ratio,x=camera.w/2,y=camera.h/2){
  focus=null;cancelAnimationFrame(animation)
  const s=bounded(camera.s*ratio,frameFor('world').s,190)
  moveTo({s,x:camera.x+(x-camera.w/2)*(1/camera.s-1/s),y:camera.y+(y-camera.h/2)*(1/camera.s-1/s)})
 }
 let priority=[]
 function rankLabels(){
  const score=r=>r.model?4:families.has(r.id)?3:chosen.has(r.id)?2:r.parent?1:0
  priority=[...regions.values()].sort((a,b)=>score(b)-score(a)||area(b)-area(a))
 }
 function area(r){const [x,y,X,Y]=r.bounds;return (X-x)*(Y-y)}
 function drawNames(stateMode){
  const {w,h,s}=camera,shown=new Set(),boxes=[]
  const offsets={'US-HI':[67,443],'US-LA':[244,411],'US-MI':[264,366],'US-CO':[206.8,382.1]}
  function label(r,x,y,title,mode){
   const selected=chosen.has(r.id),pin=mode==='marked'||mode==='tiny',isCountry=mode==='country'
   const width=pin?Math.max(32,title.length*7+10):title.length*(isCountry?9:7.8)+4
   const height=pin?42:16
   const pos=[x-width/2,y-height/2,x+width/2,y+height/2]
   if(x+width/2>w-2||x-width/2<2)return
   if(boxes.some(b=>pos[0]<b[2]+3&&pos[1]<b[3]+3&&pos[2]>b[0]-3&&pos[3]>b[1]-3))return
   boxes.push(pos)
   shown.add(r.id)
   const stamp=[title,mode,selected,!!r.model].join('/')
   let element=activeLabels.get(r.id)
   if(element?.dataset.stamp!==stamp){
    element?.remove()
    element=document.createElementNS('http://www.w3.org/2000/svg','g')
    element.setAttribute('class','geoLabel '+mode+(selected?' isPicked':'')+(r.model?' model':''))
    element.dataset.stamp=stamp
    if(pin){
     const path=selected?'M-5 0L-1 4L6-4':'M-4.5 0H4.5M0-4.5V4.5'
     const tiny=mode==='tiny'
     element.innerHTML=`<g transform="translate(0,${tiny?-5:-6}) scale(${tiny?.73:1})"><circle r="14" class="pinHalo"/><circle r="10" class="pinCore"/><path d="${path}"/></g><text y="${tiny?8:15}">${esc(title)}</text>`
    }else element.innerHTML=`<text>${esc(title)}</text>`
    activeLabels.set(r.id,element);names.append(element)
   }
   element.setAttribute('transform','translate('+x.toFixed(1)+' '+y.toFixed(1)+')')
  }
  for(const r of priority){
   const parent=families.has(r.id)
   if((r.parent&&!stateMode)||(parent&&stateMode))continue
   const [cx,cy]=offsets[r.id]||[r.x,r.y]
   const x=(cx-camera.x)*s+w/2,y=(cy-camera.y)*s+h/2
   if(x<8||x>w-8||y<8||y>h-8)continue
   const [x0,y0,x1,y1]=r.bounds,dx=(x1-x0)*s,dy=(y1-y0)*s
   const picked=chosen.has(r.id)
   if(parent){
    const count=families.get(r.id).filter(t=>chosen.has(t.id)).length
    label(r,x,y,(w<520?r.code:r.name)+(count?' · '+count:''),'marked')
   }else if(r.model||picked){
    const long=dx>r.name.length*7.5+8&&dy>40
    label(r,x,y,long?r.name:r.code,(dx<47||dy<33)?'tiny':'marked')
   }else if(r.parent){
    if(dx<18||dy<12)continue
    label(r,x,y,(s>frameFor('USA').s*1.35&&dx>r.name.length*8+23&&dy>30)?r.name:r.code,'state')
   }else if(dx>r.name.length*10+12&&dy>33)label(r,x,y,r.name,'country')
  }
  for(const [id,n] of activeLabels)if(!shown.has(id)){n.remove();activeLabels.delete(id)}
 }
 function paint(){
  drawFrame=null
  if(!isMap())return
  const {w,h,s,x,y}=camera
  plane.setAttribute('transform',`translate(${w/2-x*s} ${h/2-y*s}) scale(${s})`)
  const stateMode=s>=frameFor('USA').s*.62
  if(stateMode!==showStates){
   showStates=stateMode
   svg.classList.toggle('subdivisionView',stateMode)
   $('#stateLayer').setAttribute('aria-hidden',String(!stateMode))
   for(const [id] of families){
    const n=landNodes.get(id)
    n.setAttribute('aria-hidden',String(stateMode));n.setAttribute('tabindex',stateMode?'-1':'0')
   }
   tip.hidden=true
  }
  drawNames(stateMode)
  const kmPerPixel=40075.02/1000/s/Math.cosh(Math.PI*(1-y/500))
  const max=kmPerPixel*93,base=Math.pow(10,Math.floor(Math.log10(max))),length=[5,2,1].map(n=>n*base).find(n=>n<=max)||base
  const rule=$('#distanceBar')
  rule.style.width=(length/kmPerPixel)+'px'
  rule.textContent=fmt(length)+' km'
  tip.hidden=true
 }
 function paintSelection(){
  for(const [id,node] of landNodes){
   const r=regions.get(id),children=families.get(id)
   node.classList.toggle('hasModel',!!r.model)
   node.classList.toggle('containsModel',!!children?.some(t=>t.model))
   node.classList.toggle('isPicked',chosen.has(id))
   if(!children)node.setAttribute('aria-pressed',String(chosen.has(id)))
  }
  const {ready,waiting}=modelSelection(chosen,catalog),count=chosen.size
  const summary=count===1?'1 region':fmt(count)+' regions'
  const first=ready[0]
  const target=first?first.id:''
  const action=first?(ready.length>1?'Choose model':'Open '+first.name+(waiting.length?' only':'')):''
  const capacity=count?waiting.length?ready.length+' ready · '+waiting.length+' map only':ready.length===1?'Ready to simulate':ready.length+' models ready':''
  const chips=[...ready,...waiting].slice(0,4)
  $('#selectionBar').innerHTML=count?`<button class="viewChosen" data-menu="chosen" aria-expanded="${currentMenu==='chosen'}" aria-controls="selectionList">
   <span><b>${summary} selected</b><small>${capacity}</small></span>${geoIcon('up',14)}</button>
   <div class="geoChips">${chips.map(r=>`<button class="geoChip ${r.model?'ok':''}" title="${esc(r.name)} · ${r.model?'Ready to simulate':'Map only, excluded from the run'}" aria-label="Remove ${esc(r.name)}" data-remove="${r.id}">${esc(r.name)} ${geoIcon('close',13)}</button>`).join('')}
   ${count>chips.length?`<button data-menu="chosen" class="extraCount">+${count-chips.length}</button>`:''}</div>
   <button class="clearMap" data-clear>Clear</button>
   ${first?`<button class="launchArea" ${ready.length>1?'data-menu="chosen"':'data-open="'+target+'"'}>${esc(action)} ${geoIcon('arrow')}</button>`:`<button class="noData" data-menu="chosen">Map only ${geoIcon('up',14)}</button>`}`:
   `<span class="chooseHint">Click regions to add or remove them.<span> Drag the map to move.</span></span>
   <span class="mapReadyLabel">Scroll to zoom</span>`
  $('#fitSelection').disabled=!count
  const list=$('#selectionList')
  const scroll=list.querySelector('.geoRows')?.scrollTop||0
  list.innerHTML=`<div class="choiceHeader"><b>${summary} selected</b><button aria-label="Close selection" data-close-menu>${geoIcon('close')}</button></div>
   <p>${waiting.length?'Only regions marked ready can run a simulation. The others stay on your map.':'Choose an available region to open its model.'}</p>
   <div class="geoRows">${[...ready,...waiting].map(r=>`<div>
   <button class="regionRow" data-view="${r.id}" aria-label="Locate ${esc(r.name)}"><i class="${r.model?'available':''}"></i><span>${esc(r.name)}<small>${r.model?'Model ready · '+r.model.year:'Map only'}</small></span></button>
   ${r.model?`<button class="openOne" data-open="${r.id}">Open</button>`:''}
   <button data-remove="${r.id}" aria-label="Deselect ${esc(r.name)}">${geoIcon('close')}</button></div>`).join('')}</div>
   <div class="choiceFooter"><button data-view="selection">${geoIcon('target')} Fit to selection</button><button data-clear>Clear all</button></div>`
  if(list.querySelector('.geoRows'))list.querySelector('.geoRows').scrollTop=scroll
  $('#scaleOptions').innerHTML=`<div class="choiceHeader"><b>Map scale</b><button aria-label="Close scales" data-close-menu>${geoIcon('close')}</button></div>
   <button data-view="world">${geoIcon('globe')} World</button>
   ${[...families.keys()].map(id=>`<button data-view="${id}">${geoIcon('region')} ${esc(regions.get(id).name)}</button>`).join('')}
   <button data-view="selection" ${count?'':'disabled'}>${geoIcon('target')} Fit selected regions</button>
   <div class="readyPlaces">${models.filter(r=>regions.has(r.id)).map(r=>`<button data-view="${r.id}"><i></i>${esc(r.name)} <small>Ready</small></button>`).join('')}</div>`
  rankLabels()
  if(!count&&currentMenu==='chosen')menu('')
  if(isMap()&&camera.w)drawNames(showStates)
 }
 function updateSelection(message){
  if(focus==='selection')focus=null
  try{localStorage.setItem(storeKey,JSON.stringify([...chosen]))}catch{}
  paintSelection()
  $('#geoStatus').textContent=message+' · '+chosen.size+' selected'
 }
 function toggle(id){
  if(families.has(id)){flyTo(id);return}
  const r=regions.get(id)
  if(!r)return
  if(chosen.has(id))chosen.delete(id);else chosen.add(id)
  updateSelection(r.name+(chosen.has(id)?' added':' removed'))
 }
 function menu(key){
  currentMenu=key
  $('#scaleOptions').hidden=key!=='scales'
  $('#selectionList').hidden=key!=='chosen'
  searchMenu.hidden=key!=='search'
  search.setAttribute('aria-expanded',String(key==='search'))
  if(key!=='search')search.removeAttribute('aria-activedescendant')
  $('#scaleButton').setAttribute('aria-expanded',String(key==='scales'))
  $('.viewChosen')?.setAttribute('aria-expanded',String(key==='chosen'))
  tip.hidden=true
 }
 function renderSearch(){
  const entries=searchRegions(search.value,catalog).slice(0,10)
  searchIndex=entries.length?0:-1
  searchMenu.innerHTML=entries.map((r,i)=>`<button role="option" aria-selected="${i===0}" id="place${i}" tabindex="-1" data-search="${r.id}">
   ${geoIcon(families.has(r.id)?'region':chosen.has(r.id)?'check':'plus',17)}
   <span>${esc(r.name)}<small>${esc(r.parent?regions.get(r.parent).name+' · '+r.code:levelFor(r))}</small></span>
   <em>${chosen.has(r.id)?'Selected':labelFor(r)}</em></button>`).join('')||'<p>No matching regions</p>'
  if(entries.length)search.setAttribute('aria-activedescendant','place0');else search.removeAttribute('aria-activedescendant')
  menu('search')
 }
 function pickSearch(id){
  search.value='';search.blur();menu('')
  if(!families.has(id)&&!chosen.has(id))toggle(id)
  flyTo(id)
 }
 search.addEventListener('focus',renderSearch)
 search.addEventListener('click',renderSearch)
 search.addEventListener('input',renderSearch)
 searchMenu.addEventListener('click',e=>{
  const option=e.target.closest('[data-search]')
  if(option)pickSearch(option.dataset.search)
 })
 search.addEventListener('keydown',e=>{
  const options=[...searchMenu.querySelectorAll('button')]
  if(e.key==='Tab'){menu('');return}
  if(!options.length)return
  if(e.key==='Enter'){e.preventDefault();pickSearch(options[searchIndex].dataset.search)}
  if(['ArrowDown','ArrowUp'].includes(e.key)){
   e.preventDefault()
   searchIndex=(searchIndex+(e.key==='ArrowDown'?1:-1)+options.length)%options.length
   options.forEach((v,i)=>v.setAttribute('aria-selected',String(i===searchIndex)))
   search.setAttribute('aria-activedescendant',options[searchIndex].id)
   options[searchIndex].scrollIntoView({block:'nearest'})
  }
 })
 document.addEventListener('keydown',e=>{
  if(!isMap())return
  if(e.key==='Escape'){
   const prior=currentMenu;menu('');search.blur()
   if(prior==='scales')$('#scaleButton').focus()
   if(prior==='chosen')$('.viewChosen')?.focus()
  }
  if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&e.target!==search){e.preventDefault();search.focus()}
 })
 document.addEventListener('pointerdown',e=>{
  if(!isMap()||!currentMenu)return
  if(!e.target.closest('.mapMenu, .geoSearch, [data-menu]'))menu('')
 })
 root.addEventListener('click',e=>{
  const button=e.target.closest('button')
  if(!button||button.disabled)return
  const d=button.dataset
  if(d.menu){menu(currentMenu===d.menu?'':d.menu);return}
  if(d.remove){toggle(d.remove);return}
  menu('')
  if('clear' in d){chosen.clear();updateSelection('Selection cleared')}
  if(d.view)flyTo(d.view)
  if(d.zoom)zoomAt(Number(d.zoom))
  if(d.open&&chosen.has(d.open)&&available.has(d.open))openModel(d.open)
 })
 function localPoint(e){
  const b=canvas.getBoundingClientRect()
  return {x:e.clientX-b.left,y:e.clientY-b.top}
 }
 function hint(e){
  const id=e.target.closest('[data-region]')?.dataset.region
  const r=regions.get(id)
  if(e.pointerType==='touch'||!r||gestures.size||currentMenu){tip.hidden=true;return}
  const {x,y}=localPoint(e)
  tip.textContent=r.name+' · '+(chosen.has(id)?'Remove':labelFor(r))
  tip.hidden=false
  tip.style.left=bounded(x+15,6,camera.w-tip.offsetWidth-7)+'px'
  tip.style.top=(y<51?y+18:y-41)+'px'
 }
 svg.addEventListener('pointerleave',()=>{tip.hidden=true})
 svg.addEventListener('wheel',e=>{
  e.preventDefault();menu('')
  const pt=localPoint(e),delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?camera.h:1)
  zoomAt(Math.exp(-bounded(delta,-320,320)*.0024),pt.x,pt.y)
 },{passive:false})
 svg.addEventListener('pointerdown',e=>{
  if(e.button!==0)return
  cancelAnimationFrame(animation)
  const pt=localPoint(e)
  if(!gestures.size)dragged=false
  gestures.set(e.pointerId,{...pt,origin:pt,id:e.target.closest('[data-region]')?.dataset.region})
  if(gestures.size>1)dragged=true
  svg.setPointerCapture(e.pointerId)
  tip.hidden=true
 })
 svg.addEventListener('pointermove',e=>{
  const old=gestures.get(e.pointerId)
  if(!old){hint(e);return}
  const pt=localPoint(e)
  if(!dragged&&Math.hypot(pt.x-old.origin.x,pt.y-old.origin.y)<5)return
  dragged=true;focus=null;svg.classList.add('panning')
  const other=[...gestures.values()].find(p=>p!==old)
  const k=other?2:1
  if(other){
   const ratio=Math.hypot(pt.x-other.x,pt.y-other.y)/Math.max(1,Math.hypot(old.x-other.x,old.y-other.y))
   zoomAt(ratio,(old.x+other.x)/2,(old.y+other.y)/2)
  }
  moveTo({x:camera.x-(pt.x-old.x)/(camera.s*k),y:camera.y-(pt.y-old.y)/(camera.s*k),s:camera.s})
  Object.assign(old,pt)
 })
 function release(e){
  gestures.delete(e.pointerId)
  if(!gestures.size)svg.classList.remove('panning')
 }
 svg.addEventListener('pointerup',e=>{
  const tap=gestures.get(e.pointerId)
  release(e)
  if(!dragged&&tap?.id)toggle(tap.id)
 })
 svg.addEventListener('lostpointercapture',release)
 svg.addEventListener('pointercancel',release)
 // A keyboard or accessibility click has no corresponding pointer release.
 svg.addEventListener('click',e=>{
  if(e.detail===0){
   const id=e.target.closest('[data-region]')?.dataset.region
   if(id)toggle(id)
  }
 })
 svg.addEventListener('keydown',e=>{
  const id=e.target.closest('[data-region]')?.dataset.region
  if(id&&['Enter',' '].includes(e.key)){e.preventDefault();if(!e.repeat)toggle(id);return}
  if(['+','=','-'].includes(e.key)){e.preventDefault();zoomAt(e.key==='-'?.7:1.43);return}
  const dir={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowRight:[1,0],ArrowLeft:[-1,0]}[e.key]
  if(dir){
   e.preventDefault();focus=null;cancelAnimationFrame(animation)
   moveTo({x:camera.x+dir[0]*80/camera.s,y:camera.y+dir[1]*80/camera.s,s:camera.s})
  }
 })
 new ResizeObserver(resize).observe(canvas)
 paintSelection()
 if(chosen.size&&!selectedItems().every(r=>r.parent==='USA'&&!['AK','HI'].includes(r.code)))focus='selection'
 return {
  show(){
   menu('')
   resize()
   paintSelection()
  },
  hide(){
   cancelAnimationFrame(animation);menu('');gestures.clear()
  },
  pending(value){
   root.classList.toggle('isLoading',value)
   root.setAttribute('aria-busy',String(value))
   for(const node of root.querySelectorAll('[data-open]'))node.disabled=value
  }
 }
}
