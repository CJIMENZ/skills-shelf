#!/usr/bin/env python3
"""Read-only collector for the Storage page: watches the free-disk-to-cloud lanes and the disks.

Every 10 seconds it reads the lanes' receipts, the running rclone process and the disks, and writes
progress.json (atomic replace) in the site folder. Once a minute it appends one sample to history.jsonl,
and whenever a receipt is added it rewrites events.js (every file sent or deleted, newest first).
It changes nothing else. Python standard library only; macOS.

  storage_collector.py --site SITE --init [--ssd-volume "/Volumes/My SSD" --ssd-job JOB] [--mac-job JOB]
        make the site folder: copies the pages, and saves dashboard.json with today's free space as the start
  storage_collector.py --site SITE --once     write progress.json once (two disk samples, 3 s apart) and exit
  storage_collector.py --site SITE            run until stopped (only one copy per site can run)

JOB is the --job folder given to the upload and delete tools: one job folder per disk, no spaces in its path.
Upload lists are read from JOB/queue*.csv, folder archives from JOB/mac-folder-queue.csv and its receipts.

Where "uploading now" comes from: the lanes run rclone with --progress, which sends the 30-second
stats line to the terminal and NOT to rclone.log (the log only gets the final 100% line). So the
position is read from how far rclone has read into the source file (lsof -o). That runs ahead of what
Drive has received by at most one 128 MiB chunk. A stats line in rclone.log is used when it is fresh
and belongs to the running file.
"""
import argparse, calendar, collections, csv, fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, time

HERE = OUT = HISTORY = EVENTS = None  # set by configure()
G, M = 1024 ** 3, 1024 ** 2
SSD, MAC = "", os.path.expanduser("~")
EVERY, HISTORY_EVERY = 10, 60
GOOD = ("VERIFIED", "ALREADY_IN_DRIVE_VERIFIED")
RETRY = ("UPLOAD_FAILED", "NOT_LISTED_AFTER_UPLOAD", "MISMATCH")  # still to do; the rest are skips

BASELINE, GOALS, LANES = {}, {}, []
DAILY_CAP = 750 * 10 ** 9  # Google's approximate upload limit per account per day
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def configure(site):
    global HERE, OUT, HISTORY, EVENTS, SSD, BASELINE, GOALS, LANES
    HERE = os.path.abspath(site)
    OUT, HISTORY, EVENTS = (os.path.join(HERE, n) for n in ("progress.json", "history.jsonl", "events.js"))
    with open(os.path.join(HERE, "dashboard.json")) as f:
        c = json.load(f)
    SSD, BASELINE, GOALS = c.get("ssd_volume") or "", c["baseline"], c["goals"]
    LANES = [{"id": k, "name": n, "volume": v, "folder": c[k + "_job"], "remote": c.get("remote", "gdrive"),
              "lists": [f"{glob.escape(c[k + '_job'])}/queue*.csv"], "folder_prefix": f"{c[k + '_job']}/mac-folder-"}
             for k, n, v in (("ssd", "SSD", SSD), ("mac", "Mac", MAC)) if c.get(k + "_job")]


def init(o):
    site = os.path.abspath(o.site)
    os.makedirs(site, exist_ok=True)
    jobs = {k: os.path.abspath(v) if v else "" for k, v in (("ssd_job", o.ssd_job), ("mac_job", o.mac_job))}
    for v in jobs.values():
        if v and (not os.path.isdir(v) or " " in v):
            sys.exit("a job folder must exist and have no spaces in its path: " + v)
    if jobs["ssd_job"] and jobs["ssd_job"] == jobs["mac_job"]:
        sys.exit("give each disk its own job folder")
    if o.ssd_volume and not mounted(o.ssd_volume):
        sys.exit("not connected: " + o.ssd_volume)
    ssd, mac = space(o.ssd_volume) if o.ssd_volume else None, space(MAC)
    c = {"ssd_volume": o.ssd_volume, **jobs, "remote": o.remote.rstrip(":"),
         "baseline": {"utc": utc(time.time()), "ssd_free_gib": (ssd or {}).get("free_gib"), "ssd_used_gib": (ssd or {}).get("used_gib"), "mac_free_gib": mac["free_gib"]},
         "goals": {"mac_keep_free_gib": o.keep_free_gib}}
    names = ("storage.html", "bar.js", "pages.json")
    for n in names + ("dashboard.json",):
        if os.path.exists(os.path.join(site, n)) and n not in ("bar.js", "pages.json"):
            sys.exit(f"{n} is already in {site}: nothing changed")
    for n in names:
        if not os.path.exists(os.path.join(site, n)):
            shutil.copyfile(os.path.join(ASSETS, n), os.path.join(site, n))
    with open(os.path.join(site, "dashboard.json"), "x") as f:
        json.dump(c, f, indent=1)
    print(f"Site made: {site}")
    return 0


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=8,
                              env={**os.environ, "LC_ALL": "en_US.UTF-8"}).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def epoch(s):
    try:
        return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return None


