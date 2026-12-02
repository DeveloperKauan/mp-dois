(() => {
    const chave = 'meu-provao.monitoria.origem';
    let origem = 'home';
    const convite = document.querySelector('#monitoria');
    const registrar = (evento) => {
        navigator.sendBeacon?.('/eventos/monitoria', new URLSearchParams({evento, origem}));
    };
    try {
        if (location.hash === '#monitoria') {
            origem = sessionStorage.getItem(chave) || 'home';
        }
        sessionStorage.removeItem(chave);
    } catch {
        // O convite continua acessível quando o armazenamento está desabilitado.
    }
    document.querySelectorAll('[data-origem-monitoria]').forEach((link) => {
        link.addEventListener('click', () => {
            origem = link.dataset.origemMonitoria;
            if (!convite && !link.hasAttribute('data-grupo-monitoria')) {
                try { sessionStorage.setItem(chave, origem); } catch {}
            }
        });
    });
    if (convite?.querySelector('[data-grupo-monitoria]') && 'IntersectionObserver' in window) {
        const observar = new IntersectionObserver((itens) => {
            if (itens.some((item) => item.isIntersecting)) {
                registrar('convite_visto');
                observar.disconnect();
            }
        }, {threshold: .35});
        observar.observe(convite);
    }
    document.querySelectorAll('[data-grupo-monitoria]').forEach((link) => {
        link.addEventListener('click', () => registrar('grupo_aberto'));
    });
})();
