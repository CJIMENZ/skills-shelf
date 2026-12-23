#!/usr/bin/env python3
"""Check the files agents pass each other. Read-only; never runs a command or opens a web page named in them.
  check_handoff.py --split master.txt a.json b.json ...       before launch: contracts, coverage, write paths
  check_handoff.py contract.json                              before launch, one part only
  check_handoff.py contract.json handoff.json                 when the builder hands back
  check_handoff.py contract.json handoff.json verdict.json    when the checker hands back
  check_handoff.py --join joined.tsv a.tsv b.tsv ...          joined facts are the parts' rows, unchanged
Exit 0 = fit to pass on. Exit 1 = send back, with who and why. Exit 2 = wrong use."""
import datetime, json, os, re, sys

COLS = ['item', 'field', 'value', 'source', 'quote', 'read_on']
WEB = ('https://', 'http://')
bad, look = [], []
def need(ok, who, msg):
    if not ok: bad.append((who, msg))
    return bool(ok)
def end(line):
    for l in look: print('LOOK ' + l)
    for w in dict.fromkeys(w for w, _ in bad):
        print(f'SEND BACK to the {w}'); [print('  ' + m) for x, m in bad if x == w]
    if bad: sys.exit(1)
    print('FIT TO PASS ON | ' + line); sys.exit(0)
def load(p, who):
    try: d = json.load(open(p))
    except (OSError, ValueError) as e: need(False, who, f'{p}: cannot read as JSON: {e}'); end('')
    if not isinstance(d, dict): need(False, who, f'{p}: must be one JSON object'); end('')
    return d
def text(d, k, who, where): return need(isinstance(d.get(k), str) and d[k].strip(), who, f'{where}: "{k}" is missing or empty')
def rows(d, k, who, where):
    v = d.get(k)
    if isinstance(v, list) and all(isinstance(x, dict) for x in v): return v
    need(False, who, f'{where}: "{k}" must be a list of objects'); return []
def by_id(rs, who, where):
    out = {}
    for r in rs:
        i = str(r.get('id')); need(r.get('id') and i not in out, who, f'{where}: check id missing or used twice: {i}'); out[i] = r
    return out
def key(s):   # "https://www.Shop.com/" and "shop.com" are one item
    return re.sub(r'^(https?://)?(www\.)?', '', ' '.join(str(s).split()).casefold()).rstrip('/')
def names(v, where):
    """Items as {key: name}. v is a list, or the full path of a text file with one item per line."""
    if isinstance(v, str):
        try: v = [l.strip() for l in open(v) if l.strip()]
        except OSError: need(False, 'lead', f'{where}: item list not found: {v}'); return {}
    if not need(isinstance(v, list) and v, 'lead', f'{where}: "items" must name every item covered'): return {}
    out = {}
    for x in v: need(key(x) and key(x) not in out, 'lead', f'{where}: item blank or listed twice: {x}'); out[key(x)] = str(x)
    return out
def inside(p, roots):
    q = os.path.realpath(p); return any(q == r or q.startswith(r.rstrip(os.sep) + os.sep) for r in roots)
def paths(c, k): return [os.path.realpath(p) for p in c.get(k) or [] if isinstance(p, str) and os.path.isabs(p)]
def table(p, who):
    try: L = [l.rstrip('\r\n').split('\t') for l in open(p, encoding='utf-8') if l.strip()]
    except (OSError, UnicodeDecodeError) as e: need(False, who, f'cannot read facts file: {e}'); return []
    if not need(L and L[0] == COLS, who, f'{p}: first line must be, tab-separated: ' + ' '.join(COLS)): return []
    for n, r in enumerate(L[1:], 2): need(len(r) == 6, who, f'{p} line {n}: {len(r)} columns, want 6')
    return [dict(zip(COLS, map(str.strip, r))) for r in L[1:] if len(r) == 6]

