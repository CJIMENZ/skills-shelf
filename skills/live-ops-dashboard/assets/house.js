/* Shared helpers, taken from the Storage page: put, ring, draw, facts, number and time formats. */
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const put = (id, html) => { const e = $(id); if (e._h !== html) { e.innerHTML = html; e._h = html; } return e; };
const svgIcon = d => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const ICON = {up: svgIcon('<path d="M12 20V5M5 12l7-7 7 7"/>'), in: svgIcon('<path d="M12 3v12M6 10l6 6 6-6M4 21h16"/>'), disk: svgIcon('<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M7 15h.01M11 15h6"/>'),
  trash: svgIcon('<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>'), bad: svgIcon('<path d="M12 4v10M12 19h.01"/>'), check: svgIcon('<path d="M5 12l5 5 9-10"/>')};

const num = (x, d = 0) => x == null ? '–' : Number(x).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
const gib = x => x == null ? '–' : num(x, x !== 0 && Math.abs(x) < 10 ? 1 : 0);
const pct = (a, b) => b > 0 && a != null ? Math.max(0, Math.min(100, 100 * a / b)) : 0;
const bytes = b => b == null ? '' : b >= 2 ** 30 ? num(b / 2 ** 30, 1) + ' GiB' : b >= 2 ** 20 ? num(b / 2 ** 20) + ' MiB' : num(Math.max(1, b / 1024)) + ' KiB';
const dur = s => s == null ? '–' : s < 60 ? '<1 min' : s < 5400 ? Math.round(s / 60) + ' min' : s < 172800 ? Math.round(s / 3600) + ' h' : num(s / 86400, 1) + ' days';
const base = p => p[0] === '/' ? p.split('/').slice(-2).join('/') : p.split('/').pop(); // a folder needs its parent's name too
const D_ = o => new Intl.DateTimeFormat([], o), F = {hm: D_({hour: 'numeric', minute: '2-digit'}), hms: D_({hour: 'numeric', minute: '2-digit', second: '2-digit'}), day: D_({weekday: 'short', month: 'short', day: 'numeric'}), wh: D_({weekday: 'short', hour: 'numeric'}), whm: D_({weekday: 'short', hour: 'numeric', minute: '2-digit'})};
const at = (f, t) => F[f].format(new Date(t * 1000));
const facts = list => list.map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join('');

/* A ring. `from` marks where it started: up to it is faded, what was gained since is solid. */
function ring(value, color, big, unit, from, label) {
  const R = 50, C = 2 * Math.PI * R, seg = (a, b, o) => b > a ? `<circle cx="60" cy="60" r="${R}" fill="none" stroke="${color}" stroke-opacity="${o}" stroke-width="11" stroke-dasharray="${C * (b - a) / 100} ${C}" transform="rotate(${-90 + 3.6 * a} 60 60)"/>` : '';
  const mark = from == null ? '' : `<path d="M60 2.5v15" stroke="var(--ink)" stroke-width="1.6" transform="rotate(${3.6 * from} 60 60)"/>`;
  return `<svg viewBox="0 0 120 120" role="img" aria-label="${esc(label)}"><circle cx="60" cy="60" r="${R}" fill="none" stroke="var(--track)" stroke-width="11"/>${from == null ? seg(0, value, 1) : seg(0, Math.min(from, value), .4) + seg(from, value, 1)}${mark}<text x="60" y="${unit ? 64 : 68}" font-size="${String(big).length > 5 ? 20 : 26}" font-weight="700">${esc(big)}</text>${unit ? `<text class="u" x="60" y="79" font-size="10">${unit}</text>` : ''}</svg>`;
}

