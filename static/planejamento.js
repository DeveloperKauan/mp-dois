(() => {
    const form = document.querySelector('[data-planejamento]');
    const busca = document.getElementById('busca-cenario');
    if (busca && form?.id === 'cenario') {
        // O POST nativo funciona sem script; com script, inclui edições ainda não calculadas.
        busca.addEventListener('submit', (event) => {
            if (!form.reportValidity()) event.preventDefault();
        });
        busca.addEventListener('formdata', (event) => {
            for (const [campo, valor] of new FormData(form)) {
                if (campo !== 'q' && campo !== 'nova_coorte') event.formData.set(campo, valor);
            }
        });
        form.addEventListener('formdata', (event) => {
            event.formData.set('q', busca.elements.namedItem('q').value);
        });
    }

    const retomar = document.querySelector('[data-retomar]');
    const status = document.querySelector('[data-storage-status]');
    if (!form || !retomar) return;

    const key = 'meu-provao.cenario.v1';
    const url = new URL(location.href);
    try {
        if (form !== retomar && url.searchParams.get('limpar') === '1') {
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
        const permitidos = new Set(retomar.dataset.campos.split(' '));
        function camposSalvos() {
            try {
                const salvo = JSON.parse(localStorage.getItem(key));
                if (!Array.isArray(salvo?.valores) || salvo.valores.length > permitidos.size) return [];
                const campos = new Map();
                for (const item of salvo.valores) {
                    if (!Array.isArray(item) || item.length !== 2) return [];
                    const [nome, valor] = item;
                    if (!permitidos.has(nome) || campos.has(nome) || typeof valor !== 'string' || valor.length > 160) return [];
                    campos.set(nome, valor);
                }
                if (!campos.has('coorte')) return [];
                if (salvo.versao !== form.dataset.versao && campos.has('referencia')) {
                    campos.delete('referencia');
                    campos.delete('meta');
                }
                return [...campos];
            } catch { return []; }
        }
        // Reconsultar na retomada para respeitar uma exclusão em outra aba.
        // Os acertos só vão para o corpo do POST após a ação do estudante.
        const atualizar = () => { retomar.hidden = !camposSalvos().length; };
        retomar.addEventListener('submit', e => {
            atualizar();
            if (retomar.hidden) e.preventDefault();
        });
        retomar.addEventListener('formdata', e => {
            for (const [nome, valor] of camposSalvos()) e.formData.set(nome, valor);
        });
        window.addEventListener('pageshow', atualizar);
        window.addEventListener('storage', e => { if (!e.key || e.key === key) atualizar(); });
        const botao = document.createElement('button');
        botao.type = 'submit';
        botao.className = 'plan-secundario';
        botao.textContent = 'Retomar cenário salvo neste aparelho';
        retomar.append(botao);
        atualizar();
    } catch {
        status.textContent = 'A retomada pelo aparelho está indisponível. Você pode continuar nesta página.';
        status.hidden = false;
    }
})();

// Diferenciar ausência de resultado de zero acertos.
(() => {
  const etapa = document.querySelector('.passos-preenchidos');
  if (!etapa) return;
  const campos = [...document.querySelectorAll('.plan-etapas input[id^="p"]')];
  if (campos.length < 2) return;
  function atualizar() {
    const total = campos.filter(el => el.value !== '' && el.validity.valid).length;
    etapa.textContent = total ? total + ' de ' + campos.length + ' etapas preenchidas' : 'Você pode começar com apenas uma etapa.';
    etapa.style.setProperty('--preenchido', (total / campos.length * 100) + '%');
    etapa.hidden = false;
  }
  campos.forEach(el => el.addEventListener('input', atualizar));
  window.addEventListener('pageshow', atualizar);
  atualizar();
})();
