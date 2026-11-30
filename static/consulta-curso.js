const consulta = document.getElementById('consulta-cursos');
consulta.addEventListener('submit', async event => {
    const form = event.target;
    if (!form.classList.contains('curso-form') || !window.fetch) return;
    event.preventDefault();
    const painel = form.closest('details');
    const texto = painel.querySelector('.curso-mensagem');
    const resultado = painel.querySelector('.curso-devolutiva');
    const botao = form.querySelector('button');
    if (botao.disabled) return;
    const valores = new FormData(form);
    botao.disabled = true;
    resultado.replaceChildren();
    texto.textContent = 'Conferindo…';
    try {
        const resposta = await fetch(form.action, {
            method: 'POST', body: valores, cache: 'no-store',
            headers: {'X-Meu-Provao': 'retorno'}
        });
        if (!resposta.ok || resposta.redirected) throw new Error();
        const pagina = new DOMParser().parseFromString(await resposta.text(), 'text/html');
        const devolutiva = pagina.querySelector('[data-retorno]');
        if (!devolutiva) throw new Error();
        resultado.replaceChildren(devolutiva);
        texto.textContent = '';
        if (painel.open && (form.contains(document.activeElement) || document.activeElement === document.body)) {
            devolutiva.querySelector('.retorno-painel')?.focus();
        }
    } catch {
        texto.textContent = 'A comparação não carregou. Tente de novo ou abra o nome do curso para conferir na ficha.';
    } finally {
        botao.disabled = false;
    }
});
