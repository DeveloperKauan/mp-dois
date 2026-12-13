// Contagens opcionais por ponto de entrada. Nunca enviar notas, cursos ou URLs.
(() => {
    const chave = 'meu-provao.monitoria.origem';
    let origem = 'home';
    const convite = document.querySelector('#monitoria');
    function registrar(evento, origem) {
        navigator.sendBeacon?.('/eventos/monitoria', new URLSearchParams({evento, origem}));
    }
    try {
        if (location.hash === '#monitoria') origem = sessionStorage.getItem(chave) || 'home';
        sessionStorage.removeItem(chave);
    } catch {
        // O convite continua acessível quando o armazenamento está desabilitado.
    }

    // O simulador substitui o resultado sem recarregar a página.
    document.addEventListener('click', event => {
        const link = event.target.closest('[data-grupo-monitoria], [data-origem-monitoria]');
        if (!link) return;
        const canal = link.dataset.origemMonitoria || origem;
        if (link.hasAttribute('data-grupo-monitoria')) {
            registrar('grupo_aberto', canal);
        } else if (!convite) {
            try { sessionStorage.setItem(chave, canal); } catch {}
        } else {
            origem = canal;
        }
    });
    if (!('IntersectionObserver' in window)) return;
    const vistos = new Set();
    const observador = new IntersectionObserver(itens => {
        for (const {target, intersectionRatio} of itens) {
            if (intersectionRatio < .35) continue;
            const canal = target.dataset.origemMonitoria || origem;
            if (!vistos.has(canal)) registrar('convite_visto', canal);
            vistos.add(canal);
            observador.unobserve(target);
        }
    }, {threshold:.35});
    function observar() {
        observador.disconnect();
        document.querySelectorAll('[data-grupo-monitoria]').forEach(link => {
            if (!vistos.has(link.dataset.origemMonitoria || origem)) observador.observe(link);
        });
    }
    observar();
    window.addEventListener('mp-simulacao', observar);
})();
