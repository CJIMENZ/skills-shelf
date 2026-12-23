#!/usr/bin/env python3
"""Send one Mac folder to Google Drive as a single tar archive, streamed (no local archive file).

One pass over the folder: each file is read once, hashed (SHA-256) and written into the tar stream,
and the whole stream is hashed on its way into `rclone rcat`. The archive is stored under a
".partial" name first and gets its final name only after Drive's stored SHA-256 and size equal what
was sent, so a cut-off upload can never look finished. A manifest (type, size, modified time,
SHA-256, position inside the archive, relative path) is uploaded beside it.

IT NEVER DELETES OR MODIFIES LOCAL FILES. Default is a dry run; --go uploads.

  folder_to_cloud.py --job JOB --dest gdrive:ARCHIVE --row 4        dry run for a row of the queue
  folder_to_cloud.py --job JOB --dest gdrive:ARCHIVE --row 4 --go   upload it
  folder_to_cloud.py --job JOB --dest gdrive:ARCHIVE --folder PATH [--base DIR] [--exclude REL ...] [--name NAME] [--go]
  folder_to_cloud.py --job JOB --dest gdrive:ARCHIVE --test-restore NAME [--samples 5]   read files back from Drive and compare hashes

JOB is an existing folder, no spaces in its path. It holds mac-folder-queue.csv (from scan_and_queue.py folders)
and receives receipts, manifests, logs and the live position. ARCHIVE is a Drive folder that is NOT a mirror
of this computer. Offline test of this program: selftest.py beside it.

Stop cleanly: `touch STOP-LANE` in the job folder, or `kill PID` (SIGTERM). Nothing half-sent gets the final name.
Queue rows nested inside the chosen row are left out of its archive (they are rows of their own).
Exit: 0 verified; 2 refused before starting; 3 upload failed; 4 mismatch; 5 stopped; 6 Google upload limit.
"""
import argparse, csv, hashlib, json, os, random, shutil, signal, stat, subprocess, sys, tarfile, tempfile, threading, time, unicodedata

RCLONE = os.environ.get("RCLONE_BIN") or shutil.which("rclone") or os.path.expanduser("~/.local/bin/rclone")
HERE = QUEUE = LIVE = FINISHED = DEST = None  # set by configure()
FLOOR = 60 * 2**30
def configure(job, dest, floor_gib=60):
    """Job folder, Drive destination ("remote:folder") and free-space floor for this run."""
    global HERE, QUEUE, LIVE, FINISHED, DEST, FLOOR
    if not os.path.isdir(job): sys.exit("--job must be an existing folder")
    if ":" not in dest or not dest.split(":", 1)[1].strip("/"): sys.exit("--dest must name a folder, like gdrive:Archive")
    HERE, DEST, FLOOR = os.path.abspath(job), dest.rstrip("/"), floor_gib * 2**30
    QUEUE, LIVE, FINISHED = (os.path.join(HERE, n) for n in ("mac-folder-queue.csv", "mac-folder-live.json", "mac-folder-receipts.jsonl"))
