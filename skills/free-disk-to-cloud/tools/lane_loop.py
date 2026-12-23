#!/usr/bin/env python3
"""Run the folder lane: send every upload_ok=yes row of JOB/mac-folder-queue.csv not yet archived,
largest first, one at a time (rows under a --first path before the rest). After each: read files back from Drive and compare hashes.
Deletes nothing. Stop: `touch STOP-LANE` in JOB. It UPLOADS unless --dry-run is given.
Google takes about 750 GB in 24 hours, and an archive cut off by that limit has to be sent again from its start. So a folder
only starts if it fits in what is left, counted from this lane's receipts and any given with --also. With --wait-on-limit the
lane waits for room and resumes by itself; without it, it stops (exit 6).
Usage: lane_loop.py --job JOB --dest gdrive:ARCHIVE [--first PATH] [--wait-pid N] [--floor-gib 60]
                    [--also OTHER-JOB/receipts.jsonl ...] [--wait-on-limit] [--dry-run]"""
import calendar, argparse, csv, json, os, shlex, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(TOOLS, "folder_to_cloud.py")
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--job", required=True); a.add_argument("--dest", required=True); a.add_argument("--first", default=""); a.add_argument("--floor-gib", default="60")
a.add_argument("--also", action="append", default=[]); a.add_argument("--wait-on-limit", action="store_true"); a.add_argument("--daily-gb", type=float, default=750)
a.add_argument("--wait-pid", type=int); a.add_argument("--dry-run", action="store_true")
a.add_argument("--selftest-dir", default="", help="used by selftest.py only, passed on to remove_archived.py"); o = a.parse_args()
H = os.path.abspath(o.job); QUEUE = os.path.join(H, "mac-folder-queue.csv"); M = o.first.rstrip("/"); W = ["--job", H, "--dest", o.dest]
if not os.path.exists(QUEUE): sys.exit("no mac-folder-queue.csv in the job folder")
for x in o.also:
    if not os.path.exists(x): sys.exit("--also: no such file: " + x)
os.makedirs(os.path.join(H, "logs"), exist_ok=True)
say = lambda m: print(f"[{time.strftime('%H:%M:%S')}] LANE {m}", flush=True)
jl = lambda f: [json.loads(x) for x in open(os.path.join(H, f))] if os.path.exists(os.path.join(H, f)) else []
def naming(p):
    return os.path.basename(os.path.dirname(p)) + "__" + os.path.basename(p), os.path.dirname(p)
def ok(): return {r["folder"] for r in jl("receipts.jsonl") if r["result"] == "HASH_MATCH" and "/_selftest/" not in r["archive"]}
def test(name):
    if name not in {t["archive"] for t in jl("restore-tests.jsonl")}: say(f"restore test {name}: exit {subprocess.run([sys.executable, '-I', T, *W, '--test-restore', name, '--samples', '20']).returncode}")
if o.wait_pid and not o.dry_run:
    say(f"waiting for PID {o.wait_pid}")
    while subprocess.run(["ps", "-p", str(o.wait_pid)], capture_output=True).returncode == 0: time.sleep(5)
def removal(p, name):
    """Dry-run the removal check once and write one line for the lead. Only safe_to_move=yes rows."""
    out = os.path.join(H, "REMOVAL-READY.md"); have = open(out).read() if os.path.exists(out) else ""
    row = next((r for r in csv.DictReader(open(QUEUE)) if r["folder"] == p), None)
    if f"`{name}`" in have or not row or row.get("safe_to_move") != "yes": return
    c = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "remove_archived.py"), "--job", H, name, *(["--selftest-dir", o.selftest_dir] if o.selftest_dir else [])], capture_output=True, text=True)
    open(os.path.join(H, "logs", name + ".removal-check.txt"), "w").write(c.stdout + c.stderr)
    with open(out, "a") as f:
        if not have: f.write("# Removal steps for the lead. Each command is a dry run; add --armed to remove. Nothing here has been removed.\n")
        f.write(f"- `{name}`: {p}, {int(row['size_bytes'])/2**30:.1f} GiB. Check at {time.strftime('%b %d %H:%M')}: {'ALL CHECKS PASSED' if c.returncode == 0 else 'NOT READY, see logs/' + name + '.removal-check.txt'}. safe_to_move={row['safe_to_move']} ({row['safe_evidence']}). Command: {shlex.join(['python3', TOOLS + '/remove_archived.py', '--job', H, name])}\n")
    say(f"removal check {name}: exit {c.returncode}")
def room():
    """Bytes that should still fit under the daily limit, keeping 15 GB spare."""
    used = 0
    for path in [os.path.join(H, "receipts.jsonl")] + o.also:
        for r in jl(path):
            t = r.get("finished_utc") or r.get("written_utc")
            if t and time.time() - calendar.timegm(time.strptime(t, "%Y-%m-%dT%H:%M:%SZ")) < 86400 and r.get("result") != "ALREADY_IN_DRIVE_VERIFIED": used += r.get("bytes") or r.get("size_bytes") or 0
    return o.daily_gb * 1e9 - 15e9 - used
def hold(why):
    """Wait half an hour. False if the lane should stop instead."""
    if not o.wait_on_limit: say(f"stopping: {why}. Run the same command again later, or use --wait-on-limit"); return False
    say(f"waiting: {why}, looking again in 30 minutes")
    for _ in range(90):
        if os.path.exists(os.path.join(H, "STOP-LANE")): break
        time.sleep(20)
    return True
tried, final = {}, 0
while True:
    if not o.dry_run:
        for p in ok(): test(naming(p)[0]); removal(p, naming(p)[0])
    if os.path.exists(os.path.join(H, "STOP-LANE")): say("STOP-LANE present: stopped"); break
    rows = [r for r in csv.DictReader(open(QUEUE)) if r["upload_ok"] == "yes" and r["folder"] not in ok() and tried.get(r["folder"], 0) < 2]
    rows.sort(key=lambda r: (not (M and (r["folder"] + "/").startswith(M + "/")), -int(r["size_bytes"])))
    if o.dry_run: [print(round(int(r["size_bytes"])/2**30, 1), "fits now" if int(r["size_bytes"]) < room() else "would wait", *naming(r["folder"])) for r in rows]; break
    if not rows: say("nothing left to send"); break
    big = [r for r in rows if int(r["size_bytes"]) >= o.daily_gb * 1e9 - 15e9]
    if len(big) == len(rows): say(f"stopping: {big[0]['folder']} is larger than one day's limit, so archive its subfolders instead"); final = 2; break
    can = [r for r in rows if int(r["size_bytes"]) < room()]
    if not can:
        if hold("no waiting folder fits under the daily limit yet"): continue
        final = 6; break
    p = can[0]["folder"]; name, base = naming(p)
    code = subprocess.run([sys.executable, "-I", "-u", T, *W, "--floor-gib", o.floor_gib, "--folder", p, "--base", base, "--name", name, "--go"]).returncode
    say(f"{name}: exit {code}")
    if code == 6:
        if hold("Google's daily limit is reached"): continue
        final = 6; break
    if code in (4, 5): say("stopping: needs a person"); final = code; break
    if code: tried[p] = tried.get(p, 0) + (2 if code == 2 else 1); time.sleep(60)
sys.exit(final)
