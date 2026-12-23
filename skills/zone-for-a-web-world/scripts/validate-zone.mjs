#!/usr/bin/env node
// Checks one zone folder against references/world-contract.md. No dependencies.
//   WORLD_PLOTS=/path/plots.json node validate-zone.mjs "<zone folder>" [--json]
// Exit 0 = passes (warnings allowed), 1 = turned down. checkZone() can also be imported.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const { world: WORLD, plots: PLOTS } = JSON.parse(fs.readFileSync(process.env.WORLD_PLOTS || path.join(HERE, 'plots.example.json'), 'utf8'));
export const LIMIT = { assetTris: 50_000, texture: 2048, zoneTris: 300_000, draws: 150, bytes: 25e6, lights: 4 };
const KNOWN_EXT = new Set(['KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_mesh_quantization', 'EXT_texture_webp', 'KHR_texture_transform', 'KHR_materials_emissive_strength', 'KHR_materials_unlit', 'KHR_materials_transmission', 'KHR_materials_ior', 'KHR_materials_specular', 'KHR_materials_clearcoat', 'KHR_materials_sheen', 'KHR_materials_volume', 'KHR_materials_iridescence', 'KHR_materials_anisotropy', 'EXT_mesh_gpu_instancing', 'KHR_materials_dispersion']);

// ---- small matrix kit (column-major, as in glTF) ----
const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; };
const trs = (t = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1]) => {
  const [x, y, z, w] = q; const [a, b, c] = s;
  return [(1 - 2 * (y * y + z * z)) * a, 2 * (x * y + z * w) * a, 2 * (x * z - y * w) * a, 0, 2 * (x * y - z * w) * b, (1 - 2 * (x * x + z * z)) * b, 2 * (y * z + x * w) * b, 0, 2 * (x * z + y * w) * c, 2 * (y * z - x * w) * c, (1 - 2 * (x * x + y * y)) * c, 0, ...t, 1];
};
export const IDENT = trs();
const eulerQ = (d) => { const [x, y, z] = d.map((v) => (v * Math.PI) / 360); const c1 = Math.cos(x), c2 = Math.cos(y), c3 = Math.cos(z), s1 = Math.sin(x), s2 = Math.sin(y), s3 = Math.sin(z); return [s1 * c2 * c3 + c1 * s2 * s3, c1 * s2 * c3 - s1 * c2 * s3, c1 * c2 * s3 + s1 * s2 * c3, c1 * c2 * c3 - s1 * s2 * s3]; };
const newBox = () => ({ min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] });
const grow = (box, m, lo, hi) => { for (let i = 0; i < 8; i++) { const p = [i & 1 ? hi[0] : lo[0], i & 2 ? hi[1] : lo[1], i & 4 ? hi[2] : lo[2]]; for (let r = 0; r < 3; r++) { const v = m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]; box.min[r] = Math.min(box.min[r], v); box.max[r] = Math.max(box.max[r], v); } } };

function imageSize(b) {
  if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b[0] === 0xff && b[1] === 0xd8) {
    let i = 2;
    while (i + 9 < b.length) { if (b[i] !== 0xff) { i++; continue; } const m = b[i + 1]; if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)]; if (m === 0xff || (m >= 0xd0 && m <= 0xd9)) { i += m === 0xff ? 1 : 2; continue; } i += 2 + b.readUInt16BE(i + 2); }
  }
  if (b.toString('ascii', 8, 12) === 'WEBP') { const t = b.toString('ascii', 12, 16); if (t === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)]; if (t === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff]; if (t === 'VP8L') { const n = b.readUInt32LE(21); return [(n & 0x3fff) + 1, ((n >> 14) & 0x3fff) + 1]; } }
  return null;
}

