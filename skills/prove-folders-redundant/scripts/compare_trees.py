#!/usr/bin/env python3
"""compare_trees.py - is folder A redundant, given folder B?

Usage:
  compare_trees.py A B [--exclude NAME ...] [--hash-sample N | --hash-all]
                   [--seed N] [--live-days N] [--by-top] [--out DIR] [--json]

Builds a path-and-size manifest of two folders (metadata only) and reports how
many files are identical, missing or differing. Optionally proves content on a
random sample (or all) of the path-and-size matches with SHA-256.

Read-only by default: it prints to the screen and writes nothing. With --out it
writes list files into DIR, which must already exist and must not be inside A
or B. It never deletes, moves or changes a file. No network. Standard library.

  A, B           The two folders. The question asked is "can A go, given B?",
                 so "only in A" is what would be lost.
  --exclude NAME Skip any directory or file with this exact name, at any depth
                 (repeatable). Example: --exclude .git --exclude node_modules
  --hash-sample N  SHA-256 both copies of N randomly chosen path+size matches.
  --hash-all     Hash every path+size match (slow on large trees).
  --seed N       Seed for the sample, so a run can be repeated. Default 1.
  --live-days N  Count files in A modified in the last N days. A folder that
                 is still being written is not a candidate for removal.
                 Default 2.
  --by-top       Also print one line per top-level folder of A.
  --out DIR      Write only-in-A.tsv, only-in-B.tsv, size-differs.tsv,
                 hash-sample.tsv and summary.json into DIR.
  --json         Print the summary as JSON instead of text.

What the classes mean
  same path+size   File exists at the same relative path in both, same byte
                   count, same type. Not content proof on its own.
  ... same mtime   Of those, modification time also equal (to the second).
  size differs     Same relative path, different byte count.
  only in A        No file at that path in B. These would be lost.
  only in B        Extra in B. Harmless for the question asked.
  placeholders     Online-only cloud files. Their size comes from metadata and
                   they are never read, so they are never hashed.

Verdict line
  IDENTICAL-BY-FULL-HASH  every file in A has a path+size twin in B and every
                          pair was hashed and is identical (--hash-all)
  CONSISTENT-BY-SAMPLE    every file in A has a path+size twin in B and every
                          sampled pair hashed identical. Files outside the
                          sample are NOT proven. Preliminary evidence only.
  NOT-PROVEN              anything else, with the reasons

Exit code: 0 IDENTICAL-BY-FULL-HASH, 3 CONSISTENT-BY-SAMPLE, 1 NOT-PROVEN,
2 bad arguments or unreadable root. No verdict is permission to delete
anything: it is evidence for the owner, and it says nothing about whether B
is safe, complete elsewhere, or restorable.

Space freed is not the same as bytes listed: on APFS, cloned files share
blocks. For real reclaimable size use a tool that reports each file's private
(unshared) bytes.
"""
import argparse
import hashlib
import json
import os
import random
import stat
import sys
import time

SF_DATALESS = 0x40000000


def walk(root, exclude):
    """Return {relpath: (size, mtime_int, type, placeholder)} and an error count."""
    out, errors = {}, 0
    root = os.path.abspath(root)

    def onerr(e):
        nonlocal errors
        errors += 1

    for dp, dns, fns in os.walk(root, followlinks=False, onerror=onerr):
        dns[:] = sorted(d for d in dns if d not in exclude)
        for fn in fns:
            if fn in exclude:
                continue
            p = os.path.join(dp, fn)
            try:
                st = os.lstat(p)
            except OSError:
                errors += 1
                continue
            if stat.S_ISLNK(st.st_mode):
                ty = "l"
            elif stat.S_ISREG(st.st_mode):
                ty = "f"
            else:
                continue
            ph = bool(ty == "f" and st.st_size > 0 and
                      ((getattr(st, "st_flags", 0) & SF_DATALESS) or getattr(st, "st_blocks", 1) == 0))
            out[os.path.relpath(p, root)] = (st.st_size, int(st.st_mtime), ty, ph)
        # symlinked directories are listed by os.walk in dns but not entered
        for d in list(dns):
            p = os.path.join(dp, d)
            if os.path.islink(p):
                try:
                    st = os.lstat(p)
                    out[os.path.relpath(p, root)] = (st.st_size, int(st.st_mtime), "l", False)
                except OSError:
                    errors += 1
    return out, errors


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def gib(n):
    return "%.2f GiB" % (n / 1024 ** 3) if n >= 1024 ** 3 else "%.1f MiB" % (n / 1024 ** 2)


