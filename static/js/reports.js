let R={date:'',span:'day'};
function repView(){return `<section><h2>الجرد</h2><div class="panel"><div class="grid"><label>اليوم<input class="field" type="date" id="rd" value="${R.date||S.today}"></label><label>نوع الجرد<select class="field" id="rs"><option value="day">يومي</option><option value="week">أسبوعي (سبت - جمعة)</option></select></label></div></div></section><section id="rep"></section>`}
async function loadRep(){$('#rs').value=R.span;const r=await api('/api/report?'+new URLSearchParams(R));
 const sum=k=>egp(r.days.reduce((a,d)=>a+d[k],0));
 const table=(title,cols,rows)=>`<h3>${title}</h3><div class="table"><table><tr>${cols.map(c=>`<th>${c[0]}</th>`).join('')}</tr>${rows.map(x=>`<tr>${cols.map(c=>`<td>${c[2]?egp(x[c[1]]||0):esc(x[c[1]])}</td>`).join('')}</tr>`).join('')}</table></div>${rows.length?'':'<div class="empty">مفيش بيانات.</div>'}`;
 const full=[['العمليات','n'],['تحويلات','electronic',1],['نقدي','cash',1],['الإجمالي','total',1]];
 $('#rep').innerHTML=`<small>من ${r.start} إلى ${r.end} • طلبات لسه مفتوحة: ${r.pending}</small><div class="total"><div>الإجمالي<b>${sum('total')}</b></div><div>تحويلات<b>${sum('electronic')}</b></div><div>نقدي مع الدليفري<b>${sum('cash')}</b></div></div>`
 +table('يوم بيوم',[['اليوم','name'],...full],r.days)+table('الكاشير',[['الاسم','name'],...full],r.cashiers)
 +table('المحافظ',[['الرقم','name'],['العمليات','n'],['الإجمالي','total',1]],r.wallets)
 +table('الدليفري',[['الاسم','name'],['أوردرات','n'],['رسوم التوصيل','fee',1],['نقدي المفروض يسلمه','cash',1]],r.drivers)}
main.addEventListener('change',e=>{if(e.target.id=='rd'||e.target.id=='rs'){R={date:$('#rd').value,span:$('#rs').value};loadRep().catch(fail)}});
