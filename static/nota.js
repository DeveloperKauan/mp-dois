// O servidor faz a mesma conta com e sem JavaScript.
(() => {
  const main = document.querySelector('main.sim');
  if (!main || !window.fetch || !window.SubmitEvent || !('submitter' in SubmitEvent.prototype)) return;
  function courseButton(item, formId) {
    const option = document.createElement('button');
    option.className = 'opcao';
    option.name = 'curso';
    option.value = item.id;
    if (formId) option.setAttribute('form', formId);
    const label = document.createElement('span');
    const detail = document.createElement('small');
    detail.textContent = item.local + ' · ' + item.turno;
    label.append(item.curso, detail);
    option.append(label);
    return option;
  }

  let savedRequest;
  window.addEventListener('mp-salvos', async ({detail}) => {
    savedRequest?.abort();
    const panel = main.querySelector('#meusCursos');
    if (!panel) return;
    panel.hidden = true;
    const active = main.querySelector('[data-save]')?.dataset.save;
    const ids = detail.filter(id => id !== active);
    if (!ids.length) return;
    savedRequest = new AbortController();
    const {signal} = savedRequest;
    try {
      const body = new URLSearchParams(ids.map(id => ['id', id]));
      const response = await fetch('/api/catalogo', {method:'POST', body, signal});
      if (!response.ok) return;
      const {itens} = await response.json();
      if (signal.aborted || !panel.isConnected) return;
      panel.querySelector('div').replaceChildren(...itens.map(item => courseButton(item)));
      panel.hidden = !itens.length;
    } catch { /* Busca manual permanece disponível. */ }
  });

  let timer, pending;
  function closeSuggestions() {
    clearTimeout(timer);
    pending?.abort();
    const list = main.querySelector('#sugestoesCurso');
    if (list) list.hidden = true;
  }
  main.addEventListener('input', event => {
    const field = event.target;
    field.setCustomValidity('');
    if (!field.matches('#buscarCurso [name=q]')) return;
    closeSuggestions();
    const q = field.value.trim();
    if (q.length < 2) return;
    const list = main.querySelector('#sugestoesCurso');
    timer = setTimeout(async () => {
      pending = new AbortController();
      const {signal} = pending;
      try {
        const response = await fetch('/api/catalogo', {
          method:'POST', body:new URLSearchParams({q}), signal
        });
        if (!response.ok) return;
        const {itens} = await response.json();
        if (signal.aborted || !field.isConnected) return;
        list.replaceChildren();
        list.append(...itens.map(item => courseButton(item, 'buscarCurso')));
        list.hidden = !itens.length;
      } catch { /* O formulário continua disponível. */ }
    }, 180);
  });
  main.addEventListener('keydown', event => {
    const list = main.querySelector('#sugestoesCurso');
    if (!list || list.hidden) return;
    const field = main.querySelector('#buscarCurso input[type=search]');
    const option = event.target.closest('#sugestoesCurso button');
    if (event.target !== field && !option) return;
    if (event.key === 'Escape') { event.preventDefault(); closeSuggestions(); field.focus(); }
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      const next = event.key === 'ArrowDown' ? option?.nextElementSibling || list.firstElementChild :
        option ? option.previousElementSibling || field : list.lastElementChild;
      next.focus();
    }
  });
  main.addEventListener('submit', async event => {
    event.preventDefault();
    if (main.hasAttribute('aria-busy')) return;
    const form = event.target;
    closeSuggestions();
    const button = event.submitter;
    for (const input of form.querySelectorAll('input[inputmode]')) {
      const integer = input.inputMode === 'numeric';
      const limit = integer ? 90 : input.name === 'red' ? 20 : 100;
      const value = input.value.trim().replace(',', '.');
      if (!/^\d+(?:[.]\d+)?$/.test(value) || Number(value) > limit ||
          (integer && !Number.isInteger(Number(value)))) {
        input.setCustomValidity('Digite ' + (integer ? 'um número inteiro' : 'uma nota') + ' de 0 a ' + limit + '.');
        input.reportValidity();
        return;
      }
    }
    const values = new URLSearchParams(new FormData(form));
    if (button?.name) values.set(button.name, button.value);
    const hash = form.hasAttribute('action') ? new URL(form.action).hash : '';
    const draft = main.querySelector('#meta input[name=meta]')?.value;
    const query = main.querySelector('#buscarCurso input[type=search]')?.value;
    main.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(form.action, {method:'POST', body:values});
      if (!response.ok) throw new Error();
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = doc.querySelector('main.sim');
      if (!next) throw new Error();
      main.replaceChildren(...next.childNodes);
      // Mudar o grupo não deve apagar o que o estudante está digitando.
      for (const [name, value] of [['q', query], ['meta', draft]]) {
        const field = main.querySelector('input:not([type=hidden])[name=' + name + ']');
        if (field && value !== undefined && !form.querySelector('input:not([type=hidden])[name=' + name + ']')) {
          field.value = value;
        }
      }
      window.dispatchEvent(new Event('mp-simulacao'));
      const target = main.querySelector('[role="alert"]') ||
        (hash && main.querySelector(hash)) || main;
      target.tabIndex = -1;
      target.focus({preventScroll:true});
      const {top} = target.getBoundingClientRect();
      // Evita atravessar a página inteira ao trocar de etapa ou filtrar as vagas.
      const smooth = Math.abs(top) < innerHeight && matchMedia('(prefers-reduced-motion: no-preference)').matches;
      target.scrollIntoView({block:'start', behavior:smooth ? 'smooth' : 'instant'});
    } catch {
      if (!form.querySelector('[role="alert"]')) {
        const warning = document.createElement('p');
        warning.setAttribute('role', 'alert');
        warning.textContent = 'Não foi possível atualizar. Confira a conexão e tente de novo.';
        form.append(warning);
      }
    } finally {
      main.removeAttribute('aria-busy');
    }
  });
})();
