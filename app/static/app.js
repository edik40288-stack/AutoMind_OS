
const $=id=>document.getElementById(id);
let catalog={makes:{}};

async function jf(url,opt={}){const r=await fetch(url,opt);const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.detail||`HTTP ${r.status}`);return d}
function val(id){return $(id).value.trim()}
function selected(name){return document.querySelector(`input[name="${name}"]:checked`).value}
function veh(){return {vin:val("vin"),make:val("make"),model:val("model"),year:val("year")?Number(val("year")):null,engine:val("engine"),body:val("body")}}

function options(el,arr){el.innerHTML="";for(const x of arr){const o=document.createElement("option");o.value=x;o.textContent=x;el.appendChild(o)}}
function updateModels(){const mk=val("make");const models=Object.keys(catalog.makes[mk]?.models||{});options($("model"),models);updateVehicleDetails()}
function updateVehicleDetails(){const d=catalog.makes[val("make")]?.models?.[val("model")];options($("engine"),d?.engines||[""]);options($("body"),d?.bodies||[""])}

async function init(){
 try{
  const h=await jf("/api/health");$("serverStatus").textContent=`Сервер v${h.version}`;$("serverStatus").classList.add("ok");
  $("aiState").textContent=h.ai_enabled?"AI API настроен и включён.":"AI API не настроен. Локальные правила работают.";
  catalog=await jf("/api/catalog");options($("make"),Object.keys(catalog.makes));updateModels();await ports();
 }catch(e){$("error").textContent=e.message}
}
async function ports(){const d=await jf("/api/ports");options($("port"),d.ports.length?d.ports.map(p=>`${p.device}|${p.description}`):[""]);for(const o of $("port").options){const [v,t]=o.value.split("|");o.value=v;o.textContent=t?`${v} — ${t}`:(v||"COM-порты не найдены")}}
function render(d){
 $("results").classList.remove("hidden");const s=d.scan,L=s.live_data||{},dt=s.dtcs||[],dg=d.diagnosis;
 $("scanSummary").innerHTML=`<p><strong>${s.vehicle.make} ${s.vehicle.model}</strong> ${s.vehicle.year||""} · ${s.vehicle.engine||""}</p><p>Адаптер: <strong>${s.adapter}</strong> · ${s.protocol} · Запись #${d.scan_id}</p>
 <div class="kpis"><div class="kpi"><span>DTC</span><strong>${dt.length}</strong></div><div class="kpi"><span>RPM</span><strong>${L.rpm??"—"}</strong></div><div class="kpi"><span>Напряжение</span><strong>${L.battery_v??"—"} В</strong></div><div class="kpi"><span>Температура</span><strong>${L.coolant_c??"—"} °C</strong></div></div>
 ${dt.map(x=>`<div class="dtc"><code>${x.code}</code><div>${x.description}</div></div>`).join("")||"<p>DTC не найдены.</p>"}`;
 $("diagnosisSummary").textContent=dg.summary;$("confidence").textContent=`${dg.confidence}%`;
 $("observations").innerHTML=`<ul>${dg.observations.map(x=>`<li>${x}</li>`).join("")}</ul>`;
 $("causes").innerHTML=dg.likely_causes.map(c=>`<article class="cause"><div class="cause-title"><strong>${c.title}</strong><span class="prob">${c.probability}%</span></div><p>${c.explanation}</p><ol>${c.checks.map(x=>`<li>${x}</li>`).join("")}</ol></article>`).join("");
 $("safety").textContent=dg.safety_note;
 if(d.ai){$("aiResult").innerHTML=`<div class="ai-block"><h3>${d.ai.summary||"AI-анализ"}</h3><p>Уверенность: <strong>${d.ai.confidence??"—"}%</strong></p>${(d.ai.primary_causes||[]).map(c=>`<h4>${c.title} — ${c.probability}%</h4><ul>${(c.evidence||[]).map(x=>`<li>${x}</li>`).join("")}</ul><ol>${(c.checks||[]).map(x=>`<li>${x}</li>`).join("")}</ol>`).join("")}<p>${d.ai.safety_note||""}</p></div>`}
 else {$("aiResult").innerHTML=`<p>${d.ai_error?`AI API вернул ошибку: ${d.ai_error}`:"AI отключён. Добавьте ключ в .env; локальное ядро уже выполнило анализ."}</p>`}
 window.scrollTo({top:$("results").offsetTop-20,behavior:"smooth"});
}
async function scan(){
 $("error").textContent="";$("scanBtn").disabled=true;
 try{const d=await jf("/api/scan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode:selected("mode"),port:val("port")||null,baudrate:Number(val("baud")),vehicle:veh(),complaint:val("complaint")})});render(d)}
 catch(e){$("error").textContent=e.message}finally{$("scanBtn").disabled=false}
}
async function imp(){try{const d=await jf("/api/import",{method:"POST",headers:{"Content-Type":"application/json"},body:$("importJson").value});render(d)}catch(e){$("error").textContent=e.message}}
async function hist(){const d=await jf("/api/history");$("historyList").innerHTML=d.items.map(x=>`<div class="history-item"><strong>#${x.id} · ${x.make||""} ${x.model||""}</strong><p>${x.created_at} · ${x.engine||""} · ${x.source}</p></div>`).join("")||"<p>История пустая.</p>"}

document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab,.panel").forEach(x=>x.classList.remove("active"));b.classList.add("active");$(b.dataset.tab).classList.add("active");if(b.dataset.tab==="history")hist()});
$("make").onchange=updateModels;$("model").onchange=updateVehicleDetails;$("refreshPorts").onclick=ports;$("scanBtn").onclick=scan;$("importBtn").onclick=imp;$("loadHistory").onclick=hist;init();

let csid=null;
$("cnew").onclick=async()=>{try{let d=await jf("/api/v3/sessions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vehicle:{make:val("cmake"),model:val("cmodel"),year:Number(val("cyear")),engine:val("cengine"),mileage_km:Number(val("cmileage"))},complaint:{text:val("ccomplaint")}})});csid=d.id;$("coutput").innerHTML=`<p>Сессия: <strong>${d.id}</strong></p>`}catch(e){$("error").textContent=e.message}};
$("canalyze").onclick=async()=>{if(!csid){$("error").textContent="Сначала создайте сессию";return}try{let d=await jf(`/api/v3/sessions/${csid}/ingest`,{method:"POST",headers:{"Content-Type":"application/json"},body:$("cpayload").value});let s=d.snapshots.at(-1);$("coutput").innerHTML=s.hypotheses.map(h=>`<article class="cause"><div class="cause-title"><strong>${h.title}</strong><span class="prob">${Math.round(h.probability*100)}%</span></div><ul>${h.evidence.map(x=>`<li>${x}</li>`).join("")}</ul><ol>${h.steps.map(x=>`<li>${x.instruction}</li>`).join("")}</ol></article>`).join("")}catch(e){$("error").textContent=e.message}};
