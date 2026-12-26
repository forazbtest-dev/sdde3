const when=t=>t?t.slice(0,16).replace('T',' '):'—';
function usrView(){const card=u=>`<div class="panel staff">${u.cashier_id?`<img src="/photo/${u.cashier_id}?v=${Date.now()}" alt="" onerror="this.hidden=true">`:''}<div><b>${esc(u.name)}</b><small>${u.role=='cashier'?'كاشير':'دليفري'} • ${esc(u.username)}</small><span class="dot ${u.online?'on':''}">${u.online?'متصل دلوقتي':(u.logout_at&&u.logout_at>=u.last_seen?'سجّل خروج ':'آخر ظهور ')+when(u.last_seen)}</span>${u.role=='cashier'?`<small>${u.shift_start?'🟢 في الشيفت من '+when(u.shift_start):'خارج الشيفت'}</small>`:''}<div class="row"><button class="ghost" data-act="${u.id}">${u.active?'إيقاف':'تفعيل'}</button><button class="ghost" data-pw="${u.id}">كلمة المرور</button>${u.cashier_id?`<button class="ghost" data-photo="${u.id}">الصورة</button>`:''}</div></div></div>`;
 return `<section><h2>حساب جديد</h2><form id="uf" class="panel"><div class="grid"><select class="field" name="role"><option value="cashier">كاشير</option><option value="delivery">دليفري</option></select><select class="field" name="cashier_id"><option value="">كاشير جديد</option>${S.cashiers.filter(c=>!S.users.some(u=>u.cashier_id==c.id)).map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select><input class="field" name="name" placeholder="الاسم" required><input class="field" name="username" placeholder="اسم المستخدم" required><input class="field" name="password" type="password" placeholder="كلمة المرور (6 حروف+)" minlength="6" autocomplete="new-password" required><label>صورة الكاشير<input class="field" name="photo" type="file" accept="image/*"></label><button class="btn">إضافة</button></div></form></section><section class="grid">${S.users.map(card).join('')}</section>`}
main.addEventListener('input',e=>{if(e.target.id=='oq'){oq=e.target.value;fillOrders()}});
main.addEventListener('submit',async e=>{e.preventDefault();const v=Object.fromEntries(new FormData(e.target));try{if(e.target.id=='ff'){F=v;await loadInv()}else{await api('/api/users',{method:'POST',body:new FormData(e.target)});await load()}}catch(err){fail(err)}});
main.addEventListener('click',async e=>{const d=e.target.closest('button')?.dataset;if(!d)return;
 try{
 if(d.price)priceDialog(d.price);
 if(d.reject&&confirm('تطلب من العميل يرفع صورة تانية؟')){await post(`/api/web/${d.reject}/reject-proof`);await load()}
 if(d.pay)payDialog(d.pay);
 if(d.cancel&&confirm('إلغاء الطلب؟')){await post(`/api/web/${d.cancel}/cancel`);await load()}
 if(d.act){const u=S.users.find(u=>u.id==d.act);await post('/api/users/'+u.id,{active:!u.active});await load()}
 if(d.pw)passDialog('/api/users/'+d.pw,'كلمة مرور الدليفري');
 if(d.lim)limDialog(d.lim);
 if(d.collect&&confirm('استلمت المبلغ كامل من العميل؟')){await post(`/api/web/${d.collect}/collect`);await load()}
 if(d.duty){await post('/api/shift',{on:!S.on_shift});await load()}
 if(d.photo){const i=document.createElement('input');i.type='file';i.accept='image/*';i.onchange=async()=>{const f=new FormData();f.append('photo',i.files[0]);try{await api(`/api/users/${d.photo}/photo`,{method:'POST',body:f});await load()}catch(err){fail(err)}};i.click()}
 if(d.qr){const i=document.createElement('input');i.type='file';i.accept='image/jpeg,image/png,image/webp';
  i.onchange=async()=>{const f=new FormData();f.append('qr',i.files[0]);try{await api(`/api/wallets/${d.qr}/qr`,{method:'POST',body:f});await load()}catch(err){fail(err)}};i.click()}
 }catch(err){fail(err)}});

setInterval(()=>{if(tab=='usr'&&!dlg.open&&!main.contains(document.activeElement))load().catch(()=>{})},30000);
dlg.addEventListener('close',()=>{if(tab=='ord')load().catch(fail)});
// عناوين الأعمدة لكروت الموبايل
new MutationObserver(()=>main.querySelectorAll('table').forEach(t=>{const h=[...t.querySelectorAll('th')].map(x=>x.textContent);t.querySelectorAll('tr').forEach(r=>[...r.querySelectorAll('td')].forEach((d,i)=>d.dataset.l=h[i]))})).observe(main,{childList:true,subtree:true});
const pound=v=>v==null?'':v/100;
function limDialog(id){const w=S.wallets.find(w=>w.id==id),inp=(n,l,v,p='')=>`<label>${l}<input class="field" name="${n}" type="number" min="0" step="0.01" value="${v}" placeholder="${p}"></label>`;
 modal(`<h2>حدود الرقم ${esc(w.number)}</h2><form data-limits="${w.id}">${inp('monthly','الحد الشهري (فاضي = من غير حد)',pound(w.monthly))}${inp('daily','الحد اليومي (فاضي = من غير حد)',pound(w.daily))}${inp('left','تعديل المتبقي النهارده (سيبه فاضي لو مش هتغيره)','',w.left_day==null?'':'الحالي: '+pound(w.left_day))}<button class="btn">حفظ الحدود</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)}
function passDialog(url,title){modal(`<h2>${title}</h2><form data-pass="${url}"><label>كلمة المرور الجديدة<input class="field" name="password" type="password" minlength="6" autocomplete="new-password" required></label><button class="btn">حفظ</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)}
document.querySelector('nav').addEventListener('click',()=>{main.classList.remove('enter');void main.offsetWidth;main.classList.add('enter')});
