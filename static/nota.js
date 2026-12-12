(()=>{
const root=document.createElement('dialog');
root.id='notaMP';root.setAttribute('aria-labelledby','nTitulo');document.body.append(root);
const find=s=>root.querySelector(s),f=v=>v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const field=(t,n,max=90,step=1)=>`<label>${t}<input type="number" name="${n}" min="0" max="${max}" step="${step}" placeholder="0 a ${max}" required inputmode="${step===1?'numeric':'decimal'}"></label>`;
root.innerHTML=`<button type="button" class="fechar" aria-label="Fechar">×</button><h2 id="nTitulo">Sua nota final</h2>
<form id="nForm"><label>O que você tem em mãos?<select name="mode"><option value="regular">Acertos · Prova 2026</option><option value="eja">Acertos · EJA 2026</option><option value="official">Nota final do boletim</option><option value="old">Acertos · Prova 2025</option></select></label>
<div id="fields"></div><button class="ver">Calcular minha nota</button></form>
<section id="nResult" hidden><div id="scoreBox" tabindex="-1"></div><button type="button" id="editN">Editar valores</button>
<h3>Qual é a nota de corte?</h3><label>Curso, instituição ou cidade<input type="search" id="nQuery" autocomplete="off" placeholder="Ex. Medicina Bauru"></label><div id="nList" aria-live="polite"></div>
<div id="nCourse" hidden><b id="nTitle"></b><p id="nDetails"></p><a id="nLink" target="_blank" rel="noreferrer">Ver vagas, grupos e chamadas</a></div>
<label>Comparar com uma meta de 0 a 100<input type="number" min="0" max="100" step="0.01" inputmode="decimal" id="nTarget" placeholder="Ex. 75"></label><p id="nGap" role="status"></p></section>`;
const form=find('form'),mode=form.elements.mode;
let score,timeout,seq=0;
const host=document.body.hasAttribute('data-mp-preview')?'https://mp-dois.onrender.com':'';
function fields(){
 const m=mode.value,old=m==='old',official=m==='official';
 find('#fields').innerHTML=official?field('Nota do boletim','final',100,'any'):`<div class="nGrid">${m==='eja'?'':field('1ª série · acertos','one')+field('2ª série · acertos','two')}${field('3ª série · acertos','three')+field('Redação · pontos','essay',20,0.1)}</div><small>${old?'Simulação da comunidade de 2025. Os pesos são diferentes dos oficiais.':'Simulação proporcional. A nota oficial depende também das áreas da prova e do curso. Use o boletim para conferir.'}</small>`;
 find('.ver').textContent=official?'Comparar minha nota':'Calcular minha nota';
}
fields();mode.onchange=fields;
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-nota]');if(!b)return;e.preventDefault();
 if(b.dataset.nota==='official'){mode.value='official';fields();form.hidden=false;find('#nResult').hidden=true}
 root.showModal();root.scrollTop=0;
});
find('.fechar').onclick=()=>root.close();
find('#editN').onclick=()=>{form.hidden=false;find('#nResult').hidden=true;mode.focus()};
function compare(){
 const el=find('#nTarget'),d=Math.round((score-el.valueAsNumber)*100)/100;
 find('#nGap').textContent=!el.value?'':!el.validity.valid?'Digite de 0 a 100 com até duas casas decimais.':d===0?'Você atingiu sua meta.':d>0?f(d)+' pontos acima da sua meta.':'Faltam '+f(-d)+' pontos para a sua meta.';
}
find('#nTarget').oninput=compare;
form.onsubmit=e=>{
 e.preventDefault();const m=mode.value,official=m==='official',weights=m==='old'?[15,25,35,25]:m==='eja'?[0,0,80,20]:[25,25,30,20];
 const values=new FormData(form), parts=['one','two','three','essay'].map((k,i)=>Number(values.get(k))*weights[i]/(i===3?20:90));
 score=official?Number(values.get('final')):parts.reduce((a,b)=>a+b,0);
 form.hidden=true; find('#nResult').hidden=false;
 find('#scoreBox').innerHTML=`<small>${official?'Nota informada':'Estimativa de estudo · '+(m==='old'?'2025':'2026')}</small><strong>${f(score)} de 100</strong>${official?'':`<details><summary>Como fizemos a conta?</summary><p>${parts.map((p,i)=>weights[i]?['1ª série','2ª série','3ª série','Redação'][i]+' · '+f(p)+' de '+weights[i]:'').filter(Boolean).join('<br>')}</p><p>Dividimos cada total de acertos por 90 e a redação por 20. Multiplicamos cada fração pelo peso mostrado acima e somamos sem arredondar as parcelas.</p></details><small>${m==='old'?'Fórmula comunitária histórica.':'O cálculo simplificado não aplica os pesos de cada área.'} A nota oficial pode ser diferente.</small>`}`;
 compare();root.scrollTop=0;find('#scoreBox').focus();
};
const q=find('#nQuery'),list=find('#nList');
q.oninput=()=>{
 const k=++seq,t=q.value.trim();clearTimeout(timeout);list.textContent='';find('#nCourse').hidden=true;find('#nTarget').value='';compare();
 if(t.length<2)return;
 list.textContent='Buscando cursos…';
 timeout=setTimeout(async()=>{
 try{
 let rows;
 if(host){
 const terms=norm(t).split(' ');await load();rows=data.filter(c=>terms.every(v=>c.terms.includes(v))).map(c=>({curso:c.course,local:c.uni+' · '+c.city,turno:c.turn,url:'/ofertas/2026/'+c.id,vagas:c.seats,primeira:c.num})).slice(0,8)
 }else{
 const response=await fetch('/api/catalogo',{method:'POST',body:new URLSearchParams({q:t,detalhes:'vagas'})});if(!response.ok)throw Error();rows=(await response.json()).itens;
 }
 if(k!==seq)return;
 list.textContent=rows.length?'':'Tente só o nome do curso ou a cidade.';
 for(const c of rows){
 const b=document.createElement('button');b.type='button';b.textContent=c.curso+' · '+c.local+' · '+c.turno;
 b.onclick=()=>{
 find('#nTitle').textContent=b.textContent;list.textContent='';find('#nCourse').hidden=false;
 find('#nDetails').textContent='Ainda não temos uma nota de corte confirmada para este curso, turno e grupo. '+(c.vagas?'Para 2027, foram '+c.primeira+' primeiras opções para '+c.vagas+' vagas. ':'')+'A procura não indica a nota necessária. Se tiver uma referência do mesmo grupo e chamada, use como meta abaixo.';
 find('#nLink').href=host+c.url;find('#nCourse').scrollIntoView({block:'nearest'});
 };list.append(b)
 }
 }catch{if(k===seq)list.textContent='A busca falhou. Edite o nome para tentar outra vez.'}
 },150)
};
})();
