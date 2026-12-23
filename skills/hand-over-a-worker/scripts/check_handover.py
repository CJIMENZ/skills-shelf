"""check_handover.py CHECKPOINT.md : can a stranger take over from this page alone? Read-only. Exit 0 = yes on the points a script can see.
Looks for: about 1,000 words, a date and clock time, done / not allowed / next / running / what filled my context, and that every full path in it exists."""
import os, re, sys
t = open(sys.argv[1], encoding='utf-8').read(); bad = 0
def ok(c, m, warn=False):
    global bad; bad += not c and not warn; print('ok  ' if c else 'LOOK' if warn else 'FIX ', m)
n = len(t.split()); ok(n <= 1000, f'{n} words (aim for 1,000; move history to CHECKPOINT-HISTORY.md)', warn=True)
ok(re.search(r'(Dec|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov)\w* \d{1,2}|20\d\d-\d\d-\d\d', t) and re.search(r'\d{1,2}:\d\d', t), 'date and time of writing')
for name, rx in (('what is done', r'\b(done|landed|live|finished)\b'), ('what is held or not allowed', r'\b(held|hold|never|not allowed|do not)\b'), ('the next steps', r'\bnext\b'), ('what is still running', r'\b(running|watcher|nothing of mine|stopped)\b'), ('what filled my context', r'filled (my context|mine)')): ok(re.search(rx, t, re.I), name)
seen, gone = 0, []
for m in dict.fromkeys(re.findall(r'"(/(?:Users|Volumes)/[^"\n]+)"|`(/(?:Users|Volumes)/[^`\n]+)`|(?<![\w"`/])(/(?:Users|Volumes)/[^\s"`,;)|]+)', t)):
    p = next(x for x in m if x).rstrip('.:'); 
    if re.search(r'[<>*{}$]|\.\.\.', p): continue
    while p and not os.path.exists(p) and ' ' in p: p = p.rsplit(' ', 1)[0]   # a command after the path
    seen += 1; os.path.exists(p) or gone.append(p)
ok(not gone, f'{seen} full paths, {len(gone)} not on disk (say so if one is still to be made)', warn=True)
for g in gone[:12]: print('      ', g)
sys.exit(bool(bad))
