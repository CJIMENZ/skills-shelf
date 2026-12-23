#!/usr/bin/env python3
"""Remove one local folder whose archive in Drive is proven complete. Run by the lead, never by the lane itself.

Default is a dry run: every check runs, the removal manifest is written, nothing is removed. --armed removes.

  remove_archived.py --job JOB NAME            check, and write JOB/removals/NAME.removal.csv
  remove_archived.py --job JOB NAME --armed    check again, then remove

NAME is the archive name without .tar (see receipts.jsonl). It refuses unless ALL of these hold now:
 1. a HASH_MATCH receipt exists, and Drive still stores that archive with the same size and SHA-256
 2. the local manifest is the one recorded in the receipt, and Drive holds the same manifest
 3. a restore test of this archive was run and every file in it matched
 4. no process of this account has anything in the folder open or uses it as its working directory
 5. every local file is in the manifest with the same size and modified time (new or changed files block it)
When armed, each file is hashed again just before it is removed; one that differs is kept. Only listed
files and links are removed, then folders that are empty. Files left out of the archive are never touched.
Removal is permanent on the Mac (no Trash). For folders under Documents, Drive's own mirror copy will
probably go too; the archive is a separate object and is not affected.
"""
import argparse, csv, hashlib, json, os, stat, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import folder_to_cloud as lane
PROTECTED = ["preservation-copy"]  # path fragments never removed by this tool; add more with --protect