def gib(n):
    return round(n / G, 2)


_cache = {}


def cached(path, parse):
    """Parse a file again only when it has changed. A missing file is an empty list."""
    try:
        st = os.stat(path)
    except OSError:
        return []
    key = (st.st_mtime_ns, st.st_size)
    if _cache.get(path, (None,))[0] != key:
        _cache[path] = (key, parse(path))
    return _cache[path][1]


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue  # blank, or a line still being written
            if isinstance(r, dict):
                out.append(r)
    return out


def read_list(path):
    out = []
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            rel = rel_of(r)
            if not (r.get("drive_destination_folder_id") or "").strip():
                continue  # no Drive folder chosen yet: a draft, not something a lane will take
            try:
                out.append((rel, int(r["size_bytes"])))
            except (KeyError, TypeError, ValueError):
                continue
    return out


def rel_of(r):
    return r.get("ssd_relative_path") or r.get("relative_path") or (r.get("folder") or "").rstrip("/")


# ---------- the Mac's folder lane ----------
WHY = (("unreadable|cannot be read", "needs admin"), ("reference copy", "safety copy"), ("hold is on record|on hold|, held", "on hold"),
       ("secrets", "may hold secrets"), ("rebuildable", "rebuildable"), ("app or system|^app;| app;", "app"),
       ("live|in use|current render", "in use"), ("not cleared", "not cleared"))


def read_folder_queue(path):
    """[(folder, bytes, may upload, what it is, short reason)] in queue order. A half-written row is skipped."""
    out = []
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            try:
                size, ok = int(r["size_bytes"]), (r["upload_ok"] or "").strip().lower()
            except (KeyError, TypeError, ValueError):
                continue
            if ok in ("yes", "no") and r.get("folder"):
                reason, what = r.get("reason") or "", r.get("what") or ""
                why = next((w for k, w in WHY if re.search(k, f"{reason} | {what}", re.I)), " ".join(reason.split()[:3]))
                out.append((r["folder"].rstrip("/"), size, ok == "yes", what, why))
    return out


def when(r, *names):
    for n in names:
        m = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)(?:\.\d+)?(?:Z|\+00:?00)$", str(r.get(n) or ""))
        if m:
            return f"{m.group(1)}T{m.group(2)}Z"
    return None


def read_folder_receipts(path):
    """Folder receipts in the same shape as the single-file ones."""
    out = []
    for r in read_jsonl(path):
        if not rel_of(r):
            continue
        result = str(r.get("result") or "").upper()
        good = re.search(r"^(HASH_MATCH|VERIFIED|ALREADY_IN_DRIVE_VERIFIED)$", result)
        size = next((r[k] for k in ("size_bytes", "bytes", "archive_bytes", "bytes_sent") if isinstance(r.get(k), (int, float))), None)
        speed = next((r[k] for k in ("mib_per_s", "mib_s", "MiB/s") if isinstance(r.get(k), (int, float))), None)
        out.append({**r, "ssd_relative_path": rel_of(r), "folder_lane": True, "size_bytes": size, "mib_per_s": speed,
                    "result": "VERIFIED" if good else "UPLOAD_FAILED", "written_utc": when(r, "written_utc", "finished_utc", "ended_utc", "updated_utc", "utc", "time_utc")})
    return out