def contract(p):
    c = load(p, 'lead'); w = f'contract {c.get("job") or p}'
    for k in ('job', 'goal', 'output', 'effort', 'stop_when'): text(c, k, 'lead', w)
    for k in ('read', 'write', 'do_not'): need(isinstance(c.get(k), list) and c[k], 'lead', f'{w}: "{k}" must be a list with something in it')
    for x in map(str, c.get('read') or []):
        if not x.startswith(WEB + ('web: ',)): need(os.path.isabs(x) and os.path.exists(x), 'lead', f'{w}: read path not found, or not absolute: {x}')
    for x in map(str, c.get('write') or []): need(os.path.isabs(x), 'lead', f'{w}: write path not absolute: {x}')
    need(not inside(p, paths(c, 'write')), 'lead', f'{w}: the contract sits where the builder may write; move it')
    items = names(c.get('items'), w); f = c.get('facts')
    if isinstance(f, dict):
        if text(f, 'file', 'lead', w + ' facts'): need(not os.path.isabs(f['file']), 'lead', f'{w}: facts file is a name inside the first write path')
        fs = f.get('fields', []); need(isinstance(fs, list) and all(isinstance(x, str) and x for x in fs), 'lead', f'{w}: facts "fields" must be a list of names')
        n = f.get('check', 'all'); need(n == 'all' or type(n) is int and n > 0, 'lead', f'{w}: facts "check" must be "all" or a number of rows')
    else: need(isinstance(f, str) and re.match(r'none: \S', f), 'lead', f'{w}: "facts" must describe the facts file, or say "none: why nothing is gathered"')
    ch = by_id(rows(c, 'checks', 'lead', w), 'lead', w); need(ch, 'lead', f'{w}: no checks, so "done" cannot be tested')
    for i, r in ch.items():
        for k in ('what', 'how', 'want'): text(r, k, 'lead', f'{w} check {i}')
    return c, items, ch

def facts(c, items, done):
    """Every item and field has one row; every value has a source and the words it rests on."""
    B = 'builder'; f = c['facts']; root = paths(c, 'write'); R = table(os.path.join(root[0], f['file']), B) if root else []
    seen, fields = {}, f.get('fields') or []; nf = 0
    for r in R:
        k = (key(r['item']), r['field']); w = f'facts row {r["item"]} / {r["field"]}'
        need(k[0] in items, B, f'{w}: not an item in this contract'); need(k not in seen, B, f'{w}: listed twice'); seen[k] = r
        need(r['field'] and (not fields or r['field'] in fields), B, f'{w}: not a field in this contract')
        need(r['value'], B, f'{w}: value is blank; write "not found" if it was not there')
        try: need(datetime.date.fromisoformat(r['read_on']) <= datetime.date.today(), B, f'{w}: read_on is in the future')
        except ValueError: need(False, B, f'{w}: read_on must be a date like 2026-12-23')
        s, q, none = r['source'], ' '.join(r['quote'].split()), r['value'].casefold() == 'not found'; nf += none
        if not need(s.startswith(WEB) or os.path.isabs(s), B, f'{w}: no source; give the page address or full file path' + (' that was searched' if none else '')): continue
        if not none:
            need(q, B, f'{w}: no quote; copy the exact words, or write "not found"')
            if q and r['value'].casefold() not in q.casefold(): look.append(f'{w}: value "{r["value"]}" is not in its quote')
        if os.path.isabs(s):
            if not need(inside(s, paths(c, 'read')), B, f'{w}: source is outside the contract\'s read list: {s}'): continue
            if not need(os.path.exists(s), B, f'{w}: no such source: {s}') or none or not q: continue
            if not need(os.path.isfile(s), B, f'{w}: source must be the file itself: {s}'): continue
            t = open(s, 'rb').read()
            if b'\0' in t or t[:4] == b'%PDF' or s.endswith(('.html', '.htm')): look.append(f'{w}: cannot search this kind of file; open it by hand')
            else: need(q in ' '.join(t.decode('utf-8', 'replace').split()), B, f'{w}: these words are not in {s}')
    if done:
        for i, n in items.items():
            for x in fields: need((i, x) in seen, B, f'facts: no row for {n} / {x}')
            if not fields: need(any(k[0] == i for k in seen), B, f'facts: no row for {n}')
    if nf: look.append(f'{nf} of {len(R)} rows say "not found"; the checker searches those too')
    return seen

a = sys.argv[1:]
if a[:1] == ['--split'] and len(a) > 2:
    M = names(a[1], 'master list'); P = [contract(p) for p in a[2:]]; owner, W, J = {}, [], set()
    for c, items, _ in P:
        j = str(c.get('job')); need(j not in J, 'lead', f'two contracts are called {j}'); J.add(j)
        for k, n in items.items():
            need(k in M, 'lead', f'{j}: item is not on the master list: {n}')
            need(k not in owner, 'lead', f'item in two parts: {n} ({owner.get(k)} and {j})'); owner.setdefault(k, j)
        for p in paths(c, 'write'):
            for q, o in W: need(o == j or not (inside(p, [q]) or inside(q, [p])), 'lead', f'{o} and {j} may both write in {p}')
            W.append((p, j))
    for k, n in M.items(): need(k in owner, 'lead', f'item in no part: {n}')
    end(f'{len(P)} parts | {len(M)} items, each in one part')
