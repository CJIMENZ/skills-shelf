#!/usr/bin/env python3
"""Delete a local file ONLY after its Google Drive copy is confirmed identical, largest file first,
one file at a time. Works for any source root (the SSD, or a folder on the Mac).

For every candidate it checks, at the moment of deletion:
  1. the path is not on the hold list;
  2. a hash of the local file is on record (size, MD5, SHA-256) and the file has not changed
     since it was hashed (same size, not modified afterwards);
  3. Drive, read back right now, lists a copy that is not in the trash with the same
     size, MD5 and SHA-256;
  4. no program has the local file open;
  5. the path is inside --root, and is not a link and does not go through one that leads out of it.
Only then is the local file removed. Anything that fails a check is left in place and recorded
as HELD with the reason. Nothing in Drive is ever changed.

Usage:
  delete_after_verified.py --root <source root> --drive-root <Drive folder ID> --job <the uploader's job folder>
      [--hashes a.jsonl ...] [--list x.csv ...] [--watch] [--hold relative/path ...] [--armed]

  --job     the uploader's job folder: its local-hashes.jsonl and receipts.jsonl are read, and
            delete-receipts.jsonl is written there. A file named STOP-DELETE there stops the program.
  --watch   after the first pass, handle each verified upload in receipts.jsonl; when armed, keep following it
  --list    csv files of uploads confirmed earlier (ssd_relative_path, size_bytes, drive_folder_id)

Without --armed it only prints what it would do. Deleting is permanent on this computer (no Trash).
The Drive copy must NOT be the sync app's own mirror of the same local folder: deleting the local file
would take that copy with it.
"""
import argparse, calendar, csv, json, os, shutil, stat, subprocess, sys, time, unicodedata

RCLONE = os.environ.get("RCLONE_BIN") or shutil.which("rclone") or os.path.expanduser("~/.local/bin/rclone")
REMOTE = "gdrive"  # --remote


def say(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def utc_to_epoch(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))


def drive_copies(folder_id, path):
    p = subprocess.run([RCLONE, "lsjson", "--hash", "--files-only", "--drive-root-folder-id",
                        folder_id, f"{REMOTE}:{path}"], capture_output=True, text=True)
    if p.returncode != 0:
        return []
    try:
        return [e for e in json.loads(p.stdout or "[]") if e.get("Name") == os.path.basename(path)]
    except json.JSONDecodeError:
        return []


def is_open(path):
    p = subprocess.run(["lsof", "--", path], capture_output=True, text=True)
    return bool(p.stdout.strip())


def held(rel, hold):
    """True if rel is a held path or anything inside one. Letter case, accents' encoding, ./ and a last / do not matter."""
    key = lambda p: unicodedata.normalize("NFC", os.path.normpath(p)).casefold()
    r = key(rel)
    return any(h == "." or r == h or r.startswith(h + "/") for h in map(key, hold))


