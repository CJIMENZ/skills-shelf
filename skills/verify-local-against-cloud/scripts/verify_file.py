#!/usr/bin/env python3
"""verify_file.py - size plus SHA-256 of a file, optional compare, one-line receipt.

Usage:
  verify_file.py FILE [FILE ...] [--expect HASH] [--expect-size BYTES] [--json]
                 [--md5] [--expect-md5 HASH] [--allow-download]

Read-only. No network. Standard library only.

  --expect HASH        Full 64-character SHA-256, or an abbreviated form as
                       handoffs quote it: "0123abcd...ef89" or "0123abcd…ef89"
                       (prefix and suffix), or a bare prefix of 8+ characters.
                       Only valid with a single FILE.
  --expect-size BYTES  Expected size in bytes. Only valid with a single FILE.
  --md5                Also print the MD5 (cloud drives usually report MD5, not
                       SHA-256). It appears in the note and in the JSON.
  --expect-md5 HASH    Full 32-character MD5 to compare with, as read from the
                       cloud side. Only valid with a single FILE. Implies --md5.
  --json               Print one JSON object per file instead of the text line.
  --allow-download     Hash a cloud placeholder (online-only file). Without this
                       flag a placeholder is reported as PLACEHOLDER and NOT
                       read, because reading it makes the sync client download
                       it (network use and disk use).

Receipt line (tab separated):
  STATUS  sha256  bytes  mtime(local ISO)  path  [note]

STATUS is one of:
  RECEIPT      hashed, nothing to compare against
  MATCH        hash (and size, if given) equal the expected values
  MATCH-ABBREV the abbreviated hash matches; not proof of the full hash
  SIZE-ONLY    only the size was compared and it is equal; content not proven
  MISMATCH     hash or size differs
  PLACEHOLDER  online-only cloud file, not read
  ERROR        could not read

Exit code: 0 all RECEIPT/MATCH/MATCH-ABBREV, 1 any MISMATCH, SIZE-ONLY or PLACEHOLDER,
2 any ERROR or bad arguments.
"""
import argparse
import hashlib
import json
import os
import stat
import sys
import time

SF_DATALESS = 0x40000000  # macOS: file content is not on this disk


def is_placeholder(st):
    """True when the file's bytes are not stored locally (cloud online-only)."""
    flags = getattr(st, "st_flags", 0)
    if flags & SF_DATALESS:
        return True
    # Fallback: a non-empty regular file that occupies no blocks.
    blocks = getattr(st, "st_blocks", None)
    return bool(st.st_size > 0 and blocks == 0)


def digests_of(path, want_md5=False, chunk=4 * 1024 * 1024):
    """One pass over the file. Returns (sha256_hex, md5_hex or None)."""
    h = hashlib.sha256()
    m = hashlib.md5() if want_md5 else None
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
            if m is not None:
                m.update(b)
    return h.hexdigest(), (m.hexdigest() if m is not None else None)


def parse_expect(text):
    """Return (kind, prefix, suffix). kind is 'full', 'abbrev' or raises."""
    t = text.strip().lower().replace("sha-256", "").replace("sha256", "")
    t = t.strip(" :`'\"")
    for sep in ("…", "..."):
        if sep in t:
            pre, suf = t.split(sep, 1)
            pre, suf = pre.strip("."), suf.strip(".")
            break
    else:
        pre, suf = t, ""
    hexdigits = set("0123456789abcdef")
    if not pre or not set(pre) <= hexdigits or not set(suf) <= hexdigits:
        raise ValueError("expected hash must be hexadecimal: %r" % text)
    if len(pre) == 64 and not suf:
        return "full", pre, ""
    if len(pre) + len(suf) < 8:
        raise ValueError("abbreviated hash needs at least 8 characters: %r" % text)
    if len(pre) + len(suf) > 64:
        raise ValueError("expected hash is longer than 64 characters: %r" % text)
    return "abbrev", pre, suf


