#!/usr/bin/env python3
"""Letter text candidates and write one combined file per judge, in swapped order.

Usage:
  python3 make_judging.py --out JUDGING_DIR --key KEY_FILE [--facts FACTS_FILE] CAND1 CAND2 [CAND3 ...]

Writes JUDGING_DIR/J1.md (candidates in letter order) and JUDGING_DIR/J2.md (reverse order).
Letters are drawn at random, so the key cannot be guessed from the order.
KEY_FILE must be outside JUDGING_DIR. Nothing is overwritten. Give judges J1.md or J2.md, never the key.
"""
import argparse, os, random, sys

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--facts")
ap.add_argument("candidates", nargs="+")
a = ap.parse_args()

def stop(msg):
    print("FAIL  " + msg); sys.exit(1)

out, key = os.path.abspath(a.out), os.path.abspath(a.key)
if len(a.candidates) < 2: stop("need at least two candidate files")
if len(a.candidates) > 8: stop("at most eight candidates")
for c in a.candidates + ([a.facts] if a.facts else []):
    if not os.path.isfile(c): stop("not a file: " + c)
if os.path.commonpath([out, key]) == out: stop("the key file must be outside the judging folder")
targets = [os.path.join(out, "J1.md"), os.path.join(out, "J2.md"), key]
for t in targets:
    if os.path.exists(t): stop("already exists, not overwritten: " + os.path.basename(t))

letters = random.sample(list("KMPQRTVX"), len(a.candidates))
pairs = sorted(zip(letters, a.candidates))
facts = open(a.facts, encoding="utf-8").read().strip() if a.facts else ""

def judge_file(name, order):
    parts = ["# Judging file " + name, "",
             "Read once, top to bottom. Candidates appear in this order: " + ", ".join(l for l, _ in order) + ".", ""]
    if facts:
        parts += ["<<< BEGIN FIXED FACTS >>>", facts, "<<< END FIXED FACTS >>>", ""]
    for l, path in order:
        parts += ["<<< BEGIN CANDIDATE %s >>>" % l, open(path, encoding="utf-8").read().strip(),
                  "<<< END CANDIDATE %s >>>" % l, ""]
    return "\n".join(parts)

os.makedirs(out, exist_ok=True)
open(targets[0], "w", encoding="utf-8").write(judge_file("J1", pairs))
open(targets[1], "w", encoding="utf-8").write(judge_file("J2", pairs[::-1]))
open(key, "w", encoding="utf-8").write("".join("%s = %s\n" % (l, os.path.abspath(p)) for l, p in pairs))
print("OK    J1.md order %s; J2.md order %s; key written outside the judging folder"
      % (", ".join(l for l, _ in pairs), ", ".join(l for l, _ in pairs[::-1])))
