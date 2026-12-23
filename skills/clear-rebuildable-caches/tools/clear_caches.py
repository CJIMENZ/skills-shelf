#!/usr/bin/env python3
"""Remove rebuildable cache folders listed in a manifest. Dry run unless --armed.

  clear_caches.py --manifest manifest.csv                     dry run, every ELIGIBLE row
  clear_caches.py --manifest manifest.csv --rows 1,3          dry run, those rows
  clear_caches.py --manifest manifest.csv --rows 1,3 --armed  REMOVE those rows
  clear_caches.py --selftest                                  test in a temporary folder it makes

A row is removed only if every check passes at that moment:
  verdict is ELIGIBLE; the path is a real folder whose resolved path equals the manifest path;
  it is under the home folder, not a protected or Drive-mirrored location (Documents, Desktop, Downloads); it is the same folder
  (inode) with nothing written since the manifest; it holds no other mounted disk; git does not
  track or fail to ignore it; nothing under it is open; no command line names it or its parent
  project; no program is working from its parent project.

Links are deleted as links and never followed. Checks see only this user's programs.
Make the manifest with build_manifest.py. Column parent_process_waiver is blank by default. A program name in it excuses only that
program's working folder being in the parent project, never anything under the path itself.
Exit code: 0 all rows passed, 1 a row was refused or failed, 2 bad usage.
"""
import argparse, csv, datetime, json, os, shutil, stat, subprocess, sys, tempfile, time

HOME = os.path.realpath(os.path.expanduser("~"))
PROTECTED = ["Documents", "Desktop", "Downloads", "Pictures", "Movies", "Music", "Google Drive",
             ".Trash", ".ssh", ".gnupg", ".claude", ".codex",
             "Library/Application Support", "Library/CloudStorage", "Library/Mobile Documents",
             "Library/Containers", "Library/Group Containers", "Library/Keychains"]


def under(p, top):
    return p == top or p.startswith(top.rstrip("/") + "/")


def lsof():
    """[(pid, command, fd, path)] for every open file this user can see; None if it failed."""
    r = subprocess.run(["/usr/sbin/lsof", "-nP", "-F", "pcfn"], capture_output=True)
    out, pid, cmd, fd = [], None, "", ""
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        k, v = line[:1], line[1:]
        if k == "p": pid, cmd = int(v), ""
        elif k == "c": cmd = v
        elif k == "f": fd = v
        elif k == "n" and v.startswith("/"): out.append((pid, cmd, fd, v))
    return out if any(o[0] == os.getpid() for o in out) else None


def processes():
    r = subprocess.run(["/bin/ps", "-axww", "-o", "pid=,ppid=,command="], capture_output=True)
    rows = []
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        a = line.split(None, 2)
        if len(a) == 3: rows.append((int(a[0]), int(a[1]), a[2]))
    parent, mine, p = {x[0]: x[1] for x in rows}, set(), os.getpid()
    while p and p not in mine:
        mine.add(p); p = parent.get(p, 0)
    return [x for x in rows if x[0] not in mine] if rows else None


def measure(path):
    """bytes on disk (each file once), newest file change, whether another disk is inside"""
    dev, seen, total, newest, foreign, errors = os.lstat(path).st_dev, set(), 0, 0, False, []
    for r, ds, fs in os.walk(path, onerror=errors.append):
        s = os.lstat(r)
        foreign |= s.st_dev != dev
        total += s.st_blocks * 512
        for f in fs:
            s = os.lstat(os.path.join(r, f))
            if s.st_ino in seen: continue
            seen.add(s.st_ino); total += s.st_blocks * 512; newest = max(newest, s.st_mtime)
    return total, newest, foreign, len(errors)


def git_problem(path, parent):
    d = parent                            # the repository root may be any folder above, not only the parent
    while not os.path.lexists(os.path.join(d, ".git")):
        if d == os.path.dirname(d): return None
        d = os.path.dirname(d)
    g = ["git", "--no-optional-locks", "-C", parent]
    t = subprocess.run(g + ["ls-files", "--", path], capture_output=True)
    if t.returncode: return "git could not be read in the parent project"
    if t.stdout.strip(): return "git tracks files under it"
    if subprocess.run(g + ["check-ignore", "-q", path]).returncode: return "git does not ignore it"
    return None


