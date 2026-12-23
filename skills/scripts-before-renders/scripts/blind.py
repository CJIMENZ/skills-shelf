#!/usr/bin/env python3
"""blind.py JOB_FOLDER SCRIPT.md...   Make copies a judge can read without knowing who wrote them.
Writes JOB_FOLDER/blind/Snn.md in shuffled order and JOB_FOLDER/KEY.json (never show it to a judge).
JOB_FOLDER/drop.txt, optional: one pattern a line; every line of a script that matches is left out (writer, rank, internal names, job numbers).
JOB_FOLDER/swap.tsv, optional: pattern, tab, replacement (names a judge must not see).
It prints what was removed from each script and stops if more than a tenth of the words went: a loose pattern once cut three scripts short."""
import json, os, random, re, sys
if len(sys.argv) < 3: sys.exit(__doc__)
J, src = sys.argv[1], sys.argv[2:]; rd = lambda n: [l.rstrip('\n') for l in open(f'{J}/{n}', encoding='utf-8') if l.strip()] if os.path.exists(f'{J}/{n}') else []
drop = [re.compile(x, re.I) for x in rd('drop.txt')]; swap = [l.split('\t', 1) for l in rd('swap.tsv')]
if os.path.exists(J + '/KEY.json'): sys.exit('STOP: KEY.json exists. A second round needs its own folder, or old sheets would be read under new numbers.')
out, bad = [], 0
for p in src:
    t = open(p, encoding='utf-8').read(); gone = [l for l in t.split('\n') if any(d.search(l) for d in drop)]
    b = '\n'.join(l for l in t.split('\n') if l not in gone)
    for a, z in swap: b = re.sub(a, z, b)
    share = 1 - sum(len(l.split()) for l in t.split('\n') if l not in gone) / max(1, len(t.split())); bad += share > .10
    print(f"{'TOO MUCH' if share > .10 else 'ok':<8} {share:4.0%} removed, {len(gone)} lines  {p}"); [print('           -', g.strip()[:110]) for g in gone]
    title = re.search(r'^# *(.+)$', t, re.M); out.append((p, b, title[1].strip() if title else os.path.basename(p)))
if bad: sys.exit('STOP: nothing written. Tighten drop.txt.')
ids = [f'S{i:02d}' for i in range(1, len(out) + 1)]; random.shuffle(ids); os.makedirs(J + '/blind', exist_ok=True); os.makedirs(J + '/sheets', exist_ok=True); key = {}
for i, (p, b, title) in zip(ids, out): open(f'{J}/blind/{i}.md', 'w', encoding='utf-8').write(b); key[i] = {'src': os.path.abspath(p), 'title': title}
json.dump(dict(sorted(key.items())), open(J + '/KEY.json', 'w'), indent=1); print('wrote', len(key), 'blind copies. Read one from top to bottom before any judge does.')
