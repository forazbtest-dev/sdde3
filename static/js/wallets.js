const bar=(t,left,max)=>`<div class="meter"><div><span>${t}</span><span>${egp(left)} من ${egp(max)}</span></div><i><b style="width:${Math.min(100,left/max*100)}%"></b></i></div>`;
function numView(){const names={etisalat:'اتصالات كاش',vodafone:'فودافون كاش',instapay:'انستا باي'};
 return `<section><h1 style="font-size:40px">أرقام التحويل</h1><small>${S.wallets.length} أرقام معتمدة فقط. الرقم المغلق يحتفظ بلونه الأصلي وتظهر عليه علامة الإغلاق.</small></section>
 <section class="grid">${S.wallets.map(w=>`<div class="wal ${w.type}"><div class="row between"><span class="pill">${names[w.type]}</span><span class="pill">${w.closed?'مغلق':'متاح'}</span></div>
 <div class="num">${esc(w.number)}</div><div>${esc(w.owner)}</div><div class="two"><div class="box">الحد الشهري<br>${w.monthly==null?'من غير حد شهري مسجّل':egp(w.monthly)}</div><div class="box">المتبقي<br>${w.remaining==null?'—':egp(w.closed?0:w.remaining)}</div></div>
 ${w.has_qr?`<a href="/qr/${w.id}" target="_blank" style="color:#fff">عرض الـ QR</a>`:''}
 ${w.monthly?bar('الشهري',w.closed?0:w.remaining,w.monthly):''}${w.daily?bar('المتبقي النهارده',w.closed?0:w.left_day,w.daily):''}
 ${w.closed?'<div class="lock"><i>🔒</i><b>CLOSED</b><span>رقم مغلق مؤقتاً</span></div>':''}
 <div class="row"><button class="mini" data-toggle="${w.id}">${w.closed?'فتح الرقم':'إغلاق الرقم'}</button><button class="mini" data-edit="${w.id}">تعديل الرقم</button><button class="mini" data-lim="${w.id}">الحدود</button><button class="mini" data-qr="${w.id}">${w.has_qr?'تغيير QR':'رفع QR'}</button></div></div>`).join('')}</section>`}
function arcView(){return `<section><small>قاعدة بيانات المالك • تُحفظ البيانات لمدة 5 سنوات</small><h2>الأرشيف</h2><small>اختر أي يوم لعرض يوميته كاملة.</small></section>
 <section class="grid">${S.days.map(d=>`<button class="field" data-day="${d.day}" style="text-align:right">${longDay(d.day)}<small>${d.n} تحويلة • ${egp(d.total)}</small></button>`).join('')||'<div class="empty">الأرشيف فاضي لسه.</div>'}</section>
 <section class="panel">📅 اختيار يوم من التقويم<input type="date" class="field" id="pick" value="${S.day}"></section>
 ${summary(S.archive_ops)}<section><h3>عمليات ${longDay(S.day)} في الأرشيف</h3>${table(S.archive_ops)}</section>`}
function fill(){const r=rows();$('#tbl').innerHTML=table(r);$('#cnt').textContent=`يوم ${longDay(S.day)} • ${ar(r.length)} عملية`}
function shiftBtn(){if(ME.role!='cashier'||tab!='ord'&&tab!='day')return;main.insertAdjacentHTML('afterbegin',`<button class="${S.on_shift?'ghost':'btn'}" data-duty="1">${S.on_shift?'🟢 في الشيفت • إنهاء':'بدء الشيفت'}</button>`)}
function render(){
 document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',b.dataset.t==tab));
 main.innerHTML={day:dayView,num:numView,arc:arcView,ord:ordView,usr:usrView,rep:repView,inv:invView}[tab]();
 if(tab=='day')fill();
 shiftBtn();if(tab=='ord')fillOrders();if(tab=='inv')loadInv();if(tab=='rep')loadRep().catch(fail);
 $('#saved').textContent=admin?'إجمالي العمليات المحفوظة: '+S.saved:''}
function modal(html){dlg.innerHTML=html+'<p id="err" style="color:#ff6b55"></p>';dlg.showModal()}
const fail=e=>$('#err')&&dlg.open?$('#err').textContent=e.message:alert(e.message);