def check(row, home):
    """returns (reasons it must not be removed, bytes)"""
    p, parent, bad = row["path"], row.get("parent_project", ""), []
    if row["verdict"] != "ELIGIBLE": return ["marked " + row["verdict"]], 0
    if not os.path.isabs(p) or os.path.normpath(p) != p: return ["path is not a plain absolute path"], 0
    if not under(p, home) or p == home: return ["not under " + home], 0
    if not os.path.lexists(p): return ["does not exist"], 0
    if os.path.realpath(p) != p: return ["path goes through a link"], 0
    if not stat.S_ISDIR(os.lstat(p).st_mode): return ["not a folder"], 0
    rel = os.path.relpath(p, home)
    if "/" not in rel: return ["a top-level home folder"], 0
    for x in PROTECTED:
        if under(rel, x) or under(x, rel): return ["protected location: " + x], 0
    if not parent or not under(p, parent) or p == parent or not under(parent, home) or parent == home:
        return ["parent_project is missing or does not contain the path"], 0
    if os.path.realpath(parent) != parent: return ["parent project goes through a link"], 0
    if str(os.lstat(p).st_ino) != str(row["inode"]): bad.append("not the same folder as in the manifest")
    size, newest, foreign, errors = measure(p)
    if foreign: bad.append("another disk is mounted inside")
    if errors: bad.append("%d folders could not be read" % errors)
    if newest > float(row["newest_file_epoch"]) + 1: bad.append("written to since the manifest was made")
    g = git_problem(p, parent)
    if g: bad.append(g)
    waived = {x.strip() for x in (row.get("parent_process_waiver") or "").split(";") if x.strip()}
    files, procs = lsof(), processes()
    if files is None or procs is None:
        bad.append("could not list open files or programs")
    else:
        hits = sorted({"%s (pid %d)" % (c, i) for i, c, f, n in files if under(n, p)})
        if hits: bad.append("open under the path: " + ", ".join(hits[:5]))
        cw = sorted({"%s (pid %d)" % (c, i) for i, c, f, n in files
                     if f == "cwd" and under(n, parent) and not under(n, p) and c not in waived})
        if cw: bad.append("working from the parent project: " + ", ".join(cw[:5]))
        cl = [str(i) for i, _, c in procs if p in c or parent + "/" in c or c.endswith(parent)]
        if cl: bad.append("named on a command line: pid " + ", ".join(cl[:5]))
    return bad, size


def free(path):
    s = os.statvfs(path)
    return s.f_bavail * s.f_frsize


def remove(p):
    """Delete the tree. shutil.rmtree uses folder handles here and does not follow links."""
    if not shutil.rmtree.avoids_symlink_attacks: raise OSError("no safe tree removal on this Python")
    for r, ds, fs in os.walk(p):          # Go's module cache is read-only: allow deletion inside it
        m = os.lstat(r).st_mode
        if not m & stat.S_IWUSR: os.chmod(r, stat.S_IMODE(m) | stat.S_IWUSR, follow_symlinks=False)
    shutil.rmtree(p)


def run(rows, armed, home, receipts, say=print, settle=5):
    refused, total = 0, 0
    for row in rows:
        p = row["path"]
        bad, size = check(row, home)
        gib = "%.2f GiB" % (size / 2**30)
        if bad:
            refused += 1
            say("REFUSED       row %s  %s\n              %s" % (row["row"], p, "; ".join(bad)))
            if not armed: continue
            rec = {"result": "refused", "reasons": bad, "bytes_freed": 0}
        elif not armed:
            total += size
            say("WOULD REMOVE  row %s  %s  (%d bytes, %s)" % (row["row"], gib, size, p))
            continue
        else:
            rec, before = {"result": "removed"}, free(home)
            try:
                remove(p)
            except OSError as e:
                rec = {"result": "failed", "error": str(e)}
                refused += 1
            os.sync(); time.sleep(settle)
            after = free(home)
            rec.update(still_exists=os.path.lexists(p), bytes_measured=size, free_before=before,
                       free_after=after, bytes_freed=after - before)
            total += after - before
            say("%-13s row %s  %s  free space changed by %.2f GiB (folder measured %s)"
                % (rec["result"].upper(), row["row"], p, (after - before) / 2**30, gib))
        rec = {"time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
               "row": row["row"], "path": p, **rec}
        with open(receipts, "a") as f:
            f.write(json.dumps(rec) + "\n"); f.flush(); os.fsync(f.fileno())
    say("%s: %d row(s), %d refused or failed, %.2f GiB %s" % ("ARMED" if armed else "DRY RUN, nothing removed",
        len(rows), refused, total / 2**30, "freed" if armed else "would be removed"))
    return 1 if refused else 0