/** Facts about one .glb: triangles, draws, bounds, textures, animations, problems. */
export function readGlb(file) {
  const buf = fs.readFileSync(file);
  const errors = []; const warnings = [];
  if (buf.length < 20 || buf.toString('ascii', 0, 4) !== 'glTF') return { errors: ['is not a .glb file'], warnings, bytes: buf.length };
  if (buf.readUInt32LE(8) !== buf.length) errors.push('is cut short (length in the header does not match)');
  const jl = buf.readUInt32LE(12);
  let g; try { g = JSON.parse(buf.toString('utf8', 20, 20 + jl)); } catch { return { errors: ['has unreadable JSON inside'], warnings, bytes: buf.length }; }
  const bin = 20 + jl + 8 <= buf.length ? buf.subarray(20 + jl + 8) : Buffer.alloc(0);
  if (g.cameras?.length) errors.push('contains a camera');
  if (g.extensionsUsed?.includes('KHR_lights_punctual')) errors.push('contains lights');
  for (const e of g.extensionsRequired ?? []) if (!KNOWN_EXT.has(e)) errors.push(`needs ${e}, which the world does not load`);
  for (const b of g.buffers ?? []) if (b.uri && !b.uri.startsWith('data:')) errors.push('points at an outside .bin file');
  let maxTex = 0;
  for (const im of g.images ?? []) {
    if (im.uri && !im.uri.startsWith('data:')) { errors.push('points at an outside picture file'); continue; }
    const v = g.bufferViews?.[im.bufferView]; if (!v) continue;
    const s = imageSize(bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength));
    if (s) maxTex = Math.max(maxTex, ...s);
  }
  let tris = 0, draws = 0; const box = newBox();
  const visit = (i, m) => {
    const n = g.nodes[i]; const w = mul(m, n.matrix ?? trs(n.translation, n.rotation, n.scale));
    if (n.mesh !== undefined) for (const p of g.meshes[n.mesh].primitives) {
      const pos = g.accessors[p.attributes.POSITION]; const count = p.indices !== undefined ? g.accessors[p.indices].count : pos.count;
      const mode = p.mode ?? 4; tris += mode === 4 ? count / 3 : mode > 4 ? count - 2 : 0; draws += 1;
      if (pos.min && pos.max) { const q = pos.normalized ? ({ 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 })[pos.componentType] ?? 1 : 1; grow(box, w, pos.min.map((v) => v / q), pos.max.map((v) => v / q)); }
    }
    for (const c of n.children ?? []) visit(c, w);
  };
  try { for (const r of g.scenes?.[g.scene ?? 0]?.nodes ?? []) visit(r, IDENT); } catch (e) { errors.push(`has a broken node tree (${e.message})`); }
  tris = Math.round(tris);
  if (!draws) errors.push('has nothing to draw');
  if (tris > LIMIT.assetTris) errors.push(`has ${tris.toLocaleString('en-US')} triangles (most: 50,000)`);
  if (maxTex > LIMIT.texture) errors.push(`has a ${maxTex} px texture (most: 2048)`);
  return { errors, warnings, bytes: buf.length, tris, draws, box, maxTex, animations: (g.animations ?? []).map((a, i) => a.name ?? String(i)), skinned: !!g.skins?.length };
}

const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const isVec = (v, n = 3) => Array.isArray(v) && v.length === n && v.every(isNum);

