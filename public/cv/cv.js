/* CV page: theme button and language switch. /cv/ and /es/cv/ are two complete pages with the same markup;
   the switch reads the other one and swaps the text in place, with the site's language effect
   (DESIGN.md > Motion > Language switch; same numbers as public/site.js). Without scripts it is a normal link. */
(() => {
  const root = document.documentElement, btn = document.getElementById('theme'), sw = document.getElementById('lang');
  btn.addEventListener('click', () => {
    const cur = root.getAttribute('data-theme'), dark = cur ? cur === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    const next = dark ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('mi-theme', next); } catch (e) {}
  });

  /* A block is the outermost element with text of its own: a heading, a list item, a chip. */
  const own = el => [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());
  const blocks = el => own(el) ? [el] : [...el.children].flatMap(blocks);
  const ATTRS = ['href', 'aria-label', 'lang', 'hreflang'];
  const read = doc => ({
    lang: doc.documentElement.lang, title: doc.title, desc: doc.querySelector('meta[name="description"]').content,
    canonical: doc.querySelector('link[rel="canonical"]').getAttribute('href'),
    blocks: [doc.querySelector('.toolbar'), doc.querySelector('main')].flatMap(blocks).map(el => ({ html: el.innerHTML, attrs: ATTRS.map(a => el.getAttribute(a)) }))
  });
  const els = [document.querySelector('.toolbar'), document.querySelector('main')].flatMap(blocks);
  const pages = { [root.lang]: read(document) };
  const load = async (lang, url) => pages[lang] || (pages[lang] = read(new DOMParser().parseFromString(await fetch(url).then(r => { if (!r.ok) throw r.status; return r.text(); }), 'text/html')));

  /* Language stream: new text resolves left to right out of "filings" */
  const GLY = '/\\|-·', filings = s => s.replace(/\S/g, () => GLY[Math.random() * GLY.length | 0]);
  let raf = 0, safe = 0, live = [];
  const endStream = () => { cancelAnimationFrame(raf); clearTimeout(safe); live.forEach(it => it.box.replaceWith(it.txt)); live = []; };
  const stream = items => {
    if (!items.length) return;
    safe = setTimeout(endStream, 1100); /* never leave filings on screen if frames stall */
    const top = Math.min(...items.map(it => it.y)), t0 = performance.now(), span = c => { const s = document.createElement('span'); s.className = c; return s; };
    items.forEach(it => {
      it.delay = Math.min(260, Math.max(0, it.y - top) * .35); it.dur = Math.min(650, 160 + it.txt.length * 12);
      it.box = span('strm'); const sr = span('strm vh'), vis = span('strm'); sr.textContent = it.txt; vis.setAttribute('aria-hidden', 'true');
      it.a = span('strm'); it.g = span('strm strm-g'); it.g.textContent = it.gs = filings(it.txt);
      vis.append(it.a, it.g); it.box.append(sr, vis); it.node.replaceWith(it.box);
    });
    live = items; let lastG = 0;
    const frame = now => {
      const re = now - lastG > 55; if (re) lastG = now; let busy = 0;
      for (const it of items) {
        const q = Math.min(1, Math.max(0, (now - t0 - it.delay) / it.dur)), n = Math.round((1 - (1 - q) ** 2) * it.txt.length);
        if (q < 1) busy++;
        if (re) it.gs = filings(it.txt);
        if (n !== it.n || re) { it.n = n; it.a.textContent = it.txt.slice(0, n); it.g.textContent = it.gs.slice(n); }
      }
      if (busy) raf = requestAnimationFrame(frame); else endStream();
    };
    raf = requestAnimationFrame(frame);
  };

  const show = page => {
    endStream();
    const changed = [];
    els.forEach((el, i) => {
      const b = page.blocks[i];
      ATTRS.forEach((a, k) => { if (b.attrs[k] === null) el.removeAttribute(a); else el.setAttribute(a, b.attrs[k]); });
      if (el.innerHTML !== b.html) { el.innerHTML = b.html; if (el !== sw) changed.push(el); }
    });
    root.lang = page.lang; document.title = page.title;
    document.querySelector('meta[name="description"]').content = page.desc;
    document.querySelector('link[rel="canonical"]').href = page.canonical;
    try { localStorage.setItem('mi-lang', page.lang); } catch (e) {}
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const items = [];
    changed.forEach(el => {
      const r = el.getBoundingClientRect(); if (!r.width || r.bottom <= 0 || r.top >= innerHeight) return;
      const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      while (walk.nextNode()) { const node = walk.currentNode; if (node.data.trim().length > 1) items.push({ node, txt: node.data, y: r.top }); }
    });
    stream(items);
  };

  sw.addEventListener('pointerenter', () => load(sw.lang, sw.href).catch(() => {}));
  sw.addEventListener('click', async e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    e.preventDefault();
    const url = sw.href;
    try {
      const page = await load(sw.lang, url);
      if (page.blocks.length !== els.length) throw 'different markup';
      show(page);
      history.replaceState(history.state, '', url + location.hash);
    } catch (err) { location.href = url; }
  });
  addEventListener('beforeprint', endStream);
})();