def folder_live(lane, receipts, now):
    """The folder being sent, from mac-folder-live.json. Older than a minute counts only as 'checking', and only
    while the program that wrote it is alive: it stops writing once all is sent and Drive's copy is being compared."""
    try:
        with open(lane["folder_prefix"] + "live.json", encoding="utf-8") as f:
            r = json.load(f)
        folder, sent, total = r["folder"].rstrip("/"), int(r["bytes_sent"]), int(r.get("bytes_total") or 0)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    seen, began = epoch(when(r, "updated_utc")), epoch(when(r, "started_utc"))
    if not seen or r.get("state") not in (None, "uploading") or any(rel_of(x) == folder and x["result"] == "VERIFIED" and (epoch(x["written_utc"]) or 0) >= (began or 0) for x in receipts):
        return None
    stale = now - seen > 60
    if stale and not alive(r.get("pid")):
        return None
    done, speed = min(sent, total) if total else sent, r.get("mib_per_s")
    speed = 0 if stale else speed if isinstance(speed, (int, float)) else None
    return {"file": folder, "source": folder, "size_bytes": total or None, "size_gib": gib(total) if total else None,
            "done_bytes": done, "done_gib": gib(done), "percent": round(100 * done / total, 1) if total else None,
            "mib_per_s": speed, "eta_seconds": 0 if stale else round((total - done) / M / speed) if speed and total else None,
            "started_utc": r.get("started_utc"), "started_epoch": began or seen, "position_from": "the folder lane",
            **({"checking": True} if stale else {})}


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return int(pid) > 1
    except (OSError, TypeError, ValueError):
        return False


def folder_tool_running(lane, sent, now):
    """The tool runs once per folder, so a folder that ended in the last three minutes still counts as running."""
    try:
        with open(lane["folder_prefix"] + "live.json", encoding="utf-8") as f:
            if alive(json.load(f).get("pid")):
                return True
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    return any(now - (epoch(r["written_utc"]) or 0) < 180 for r in sent[-3:])


# ---------- disks ----------
def mounted(path):
    return os.path.ismount(path) if path.startswith("/Volumes/") else bool(path) and os.path.isdir(path)


def space(path):
    if not mounted(path):
        return None
    try:
        u = shutil.disk_usage(path)
    except OSError:
        return None
    return {"total_gib": gib(u.total), "used_gib": gib(u.total - u.free), "free_gib": gib(u.free)}


def whole_disk(path):
    """'disk8' for a mounted volume, looked up each time because it can change."""
    if not mounted(path):
        return None
    m = re.search(r"^/dev/(disk\d+)", run("df", path), re.M)
    return m.group(1) if m else None


def counters():
    """{'disk0': (bytes read, bytes written)} from the physical disk drivers. Never printed."""
    out, stats, looking = {}, None, False
    for line in run("ioreg", "-r", "-c", "IOBlockStorageDriver", "-l", "-w0").splitlines():
        if "<class IOBlockStorageDriver" in line:
            stats, looking = None, True
        elif looking and stats is None and '"Statistics"' in line:
            r, w = re.search(r'"Bytes \(Read\)"=(\d+)', line), re.search(r'"Bytes \(Write\)"=(\d+)', line)
            if r and w:
                stats = (int(r.group(1)), int(w.group(1)))
        elif looking and stats:
            m = re.search(r'"BSD Name" = "(disk\d+)"', line)
            if m:
                out[m.group(1)], looking = stats, False
    return out


def rate(name, now, prev):
    """MiB/s between two (time, counters) samples; None when it cannot be known."""
    if not name or not prev or name not in now[1] or name not in prev[1]:
        return None
    dt = now[0] - prev[0]
    dr, dw = (now[1][name][i] - prev[1][name][i] for i in (0, 1))
    if dt <= 0 or dr < 0 or dw < 0:  # the disk was unplugged and came back
        return None
    return {"read_mib_s": round(dr / M / dt, 1), "write_mib_s": round(dw / M / dt, 1)}


def written(sample, name):
    """The disk's own running total of GiB written; differences between samples give exact amounts."""
    return round(sample[1][name][1] / G, 3) if name in sample[1] else None


# ---------- the running upload ----------
def lane_folder(cmd, option):
    """Which lane a program belongs to: the folder it writes to, or its own folder by default."""
    m = re.search(option + r" (\S+)", cmd)
    return m.group(1).rstrip("/") if m else ""


def running(procs, folder):
    """(uploader, deleter)."""
    up = any("upload_largest_first.py" in c and lane_folder(c, "--job") == folder for _, _, c in procs)
    return up, any("delete_after_verified.py" in c and lane_folder(c, "--job") == folder for _, _, c in procs)


def etime_seconds(s):
    days, _, rest = s.rpartition("-")
    n = 0
    for part in rest.split(":"):
        n = n * 60 + int(part)
    return n + int(days or 0) * 86400


def processes():
    """The lanes' own processes: [(pid, started epoch, command)]."""
    out = []
    for line in run("ps", "-axww", "-o", "pid=,etime=,command=").splitlines():
        m = re.match(r"\s*(\d+)\s+([\d:-]+)\s+(.*)", line)
        if not m or not re.match(r"\S*/rclone copyto |\S*[Pp]ython\S* .*(upload_largest_first|delete_after_verified)\.py ", m.group(3)):
            continue
        out.append((int(m.group(1)), time.time() - etime_seconds(m.group(2)), m.group(3)))
    return out


