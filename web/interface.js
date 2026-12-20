// Static line drawings. Icons are hidden from speech when the parent carries the label.
const symbols={
  23:'M3 19h18v3H3z M6 16H3v-4h5 M16 12h5v4h-3 M5 7l7-5 7 5-7 9z M10 8l2 2 3-4',
  22:'M3 21V10l6 4v-4l6 4V4h4l2 17H3z M7 17h1m3 0h1m3 0h1',
  21:'M3 4v5m0-2.5h15M18 4v5m-8-5v5M6 15v5m0-2.5h15M21 15v5m-6-5v5',
  19:'M3 19V5M3 19h18M6 14l5-6 4 3 6-7M17 4h4v4',
  17:'M12 3v18 M3 6h18 M5 6l-4 9h8L5 6 M19 6l-4 9h8l-4-9 M8 21h8',
  18:'M4 10a8 8 0 1 1 1 7 M4 4v6h6 M12 7v5l4 2',
  5:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  15:'M5 3h10l4 4v14H5z M14 3v5h5 M9 17v-3m3 3v-6m3 6v-4',
  6:'M15 20v-1a5 5 0 0 0-5-5H8a5 5 0 0 0-5 5v1 M9 4a3.5 3.5 0 1 0 .01 7A3.5 3.5 0 0 0 9 4 M16 4.5a3.4 3.4 0 0 1 0 6.5 M18 14a5 5 0 0 1 3 5v1',
  1:'M3 4v16h18 M6 15l4-5 4 2 6-7m-5 0h5v5',
  9:'M10 3a9 9 0 1 0 11 11H10z M14 2v8h8a9.5 9.5 0 0 0-8-8z',
  8:'M11 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-6 M10 15l-2 .5.6-3L18 3a2.1 2.1 0 0 1 3 3l-9.5 9.3z M16 5l3 3',
  7:'M12 3 2 8h20z M3 21h18M5 18h14M6 11v4.5M10 11v4.5M14 11v4.5M18 11v4.5',
  20:'M9 12a4 4 0 1 0 0-8 4 4 0 1 0 0 8 M2 21v-1a6 6 0 0 1 6-5h2a6 6 0 0 1 6 5v1 M16 9l2 2 4-5',
  3:'M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1v14',
  4:'M5 3h14v18H5z M3 7h4M3 12h4M3 17h4M10 8h5M10 12h5',
  10:'M8 18H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-6l-5 4z M8 9h8 M8 13h5',
  14:'M12 2l9 5-9 5-9-5z M3 12l9 5 9-5 M3 17l9 5 9-5',
  map:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15M15 6v15',
  slider:'M3 6h8m4 0h6M3 18h8m4 0h6M3 12h3m4 0h11 M15 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M10 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M15 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  help:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M9.5 9a2.5 2.5 0 1 1 4 2l-1.5 1.5V14 M12 17h.01',
  play:'M7 4.6a.8.8 0 0 1 1.25-.65L20 11.4a.7.7 0 0 1 0 1.2L8.25 20A.8.8 0 0 1 7 19.35Z',
  wallet:'M20 9V7H5a2 2 0 0 1 0-4h13v4 M3 5v13a2 2 0 0 0 2 2h15v-4 M21 11v5h-5a2.5 2.5 0 1 1 0-5z M16.5 13.5h.2',
  work:'M5 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2 M9 7V4h6v3 M3 11l9 3 9-3M12 13v2',
  bank:'M12 3 2 8h20z M3 21h18M5 18h14 M6 11v4.5M12 11v4.5M18 11v4.5',
  plus:'M12 4v16M4 12h16', menu:'M3 6h18M3 12h18M3 18h18',
  rise:'M4 17l6-6 4 4 7-9 M14 6h7v7',fall:'M4 7l6 6 4-4 7 9 M14 18h7v-7',
  clock:'M21 12a9 9 0 1 0-18 0 9 9 0 1 0 18 0 M12 6v6l4 2',
  arrow:'M4 12h16 M14 6l6 6-6 6',chevron:'M9 6l6 6-6 6',down:'M6 9l6 6 6-6',
  export:'M12 3v12M7 10l5 5 5-5M4 16v4h16v-4',
  print:'M6 8V3h12v5 M6 17H3V8h18v9h-3 M6 14h12v7H6z M17 11h.5',
  check:'M5 12l4 4 10-10', info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 11v5 M12 7.5h.01',
  home:'M2 11l10-8 10 8M5 10v11h14V10M10 21v-7h4v7',
  shop:'M4 3h16l2 6a3 3 0 0 1-5 2 3 3 0 0 1-5 0 3 3 0 0 1-5 0 3 3 0 0 1-5-2z M4 13v8h16v-8M9 21v-5h6v5',
  search:'M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0 M16 16l5 5',
  dot:'M19 12a7 7 0 1 0-14 0 7 7 0 1 0 14 0',
  scale:'M12 3v17M7 21h10M3 7l18-2M6 7l-4 8q4 4 8 0L6 7m12-1-4 8q4 4 8 0z'
}
function icon(name,size=18){
 return `<svg class="uiIcon" width="${size}" height="${size}" viewBox="0 0 24 24" fill="${name==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${symbols[name]||symbols.dot}"/></svg>`
}
const coloradoFlag='<svg viewBox="0 0 36 24" width="25" height="17" aria-hidden="true" class="stateFlag"><path fill="#28499a" d="M0 0h36v24H0z"/><path fill="#fff" d="M0 8h36v8H0z"/><path fill="#cb3446" d="M22 8a9 9 0 1 0 0 8h-8V8z"/><circle cx="14" cy="12" r="4.3" fill="#ffc44b"/></svg>'
const menuPages={5:'Overview',22:'Economy',23:'Society & law',20:'Agents',21:'Scale & precision',17:'Who benefits?',18:'History check',19:'Long run',1:'Trends',15:'Reports',6:'Groups',9:'Ownership',8:'Change law',7:'Power',3:'Laws',4:'Journal',10:'Ask',14:'Models'}
const currentSection=()=>({0:6,2:7,11:6,12:5,13:14,16:6}[page]??page)
function menuLinks(compact=false){
 const categories=[['Analysis',[5,22,...(!fixed||data?.society?[23]:[]),17,20,21,15,6,1,9,19]],['Policy',[...(fixed?[]:[8]),7,3,4]],['Tools',[...(fixed?[]:[10]),14,18]]]
 const close=compact?"$('#modal').close();":''
 return categories.map(([group,items])=>`<div class="navSet"><div class="navGroup">${group}</div>${items.map(i=>`<button class="sectionLink" ${i===currentSection()?'aria-current="page"':''} onclick="${close}${i===7?"powerSwitch('map')":'go('+i+')'}">${icon(i,19)}<span>${menuPages[i]}</span></button>`).join('')}</div>`).join('')
}
function sectionMenu(){
 modal('Workspace',`<div class="smallMenu">${menuLinks(true)}
 <div class="navSet"><div class="navGroup">Region</div><button class="sectionLink" onclick="showAtlas()">${icon('map')} Map</button>
 <button class="sectionLink" onclick="showRules()">${icon(3)} Baseline rules</button>
 <button class="sectionLink" onclick="methods()">${icon('info')} Sources</button>
 <button class="sectionLink" onclick="guideBook()">${icon('help')} Help</button>
 ${fixed?'':`<button class="sectionLink" onclick="$('#modal').close();go(13)">${icon('slider')} Settings</button>`}</div></div>`)
}
function runDetails(){
 const a=run.config
 const counts=[['Residents',scopeData.all.n],['Households',a.households],['Workers in the model',run.labor_pool],['Initial companies',run.firms_start],['Rental owners',run.landlords]]
 modal('Colorado · model year 2026',`<div class="flowInfo"><p>One simulated year with the same population in every month. The date control sets the reporting period.</p>
 ${table(['Population','Count'],counts.map(([t,v])=>`<tr><td>${t}</td><td>${fmt(v)}</td></tr>`).join(''))}
 <div class="wrap">${detailBtn('sample','How the population is built')}<button class="link" onclick="yearHelp()">Why 2026?</button></div>
 <h3>Simulation</h3><p>Seed ${a.seed} · ${hasLaw()?'Change from '+months[a.start-1]+' 1':'Current rules all year'}. ${fixed?'Saved simulation.':'Estimated baseline run · '+fmt(estimated(true))+' s.'}</p>
 <div class="wrap"><button onclick="showRules()">See baseline rules</button>${hasLaw()?'<button onclick="terms()">Simulated changes</button>':''}<button onclick="methods()">Data & assumptions</button></div></div>`)
}
function renderNavigation(){
 $('#app').classList.add('roomy')
 $('#rail').innerHTML=`<div class="navMain">${menuLinks()}</div><div class="navAux">
 <button class="sectionLink" aria-label="Sources" onclick="methods()">${icon('info',18)}<span>Sources</span></button>
 <button class="sectionLink" aria-label="Help" onclick="guideBook()">${icon('help',18)}<span>Help</span></button></div>`
}
function rail(){
 if(page===23)return socNav()
 const n=draftCount(),pending=pendingText||n>0
 const action=pendingText?'Check proposal':n?page===8?'Start test':'Review & test':'Start test'
 $('#nav').innerHTML=`<button class="menuToggle" aria-label="Open navigation" onclick="sectionMenu()">${icon('menu',21)}</button>
 <button class="regionTrail" title="Population, assumptions & sources" onclick="runDetails()">${coloradoFlag} Colorado <span>2026</span>${icon('down',14)}</button>
 <div class="runTools">
 ${hasLaw()&&!comparing()?`<button class="resumeLink" onclick="visitImpact()">${icon(1,16)} Compare</button>`:''}
 <button class="toolBtn rulesBtn" aria-label="See baseline rules" title="See baseline rules" onclick="showRules()">${icon(3,17)}<span>Baseline rules</span></button>
 ${fixed?badge('Saved run',true):`<button class="toolBtn" aria-label="Settings" title="Settings" onclick="go(13)">${icon('slider',18)}<span>Settings</span></button>
 ${page!==8?`<button class="runAction primary" title="${pending?'Open your proposal':'Simulate current rules · ~'+fmt(estimated(true))+' s'}" onclick="startTest()" ${busy?'disabled':''}>${icon(pending?'8':'play',16)}${action}</button>`:`<button class="runAction voteAction" onclick="reviewVote()">${icon('scale',17)}Test passage</button>`}`}</div>`
}

