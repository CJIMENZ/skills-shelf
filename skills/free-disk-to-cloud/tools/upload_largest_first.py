#!/usr/bin/env python3
"""Upload local files to Google Drive with rclone, in the order of a list (largest first),
one file at a time, straight from the source disk (nothing is staged anywhere else).

Before each upload the local file is hashed (unless a hash is already on record). After the
upload the file's size, MD5 and SHA-256 are read back from Drive and compared with the local
hashes. One receipt line is written per file.

It NEVER deletes or changes the source files and never deletes anything in Drive.
It stops at the first failure or mismatch, or between files when a file named STOP exists in
the job folder. Deleting the source after verification is a separate program
(delete_after_verified.py).

Usage:
  upload_largest_first.py <list.csv> [<hashes.jsonl> ...] --root DIR --job DIR [--wait-on-limit]

  list.csv columns: ssd_relative_path (path relative to --root, whatever disk it is on), size_bytes,
                    drive_destination_folder_id, and optionally remote_path
                    (path inside that Drive folder; default is the file's own name).
                    Make it with scan_and_queue.py. A row with no Drive folder ID is refused:
                    a blank one would drop the file loose in the top level of My Drive.
  --root  source root, for example "/Volumes/My SSD" or your home folder
  --job   existing folder, no spaces in its path, for receipts.jsonl, rclone.log, local-hashes.jsonl and STOP

There is no dry run: running it uploads. Run the same command again to resume; verified files are skipped.
Exit: 0 end of list or STOP; 2 refused, source unplugged or low disk; 3 upload failed; 4 mismatch;
6 the cloud's daily upload limit (with --wait-on-limit it waits an hour and tries again instead).
"""
import argparse, csv, hashlib, json, os, shutil, subprocess, sys, time

