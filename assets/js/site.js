/* Script unique du site. Sans lui, tout reste lisible : aucun cookie, aucun stockage local. */
(() => {
  // Masque les concerts passés depuis la dernière publication du site.
  const today = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Paris' }).format(new Date());
  document.querySelectorAll('[data-upcoming] [data-date]').forEach((el) => {
    if (el.dataset.date < today) el.remove();
  });

  // Filtres de la programmation.
  const months = document.querySelectorAll('[data-month]');
  const refresh = (tag) => {
    let total = 0;
    months.forEach((month) => {
      let shown = 0;
      month.querySelectorAll('[data-tags]').forEach((ev) => {
        const ok = !tag || ev.dataset.tags.split(' ').includes(tag);
        ev.hidden = !ok;
        if (ok) shown++;
      });
      month.hidden = !shown;
      const link = document.querySelector(`[data-month-link="${month.dataset.month}"]`);
      if (link) link.hidden = !shown;
      total += shown;
    });
    const empty = document.querySelector('[data-empty]');
    if (empty) empty.hidden = total > 0;
  };
  const bar = document.querySelector('[data-filters]');
  if (bar) {
    bar.hidden = false;
    const chips = [...bar.querySelectorAll('[data-filter]')];
    const select = (tag) => {
      if (!chips.some((c) => c.dataset.filter === tag)) tag = '';
      chips.forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.filter === tag)));
      refresh(tag);
    };
    chips.forEach((c) => c.addEventListener('click', () => {
      select(c.dataset.filter);
      const url = new URL(location.href);
      if (c.dataset.filter) url.searchParams.set('style', c.dataset.filter);
      else url.searchParams.delete('style');
      history.replaceState(null, '', url);
    }));
    select(new URLSearchParams(location.search).get('style') || '');
  }

  // Vidéos : le lecteur n'est chargé qu'après un clic.
  document.querySelectorAll('[data-video]').forEach((a) => a.addEventListener('click', (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    const frame = document.createElement('iframe');
    frame.src = a.dataset.video;
    frame.title = a.dataset.title;
    frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.allowFullscreen = true;
    a.replaceWith(frame);
    frame.focus();
  }));

  // Referme le menu des langues au clic extérieur ou avec Échap.
  const langs = document.querySelector('.langs');
  if (langs) {
    addEventListener('click', (e) => { if (!langs.contains(e.target)) langs.open = false; });
    addEventListener('keydown', (e) => { if (e.key === 'Escape') langs.open = false; });
  }

  // Ouvre la question visée par l'adresse (…/infos/#venir).
  const open = () => {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.tagName === 'DETAILS') el.open = true;
  };
  addEventListener('hashchange', open);
  open();
})();
