let layer='us'
function showAtlas(next='us'){
 if(busy)return
 stop()
 if($('#modal').open)$('#modal').close()
 layer=next;scrollTo(0,0)
 $('#app').hidden=true;$('#nav').hidden=true;$('#backMap').hidden=true;$('#atlasLabel').hidden=false
 const us=layer==='us', shapes=us?atlasGeometry.states:atlasGeometry.world
 $('#atlas').hidden=false
 document.body.classList.add('mapView')
 const paths=shapes.map((o,i)=>{
  const active=o.code===(us?'CO':'USA')
  return `<path fill-rule="evenodd" class="land ${active?'activeLand':''}" d="${o.path}" onpointerenter="locate(${i})" onclick="chooseMap(${i})" ${active?'role="button" tabindex="0" onkeydown="if(event.key===\'Enter\')this.click()" aria-label="'+(us?'Open Colorado':'Open United States')+'"':''}><title>${esc(o.name)}</title></path>`
 }).join('')
 const labels=us?shapes.filter(o=>!['CT','DE','DC','RI','MA','MD','NJ','NH','VT','HI','CO'].includes(o.code)).map(s=>`<text class="stateName" x="${s.x}" y="${s.y}">${s.code}</text>`).join(''):''
 const pin=us?[365,283]:[229,171]
 $('#atlas').innerHTML=`<div class="atlasInner">
 <div class="mapHeading"><div><div class="eyebrow">Simulation atlas</div><h1>Choose a region</h1></div>
 <div class="switchMap"><button class="${us?'':'selected'}" onclick="showAtlas('world')">World</button><button class="${us?'selected':''}" onclick="showAtlas('us')">United States</button></div></div>
 <div class="mapGrid"><div class="mapSurface">
 <div class="mapHint" id="mapHint">${us?'United States · 50 states + DC':'World · select the United States'}</div>
 <svg viewBox="${us?'0 30 1000 570':'0 0 1000 562'}" role="group" aria-label="Region map">
 <defs><pattern id="grid" width="57" height="57" patternUnits="userSpaceOnUse"><path d="M57 0H0V57" fill="none" stroke="#92cfc5" opacity=".11"/></pattern></defs>
 <rect width="1000" height="620" fill="url(#grid)"/>
 ${paths}
 <g style="pointer-events:none">${labels}<g transform="translate(${pin[0]} ${pin[1]})"><circle r="19" fill="none" stroke="#122d3c" opacity=".38"/><circle r="10" stroke="white" stroke-width="3" fill="#133b40"/><text y="36" class="stateName core">${us?'CO':'USA'}</text></g></g>
 </svg>
 <div class="mapLegend"><span><i></i>${us?'Available':'Explore states'}</span><span><i></i>Unavailable</span><a target="_blank" rel="noopener" href="https://www.naturalearthdata.com/">Natural Earth ↗</a></div>
 </div>
 <section class="regionCard"><div class="mountains"><svg aria-hidden="true" viewBox="0 0 345 112" preserveAspectRatio="xMidYMax slice"><circle cx="241" cy="50" r="31" fill="#f3b877"/><path d="M0 82L58 29L124 77L177 14L219 52L254 67L296 33L345 66V114H0" fill="#719b99"/><path d="M126 75L177 14L220 53L189 42L179 49L166 36Z M34 51L58 29L90 52L64 43L57 49L52 42Z" fill="#f4f4e3"/><path d="M0 55L65 86L120 55L160 82L214 58L275 84L345 51V114H0" fill="#396869"/><path d="M0 74L72 92L166 81L232 100L295 75L345 82V114H0" fill="#204853"/></svg></div>
 <div class="regionBody"><div class="spread"><div class="eyebrow">United States</div><span class="readyDot">Ready</span></div>
 <h2>Colorado</h2><p>Start with the current economy. See who earns, who owns assets and who makes decisions. Then test a law on the same residents.</p>
 <div class="regionRows"><div>Legal edition<b>2026</b></div><div>Statutory titles<b>46 + Constitution</b></div><div>Survey data<b>ACS 2024</b></div></div>
 <button class="primary" onclick="${us?'enterColorado()':"showAtlas('us')"}">${us?'Open Colorado':'Explore United States'} <span>→</span></button></div></section></div>
 <div class="mapFoot"><span>One region enabled · Select a highlighted area to explore</span><span>Local data &nbsp; / &nbsp; Synthetic residents</span></div></div>`
}
function locate(index){
 const state=layer==='us',item=(state?atlasGeometry.states:atlasGeometry.world)[index]
 $('#mapHint').textContent=item.name+' · '+(item.code===(state?'CO':'USA')?(state?'Open simulation':'Explore states'):'Unavailable')
}
function chooseMap(i){
 locate(i)
 if(layer==='us'&&atlasGeometry.states[i].code==='CO')enterColorado()
 else if(layer==='world'&&atlasGeometry.world[i].code==='USA')showAtlas('us')
 else toast('Only Colorado is available in this edition.')
}
function renderNavigation(){
 const nav=[5,6,9,1,7,3,4,...(fixed?[]:[10])]
 const labels={5:'Overview',6:'Groups',9:'Ownership',1:'Trends',7:'Power',3:'Laws',4:'Journal',10:'Ask'}
 const active={0:6,2:7,11:6,12:1}[page]??page
 $('#nav').innerHTML=nav.map(i=>`<button class="${active===i?'current':''}" onclick="go(${i})">${labels[i]}</button>`).join('')
}
async function enterColorado(){
 document.body.classList.remove('mapView')
 $('#app').hidden=false;$('#nav').hidden=false;$('#backMap').hidden=false;$('#atlasLabel').hidden=true;$('#atlas').hidden=true
 try{
 if(!data){
 data=initialData||await request('start?region=US-CO')
 run=data.result;menu=data.menu||null;scopeData=data.window
 baselineView=!hasLaw()
 config={...run.config};draft={...run.policy};preset=packageName(draft)
 if(!fixed)config.start=4
 }else if(!fixed){
 intervalType='total';trendKey='payroll';trendStyle='monthly';accountTab='income'
 visitBase();return
 }
 go(5)
 }catch(e){$('#stage').innerHTML=`<div class="card"><h2>Unable to start the engine</h2><p>${esc(e.message)}</p><button onclick="showAtlas()">Return to map</button></div>`}
}
function estimated(onlyBase=false){
 return Math.max(.3,(data.rate||4)*(.12+.88*config.households/10000)*(onlyBase?12/21:((25-config.start)/21)*(1+draft.entry/500)))
}

