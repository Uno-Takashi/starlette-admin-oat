// The parts of the shell that Tabler's script does not know: sidebar, colour scheme, password field.
(() => {
  const root = document.documentElement;
  const layout = document.querySelector('[data-sidebar-layout]');
  const toggle = document.querySelector('[data-sidebar-toggle]');
  const narrow = matchMedia('(width <= 768px)');

  // In Oat's "always" layout the attribute opens the sidebar on a phone and closes it on a wide window.
  if (layout && toggle) {
    const isVisible = () => layout.hasAttribute('data-sidebar-open') === narrow.matches;
    const update = () => toggle.setAttribute('aria-expanded', isVisible());
    const reset = () => {
      layout.toggleAttribute('data-sidebar-open', !narrow.matches && root.dataset.sidebar === 'closed');
      update();
    };

    reset();
    requestAnimationFrame(() => root.setAttribute('data-ready', ''));
    narrow.addEventListener('change', reset);
    toggle.addEventListener('click', () => {
      layout.toggleAttribute('data-sidebar-open');
      update();
      if (narrow.matches) return;
      root.dataset.sidebar = isVisible() ? 'open' : 'closed';
      try {
        localStorage.setItem('starlette-admin-oat.sidebar', root.dataset.sidebar);
      } catch {
        // Then the state lasts until the next page.
      }
    });
    const close = () => {
      if (!narrow.matches || !isVisible()) return false;
      layout.removeAttribute('data-sidebar-open');
      update();
      return true;
    };
    document.addEventListener('click', (event) => {
      if (!event.target.closest('[data-sidebar], [data-sidebar-toggle]')) close();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && close()) toggle.focus();
    });
  }

  const choices = document.querySelectorAll('[data-theme-choice]');
  const mark = () => {
    for (const choice of choices) {
      choice.setAttribute('aria-pressed', choice.dataset.themeChoice === root.dataset.theme);
    }
  };
  for (const choice of choices) {
    choice.addEventListener('click', () => {
      dispatchEvent(new CustomEvent('starlette-admin-oat:theme', { detail: choice.dataset.themeChoice }));
      mark();
    });
  }
  mark();

  for (const button of document.querySelectorAll('[data-password-toggle]')) {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.getAttribute('aria-controls'));
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      button.setAttribute('aria-pressed', show);
    });
  }
})();

// The text in TinyMCE is a page of its own, out of reach of the stylesheets: it gets the colours of its frame.
addEventListener('DOMContentLoaded', () => {
  if (!window.tinymce) return;
  const paint = (editor) => {
    // A new element has the new colours at once. The frame itself may still be in a transition.
    const area = editor.getContainer().querySelector('.tox-edit-area');
    const sample = area.cloneNode();
    area.after(sample);
    const { color, backgroundColor } = getComputedStyle(sample);
    Object.assign(editor.getBody().style, { color, backgroundColor });
    editor.getDoc().documentElement.style.colorScheme = document.documentElement.dataset.bsTheme;
    sample.remove();
  };
  const watch = (editor) => (editor.initialized ? paint(editor) : editor.on('init', () => paint(editor)));
  tinymce.get().forEach(watch);
  tinymce.on('AddEditor', ({ editor }) => watch(editor));
  const repaint = () => tinymce.get().filter((editor) => editor.initialized).forEach(paint);
  new MutationObserver(repaint).observe(document.documentElement, { attributeFilter: ['data-bs-theme'] });
});
