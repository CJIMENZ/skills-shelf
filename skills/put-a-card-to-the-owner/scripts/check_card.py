#!/usr/bin/env python3
"""check_card.py CARD.json | FOR-YOU.json CARD_ID   Read one question card for the owner. Writes nothing.
The card uses these fields: recommendation (the question), why (the rest), plus pick (or picks.json beside the list).
FIX lines must go before it is sent. LOOK lines are for you to judge. Exit 1 if there is a FIX."""
import json, os, re, sys
if len(sys.argv) < 2: sys.exit(__doc__)
d = json.load(open(sys.argv[1])); c = next((x for x in d if x.get('id') == sys.argv[2]), None) if isinstance(d, list) and len(sys.argv) > 2 else d[0] if isinstance(d, list) else d
if not c: sys.exit('no card with that id')
P = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'picks.json'); pick = c.get('pick') or (json.load(open(P)).get(c.get('id'), {}).get('pick') if os.path.exists(P) else None)
q, w = c.get('recommendation', ''), c.get('why', ''); t = q + '\n' + w; has = lambda p, s=t: re.search(p, s, re.I); fix, look = [], []
n = len(t.split()); n > 120 and fix.append(f'{n} words; 120 is the limit')
if not q.strip().endswith('?'): fix.append('the first line is not a question')
if t.count('?') > 1: fix.append(f'{t.count("?")} question marks; ask one thing')
if not pick and not has(r'\bmy pick\b'): fix.append('no pick')
if not has(r'\b(if you say yes|a yes|yes (does|means|will|puts|sends|starts|lets|publishes|switches)|after your yes|on your yes)\b'): fix.append('does not say what a yes does')
if not has(r'\b(against|but|risk|the catch|downside|not (known|tested|checked|tried)|nobody has)\b', w): fix.append('only one side: nothing against it, and no gap')
if not has(r'\b(undo|undone|put back|switch(ed)? (back|on again)|take it down|nothing is deleted|cannot be undone|reversed)\b'): fix.append('does not say if it can be undone')
if has(r'\$ ?\d|\bprice\b|\bpay\b|\bcosts?\b|\bcredits?\b'): look.append('money: a fresh price with its time and a stop amount, or "price not known" and no yes asked')
if has(r'\bpublic|\bpublish|\blive\b|\bpost(ed)?\b|\bupload'): look.append('public: say exactly where it appears and who can see it')
if has(r'\bdelete|\bremove|\btrash\b|\bempty\b'): look.append('deletion: say what, how many, whether a proven copy exists, and that it cannot come back if so')
if has(r'/(Users|Volumes)/|\bjob \d{2,}|\bbranch\b|\bcommit\b|\bJSON\b|\bAPI\b', t): look.append('workshop words or a path in his text')
if has(r'as you (said|asked|approved)|you (already )?(said|approved)', t): look.append('his words are used as support: are they exact, and did they answer this question?')
print(f'{n} words | pick: {pick or "in the text" if has(chr(92)+"bmy pick") or pick else "none"}'); [print('FIX ', x) for x in fix]; [print('LOOK', x) for x in look]
sys.exit(bool(fix))