main.addEventListener('input',e=>{if(e.target.id=='search'){q=e.target.value;fill()}});
main.addEventListener('change',e=>{if(e.target.id=='pick'&&e.target.value){day=e.target.value;load()}});
main.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 try{
 if(d.shift){const t=new Date(S.day+'T12:00Z');t.setUTCDate(t.getUTCDate()+ +d.shift);day=t.toISOString().slice(0,10);await load()}
 if(d.day){day=d.day;await load()}
 if(d.toggle){const w=S.wallets.find(w=>w.id==d.toggle);if(confirm((w.closed?'فتح':'إغلاق')+' الرقم '+w.number+'؟')){await post('/api/wallets/'+w.id,{closed:!w.closed});await load()}}
 if(d.edit){const w=S.wallets.find(w=>w.id==d.edit);modal(`<h2>تعديل الرقم والاسم</h2><form data-wallet="${w.id}"><label>الاسم<input class="field" name="owner" value="${esc(w.owner)}" required></label><label>الرقم<input class="field" name="number" inputmode="numeric" value="${/^\d{11}$/.test(w.number)?w.number:''}" placeholder="11 رقم" required></label><button class="btn">حفظ</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)}
 if(b.id=='add')modal(`<h2>عملية جديدة</h2><form id="f">
  <label>الكاشير<select class="field" name="cashier_id">${S.cashiers.map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select></label>
  <label>الرقم المحوَّل عليه<select class="field" name="wallet_id">${S.wallets.filter(w=>!w.closed).map(w=>`<option value="${w.id}">${esc(w.number)} - ${esc(w.owner)}</option>`).join('')}</select></label>
  <label>رقم الأوردر<input class="field" name="order_no" required></label><label>الرقم اللي اتحول منه<input class="field" name="sender" inputmode="tel"></label><label class="nd">رقم العملية<input class="field" name="ref" required></label>
  <label>المبلغ<input class="field" name="amount" type="number" min="0.01" step="0.01" required></label>
  <label class="nd">صورة التحويل (اختياري)<input class="field" name="proof" type="file" accept="image/jpeg,image/png,image/webp"></label>
  
  <button class="btn">حفظ العملية</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)
 }catch(err){fail(err)}});
dlg.addEventListener('submit',async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;
 try{const f=e.target;if(f.dataset.limits){await post(`/api/wallets/${f.dataset.limits}/limits`,Object.fromEntries(new FormData(f)));dlg.close();return load()}
  if(f.dataset.pass){await post(f.dataset.pass,Object.fromEntries(new FormData(f)));dlg.close();return load()}
  if(f.dataset.wallet){await post('/api/wallets/'+f.dataset.wallet,Object.fromEntries(new FormData(f)));dlg.close();return load()}
  if(f.dataset.price){const v=new FormData(f);await post(`/api/web/${f.dataset.price}/price`,{...Object.fromEntries(v),items:v.getAll('n').map((n,i)=>[n,v.getAll('p')[i]])});dlg.close();return load()}
  const u=f.dataset.pay?`/api/web/${f.dataset.pay}/pay`:'/api/operations';await api(u,{method:'POST',body:new FormData(f)});dlg.close();await load()}catch(err){fail(err);b.disabled=false}});
dlg.addEventListener('click',async e=>{if(e.target.dataset.x!==undefined)dlg.close();
 if(e.target.id=='yes'){try{await post('/api/rollover');dlg.close();day='';await load()}catch(err){fail(err)}}});
$('#roll').onclick=()=>modal(`<h2>ترحيل اليومية وبداية جديدة</h2><p>سيتم ترحيل كل عمليات اليومية الحالية (${S.open_count} عملية) إلى الأرشيف تحت تاريخها، محفوظة كاملة 5 سنوات، ثم تفريغ الشاشة الرئيسية. صور التحويل تبقى في الأرشيف.</p><p>أي عملية بعد الساعة 2 صباحاً تدخل في يومية اليوم الجديد.</p><button class="btn" id="yes" style="background:#b91c1c">نعم، رحّل وابدأ من جديد</button> <button class="ghost" data-x>إلغاء</button>`);
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{tab=b.dataset.t;render()});
$('#todayBtn').onclick=()=>{day='';tab='day';load()};
$('#theme').onclick=()=>theme(!document.documentElement.classList.contains('light'));
$('#out').onclick=async()=>{await post('/logout');location.href='/login'};
const qrImg=(id,has)=>has?`<img class="qr" src="/qr/${id}" alt="QR المحفظة">`:'<p>المحفظة دي لسه مالهاش QR، اطلب من المالك يرفعه.</p>';
