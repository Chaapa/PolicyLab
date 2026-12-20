let mapController=null,openingRegion=false
function showAtlas(){
 if(busy||openingRegion)return
 stop()
 if($('#modal').open)$('#modal').close()
 scrollTo(0,0)
 document.body.classList.add('mapView')
 $('#app').hidden=true;$('#nav').hidden=true;$('#backMap').hidden=true
 $('#atlasLabel').hidden=false;$('#atlas').hidden=false
 if(!mapController)mapController=createAtlas(atlasGeometry,modelRegions,enterRegion)
 mapController.show()
}
function renderNavigation(){
 const nav=[5,15,6,...(fixed?[]:[8]),7,3,4,...(fixed?[]:[10]),14]
 const labels={5:'Overview',15:'Reports',6:'Groups',9:'Ownership',1:'Trends',7:'Power',3:'Laws',4:'Journal',10:'Ask',8:'Change law',14:'Models'}
 const active={0:6,2:7,11:6,1:5,9:5,12:5,13:14,16:6}[page]??page
 $('#nav').innerHTML=nav.map(i=>`<button class="${active===i?'current':''}" onclick="${i===7?"powerSwitch('map')":'go('+i+')'}">${labels[i]}</button>`).join('')
}
async function enterRegion(region){
 if(openingRegion||busy)return
 openingRegion=true
 mapController?.pending(true)
 try{
 const newModel=!data||data.region!==region
 if(newModel){
 const next=initialData||await request('start?region='+encodeURIComponent(region))
 if(next.region!==region)throw Error('The requested region has no simulation model.')
 data=next;run=data.result;menu=data.menu||null;scopeData=data.window
 baselineView=!hasLaw()
 config={...run.config};draft={...run.policy};customCode=run.program||'';preset=packageName(draft)
 if(!fixed)config.start=4
 }else if(!fixed){
 intervalType='total';trendKey='payroll';trendStyle='monthly';accountTab='income'
 baselineView=true;groupOrder='mean'
 if(scopeData.lo!==1||scopeData.hi!==12)scopeData=await request('window?run='+data.serial+'&from=1&to=12')
 }
 go(5)
 mapController?.hide()
 $('#app').hidden=false;$('#nav').hidden=false;$('#backMap').hidden=false
 $('#atlasLabel').hidden=true;$('#atlas').hidden=true
 document.body.classList.remove('mapView')
 }catch(e){
 if(!fixed)toast(e.message)
 else{
 document.body.classList.remove('mapView')
 $('#app').hidden=false;$('#atlas').hidden=true
 $('#stage').innerHTML=`<div class="card"><h2>Unable to start the engine</h2><p>${esc(e.message)}</p><button onclick="showAtlas()">Return to map</button></div>`
 }
 }finally{openingRegion=false;mapController?.pending(false)}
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
if(fixed)enterRegion(initialData.region);else showAtlas()
