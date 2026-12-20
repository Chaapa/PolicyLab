let conversation=[],reading=false
const askSamples=['Кто выиграл по возрасту?','Кто получил больше денег — работники или компании?','How much did the state collect?']
const billSamples=['Минимальная зарплата 20 долларов, пособие на ребёнка 200 долларов','Пенсионерам $250, налог на прибыль 5,5%','Rent growth 2%, deposit 1 month']
function assistantView(){
 $('#stage').innerHTML=head('Ask about a run or write a bill','Use English or Russian. Questions refer to the last completed run. Proposals are reviewed before simulation.')+`
 <div class="card"><div class="spread"><h2>Policy desk</h2>${badge('Local · '+packageName(run.policy))}</div>
 <div id="conversation"></div>
 <form onsubmit="event.preventDefault();submitDesk()" class="deskForm">
 <textarea rows="3" maxlength="2000" id="deskInput" aria-label="Question or bill" placeholder="Например, выплачивать каждому жителю $100 в месяц и установить налог на прибыль 6%" required></textarea>
 <div class="spread"><select aria-label="Request type" id="deskMode"><option value="auto">Detect intent</option><option value="question">Ask about results</option><option value="bill">Write a bill</option></select>
 ${data.local_model?'<label><input id="useModel" type="checkbox"> Use local Ollama for drafts</label>':''}
 <button id="askNow" class="primary" ${reading?'disabled':''}>Review →</button></div></form>
 <p class="small">The built-in reader handles supported policy terms and questions about measured outcomes. Enter absolute values, one change per clause. No external service is needed.</p>
 </div>
 <section class="card"><h3>Questions about this economy</h3><div class="deskChips">${askSamples.map((s,i)=>`<button onclick="sampleDesk(false,${i})">${s}</button>`).join('')}</div>
 <h3>Try a new law</h3><div class="deskChips">${billSamples.map((s,i)=>`<button onclick="sampleDesk(true,${i})">${s}</button>`).join('')}</div>
 <details><summary>All supported changes and units</summary>${table(['Instrument','Current baseline','Scope'],Object.entries(data.rules).map(([k,v])=>`<tr><td>${v.label}</td><td>${valueLabel(k,data.base[k])}</td><td>${v.scope}</td></tr>`).join(''))}</details></section>`
 showConversation()
}
function sampleDesk(bill,i){
 $('#deskMode').value=bill?'bill':'question'
 $('#deskInput').value=(bill?billSamples:askSamples)[i]
 $('#deskInput').focus()
}
function answerQuestion(q){
 const ru=/[а-яё]/i.test(q),t=(en,r)=>ru?r:en
 const a=run.baseline_totals,b=run.policy_totals,s=run.society
 const gap=k=>money(b[k]-a[k],2)
 const plus=v=>(v>0?'+':'')+money(v,2)
 const dim=Object.entries({age:/возраст|молод|пенсион|age|senior/,race:/рас[аеуыо]|race|racial/,origin:/латино|происхож|hispanic|origin/,sex:/полу|мужчин|женщин|по пол|sex|male|women|men\b/,disability:/инвалид|disab/,education:/образован|education|college/}).find(([k,r])=>r.test(q))?.[0]
 if(/skin|color|цвет.*кож|оттен/.test(q))return t('No Colorado skin tone variable is available. People → Skin tone shows bounds for any assumed subgroup share.','В исходных данных нет оттенка кожи. В People → Skin tone можно проверить границы результата при заданной доле группы.')
 if(/гендер|gender/.test(q))return t('Colorado Health Access Survey weighted adult shares. ','Доли взрослых в Colorado Health Access Survey. ')+s.gender.groups.map(g=>g.label+' '+pct(g.share)).join(' · ')
 if(dim){
 const groups=s.groups[dim].filter(r=>r.n>=30).sort((a,b)=>b.change-a.change)
 if(/зарплат|зарабат|зароб|earn|wage|salary/.test(q))return t('Mean monthly pay per labor participant. ','Средняя месячная оплата на участника рынка труда. ')+groups.filter(r=>r.workers>=30).sort((a,b)=>b.pay-a.pay).map(r=>r.label+' '+money(r.pay)).join(' · ')
 if(/занят|работ[ауеы]|job|employment/.test(q))return t('Job access, baseline to bill. ','Занятость участников до и после. ')+groups.filter(r=>r.workers>=30).map(r=>r.label+' '+pct(r.base_job)+' → '+pct(r.job)).join(' · ')
 if(/пособ|выплат|benefit|transfer/.test(q))return t('Total direct transfers. ','Общие прямые выплаты. ')+groups.map(r=>r.label+' '+money(r.benefits)).join(' · ')
 return t('Mean change per resident over the policy period, from highest to lowest (groups of 30+). ','Среднее изменение остатка бюджета на человека за период, от большего к меньшему для групп от 30 человек. ')+groups.map(r=>r.label+' '+plus(r.change)).join(' · ')
 }
 if(/ветв|власт|решени|принима|вето|veto|authority|power|governor|legislat/.test(q)){
 const v=decision(civic,taxReferral())
 return t('Under the voting assumptions for your current draft, ','При заданных голосах по текущему проекту ')+(v.pass?t('the bill takes effect. ','закон вступает в силу. '):t('the bill is blocked. ','закон заблокирован. '))+t('Final step — ','Последний этап — ')+v.decider+t('. Adjust the vote under Power.','. Изменить голосование можно в Power.')
 }
 if(/бюджет штат|казн|собрал|налог|collect|tax|treasury|revenue|budget/.test(q))return t('State receipts ','Доходы штата ')+money(s.bill.receipts)+t(', modeled spending ',', учтённые расходы ')+money(s.bill.public_spending)+t(', net balance ',', баланс ')+money(b.treasury)+t('. Change from baseline ','. Изменение к базе ')+plus(b.treasury-a.treasury)+'.'
 if(/пособ|выплат|помощ|пенси|benefit|transfer/.test(q))return t('Direct recipients ','Прямые получатели — ')+fmt(s.all.recipients)+t('. Total payments ','. Сумма выплат ')+money(b.benefits)+t('. Child, senior and resident payments respectively ','. Детям, пожилым и всем жителям соответственно ')+[b.child_outlay,b.senior_outlay,b.resident_outlay].map(x=>money(x)).join(' / ')+'.'
 if(/рабочи[хе] мест|занят|безработ|employment|jobs?|лишил|потерял[аи]? работ/.test(q))return t('December positions ','Рабочих мест в декабре ')+fmt(a.jobs)+' → '+fmt(b.jobs)+t('. People with fewer months of work ','. Меньше месяцев с работой у ')+fmt(s.lost_work)+t(', more ',', больше у ')+fmt(s.gained_work)+'.'
 if(/арендатор|tenant|renter/.test(q)){
 const renters=run.groups.find(r=>r.group==='Renter')
 if(renters)return t('Renting homes gained / lost ','Среди арендаторов выиграли / проиграли ')+fmt(renters.margin.won)+' / '+fmt(renters.margin.lost)+t('. Mean change ','. Среднее изменение ')+plus(renters.margin.change)+'.'
 }
 if(/компан|фирм|профит|прибыл|работник|зарплат|государств|бизнес|profit|business|workers?|compan|wage|landlord|арендодател/.test(q))return t('Changes over the policy window. Wages ','Изменения за период. Зарплаты ')+gap('payroll')+t(', company profit ',', прибыль компаний ')+gap('companies')+t(', property owners ',', собственники ')+gap('landlords')+t(', state balance ',', бюджет штата ')+gap('treasury')+t('. These measures overlap.','. Эти показатели пересекаются.')
 if(/выигр|проигр|побед|жител|населен|результат|gained|winner|loser|who|population|residents/.test(q))return t('Residents who gain / lose / see no change ','Жителей с выигрышем / потерей / без изменения ')+[s.all.won,s.all.lost,s.all.equal].map(fmt).join(' / ')+t('. Average budget change per person ','. Среднее изменение остатка бюджета на человека ')+plus(s.all.change)+'.'
 return t('I can report measured gains, jobs, profits, transfers, taxes, group differences or voting outcomes. Try a question below.','Могу сравнить выигрыши, занятость, прибыль, выплаты, налоги, группы и результаты голосования. Попробуйте один из примеров ниже.')
}
async function submitDesk(){
 if(reading||busy)return
 const value=$('#deskInput').value.trim(),mode=$('#deskMode').value
 if(!value)return
 const q=value.toLowerCase().replaceAll('ё','е')
 const question=mode==='question'||(mode==='auto'&&(!/\d/.test(q)&&!/отмен|убрат|запрет|abolish|ban |waive/.test(q)||/^(кто|кому|сколько|какой|какая|почему|who |how many|how much|which )/.test(q)))
 const line={value,source:packageName(run.policy)+' · seed '+run.config.seed+' · '+months[run.config.start-1]+' · '+fmt(run.config.households)+' homes'}
 reading=true;$('#askNow').disabled=true
 try{
 if(question)line.answer=answerQuestion(q)
 else line.proposal=await request('draft',{text:value,model:!!$('#useModel')?.checked})
 }catch(e){line.answer=e.message}
 conversation.push(line)
 if(conversation.length>20)conversation.shift()
 reading=false
 if(page===8){$('#deskInput').value='';$('#deskMode').value='auto';$('#askNow').disabled=false;showConversation()}
}
function showConversation(){
 $('#conversation').innerHTML=conversation.map(({value,source,answer,proposal},i)=>{
 let reply=answer?esc(answer):''
 if(proposal){
 const entries=Object.entries(proposal.changes)
 reply=`<small>${esc(proposal.mode)}</small>`
 if(entries.length)reply+=table(['Change','Baseline','Proposal'],entries.map(([k,v])=>`<tr><td>${data.rules[k].label}</td><td>${valueLabel(k,data.base[k])}</td><td>${valueLabel(k,v)}</td></tr>`).join(''))
 if(proposal.rejected.length||!entries.length)reply+=`<div class="note warn">Could not map this proposal fully. Unresolved text · ${esc(proposal.rejected.join(' / ')||value)}. Use absolute targets from the supported list and submit again. Nothing applied.</div>`
 else reply+=`<p class="small">A new bill starts from current law. Adding keeps other draft edits. Review the parsed terms before running.</p><div class="wrap"><button class="primary compact" onclick="applyDesk(${i},'run')">Run as new bill →</button><button onclick="applyDesk(${i},'add')">Add to draft</button><button onclick="applyDesk(${i},'vote')">Test passage</button></div>`
 }
 return `<div class="bubbleMe">${esc(value)}</div><div class="bubbleAnswer"><small>${esc(source)}</small><div>${reply}</div></div>`
 }).join('')
 $('#conversation').scrollTop=$('#conversation').scrollHeight
}
function applyDesk(i,mode){
 const parsed=conversation[i].proposal
 if(parsed.rejected.length||busy)return
 draft={...(mode==='add'?draft:data.base),...parsed.changes}
 preset=packageName(draft);rail(true)
 if(mode==='run')launch()
 else if(mode==='vote')go(7)
 else{$('#rail').classList.add('expanded');toast('Changes added. Review the bill before running.')}
}