def inside(child, parent):
    child, parent = os.path.realpath(child), os.path.realpath(parent)
    return child == parent or child.startswith(parent + os.sep)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="compare_trees.py",
        description="Is folder A redundant, given folder B? Path+size manifest of both, optional SHA-256 sample. Read-only.",
        epilog="No verdict is permission to delete. Exit 0 full-hash identical, 3 sample-consistent, 1 not proven, 2 error.")
    ap.add_argument("A")
    ap.add_argument("B")
    ap.add_argument("--exclude", action="append", default=[], metavar="NAME")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--hash-sample", type=int, default=0, metavar="N")
    g.add_argument("--hash-all", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--live-days", type=float, default=2.0, metavar="N")
    ap.add_argument("--by-top", action="store_true")
    ap.add_argument("--out", metavar="DIR")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    for r in (a.A, a.B):
        if not os.path.isdir(r):
            print("not a folder: %s" % r, file=sys.stderr)
            return 2
    if inside(a.A, a.B) or inside(a.B, a.A):
        print("A and B must not contain each other", file=sys.stderr)
        return 2
    if a.out:
        if not os.path.isdir(a.out):
            print("--out folder does not exist: %s" % a.out, file=sys.stderr)
            return 2
        if inside(a.out, a.A) or inside(a.out, a.B):
            print("--out must not be inside A or B", file=sys.stderr)
            return 2

    t0 = time.time()
    exclude = set(a.exclude)
    A, errA = walk(a.A, exclude)
    B, errB = walk(a.B, exclude)

    same, same_mtime, differ, only_a, only_b = [], 0, [], [], []
    b_same = b_differ = b_only_a = b_only_b = 0
    for rel, (sz, mt, ty, ph) in A.items():
        if rel in B:
            bs, bmt, bty, bph = B[rel]
            if bs == sz and bty == ty:
                same.append(rel)
                b_same += sz
                same_mtime += 1 if bmt == mt else 0
            else:
                differ.append(rel)
                b_differ += sz
        else:
            only_a.append(rel)
            b_only_a += sz
    for rel, (sz, mt, ty, ph) in B.items():
        if rel not in A:
            only_b.append(rel)
            b_only_b += sz

    cutoff = time.time() - a.live_days * 86400
    live = [rel for rel, v in A.items() if v[1] >= cutoff]
    newest = max((v[1] for v in A.values()), default=0)
    ph_a = sum(1 for v in A.values() if v[3])
    ph_b = sum(1 for v in B.values() if v[3])

    # hashing
    hash_rows, hashed, hash_same, hash_skipped = [], 0, 0, 0
    cands = sorted(r for r in same if A[r][2] == "f")
    if a.hash_all:
        picks = cands
    elif a.hash_sample > 0:
        rnd = random.Random(a.seed)
        picks = cands if len(cands) <= a.hash_sample else sorted(rnd.sample(cands, a.hash_sample))
    else:
        picks = []
    for rel in picks:
        if A[rel][3] or B[rel][3]:
            hash_skipped += 1
            hash_rows.append((rel, "SKIPPED-PLACEHOLDER", "-", "-"))
            continue
        try:
            ha = sha256_of(os.path.join(a.A, rel))
            hb = sha256_of(os.path.join(a.B, rel))
        except OSError as e:
            hash_skipped += 1
            hash_rows.append((rel, "SKIPPED-UNREADABLE", "-", "-"))
            continue
        hashed += 1
        ok = ha == hb
        hash_same += 1 if ok else 0
        hash_rows.append((rel, "IDENTICAL" if ok else "DIFFERENT", ha, hb))

    reasons = []
    if only_a:
        reasons.append("%d files (%s) exist only in A" % (len(only_a), gib(b_only_a)))
    if differ:
        reasons.append("%d files differ in size" % len(differ))
    if errA or errB:
        reasons.append("%d paths could not be read" % (errA + errB))
    if hashed and hash_same != hashed:
        reasons.append("%d of %d hashed pairs differ in content" % (hashed - hash_same, hashed))
    if not (a.hash_all or a.hash_sample):
        reasons.append("no content hashing was requested (path and size only)")
    elif not picks:
        reasons.append("nothing to hash: no file matched by path and size")
    elif hashed == 0:
        reasons.append("no pair could be hashed")
    if hash_skipped:
        reasons.append("%d sampled pairs were skipped (placeholder or unreadable)" % hash_skipped)
    if not A:
        reasons.append("A has no files")
    if reasons:
        verdict = "NOT-PROVEN"
    elif a.hash_all:
        verdict = "IDENTICAL-BY-FULL-HASH"
    else:
        verdict = "CONSISTENT-BY-SAMPLE"
        if hashed < len(cands):
            reasons.append("%d of %d matched files were hashed; the other %d are not content-proven"
                           % (hashed, len(cands), len(cands) - hashed))

    summary = {
        "A": os.path.abspath(a.A), "B": os.path.abspath(a.B), "excluded_names": sorted(exclude),
        "files_A": len(A), "bytes_A": sum(v[0] for v in A.values()),
        "files_B": len(B), "bytes_B": sum(v[0] for v in B.values()),
        "same_path_size": len(same), "same_path_size_bytes": b_same, "same_path_size_mtime": same_mtime,
        "size_differs": len(differ), "size_differs_bytes_A": b_differ,
        "only_in_A": len(only_a), "only_in_A_bytes": b_only_a,
        "only_in_B": len(only_b), "only_in_B_bytes": b_only_b,
        "placeholders_A": ph_a, "placeholders_B": ph_b,
        "unreadable_A": errA, "unreadable_B": errB,
        "A_modified_last_days": a.live_days, "A_files_modified_recently": len(live),
        "A_newest_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(newest)) if newest else None,
        "hash_mode": "all" if a.hash_all else ("sample" if a.hash_sample else "none"),
        "hash_seed": a.seed, "hashed_pairs": hashed, "hashed_identical": hash_same,
        "hash_skipped": hash_skipped,
        "verdict": verdict, "reasons": reasons, "seconds": round(time.time() - t0, 1),
    }

    if a.out:
        def dump(name, rels, side):
            with open(os.path.join(a.out, name), "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write("relpath\tbytes\tmtime\ttype\n")
                for rel in sorted(rels):
                    sz, mt, ty, ph = side[rel]
                    f.write("%s\t%d\t%d\t%s\n" % (rel, sz, mt, ty))
        dump("only-in-A.tsv", only_a, A)
        dump("only-in-B.tsv", only_b, B)
        with open(os.path.join(a.out, "size-differs.tsv"), "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write("relpath\tbytes_A\tbytes_B\n")
            for rel in sorted(differ):
                f.write("%s\t%d\t%d\n" % (rel, A[rel][0], B[rel][0]))
        with open(os.path.join(a.out, "hash-sample.tsv"), "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write("relpath\tresult\tsha256_A\tsha256_B\n")
            for row in hash_rows:
                f.write("\t".join(row) + "\n")
        with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=1)

    if a.json:
        print(json.dumps(summary, indent=1))
    else:
        s = summary
        print("A: %s   %d files, %s" % (s["A"], s["files_A"], gib(s["bytes_A"])))
        print("B: %s   %d files, %s" % (s["B"], s["files_B"], gib(s["bytes_B"])))
        if exclude:
            print("excluded names: %s" % ", ".join(sorted(exclude)))
        print()
        print("same path+size : %7d files  %s   (same mtime too: %d)" % (len(same), gib(b_same), same_mtime))
        print("size differs   : %7d files  %s in A" % (len(differ), gib(b_differ)))
        print("only in A      : %7d files  %s   <- would be lost if A went" % (len(only_a), gib(b_only_a)))
        print("only in B      : %7d files  %s" % (len(only_b), gib(b_only_b)))
        if ph_a or ph_b:
            print("placeholders   : %d in A, %d in B (online-only; never read)" % (ph_a, ph_b))
        if errA or errB:
            print("unreadable     : %d in A, %d in B" % (errA, errB))
        print("A modified in the last %g days: %d files; newest %s" % (a.live_days, len(live), s["A_newest_mtime"]))
        if picks:
            print("content check  : %d pairs hashed (%s, seed %d): %d identical, %d different, %d skipped" % (
                hashed, s["hash_mode"], a.seed, hash_same, hashed - hash_same, hash_skipped))
        if a.by_top:
            tops = {}
            for rel, (sz, mt, ty, ph) in A.items():
                k = rel.split(os.sep, 1)[0] if os.sep in rel else "(root files)"
                t = tops.setdefault(k, [0, 0, 0, 0, 0, 0])
                t[0] += 1
                t[1] += sz
                if rel in B and B[rel][0] == sz and B[rel][2] == ty:
                    t[2] += 1
                elif rel in B:
                    t[4] += 1
                else:
                    t[3] += 1
                    t[5] += sz
            print()
            print("By top-level folder of A (files, size, same, only-in-A, differs, only-in-A size):")
            for k in sorted(tops, key=lambda k: -tops[k][1]):
                t = tops[k]
                print("  %-40s %7d  %10s  same %7d  onlyA %6d  differ %5d  %s" % (
                    k[:40], t[0], gib(t[1]), t[2], t[3], t[4], gib(t[5])))
        print()
        print("VERDICT: %s" % verdict)
        for r in reasons:
            print("  - %s" % r)
        if live:
            print("  ! A has %d files modified in the last %g days: it may still be in use." % (len(live), a.live_days))
        if a.out:
            print("lists written to %s" % os.path.abspath(a.out))
        print("(%.1f s. Evidence only: nothing was changed, and removing anything needs the owner's yes.)" % s["seconds"])
    return {"IDENTICAL-BY-FULL-HASH": 0, "CONSISTENT-BY-SAMPLE": 3}.get(verdict, 1)


if __name__ == "__main__":
    sys.exit(main())