UNIT = {"B": 1, "KiB": 1024, "MiB": M, "GiB": G, "TiB": 1024 ** 4}


def log_position(log, started):
    """Bytes done from rclone's own last stats line, only if fresh and from this run of rclone."""
    try:
        with open(log, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 6000))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(tail):
        m = re.match(r"(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d) .*?([\d.]+) ([KMGT]?i?B) / [\d.]+ [KMGT]?i?B, \d+%", line)
        if m:
            at = time.mktime(time.strptime(m.group(1), "%Y/%m/%d %H:%M:%S"))
            if at > started + 5 and time.time() - at < 45 and m.group(3) in UNIT:
                return int(float(m.group(2)) * UNIT[m.group(3)])
            return None
    return None


def file_position(pid, src):
    """(bytes read so far, file size) of the open source file, from lsof."""
    size = off = None
    for line in run("lsof", "-o", "-p", str(pid), "-F", "fsotn").splitlines():
        k, v = line[:1], line[1:]
        if k == "f":
            size = off = None
        elif k == "s":
            size = int(v)
        elif k == "o":
            off = int(v[2:] or "0", 16) if v.startswith("0x") else int(v[2:]) if v.startswith("0t") else None
        elif k == "n" and v == src:
            return off, size
    return None, None


_track = {}  # lane id -> (source, deque of (time, bytes))


def in_flight(lane, procs, sizes, now):
    for pid, started, cmd in procs:
        m = re.search(r"rclone copyto (.+?) " + re.escape(lane["remote"]) + "[:,]", cmd)
        if not m or f"--log-file {lane['folder']}/rclone.log" not in cmd:
            continue
        src = m.group(1)
        done, size = file_position(pid, src)
        size = size or next((n for rel, n in sizes.items() if src.endswith("/" + rel)), None)
        from_log = log_position(f"{lane['folder']}/rclone.log", started)
        if from_log is not None:
            done = from_log
        if done is not None and size:
            done = min(done, size)
        if _track.get(lane["id"], (None,))[0] != src:
            _track[lane["id"]] = (src, collections.deque(maxlen=13))  # about two minutes
        seen = _track[lane["id"]][1]
        if done is not None:
            seen.append((now, done))
        speed = None
        # The file is read in 128 MiB steps, so under a minute of readings the file's average so far is truer.
        if len(seen) > 1 and seen[-1][0] - seen[0][0] >= 60:
            speed = (seen[-1][1] - seen[0][1]) / (seen[-1][0] - seen[0][0])
        elif done and now - started > 5:
            speed = done / (now - started)
        return {"file": os.path.basename(src), "source": src, "size_bytes": size, "size_gib": gib(size) if size else None,
                "done_bytes": done, "done_gib": gib(done) if done is not None else None,
                "percent": round(100 * done / size, 1) if done is not None and size else None,
                "mib_per_s": round(speed / M, 1) if speed is not None else None,
                "eta_seconds": round((size - done) / speed) if speed and size and done is not None else None,
                "started_utc": utc(started), "started_epoch": started,
                "position_from": "rclone log" if from_log is not None else "position in the file"}
    return None


# ---------- amounts over time ----------
def transfers(lanes_raw, now):
    """Every real upload as (start, end, bytes). Files that were already in Drive moved no data."""
    out = []
    for r in lanes_raw:
        for x in r["uploads"]:
            if x.get("result") == "VERIFIED" and x.get("size_bytes"):
                end = epoch(x.get("written_utc"))
                if end:
                    start = epoch(x.get("started_utc")) or end - (x.get("seconds") or 1)
                    out.append((start, max(end, start + 1), x["size_bytes"]))
        f = r["now"]
        if f and f["done_bytes"]:
            out.append((f["started_epoch"], max(now, f["started_epoch"] + 1), f["done_bytes"]))
    return out


def moved_since(ts, since):
    """Bytes sent after `since`; an upload that straddles it counts for its share."""
    return sum(b * (e - max(s, since)) / (e - s) for s, e, b in ts if e > since)