def made_by_selftest(top, *paths):
    """True only if top is a private folder that selftest.py made directly in the temporary folder, and every path is inside it."""
    try: s, m = os.lstat(top), os.lstat(os.path.join(top, ".made-by-selftest"))
    except OSError: return False
    return (os.path.realpath(top) == top and os.path.dirname(top) == os.path.realpath(tempfile.gettempdir())
            and os.path.basename(top).startswith("lane-selftest-") and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode) == 0o700
            and s.st_uid == m.st_uid == os.getuid() and stat.S_ISREG(m.st_mode) and all(p.startswith(top + "/") for p in paths))

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("name"); a.add_argument("--job", required=True); a.add_argument("--protect", action="append", default=[], help="never remove a folder whose path contains this")
    a.add_argument("--armed", action="store_true")
    a.add_argument("--selftest-dir", default="", help="used by selftest.py only: its own temporary folder, the one place outside your home folder that is allowed"); o = a.parse_args(); HERE = os.path.abspath(o.job)
    jl = lambda f: [json.loads(x) for x in open(os.path.join(HERE, f))]
    bad = []; check = lambda ok, text: (print(("ok      " if ok else "REFUSED ") + text), ok or bad.append(text))
    recs = [r for r in jl("receipts.jsonl") if r["result"] == "HASH_MATCH" and r["archive"].endswith(f"/{o.name}.tar")]
    if not recs: sys.exit("REFUSED no HASH_MATCH receipt for this name")
    r = recs[-1]; folder = r["folder"]; base = r.get("base") or os.path.dirname(folder); left_out = set(r.get("excluded", []))
    real = os.path.realpath(folder)
    home = os.path.expanduser("~") + "/"
    if any(x in real for x in PROTECTED + o.protect) or real != folder or not (real.startswith(home) and real.count("/") >= 4 or o.selftest_dir and made_by_selftest(o.selftest_dir, real, os.path.realpath(HERE))): sys.exit("REFUSED this folder is protected or is not a plain project folder")
    print(f"{folder}\n  archive {r['archive']}, {r['bytes']/2**30:.2f} GiB, {r['counts']['file']:,} files\n")
    e = lane.stored(r["archive"]); h = lambda x: ((x or {}).get("Hashes") or {}).get("sha256")
    check(bool(e) and h(e) == r["sha256_sent"] == r["sha256_stored"] and e["Size"] == r["bytes"], "Drive stores the archive with the size and SHA-256 that were sent")
    msha = hashlib.sha256(open(r["manifest"], "rb").read()).hexdigest()
    check(msha == r["manifest_sha256"] and h(lane.stored(r["archive"][:-4] + ".manifest.csv")) == msha, "manifest is unchanged here and in Drive")
    t = [x for x in jl("restore-tests.jsonl") if x["archive"] == o.name] if os.path.exists(os.path.join(HERE, "restore-tests.jsonl")) else []
    check(bool(t) and all(x["matches"] for x in t), f"restore test: {sum(x['matches'] for x in t)} of {len(t)} files matched")
    use = lane.busy(folder); check(not use, "nothing in the folder is in use" + (f": {use[:5]}" if use else ""))
    m = {x["path"]: x for x in csv.DictReader(open(r["manifest"], newline="", encoding="utf-8", errors="surrogateescape"))}
    files, dirs, extra, size = [], [], [], 0
    for p, st in lane.walk(folder, left_out):
        x = m.get(os.path.relpath(p, base))
        if isinstance(st, OSError): extra.append((p, "cannot be read")); continue
        if stat.S_ISDIR(st.st_mode): dirs.append(p); continue
        if not x or x["note"] == "changed while being read": extra.append((p, "not in the archive" if not x else "changed while it was archived")); continue
        if x["type"] == "link": same = stat.S_ISLNK(st.st_mode) and os.readlink(p) == x["note"]
        else: same = stat.S_ISREG(st.st_mode) and st.st_size == int(x["size"]) and st.st_mtime == float(x["modified_epoch"])
        if not same: extra.append((p, "changed since it was archived")); continue
        files.append((p, x)); size += st.st_blocks * 512 if st.st_nlink == 1 else 0
    check(not extra, f"every local file is in the archive, unchanged ({len(files):,} covered, {len(extra)} not)")
    for p, w in extra[:20]: print("          ", w + ":", p)
    os.makedirs(os.path.join(HERE, "removals"), exist_ok=True); out = os.path.join(HERE, "removals", o.name + ".removal.csv")
    with open(out, "w", newline="", encoding="utf-8", errors="surrogateescape") as f:
        w = csv.writer(f); w.writerow(["action", "path", "size", "sha256", "archive", "manifest"])
        for p, x in files: w.writerow(["remove", p, x["size"], x["sha256"], r["archive"], r["manifest"]])
        for p, why in extra: w.writerow(["KEEP: " + why, p, "", "", "", ""])
        for p in sorted(left_out): w.writerow(["KEEP: not part of this archive", p, "", "", "", ""])
    print(f"\nremoval manifest: {out}\nwould free about {size/2**30:.2f} GiB (hard-linked files count as 0)")
    if bad: print("NOT READY: " + "; ".join(bad)); return 2
    if not o.armed: print("DRY RUN: all checks passed, nothing removed. Add --armed to remove."); return 0
    log = os.path.join(HERE, "removals", o.name + ".removed.jsonl"); gone = kept = 0
    with open(log, "a") as lf:
        for p, x in files:
            try:
                s0 = os.lstat(p)
                if x["type"] == "file":
                    g = hashlib.sha256()
                    with open(p, "rb") as f:
                        while b := f.read(1 << 22): g.update(b)
                    if g.hexdigest() != x["sha256"]: raise ValueError("content differs from the archive")
                elif os.readlink(p) != x["note"]: raise ValueError("link differs from the archive")
                s = os.lstat(p)
                if (s.st_ino, s.st_size, s.st_mtime_ns, s.st_mode) != (s0.st_ino, s0.st_size, s0.st_mtime_ns, s0.st_mode): raise ValueError("changed just now")
                os.unlink(p); gone += 1; res = "removed"
            except (OSError, ValueError) as err: kept += 1; res = f"KEPT: {err}"
            lf.write(json.dumps({"path": p, "sha256": x["sha256"], "result": res, "utc": lane.now()}) + "\n")
    for d in sorted(dirs, key=len, reverse=True):
        try: os.rmdir(d)
        except OSError: pass
    print(f"removed {gone:,} files, kept {kept}. Log: {log}. Folder still present: {os.path.exists(folder)}"); return 1 if kept else 0

if __name__ == "__main__": sys.exit(main())