def selftest():
    top = os.path.realpath(tempfile.mkdtemp(prefix="clear-caches-selftest-"))
    home, rec, res = top + "/home", top + "/receipts.jsonl", []
    def make(name, verdict="ELIGIBLE", waiver=""):
        d = "%s/work/%s/target" % (home, name)
        os.makedirs(d + "/sub")
        open(d + "/sub/f", "w").write("x" * 9000)
        return dict(row=name, path=d, parent_project=os.path.dirname(d), verdict=verdict,
                    inode=os.lstat(d).st_ino, newest_file_epoch=time.time(), parent_process_waiver=waiver)
    def go(row, armed=True):
        out = []
        return run([row], armed, home, rec, out.append, 0), "\n".join(out)
    def test(name, ok, detail=""):
        res.append(ok); print("%s  %s" % ("PASS" if ok else "FAIL", name) + ("" if ok else "\n" + str(detail)))
    def refuses(name, row, text):
        c, o = go(row)
        test(name, c == 1 and text in o and os.path.lexists(row["path"]), o)
    procs = []
    try:
        r = make("dry"); c, o = go(r, False)
        test("dry run removes nothing and writes no receipt", c == 0 and os.path.isdir(r["path"]) and not os.path.exists(rec), o)
        r = make("ok"); keep = top + "/outside"; os.mkdir(keep); open(keep + "/keep", "w").write("k")
        os.symlink(keep, r["path"] + "/link"); c, o = go(r)
        test("armed removes the folder, keeps the project", c == 0 and not os.path.exists(r["path"]) and os.path.isdir(r["parent_project"]), o)
        test("a link leading out is not followed", os.path.exists(keep + "/keep"))
        j = json.loads(open(rec).read().splitlines()[-1])
        test("receipt has free space before and after", j["result"] == "removed" and {"free_before", "free_after", "bytes_freed"} <= set(j), j)
        r = make("ro"); os.chmod(r["path"] + "/sub", 0o555); c, o = go(r)
        test("read-only folders are removed", c == 0 and not os.path.exists(r["path"]), o)
        refuses("NOT ELIGIBLE is refused", make("no", "NOT ELIGIBLE"), "marked NOT ELIGIBLE")
        r = make("real"); l = home + "/work/lnk"; os.symlink(r["path"], l)
        refuses("a path that is a link is refused", dict(r, path=l, parent_project=home + "/work"), "through a link")
        refuses("a path outside home is refused", dict(r, path=keep, parent_project=top), "not under")
        refuses("a path with .. is refused", dict(r, path=r["path"] + "/../target"), "plain absolute")
        d = home + "/Documents/p/target"; os.makedirs(d)
        refuses("a Drive-mirrored location is refused", dict(r, path=d, parent_project=os.path.dirname(d)), "protected")
        refuses("a replaced folder is refused", dict(make("ino"), inode=1), "not the same folder")
        refuses("a folder written to later is refused", dict(make("new"), newest_file_epoch=time.time() - 999), "written to since")
        r = make("open")
        with open(r["path"] + "/sub/f"): refuses("an open file is refused", r, "open under the path")
        r = make("cwd", waiver="sleep"); procs.append(subprocess.Popen(["/bin/sleep", "60"], cwd=r["path"])); time.sleep(.5)
        refuses("a program inside the path is refused even with a waiver", r, "open under the path")
        r = make("pcwd"); procs.append(subprocess.Popen(["/bin/sleep", "60"], cwd=r["parent_project"])); time.sleep(.5)
        refuses("a program working from the parent project is refused", r, "working from the parent")
        c, o = go(dict(r, parent_process_waiver="sleep"), False)
        test("a named waiver excuses only the parent project", c == 0, o)
        r = make("cmd"); procs.append(subprocess.Popen(["/usr/bin/tail", "-f", "/dev/null", r["parent_project"] + "/x"], stderr=subprocess.DEVNULL)); time.sleep(.5)
        refuses("a command line naming the project is refused", r, "named on a command line")
        r = make("git"); subprocess.run(["git", "init", "-q", r["parent_project"]], check=True)
        refuses("a folder git does not ignore is refused", r, "git does not ignore")
        r = make("mono/packages/app"); root = home + "/work/mono"; subprocess.run(["git", "init", "-q", root], check=True)
        refuses("a nested folder git does not ignore is refused", r, "git does not ignore")
        open(root + "/.gitignore", "w").write("target/\n"); c, o = go(r, False)
        test("a nested folder git ignores passes", c == 0, o)
        subprocess.run(["git", "-C", root, "add", "-f", r["path"]], check=True)
        refuses("a nested folder with tracked files is refused", r, "git tracks files")
    finally:
        for q in procs: q.kill(); q.wait()
        shutil.rmtree(top)
    print("selftest: %d of %d passed" % (sum(res), len(res)))
    return 0 if all(res) else 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--manifest", help="path to manifest.csv")
    a.add_argument("--rows", help="row numbers, e.g. 1,3; needed with --armed; default: every ELIGIBLE row")
    a.add_argument("--armed", action="store_true", help="really remove")
    a.add_argument("--selftest", action="store_true", help="test in a temporary folder")
    o = a.parse_args()
    if o.selftest: return selftest()
    if not o.manifest: a.error("--manifest is required")
    if o.armed and not o.rows: a.error("--armed needs --rows")
    rows = list(csv.DictReader(open(o.manifest, newline="")))
    if o.rows:
        want = [x.strip() for x in o.rows.split(",")]
        have = {r["row"]: r for r in rows}
        if len(set(want)) != len(want) or any(w not in have for w in want): a.error("unknown or repeated row number")
        rows = [have[w] for w in want]
    else:
        rows = [r for r in rows if r["verdict"] == "ELIGIBLE"]
    receipts = os.path.join(os.path.dirname(os.path.abspath(o.manifest)), "receipts.jsonl")
    if o.armed: open(receipts, "a").close()
    return run(rows, o.armed, HOME, receipts)


if __name__ == "__main__":
    sys.exit(main())