// The banner is decorative. Its landscape never encodes data on elevation or price.
function alpineScene(){
 const ridge=(d,c)=>`<path d="${d}V180H0Z" fill="${c}"/>`
 function pines(n,x0,x1,ground,h,color){
 let d=''
 for(let i=0;i<n;i++){
 const t=(i+0.4*Math.sin(i*7.7))/n,x=x0+(x1-x0)*t,y=ground(t),s=h*(.38+.58*(1+Math.sin(i*16.36))/2)
 d+=`M${x.toFixed(1)} ${y.toFixed(1)}l${-.2*s} 0 ${s*.137} ${-s*.4}h${-.081*s}l${.105*s} ${-s*.294}h${-.054*s}l${s*.093} ${-s*.306}l${s*.088} ${s*.306}h${-.056*s}l${s*.12} ${s*.294}h${-.087*s}l${s*.145} ${s*.4}Z`
 }
 return `<path fill="${color}" d="${d.replace(/-?\d+\.\d+/g,x=>Number(x).toFixed(1))}"/>`
 }
 return `<svg aria-hidden="true" focusable="false" class="ridge" viewBox="0 0 760 180" preserveAspectRatio="xMaxYMax meet">
 <defs>
 <linearGradient id="sky8" x2="0" y2="1"><stop stop-color="#b6def2"/><stop offset=".47" stop-color="#ffebce"/><stop offset=".92" stop-color="#ffce93"/></linearGradient>
 <linearGradient id="mist8"><stop stop-color="#edf6fb"/><stop offset=".21" stop-color="#edf6fb" stop-opacity=".85"/><stop offset=".56" stop-color="#edf6fb" stop-opacity="0"/></linearGradient>
 <linearGradient id="rock8" x2="0.3" y2="1"><stop stop-color="#5484a5"/><stop offset="1" stop-color="#174567"/></linearGradient>
 </defs>
 <path fill="url(#sky8)" d="M0 0h760v180H0z"/>
 <circle cx="378" cy="67" r="44" fill="#ffefc0" opacity=".39"/><circle cx="378" cy="67" r="31" fill="#fff4cc"/><circle cx="378" cy="67" r="26" fill="#ffd47f"/>
 <path d="M200 45q30-8 39-2q18-10 42 0l38 3z M609 38l54-5q13-9 29-3 15-3 35 6l32 2z M288 64l66-5 36 5Z" fill="#fff8e9" opacity=".81"/>
 ${ridge('M0 100 150 81 173 87 235 62 276 78 312 69 340 83 389 71 421 84 515 57 560 73 647 65 689 75 745 45 760 42','#c2cfce')}
 ${ridge('M0 132 124 102 201 78 224 80 265 52 284 66 302 74 310 72 350 97 381 88 421 95 473 79 581 60 612 75 643 62 658 70 695 51 726 71 760 59','#8fb0c1')}
 <path fill="#f3f5e9" d="M226 79 265 52 284 66 304 76 279 69 273 71 264 60 251 73 254 65z M661 70l34-19 31 20-30-13 3 6-10-4z"/>
 ${ridge('M0 132 198 108 245 86 320 107 365 103 405 78 429 70 454 48 467 51 506 22 520 34 534 43 541 41 557 58 564 55 583 74 597 67 614 76 643 56 657 63 684 83 740 85 760 81','url(#rock8)')}
 <path fill="#77a6bd" d="M364 104 405 78 429 70 454 48 445 70 430 84 433 73 393 106z M417 103 467 51 506 22 494 48 477 68 482 65 453 99 445 91Z M520 84 541 41 539 61 529 90Z M605 85 643 56 639 70 625 79Z"/>
 <path fill="#f7fcfa" d="M404 79 429 70 454 48 467 51 506 22 520 34 534 43 541 41 557 58 564 55 583 74 558 62 544 60 542 51 534 56 515 41 527 59 513 52 503 34 499 49 486 55 491 44 473 61 479 47 464 63 456 57 443 69 448 58 427 78 427 73Z M615 76 643 56 657 63 669 73 643 62 646 68 639 65Z"/>
 <path fill="#cfe5ea" d="M506 22 520 34 534 43 520 39 516 36 518 41Z M504 36 518 52 511 50 518 62 506 49Z M541 41 557 58 548 53Z M473 56 454 82 474 64Z"/>
 ${ridge('M0 120 117 85 172 110 236 91 272 103 290 98 352 115 423 94 467 88 488 79 508 82 553 95 572 89 611 92 643 81 658 87 713 60 760 73','#477e97')}
 ${ridge('M0 117 124 115 181 98 229 111 290 106 321 118 393 127 462 107 495 103 535 108 609 90 662 107 733 98 760 99','#357687')}
 ${ridge('M0 153 148 105 232 113 298 132 356 139 454 126 538 128 621 108 695 108 760 78','#27627a')}
 <path d="M0 139H760v41H0z" fill="#8fcaca"/>
 <path d="M282 140h197l-77 3 81 2-55 2 96 4-163-4 38-3Z M243 150h105l-44 2 67 2-86 1z M428 160h120l-83 2z" fill="#ffebc1" opacity=".94"/>
 ${ridge('M0 125 178 113 219 123 280 130 315 138 355 142 300 145 355 152 392 155 424 172 480 180','#347581')}
 ${pines(49,182,331,t=>123+t*19,17,'#347581')}
 ${ridge('M0 182 501 164 562 151 521 146 463 142 548 133 621 113 686 103 760 71','#174860')}
 ${pines(94,500,769,t=>141-62*Math.pow(t,1.36),22,'#174860')}
 ${ridge('M0 180 466 179 535 167 640 139 707 123 760 113','#102f48')}
 ${pines(66,549,774,t=>168-t*55,30,'#102f48')}
 ${pines(9,664,784,t=>152-t*26,78,'#102f48')}
 <path d="M322 38q5-2 9 2 3-6 10-6 M350 28q4-1 7 2 3-4 7-4 M309 50q4-1 7 2 2-3 5-3" stroke="#396783" stroke-width="1.5" stroke-linecap="round" fill="none"/>
 <path fill="url(#mist8)" d="M0 0h760v180H0z"/>
 </svg>`
}

