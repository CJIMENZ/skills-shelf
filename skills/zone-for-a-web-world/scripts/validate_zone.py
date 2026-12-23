#!/usr/bin/env python3
"""Usage: python3 validate_zone.py "<zone folder>" [more folders...]   (prints PASS or FAIL + exact reasons; exit 0 = pass)
Set WORLD_PLOTS to the world's plots.json. Checks against references/world-contract.md, then runs validate-zone.mjs beside it.
Standard library only; reads, never writes.
It warns loudly when the second checker did not run."""
import json, math, os, re, shutil, struct, subprocess, sys

MAX_TRI, MAX_TEX = 50_000, 2048
ZONE_TRI, ZONE_DRAWS, ZONE_BYTES, AIM_BYTES = 300_000, 150, 25 * 1024 * 1024, 10 * 1024 * 1024
MAX_HEIGHT = 40.0
HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.environ.get('WORLD_PLOTS') or os.path.join(HERE, 'plots.example.json')
try: _plots = json.load(open(MAP, encoding='utf-8'))['plots']
except (OSError, ValueError, KeyError) as e: sys.exit(f'cannot read the world map {MAP}: {e}')
PLOTS = {p['id']: (p['w'], p['d']) for p in _plots if not p.get('world')}
WORLD_ZONES = {p['id'] for p in _plots if p.get('world')}  # written in world coordinates; no plot


OK_REQUIRED = {'KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_meshopt_compression',
               'KHR_mesh_quantization', 'EXT_texture_webp', 'KHR_texture_transform', 'EXT_mesh_gpu_instancing'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
CSIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
NORM = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def isnum(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def isvec(v, n=3): return isinstance(v, list) and len(v) == n and all(isnum(x) for x in v)


def mat_mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
IDENT = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def node_matrix(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t, q, s = n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]), n.get('scale', [1, 1, 1])
    x, y, z, w = q
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[0][0] * s[0], R[0][1] * s[1], R[0][2] * s[2], t[0]],
            [R[1][0] * s[0], R[1][1] * s[1], R[1][2] * s[2], t[1]],
            [R[2][0] * s[0], R[2][1] * s[1], R[2][2] * s[2], t[2]], [0, 0, 0, 1]]