def estimate(left, per_s, ts, now):
    """Seconds until `left` bytes are sent at this pace, waiting whenever Google's daily limit is used up."""
    if left <= 0:
        return 0, False
    if not per_s or per_s <= 0:
        return None, False
    step, t, limited = 600, now, False
    sent = collections.deque(((s + e) / 2, b) for s, e, b in sorted(ts, key=lambda x: x[0] + x[1]))
    used = sum(b for _, b in sent)
    while t < now + 60 * 86400:
        while sent and sent[0][0] < t - 86400:
            used -= sent.popleft()[1]
        room, want = max(0, DAILY_CAP - used), min(left, per_s * step)
        go = min(room, want)
        limited = limited or room < want
        if go >= left:
            return t + left / per_s - now, limited
        left -= go
        used += go
        t += step
        sent.append((t, go))
    return None, True


# ---------- one lane ----------
_last = {}  # lane id -> the last upload seen moving


def current(lane, procs, sizes, uploads, now):
    """The running upload. Once rclone ends, the file stays here as 'checking' until its receipt is written,
    so totals do not dip in between; once the receipt exists it counts there and only there."""
    def receipted(f):
        return any(f["source"].endswith("/" + rel_of(r)) and (epoch(r.get("written_utc")) or 0) >= f["started_epoch"] - 2 for r in uploads[-20:])
    f = in_flight(lane, procs, sizes, now)
    if f:
        _last[lane["id"]] = (now, f)
    else:
        seen, f = _last.get(lane["id"], (0, None))
        if not f or now - seen > 180 or not running(procs, lane["folder"])[0]:
            return None
        f = {**f, "checking": True, "mib_per_s": 0, "eta_seconds": 0}
    return None if receipted(f) else f


def lane_raw(lane, procs, now):
    f = lane["folder"]
    listed, begun = {}, set()  # begun: files on a list that an uploader has taken up
    tried = {rel_of(r) for r in cached(f"{f}/receipts.jsonl", read_jsonl)}
    for path in [p for pattern in lane["lists"] for p in sorted(glob.glob(pattern))]:
        rows = cached(path, read_list)
        for rel, size in rows:
            listed.setdefault(rel, size)
        if any(path in c for _, _, c in procs) or any(rel in tried for rel, _ in rows):
            begun.update(rel for rel, _ in rows)
    uploads, folders, sent = cached(f"{f}/receipts.jsonl", read_jsonl), [], []
    moving = current(lane, procs, listed, uploads, now)
    if "folder_prefix" in lane:
        folders = cached(lane["folder_prefix"] + "queue.csv", read_folder_queue)
        sent = cached(lane["folder_prefix"] + "receipts.jsonl", read_folder_receipts)
        listed.update((folder, size) for folder, size, ok, _, _ in folders if ok)
        moving = folder_live(lane, sent, now) or moving
        if sent or os.path.exists(lane["folder_prefix"] + "live.json"):
            begun.update(x[0] for x in folders)
        uploads = uploads + sent
    return {"lane": lane, "uploads": uploads, "folders": folders,
            "folder_tool": bool(folders) and folder_tool_running(lane, sent, now),
            "deletes": cached(f"{f}/delete-receipts.jsonl", read_jsonl), "listed": listed, "begun": begun,
            "now": moving}


