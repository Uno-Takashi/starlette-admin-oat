// Makes static pages of the admin usable: answers what core's scripts ask the server.
// Loaded in the head, before the scripts of the page start.
(() => {
  const { answers, languages } = window.PREVIEW;
  const MISSING = '#static-preview';
  const TEXTS = {
    en: ['Static preview', 'This needs a server. It is not part of the preview.'],
    de: ['Statische Vorschau', 'Dafür ist ein Server nötig. Es gehört nicht zur Vorschau.'],
    fr: ['Aperçu statique', 'Ceci nécessite un serveur et ne fait pas partie de l’aperçu.'],
    pt: ['Pré-visualização estática', 'Isto precisa de um servidor. Não faz parte da pré-visualização.'],
    ru: ['Статический просмотр', 'Для этого нужен сервер. В просмотр это не входит.'],
    tr: ['Statik önizleme', 'Bunun için bir sunucu gerekir. Önizlemeye dahil değildir.'],
    zh: ['静态预览', '此操作需要服务器，预览中不包含。'],
    zh_Hant: ['靜態預覽', '此操作需要伺服器，預覽中不包含。'],
  };
  const [title, missing] = TEXTS[document.documentElement.lang] ?? TEXTS.en;
  // The folder of this language
  const folder = new URL('.', [...document.scripts].find((script) => script.src.endsWith('answers.js')).src);

  let bar;
  let status;
  let timer;
  const explain = () => {
    status.textContent = missing;
    // Shown again, to be above a dialog that was opened later.
    bar.hidePopover();
    bar.showPopover();
    clearTimeout(timer);
    timer = setTimeout(() => (status.textContent = ''), 4000);
  };
  document.addEventListener('DOMContentLoaded', () => {
    bar = document.createElement('aside');
    bar.popover = 'manual';
    bar.className = 'preview-bar';
    bar.ariaLabel = title;
    status = document.createElement('span');
    status.role = 'status';
    bar.append(title, status);
    document.body.append(bar);
    bar.showPopover();
  });

  // What is not there. On the window, so that it comes before the scripts of the page.
  const stop = (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
  };
  addEventListener(
    'click',
    (event) => {
      const item = event.target.closest?.('a');
      const language = item?.dataset.saLang;
      if (languages.includes(language)) {
        stop(event);
        location.assign(new URL(`../${language}/${location.href.slice(folder.href.length)}`, folder));
      } else if (item?.dataset.saTz || item?.getAttribute('href') === MISSING) {
        stop(event);
        explain();
      }
    },
    true,
  );
  addEventListener(
    'submit',
    (event) => {
      const next = event.target.getAttribute('action');
      // Core's scripts answer for the forms without an address: the dialogs and the editors in a list.
      if (!next) return;
      stop(event);
      if (next !== MISSING && next.endsWith('.html') && event.target.method === 'post') location.assign(next);
      else explain();
    },
    true,
  );
  // Core's scripts go to other addresses of a list by themselves: rows, pages, columns, filters.
  window.navigation?.addEventListener('navigate', (event) => {
    const next = new URL(event.destination.url);
    if (!event.cancelable || event.navigationType === 'traverse') return;
    if (next.hash !== MISSING && (next.pathname !== location.pathname || next.search === location.search)) return;
    event.preventDefault();
    explain();
  });

  // Relations and the editors in the cells of a list
  const answer = (address, method = 'GET') => {
    const url = new URL(address, location.href);
    if (!url.href.startsWith(`${folder.href}admin/_api/`)) return null;
    const path = decodeURI(url.pathname.slice(folder.pathname.length - 1));
    const found = method === 'GET' && (answers[path + url.search] ?? answers[path]);
    if (typeof found === 'string') return [200, 'text/html', found];
    if (found) {
      const term = (url.searchParams.get('q') ?? '').toLowerCase();
      const keys = url.searchParams.getAll('pks');
      const items = found.filter(
        (item) => (!keys.length || keys.includes(String(item.id))) && item._meta.repr.toLowerCase().includes(term),
      );
      return [200, 'application/json', JSON.stringify({ items, total: items.length })];
    }
    explain();
    return [400, 'application/json', JSON.stringify({ msg: missing, error: missing })];
  };
  const fetchFromServer = window.fetch;
  window.fetch = async (address, options) => {
    const found = answer(address, options?.method);
    if (!found) return fetchFromServer(address, options);
    const [code, type, body] = found;
    return new Response(body, { status: code, headers: { 'Content-Type': type } });
  };
  // Before the handlers that jQuery calls when the page is ready.
  document.addEventListener('DOMContentLoaded', () => {
    window.jQuery?.ajaxTransport('+*', (options) => {
      const found = answer(options.url, options.type);
      if (!found) return undefined;
      const [code, type, text] = found;
      return {
        send: (headers, done) => done(code, code === 200 ? 'success' : missing, { text }, `Content-Type: ${type}`),
        abort() {},
      };
    });
  });
})();