LIMIT_WORDS = ("uploadLimitExceeded", "userRateLimitExceeded", "upload limit", "storageQuotaExceeded", "dailyLimitExceeded")
now = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
free = lambda: shutil.disk_usage(os.path.expanduser("~")).free
def say(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
def append(p, o):
    with open(p, "a") as f: f.write(json.dumps(o) + "\n"); f.flush(); os.fsync(f.fileno())
class Stop(Exception): pass

def rc(*a, **k): return subprocess.run([RCLONE, *a], capture_output=True, **k)

def stored(remote):
    """Drive's record of one object, None if absent; raises if Drive cannot be asked."""
    d, n = remote.rsplit("/", 1)
    p = rc("lsjson", "--hash", "--files-only", d)
    if p.returncode == 3: return None
    if p.returncode: raise RuntimeError("Drive listing failed: " + p.stderr.decode()[-300:])
    return next((i for i in json.loads(p.stdout or b"[]") if i["Name"] == n), None)

def walk(folder, exclude):
    """Everything in the folder, parents first, sorted. exclude = absolute paths. Yields (path, lstat) or (path, error)."""
    todo = [folder]
    while todo:
        p = todo.pop()
        if p in exclude: continue
        try: st = os.lstat(p)
        except OSError as e: yield p, e; continue
        yield p, st
        if stat.S_ISDIR(st.st_mode):
            try: todo += sorted((os.path.join(p, n) for n in os.listdir(p)), reverse=True)
            except OSError as e: yield p, e

class Pipe:
    """Write side of the archive: hashes and counts what goes to rclone."""
    def __init__(s, out): s.out, s.h, s.n, s.dead = out, hashlib.sha256(), 0, False
    def write(s, b): s.dead or (s.h.update(b), s.out.write(b)); s.n += len(b); return len(b)

class Reader:
    """Read side of one file: hashes it, and pads with zeros if it shrinks so the tar stays valid."""
    def __init__(s, f, size): s.f, s.left, s.h, s.short = f, size, hashlib.sha256(), 0
    def read(s, n=-1):
        n = s.left if n < 0 else min(n, s.left)
        b = s.f.read(n)
        if len(b) < n: s.short += n - len(b); b += b"\0" * (n - len(b))
        s.left -= n; s.h.update(b); return b

def busy(folder):
    """Processes of this account with a file open, or their working directory, inside the folder."""
    out = subprocess.run(["/usr/sbin/lsof", "-nP", "-w", "-F", "pcfan"], capture_output=True).stdout.decode("utf-8", "replace")
    hits, pid, cmd, mode, fd = [], "", "", "", ""
    for l in out.splitlines():
        k, v = l[:1], l[1:]
        if k == "p": pid = v
        elif k == "c": cmd = v
        elif k == "f": fd, mode = v, ""
        elif k == "a": mode = v
        elif k == "n" and (v == folder or v.startswith(folder + "/")) and int(pid) != os.getpid():
            hits.append({"pid": pid, "program": cmd, "how": "working directory" if fd == "cwd" else ("writing" if mode.strip() in ("w", "u") else "reading"), "path": v})
    return hits

def send(folder, base, exclude, name, dest, queue_files=True):
    remote, partial = f"{dest}/{name}.tar", f"{dest}/{name}.tar.partial"
    mdir = os.path.join(HERE, "manifests"); os.makedirs(mdir, exist_ok=True)
    man = os.path.join(mdir, name + ".manifest.csv"); log = os.path.join(HERE, "logs", name + ".rclone.log")
    os.makedirs(os.path.dirname(log), exist_ok=True); open(log, "w").close()
    stopfile = os.path.join(HERE, "STOP-LANE")
    r = {"folder": folder, "archive": remote, "manifest": man, "excluded": sorted(exclude), "base": base, "started_utc": now()}
    est = sum(st.st_size + 1024 for _, st in walk(folder, exclude) if not isinstance(st, OSError) and stat.S_ISREG(st.st_mode))
    if os.path.exists(stopfile): say("STOP-LANE file is present: not starting."); return 2
    if free() < FLOOR: say("Free space is under the floor: not starting."); return 2
    if stored(remote): say("An archive with this name is already in Drive: not starting."); return 2
    w = [h for h in busy(folder) if h["how"] != "reading"]
    if w: say(f"In use, not starting: {w[:5]}"); return 2
    t0 = time.time(); issues = []; counts = {"file": 0, "dir": 0, "link": 0}; why = [None]
    p = subprocess.Popen([RCLONE, "rcat", partial, "--drive-chunk-size", "128M", "--low-level-retries", "100",
        "--drive-stop-on-upload-limit", "--log-file", log, "--log-level", "INFO"], stdin=subprocess.PIPE, start_new_session=True)
    pipe = Pipe(p.stdin); over = threading.Event()
    def kill(reason):
        """Kill rclone BEFORE its input closes, so it cannot finish a truncated file."""
        if not why[0]: why[0] = reason; p.kill()
    def onterm(*_): kill("stopped by signal")
    for s in (signal.SIGTERM, signal.SIGINT): signal.signal(s, onterm)
    def live(state="uploading"):
        if not queue_files: return
        dt = max(time.time() - t0, 0.1)
        json.dump({"folder": folder, "archive": remote, "state": state, "pid": os.getpid(), "bytes_sent": pipe.n, "bytes_total": max(est, pipe.n), "mib_per_s": round(pipe.n / 2**20 / dt, 1),
            "files_done": counts["file"], "started_utc": r["started_utc"], "updated_utc": now()}, open(LIVE + ".tmp", "w")); os.replace(LIVE + ".tmp", LIVE)
    def watch():
        while not over.wait(3):
            live()
            if free() < FLOOR: kill("free space fell below the floor")
            elif os.path.exists(stopfile): kill("STOP-LANE file")
    live(); threading.Thread(target=watch, daemon=True).start()
    say(f"uploading {folder} (about {est/2**30:.2f} GiB) to {remote}")
    err = None
    with open(man, "w", newline="", encoding="utf-8", errors="surrogateescape") as mf:
        mw = csv.writer(mf); mw.writerow(["type", "size", "modified_epoch", "sha256", "offset_in_archive", "note", "path"])
        try:
            tar = tarfile.open(fileobj=pipe, mode="w|", format=tarfile.PAX_FORMAT, bufsize=1 << 20)
            for path, st in walk(folder, exclude):
                if why[0]: raise Stop
                rel = os.path.relpath(path, base)
                if isinstance(st, OSError): issues.append({"path": rel, "issue": f"not archived: {st.strerror}"}); continue
                if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode)):
                    issues.append({"path": rel, "issue": "not archived: socket, pipe or device"}); continue
                tar.inodes.clear()  # store hard-linked files whole
                if stat.S_ISREG(st.st_mode):
                    try: f = open(path, "rb", buffering=0)
                    except OSError as e: issues.append({"path": rel, "issue": f"not archived: {e.strerror}"}); continue
                    with f:
                        a = os.fstat(f.fileno()); ti = tar.gettarinfo(arcname=rel, fileobj=f)
                        if not ti.isreg(): issues.append({"path": rel, "issue": "not archived: changed type"}); continue
                        rd = Reader(f, ti.size); tar.addfile(ti, rd)
                        note = ""; b = os.fstat(f.fileno())
                        if rd.short or (a.st_size, a.st_mtime_ns) != (b.st_size, b.st_mtime_ns): note = "changed while being read"; issues.append({"path": rel, "issue": note})
                        mw.writerow(["file", ti.size, repr(a.st_mtime), rd.h.hexdigest(), tar.offset - (ti.size + 511) // 512 * 512, note, rel]); counts["file"] += 1
                else:
                    ti = tar.gettarinfo(path, arcname=rel); tar.addfile(ti)
                    kind = "link" if ti.issym() else "dir"
                    mw.writerow([kind, 0, repr(st.st_mtime), "", "", ti.linkname if kind == "link" else "", rel]); counts[kind] += 1
            tar.close()
            if why[0]: raise Stop
            p.stdin.close()
        except Stop: pass
        except Exception as e:  # rclone died, or a disk read failed: never let a truncated stream finish
            err = f"{type(e).__name__}: {e}"; kill("error")
    pipe.dead = True; code = p.wait()
    try: p.stdin.close()
    except OSError: pass
    over.set(); secs = time.time() - t0
    r.update(bytes=pipe.n, sha256_sent=pipe.h.hexdigest(), seconds=round(secs), mib_per_s=round(pipe.n / 2**20 / secs, 1), counts=counts, issues=len(issues), rclone_exit=code)
    text = open(log, errors="replace").read()
    def done(result, rcode, **k):
        r.update(result=result, finished_utc=now(), **k); append(os.path.join(HERE, "receipts.jsonl"), r)
        if queue_files: append(FINISHED, r); live(result)
        say(f"{result}: {pipe.n/2**30:.2f} GiB in {secs/60:.1f} min, {r['mib_per_s']} MiB/s, {len(issues)} issues"); return rcode
    if code or err or why[0]:
        if any(x in text for x in LIMIT_WORDS): return done("GOOGLE_LIMIT", 6, note="Google refused more upload; the archive must be sent again from the start")
        if why[0] and why[0] != "error": return done("STOPPED", 5, note=why[0])
        return done("UPLOAD_FAILED", 3, note=err or "see rclone log")
    ip = os.path.join(mdir, name + ".issues.json"); json.dump(issues, open(ip, "w"), indent=1)
    e = None
    for _ in range(10):
        try: e = stored(partial)
        except RuntimeError as x: say(str(x))
        if e and (e.get("Hashes") or {}).get("sha256"): break
        time.sleep(15)
    sha = ((e or {}).get("Hashes") or {}).get("sha256")
    if not e or sha != r["sha256_sent"] or e["Size"] != pipe.n: return done("MISMATCH", 4, sha256_stored=sha, stored_size=(e or {}).get("Size"))
    p1 = rc("moveto", partial, remote); p2 = rc("copyto", man, f"{dest}/{name}.manifest.csv"); p3 = rc("copyto", ip, f"{dest}/{name}.issues.json")
    e2, m2 = stored(remote), stored(f"{dest}/{name}.manifest.csv")
    msha = hashlib.sha256(open(man, "rb").read()).hexdigest()
    good = not (p1.returncode or p2.returncode or p3.returncode) and e2 and e2["Hashes"]["sha256"] == sha and m2 and m2["Hashes"]["sha256"] == msha
    return done("HASH_MATCH" if good else "MANIFEST_OR_NAME_FAILED", 0 if good else 4, sha256_stored=sha, stored_size=e["Size"], drive_file_id=e.get("ID"), manifest_sha256=msha, issues_file=ip)

def restore_test(name, dest, samples):
    """Read random files (and the largest under 200 MB) back out of the stored archive by position; compare SHA-256."""
    rows = [x for x in csv.DictReader(open(os.path.join(HERE, "manifests", name + ".manifest.csv"), newline="", encoding="utf-8", errors="surrogateescape")) if x["type"] == "file" and int(x["size"])]
    pick = random.sample(rows, min(samples, len(rows)))
    small = [x for x in rows if int(x["size"]) < 200e6]
    if small: pick.append(max(small, key=lambda x: int(x["size"])))
    pick.append(rows[-1]); bad = 0
    for x in pick:
        p = rc("cat", f"{dest}/{name}.tar", "--offset", x["offset_in_archive"], "--count", x["size"])
        ok = p.returncode == 0 and hashlib.sha256(p.stdout).hexdigest() == x["sha256"]; bad += not ok
        append(os.path.join(HERE, "restore-tests.jsonl"), {"archive": name, "path": x["path"], "size": int(x["size"]), "matches": ok, "utc": now()})
        say(f"{'match' if ok else 'DIFFERENT'}  {int(x['size']):>12}  {x['path']}")
    say(f"{len(pick) - bad} of {len(pick)} files read back from Drive match"); return 4 if bad else 0

def compare(a, b):
    """Paths that differ. Names compared in one Unicode form: macOS tar may restore an accent in its decomposed form, which macOS treats as the same name."""
    def tree(root):
        t = {}
        for p, st in walk(root, set()):
            if p == root or isinstance(st, OSError): continue
            k = unicodedata.normalize("NFC", os.path.relpath(p, root))
            t[k] = os.readlink(p) if stat.S_ISLNK(st.st_mode) else "dir" if stat.S_ISDIR(st.st_mode) else hashlib.sha256(open(p, "rb").read()).hexdigest()
        return t
    x, y = tree(a), tree(b)
    return sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k))

