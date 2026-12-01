(() => {
    const botao = document.querySelector('[data-copiar-correcao]');
    const modelo = document.querySelector('#modelo-correcao');
    const status = document.querySelector('.or-copia-status');
    if (!botao || !modelo || !status || !navigator.clipboard?.writeText) return;
    botao.hidden = false;
    botao.addEventListener('click', async () => {
        try {
            await navigator.clipboard.writeText(modelo.value);
            status.textContent = 'Modelo copiado. Complete as informações na sua mensagem.';
        } catch {
            modelo.focus();
            modelo.select();
            status.textContent = 'Selecione e copie o modelo acima.';
        }
    });
})();
