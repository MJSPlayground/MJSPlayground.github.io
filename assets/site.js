(() => {
  const root = document.documentElement;
  const button = document.querySelector('[data-theme-toggle]');
  const preferred = () => matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  let stored = null;
  try { stored = localStorage.getItem('mjs-theme'); } catch {}
  if (stored === 'light' || stored === 'dark') root.dataset.theme = stored;
  function label() {
    if (!button) return;
    const dark = (root.dataset.theme || preferred()) === 'dark';
    const en = root.lang === 'en';
    button.textContent = dark ? '☀' : '☾';
    button.setAttribute('aria-label', dark ? (en ? 'Switch to light theme' : 'Activar tema claro') : (en ? 'Switch to dark theme' : 'Activar tema oscuro'));
    button.title = button.getAttribute('aria-label');
  }
  if (button) {
    button.hidden = false;
    label();
    button.addEventListener('click', () => {
      root.dataset.theme = (root.dataset.theme || preferred()) === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('mjs-theme', root.dataset.theme); } catch {}
      label();
    });
  }
  const media = matchMedia('(prefers-color-scheme: dark)');
  if (media.addEventListener) media.addEventListener('change', label);
})();
