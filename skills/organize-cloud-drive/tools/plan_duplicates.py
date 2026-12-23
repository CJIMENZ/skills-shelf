#!/usr/bin/env python3
"""Find exact duplicates in a saved Drive listing and write plan rows for organize.py. Changes nothing in Drive.

  rclone lsjson -R --files-only --hash --drive-skip-shortcuts gdrive: > listing.json        (read-only)
  plan_duplicates.py listing.json --out plan.csv [--keep-first "01 - "] [--leave FOLDER] [--min-kb 100]

Exact means same size and same md5 (and same sha256 where Drive gives one). The copy kept is the one under
the earliest --keep-first prefix, then the one whose name has no "(1)" or "copy", then the oldest.
Every row is written as status "review" with links_checked blank. Run find_links.py next; a person or lead
then sets "safe now". Left out: Google Docs, Sheets and Slides (no hash), small files, Mac sidecar files,
sets such as saved web pages (_files/), and anything under --leave.
"""
import argparse, collections, csv, json, re
COLS = "row action item source_path source_id size_bytes md5 destination keep_path keep_id reason status links_checked".split()
COPY = re.compile(r" ?\(\d+\)(?=\.[^.]+$|$)|\bcopy\b", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("listing"); ap.add_argument("--out", required=True)
    ap.add_argument("--keep-first", action="append", default=[], help="path prefix whose copy is preferred; repeatable, best first")
    ap.add_argument("--leave", action="append", default=[], help="folder to leave alone; repeatable")
    ap.add_argument("--min-kb", type=float, default=100)
    o = ap.parse_args()
    groups = collections.defaultdict(list)
    for x in json.load(open(o.listing)):
        md5 = (x.get("Hashes") or {}).get("md5")
        if x.get("IsDir") or not md5 or x["Size"] < o.min_kb * 1000 or x["Name"].startswith("._") or "_files/" in x["Path"]: continue
        if any(x["Path"].startswith(f.strip("/") + "/") for f in o.leave): continue
        groups[x["Size"], md5].append(x)
    def rank(x):
        first = next((i for i, p in enumerate(o.keep_first) if x["Path"].startswith(p)), len(o.keep_first))
        return first, bool(COPY.search(x["Name"])), x.get("ModTime", ""), x["Path"]
    rows = []
    for (size, md5), g in sorted(groups.items(), key=lambda kv: -kv[0][0]):
        if len({(x["Hashes"].get("sha256") or "") for x in g} - {""}) > 1: continue
        keep, *extra = sorted(g, key=rank)
        for x in extra:
            rows.append([len(rows) + 1, "trash-duplicate", "file", x["Path"], x["ID"], size, md5, "(Drive trash)", keep["Path"], keep["ID"], "same size and md5 as the kept copy", "review", ""])
    with open(o.out, "x", newline="") as f:
        w = csv.writer(f); w.writerow(COLS); w.writerows(rows)
    print(f"{len(rows)} extra copies, {sum(r[5] for r in rows)/2**30:.2f} GiB, written to {o.out}. All are status review.")


if __name__ == "__main__": main()
