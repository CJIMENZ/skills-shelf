#!/usr/bin/env python3
"""Apply a plan (csv) of moves, renames and duplicate removals to Google Drive, one action at a time.

Default is a DRY RUN: it reads Drive to check every step and prints what it would do. It changes
nothing until you add --armed.

  organize.py --plan plan.csv                     dry run of every "safe now" row
  organize.py --plan plan.csv --rows 1-5          dry run of some rows
  organize.py --plan plan.csv --armed --rows 1    really do row 1
  organize.py --plan plan.csv --armed             really do every "safe now" row not already done

Plan columns: row, action (move | rename | trash-duplicate), item (file | folder), source_path, source_id,
size_bytes, md5, destination, keep_path, keep_id, reason, status, links_checked. Paths are from the top of My
Drive. plan_duplicates.py writes the duplicate rows; find_links.py fills links_checked.
Receipts go to receipts.jsonl beside the plan, each with how to undo it.

Rules built in:
  * Only rows whose status is exactly "safe now" are ever done. To release another row, a person
    changes its status in the plan after the approval for it is recorded.
  * Nothing in or into a folder given with --protect is ever touched, and a folder that holds one is not moved.
  * A duplicate is trashed only when links_checked is "none": no catalog, page or script points at that copy.
  * Files are identified by Drive id, size and md5, never by name alone. If anything differs from the
    plan, the row is HELD and nothing is changed.
  * A duplicate goes to Drive's trash (restorable for 30 days) only after the copy being kept is read
    back with the same size and md5. Nothing is permanently deleted and the trash is never emptied.
  * Never overwrites: if something with the destination name exists, the row is HELD.
  * Never moves, renames or trashes an item that is shared or sits in a shared folder, and never moves
    anything into a shared folder.
  * Stops at the first Drive error or failed read-back. Every row is written to the receipts file.
"""
import argparse, csv, json, os, shutil, subprocess, sys, time

RCLONE = os.environ.get("RCLONE_BIN") or shutil.which("rclone") or os.path.expanduser("~/.local/bin/rclone")
REMOTE = "gdrive:"  # --remote
NEVER = []  # --protect fills it
SAFE = "safe now"


class Hold(Exception):
    """The live Drive does not match the plan: skip this row."""


class Stop(Exception):
    """Something went wrong: stop the whole run."""