def lane_view(raw, procs):
    lane, folder, listed = raw["lane"], raw["lane"]["folder"], raw["listed"]
    ok, problem = {}, {}
    for r in raw["uploads"]:
        rel = rel_of(r)
        if r.get("result") in GOOD:
            ok[rel] = r
            problem.pop(rel, None)
        elif rel not in ok:
            problem[rel] = r
    gone, held = {}, {}
    for r in raw["deletes"]:
        rel = rel_of(r)
        if r.get("result") == "DELETED":
            gone[rel] = r
            held.pop(rel, None)
        elif r.get("result") == "HELD" and rel not in gone:
            held[rel] = r
    left = {rel: n for rel, n in listed.items() if rel not in ok and (rel not in problem or problem[rel].get("result") in RETRY)}
    total = lambda d: sum(r.get("size_bytes") or 0 for r in d.values())
    now_done = (raw["now"] or {}).get("done_bytes") or 0
    # Next up, in the order the lane takes them: list by list, each list already largest first.
    now_src = (raw["now"] or {}).get("source") or ""
    queue = [(rel, n) for rel, n in left.items() if rel != now_src and not now_src.endswith("/" + rel)]
    # Removing a sent folder is its owner's decision, so it is not counted as a delete that is overdue.
    waiting = {rel for rel, r in ok.items() if rel not in gone and rel not in held and not r.get("folder_lane")}
    uploader, deleter = running(procs, folder)
    uploader = uploader or raw["folder_tool"] or (raw["now"] or {}).get("position_from") == "the folder lane"
    what = {x[0]: x[3] for x in raw["folders"]}
    staying = sorted((x for x in raw["folders"] if not x[2]), key=lambda x: -x[1])
    last_up, last_del = (max(d.values(), key=lambda r: r.get("written_utc") or "", default=None) for d in (ok, gone))
    return {
        "id": lane["id"], "name": lane["name"], "folder_exists": os.path.isdir(folder),
        "uploader_running": uploader, "deleter_running": deleter,
        "upload_stop_file": os.path.exists(f"{folder}/STOP"), "delete_stop_file": os.path.exists(f"{folder}/STOP-DELETE"),
        "listed_files": len(listed), "listed_gib": gib(sum(listed.values())),
        "uploaded_files": len(ok), "uploaded_gib": gib(total(ok)), "uploaded_bytes": total(ok),
        "deleted_files": len(gone), "freed_gib": gib(total(gone)), "freed_bytes": total(gone),
        "uploaded_waiting_for_delete_files": len(waiting),
        "left_files": len(left), "left_gib": gib(max(0, sum(left.values()) - now_done)), "left_bytes": max(0, sum(left.values()) - now_done),
        "waiting_to_start": bool(left) and not uploader and not any(rel in raw["begun"] for rel in left),
        "next": [{"file": rel, "size_bytes": n, **({"what": what[rel]} if rel in what else {})} for rel, n in queue[:5]],
        "folders_listed": sum(x[2] for x in raw["folders"]), "folders_done": sum(bool(r.get("folder_lane")) for r in ok.values()),
        "staying": [{"file": x[0], "size_bytes": x[1], "why": x[4]} for x in staying[:5]],
        "behind_files": len(queue[5:]), "behind_gib": gib(sum(n for _, n in queue[5:])),
        "uploading": {k: v for k, v in raw["now"].items() if k != "started_epoch"} if raw["now"] else None,
        "last_uploaded": {"file": os.path.basename(rel_of(last_up)), "utc": last_up.get("written_utc"), "mib_per_s": last_up.get("mib_per_s")} if last_up else None,
        "last_deleted": {"file": os.path.basename(rel_of(last_del)), "utc": last_del.get("written_utc")} if last_del else None,
        "held": [{"file": rel, "reason": r.get("reason") or "no reason recorded", "utc": r.get("written_utc")} for rel, r in held.items()],
        "upload_problems": [{"file": rel, "result": r.get("result"), "utc": r.get("written_utc")} for rel, r in problem.items()],
    }


