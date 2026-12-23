#!/usr/bin/env python3
"""Does anything still point at the Drive items a plan would move or trash? Read-only apart from --out.

  find_links.py --plan plan.csv --search DIR [--search DIR ...] --out plan-checked.csv

Looks through the text files under each --search folder (catalogs, csv, json, html, scripts, notes), and inside
.xlsx and .docx, for each row's Drive ID, and for the path of each folder or file. Writes a copy of the plan with links_checked:
"none", or the files that mention it. A trash row with a link is also set to status "linked: leave", because
a link by ID breaks when that copy goes, even when an identical copy is kept. Moves keep their ID, so for
them only a path mention matters. Export shared sheets first and put them under a --search folder.
Files over --max-mb and files that cannot be read are counted: they were NOT checked.
"""
import argparse, csv, os, re, sys, zipfile
TEXT = {".csv", ".tsv", ".json", ".jsonl", ".md", ".txt", ".html", ".htm", ".js", ".ts", ".tsx", ".py", ".sh", ".yaml", ".yml", ".toml", ".xml", ".ini", ".plist"}
SKIP = {"node_modules", ".git", ".venv", "target", "__pycache__"}
SECRET = re.compile(r"(^\.env|vault|token|credential|secret|passw|rclone\.conf|\.pem$|\.key$)", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True); ap.add_argument("--search", action="append", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--ignore", action="append", default=[], help="folder not to count, such as this job's own; repeatable"); ap.add_argument("--max-mb", type=float, default=50)
    o = ap.parse_args()
    if os.path.exists(o.out): sys.exit("--out exists already")
    rows = list(csv.DictReader(open(o.plan, newline="")))
    if not rows: sys.exit("the plan is empty")
    ignore = {os.path.realpath(x) for x in o.ignore}; mine = {os.path.realpath(o.plan)}
    want = {}
    for i, r in enumerate(rows):
        for key in ([r["source_id"]] if r["action"] == "trash-duplicate" else []) + [r["source_path"]]:
            if len(key) >= 8: want.setdefault(key.encode(), []).append(i)
    hits, read, missed = {}, 0, 0
    for top in o.search:
        if not os.path.isdir(top): sys.exit("no such folder: " + top)
        for d, ds, fs in os.walk(top):
            ds[:] = [x for x in ds if x not in SKIP and os.path.realpath(os.path.join(d, x)) not in ignore]
            for f in fs:
                p, e = os.path.join(d, f), os.path.splitext(f)[1].lower()
                if (e not in TEXT and e not in (".xlsx", ".docx")) or SECRET.search(f) or os.path.realpath(p) in mine: continue
                try:
                    if os.path.getsize(p) > o.max_mb * 1e6: missed += 1; continue
                    if e in (".xlsx", ".docx"):
                        with zipfile.ZipFile(p) as z: data = b"\n".join(z.read(n) for n in z.namelist() if n.endswith((".xml", ".rels")))
                    else: data = open(p, "rb").read()
                except (OSError, zipfile.BadZipFile): missed += 1; continue
                read += 1
                for key, who in want.items():
                    if key in data:
                        for i in who: hits.setdefault(i, []).append(p)
    if not read: sys.exit("no readable text files under --search: nothing was checked")
    cols = list(rows[0]) + ([] if "links_checked" in rows[0] else ["links_checked"])
    for i, r in enumerate(rows):
        h = list(dict.fromkeys(hits.get(i, [])))
        r["links_checked"] = "; ".join(h[:5]) + (f"; and {len(h) - 5} more" if len(h) > 5 else "") if h else "none"
        if h and r["action"] == "trash-duplicate": r["status"] = "linked: leave"
    with open(o.out, "w", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    print(f"{read} files read, {missed} not checked (too big or unreadable). {len(hits)} of {len(rows)} rows are mentioned somewhere. Written to {o.out}")


if __name__ == "__main__": main()
