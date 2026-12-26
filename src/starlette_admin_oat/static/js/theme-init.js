// Runs before the page is drawn: colour scheme and state of the sidebar. From django-starlette-admin-oat.
(() => {
  const root = document.documentElement;
  const prefersDark = matchMedia('(prefers-color-scheme: dark)');
  const read = (key) => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };

  const apply = () => {
    const choice = root.dataset.forcedTheme || read('starlette-admin-oat.theme') || 'auto';
    const dark = choice === 'dark' || (choice !== 'light' && prefersDark.matches);
    root.dataset.theme = choice;
    root.classList.toggle('dark', dark);
    // For core scripts and for stylesheets that are written for Bootstrap.
    root.dataset.bsTheme = dark ? 'dark' : 'light';
  };

  apply();
  prefersDark.addEventListener('change', apply);
  addEventListener('storage', (event) => {
    if (event.key === 'starlette-admin-oat.theme') apply();
  });
  addEventListener('starlette-admin-oat:theme', (event) => {
    try {
      localStorage.setItem('starlette-admin-oat.theme', event.detail);
    } catch {
      // Private windows may refuse; the choice then lasts until the next page.
    }
    apply();
  });

  if (read('starlette-admin-oat.sidebar') === 'closed') root.dataset.sidebar = 'closed';
})();
