// O servidor faz a mesma conta com e sem JavaScript.
(() => {
  const main = document.querySelector('main.sim');
  if (!main || !window.fetch || !window.SubmitEvent || !('submitter' in SubmitEvent.prototype)) return;
  main.addEventListener('submit', async event => {
    event.preventDefault();
    if (main.hasAttribute('aria-busy')) return;
    const form = event.target;
    const button = event.submitter;
    const values = new URLSearchParams(new FormData(form));
    if (button?.name) values.set(button.name, button.value);
    const hash = new URL(form.action).hash;
    main.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(form.action, {method:'POST', body:values});
      if (!response.ok) throw new Error();
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = doc.querySelector('main.sim');
      if (!next) throw new Error();
      main.replaceChildren(...next.childNodes);
      window.dispatchEvent(new Event('mp-simulacao'));
      const target = main.querySelector('[role="alert"]') ||
        (hash && main.querySelector(hash)) || main;
      target.tabIndex = -1;
      target.focus({preventScroll:true});
      target.scrollIntoView({block:'start'});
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
