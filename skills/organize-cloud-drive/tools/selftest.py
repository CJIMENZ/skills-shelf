#!/usr/bin/env python3
"""Offline test of organize.py, plan_duplicates.py and find_links.py against a made-up Drive held in one
temporary json file. rclone itself is never called and nothing real is touched.   Usage: selftest.py"""
import csv, json, os, shutil, subprocess, sys, tempfile
if len(sys.argv) > 1: print(__doc__); sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
T = os.path.dirname(os.path.abspath(__file__)); top = tempfile.mkdtemp(prefix="organize-selftest-"); db = top + "/drive.json"
FAKE = '''#!%s
import json, os, sys
DB = %r; d = json.load(open(DB)); a = sys.argv[1:]; pos = []; skip = False
for i, x in enumerate(a):
    if skip: skip = False; continue
    if x in ("--tpslimit", "--retries", "--drive-metadata-permissions"): skip = True; continue
    if not x.startswith("-"): pos.append(x)
strip = lambda p: p.split(":", 1)[1]
up = lambda p: p.rsplit("/", 1)[0] if "/" in p else ""
def item(x): return dict(Path=x["p"], Name=x["p"].rsplit("/", 1)[-1], Size=-1 if x.get("dir") else x["s"], IsDir=bool(x.get("dir")), ID=x["id"], Hashes={} if x.get("dir") else {"md5": x["m"]}, ModTime="2026", Metadata={"permissions": json.dumps([{"role": "owner"}] + ([{"role": "reader"}] if x.get("shared") else []))})
if pos[0] == "lsjson":
    f = strip(pos[1])
    if "-R" in a: print(json.dumps([item(x) for x in d if not x.get("dir") and not x.get("trash")])); sys.exit()
    if f and not any(x["p"] == f and x.get("dir") for x in d): sys.exit(3)
    t = "--drive-trashed-only" in a
    print(json.dumps([item(x) for x in d if up(x["p"]) == f and bool(x.get("trash")) == t and (x.get("dir") or "--dirs-only" not in a)]))
elif pos[0] == "moveto":
    s, n = strip(pos[1]), strip(pos[2])
    for x in d:
        if x["p"] == s or x["p"].startswith(s + "/"): x["p"] = n + x["p"][len(s):]
elif pos[:2] == ["backend", "moveid"]:
    [x for x in d if x["id"] == pos[3]][0]["p"] = strip(pos[4])
elif pos[0] == "deletefile":
    assert "--drive-use-trash=true" in a
    [x for x in d if x["p"] == strip(pos[1]) and not x.get("trash")][0]["trash"] = True
else: sys.exit(9)
json.dump(d, open(DB, "w"))
''' % (sys.executable, db)
fk = top + "/rclone"; open(fk, "w").write(FAKE); os.chmod(fk, 0o755); os.environ["RCLONE_BIN"] = fk
f = lambda p, i, m="a", s=500000, **k: dict(p=p, id="id-" + i.ljust(12, "0"), s=s, m=m, **k)
json.dump([f("Keep", "D1", dir=1), f("Shared", "D2", dir=1, shared=1), f("Left alone", "D3", dir=1), f("Loose", "D4", dir=1),
           f("Keep/v.mp4", "K1"), f("v (1).mp4", "X1"), f("Keep/w.mp4", "K2", "b"), f("w copy.mp4", "X2", "b"), f("Left alone/v.mp4", "S1"),
           f("doc.pdf", "M1", "c"), f("doc2.pdf", "M2", "d"), f("Keep/taken.pdf", "T1", "e"), f("taken.pdf", "T2", "f"), f("Loose/n.txt", "N1", "g")], open(db, "w"))
run = lambda tool, *a: subprocess.run([sys.executable, "-B", f"{T}/{tool}", *a], capture_output=True, text=True)
def ok(name, c, p=None):
    print(("PASS  " if c else "FAIL  ") + name)
    if not c: print((p.stdout + p.stderr)[-2500:] if p else ""); raise SystemExit(1)
