#!/usr/bin/env python3
"""apply_set.py SET check | rehearse | apply [--write] | undo [--write]
SET is a folder with set.json: {"files": [{"live": "/full/path", "before": "before/x", "after": "after/x"}]}
A new file has "before": null. Every "live" is one file, given by its full path.
check     is each live file still the one the change was made on? Writes nothing.
rehearse  apply and undo on copies in SET/rehearsal-<time>/, comparing each step. The live files are only read.
apply     dry run unless --write. Stops on any difference, backs up to SET/backup-<time>/, then swaps each file and compares.
undo      dry run unless --write. Stops if someone changed a file after the apply, so later work is never lost."""
import filecmp, json, os, re, shutil, sys, time
if len(sys.argv) < 3 or sys.argv[2] not in ('check', 'rehearse', 'apply', 'undo'): sys.exit(__doc__)
S, cmd, write = os.path.abspath(sys.argv[1]), sys.argv[2], '--write' in sys.argv
files = json.load(open(S + '/set.json'))['files']
same = lambda a, b: os.path.isfile(a) and os.path.isfile(b) and filecmp.cmp(a, b, shallow=False)
old = lambda f: f['before'] and os.path.join(S, f['before'])
new = lambda f: os.path.join(S, f['after'])
stamp = time.strftime('%Y%m%d-%H%M%S')
def stop(why): sys.exit('STOP: ' + why + '. Nothing was changed.')
assert files, 'set.json names no files'
for f in files:
    if not os.path.isabs(f['live']): stop('not a full path: ' + f['live'])
    if re.search(r'(^|/)(\.env[^/]*|[^/]*(vault|secret|token|credential)[^/]*|rclone\.conf|[^/]*\.(pem|key))(/|$)', f['live'], re.I): stop('this looks like a secrets file: ' + f['live'])
    for p in (old(f), new(f)):
        if p and not os.path.isfile(p): stop('missing in the set: ' + p)
    if os.path.islink(f['live']): stop('live path is a link: ' + f['live'])
if len({f['live'] for f in files}) != len(files): stop('a live file is named twice')
def swap(src, dst):
    t = dst + '.applyset-tmp'; shutil.copyfile(src, t)
    if os.path.exists(dst): shutil.copymode(dst, t)
    else: shutil.copymode(src, t)
    os.replace(t, dst); assert same(src, dst), 'copy differs: ' + dst
def fits(where):
    """Lines that say why the change does not fit."""
    bad = []
    for f in files:
        l = where(f)
        if old(f) is None: bad += [l + ' already exists'] if os.path.exists(l) else [] if os.path.isdir(os.path.dirname(l)) else [os.path.dirname(l) + ' is not a folder']
        elif not os.path.exists(l): bad.append(l + ' is gone')
        elif not same(old(f), l): bad.append(l + (' is already changed to the new version' if same(new(f), l) else ' changed since this set was made'))
    return bad
def put(where):
    done = []
    try:
        for f in files: swap(new(f), where(f)); done.append(f)
    except Exception as e:
        back(where, done); sys.exit(f'STOP: {e}. The files already swapped were put back.')
def back(where, which):
    for f in which:
        if old(f): swap(old(f), where(f))
        else: os.remove(where(f))
live = lambda f: f['live']
if cmd == 'check':
    bad = fits(live)
    if bad: stop('; '.join(bad))
    print(f'fits: {len(files)} files, each still the version the change was made on')
elif cmd == 'rehearse':
    R = f'{S}/rehearsal-{stamp}'; os.makedirs(R); copy = lambda f: f'{R}/{files.index(f)}-{os.path.basename(f["live"])}'
    bad = fits(live)
    for f in files:
        if old(f): shutil.copyfile(old(f), copy(f))
    put(copy); assert all(same(new(f), copy(f)) for f in files)
    back(copy, files); assert all(same(old(f), copy(f)) if old(f) else not os.path.exists(copy(f)) for f in files)
    print(f'rehearsed on copies: applied and undone, {len(files)} files match at both steps'); print('live now: ' + ('fits' if not bad else 'DOES NOT FIT: ' + '; '.join(bad)))
elif cmd == 'apply':
    bad = fits(live)
    if bad: stop('; '.join(bad))
    for f in files: print('change' if old(f) else 'add   ', f['live'])
    if not write: sys.exit(print('dry run, nothing written; add --write') or 0)
    B = f'{S}/backup-{stamp}'; os.makedirs(B)
    for i, f in enumerate(files):
        if old(f): shutil.copy2(f['live'], f'{B}/{i}-{os.path.basename(f["live"])}')
    put(live); print(f'applied {len(files)} files. Backup: {B}. Undo: python3 {os.path.abspath(__file__)} "{S}" undo --write')
else:
    late = [f['live'] for f in files if not same(new(f), f['live'])]
    if late: stop('not the version this set put there: ' + '; '.join(late))
    for f in files: print('put back' if old(f) else 'take away', f['live'])
    if not write: sys.exit(print('dry run, nothing written; add --write') or 0)
    K = f'{S}/undone-{stamp}'; os.makedirs(K)
    for i, f in enumerate(files): shutil.copy2(f['live'], f'{K}/{i}-{os.path.basename(f["live"])}')
    back(live, files); print('undone and compared. The removed versions are in', K)