# ---------- the whole picture ----------
def build(prev):
    now, errors = time.time(), []

    def attempt(what, fn, default=None):
        try:
            return fn()
        except Exception as e:  # one broken part must not hide the others
            errors.append(f"{what}: {type(e).__name__}")
            return default

    procs = attempt("processes", processes, [])
    sample = (time.time(), attempt("disk counters", counters, {}))
    ssd, mac = attempt("SSD space", lambda: space(SSD)), attempt("Mac space", lambda: space(MAC))
    ssd_disk = attempt("SSD name", lambda: whole_disk(SSD))
    ssd_rate = attempt("SSD rate", lambda: rate(ssd_disk, sample, prev))
    mac_rate = attempt("Mac rate", lambda: rate("disk0", sample, prev))
    raws = [r for r in (attempt(f"{l['name']} lane", lambda l=l: lane_raw(l, procs, now)) for l in LANES) if r]
    lanes = [v for v in (attempt(f"{r['lane']['name']} lane", lambda r=r: lane_view(r, procs)) for r in raws) if v]
    ts = transfers(raws, now)

    midnight = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    first = min((s for s, _, _ in ts), default=None)
    hour, day = moved_since(ts, now - 3600), moved_since(ts, now - 86400)
    span = min(3600, now - first) if first else 0
    average = hour / span if span > 60 else None
    left = sum(v["left_bytes"] for v in lanes)
    eta, limited = attempt("estimate", lambda: estimate(left, average, ts, now), (None, False))

    s = next((v for v in lanes if v["id"] == "ssd"), None)
    live = sum((r["now"] or {}).get("done_bytes") or 0 for r in raws)
    backup = None
    if s and "ssd_not_in_drive_gib" in BASELINE:  # optional: how much the whole disk still had to send
        left_all = max(0, BASELINE["ssd_not_in_drive_gib"] - s["uploaded_gib"])
        files_all = max(0, BASELINE["ssd_not_in_drive_files"] - s["uploaded_files"])
        queued = {rel for r in raws if r["lane"]["id"] == "ssd" for rel in r["listed"]}
        queued_gib = s["listed_gib"]
        backup = {"started_files": BASELINE["ssd_not_in_drive_files"], "started_gib": BASELINE["ssd_not_in_drive_gib"],
                  "done_files": s["uploaded_files"], "done_gib": s["uploaded_gib"], "left_files": files_all, "left_gib": round(left_all, 2),
                  "not_queued_files": max(0, BASELINE["ssd_not_in_drive_files"] - len(queued)),
                  "not_queued_gib": round(max(0, BASELINE["ssd_not_in_drive_gib"] - queued_gib), 1)}

    notices = []
    if SSD and ssd is None:
        notices.append("The SSD is not connected. Uploads from it cannot continue until it is plugged back in.")
    if mac and mac["free_gib"] < GOALS["mac_keep_free_gib"]:
        notices.append(f"The Mac is below its {GOALS['mac_keep_free_gib']} GiB safety floor. Uploads stop until there is more room.")
    for v in lanes:
        if v["waiting_to_start"]:
            notices.append(f"A new {v['name']} list is waiting to start. Files: {v['left_files']}.")
        elif v["left_files"] and not v["uploader_running"]:
            notices.append(f"{v['name']} uploads are not running. Files still on the list: {v['left_files']}.")
        if v["upload_stop_file"]:
            notices.append(f"{v['name']} uploads have been asked to stop (a STOP file is present).")
        if v["delete_stop_file"]:
            notices.append(f"{v['name']} clean-up has been asked to stop (a STOP-DELETE file is present).")
        if v["uploaded_waiting_for_delete_files"] and not v["deleter_running"]:
            notices.append(f"{v['name']} clean-up is not running. Uploaded files still taking up space: {v['uploaded_waiting_for_delete_files']}.")
    if day > DAILY_CAP * 0.9:
        notices.append("Close to Google's daily upload limit. Uploads may pause until older ones pass 24 hours.")

    data = {
        "time_utc": utc(now), "time_epoch": round(now), "refresh_seconds": EVERY,
        "baseline": BASELINE, "goals": GOALS,
        "ssd": {"configured": bool(SSD), "connected": ssd is not None, **(ssd or {}), "started_used_gib": BASELINE["ssd_used_gib"], "started_free_gib": BASELINE["ssd_free_gib"],
                "gained_gib": round(ssd["free_gib"] - BASELINE["ssd_free_gib"], 2) if ssd and BASELINE["ssd_free_gib"] is not None else None, "rate": ssd_rate, "written_since_boot_gib": written(sample, ssd_disk)},
        "mac": {"connected": mac is not None, **(mac or {}), "started_free_gib": BASELINE["mac_free_gib"],
                "gained_gib": round(mac["free_gib"] - BASELINE["mac_free_gib"], 2) if mac else None, "rate": mac_rate, "written_since_boot_gib": written(sample, "disk0")},
        "backup": backup, "lanes": lanes,
        "totals": {"uploaded_files": sum(v["uploaded_files"] for v in lanes), "uploaded_gib": gib(sum(v["uploaded_bytes"] for v in lanes)),
                   "uploaded_with_current_gib": gib(sum(v["uploaded_bytes"] for v in lanes) + live),
                   "deleted_files": sum(v["deleted_files"] for v in lanes), "freed_gib": gib(sum(v["freed_bytes"] for v in lanes)),
                   "left_files": sum(v["left_files"] for v in lanes), "left_gib": gib(left)},
        "sent": {"last_hour_gib": gib(hour), "today_gib": gib(moved_since(ts, midnight)), "last_24h_gib": gib(day),
                 "daily_limit_gib": gib(DAILY_CAP), "daily_limit_percent": round(100 * day / DAILY_CAP, 1),
                 "average_mib_s": round(average / M, 1) if average else None, "average_over_minutes": round(span / 60),
                 "covers": "uploads made by these lanes only"},
        "finish": {"seconds": round(eta) if eta is not None else None, "utc": utc(now + eta) if eta is not None else None,
                   "waits_for_daily_limit": limited, "covers": "files on the current lists only"},
        "notices": notices, "errors": errors,
    }
    return data, sample


def write(data):
    data["events_version"] = write_events()  # the list first, so the page never asks for one that is not there yet
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, OUT)


_events_key = None


