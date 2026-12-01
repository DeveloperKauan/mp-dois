const filtro = document.getElementById('reduzirLista');
const lista = document.querySelector('select[name=oferta]');
const statusLista = document.getElementById('estadoLista');
const normalizar = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const [inicio, ...opcoes] = [...lista.options];
const indice = opcoes.map(opcao => [opcao, normalizar(opcao.text)]);
document.getElementById('filtroLista').hidden = false;
filtro.addEventListener('input', () => {
    const termos = normalizar(filtro.value).trim().split(/\s+/);
    const atual = lista.value;
    const encontradas = indice.filter(([, texto]) => termos.every(t => texto.includes(t)));
    const opcoesDaBusca = encontradas.map(([opcao]) => opcao);
    const selecionada = atual && indice.find(([opcao]) => opcao.value === atual)?.[0];
    if (selecionada && !opcoesDaBusca.includes(selecionada)) opcoesDaBusca.unshift(selecionada);
    lista.replaceChildren(inicio, ...opcoesDaBusca);
    lista.value = atual;
    statusLista.hidden = !filtro.value.trim();
    statusLista.textContent = encontradas.length ? `Ofertas encontradas: ${encontradas.length}. Escolha uma na lista.` : 'Nenhuma oferta bate com a busca. Apague o texto ou tente só o nome do curso.';
});