/** checkZone(dir) -> { ok, id, zone, plot, errors, warnings, stats, colliders, files } */
export function checkZone(dir) {
  const errors = []; const warnings = [];
  const out = { ok: false, errors, warnings, files: [], colliders: [], stats: { tris: 0, draws: 0, bytes: 0, assets: 0 } };
  let z; try { z = JSON.parse(fs.readFileSync(path.join(dir, 'zone.json'), 'utf8')); } catch (e) { errors.push(`zone.json cannot be read: ${e.message}`); return out; }
  out.zone = z; out.id = z.id;
  const plot = PLOTS.find((p) => p.id === z.id && p.job); out.plot = plot;
  if (!plot) errors.push(`id "${z.id}" is not on the world map`);
  if (!z.name || typeof z.name !== 'string') errors.push('name is missing');
  if (!isVec(z.spawn?.position)) errors.push('spawn must be { "position": [x, y, z], "facing": degrees }');
  if (!Array.isArray(z.credits) || !z.credits.length) errors.push('credits is missing or empty');
  if (!Array.isArray(z.assets) || !z.assets.length) { errors.push('assets is missing or empty'); return out; }
  if (!fs.existsSync(path.join(dir, 'preview.jpg'))) warnings.push('preview.jpg is missing');
  const glbs = new Map(); const world = newBox(); let small = 0, turned = 0;
  z.assets.forEach((a, i) => {
    const at = `assets[${i}] ${a.file ?? ''}`.trim();
    if (typeof a.file !== 'string' || !/^[A-Za-z0-9._/-]+\.glb$/.test(a.file) || a.file.includes('..') || a.file.startsWith('/')) return errors.push(`${at}: file name must be a .glb inside the zone folder, letters digits - _ . only`);
    const f = path.join(dir, a.file);
    if (!glbs.has(a.file)) {
      if (!fs.existsSync(f)) { glbs.set(a.file, null); return errors.push(`${at}: the file is not there`); }
      const g = readGlb(f); glbs.set(a.file, g); out.files.push(a.file); out.stats.bytes += g.bytes;
      for (const e of g.errors) errors.push(`${a.file} ${e}`);
      if (g.box && Math.abs(g.box.min[1]) > 0.6 && !/roof|lamp|pendant|sign|cloud|star|moon|light|hang|banner/i.test(a.file)) warnings.push(`${a.file}: lowest point is ${g.box.min[1].toFixed(2)} m, not at the ground`);
      g.fresh = true;
    }
    const g = glbs.get(a.file); if (!g?.box) return;
    let places;
    if (a.instances !== undefined) {
      if (!Array.isArray(a.instances) || !a.instances.length || a.instances.some((v) => !Array.isArray(v) || v.length < 3 || v.length > 5 || !v.every(isNum))) return errors.push(`${at}: instances must be [x, y, z, turn, scale] lists`);
      if (a.animation) errors.push(`${at}: instances cannot be animated`);
      places = a.instances.map(([x, y, zz, t = 0, s = 1]) => trs([x, y, zz], eulerQ([0, t, 0]), [s, s, s]));
    } else {
      if (!isVec(a.position)) return errors.push(`${at}: position must be [x, y, z]`);
      if (a.rotation !== undefined && !isVec(a.rotation)) return errors.push(`${at}: rotation must be [x, y, z] in degrees`);
      const s = a.scale ?? 1; if (!isNum(s) && !isVec(s)) return errors.push(`${at}: scale must be a number or [x, y, z]`);
      if (a.rotation?.some((v) => v)) { turned++; if (a.rotation.every((v) => Math.abs(v) <= 6.3)) small++; }
      places = [trs(a.position, eulerQ(a.rotation ?? [0, 0, 0]), isNum(s) ? [s, s, s] : s)];
    }
    if (typeof a.animation === 'string' && !g.animations.includes(a.animation)) errors.push(`${at}: no animation called "${a.animation}" (has: ${g.animations.join(', ') || 'none'})`);
    out.stats.assets += places.length; out.stats.tris += g.tris * places.length;
    // the same still file used many times becomes one instanced draw per mesh
    if (a.animation || g.skinned) out.stats.draws += g.draws; else if (g.fresh) { out.stats.draws += g.draws; g.fresh = false; }
    for (const m of places) { const b = newBox(); grow(b, m, g.box.min, g.box.max); grow(world, IDENT, b.min, b.max); if (a.collide) out.colliders.push({ minX: +b.min[0].toFixed(2), maxX: +b.max[0].toFixed(2), minZ: +b.min[2].toFixed(2), maxZ: +b.max[2].toFixed(2) }); }
  });
  if (turned >= 3 && small === turned) warnings.push('every rotation is under 6.3: are these radians? The contract uses degrees');
  for (const [k, n] of [['colliders', 4], ['floors', 5]]) for (const [i, c] of (z[k] ?? []).entries()) {
    if (![c.minX, c.maxX, c.minZ, c.maxZ].every(isNum) || c.minX >= c.maxX || c.minZ >= c.maxZ || (n === 5 && !isNum(c.y))) errors.push(`${k}[${i}] needs minX < maxX and minZ < maxZ${n === 5 ? ' and y' : ''}`);
    else if (n === 5 && c.yTo !== undefined) { const run = c.axis === 'x' ? c.maxX - c.minX : c.maxZ - c.minZ; if (Math.abs(c.yTo - c.y) / run > 1 / 3 + 1e-6) errors.push(`floors[${i}] is steeper than 1 in 3`); }
  }
  out.colliders.push(...(z.colliders ?? []).map(({ minX, maxX, minZ, maxZ }) => ({ minX, maxX, minZ, maxZ })));
  for (const [i, s] of (z.stations ?? []).entries()) if (!isVec(s.position) || !s.id || !s.label) errors.push(`stations[${i}] needs id, label and position`);
  for (const [i, s] of (z.agents ?? []).entries()) if (!isVec(s.position)) errors.push(`agents[${i}] needs position`);
  if ((z.lights ?? []).length > LIMIT.lights) errors.push(`${z.lights.length} lights (most: 4)`);
  const S = out.stats; S.bounds = world.min.map((v, i) => [+v.toFixed(1), +world.max[i].toFixed(1)]);
  if (S.tris > LIMIT.zoneTris) errors.push(`the zone has ${S.tris.toLocaleString('en-US')} triangles with repeats (most: 300,000)`);
  if (S.draws > LIMIT.draws) errors.push(`the zone needs ${S.draws} draw calls (most: 150)`);
  if (S.bytes > LIMIT.bytes) errors.push(`the zone is ${(S.bytes / 1e6).toFixed(1)} MB (most: 25)`);
  if (plot && !plot.world && Number.isFinite(world.min[0])) {
    const over = Math.max(-plot.w / 2 - world.min[0], world.max[0] - plot.w / 2, -plot.d / 2 - world.min[2], world.max[2] - plot.d / 2);
    if (over > 1) errors.push(`reaches ${over.toFixed(1)} m outside its ${plot.w} x ${plot.d} m plot`); else if (over > 0.05) warnings.push(`reaches ${over.toFixed(2)} m outside its plot`);
    const p = z.spawn?.position; const R = 0.3;
    if (isVec(p)) {
      if (Math.abs(p[0]) > plot.w / 2 || Math.abs(p[2]) > plot.d / 2) errors.push('spawn is outside the plot');
      if (out.colliders.some((c) => p[0] > c.minX - R && p[0] < c.maxX + R && p[2] > c.minZ - R && p[2] < c.maxZ + R)) errors.push('spawn is inside something solid');
    }
    // the way in: walk from the spawn to the gate side on a 0.5 m grid
    if (!errors.length && !reach(plot, out.colliders, p)) errors.push(`you cannot walk from the ${plot.gate} edge to the spawn: something solid is in the way`);
  }
  out.ok = !errors.length;
  return out;
}