def main():
    global REMOTE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--drive-root", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--remote", default="gdrive", help="rclone remote name (default: gdrive)")
    ap.add_argument("--hashes", nargs="*", default=[], help="more hash files besides the job folder's own")
    ap.add_argument("--list", nargs="*", default=[])
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--hold", nargs="*", default=[])
    ap.add_argument("--armed", action="store_true")
    a = ap.parse_args()
    REMOTE = a.remote.rstrip(":")
    if not a.drive_root.strip():
        ap.error("--drive-root must not be blank")
    if not os.path.isdir(a.job):
        ap.error("--job must be an existing folder")
    a.hashes.append(os.path.join(a.job, "local-hashes.jsonl"))
    a.out, a.stop_file = os.path.join(a.job, "delete-receipts.jsonl"), os.path.join(a.job, "STOP-DELETE")
    a.watch = os.path.join(a.job, "receipts.jsonl") if a.watch else None

    hold = {os.path.relpath(h, a.root) if os.path.isabs(h) else h for h in a.hold if h.strip()}
    for h in sorted(hold):
        if not os.path.lexists(os.path.join(a.root, h)):
            ap.error(f"--hold names something that is not under the root: {h}")
    handled = set()
    if os.path.exists(a.out):
        for line in open(a.out):
            if line.strip():
                r = json.loads(line)
                if r.get("result") == "DELETED":
                    handled.add(r["relative_path"])
    freed = 0

    def load_hashes():
        h = {}
        for path in a.hashes:
            if not os.path.exists(path):
                continue
            for line in open(path):
                if line.strip():
                    r = json.loads(line)
                    if r.get("sha256") and r.get("md5") and r.get("stable", True):
                        h[r["ssd_relative_path"] if "ssd_relative_path" in r else r["relative_path"]] = r
        return h

    def record(**kw):
        kw["written_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        kw["armed"] = a.armed
        if a.armed:
            with open(a.out, "a") as f:
                f.write(json.dumps(kw) + "\n")
                f.flush()
                os.fsync(f.fileno())

    def handle(rel, folder_hint=None):
        nonlocal freed
        if rel in handled:
            return
        handled.add(rel)
        src = os.path.join(a.root, rel)
        name = os.path.basename(rel)
        if held(rel, hold):
            say(f"HELD (on the hold list): {rel}")
            record(relative_path=rel, result="HELD", reason="hold list")
            return
        if os.path.isabs(rel) or os.path.islink(src) or not os.path.realpath(src).startswith(os.path.realpath(a.root).rstrip("/") + "/"):
            say(f"HELD (a link, or outside the root): {rel}")
            record(relative_path=rel, result="HELD", reason="a link, or outside the root")
            return
        if not os.path.isfile(src):
            say(f"already gone locally: {rel}")
            return
        want = load_hashes().get(rel)
        if want is None:
            say(f"HELD (no local hash on record): {rel}")
            record(relative_path=rel, result="HELD", reason="no local hash")
            return
        st = os.stat(src)
        size = want.get("size_now", want.get("listed_size"))
        if st.st_size != size or st.st_mtime > utc_to_epoch(want["hashed_utc"]):
            say(f"HELD (changed since it was hashed): {rel}")
            record(relative_path=rel, result="HELD", reason="changed since hashed")
            return
        copies = drive_copies(folder_hint, name) if folder_hint else []
        if not copies:
            copies = drive_copies(a.drive_root, rel)
        good = [c for c in copies if c.get("Size") == size
                and (c.get("Hashes") or {}).get("md5") == want["md5"]
                and (c.get("Hashes") or {}).get("sha256") == want["sha256"]]
        if not good:
            say(f"HELD (Drive has no identical copy right now): {rel}")
            record(relative_path=rel, result="HELD", reason="no identical Drive copy", drive_copies=len(copies))
            return
        if is_open(src):
            say(f"HELD (a program has it open): {rel}")
            record(relative_path=rel, result="HELD", reason="open by a program")
            return
        if not a.armed:
            freed += size
            say(f"would delete {size/1024**3:7.2f} GiB  {rel}")
            return
        # Many files on this drive carry the old "locked" (read-only) attribute. It is cleared on this
        # one file only, and only here, after every check above has passed.
        was_locked = bool(st.st_flags & stat.UF_IMMUTABLE)
        try:
            if was_locked:
                os.chflags(src, st.st_flags & ~stat.UF_IMMUTABLE)
            os.remove(src)
        except OSError as e:
            say(f"HELD (could not remove: {e.strerror}): {rel}")
            record(relative_path=rel, result="HELD", reason=f"remove failed: {e.strerror}")
            return
        if os.path.exists(src):
            say(f"HELD (could not remove): {rel}")
            record(relative_path=rel, result="HELD", reason="remove failed")
            return
        freed += size
        record(relative_path=rel, result="DELETED", size_bytes=size, drive_file_id=good[0].get("ID"),
               sha256=want["sha256"], md5=want["md5"], was_locked=was_locked)
        say(f"deleted {size/1024**3:7.2f} GiB  {rel}   (Drive copy identical; {freed/1024**3:.1f} GiB freed so far)")

    # 1. files already confirmed earlier, largest first
    first = {}
    for path in a.list:
        for r in csv.DictReader(open(path)):
            if r.get("result", "MATCH") != "MATCH" and "result" in r:
                continue
            first[r["ssd_relative_path"]] = (int(r["size_bytes"]), r.get("drive_folder_id") or None)
    for rel, (size, hint) in sorted(first.items(), key=lambda kv: -kv[1][0]):
        if os.path.exists(a.stop_file):
            say("stop file found: stopping.")
            return 0
        handle(rel, hint)
    say(f"first pass done: {freed/1024**3:.1f} GiB {'freed' if a.armed else 'would be freed'}")

    # 2. then follow the uploader: each newly verified upload is handled as it lands
    if a.watch:
        say("now following the uploader's receipts")
        while not os.path.exists(a.stop_file):
            if os.path.exists(a.watch):
                for line in open(a.watch):
                    if line.strip():
                        r = json.loads(line)
                        if r.get("result") in ("VERIFIED", "ALREADY_IN_DRIVE_VERIFIED"):
                            rel = r.get("ssd_relative_path") or r.get("relative_path")
                            if rel not in handled:
                                handle(rel, r.get("drive_folder_id"))
            if not a.armed:
                break
            time.sleep(30)
    return 0


if __name__ == "__main__":
    sys.exit(main())
