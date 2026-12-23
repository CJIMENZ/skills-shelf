#!/usr/bin/env python3
"""Build and check the videos.insert request body for ONE film, and claim the film so nobody sends it twice.
Never touches the network, holds no key. PACK is always needed: it holds title.txt, description.txt, tags.txt
  preflight.py PACK --film FILM.mp4 --sha256 APPROVED --kids yes|no --ai yes|no [--category 22] [--write NEW.json]
      dry run: prints the body and every problem. --write saves the body, only on PASS, never over a file
  preflight.py PACK --check BODY.json --film FILM.mp4 --sha256 APPROVED
      checks a saved body, and that its words match the pack
  ... --check BODY.json --claim --channel UC... --by WHO
      on PASS, writes the two marks that stop a second sender. Only the uploader runs this, just before sending
UPLOAD_PACKS = the folder that holds all packs, UPLOAD_CLAIMS = the shared claims folder (default ~/.youtube-upload-claims).
Exit 0 = PASS, 1 = REFUSED."""
import argparse, datetime, glob, hashlib, json, os, re, subprocess, sys
PACKS = os.environ.get('UPLOAD_PACKS', '')      # folder that holds every pack; empty = the folder this pack is in
CLAIMS = os.environ.get('UPLOAD_CLAIMS') or os.path.expanduser('~/.youtube-upload-claims')   # one shared place for all senders
MARKS = ('UPLOAD-RECEIPT.md', 'UPLOAD-STARTED.md')
KEYS = {'snippet': {'title', 'description', 'tags', 'categoryId', 'defaultLanguage'},
        'status': {'privacyStatus', 'selfDeclaredMadeForKids', 'containsSyntheticMedia', 'embeddable', 'license'}}

def problems(b):
    if not isinstance(b, dict): return ['the body is not a JSON object']
    sn, st = b.get('snippet'), b.get('status')
    if not isinstance(sn, dict) or not isinstance(st, dict): return ['the body needs both snippet and status']
    E = []
    if st.get('privacyStatus') != 'private':
        E.append(f"status.privacyStatus is {st.get('privacyStatus', 'MISSING')!r}, must be exactly 'private' (left out means public)")
    if 'publishAt' in st: E.append('status.publishAt is set: that makes the film public by itself later')
    for k in ('selfDeclaredMadeForKids', 'containsSyntheticMedia'):
        if not isinstance(st.get(k), bool): E.append(f'status.{k} must be true or false, not {st.get(k)!r}')
    for part in b:
        if part not in KEYS: E.append(f'unexpected part {part}')
        else: E += [f'unexpected field {part}.{k}' for k in b[part] if k not in KEYS[part] and k != 'publishAt']
    t, d, tags = sn.get('title'), sn.get('description'), sn.get('tags', [])
    if not isinstance(t, str) or not t.strip() or len(t) > 100: E.append('title must be 1 to 100 characters')
    if not isinstance(d, str) or not d.strip() or len(d) > 5000 or len(d.encode()) > 5000: E.append('description must be 1 to 5000 (counted both as characters and as bytes, the stricter wins)')
    for n, v in (('title', t), ('description', d)):
        if isinstance(v, str) and ('<' in v or '>' in v): E.append(f'{n} holds an angle bracket')
    if not isinstance(tags, list) or not all(isinstance(x, str) and x.strip() for x in tags): E.append('tags must be a list of words')
    else:
        n = sum(len(x) + (2 if ' ' in x else 0) for x in tags) + max(0, len(tags) - 1)
        if n > 500: E.append(f'tags count as {n} characters, the limit is 500')
        if any(len(x) > 100 or len(x) == 1 for x in tags) or len(set(tags)) != len(tags): E.append('a tag is over 100 characters, a single character, or repeated: YouTube may drop it silently')
    if not (isinstance(sn.get('categoryId'), str) and sn['categoryId'].isdigit()): E.append('categoryId must be a number in quotes, like "22"')
    return E

def film(path, want, long_ok):
    if not os.path.isfile(path) or os.path.islink(path): return ['the film is missing or is a link'], {}
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type:format=duration', '-of', 'json', path], capture_output=True, text=True)
    try: j = json.loads(r.stdout)
    except ValueError: j = {}
    try: sec = float(j.get('format', {}).get('duration', 0))
    except ValueError: sec = 0
    E = []
    if h.hexdigest() != want.strip().lower(): E.append('the film is NOT the approved file: its SHA-256 differs')
    if not any(s.get('codec_type') == 'video' for s in j.get('streams', [])) or sec <= 0: E.append('ffprobe finds no playable video')
    if sec > 900 and not long_ok: E.append('over 15 minutes: confirm the channel is verified for long uploads, then add --long-ok')
    return E, {'bytes': os.path.getsize(path), 'seconds': round(sec, 2), 'sha256': h.hexdigest()}