function reach(plot, cols, p) {
  const c = 0.5, W = Math.round(plot.w / c), D = Math.round(plot.d / c), R = 0.34; const g = new Uint8Array(W * D);
  const X = (i) => -plot.w / 2 + (i + 0.5) * c, Z = (j) => -plot.d / 2 + (j + 0.5) * c;
  for (const b of cols) for (let j = 0; j < D; j++) { const z = Z(j); if (z < b.minZ - R || z > b.maxZ + R) continue; for (let i = 0; i < W; i++) { const x = X(i); if (x > b.minX - R && x < b.maxX + R) g[j * W + i] = 1; } }
  const s = [Math.min(W - 1, Math.max(0, Math.floor((p[0] + plot.w / 2) / c))), Math.min(D - 1, Math.max(0, Math.floor((p[2] + plot.d / 2) / c)))];
  const q = [s[1] * W + s[0]]; g[q[0]] = 2;
  while (q.length) { const n = q.pop(), i = n % W, j = (n - i) / W; if ((plot.gate === 'north' && j === 0) || (plot.gate === 'south' && j === D - 1) || (plot.gate === 'west' && i === 0) || (plot.gate === 'east' && i === W - 1)) return true; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = i + a, y = j + b; if (x >= 0 && y >= 0 && x < W && y < D && !g[y * W + x]) { g[y * W + x] = 2; q.push(y * W + x); } } }
  return false;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const dir = process.argv[2]; if (!dir) { console.error('usage: node validate-zone.mjs "<zone folder>"'); process.exit(2); }
  const r = checkZone(dir);
  if (process.argv.includes('--json')) console.log(JSON.stringify({ ...r, zone: undefined }, null, 1));
  else {
    console.log(`${r.ok ? 'PASS' : 'TURNED DOWN'}  ${r.id ?? '?'}  ${r.stats.assets} placed, ${r.stats.tris.toLocaleString('en-US')} triangles, ${r.stats.draws} draws, ${(r.stats.bytes / 1e6).toFixed(1)} MB`);
    if (r.stats.bounds) console.log(`  size: x ${r.stats.bounds[0]}  y ${r.stats.bounds[1]}  z ${r.stats.bounds[2]}   status: ${r.zone.status ?? '(none)'}`);
    r.errors.forEach((e) => console.log(`  MUST FIX  ${e}`)); r.warnings.forEach((e) => console.log(`  note      ${e}`));
  }
  process.exit(r.ok ? 0 : 1);
}