def image_size(b):
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', b[16:24])
    if b[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF: i += 1; continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', b[i + 5:i + 9]); return (w, h)
            if m in (0xD8, 0x01, 0xFF) or 0xD0 <= m <= 0xD7: i += 1 if m == 0xFF else 2; continue
            i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        k = b[12:16]
        if k == b'VP8X': return (1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'))
        if k == b'VP8 ': return (struct.unpack('<H', b[26:28])[0] & 0x3FFF, struct.unpack('<H', b[28:30])[0] & 0x3FFF)
        if k == b'VP8L':
            v = int.from_bytes(b[21:25], 'little'); return ((v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1)
    return None


def read_glb(path):
    """Return dict(tris, draws, tex, bbox, skinned, bytes, errors)."""
    r = {'tris': 0, 'draws': 0, 'tex': 0, 'bbox': None, 'skinned': False, 'bytes': 0, 'errors': [], 'anim': []}
    err = r['errors'].append
    try:
        data = open(path, 'rb').read()
        r['bytes'] = len(data)
        if len(data) < 20 or data[:4] != b'glTF': err('not a binary glTF (.glb) file'); return r
        ver, length = struct.unpack('<II', data[4:12])
        if ver != 2: err(f'glTF version {ver}, need 2')
        if length != len(data): err(f'truncated or padded: header says {length} bytes, file has {len(data)}'); return r
        off, g, binc = 12, None, b''
        while off + 8 <= len(data):
            n, kind = struct.unpack('<I4s', data[off:off + 8]); chunk = data[off + 8:off + 8 + n]
            if len(chunk) != n: err('chunk runs past end of file'); return r
            if kind == b'JSON': g = json.loads(chunk)
            elif kind == b'BIN\x00': binc = chunk
            off += 8 + n
        if g is None: err('no JSON chunk'); return r

        acc, views = g.get('accessors', []), g.get('bufferViews', [])
        buffers = g.get('buffers', [])
        for i, b in enumerate(buffers):
            uri = b.get('uri')
            if uri and not uri.startswith('data:'): err(f'geometry is in an outside file "{uri}"; pack it inside the .glb')
            elif i == 0 and not uri and b.get('byteLength', 0) > len(binc): err('binary data is shorter than declared')
        for i, v in enumerate(views):
            b = v.get('buffer', 0)
            if b >= len(buffers): err(f'bufferView {i} points at a missing buffer'); return r
            if v.get('byteOffset', 0) + v.get('byteLength', 0) > buffers[b].get('byteLength', 0):
                err(f'bufferView {i} runs past its buffer'); return r
        for i, a in enumerate(acc):
            bv = a.get('bufferView')
            if bv is None: continue
            v = views[bv]
            if any('meshopt' in k for k in v.get('extensions', {})): continue
            elem = NCOMP[a['type']] * CSIZE[a['componentType']]
            stride = v.get('byteStride') or elem
            if a.get('byteOffset', 0) + stride * (a['count'] - 1) + elem > v['byteLength']:
                err(f'accessor {i} runs past its bufferView'); return r

        for e in g.get('extensionsRequired', []):
            if e == 'KHR_texture_basisu': err('uses KTX2 textures (not allowed: use PNG, JPEG or WebP)')
            elif e not in OK_REQUIRED and not e.startswith('KHR_materials_'):
                err(f'requires glTF extension the world cannot load: {e}')
        if g.get('cameras') or any('camera' in n for n in g.get('nodes', [])):
            err('has an embedded camera (export with cameras off)')
        if (g.get('extensions', {}).get('KHR_lights_punctual', {}).get('lights')
                or any('KHR_lights_punctual' in n.get('extensions', {}) for n in g.get('nodes', []))):
            err('has embedded lights (export with punctual lights off)')

        for i, im in enumerate(g.get('images', [])):
            name = im.get('name', i)
            if 'bufferView' in im:
                v = views[im['bufferView']]; s = v.get('byteOffset', 0); blob = binc[s:s + v['byteLength']]
            elif im.get('uri', '').startswith('data:'):
                import base64; blob = base64.b64decode(im['uri'].split(',', 1)[1])
            else: err(f'texture "{name}" is an outside file; pack it inside the .glb'); continue
            if blob[:4] == b'\xabKTX': err(f'texture "{name}" is KTX2 (not allowed)'); continue
            wh = image_size(blob)
            if not wh: err(f'texture "{name}" is not a readable PNG, JPEG or WebP'); continue
            r['tex'] = max(r['tex'], *wh)
            if max(wh) > MAX_TEX: err(f'texture "{name}" is {wh[0]}x{wh[1]}, limit {MAX_TEX}')

        meshes, nodes = g.get('meshes', []), g.get('nodes', [])
        lo, hi = [math.inf] * 3, [-math.inf] * 3
        scenes = g.get('scenes', [])
        roots = scenes[g.get('scene', 0)].get('nodes', []) if scenes else list(range(len(nodes)))
        stack, seen = [(i, IDENT) for i in roots], 0
        while stack:
            i, parent = stack.pop(); seen += 1
            if seen > 200000: err('node tree loops'); break
            n = nodes[i]; M = mat_mul(parent, node_matrix(n))
            stack += [(c, M) for c in n.get('children', [])]
            if 'mesh' not in n: continue
            if 'skin' in n: r['skinned'] = True
            inst = n.get('extensions', {}).get('EXT_mesh_gpu_instancing', {}).get('attributes', {})
            count = acc[next(iter(inst.values()))]['count'] if inst else 1
            for p in meshes[n['mesh']].get('primitives', []):
                pos = p.get('attributes', {}).get('POSITION')
                if pos is None: err('a mesh has no vertex positions'); continue
                a = acc[pos]
                cnt = acc[p['indices']]['count'] if 'indices' in p else a['count']
                mode = p.get('mode', 4)
                if mode == 4: r['tris'] += cnt // 3 * count
                elif mode in (5, 6): r['tris'] += max(cnt - 2, 0) * count
                r['draws'] += 1
                if 'min' not in a or 'max' not in a: err('vertex positions have no min/max bounds'); continue
                mn, mx = a['min'], a['max']
                if a.get('normalized') and a['componentType'] in NORM:
                    k = NORM[a['componentType']]; mn, mx = [v / k for v in mn], [v / k for v in mx]
                for cx in (mn[0], mx[0]):
                    for cy in (mn[1], mx[1]):
                        for cz in (mn[2], mx[2]):
                            for d in range(3):
                                v = M[d][0] * cx + M[d][1] * cy + M[d][2] * cz + M[d][3]
                                lo[d], hi[d] = min(lo[d], v), max(hi[d], v)
        if r['draws'] == 0: err('contains no meshes')
        elif lo[0] <= hi[0]: r['bbox'] = (lo, hi)
    except Exception as e:  # any parse failure means the loader would likely fail too
        err(f'cannot be read: {type(e).__name__}: {e}')
    return r


def place(bbox, pos, rot, scl):
    """World-space (zone-local) bounds of a model box. Rotation order XYZ like three.js; degrees."""
    rx, ry, rz = (math.radians(a) for a in rot)
    def R(x, y, z):
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        return x, y, z
    lo, hi = bbox
    pts = [R(x * scl[0], y * scl[1], z * scl[2]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return ([min(p[d] for p in pts) + pos[d] for d in range(3)], [max(p[d] for p in pts) + pos[d] for d in range(3)])


def validate(folder):
    fails, warns = [], []
    F, W = fails.append, warns.append
    stats = {'id': None, 'status': None, 'files': 0, 'tris': 0, 'draws': 0, 'bytes': 0}
    zp = os.path.join(folder, 'zone.json')
    z = None
    if not os.path.isfile(zp): F('zone.json is missing')
    else:
        try: z = json.load(open(zp, encoding='utf-8'))
        except Exception as e: F(f'zone.json is not valid JSON: {e}')
        if z is not None and not isinstance(z, dict): F('zone.json must be an object'); z = None

    glbs = {}
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            if f.startswith('.'): continue
            rel = os.path.relpath(os.path.join(root, f), folder).replace(os.sep, '/')
            if not re.fullmatch(r'[A-Za-z0-9._\-/]+', rel): F(f'file name "{rel}": use only letters, digits, - _ .')
            if f.lower().endswith('.glb'): glbs[rel] = read_glb(os.path.join(root, f))
    if not glbs: F('no .glb files in the zone folder')
    for rel, g in sorted(glbs.items()):
        for e in g['errors']: F(f'{rel}: {e}')
        if g['tris'] > MAX_TRI: F(f'{rel}: {g["tris"]:,} triangles, limit {MAX_TRI:,}')

    pv = os.path.join(folder, 'preview.jpg')
    if not os.path.isfile(pv): W('preview.jpg is missing (contract asks for one)')
    else:
        with open(pv, 'rb') as fh:
            if fh.read(2) != b'\xff\xd8': F('preview.jpg is not a JPEG')

    if z is None: return fails, warns, stats
    for k in ('id', 'name', 'spawn', 'assets', 'credits'):
        if k not in z: F(f'zone.json: required field "{k}" is missing')
    zid = z.get('id'); stats['id'] = zid; stats['status'] = z.get('status')
    if 'id' in z and (not isinstance(zid, str) or not zid): F('zone.json: "id" must be a non-empty string')
    if 'name' in z and (not isinstance(z['name'], str) or not z['name']): F('zone.json: "name" must be a non-empty string')
    want = zid
    plot = PLOTS.get(want) if isinstance(want, str) and want not in WORLD_ZONES else None
    if isinstance(zid, str) and not plot and zid not in WORLD_ZONES:
        W(f'id "{zid}" has no plot on the world map; plot bounds not checked')

    def inside(label, x0, x1, z0, z1):
        if not plot: return
        hx, hz = plot[0] / 2 + 1, plot[1] / 2 + 1
        if x0 < -hx or x1 > hx or z0 < -hz or z1 > hz:
            F(f'{label}: outside your plot (reaches x {x0:.1f}..{x1:.1f}, z {z0:.1f}..{z1:.1f}; '
              f'plot is x ±{plot[0]/2:g}, z ±{plot[1]/2:g}). Use zone-local coordinates, not world.')

    sp = z.get('spawn')
    if 'spawn' in z:
        if not (isinstance(sp, dict) and isvec(sp.get('position'))):
            F('zone.json: "spawn" must be {"position":[x,y,z],"facing":degrees}')
        else:
            if not isnum(sp.get('facing')): W('spawn has no "facing" (degrees; 0 looks south, 90 east); the world cannot tell which way to look')
            p = sp['position']; inside('spawn', p[0], p[0], p[2], p[2])

    cr = z.get('credits')
    if 'credits' in z:
        if not isinstance(cr, list) or not cr: F('zone.json: "credits" must be a non-empty list')
        else:
            for i, c in enumerate(cr):
                if isinstance(c, str) and c: W(f'credits[{i}]: plain text; give "what", "by", "license"'); continue
                miss = [k for k in ('what', 'by', 'license') if not (isinstance(c, dict) and (c.get(k) or (k == 'license' and c.get('licence'))))]
                if miss: F(f'credits[{i}]: missing {", ".join(miss)}')

    assets = z.get('assets')
    used, counted = set(), set()
    if 'assets' in z and (not isinstance(assets, list) or not assets): F('zone.json: "assets" must be a non-empty list'); assets = []
    for i, a in enumerate(assets or []):
        if not isinstance(a, dict) or not isinstance(a.get('file'), str): F(f'assets[{i}]: needs a "file"'); continue
        f = a['file']; tag = f'assets[{i}] {a.get("label") or f}'
        if f.startswith('/') or '..' in f.split('/'): F(f'{tag}: file path must stay inside the zone folder'); continue
        if f not in glbs: F(f'{tag}: file "{f}" is not in the zone folder (names are case-sensitive)'); continue
        used.add(f); g = glbs[f]
        places = []
        if 'instances' in a:
            ins = a['instances']
            if not (isinstance(ins, list) and ins and all(isvec(v, 5) for v in ins)):
                F(f'{tag}: "instances" must be a list of [x,y,z,turn,scale]'); continue
            places = [([v[0], v[1], v[2]], [0, v[3], 0], [v[4]] * 3) for v in ins]
            if a.get('animation'): F(f'{tag}: do not use "instances" on an animated file')
        else:
            pos, rot, scl = a.get('position'), a.get('rotation', [0, 0, 0]), a.get('scale', 1)
            if not isvec(pos): F(f'{tag}: "position" must be [x,y,z]'); continue
            if not isvec(rot): F(f'{tag}: "rotation" must be [x,y,z] in degrees'); continue
            if isnum(scl): scl = [scl] * 3
            elif not isvec(scl): F(f'{tag}: "scale" must be a number or [x,y,z]'); continue
            places = [(pos, rot, scl)]
        if any(s <= 0 for p in places for s in p[2]): F(f'{tag}: scale must be above 0'); continue
        stats['tris'] += g['tris'] * len(places)
        # counted like the architect: one still file reused is instanced (once); animated copies each count
        if a.get('animation') or g['skinned']: stats['draws'] += g['draws']
        elif f not in counted: counted.add(f); stats['draws'] += g['draws']
        if not g['bbox']: continue
        worst = None
        for pos, rot, scl in places:
            lo, hi = place(g['bbox'], pos, rot, scl)
            if worst is None: worst = [lo[:], hi[:]]
            else: worst = [[min(a_, b) for a_, b in zip(worst[0], lo)], [max(a_, b) for a_, b in zip(worst[1], hi)]]
            big = max(hi[d] - lo[d] for d in range(3))
            if big < 0.01: F(f'{tag}: only {big*1000:.1f} mm across; wrong units or scale'); break
        (lo, hi) = worst
        msg = F if not g['skinned'] else W
        if hi[1] > MAX_HEIGHT + 0.5 and zid not in WORLD_ZONES: msg(f'{tag}: reaches {hi[1]:.1f} m high, limit {MAX_HEIGHT:g}')
        if zid not in WORLD_ZONES:
            x0, x1, z0, z1 = lo[0], hi[0], lo[2], hi[2]
            (inside if not g['skinned'] else (lambda *_: None))(tag, x0, x1, z0, z1)

    # origin / scale sanity, per model file (in the file's own space)
    for rel, g in sorted(glbs.items()):
        if not g['bbox'] or zid in WORLD_ZONES: continue
        lo, hi = g['bbox']; dx, dy, dz = (hi[d] - lo[d] for d in range(3))
        cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        note = W
        if max(dx, dy, dz) > 250: F(f'{rel}: {max(dx,dy,dz):.0f} m across; model is not in metres')
        offx, offz = abs(cx), abs(cz)
        if offx > max(1.0, 0.25 * dx) or offz > max(1.0, 0.25 * dz):
            note(f'{rel}: origin is not at the centre (model centre is x {cx:.2f}, z {cz:.2f} m from origin); set origin at ground centre and apply transforms')
        elif offx > max(0.25, 0.1 * dx) or offz > max(0.25, 0.1 * dz):
            W(f'{rel}: origin a little off centre (x {cx:.2f}, z {cz:.2f} m)')
        if lo[1] < -max(0.5, 0.25 * dy):
            note(f'{rel}: sunk under the ground (lowest point is y {lo[1]:.2f} m); put the origin at ground centre')
        elif abs(lo[1]) > 0.1: W(f'{rel}: lowest point is y {lo[1]:.2f} m, contract wants the origin on the ground')

    unused = sorted(set(glbs) - used)
    if unused: W(f'{len(unused)} .glb not listed in assets: {", ".join(unused[:6])}')
    stats['files'] = len(used); stats['bytes'] = sum(glbs[f]['bytes'] for f in used)
    if stats['tris'] > ZONE_TRI: F(f'whole zone: {stats["tris"]:,} triangles with repeats, limit {ZONE_TRI:,}')
    if stats['draws'] > ZONE_DRAWS: F(f'whole zone: {stats["draws"]} draw calls (meshes x materials), limit {ZONE_DRAWS}; join parts or use "instances"')
    mb = stats['bytes'] / 1048576
    if stats['bytes'] > ZONE_BYTES: F(f'whole zone: {mb:.1f} MB download, limit 25 MB')
    elif stats['bytes'] > AIM_BYTES: W(f'whole zone: {mb:.1f} MB download (aim for 10)')

    L = z.get('lights', [])
    if isinstance(L, list) and len(L) > 4: F(f'zone.json: {len(L)} lights, at most 4')
    for i, c in enumerate(z.get('colliders', []) or []):
        if not (isinstance(c, dict) and all(isnum(c.get(k)) for k in ('minX', 'maxX', 'minZ', 'maxZ'))):
            F(f'colliders[{i}]: needs minX, maxX, minZ, maxZ')
        elif c['minX'] >= c['maxX'] or c['minZ'] >= c['maxZ']: F(f'colliders[{i}]: min must be below max')
    for i, c in enumerate(z.get('floors', []) or []):
        if not (isinstance(c, dict) and all(isnum(c.get(k)) for k in ('minX', 'maxX', 'minZ', 'maxZ', 'y'))):
            F(f'floors[{i}]: needs minX, maxX, minZ, maxZ, y'); continue
        if 'yTo' in c and isnum(c['yTo']):
            run = c['maxX'] - c['minX'] if c.get('axis') == 'x' else c['maxZ'] - c['minZ']
            if run <= 0 or abs(c['yTo'] - c['y']) / run > 1 / 3 + 1e-6: F(f'floors[{i}]: ramp steeper than 1 in 3')
    for i, s in enumerate(z.get('stations', []) or []):
        if not (isinstance(s, dict) and s.get('id') and s.get('label') and isvec(s.get('position'))):
            F(f'stations[{i}]: needs id, label, position')
    for i, s in enumerate(z.get('agents', []) or []):
        if not (isinstance(s, dict) and isvec(s.get('position'))): F(f'agents[{i}]: needs position')
    # the architect's own checker decides what gets loaded: anything it refuses is a failure here too
    gate = os.path.join(HERE, 'validate-zone.mjs')
    node = shutil.which('node') or '/opt/homebrew/bin/node'
    if os.path.isfile(gate) and os.path.isfile(node):
        try:
            out = json.loads(subprocess.run([node, gate, folder, '--json'], capture_output=True, text=True, timeout=60).stdout)
            for e in out.get('errors', []): F(f'architect check: {e}')
        except Exception as e: W(f'ONLY ONE CHECKER RAN: validate-zone.mjs failed ({type(e).__name__})')
    else: W('ONLY ONE CHECKER RAN: node or validate-zone.mjs is missing')
    return fails, warns, stats


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--json']
    if not args: print(__doc__); sys.exit(2)
    bad, out = False, []
    for d in args:
        f, w, s = validate(d); bad |= bool(f)
        if '--json' in sys.argv: out.append({'folder': d, 'pass': not f, 'fails': f, 'warnings': w, 'stats': s}); continue
        print(f'{"FAIL" if f else "PASS"}  {d}')
        print(f'  id={s["id"]} status={s["status"]} files={s["files"]} triangles={s["tris"]:,} draws={s["draws"]} MB={s["bytes"]/1048576:.1f}')
        for x in f: print('  FAIL:', x)
        for x in w: print('  warn:', x)
    if '--json' in sys.argv: print(json.dumps(out))
    sys.exit(1 if bad else 0)