def write_events():
    """Every receipt as [epoch, what, lane, path, bytes, MiB/s], newest first. Written only when a receipt changed.
    It is a script, not JSON, so the page can also load it when another local port is showing the page.
    Returns a short version mark that progress.json carries, so the page knows when to load it again."""
    global _events_key
    sources = [(l["id"], f"{l['folder']}/{name}") for l in LANES for name in ("receipts.jsonl", "delete-receipts.jsonl")]
    logs = [(lane, cached(path, read_jsonl)) for lane, path in sources]
    for l in LANES:
        if "folder_prefix" in l:
            sources.append((l["id"], l["folder_prefix"] + "receipts.jsonl"))
            logs.append((l["id"], cached(sources[-1][1], read_folder_receipts)))
    key = [_cache.get(path, (None,))[0] for _, path in sources]
    mark = hashlib.sha1(repr(key).encode()).hexdigest()[:10]
    if key == _events_key:
        return mark
    kinds = {"VERIFIED": "sent", "ALREADY_IN_DRIVE_VERIFIED": "in_drive", "DELETED": "deleted", "HELD": "kept"}
    rows, kept = [], {}
    for lane, log in logs:
        for r in log:
            what = kinds.get(r.get("result"), "failed")
            row = [epoch(r.get("written_utc")), what, lane, rel_of(r), r.get("size_bytes"), r.get("mib_per_s")]
            if what == "kept":  # noted again on every restart of the delete program: keep the latest
                kept[lane, rel_of(r)] = row
            else:
                rows.append(row)
    rows += kept.values()
    rows.reverse()  # so that, within one second, the later line comes first
    rows.sort(key=lambda r: -(r[0] or 0))
    text = json.dumps(rows).replace("<", "\\u003c")
    with open(EVENTS + ".tmp", "w") as f:
        f.write(f"window.EVENTS = {text};\n")
    os.replace(EVENTS + ".tmp", EVENTS)
    _events_key = key
    return mark


def history_row(d):
    r = lambda k: d[k].get("rate") or {}
    up = [v["uploading"]["mib_per_s"] for v in d["lanes"] if v["uploading"] and v["uploading"]["mib_per_s"] is not None]
    return {"t": d["time_epoch"], "ssd_free": d["ssd"].get("free_gib"), "mac_free": d["mac"].get("free_gib"),
            "up": d["totals"]["uploaded_gib"], "up_live": d["totals"]["uploaded_with_current_gib"], "freed": d["totals"]["freed_gib"],
            "mib_s": round(sum(up), 1) if up else 0,
            "ssd_r": r("ssd").get("read_mib_s"), "ssd_w": r("ssd").get("write_mib_s"),
            "mac_r": r("mac").get("read_mib_s"), "mac_w": r("mac").get("write_mib_s"),
            "ssd_wt": d["ssd"].get("written_since_boot_gib"), "mac_wt": d["mac"].get("written_since_boot_gib")}


def add_history(row):
    with open(HISTORY, "a") as f:
        f.write(json.dumps(row) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", required=True); ap.add_argument("--init", action="store_true"); ap.add_argument("--once", action="store_true")
    ap.add_argument("--ssd-volume", default=""); ap.add_argument("--ssd-job", default=""); ap.add_argument("--mac-job", default="")
    ap.add_argument("--remote", default="gdrive"); ap.add_argument("--keep-free-gib", type=float, default=45, help="floor for the Mac's free space")
    o = ap.parse_args()
    if o.init:
        return init(o)
    if not os.path.exists(os.path.join(o.site, "dashboard.json")):
        ap.error("no dashboard.json in --site: run with --init first")
    configure(o.site)
    if o.once:
        _, sample = build(None)
        time.sleep(3)
        write(build(sample)[0])
        return 0
    lock = open(os.path.join(HERE, ".progress.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("Another copy for this site is already running.")
        return 1
    old = cached(HISTORY, read_jsonl)
    if not old:
        add_history({"t": epoch(BASELINE["utc"]), "ssd_free": BASELINE["ssd_free_gib"], "mac_free": BASELINE["mac_free_gib"],
                     "up": 0, "up_live": 0, "freed": 0, "mib_s": 0, "baseline": True})
    last_row = old[-1].get("t", 0) if old else 0
    _, sample = build(None)
    while True:
        time.sleep(EVERY - time.time() % EVERY)
        try:
            data, sample = build(sample)
            write(data)
            if data["time_epoch"] - last_row >= HISTORY_EVERY - 1:
                add_history(history_row(data))
                last_row = data["time_epoch"]
        except Exception as e:  # keep going; the page shows the age of the last good update
            print(f"{utc(time.time())} {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
