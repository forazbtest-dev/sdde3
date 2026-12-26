// الإشعارات
const seenKey='seen'+ME.id;
const seen={get(){try{return +localStorage[seenKey]||0}catch{return 0}},set(v){try{localStorage[seenKey]=v}catch{}}};
const badge=()=>{const n=notes.filter(x=>x.id>seen.get()).length;$('#bell').textContent=n?`🔔 ${n}`:'🔔'};
function alertUser(t){const d=document.createElement('div');d.className='toast';d.textContent=t;$('#toasts').append(d);setTimeout(()=>d.remove(),8000);
 navigator.vibrate?.(200);
 if(window.Notification?.permission=='granted')navigator.serviceWorker?.ready.then(r=>r.showNotification('البيت السوري',{body:t,dir:'rtl'}))}
async function poll(){try{const j=await api('/api/notes');if(!j.notes)return;notes=j.notes;
 const top=notes[0]?.id||0,fresh=notes.filter(n=>n.id>(last??seen.get()));
 if(fresh.length){fresh.slice(0,3).forEach(n=>alertUser(n.text));if(last!==null&&!dlg.open&&tab!='usr'&&tab!='inv'&&tab!='rep')await load()}
 last=top;badge()}catch{}}
$('#bell').onclick=async()=>{if(window.Notification?.permission=='default')await Notification.requestPermission();
 modal(`<h2>الإشعارات</h2>${notes.map(n=>`<p>${esc(n.text)}<small>${esc(n.created_at.slice(0,16).replace('T',' '))}</small></p>`).join('')||'<p>مفيش إشعارات لسه.</p>'}<button class="ghost" data-x>إغلاق</button>`);
 if(notes[0])seen.set(notes[0].id);badge()};
navigator.serviceWorker?.register('/sw.js').catch(()=>{});
$('#who').textContent='🛡️ '+ME.name+(admin?'':driver?' • دليفري':' • كاشير');
if(!admin){['#roll','#todayBtn'].forEach(s=>$(s).hidden=true);
 document.querySelectorAll('.tab').forEach(b=>b.hidden=!(b.dataset.t=='ord'||(b.dataset.t=='day'&&!driver)))}
poll();setInterval(poll,5000);
theme(store.get()=='light');load().catch(fail);