/* Line, area or bars. rows: [{t, ...}], series: [[key, name, css color]]. Gaps in the data stay gaps. */
function draw(id, rows, series, {axis = true, bars = false, unit = 'GiB', time = 'whm'} = {}) {
  const el = $(id), W = el.clientWidth, H = el.clientHeight;
  if (!W || !H || el.querySelector('.tip:not([hidden])')) return; // never redraw under the pointer
  rows = rows.filter(r => series.some(s => r[s[0]] != null));
  if (rows.length < 2) { el.innerHTML = ''; return; }
  const L = axis ? 38 : 0, B = axis ? 18 : 2, T = 6, Rt = axis ? 6 : 0, t0 = rows[0].t, t1 = rows.at(-1).t, top = Math.max(axis ? 1 : .5, ...rows.flatMap(r => series.map(s => r[s[0]] || 0)));
  const raw = top / 3, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= raw), max = axis ? Math.ceil(top / step) * step : top;
  const slot = (W - L - Rt) / rows.length, x = (r, i) => bars ? L + slot * (i + .5) : L + (W - L - Rt) * (r.t - t0) / Math.max(1, t1 - t0), y = v => H - B - (H - T - B) * v / max;
  let g = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(series.map(s => `${s[1]}, latest ${gib(rows.at(-1)[s[0]])} ${unit}`).join('; '))}">`;
  if (axis) { for (let v = 0; v <= max + step / 2; v += step) g += `<line x1="${L}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${num(v, step < 1 ? 1 : 0)}</text>`;
    const f = t1 - t0 > 86400 ? 'wh' : 'hm'; g += `<text x="${L}" y="${H - 3}">${at(f, t0)}</text><text x="${W}" y="${H - 3}" text-anchor="end">${at(f, t1)}</text>`; }
  for (const [k, , c] of series) {
    if (bars) { rows.forEach((r, i) => { const h = Math.max(1.5, H - B - y(r[k] || 0)); g += `<rect x="${x(r, i) - slot / 2 + 1}" y="${H - B - h}" width="${Math.max(1, slot - 2)}" height="${h}" rx="${Math.min(3, h / 2)}" fill="${c}"/>`; }); continue; }
    const every = Math.ceil(rows.length / 700); let run = [], d = '', a = '';
    const flush = () => { if (run.length) { const s = run.map(q => q.map(n => n.toFixed(1)).join()).join('L'); d += 'M' + s + (run.length < 2 ? 'h.1' : ''); a += `M${run[0][0].toFixed(1)},${H - B}L${s}L${run.at(-1)[0].toFixed(1)},${H - B}Z`; } run = []; };
    rows.forEach((r, i) => { if (r[k] == null) flush(); else if (i % every === 0 || i === rows.length - 1) run.push([x(r, i), y(r[k])]); }); flush();
    g += (series.length < 2 ? `<path d="${a}" fill="${c}" fill-opacity=".16"/>` : '') + `<path d="${d}" fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  }
  el.innerHTML = g + `<line class="x" y1="0" y2="${H - B}" stroke="var(--axis)" visibility="hidden"/></svg><div class="tip" hidden></div>`;
  const svg = el.firstChild, line = svg.querySelector('.x'), tip = el.lastChild;
  svg.onpointermove = e => {
    const px = e.clientX - svg.getBoundingClientRect().left; let i = 0, best = 1e9;
    rows.forEach((r, j) => { const d = Math.abs(x(r, j) - px); if (d < best) { best = d; i = j; } });
    const r = rows[i], cx = x(r, i); line.setAttribute('x1', cx); line.setAttribute('x2', cx); line.setAttribute('visibility', 'visible');
    tip.hidden = false; tip.innerHTML = `${at(time, r.t)} ` + series.map(s => `<b>${series.length > 1 ? s[1] + ' ' : ''}${gib(r[s[0]])}</b>`).join(' ') + ` ${unit}`;
    tip.style.left = Math.max(0, Math.min(W - tip.offsetWidth, cx - tip.offsetWidth / 2)) + 'px';
  };
  svg.onpointerleave = () => { tip.hidden = true; line.setAttribute('visibility', 'hidden'); };
}

