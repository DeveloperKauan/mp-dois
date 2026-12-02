(() => {
    const busca = document.querySelector('[data-busca-enter]');
    const buscarCursos = document.querySelector('[data-busca-acao]');
    if (busca?.form && buscarCursos?.form === busca.form) {
        busca.addEventListener('keydown', (event) => {
            if (event.key === 'Enter' && !event.isComposing) {
                event.preventDefault();
                busca.form.requestSubmit(buscarCursos);
            }
        });
    }

    const form = document.querySelector('[data-planejamento]');
    const retomar = document.querySelector('[data-retomar]');
    const status = document.querySelector('[data-storage-status]');
    if (!form || !retomar) return;

    const key = 'meu-provao.cenario.v1';
    const url = new URL(location.href);
    try {
        if (url.searchParams.get('limpar') === '1') {
            localStorage.removeItem(key);
            url.searchParams.delete('limpar');
            history.replaceState(null, '', url);
            return;
        }
        if (form.dataset.submetido === 'sim') {
            if (form.dataset.valido === 'nao') return;
            const valores = Object.entries(JSON.parse(form.dataset.estado)).filter(([campo]) => campo !== "voltou_catalogo");
            if (valores.some(([campo, valor]) => ['p1', 'p2', 'p3', 'red', 'meta', 'meta_pessoal_iii', 'pratica_redacao', 'q'].includes(campo) && valor)) {
                localStorage.setItem(key, JSON.stringify({versao: form.dataset.versao, valores}));
                status.textContent = 'Cenário salvo neste navegador. Use “Limpar cenário” se o aparelho for compartilhado.';
                status.hidden = false;
            } else {
                localStorage.removeItem(key);
            }
            return;
        }
        const salvo = JSON.parse(localStorage.getItem(key) || 'null');
        if (!salvo || !Array.isArray(salvo.valores)) return;

        // Uma meta vinculada à referência antiga não se transforma em meta pessoal.
        const referenciaAntiga = salvo.versao !== form.dataset.versao && salvo.valores.some(([campo]) => campo === 'referencia');
        const valores = salvo.valores.filter(([campo]) =>
            !(referenciaAntiga && (campo === 'referencia' || campo === 'meta')));
        // A retomada é explícita: não exibir nem inserir acertos salvos no
        // formulário em uma visita nova ou na troca de trajetória.
        retomar.addEventListener('submit', () => {
            for (const [campo, valor] of valores) {
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = campo;
                input.value = valor;
                retomar.append(input);
            }
        }, { once: true });
        const botao = document.createElement('button');
        botao.type = 'submit';
        botao.className = 'plan-secundario';
        botao.textContent = 'Retomar cenário salvo neste aparelho';
        retomar.append(botao);
        retomar.hidden = false;
    } catch {
        status.textContent = 'A retomada pelo aparelho está indisponível. Você pode continuar nesta página.';
        status.hidden = false;
    }
})();