def sent_before(pack, sha):
    """marks in this pack, the shared claim for this film hash, and marks in any other pack that names the hash"""
    E = [f'{m} is in this pack' for m in MARKS if os.path.lexists(os.path.join(pack, m))]
    c = os.path.join(CLAIMS, sha + '.json')
    if os.path.lexists(c): E.append('this film is already claimed: ' + c)
    root = glob.escape(PACKS or os.path.dirname(os.path.realpath(pack)))
    for m in MARKS:
        for f in glob.glob(f'{root}/*/{m}') + glob.glob(f'{root}/*/*/{m}'):
            d = os.path.dirname(f)
            if os.path.realpath(d) == os.path.realpath(pack): continue
            for g in (f, os.path.join(d, 'upload-metadata.json')):
                if os.path.isfile(g) and sha in open(g, encoding='utf-8', errors='replace').read().lower(): E.append('another pack already has a mark for this film: ' + f); break
    return [e + '. Do not send. Go to "If it stopped halfway" in SKILL.md' for e in E]

def claim(a, sha):
    now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    row = {'started': now, 'by': a.by, 'channel': a.channel, 'film': os.path.abspath(a.film), 'sha256': sha, 'pack': os.path.abspath(a.pack)}
    c = os.path.join(CLAIMS, sha + '.json'); m = os.path.join(a.pack, 'UPLOAD-STARTED.md')
    try:
        os.makedirs(CLAIMS, exist_ok=True)
        with open(c, 'x', encoding='utf-8') as f: json.dump(row, f, indent=2)      # one winner per film, even if two start together
    except OSError as e: sys.exit(f'REFUSED: not claimed, do not send: {e}')
    try:
        with open(m, 'x', encoding='utf-8') as f: f.write('# Upload started, result not known yet\n\nDo not send this film again.\n\n' + ''.join(f'- {k}: {v}\n' for k, v in row.items()))
    except OSError as e: sys.exit(f'REFUSED: claimed in {c} but the pack mark failed, do not send: {e}')
    print('CLAIMED', c, 'and', m)

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('pack'); a.add_argument('--check'); a.add_argument('--film', required=True); a.add_argument('--sha256', required=True)
    a.add_argument('--kids', choices=['yes', 'no']); a.add_argument('--ai', choices=['yes', 'no']); a.add_argument('--category', default='22'); a.add_argument('--write')
    a.add_argument('--long-ok', action='store_true'); a.add_argument('--claim', action='store_true'); a.add_argument('--channel', default=''); a.add_argument('--by', default='')
    a = a.parse_args(); sha = a.sha256.strip().lower()
    if not re.fullmatch('[0-9a-f]{64}', sha): sys.exit('REFUSED: --sha256 must be the 64 character hash from the approval')
    if a.check and a.write: sys.exit('REFUSED: --write does not go with --check')
    if a.claim and not (a.check and re.fullmatch('UC[A-Za-z0-9_-]{22}', a.channel) and a.by.strip()): sys.exit('REFUSED: --claim needs --check BODY.json, --channel UC... and --by WHO')
    try: rd = lambda n: open(os.path.join(a.pack, n), encoding='utf-8').read().strip(); title, desc, tags = rd('title.txt'), rd('description.txt'), rd('tags.txt')
    except OSError as e: sys.exit(f'REFUSED: {e}')
    words = {'title': title.split('\n')[0].strip(), 'description': desc, 'tags': [x.strip() for x in tags.split('\n') if x.strip()]}
    if a.check:
        try: b = json.load(open(a.check, encoding='utf-8'))
        except (OSError, ValueError) as e: sys.exit(f'REFUSED: cannot read the body: {e}')
    else:
        if not a.kids or not a.ai: sys.exit('REFUSED: --kids and --ai are the owner\'s answers; there is no default')
        b = {'snippet': {**words, 'categoryId': a.category},
             'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': a.kids == 'yes', 'containsSyntheticMedia': a.ai == 'yes'}}
        print(json.dumps(b, indent=2, ensure_ascii=False))
    E = sent_before(a.pack, sha) + problems(b)
    if a.check and isinstance(b, dict) and isinstance(b.get('snippet'), dict): E += [f'{k} differs from the pack' for k in words if b['snippet'].get(k, []) != words[k]]
    fe, info = film(a.film, sha, a.long_ok); E += fe
    print('film', json.dumps(info))
    if E: print('\n'.join('REFUSED: ' + e for e in E)); sys.exit(1)
    if a.write:
        try:
            with open(a.write, 'x', encoding='utf-8') as f: json.dump(b, f, indent=2, ensure_ascii=False)
        except OSError as e: sys.exit(f'REFUSED: {e}')
        print('saved', a.write)
    print('PASS (body only): private, both declarations set, film matches, no mark found. Nothing was sent.')
    print('NOT CHECKED: the request address. Look for part=snippet,status and notifySubscribers=false yourself.')
    if a.claim: claim(a, sha)
if __name__ == '__main__': main()