def check(path, expect, expect_size, allow_download, want_md5=False, expect_md5=None):
    rec = {"path": path, "status": "ERROR", "sha256": "-", "bytes": -1,
           "mtime": "-", "note": ""}
    try:
        st = os.stat(path)
    except OSError as e:
        rec["note"] = "cannot stat: %s" % e.strerror
        return rec
    if not stat.S_ISREG(st.st_mode):
        rec["note"] = "not a regular file"
        return rec
    rec["bytes"] = st.st_size
    rec["mtime"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(st.st_mtime))
    if is_placeholder(st) and not allow_download:
        rec["status"] = "PLACEHOLDER"
        rec["note"] = ("online-only cloud file; not read. Size is from metadata only. "
                       "Use --allow-download to fetch and hash it.")
        return rec
    try:
        digest, md5 = digests_of(path, want_md5 or expect_md5 is not None)
    except OSError as e:
        rec["note"] = "cannot read: %s" % e.strerror
        return rec
    rec["sha256"] = digest
    notes = []
    status = "RECEIPT"
    if md5 is not None:
        rec["md5"] = md5
        notes.append("md5 %s" % md5)
    if expect is not None:
        kind, pre, suf = expect
        hash_ok = digest.startswith(pre) and digest.endswith(suf)
        if not hash_ok:
            status = "MISMATCH"
            notes.append("hash differs from expected %s%s" % (pre, ("…" + suf) if suf else ""))
        elif kind == "full":
            status = "MATCH"
        else:
            status = "MATCH-ABBREV"
            notes.append("matched %d of 64 characters" % (len(pre) + len(suf)))
    if expect_md5 is not None:
        if md5 != expect_md5:
            status = "MISMATCH"
            notes.append("md5 differs from expected %s" % expect_md5)
        elif status == "RECEIPT":
            status = "MATCH"
            notes.append("md5 equals the expected value")
    if expect_size is not None:
        if st.st_size != expect_size:
            status = "MISMATCH"
            notes.append("size %d differs from expected %d" % (st.st_size, expect_size))
        elif status == "RECEIPT":
            status = "SIZE-ONLY"
            notes.append("size equal, content NOT proven; no expected hash given")
    rec["status"] = status
    rec["note"] = "; ".join(notes)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="verify_file.py",
        description="Size plus SHA-256 of a file, optional compare, one-line receipt. Read-only.",
        epilog="Exit 0 = receipt or match, 1 = mismatch, size only or placeholder, 2 = error.")
    ap.add_argument("files", nargs="+", metavar="FILE")
    ap.add_argument("--expect", metavar="HASH", help="full or abbreviated SHA-256 to compare with")
    ap.add_argument("--expect-size", type=int, metavar="BYTES")
    ap.add_argument("--md5", action="store_true", help="also print the MD5 (what cloud drives usually report)")
    ap.add_argument("--expect-md5", metavar="HASH", help="full 32-character MD5 to compare with")
    ap.add_argument("--json", action="store_true", help="one JSON object per file")
    ap.add_argument("--allow-download", action="store_true",
                    help="read online-only cloud placeholders (triggers a download)")
    a = ap.parse_args(argv)

    if (a.expect or a.expect_md5 or a.expect_size is not None) and len(a.files) != 1:
        ap.error("--expect, --expect-md5 and --expect-size need exactly one FILE")
    expect_md5 = None
    if a.expect_md5:
        expect_md5 = a.expect_md5.strip().lower()
        if len(expect_md5) != 32 or not set(expect_md5) <= set("0123456789abcdef"):
            ap.error("--expect-md5 needs the full 32 hexadecimal characters")
    expect = None
    if a.expect:
        try:
            expect = parse_expect(a.expect)
        except ValueError as e:
            ap.error(str(e))

    worst = 0
    for p in a.files:
        rec = check(p, expect, a.expect_size, a.allow_download, a.md5, expect_md5)
        if a.json:
            print(json.dumps(rec, ensure_ascii=False))
        else:
            line = "\t".join([rec["status"], rec["sha256"], str(rec["bytes"]),
                              rec["mtime"], rec["path"]])
            if rec["note"]:
                line += "\t" + rec["note"]
            print(line)
        if rec["status"] == "ERROR":
            worst = max(worst, 2)
        elif rec["status"] in ("MISMATCH", "PLACEHOLDER", "SIZE-ONLY"):
            worst = max(worst, 1)
    return worst


if __name__ == "__main__":
    sys.exit(main())