const alpineArt=alpineScene()
function landscapeHeading(){
 const compare=comparing()
 return `<section class="regionHero">${alpineArt}<div class="regionIntro">
 <div class="eyebrow"><span class="heroDot"></span>${compare?'Policy comparison':'Current rules'} <span class="midDot">·</span> 2026</div>
 <h1 aria-label="${compare?'Who gains from the decision?':'Colorado under current rules'}">${compare?'Policy impact':'Colorado'}</h1>
 <button class="heroCount" aria-label="See population and simulation details" onclick="runDetails()" title="See how the simulation is built">
 <span>${icon(6,16)}${fmt(scopeData.all.n)} residents</span>
 <span>${icon('home',15)}${fmt(run.config.households)} homes</span>
 <span>${icon('work',15)}${fmt(run.firms_start)} firms</span>${icon('info',15)}</button></div>
 ${comparisonModes()}</section>`
}
function comparisonModes(){
 return hasLaw()?`<div class="tabs comparisonModes"><button class="${comparing()?'':'current'}" onclick="baselineView=true;draw()">Baseline</button><button class="${comparing()?'current':''}" onclick="baselineView=false;draw()">Compare</button></div>`:''
}
function changesSummary(){
 if(!comparing())return ''
 return `<div class="changeNote"><b>From ${months[run.config.start-1]} 2026</b>${Object.entries(changes(run.policy)).map(([k,v])=>`<span>${data.rules[k].label} ${valueLabel(k,data.base[k])} → <b>${valueLabel(k,v)}</b></span>`).join('')}${codeBox(run.program)}</div>`
}
function outcomeWheel(){
 const s=scopeData.all.stats.margin,n=s.n,compare=comparing()
 const a=compare?(materialOnly?s.largeWin:s.won):s.aboveA,b=compare?(materialOnly?s.largeLoss:s.lost):s.belowA
 const list=[[compare?'Gained':'Above costs',a,'#0c9d87'],[compare?'Lost':'Below costs',b,'#e57955'],[compare?(materialOnly?'Within $100':'Unchanged'):'Break even',n-a-b,'#cbd7e3']]
 const offsets=[0,a,a+b]
 return `<section class="card outcomePanel"><div class="spread"><h2>${compare?'Resident impact':'Resident budgets'}</h2><button class="bareIcon" aria-label="How budgets work" title="How budgets work" onclick="explain('budget')">${icon('info',17)}</button></div>
 <div class="wheelBody"><div class="wheel">
 <svg viewBox="0 0 120 120" aria-hidden="true">${list.map(([,v,c],i)=>v?`<circle pathLength="100" cx="60" cy="60" r="52" stroke="${c}" stroke-width="13" fill="none" transform="rotate(-90 60 60)" stroke-dasharray="${100*v/n} ${100-100*v/n}" stroke-dashoffset="${-100*offsets[i]/n}"/>`:'').join('')}</svg>
 <div><strong>${pct(a*100/n)}</strong><small>${compare?'gained':'above costs'}</small></div></div>
 <div class="wheelKey">${list.map(([label,v,c])=>`<div><i style="background:${c}"></i>${label}<b>${fmt(v)}</b></div>`).join('')}</div></div>
 <div class="wheelBottom"><small>${fmt(n)} residents</small><button class="link" aria-label="View resident groups" onclick="go(6)">Groups ${icon('arrow',15)}</button></div></section>`
}
function statBox(symbol,name,amount,note,handler,shade){
 return `<button class="statBox" style="--tone:${shade}" onclick="${handler}"><span class="statName"><i>${icon(symbol,17)}</i>${name}</span><strong>${amount}</strong><small>${note}</small></button>`
}
function overviewStats(){
 const s=scopeData.all.stats.margin,f=scopeData.all.stats.wages,n=s.n,d=unitDiv(),compare=comparing()
 const up=materialOnly?s.largeWin:s.won,down=materialOnly?s.largeLoss:s.lost
 const fiscal="modal('State balance',fiscalExplanation())",budget="explain('budget')"
 const period=intervalType==='monthly'?'monthly average':'period total'
 const cells=compare?[
 ['rise','Residents better off',fmt(up),pct(up*100/n)+' of residents','go(6)','#008674'],
 ['fall','Residents worse off',fmt(down),pct(down*100/n)+' of residents','go(6)','#c95a38'],
 ['wallet','Per resident',delta((s.meanB-s.meanA)/d,true),'Mean change · '+period,budget,'#4566c4'],
 ['bank','State balance',changeCash((flow('treasury',1)-flow('treasury',0))/d),'Change in net receipts',fiscal,'#7958be']
 ]:[
 ['wallet','Money left per person',money(s.meanA/d),'Mean · '+period,budget,'#008674'],
 [6,'Employment',pct(scopeData.all.jobsA),'Share of worker-months',"trendKey='jobs';go(1)",'#466ad1'],
 ['work','Pay per worker',f?money(f.meanA/d):'—','Includes months without work',"trendKey='payroll';go(1)",'#ac640b'],
 ['bank','State balance',compactCash(flow('treasury',0)/d),'Tax receipts less payments',fiscal,'#7355bc']]
 return `<div class="quickStats">${cells.map(c=>statBox(...c)).join('')}</div>`
}
function chartReading(el,visible){
 const parent=el.closest('.trendFrame'),box=parent.querySelector('.chartFloat')
 box.hidden=!visible
 if(!visible)return
 box.textContent=el.getAttribute('aria-label')
 const mid=el.getBoundingClientRect(),frame=parent.getBoundingClientRect()
 const x=mid.left+mid.width/2-frame.left
 box.style.left=Math.max(0,Math.min(frame.width-box.offsetWidth,x-box.offsetWidth/2))+'px'
}
