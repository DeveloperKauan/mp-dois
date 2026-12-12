(() => {
  const menu = document.querySelector('.menu-mp');
  if (!menu) return;
  document.addEventListener('click', e => {
    if (!menu.contains(e.target) || e.target.closest('a')) menu.open = false;
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
  const count = document.querySelector('#count');
  function atualizar() {
    let ids;
    try { ids = JSON.parse(localStorage.getItem('mp.favoritos.2026.v1')); } catch {}
    const n = Array.isArray(ids) ? ids.length : 0;
    count.hidden = n === 0;
    count.textContent = n;
  }
  for (const event of ['pageshow','storage','mp-salvos']) window.addEventListener(event, atualizar);
})();
