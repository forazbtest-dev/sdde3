function usrView(){return `<section><h2>حساب الكاشير الموحد</h2><div class="panel"><p>اسم المستخدم: cashier • ${S.has_cashier?'متفعّل':'لسه من غير كلمة مرور'}</p><button class="btn" data-cpw="1">${S.has_cashier?'تغيير':'تحديد'} كلمة المرور</button></div></section>
 <section><h2>حسابات الدليفري</h2><form id="uf" class="panel"><div class="grid"><input class="field" name="name" placeholder="الاسم" required><input class="field" name="username" placeholder="اسم المستخدم" required><input class="field" name="password" type="password" placeholder="كلمة المرور (6 حروف+)" minlength="6" autocomplete="new-password" required><button class="btn">إضافة دليفري</button></div></form></section>
 <section class="grid">${S.users.map(u=>`<div class="cash"><div><div>${esc(u.name)}</div><small>${esc(u.username)}</small><button class="ghost" data-act="${u.id}">${u.active?'إيقاف':'تفعيل'}</button> <button class="ghost" data-pw="${u.id}">كلمة مرور جديدة</button></div></div>`).join('')}</section>`}
main.addEventListener('input',e=>{if(e.target.id=='oq'){oq=e.target.value;fillOrders()}});
main.addEventListener('submit',async e=>{e.preventDefault();const v=Object.fromEntries(new FormData(e.target));try{if(e.target.id=='ff'){F=v;await loadInv()}else{await post('/api/users',v);await load()}}catch(err){fail(err)}});
main.addEventListener('click',async e=>{const d=e.target.closest('button')?.dataset;if(!d)return;
 try{
 if(d.price)priceDialog(d.price);
 if(d.reject&&confirm('تطلب من العميل يرفع صورة تانية؟')){await post(`/api/web/${d.reject}/reject-proof`);await load()}
 if(d.pay)payDialog(d.pay);
 if(d.cancel&&confirm('إلغاء الطلب؟')){await post(`/api/web/${d.cancel}/cancel`);await load()}
 if(d.act){const u=S.users.find(u=>u.id==d.act);await post('/api/users/'+u.id,{active:!u.active});await load()}
 if(d.pw)passDialog('/api/users/'+d.pw,'كلمة مرور الدليفري');
 if(d.lim)limDialog(d.lim);
 if(d.cpw)passDialog('/api/cashier-password','كلمة مرور الكاشير');
 if(d.qr){const i=document.createElement('input');i.type='file';i.accept='image/jpeg,image/png,image/webp';
  i.onchange=async()=>{const f=new FormData();f.append('qr',i.files[0]);try{await api(`/api/wallets/${d.qr}/qr`,{method:'POST',body:f});await load()}catch(err){fail(err)}};i.click()}
 }catch(err){fail(err)}});

dlg.addEventListener('close',()=>{if(tab=='ord')load().catch(fail)});
// عناوين الأعمدة لكروت الموبايل
new MutationObserver(()=>main.querySelectorAll('table').forEach(t=>{const h=[...t.querySelectorAll('th')].map(x=>x.textContent);t.querySelectorAll('tr').forEach(r=>[...r.querySelectorAll('td')].forEach((d,i)=>d.dataset.l=h[i]))})).observe(main,{childList:true,subtree:true});
const pound=v=>v==null?'':v/100;
function limDialog(id){const w=S.wallets.find(w=>w.id==id),inp=(n,l,v,p='')=>`<label>${l}<input class="field" name="${n}" type="number" min="0" step="0.01" value="${v}" placeholder="${p}"></label>`;
 modal(`<h2>حدود الرقم ${esc(w.number)}</h2><form data-limits="${w.id}">${inp('monthly','الحد الشهري (فاضي = من غير حد)',pound(w.monthly))}${inp('daily','الحد اليومي (فاضي = من غير حد)',pound(w.daily))}${inp('left','تعديل المتبقي النهارده (سيبه فاضي لو مش هتغيره)','',w.left_day==null?'':'الحالي: '+pound(w.left_day))}<button class="btn">حفظ الحدود</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)}
function passDialog(url,title){modal(`<h2>${title}</h2><form data-pass="${url}"><label>كلمة المرور الجديدة<input class="field" name="password" type="password" minlength="6" autocomplete="new-password" required></label><button class="btn">حفظ</button> <button type="button" class="ghost" data-x>إلغاء</button></form>`)}
document.querySelector('nav').addEventListener('click',()=>{main.classList.remove('enter');void main.offsetWidth;main.classList.add('enter')});