def rclone(*args, ok_missing=False):
    p = subprocess.run([RCLONE, *args, "--tpslimit", "8", "--retries", "1"],
                       capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        if ok_missing and p.returncode in (3, 4):   # directory / file not found
            return None
        raise Stop(f"rclone {args[0]} failed ({p.returncode}): {p.stderr.strip()[-300:]}")
    return p.stdout


def split(path):
    return path.rsplit("/", 1) if "/" in path else ("", path)


def listing(folder, trashed=False):
    args = ["lsjson", "--hash", "--drive-skip-shortcuts", REMOTE + folder]
    if trashed:
        args.append("--drive-trashed-only")
    out = rclone(*args, ok_missing=True)
    return json.loads(out) if out else []


def find(path, drive_id):
    """(the item with this id in its folder or None, how many items share its name)"""
    folder, name = split(path)
    items = listing(folder)
    return (next((x for x in items if x["ID"] == drive_id), None),
            sum(x["Name"] == name for x in items))


def same_content(item, size, md5):
    return str(item["Size"]) == str(size) and (item.get("Hashes") or {}).get("md5", "") == md5


def inside(path, folder):
    return path == folder or path.startswith(folder + "/")


def is_shared(folder):
    """Does the nearest existing folder at or above this one have anyone but the owner on it?"""
    while folder:
        up, name = split(folder)
        out = rclone("lsjson", "--dirs-only", "-M", "--drive-metadata-permissions", "read",
                     REMOTE + up, ok_missing=True)
        item = next((x for x in json.loads(out or "[]") if x["Name"] == name), None)
        if item:
            raw = (item.get("Metadata") or {}).get("permissions")
            if raw is None:
                raise Hold("could not read who the destination folder is shared with")
            return any(p.get("role") != "owner" for p in json.loads(raw))
        folder = split(folder)[0]
    return False


def item_is_shared(path, drive_id):
    """Does this exact item (by id), or the folder it sits in, have anyone but the owner on it?"""
    folder = split(path)[0]
    out = rclone("lsjson", "-M", "--drive-metadata-permissions", "read", "--drive-skip-shortcuts",
                 REMOTE + folder, ok_missing=True)
    item = next((x for x in json.loads(out or "[]") if x["ID"] == drive_id), None)
    raw = ((item or {}).get("Metadata") or {}).get("permissions")
    if raw is None:
        raise Hold("could not read who the source is shared with")
    return any(p.get("role") != "owner" for p in json.loads(raw)) or is_shared(folder)


def check_source(row):
    path, name = row["source_path"], split(row["source_path"])[1]
    item, same_name = find(path, row["source_id"])
    if not item:
        raise Hold("source is not at the planned path any more")
    if item["Name"] != name:
        raise Hold("source has been renamed")
    if item["IsDir"] != (row["item"] == "folder"):
        raise Hold("source is not the kind of item the plan expects")
    if row["item"] == "file" and row["md5"] and not same_content(item, row["size_bytes"], row["md5"]):
        raise Hold("source content has changed since the plan")
    if item_is_shared(path, row["source_id"]):
        raise Hold("source, or the folder it is in, is shared with someone")
    return item, same_name


def do_move(row, armed):
    src, dst, drive_id = row["source_path"], row["destination"], row["source_id"]
    item, same_name = check_source(row)
    folder, name = split(dst)
    if any(x["Name"].lower() == name.lower() and x["ID"] != drive_id for x in listing(folder)):
        raise Hold("something with that name is already at the destination")
    if is_shared(folder):
        raise Hold("destination folder is shared with someone")
    if row["item"] == "folder":
        if same_name != 1:
            raise Hold("two folders share this name; a person must choose")
        if inside(dst, src):
            raise Hold("destination is inside the source")
    if not armed:
        return "would move"
    if row["item"] == "folder":
        rclone("moveto", REMOTE + src, REMOTE + dst)
    else:
        # The remote name in front of the path is required: without it rclone would move to the Mac.
        rclone("backend", "moveid", REMOTE, drive_id, REMOTE + dst)
    now, _ = find(dst, drive_id)
    if not now or now["Name"] != name:
        raise Stop("after the move, the same Drive id is not at the destination")
    if row["item"] == "file" and row["md5"] and not same_content(now, row["size_bytes"], row["md5"]):
        raise Stop("after the move, the content does not match")
    return "moved"


def do_trash(row, armed):
    src, drive_id = row["source_path"], row["source_id"]
    if row["item"] != "file" or not row["md5"] or not row["keep_id"] or row["keep_id"] == drive_id:
        raise Hold("row does not name a separate copy to keep")
    item, same_name = check_source(row)
    keep, _ = find(row["keep_path"], row["keep_id"])
    if not keep or not same_content(keep, row["size_bytes"], row["md5"]):
        raise Hold("the copy to keep was not read back with the same size and md5")
    a, b = (item["Hashes"].get("sha256"), keep["Hashes"].get("sha256"))
    if a and b and a != b:
        raise Hold("sha256 differs")
    if not armed:
        return "would trash"
    folder, name = split(src)
    target = src
    if same_name > 1:
        # Two files in this folder share the name, so a path could hit the wrong one.
        # Give this exact file (by id) a unique name in the same folder first.
        stem, ext = os.path.splitext(name)
        name = f"{stem} [duplicate {drive_id[-8:]}]{ext}"
        target = f"{folder}/{name}" if folder else name
        rclone("backend", "moveid", REMOTE, drive_id, REMOTE + target)
    now, count = find(target, drive_id)
    if not now or now["Name"] != name or count != 1:
        raise Stop("could not pin down the one file to trash")
    rclone("deletefile", "--drive-use-trash=true", REMOTE + target)
    left, _ = find(target, drive_id)
    if left:
        raise Stop("the duplicate is still in the folder")
    keep, _ = find(row["keep_path"], row["keep_id"])
    if not keep or not same_content(keep, row["size_bytes"], row["md5"]):
        raise Stop("the kept copy could not be read back; restore the duplicate from Drive's trash")
    if not any(x["ID"] == drive_id for x in listing(folder, trashed=True)):
        raise Stop("the duplicate left its folder but was not seen in Drive's trash; check by hand")
    return "trashed"


def guard(row):
    for path in (row["source_path"], row["destination"], row["keep_path"]):
        if any(inside(path, n) for n in NEVER):
            raise Hold("protected folder")
    if any(inside(n, row["source_path"]) for n in NEVER):
        raise Hold("a protected folder is inside it")
    if row["action"] == "trash-duplicate" and (row.get("links_checked") or "").strip() != "none":
        raise Hold("links to this copy have not been checked, or something links to it: run find_links.py")


def wanted(text):
    rows = set()
    for part in text.split(","):
        a, _, b = part.partition("-")
        rows.update(range(int(a), int(b or a) + 1))
    return rows


def main():
    global REMOTE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--receipts", help="default: receipts.jsonl beside the plan")
    ap.add_argument("--remote", default="gdrive", help="rclone remote name (default: gdrive)")
    ap.add_argument("--protect", action="append", default=[], help="folder never to touch, for example one another lane is still filling; repeatable")
    ap.add_argument("--rows", help="for example 1-5,9")
    ap.add_argument("--armed", action="store_true", help="really change Drive")
    o = ap.parse_args()
    REMOTE = o.remote.rstrip(":") + ":"
    NEVER.extend(x.strip("/") for x in o.protect)
    o.receipts = o.receipts or os.path.join(os.path.dirname(os.path.abspath(o.plan)), "receipts.jsonl")
    only = wanted(o.rows) if o.rows else None
    done = set()
    if os.path.exists(o.receipts):
        with open(o.receipts) as f:
            done = {r["source_id"] + r["action"] for r in map(json.loads, f) if r["result"] in ("moved", "trashed")}
    tally = {}
    with open(o.plan, newline="") as f:
        plan = list(csv.DictReader(f))
    for row in plan:
        if (only and int(row["row"]) not in only) or row["status"] != SAFE:
            continue
        if row["source_id"] + row["action"] in done:
            continue
        stop = None
        try:
            guard(row)
            if row["action"] == "trash-duplicate":
                result, note = do_trash(row, o.armed), ""
            elif row["action"] in ("move", "rename"):
                result, note = do_move(row, o.armed), ""
            else:
                raise Hold("unknown action")
        except Hold as e:
            result, note = "HELD", str(e)
        except (Stop, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            result, note, stop = "FAILED", str(e), True
        tally[result] = tally.get(result, 0) + 1
        print(f'{row["row"]:>4}  {result:<11} {row["source_path"]}  ->  {row["destination"]}  {note}', flush=True)
        if o.armed:
            undo = ("restore it from Drive's trash within 30 days" if result == "trashed"
                    else f'move id {row["source_id"]} back to {row["source_path"]}' if result == "moved" else "")
            with open(o.receipts, "a") as f:
                f.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), result=result,
                        note=note, undo=undo, **row), ensure_ascii=False) + "\n")
        if stop:
            print("STOPPED. Look at this row before running again.")
            break
    print(("ARMED run: " if o.armed else "DRY RUN, nothing changed: ") + (json.dumps(tally) if tally else "no rows to do"))
    return 1 if "FAILED" in tally else 0


if __name__ == "__main__":
    sys.exit(main())