def selftest():
    """Called by selftest.py after configure() with a throwaway local destination."""
    dest, name = DEST + "/_selftest", f"selftest-{os.getpid()}"
    with tempfile.TemporaryDirectory(prefix="lane-selftest-") as t:
        t = os.path.realpath(t); src = os.path.join(t, "src"); os.makedirs(src + "/sub/empty"); os.makedirs(src + "/skipme"); os.makedirs(src + "/" + "d" * 120)
        for n, s in (("a.bin", 5_000_003), ("sub/zero", 0), ("sub/é name\n.txt", 513), ("d" * 120 + "/" + "f" * 150, 512), ("skipme/x", 9)): open(os.path.join(src, n), "wb").write(os.urandom(s))
        os.symlink("a.bin", src + "/link"); os.link(src + "/a.bin", src + "/hard"); open(src + "/locked", "w").write("x"); os.chmod(src + "/locked", 0)
        try:
            c = send(src, t, {src + "/skipme"}, name, dest, False); assert c == 0, c
            assert restore_test(name, dest, 3) == 0
            out = os.path.join(t, "out"); os.mkdir(out)
            with subprocess.Popen([RCLONE, "cat", f"{dest}/{name}.tar"], stdout=subprocess.PIPE) as c: subprocess.run(["/usr/bin/tar", "-xf", "-", "-C", out], stdin=c.stdout, check=True)
            os.chmod(src + "/locked", 0o600)
            d = compare(src, out + "/src")
            assert d == ["locked", "skipme", "skipme/x"], d
            assert "locked" in open(os.path.join(HERE, "manifests", name + ".issues.json")).read()
            # a stopped upload must leave no archive behind
            big = os.path.join(t, "big"); os.mkdir(big)
            for i in range(30): open(f"{big}/{i}", "wb").write(os.urandom(20_000_000))
            os.environ["RCLONE_BWLIMIT"] = "20M"  # slow enough to stop half way
            threading.Timer(4, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()
            c = send(big, t, set(), name + "-stopped", dest, False); assert c == 5, c
            os.environ.pop("RCLONE_BWLIMIT")
            assert stored(f"{dest}/{name}-stopped.tar") is None
            say("partial left by the stopped upload: " + str(stored(f"{dest}/{name}-stopped.tar.partial") is not None))
        finally:
            os.path.exists(src + "/locked") and os.chmod(src + "/locked", 0o600); rc("purge", dest)
    say("SELFTEST PASSED"); return 0

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--row", type=int); a.add_argument("--folder"); a.add_argument("--base", help="paths in the archive are relative to this (default: the folder's parent)")
    a.add_argument("--exclude", action="append", default=[], help="path inside the folder to leave out"); a.add_argument("--name"); a.add_argument("--go", action="store_true")
    a.add_argument("--force-not-ok", action="store_true", help="allow a --folder that is not an upload_ok=yes row"); a.add_argument("--test-restore")
    a.add_argument("--job", required=True); a.add_argument("--dest", required=True, help="remote:folder for the archives"); a.add_argument("--floor-gib", type=float, default=60); a.add_argument("--samples", type=int, default=5)
    o = a.parse_args()
    configure(o.job, o.dest, o.floor_gib)
    if o.test_restore: return restore_test(o.test_restore, DEST, o.samples)
    rows = list(csv.DictReader(open(QUEUE))) if os.path.exists(QUEUE) else []
    if o.row: row = next(r for r in rows if int(r["rank"]) == o.row); folder = row["folder"]
    elif o.folder: folder = os.path.abspath(o.folder); row = next((r for r in rows if r["folder"] == folder), None)
    else: a.error("give --row, --folder or --test-restore")
    if (not row or row["upload_ok"] != "yes") and not o.force_not_ok: say("Not an upload_ok=yes row of the queue: refused."); return 2
    if not os.path.isdir(folder): say("Folder not found."); return 2
    base = os.path.abspath(o.base or os.path.dirname(folder))
    if os.path.commonpath([base, folder]) != base: say("--base must contain the folder."); return 2
    ex = {os.path.join(folder, e.rstrip("/")) for e in o.exclude} | {r["folder"] for r in rows if r["folder"].startswith(folder + "/")}
    name = o.name or os.path.basename(os.path.dirname(folder)) + "__" + os.path.basename(folder)
    n = b = 0
    for _, st in walk(folder, ex):
        if not isinstance(st, OSError) and stat.S_ISREG(st.st_mode): n += 1; b += st.st_size
    say(f"{'SENDING' if o.go else 'DRY RUN'}: {folder}\n  files {n:,}, {b/2**30:.2f} GiB\n  to {DEST}/{name}.tar\n  left out: {sorted(ex) or 'nothing'}\n  Mac free space {free()/2**30:.0f} GiB")
    if not o.go: say(f"in use now: {busy(folder)[:5] or 'nothing found'}"); return 0
    return send(folder, base, ex, name, DEST)

if __name__ == "__main__": sys.exit(main())
