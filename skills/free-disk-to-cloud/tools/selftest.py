#!/usr/bin/env python3
"""Offline test of the lane tools beside it. Takes about 40 seconds.

Everything happens in a temporary folder. "Drive" is a folder in it, reached through an rclone remote that
exists only in this program's environment, and rclone's real settings file is never read. Nothing is
uploaded anywhere and no real file is touched.   Usage: selftest.py
"""
import csv, json, os, shutil, subprocess, sys, tempfile, time
if len(sys.argv) > 1: print(__doc__); sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); sys.dont_write_bytecode = True
top = os.path.realpath(tempfile.mkdtemp(prefix="lane-selftest-")); cloud = top + "/cloud"; os.mkdir(cloud)
open(top + "/.made-by-selftest", "x").close(); other = os.path.realpath(tempfile.mkdtemp(prefix="lane-other-"))
os.environ.update(RCLONE_CONFIG=os.devnull, RCLONE_CONFIG_FAKEDRIVE_TYPE="alias", RCLONE_CONFIG_FAKEDRIVE_REMOTE=cloud, PYTHONDONTWRITEBYTECODE="1")
def run(tool, *a): return subprocess.run([sys.executable, f"{T}/{tool}", *a], capture_output=True, text=True)
def ok(name, cond, p=None):
    print(("PASS  " if cond else "FAIL  ") + name, flush=True)
    if not cond: print((p.stdout + p.stderr)[-3000:] if p else ""); raise SystemExit(1)
