// Runs before the page is drawn: colour scheme and state of the sidebar.
(() => {
  const SCHEME = 'starlette-admin-oat.theme';
  const SIDEBAR = 'starlette-admin-oat.sidebar';
  const root = document.documentElement;
  const prefersDark = matchMedia('(prefers-color-scheme: dark)');
  // The choice, if the browser refuses to store it. It then lasts until the next page.
  let unsaved = null;
  let printing = false;

  const read = (key) => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };
  const saveScheme = (choice) => {
    try {
      localStorage.setItem(SCHEME, choice);
      unsaved = null;
    } catch {
      unsaved = choice;
    }
  };
  const applyScheme = () => {
    const choice = root.dataset.forcedTheme || unsaved || read(SCHEME) || 'auto';
    const dark = !printing && (choice === 'dark' || (choice !== 'light' && prefersDark.matches));
    root.dataset.theme = printing ? 'light' : choice;
    root.classList.toggle('dark', dark);
    // For core scripts and for stylesheets that are written for Bootstrap.
    root.dataset.bsTheme = dark ? 'dark' : 'light';
  };
  const applySidebar = () => {
    root.dataset.sidebar = read(SIDEBAR) || root.dataset.sidebar || 'open';
  };

  applyScheme();
  applySidebar();
  prefersDark.addEventListener('change', applyScheme);
  addEventListener('starlette-admin-oat:theme', (event) => {
    saveScheme(event.detail);
    applyScheme();
  });
  // Paper is white.
  for (const type of ['beforeprint', 'afterprint']) {
    addEventListener(type, () => {
      printing = type === 'beforeprint';
      applyScheme();
    });
  }
  // Another window
  addEventListener('storage', (event) => {
    if (event.key === SCHEME) applyScheme();
  });
  // Back to a page that the browser has kept
  addEventListener('pageshow', (event) => {
    if (!event.persisted) return;
    applyScheme();
    applySidebar();
  });
})();
