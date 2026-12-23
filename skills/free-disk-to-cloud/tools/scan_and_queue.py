#!/usr/bin/env python3
"""Find where the space is and write the queues the upload tools read. Read-only apart from --out.

  scan_and_queue.py space ROOT [--depth 3] [--min-gib 1]
      Biggest folders, measured as space on disk, each hard-linked file counted once.
  scan_and_queue.py files ROOT --folder-id DRIVE_FOLDER_ID --out queue.csv [--min-mb 100] [--older-than-days 7]
      Single files, largest first, for upload_largest_first.py. The path below ROOT is kept in Drive.
  scan_and_queue.py folders FOLDER [FOLDER ...] --out JOB/mac-folder-queue.csv
      One row per folder, largest first, for folder_to_cloud.py and lane_loop.py. Every row starts with
      upload_ok=no and safe_to_move=no: a person or lead changes them to yes after judging the folder.

Left out of "files": hidden folders, Library, Applications, repositories, dependency and build folders,
app bundles, photo libraries, links, sidecar files (._*), online-only cloud files, and --exclude paths.
Large unreadable areas are counted and reported, never worked around. --out never overwrites a file.
"""
import argparse, csv, os, stat, sys, time
G = 2**30
SKIP_NAMES = {"Library", "Applications", "node_modules", "target", ".git", "System", "DerivedDataCache", "Intermediate"}
SKIP_ENDS = (".photoslibrary", ".app", ".git", ".xcodeproj", ".sparsebundle", ".fcpbundle")
SECRET = (".env", ".pem", ".p12", ".key", ".kdbx", "id_rsa")
MIRRORED = tuple(os.path.expanduser("~/" + x) + "/" for x in ("Documents", "Desktop", "Downloads"))
ONLINE_ONLY = 0x40000000  # macOS "dataless" flag: reading such a file would download it


def walk(root, skip=lambda path, name: False):
    """(path, lstat) for each regular file on the same disk; unreadable folders are collected in walk.denied."""
    dev, todo = os.stat(root).st_dev, [root]
    while todo:
        d = todo.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            walk.denied.append(d); continue
        for e in entries:
            try:
                s = e.stat(follow_symlinks=False)
            except OSError:
                continue
            online = getattr(s, "st_flags", 0) & ONLINE_ONLY
            if stat.S_ISDIR(s.st_mode):
                if s.st_dev == dev and not online and not skip(e.path, e.name): todo.append(e.path)
            elif stat.S_ISREG(s.st_mode) and not online:
                yield e.path, s
walk.denied = []


def write(out, header, rows):
    with open(out, "x", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def space(a):
    root, sizes, seen = os.path.abspath(a.root), {}, set()
    for p, s in walk(root):
        if s.st_nlink > 1:
            if (s.st_dev, s.st_ino) in seen: continue
            seen.add((s.st_dev, s.st_ino))
        parts = os.path.relpath(os.path.dirname(p), root).split("/")
        for i in range(0 if parts == ["."] else 1, min(len(parts), a.depth) + 1):
            k = "/".join(parts[:i]) if i else "(files directly here)"
            sizes[k] = sizes.get(k, 0) + s.st_blocks * 512
    print("     GiB  folder (a parent includes its children)")
    for k, v in sorted(sizes.items(), key=lambda x: -x[1]):
        if v >= a.min_gib * G: print(f"{v/G:8.2f}  {k}")


def files(a):
    root, now, rows = os.path.abspath(a.root), time.time(), []
    if not a.folder_id.strip(): sys.exit("--folder-id must not be blank")
    out = {os.path.abspath(os.path.join(root, x)) for x in a.exclude}
    skip = lambda p, n: n.startswith(".") or n in SKIP_NAMES or n.endswith(SKIP_ENDS) or p in out
    for p, s in walk(root, skip):
        n = os.path.basename(p)
        if s.st_size < a.min_mb * 1e6 or now - s.st_mtime < a.older_than_days * 86400 or p in out: continue
        if n.startswith("._") or n.endswith(SECRET): continue
        rel = os.path.relpath(p, root)
        rows.append([rel, s.st_size, a.folder_id.strip(), rel, "yes" if p.startswith(MIRRORED) else "no",
                     time.strftime("%Y-%m-%d", time.localtime(s.st_mtime))])
    rows.sort(key=lambda r: -r[1])
    write(a.out, ["ssd_relative_path", "size_bytes", "drive_destination_folder_id", "remote_path", "mirrored_folder", "modified"], rows)
    print(f"{len(rows)} files, {sum(r[1] for r in rows)/G:.2f} GiB, written to {a.out}")
    for r in rows[:15]: print(f"{r[1]/G:8.2f} GiB  {r[0]}" + ("  [in a folder the sync app may mirror]" if r[4] == "yes" else ""))


def folders(a):
    rows = []
    for f in dict.fromkeys(os.path.abspath(x) for x in a.folder):
        if not os.path.isdir(f) or os.path.islink(f): sys.exit("not a plain folder: " + f)
        size = n = new = 0
        for p, s in walk(f): size += s.st_blocks * 512; n += 1; new = max(new, s.st_mtime)
        rows.append([f, size, n, "", "", "no", "needs owner", "not judged yet", "no", "last write " + time.strftime("%Y-%m-%d %H:%M", time.localtime(new))])
    rows.sort(key=lambda r: -r[1])
    write(a.out, "rank folder size_bytes files what owner upload_ok remove_after reason safe_to_move safe_evidence".split(), [[i] + r for i, r in enumerate(rows, 1)])
    print(f"{len(rows)} folders, {sum(r[1] for r in rows)/G:.2f} GiB, written to {a.out}. All start as upload_ok=no.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("space"); p.add_argument("root"); p.add_argument("--depth", type=int, default=3); p.add_argument("--min-gib", type=float, default=1); p.set_defaults(go=space)
    p = sub.add_parser("files"); p.add_argument("root"); p.add_argument("--folder-id", required=True); p.add_argument("--out", required=True)
    p.add_argument("--min-mb", type=float, default=100); p.add_argument("--older-than-days", type=float, default=7)
    p.add_argument("--exclude", action="append", default=[], help="path below ROOT to leave out; repeatable"); p.set_defaults(go=files)
    p = sub.add_parser("folders"); p.add_argument("folder", nargs="+"); p.add_argument("--out", required=True); p.set_defaults(go=folders)
    a = ap.parse_args(); a.go(a)
    if walk.denied: print(f"could not read {len(walk.denied)} folders, for example {walk.denied[0]}: their size is unknown")


if __name__ == "__main__": main()