RCLONE = os.environ.get("RCLONE_BIN") or shutil.which("rclone") or os.path.expanduser("~/.local/bin/rclone")
REMOTE = "gdrive"  # --remote
LIMIT_WORDS = ("uploadLimitExceeded", "userRateLimitExceeded", "upload limit", "User rate limit exceeded", "dailyLimitExceeded")
GOOD = ("VERIFIED", "ALREADY_IN_DRIVE_VERIFIED")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def say(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def drive_entry(folder_id, remote_path):
    """Drive's record for one file (size, hashes, id), or None if it is not there."""
    p = subprocess.run(
        [RCLONE, "lsjson", "--hash", "--files-only", "--drive-root-folder-id", folder_id,
         f"{REMOTE}:{remote_path}"], capture_output=True, text=True)
    if p.returncode != 0:
        return None
    try:
        items = json.loads(p.stdout or "[]")
    except json.JSONDecodeError:
        return None
    for it in items:
        if it.get("Name") == os.path.basename(remote_path):
            return it
    return None


def check(entry, size, want):
    h = entry.get("Hashes") or {}
    return {"size": entry.get("Size") == size, "md5": h.get("md5") == want["md5"],
            "sha256": h.get("sha256") == want["sha256"]}


def hash_file(path):
    s, m = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            s.update(b)
            m.update(b)
    return s.hexdigest(), m.hexdigest()


def append(path, obj):
    with open(path, "a") as f:
        f.write(json.dumps(obj) + "\n")
        f.flush()
        os.fsync(f.fileno())


def main():
    global REMOTE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("list_csv")
    ap.add_argument("hashes", nargs="*")
    ap.add_argument("--root", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--remote", default="gdrive", help="rclone remote name (default: gdrive)")
    ap.add_argument("--min-free-gib", type=float, default=45, help="stop when the Mac's own disk has less free than this (default 45)")
    ap.add_argument("--wait-on-limit", action="store_true", help="at the daily upload limit, wait an hour and try the same file again")
    a = ap.parse_args()
    REMOTE = a.remote.rstrip(":")
    if not os.path.isdir(a.job):
        ap.error("--job must be an existing folder")
    receipts = os.path.join(a.job, "receipts.jsonl")
    log = os.path.join(a.job, "rclone.log")
    stop = os.path.join(a.job, "STOP")
    own_hashes = os.path.join(a.job, "local-hashes.jsonl")
    external = a.root.startswith("/Volumes/")

    def receipt(**kw):
        kw["written_utc"] = now()
        append(receipts, kw)

    local = {}
    for hp in list(a.hashes) + [own_hashes]:
        if os.path.exists(hp):
            for line in open(hp):
                if line.strip():
                    r = json.loads(line)
                    if r.get("stable", True) and r.get("sha256") and r.get("md5"):
                        local[r["ssd_relative_path"]] = r
    done = set()
    if os.path.exists(receipts):
        for line in open(receipts):
            if line.strip():
                r = json.loads(line)
                if r.get("result") in GOOD:
                    done.add(r["ssd_relative_path"])
    rows = list(csv.DictReader(open(a.list_csv)))
    blank = [r["ssd_relative_path"] for r in rows if not (r.get("drive_destination_folder_id") or "").strip()]
    if blank:
        say(f"Refused: {len(blank)} rows have no Drive folder ID (first: {blank[0]}). Nothing uploaded.")
        return 2
    total = sum(int(r["size_bytes"]) for r in rows)
    say(f"{len(rows)} files, {total/1024**3:.1f} GiB in the list; {sum(1 for r in rows if r['ssd_relative_path'] in done)} already verified earlier")

    for i, row in enumerate(rows, 1):
        rel, size, fid = row["ssd_relative_path"], int(row["size_bytes"]), row["drive_destination_folder_id"]
        name = os.path.basename(rel)
        remote_path = row.get("remote_path") or name
        src = os.path.join(a.root, rel)
        if rel in done:
            continue
        if os.path.exists(stop):
            say("STOP file found: stopping before the next file.")
            return 0
        if external and not os.path.ismount(a.root):
            say("The source drive is not mounted: stopping.")
            return 2
        if shutil.disk_usage(os.path.expanduser("~")).free < a.min_free_gib * 1024**3:
            say(f"The Mac's own disk is under its {a.min_free_gib:g} GiB reserve: stopping.")
            return 2
        if not os.path.isfile(src):
            say(f"({i}/{len(rows)}) {name}: no longer at the source, skipping.")
            receipt(ssd_relative_path=rel, result="SOURCE_MISSING", size_bytes=size)
            continue
        if os.path.getsize(src) != size:
            say(f"({i}/{len(rows)}) {name}: size differs from the list, skipping.")
            receipt(ssd_relative_path=rel, result="SOURCE_CHANGED", size_bytes=size)
            continue
        want = local.get(rel)
        if want is None or want.get("size_now", want.get("listed_size")) != size:
            before = os.stat(src)
            sha, md5 = hash_file(src)
            after = os.stat(src)
            if (before.st_size, before.st_mtime) != (after.st_size, after.st_mtime):
                say(f"({i}/{len(rows)}) {name}: changed while being hashed, skipping.")
                receipt(ssd_relative_path=rel, result="SOURCE_UNSTABLE", size_bytes=size)
                continue
            want = {"ssd_relative_path": rel, "listed_size": size, "size_now": size, "mtime": after.st_mtime,
                    "stable": True, "sha256": sha, "md5": md5, "hashed_utc": now()}
            append(own_hashes, want)
            local[rel] = want

        existing = drive_entry(fid, remote_path)
        if existing is not None:
            ok = check(existing, size, want)
            if all(ok.values()):
                say(f"({i}/{len(rows)}) {name}: already in Drive and identical, skipping.")
                receipt(ssd_relative_path=rel, result="ALREADY_IN_DRIVE_VERIFIED", size_bytes=size,
                        drive_file_id=existing.get("ID"), drive_folder_id=fid, remote_path=remote_path, checks=ok)
                continue
            say(f"({i}/{len(rows)}) {name}: a different file with this name is in Drive. Left alone, moving on.")
            receipt(ssd_relative_path=rel, result="NAME_TAKEN_DIFFERENT_CONTENT", size_bytes=size,
                    drive_file_id=existing.get("ID"), drive_folder_id=fid, remote_path=remote_path, checks=ok)
            continue

        say(f"({i}/{len(rows)}) uploading {name}  ({size/1024**3:.2f} GiB)")
        t0, started = time.time(), now()
        while True:
            logged = os.path.getsize(log) if os.path.exists(log) else 0
            p = subprocess.run(
            [RCLONE, "copyto", src, f"{REMOTE}:{remote_path}", "--drive-root-folder-id", fid,
             "--transfers", "1", "--checkers", "1", "--drive-chunk-size", "128M",
             "--retries", "3", "--low-level-retries", "10", "--drive-stop-on-upload-limit",
             "--immutable", "--stats", "30s", "--stats-one-line", "--progress",
             "--log-file", log, "--log-level", "INFO"])
            limited = False
            if p.returncode != 0 and os.path.exists(log):
                with open(log, errors="replace") as f:
                    f.seek(logged)
                    text = f.read()
                limited = any(w in text for w in LIMIT_WORDS)
            if not (limited and a.wait_on_limit):
                break
            say("Daily upload limit reached. Waiting an hour, then trying this file again.")
            for _ in range(120):
                if os.path.exists(stop):
                    say("STOP file found: stopping.")
                    return 0
                time.sleep(30)
            t0, started = time.time(), now()
        secs = time.time() - t0
        if p.returncode != 0:
            say(f"rclone stopped with code {p.returncode} on {name}. See rclone.log. Stopping.")
            receipt(ssd_relative_path=rel, result="UPLOAD_FAILED", size_bytes=size,
                    rclone_exit=p.returncode, started_utc=started, seconds=round(secs))
            return 6 if limited else 3
        entry = drive_entry(fid, remote_path)
        if entry is None:
            say(f"{name} uploaded but Drive does not list it yet. Stopping for a manual check.")
            receipt(ssd_relative_path=rel, result="NOT_LISTED_AFTER_UPLOAD", size_bytes=size,
                    started_utc=started, seconds=round(secs))
            return 3
        ok = check(entry, size, want)
        result = "VERIFIED" if all(ok.values()) else "MISMATCH"
        receipt(ssd_relative_path=rel, result=result, size_bytes=size, drive_file_id=entry.get("ID"),
                drive_folder_id=fid, remote_path=remote_path, checks=ok,
                drive_md5=(entry.get("Hashes") or {}).get("md5"),
                drive_sha256=(entry.get("Hashes") or {}).get("sha256"),
                started_utc=started, seconds=round(secs),
                mib_per_s=round(size / 1024**2 / max(secs, 1), 1))
        if result != "VERIFIED":
            say(f"{name}: Drive's copy does not match the source ({ok}). Stopping. Nothing deleted.")
            return 4
        say(f"({i}/{len(rows)}) verified {name}: size, MD5 and SHA-256 match  "
            f"({secs/60:.0f} min, {size/1024**2/max(secs,1):.0f} MiB/s)")
    say("Reached the end of the list. Nothing was deleted by this program.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