if a[:1] == ['--join'] and len(a) > 2:
    T = lambda p, w: [tuple(r[c] for c in COLS) for r in table(p, w)]
    j = T(a[1], 'joiner'); parts = [r for p in a[2:] for r in T(p, 'builder')]; seen = set()
    for r in parts: need((key(r[0]), r[1]) not in seen, 'lead', f'in two parts: {r[0]} / {r[1]}'); seen.add((key(r[0]), r[1]))
    for r in set(parts) - set(j): need(False, 'joiner', f'lost or changed: {r[0]} / {r[1]} = {r[2]}')
    for r in set(j) - set(parts): need(False, 'joiner', f'not in any part: {r[0]} / {r[1]} = {r[2]}')
    need(len(j) == len(set(j)), 'joiner', 'a row is repeated'); need(parts, 'lead', 'the parts hold no rows')
    end(f'{len(j)} joined rows match {len(a) - 2} parts')
if not 1 <= len(a) <= 3 or a[0].startswith('-'): print(__doc__); sys.exit(2)

c, items, want = contract(a[0]); status = 'contract'; job = c.get('job')
if bad: end('')
if len(a) > 1:
    B = 'builder'; h = load(a[1], B); status = h.get('status')
    need(h.get('job') == job, B, 'handoff: job differs from the contract'); text(h, 'made_by', B, 'handoff')
    need(status in ('done', 'partial', 'blocked'), B, 'handoff: status must be done, partial or blocked')
    made = rows(h, 'made', B, 'handoff'); need(made or status == 'blocked', B, 'handoff: nothing listed in "made"')
    for m in made:
        text(m, 'what', B, 'handoff made'); p = str(m.get('path', ''))
        if need(os.path.isabs(p) and os.path.exists(p), B, f'handoff: no such file: {p}'):
            need(os.path.isdir(p) or os.path.getsize(p), B, f'handoff: empty file: {p}')
            need(inside(p, paths(c, 'write')), B, f'handoff: outside the allowed write paths: {p}')
    got = by_id(rows(h, 'results', B, 'handoff'), B, 'handoff')
    need(set(got) <= set(want), B, f'handoff: checks nobody asked for: {sorted(set(got) - set(want))}')
    if status != 'done': text(h, 'why_stopped', B, 'handoff')
    for i in want:
        g = str(got.get(i, {}).get('got') or '').strip()
        if status == 'done': need(g, B, f'handoff: says done, but check {i} has no "got"')
        if g and g != want[i]['want'].strip(): look.append(f'check {i}: wanted "{want[i]["want"]}", got "{g}"')
    need(isinstance(h.get('not_proven'), list), B, 'handoff: "not_proven" must be a list ([] if truly none)'); text(h, 'next', B, 'handoff')
    F = facts(c, items, status == 'done') if isinstance(c['facts'], dict) and status != 'blocked' else {}
if len(a) > 2:
    C = 'checker'; v = load(a[2], C); text(v, 'checked_by', C, 'verdict'); need(v.get('job') == job, C, 'verdict: job differs from the contract')
    need(str(v.get('checked_by')).strip() not in [x.strip() for x in str(h.get('made_by')).split(',')], 'lead', 'verdict: checker and builder are the same; use a fresh checker')
    need(status == 'done', 'lead', f'the builder said {status}; only "done" goes to a checker')
    seen = by_id(rows(v, 'results', C, 'verdict'), C, 'verdict')
    need(set(seen) <= set(want), C, f'verdict: checks nobody asked for: {sorted(set(seen) - set(want))}')
    def judged(r, ok, name):
        if need(str(r.get('saw') or '').strip() and type(r.get(ok)) is bool, C, f'verdict: {name} needs "saw" and "{ok}": true or false'):
            need(r[ok], 'builder', f'{name} failed; the checker saw: {r["saw"]}')
    for i in want: judged(seen.get(i, {}), 'passes', f'check {i}')
    if F:
        done = {}
        for r in rows(v, 'rows', C, 'verdict'):
            k = (key(r.get('item')), r.get('field')); n = f'row {r.get("item")} / {r.get("field")}'
            if need(k in F and k not in done, C, f'verdict: {n} is not in the facts file, or is repeated'): done[k] = 1; judged(r, 'agrees', n)
        n = c['facts'].get('check', 'all')
        if n == 'all': [need(k in done, C, f'verdict: source not opened for {F[k]["item"]} / {F[k]["field"]}') for k in F]
        else:
            need(len(done) >= min(n, len(F)), C, f'verdict: {len(done)} rows checked, the contract asks for {n}')
            if len(done) < len(F): look.append(f'only {len(done)} of {len(F)} rows were checked; say so wherever the facts are used')
end(f'{job} | {status} | {len(items)} items | {len(want)} checks' + (' | verdict passed' if len(a) > 2 else ''))