state = lambda: {x["id"].rstrip("0"): ("TRASH" if x.get("trash") else x["p"]) for x in json.load(open(db))}
try:
    ls = top + "/listing.json"; open(ls, "w").write(subprocess.run([fk, "lsjson", "-R", "gdrive:"], capture_output=True, text=True).stdout)
    plan = top + "/plan.csv"; p = run("plan_duplicates.py", ls, "--out", plan, "--keep-first", "Keep/", "--leave", "Left alone")
    rows = list(csv.DictReader(open(plan))); ok("exact duplicates found, protected folder left out", sorted(r["source_path"] for r in rows) == ["v (1).mp4", "w copy.mp4"] and all(r["status"] == "review" for r in rows), p)
    n = len(rows)
    for src, i, m, dst, item in (("doc.pdf", "M1", "c", "Keep/doc.pdf", "file"), ("doc2.pdf", "M2", "d", "Shared/doc2.pdf", "file"), ("taken.pdf", "T2", "f", "Keep/taken.pdf", "file"), ("Loose", "D4", "", "Keep/Loose", "folder"), ("Left alone/v.mp4", "S1", "a", "Keep/s.mp4", "file"), ("doc.pdf", "M1", "wrong", "Keep/zzz.pdf", "file")):
        n += 1; rows.append(dict(rows[0], row=n, action="move", item=item, source_path=src, source_id="id-" + i.ljust(12, "0"), md5=m, destination=dst, keep_path="", keep_id=""))
    for r in rows: r["status"] = "safe now"
    def save(path, rs):
        with open(path, "w", newline="") as h: w = csv.DictWriter(h, rs[0]); w.writeheader(); w.writerows(rs)
    save(plan, rows); before = state()
    p = run("organize.py", "--protect", "Left alone", "--plan", plan, "--rows", "1-2", "--armed"); ok("a duplicate whose links were not checked is held", p.stdout.count("  HELD ") == 2 and state() == before, p)
    cat = top + "/catalogs"; os.mkdir(cat); x2 = next(r for r in rows if r["source_path"] == "w copy.mp4")["source_id"]; open(cat + "/media.csv", "w").write("film,https://drive.google.com/file/d/" + x2 + "/view\n")
    chk = top + "/checked.csv"; p = run("find_links.py", "--plan", plan, "--search", cat, "--out", chk)
    c = {r["source_path"]: r for r in csv.DictReader(open(chk))}; ok("a linked duplicate is marked leave", c["w copy.mp4"]["status"] == "linked: leave" and c["v (1).mp4"]["links_checked"] == "none", p)
    p = run("organize.py", "--protect", "Left alone", "--plan", chk); ok("dry run changes nothing and writes no receipt", p.returncode == 0 and state() == before and len(open(top + "/receipts.jsonl").readlines()) == 2, p)
    p = run("organize.py", "--protect", "Left alone", "--plan", chk, "--armed"); s = state()
    ok("unlinked duplicate trashed, linked one kept", s["id-X1"] == "TRASH" and s["id-X2"] == "w copy.mp4" and s["id-K1"] == "Keep/v.mp4", p)
    ok("file and folder moved", s["id-M1"] == "Keep/doc.pdf" and s["id-N1"] == "Keep/Loose/n.txt", p)
    ok("shared, name-taken, protected and changed rows held", p.stdout.count("  HELD ") == 4 and s["id-M2"] == "doc2.pdf" and s["id-T2"] == "taken.pdf" and s["id-S1"].startswith("Left alone"), p)
    p = run("organize.py", "--protect", "Left alone", "--plan", chk, "--armed"); ok("a second run repeats nothing", state() == s and "moved" not in p.stdout and "trashed" not in p.stdout, p)
    print("SELFTEST PASSED")
finally: shutil.rmtree(top)