def put(path, n):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(os.urandom(n))
jl = lambda p: [json.loads(x) for x in open(p)]
helper = None
try:
    # single files: scan, upload, delete
    src, job = top + "/src", top + "/job"; os.mkdir(job)
    for n, s in (("a/big.bin", 900_000), ("mid.bin", 500_000), ("b/small.bin", 200_000), ("held.bin", 150_000), ("open.bin", 140_000), ("tiny.bin", 10), (".git/x.bin", 900_000)): put(f"{src}/{n}", s)
    time.sleep(1.1)
    q = job + "/queue.csv"
    p = run("scan_and_queue.py", "files", src, "--folder-id", "FAKE", "--min-mb", "0.1", "--older-than-days", "0", "--out", q)
    rows = list(csv.DictReader(open(q)))
    ok("scan lists big files largest first and leaves out .git and tiny files", [r["ssd_relative_path"] for r in rows] == ["a/big.bin", "mid.bin", "b/small.bin", "held.bin", "open.bin"], p)
    up = ("upload_largest_first.py", q, "--root", src, "--job", job, "--remote", "fakedrive", "--min-free-gib", "0")
    blank = job + "/blank.csv"; open(blank, "w").write("ssd_relative_path,size_bytes,drive_destination_folder_id\nmid.bin,500000,\n")
    p = run(up[0], blank, *up[2:]); ok("upload refuses a row with no Drive folder", p.returncode == 2 and not os.listdir(cloud), p)
    open(job + "/STOP", "w").close(); p = run(*up); os.remove(job + "/STOP"); ok("upload honours STOP", p.returncode == 0 and not os.listdir(cloud), p)
    p = run(*up); r = jl(job + "/receipts.jsonl")
    ok("upload verifies every file, in order, and deletes nothing", p.returncode == 0 and [x["result"] for x in r] == ["VERIFIED"] * 5 and r[0]["ssd_relative_path"] == "a/big.bin" and os.path.exists(src + "/mid.bin"), p)
    p = run(*up); ok("a second run sends nothing", p.returncode == 0 and len(jl(job + "/receipts.jsonl")) == 5, p)
    open(cloud + "/b/small.bin", "r+b").write(b"damaged")                    # cloud copy no longer identical
    os.utime(src + "/mid.bin", (time.time() + 60,) * 2)                       # changed since hashed
    helper = open(src + "/open.bin", "rb")
    de = ("delete_after_verified.py", "--root", src, "--drive-root", "FAKE", "--job", job, "--remote", "fakedrive", "--watch", "--hold", "held.bin")
    p = run(*de); ok("delete without --armed removes nothing", p.returncode == 0 and "would delete" in p.stdout and os.path.exists(src + "/a/big.bin"), p)
    w = subprocess.Popen([sys.executable, f"{T}/{de[0]}", *de[1:], "--armed"], stdout=subprocess.DEVNULL)
    out = job + "/delete-receipts.jsonl"
    for _ in range(60):
        time.sleep(.5)
        if os.path.exists(out) and len(jl(out)) >= 5: break
    open(job + "/STOP-DELETE", "w").close(); w.wait(40)
    d = {x["relative_path"]: (x["result"], x.get("reason")) for x in jl(out)}
    ok("only the proven, unchanged, closed, unheld file is deleted", d == {"a/big.bin": ("DELETED", None), "mid.bin": ("HELD", "changed since hashed"), "b/small.bin": ("HELD", "no identical Drive copy"), "held.bin": ("HELD", "hold list"), "open.bin": ("HELD", "open by a program")}
       and not os.path.exists(src + "/a/big.bin") and all(os.path.exists(f"{src}/{n}") for n in ("mid.bin", "b/small.bin", "held.bin", "open.bin")))
    helper.close(); helper = None
    fake = top + "/fake-rclone"; lj = top + "/limitjob"; os.mkdir(lj)
    open(fake, "w").write("#!/bin/sh\nif [ \"$1\" = copyto ]; then while [ $# -gt 0 ]; do [ \"$1\" = --log-file ] && echo 'googleapi: Error 403: User rate limit exceeded' >> \"$2\"; shift; done; exit 7; fi\nexit 3\n"); os.chmod(fake, 0o755)
    os.environ["RCLONE_BIN"] = fake; p = run(up[0], q, "--root", src, "--job", lj, "--min-free-gib", "0"); os.environ.pop("RCLONE_BIN")
    ok("the daily upload limit ends the run with exit 6", p.returncode == 6 and jl(lj + "/receipts.jsonl")[-1]["result"] == "UPLOAD_FAILED", p)
    # folders as archives
    import folder_to_cloud as L
    fj = top + "/fjob"; os.mkdir(fj); dest = "fakedrive:Archive"; L.configure(fj, dest, 0)
    ok("archive round trip, odd names, unreadable file, stopped upload", L.selftest() == 0)
    proj = top + "/old/proj"
    for n in ("x", "a/y", "a/b/z"): put(f"{proj}/{n}", 3000)
    os.symlink("x", proj + "/ln")
    fq = fj + "/mac-folder-queue.csv"; p = run("scan_and_queue.py", "folders", proj, "--out", fq)
    loop = ("lane_loop.py", "--job", fj, "--dest", dest, "--floor-gib", "0", "--selftest-dir", top)
    p = run(*loop); ok("folder rows start as not cleared, so nothing is sent", p.returncode == 0 and not os.path.exists(cloud + "/Archive/old__proj.tar"), p)
    t = open(fq).read().replace(",no,needs owner,", ",yes,needs owner,").replace("not judged yet,no,", "finished,yes,"); open(fq, "w").write(t)
    p = run(*loop, "--daily-gb", "15.000001"); ok("a folder that does not fit under the daily limit is not started", p.returncode in (2, 6) and not os.path.exists(cloud + "/Archive/old__proj.tar"), p)
    open(fj + "/other.jsonl", "w").write(json.dumps(dict(result="VERIFIED", size_bytes=735e9, written_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
    p = run(*loop, "--also", fj + "/other.jsonl"); ok("what another lane sent today counts too", p.returncode == 6 and not os.path.exists(cloud + "/Archive/old__proj.tar"), p)
    p = run(*loop); name = "old__proj"
    ok("lane sends the cleared folder, tests a restore, checks removal", os.path.exists(f"{cloud}/Archive/{name}.tar") and "ALL CHECKS PASSED" in open(fj + "/REMOVAL-READY.md").read(), p)
    rm = ("remove_archived.py", "--job", fj, name, "--selftest-dir", top)
    # a folder outside home that this test did not make is refused, whatever its path says
    real, oj = other + "/lane-remove-test-1/proj", other + "/job"; put(real + "/x", 10); os.mkdir(oj)
    for j in (oj, fj): open(j + "/receipts.jsonl", "a").write(json.dumps(dict(result="HASH_MATCH", archive="fakedrive:Archive/real.tar", folder=real)) + "\n")
    for how in ([oj], [oj, "--selftest-dir", top], [oj, "--selftest-dir", other], [fj, "--selftest-dir", top]):
        p = run("remove_archived.py", "real", "--armed", "--job", *how); ok("a real folder with lane-remove-test- in its path is refused", p.returncode == 1 and "REFUSED this folder is protected" in p.stderr and os.path.exists(real + "/x"), p)
    p = run(*rm); ok("removal without --armed removes nothing", p.returncode == 0 and os.path.exists(proj + "/x"), p)
    put(proj + "/new", 5); p = run(*rm, "--armed"); ok("a new file blocks removal", p.returncode == 2 and os.path.exists(proj + "/x"), p); os.remove(proj + "/new")
    s = os.stat(proj + "/x"); old = open(proj + "/x", "rb").read(); put(proj + "/x", 3000); os.utime(proj + "/x", ns=(s.st_atime_ns, s.st_mtime_ns))
    p = run(*rm, "--armed"); ok("a file with other content but the same size and time is kept", p.returncode == 1 and os.path.exists(proj + "/x") and not os.path.exists(proj + "/a"), p)
    open(proj + "/x", "wb").write(old); os.utime(proj + "/x", ns=(s.st_atime_ns, s.st_mtime_ns))
    p = run(*rm, "--armed"); ok("removal finishes when everything matches", p.returncode == 0 and not os.path.exists(proj), p)
    p = run("what_is_writing.py", "--seconds", "2", "--step", "1"); ok("disk write sampler runs", p.returncode == 0 and "written" in p.stdout, p)
    print("SELFTEST PASSED")
finally:
    if helper: helper.close()
    shutil.rmtree(top, ignore_errors=True); shutil.rmtree(other, ignore_errors=True)
