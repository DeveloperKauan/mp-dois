(() => {
  const $ = s => document.querySelector(s);
  const key = 'mp.favoritos.2026.v1';
  const salvos = () => {
    try {
      const data = JSON.parse(localStorage.getItem(key));
      return Array.isArray(data) ? [...new Set(data.filter(id => /^[a-f0-9]{16}$/.test(id)))].slice(0,24) : [];
    } catch { return []; }
  };
  function pintar() {
    const ids = salvos();
    $('#count').hidden = !ids.length;
    $('#count').textContent = ids.length;
    const destino = '/salvos' + (ids.length ? '?ids=' + ids.join(',') : '');
    $('nav a[href^="/salvos"]').href = destino;
    if (location.pathname === '/salvos' && !location.search && ids.length) location.replace(destino);
    document.querySelectorAll('[data-save]').forEach(b => {
      b.hidden = false;
      const sim = ids.includes(b.dataset.save);
      b.setAttribute('aria-pressed', sim);
      b.title = sim ? 'Remover dos salvos' : 'Salvar curso';
    });
  }
  pintar();
  window.addEventListener('storage', pintar);
  window.addEventListener('pageshow', pintar);
  let controle, origem, posicao;
  const modal = $('#ficha');
  function mostrar() {
    if (!modal || !modal.querySelector('.fechar')) return;
    modal.removeAttribute('open');
    modal.showModal();
    modal.scrollTop = 0;
  }
  mostrar();
  function voltar() {
    if (origem) history.back();
    else location.assign($('.fechar').href);
  }
  modal?.addEventListener('cancel', e => { e.preventDefault(); voltar(); });
  modal?.addEventListener('click', e => {
    if (e.target === modal) {
      const r = modal.getBoundingClientRect();
      if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) voltar();
    }
  });
  window.addEventListener('popstate', () => {
    if (!modal) return;
    controle?.abort();
    if (origem && location.href === origem) {
      modal.close();
      modal.replaceChildren();
      origem = null;
      window.scrollTo(0,posicao);
    } else location.reload();
  });
  async function abrir(url, ficha=false) {
    controle?.abort();
    controle = new AbortController();
    const sinal = controle.signal;
    const secao = $('#cursos');
    secao.setAttribute('aria-busy','true');
    try {
      const r = await fetch(url,{signal:sinal});
      if (!r.ok) throw Error();
      const doc = new DOMParser().parseFromString(await r.text(),'text/html');
      if(sinal.aborted) return;
      if (ficha) {
        origem = location.href;
        posicao = scrollY;
        modal.replaceChildren(...doc.querySelector('#ficha').childNodes);
        history.pushState({},'',url);
        mostrar();
      } else {
        secao.replaceWith(doc.querySelector('#cursos'));
        $('#busca input').value = doc.querySelector('#busca input').value;
        history.pushState({},'',url);
        $('#cursos').scrollIntoView();
        const h = $('#cursos h2');
        h.tabIndex=-1;
        h.focus({preventScroll:true});
      }
      pintar();
    } catch(e) {
      if (!sinal.aborted) location.assign(url);
    } finally { if (!sinal.aborted) secao.removeAttribute('aria-busy'); }
  }
  document.addEventListener('click',e=>{
    const btn=e.target.closest('[data-save]');
    if(btn){
      const id=btn.dataset.save, ids=salvos();
      if(!ids.includes(id) && ids.length>=24) return alert('Remova um dos 24 cursos salvos para adicionar outro.');
      try { localStorage.setItem(key,JSON.stringify(ids.includes(id)?ids.filter(i=>i!==id):[id,...ids])); }
      catch {return alert('Este navegador não permite salvar cursos.');}
      pintar();
      if(location.pathname==='/salvos') location.replace($('nav a[href^="/salvos"]').href);
      return;
    }
    if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey) return;
    const link=e.target.closest('[data-filtro],[data-ficha],.fechar');
    if(!link) return;
    e.preventDefault();
    if(link.matches('.fechar')) voltar();
    else if(link.matches('.chips a')) {
      $('[name=uni]').value=new URL(link.href).searchParams.get('uni') || '';
      $('#busca').requestSubmit();
    } else abrir(link.href,link.hasAttribute('data-ficha'));
  });
  document.addEventListener('change',e=>{
    if(e.target.matches('.filtros select')) $('#busca').requestSubmit();
  });
  $('#busca')?.addEventListener('submit',e=>{
    e.preventDefault();
    const params=new URLSearchParams(new FormData(e.target));
    for(const [k,v] of [...params]) if(!v || (k==='ordem' && v==='0')) params.delete(k);
    abrir('/'+(params.size?'?'+params:'')+'#cursos');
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
