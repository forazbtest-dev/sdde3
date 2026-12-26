const $=s=>document.querySelector(s),esc=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),egp=v=>(v/100).toLocaleString('en-US')+' ج.م';
const mem={get(k){try{return localStorage[k]}catch{}},set(k,v){try{v?localStorage[k]=v:localStorage.removeItem(k)}catch{}}};
let token=mem.get('order')||'',shown='';
async function send(u,b){const r=await fetch(u,{method:'POST',body:b}),j=await r.json().catch(()=>({error:'حصل خطأ، حاول تاني'}));if(!r.ok)throw Error(j.error);return j}
const row=()=>`<div class="item"><input class="n" placeholder="اسم الصنف" maxlength="60" required><input class="q" type="number" inputmode="numeric" min="1" max="99" value="1" aria-label="الكمية" required><button type="button" class="del" aria-label="حذف الصنف">✕</button></div>`;
const radio=(v,t,c)=>`<label><input type="radio" name="kind" value="${v}" ${c}><span>${t}</span></label>`;
const form=()=>`<form id="f"><div class="card"><div class="two">${radio('pickup','استلام من الفرع','checked')}${radio('delivery','توصيل','')}</div></div>
<div class="card"><p>هتدفع بإيه؟</p><div class="two"><label><input type="radio" name="method" value="instapay" required><span>إنستا باي</span></label><label><input type="radio" name="method" value="cash"><span>محفظة كاش</span></label><label id="cod" hidden><input type="radio" name="method" value="cod"><span>نقدي للدليفري</span></label></div></div>
<div class="card"><p>طلبك</p><div id="items" style="display:grid;gap:8px">${row()}</div><p><button type="button" id="more">+ صنف تاني</button></p><textarea id="note" rows="2" maxlength="150" placeholder="ملاحظات (اختياري)"></textarea></div>
<div class="card" style="display:grid;gap:8px"><input name="name" placeholder="اسمك" autocomplete="name" value="${esc(mem.get('name')||'')}" required><input name="phone" type="tel" placeholder="رقم الموبايل (11 رقم)" autocomplete="tel" pattern="[0-9]{11}" maxlength="11" value="${esc(mem.get('phone')||'')}" required><input name="address" id="addr" placeholder="العنوان بالتفصيل" maxlength="200" hidden></div>
<button class="go">إرسال الطلب</button></form>`;
const again='<p><button type="button" class="go" id="new">طلب جديد</button></p>';
async function show(){
 if(!token){if(shown!='form'){shown='form';$('#v').innerHTML=form()}return}
 const r=await fetch('/order/'+token);if(r.status==404){token='';mem.set('order');return show()}
 if(!r.ok)return;const o=await r.json(),key=JSON.stringify(o);if(key==shown)return;if(shown&&shown!='form')navigator.vibrate?.(300);shown=key;
 const step={new:1,priced:2,accepted:3,proof:3,paid:4}[o.status]||0;
 const steps=step?`<ol>${['الطلب وصل','السعر','الدفع','تم'].map((t,i)=>`<li class="${i<step?'on':''}">${t}</li>`).join('')}</ol>`:'';
 const bill=o.items?`<div class="bill">${JSON.parse(o.items).map(i=>`<div><span>${esc(i[0])}</span><span>${egp(i[1])}</span></div>`).join('')}${o.fee?`<div><span>التوصيل</span><span>${egp(o.fee)}</span></div>`:''}<div class="sum"><span>الإجمالي</span><span>${egp(o.total)}</span></div></div>`:`<p style="white-space:pre-wrap">${esc(o.request)}</p>`;
 const w=o.wallet;
 const body={new:bill+'<p>الكاشير بيراجع طلبك. سيب الصفحة مفتوحة والسعر هيظهر هنا.</p><form id="a"><button name="ok" value="0">إلغاء الطلب</button></form>',
 priced:bill+'<form id="a"><p>السعر مناسب؟</p><button class="go" name="ok" value="1">موافق، ادفع</button><button name="ok" value="0">إلغاء الطلب</button></form>',
 accepted:o.method=='cod'?bill+`<p>طلبك بيتجهز. ادفع <b>${egp(o.total)}</b> نقدي للدليفري لما يوصل.</p>`:bill+(w?`${w.has_qr?`<img src="/order/${token}/qr" alt="QR الدفع"><p style="text-align:center">اعمل scan أو حوّل على الرقم</p>`:'<p>حوّل على الرقم ده</p>'}<div class="num">${esc(w.number)}</div><p style="text-align:center">${esc(w.owner)}</p><p><button type="button" id="copy" data-n="${esc(w.number)}">نسخ الرقم</button></p><form id="p"><input name="sender" placeholder="الرقم أو الحساب اللي حولت منه" maxlength="30" required><label>صورة التحويل<input name="proof" type="file" accept="image/jpeg,image/png,image/webp" required></label><button class="go">إرسال صورة التحويل</button></form>`:'<p>كلم المطعم قبل ما تحوّل.</p>'),
 proof:bill+'<p>صورة التحويل وصلت، مستنيين الكاشير يأكد.</p>',
 paid:bill+'<p>تم الدفع ✅ شكراً ليك.</p>'+again,
 cancelled:'<p>الطلب اتلغى.</p>'+again}[o.status];
 $('#v').innerHTML=`${steps}<div class="card"><p>طلبك رقم ${o.id} يا ${esc(o.name)}</p>${body}</div>`}
const run=async f=>{try{await f()}catch(e){$('#err').textContent=e instanceof TypeError?'مفيش اتصال بالإنترنت، حاول تاني':e.message}};
document.addEventListener('submit',e=>{e.preventDefault();$('#err').textContent='';const f=e.target,b=e.submitter,d=new FormData(f);if(f.id=='a')d.append('ok',b.value);
 if(f.id=='f'){const lines=[...document.querySelectorAll('.item')].map(i=>`${i.querySelector('.n').value.trim()} × ${i.querySelector('.q').value}`);const n=$('#note').value.trim().replace(/\n/g,' ');if(n)lines.push('ملاحظة: '+n);
  const text=lines.join('\n');if(text.length>800){$('#err').textContent='الطلب طويل أوي، قسّمه على طلبين';return}d.append('request',text)}
 b.disabled=true;run(async()=>{if(f.id=='f'){token=(await send('/order',d)).token;mem.set('order',token);mem.set('name',d.get('name'));mem.set('phone',d.get('phone'));scrollTo(0,0)}else await send(`/order/${token}/${f.id=='a'?'answer':'proof'}`,d);await show()}).then(()=>b.disabled=false)});
document.addEventListener('change',e=>{if(e.target.name=='kind'){const d=e.target.value=='delivery';$('#addr').hidden=!d;$('#addr').required=d;$('#cod').hidden=!d;if(!d)$('#cod input').checked=false}});
document.addEventListener('click',e=>{const t=e.target;if(t.id=='more')$('#items').insertAdjacentHTML('beforeend',row());
 if(t.classList.contains('del')&&document.querySelectorAll('.item').length>1)t.closest('.item').remove();
 if(t.id=='new'){token='';shown='';mem.set('order');run(show)}
 if(t.id=='copy')navigator.clipboard?.writeText(t.dataset.n).then(()=>t.textContent='اتنسخ')});
run(show);setInterval(()=>run(show),5000);
document.addEventListener('input',e=>{if(e.target.name=='phone')e.target.value=e.target.value.replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d))});
