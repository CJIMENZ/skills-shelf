/* The one menu bar. Every page has <nav id="nav"></nav> and loads this file; the items live only in pages.json. */
fetch('pages.json', {cache: 'no-cache'}).then(r => r.json()).then(list => {
  const nav = document.getElementById('nav'), here = location.pathname.split('/').pop();
  nav.replaceChildren(...list.map(p => { const a = document.createElement('a'); a.textContent = p.name; a.href = p.href; if (p.href.split('#')[0] === here && (!p.href.includes('#') || p.href.endsWith(location.hash))) a.setAttribute('aria-current', 'page'); return a; }));
}).catch(() => {});