function startProgress(onlyBase=false){
 const box=$('#progressDialog'),start=performance.now(),forecast=estimated(onlyBase)
 box.innerHTML=`<div class="eyebrow">US / Colorado · Live run</div><h2 id="phase">Generating residents</h2>
 <div class="queueTrack"><div id="fill"></div></div><div class="spread"><small id="phaseSteps">${onlyBase?'Preparing the baseline':'Preparing paired scenarios'}</small><b id="etaLive"></b></div>
 <div id="matches" class="liveTotals"></div><small>${onlyBase?'Current rules · One population':'Matched event draws · Baseline and proposed law'}</small>`
 box.showModal()
 let done=false,waiting=false
 const pull=async()=>{
 if(waiting||done)return
 waiting=true
 try{
 const p=await request('progress?region=US-CO')
 if(done)return
 const elapsed=(performance.now()-start)/1000,ratio=p.steps?p.step/(p.steps+1):0
 const estimate=ratio>.12?(.3*forecast+.7*elapsed/ratio):forecast
 $('#etaLive').textContent=fmt(elapsed)+' s elapsed · ~'+fmt(Math.max(.1,estimate-elapsed))+' s left'
 if(!p.steps)return
 $('#fill').style.width=100*ratio+'%'
 $('#phase').textContent=p.phase+(p.month?' · '+months[p.month-1]:'')
 $('#phaseSteps').textContent=p.step+' / '+p.steps+' month steps'
 if(p.step)$('#matches').innerHTML=[['Workers placed',p.jobs],['New leases',p.contracts],['Baskets sold',p.purchases]].map(([k,v])=>`<div><b>${fmt(v)}</b><small>${k}</small></div>`).join('')
 }catch{}finally{waiting=false}
 }
 const timer=setInterval(pull,220);pull()
 return ()=>{done=true;clearInterval(timer);box.close()}
}
if(fixed)enterColorado();else showAtlas()
