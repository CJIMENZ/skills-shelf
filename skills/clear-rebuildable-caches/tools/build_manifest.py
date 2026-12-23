#!/usr/bin/env python3
"""Find and measure rebuildable cache and build folders, and write the manifest clear_caches.py reads. Read-only
apart from --out. Every row starts as NOT ELIGIBLE; a person or lead makes a row ELIGIBLE after judging it.

  build_manifest.py --find DIR [--find DIR ...] --out manifest.csv [--min-mb 100]
  build_manifest.py --path FOLDER [--path FOLDER ...] --out manifest.csv

--find looks for folders named target, node_modules, .next, .turbo, .gradle, .venv, venv, DerivedDataCache,
Intermediate, and Go's pkg/mod. --path adds one folder by name. For each it records size on disk, last write,
what has it open, what is working from the parent project, the parent's git state, whether it sits in a folder
the Drive app may mirror, and the likely rebuild command. That command is a guess from the files in the
project: check it before trusting it.
"""
import argparse, csv, datetime, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import clear_caches as cc
NAMES = {"target", "node_modules", ".next", ".turbo", ".gradle", ".venv", "venv", "DerivedDataCache", "Intermediate"}
iso = lambda t: datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds") if t else ""


def rebuild(path, parent):
    has, n = (lambda f: os.path.exists(os.path.join(parent, f))), os.path.basename(path)
    if n == "target" or path.endswith(("/target/debug", "/target/release")):
        return ("Rust build output", "cargo build --locked", "network and a long build") if has("Cargo.toml") and has("Cargo.lock") else ("build output", "", "unknown")
    if n == "node_modules":
        for lock, cmd in (("pnpm-lock.yaml", "pnpm install --frozen-lockfile"), ("package-lock.json", "npm ci"), ("yarn.lock", "yarn install --frozen-lockfile"), ("bun.lock", "bun install --frozen-lockfile")):
            if has(lock): return "installed packages", cmd, "network, minutes"
        return "installed packages", "", "no lock file: versions may differ"
    if n in (".next", ".turbo"): return "web build output", "run the project's build script", "build, no download"
    if path.endswith("/pkg/mod"): return "Go module download cache", "go mod download, in each Go project", "network, short"
    if n in (".venv", "venv"): return "Python environment", "", "network; needs a full requirements or lock file"
    return "cache", "", "unknown"


def gitstate(parent):
    g = ["git", "--no-optional-locks", "-C", parent]
    if subprocess.run(g + ["rev-parse", "--git-dir"], capture_output=True).returncode: return "not a git project"
    n = len([l for l in subprocess.run(g + ["status", "--porcelain"], capture_output=True, text=True).stdout.splitlines() if ".DS_Store" not in l])
    u = subprocess.run(g + ["log", "--oneline", "HEAD", "--not", "--remotes"], capture_output=True, text=True)
    return f"{n} uncommitted, " + (f"{len(u.stdout.splitlines())} commits on no remote branch (last fetch)" if not u.returncode else "no commits")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--find", action="append", default=[]); ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--out", required=True); ap.add_argument("--min-mb", type=float, default=100)
    o = ap.parse_args()
    if not o.find and not o.path: ap.error("give --find or --path")
    if os.path.exists(o.out): sys.exit("--out exists already")
    found = [os.path.realpath(p) for p in o.path]
    for top in o.find:
        for d, ds, _ in os.walk(os.path.realpath(top)):
            for x in list(ds):
                p = os.path.join(d, x)
                if os.path.islink(p) or x in (".git", ".Trash", "Library"): ds.remove(x)
                elif x in NAMES or p.endswith("/pkg/mod"): ds.remove(x); found.append(p)
    files, procs, rows = cc.lsof(), cc.processes(), []
    if files is None or procs is None: sys.exit("could not list open files or programs")
    for p in dict.fromkeys(found):
        if not os.path.isdir(p): sys.exit("not a folder: " + p)
        size, newest, _, errors = cc.measure(p)
        if size < o.min_mb * 1e6 and p not in [os.path.realpath(x) for x in o.path]: continue
        parent = os.path.dirname(p)
        if os.path.basename(parent) in ("target", "pkg"): parent = os.path.dirname(parent)
        opened = sorted({f"{c} (pid {i})" for i, c, f, n in files if cc.under(n, p)})
        cwd = sorted({f"{c} (pid {i})" for i, c, f, n in files if f == "cwd" and cc.under(n, parent) and not cc.under(n, p)})
        lines = [str(i) for i, _, c in procs if p in c or parent + "/" in c]
        mirrored = any(cc.under(p, f"{cc.HOME}/{x}") for x in ("Documents", "Desktop", "Downloads"))
        what, cmd, cost = rebuild(p, parent)
        rows.append(dict(path=p, size_bytes=size, size_gib="%.2f" % (size / 2**30), what_it_is=what, rebuild_command=cmd, rebuild_cost=cost, last_modified=iso(newest),
                         open_files_now="; ".join(opened[:3]) or "none", parent_cwd_now="; ".join(cwd[:3]) or "none", command_lines_now="pid " + ", ".join(lines[:3]) if lines else "none",
                         parent_project=parent, parent_git=gitstate(parent), drive_mirrored="yes" if mirrored else "no", verdict="NOT ELIGIBLE", reason="not judged yet",
                         inode=os.lstat(p).st_ino, newest_file_epoch="%.3f" % newest, parent_process_waiver=""))
    if not rows: sys.exit("nothing found at or above --min-mb")
    rows.sort(key=lambda r: -r["size_bytes"])
    with open(o.out, "x", newline="") as f:
        w = csv.DictWriter(f, ["row", "checked_at"] + list(rows[0])); w.writeheader()
        for i, r in enumerate(rows, 1): w.writerow(dict(row=i, checked_at=iso(time.time()), **r))
    print(f"{len(rows)} rows, {sum(r['size_bytes'] for r in rows)/2**30:.2f} GiB, all NOT ELIGIBLE until judged. Written to {o.out}")
    for i, r in enumerate(rows[:15], 1): print(f"{i:4} {r['size_gib']:>7} GiB  {r['path']}  open: {r['open_files_now']}  parent in use: {r['parent_cwd_now']}  git: {r['parent_git']}")


if __name__ == "__main__": main()
