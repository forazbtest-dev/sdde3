const CSRF=BOOT0,$=s=>document.querySelector(s),main=$('#main'),dlg=$('#dlg'),ME=BOOT1,admin=ME.role=='admin',driver=ME.role=='delivery';
let S,tab=driver?'ord':'day',day='',q='',oq='',notes=[],last=null;
const esc=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const egp=v=>(v/100).toLocaleString('en-US')+' ج.م';
const longDay=d=>new Date(d+'T12:00').toLocaleDateString('ar-EG',{weekday:'long',day:'numeric',month:'long',year:'numeric'});
const ar=n=>n.toLocaleString('ar-EG');
const store={get(){try{return localStorage.theme}catch{return null}},set(v){try{localStorage.theme=v}catch{}}};
function theme(light){document.documentElement.classList.toggle('light',light);$('#theme').textContent=light?'☾ وضع الليل':'☼ وضع النهار';store.set(light?'light':'dark')}
async function api(url,opt={}){
 const r=await fetch(url,{...opt,headers:{'X-CSRF':CSRF,...opt.headers}});
 if(r.status==401)return location.href='/login';
 const j=await r.json().catch(()=>({error:'حصل خطأ، حاول تاني'}));
 if(!r.ok)throw Error(j.error);return j}
const post=(u,b)=>api(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});
async function load(){S=await api('/api/state?day='+day);render()}

function summary(ops){
 const cards=S.cashiers.map(c=>{const m=ops.filter(o=>o.cashier_id==c.id);return `<div class="cash"><img src="/photo/${c.id}" alt=""><div><div>${esc(c.name)}</div><small>${m.length} تحويلة</small><div class="money">${egp(m.reduce((a,o)=>a+o.amount,0))}</div></div><span class="n">${m.length}</span></div>`}).join('');
 return `<section class="panel"><h3 style="margin-top:0">👥 تجميع كل كاشير لوحده</h3><div class="grid">${cards}</div>
 <div class="total"><div>إجمالي التحويلات الإلكترونية لليوم كله<b>${egp(ops.reduce((a,o)=>a+o.amount,0))}</b></div><div class="c"><b>${ops.length}</b>عدد التحويلات</div></div></section>`}
function table(ops){
 if(!ops.length)return '<div class="empty">لا توجد عمليات في هذا العرض.</div>';
 return `<div class="table"><table><tr><th>الوقت</th><th>رقم الأوردر</th><th>رقم العملية</th><th>الكاشير</th><th>المحوَّل عليه</th><th>المبلغ</th><th>الصورة</th></tr>${ops.map(o=>`<tr><td>${esc(o.created_at.slice(11,16))}</td><td>${esc(o.order_no)}</td><td>${esc(o.ref)}</td><td>${esc(o.cashier)}</td><td>${esc(o.wallet_number)}</td><td class="money">${egp(o.amount)}</td><td>${o.has_proof?`<a href="/proof/${o.id}" target="_blank" style="color:var(--money)">عرض</a>`:'—'}</td></tr>`).join('')}</table></div>`}
function rows(){const t=q.trim().toLowerCase();return t?S.ops.filter(o=>[o.order_no,o.ref,o.cashier,o.wallet_number,o.day].join(' ').toLowerCase().includes(t)):S.ops}
function dayView(){return `<section class="row between"><div><h2 style="margin:0">يومية ${longDay(S.day)}</h2><small>اليومية من 10 صباحاً حتى 2 بعد منتصف الليل</small></div>
 <div class="row"><button class="ghost" data-shift="-1">› اليوم السابق</button><input type="date" class="ghost" id="pick" value="${S.day}"><button class="ghost" data-shift="1">اليوم التالي ‹</button>${admin&&S.day==S.today?'<button class="btn" id="add">+ عملية جديدة</button>':''}</div></section>
 ${summary(S.ops)}<input class="field" id="search" placeholder="🔍 بحث: رقم الأوردر، رقم العملية، اسم الكاشير، الرقم المحوَّل عليه، التاريخ" value="${esc(q)}">
 <section><div class="row between"><h2>جدول العمليات الكامل</h2><small id="cnt"></small></div><div id="tbl"></div></section>`}
