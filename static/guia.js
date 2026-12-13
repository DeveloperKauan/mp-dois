// A navegação por formulário funciona também sem JavaScript.
(() => {
  const $ = s => document.querySelector(s);
  const busca = $('#busca');
  const chave = 'mp.favoritos.2026.v1';
  const ficha = $('#ficha');
  const aviso = document.createElement('div');
  aviso.className = 'avisar';
  aviso.hidden = true;
  aviso.setAttribute('role','status');
  let tempo, origem, pedido;
  function informar(msg, link=false) {
    clearTimeout(tempo);
    (ficha?.open ? ficha : document.body).append(aviso);
    aviso.textContent = msg;
    if(link){
      const a = document.createElement('a');
      a.href = '/salvos';
      a.textContent = 'Ver salvos →';
      aviso.append(a);
    }
    aviso.hidden = false;
    tempo = setTimeout(()=> aviso.hidden = true, 3800);
  }
  function lista() {
    try {
      const ids = JSON.parse(localStorage.getItem(chave));
      if(Array.isArray(ids)) return [...new Set(ids.filter(i=>typeof i==='string' && /^[a-f0-9]{16}$/.test(i)))].slice(0,24);
    } catch {}
    return [];
  }
  function atualizar(){
    const ids = lista();
    const link = '/salvos' + (ids.length ? '?ids=' + ids.join(',') : '');
    $('.guardados').href = link;
    if(location.pathname==='/salvos' && !location.search && ids.length) location.replace(link);
    for(const b of document.querySelectorAll('[data-save]')){
      const salvo = ids.includes(b.dataset.save);
      b.hidden = false;
      b.setAttribute('aria-pressed', salvo);
      b.title = salvo ? 'Remover dos salvos' : 'Salvar curso';
    }
    dispatchEvent(new CustomEvent('mp-salvos', {detail:ids}));
  }
  atualizar();
  window.addEventListener('pageshow',atualizar);
  window.addEventListener('mp-simulacao',atualizar);
  window.addEventListener('storage',e=>{
    if(location.pathname==='/salvos' && (!e.key || e.key===chave)) location.replace('/salvos');
    else atualizar();
  });
  document.addEventListener('click',e=>{
    const b = e.target.closest('[data-save]');
    if(!b) return;
    const ids=lista(), id=b.dataset.save, salvo=ids.includes(id);
    if (!salvo && ids.length>=24) return informar('Remova um dos 24 cursos para salvar outro.',true);
    try {
      localStorage.setItem(chave,JSON.stringify(salvo ? ids.filter(i=>i!==id) : [id,...ids]));
    } catch { return informar('Este navegador bloqueou o armazenamento.'); }
    atualizar();
    if(location.pathname==='/salvos') location.replace($('.guardados').href);
    else informar(salvo?'Curso removido.':'Curso salvo!',!salvo);
  });
  if (!busca) return;
  const campo=busca.querySelector('input');
  const opcoes=$('#sugestao');
  let cursor=-1, espera, consulta;
  function fechar(){
    clearTimeout(espera);
    consulta?.abort();
    cursor=-1;
    opcoes.hidden=true;
    campo.setAttribute('aria-expanded','false');
    campo.removeAttribute('aria-activedescendant');
  }
  campo.setAttribute('role','combobox');
  campo.setAttribute('aria-controls','sugestao');
  campo.setAttribute('aria-autocomplete','list');
  fechar();
  campo.addEventListener('input',()=>{
    fechar();
    const q=campo.value.trim();
    if(q.length<2 || $('[name=uni]').value || $('[name=turno]').value) return;
    espera=setTimeout(async()=>{
      consulta=new AbortController();
      const {signal}=consulta;
      try {
        const r=await fetch('/api/catalogo',{method:'POST',body:new URLSearchParams({q}),signal,referrerPolicy:'no-referrer'});
        const {itens}=await r.json();
        if(signal.aborted || document.activeElement!==campo) return;
        opcoes.replaceChildren();
        for(const item of itens.slice(0,5)){
          const a=document.createElement('a');
          a.id='op-'+item.id;
          a.href='/?'+new URLSearchParams({q,curso:item.id})+'#cursos';
          a.textContent=item.curso;
          a.setAttribute('role','option');
          a.tabIndex=-1;
          a.dataset.ficha='';
          const sub=document.createElement('small');
          sub.textContent=item.local+' · '+item.turno;
          a.append(sub);
          opcoes.append(a);
        }
        opcoes.hidden=!itens.length;
        campo.setAttribute('aria-expanded',!!itens.length);
      }catch { /* O formulário continua disponível. */ }
    },170);
  });
  campo.addEventListener('keydown',e=>{
    if(e.key==='Tab') return fechar();
    if(opcoes.hidden) return;
    if(e.key==='Escape'){ e.preventDefault(); return fechar(); }
    if(e.key==='Enter' && cursor>=0){ e.preventDefault();return opcoes.children[cursor].click(); }
    if(!['ArrowDown','ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    const n=opcoes.children.length;
    cursor=(cursor+(e.key==='ArrowDown'?1:cursor<0?0:-1)+n)%n;
    for(const el of opcoes.children) el.setAttribute('aria-selected',el===opcoes.children[cursor]);
    campo.setAttribute('aria-activedescendant',opcoes.children[cursor].id);
    opcoes.children[cursor].scrollIntoView({block:'nearest'});
  });
  busca.addEventListener('submit',fechar);
  document.addEventListener('change',e=>{if(e.target.matches('.filtros select')) busca.requestSubmit();});
  function mostrar(){
    if(!ficha.querySelector('.fechar')) return;
    ficha.removeAttribute('open');
    ficha.showModal();
    ficha.scrollTop=0;
  }
  function voltar(){
    if(origem) history.back();
    else location.assign(ficha.querySelector('.fechar').href);
  }
  mostrar();
  ficha.addEventListener('cancel',e=>{e.preventDefault();voltar();});
  ficha.addEventListener('click',e=>{
    if(e.target!==ficha) return;
    const r=ficha.getBoundingClientRect();
    if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) voltar();
  });
  window.addEventListener('popstate',()=>{
    pedido?.abort();
    if(origem && location.href===origem.url){
      ficha.close();
      ficha.replaceChildren();
      origem.foco.focus({preventScroll:true});
      window.scrollTo(0,origem.y);
      origem=null;
    } else if(new URL(location.href).searchParams.has('curso') || ficha.open) location.reload();
  });
  document.addEventListener('click', async e=>{
    const link=e.target.closest('[data-ficha],.fechar');
    if(!busca.contains(e.target) || link) fechar();
    if(!link || e.ctrlKey || e.shiftKey || e.altKey || e.metaKey) return;
    e.preventDefault();
    if(link.matches('.fechar')) return voltar();
    pedido?.abort();
    pedido=new AbortController();
    const {signal}=pedido;
    link.setAttribute('aria-busy','true');
    const timer=setTimeout(()=>informar('Abrindo curso…'),400);
    try{
      const resposta=await fetch(link.href,{signal});
      if(!resposta.ok) throw Error();
      const doc=new DOMParser().parseFromString(await resposta.text(),'text/html');
      if(signal.aborted) return;
      origem={url:location.href,y:scrollY,foco:busca.contains(link)?campo:link};
      ficha.replaceChildren(...doc.querySelector('#ficha').childNodes);
      history.pushState({},'',link.href);
      mostrar();
      atualizar();
    } catch {
      if(!signal.aborted) location.assign(link.href);
    } finally {
      clearTimeout(timer);
      aviso.hidden=true;
      link.removeAttribute('aria-busy');
    }
  });
})();
(() => {
  const campo = document.querySelector('#local');
  if(!campo) return;
  const faixas = JSON.parse(document.querySelector('#faixas').textContent);
  const barras = document.querySelectorAll('#boletins progress');
  function mostrar() {
    const v = campo.value.trim().replace(',', '.');
    const n = /^\d{1,3}([.]\d+)?$/.test(v) ? Number(v) : NaN;
    const f = faixas.find(f=> n>=f.de && (n<f.ate || n===100 && f.ate===100));
    barras.forEach((b,i)=>b.previousElementSibling.classList.toggle('atual',f===faixas[i]));
    document.querySelector('#faixa').textContent = !v ? '' : f ? f.n+' relatos na mesma faixa da sua nota.' : 'Use uma nota entre 0 e 100.';
  }
  campo.oninput=mostrar;
  window.addEventListener('pagehide',()=>{campo.value='';mostrar();});
})();
(() => {
  const filtro = document.querySelector('#localizador');
  if (!filtro) return;
  filtro.hidden=false;
  const campo=filtro.querySelector('input');
  const normal = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  function filtrar(){
    const termos=normal(campo.value.trim()).split(/\s+/);
    document.querySelectorAll('.grupos section').forEach(g=>{
      for(const a of g.querySelectorAll('a')){
        const alvo=normal(a.textContent+' '+a.dataset.tags+' '+g.querySelector('h2').textContent);
        a.hidden=!termos.every(t=>alvo.includes(t));
      }
      g.hidden=!g.querySelector('a:not([hidden])');
    });
    document.querySelector('#nada').hidden=!!document.querySelector('.grupos a:not([hidden])');
  }
  campo.oninput=filtrar;
  campo.onkeydown=e=>{
    if(e.key==='Enter')document.querySelector('.grupos a:not([hidden])')?.click();
  };
  window.addEventListener('pageshow',filtrar);
})();
