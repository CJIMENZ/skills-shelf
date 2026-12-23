#!/usr/bin/env python3
"""routine_ledger.py - what scheduled routines did, what is due, and what they left.

Modes (run "routine_ledger.py MODE --help"; with no MODE you get "report"):
  report   runs on one local day, by routine, from the run ledger (default)
  due      what is due on one day, from a schedules folder (with ledger status)
  next     the next time each routine is due after now
  output   did a workspace folder get a file during a run window?

  routine_ledger.py --selftest   checks itself on built-in made-up data

Read-only. No network. Standard library only. It opens only what you name:
the ledger (--file or ROUTINE_LEDGER), a schedules folder (--schedules), a
workspace folder (--workspace / --workspaces) and a state file (--state).
It never calls a runtime.

"ok" in a ledger means the turn finished. It is not proof the job was done.

Exit code: 0 on success (even if routines failed), 1 if --selftest fails,
2 if an input cannot be read or the arguments are bad.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from zoneinfo import ZoneInfo

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
# Not counted as output: running notes (MEMORY.md), files delivered to a routine (inbox/),
# and work-item logs (items/), which are often written when a run raises a blocker.
NOT_OUTPUT = ("MEMORY.md", "inbox", "items")
# Phrases that say a tool or access was missing. A match means "read this
# reply", not "proved failed"; no match does not prove the job was done.
MISSING_ACCESS = [
    r"(?:\bnot|n['\u2019]t)\s+(?:\w+\s+){0,2}connected\b",
    r"(?:\bnot|n['\u2019]t)\s+among\s+my\s+tools",
    r"\b(?:tool|connector|connection)s?\b[^.\n]{0,60}?(?:\bnot|n['\u2019]t)\s+(?:\w+\s+)?(?:available|loaded)\b",
    r"\binsufficient_scope\b",
    r"\bpermission denied\b",
    r"\b(?:not authori[sz]ed|unauthori[sz]ed)\b",
    r"\bunreachable\b",
    r"\bno access to\b",
]


class InputError(Exception):
    pass


# ---------- small helpers ----------

def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def parse_ts(value):
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise InputError("cannot read %s: %s" % (path, e.strerror))
    except ValueError:
        raise InputError("not valid JSON: %s" % path)


# ---------- inputs ----------

def load(path):
    """Return (rows, torn_count, not_object_count)."""
    rows, torn, odd = [], 0, 0
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    torn += 1  # a half-written line
                    continue
                if isinstance(r, dict):
                    rows.append(r)
                else:
                    odd += 1
    except OSError as e:
        raise InputError("cannot read ledger %s: %s" % (path or "(none given)", e.strerror))
    return rows, torn, odd


def load_schedules(folder):
    """Return (routines, defaults, problems). Files starting with _ are not routines files."""
    try:
        names = sorted(os.listdir(folder))
    except OSError as e:
        raise InputError("cannot read schedules folder %s: %s" % (folder, e.strerror))
    defaults, routines, problems = {}, [], []
    for name in names:
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        if name == "_defaults.json":
            defaults = read_json(path)
            continue
        if name.startswith("_"):
            continue
        try:
            doc = read_json(path)
        except InputError as e:
            problems.append(str(e))
            continue
        if not isinstance(doc, dict):
            problems.append("%s: not a JSON object" % name)
            continue
        owner = doc.get("id") or name[:-5]
        for r in doc.get("routines") or []:
            key = "%s/%s" % (owner, r.get("name", "?"))
            s = r.get("schedule")
            try:
                if not isinstance(s, dict) or s.get("type", "weekly") != "weekly":
                    raise ValueError
                days = [s["days"]] if isinstance(s["days"], str) else list(s["days"])
                expanded = expand_days(days)
                hh, mm = str(s["time"]).split(":")
                at = dt.time(int(hh), int(mm))
            except (KeyError, ValueError, TypeError, AttributeError):
                problems.append("%s: schedule form not supported, check it by hand" % key)
                continue
            routines.append({"routine": key, "vibe_id": owner, "days": days, "expanded": expanded,
                             "time": at, "own_enabled": r.get("enabled")})
    return routines, defaults, problems


def expand_days(days):
    out = set()
    for d in days:
        d = d.lower()
        if d == "daily":
            out.update(range(7))
        elif d == "weekdays":
            out.update(range(5))
        elif d == "weekends":
            out.update((5, 6))
        else:
            out.add(DAYS.index(d))  # ValueError on an unknown name
    if not out:
        raise ValueError("no days")
    return out


def load_state(path):
    if not path:
        return {}
    doc = read_json(path)
    if not isinstance(doc, dict):
        raise InputError("state file is not a JSON object: %s" % path)
    return doc


def enabled_of(routine, state, defaults):
    """Saved state, then the routine's own flag, then the folder default, then on."""
    saved = (state.get("routineEnabled") or {}).get(routine["routine"])
    if isinstance(saved, bool):
        return saved, "saved state"
    if isinstance(routine["own_enabled"], bool):
        return routine["own_enabled"], "routine file"
    if isinstance(defaults.get("routinesEnabled"), bool):
        return defaults["routinesEnabled"], "folder default"
    return True, "assumed on"


def resolve_tz(ap, name, defaults):
    name = name or os.environ.get("ROUTINE_TZ") or defaults.get("timezone") or "UTC"
    try:
        return name, ZoneInfo(name)
    except Exception:
        ap.error("unknown time zone: %s" % name)


# ---------- ledger rows ----------

def attribute(row, start, routines, replies_by_turn):
    """Name a routine row. Returns (name, how, reason_if_not_attributed)."""
    if row.get("routine"):
        return row["routine"], "ledger", None
    vibe, turn = row.get("vibe_id"), row.get("turn_id")
    if not vibe:
        return "?/(%s)" % row.get("kind", "?"), "none", "no routine and no vibe_id field"
    fallback = "%s/(%s)" % (vibe, row.get("kind", "?"))
    saved = replies_by_turn.get((vibe, turn))
    if saved:
        return saved, "state file (same turn_id)", None
    if not routines:
        return fallback, "none", "no routine field; give --schedules to match by time"
    if start is None:
        return fallback, "none", "no routine field and no usable time"
    hits = []
    for r in routines:
        if r["vibe_id"] != vibe or start.weekday() not in r["expanded"]:
            continue
        slot = dt.datetime.combine(start.date(), r["time"], tzinfo=start.tzinfo)
        late = (start - slot).total_seconds()
        if -120 <= late <= 1800:
            hits.append(r["routine"])
    if len(hits) == 1:
        return hits[0], "inferred from schedule", None
    return fallback, "none", ("no routine field; %d schedules of this vibe fit the start time" % len(hits))


def reply_check(row, name, ok, state):
    """Does the recorded reply say a tool or access was missing?"""
    text = row.get("reply") or row.get("summary")
    if not isinstance(text, str):
        saved = (state.get("routineResults") or {}).get(name) or {}
        same = saved.get("turnId") is not None and saved.get("turnId") == row.get("turn_id")
        text = saved.get("summary") if same else None
    if not ok:
        return "not checked (run failed)", None
    if not isinstance(text, str):
        return "cannot tell (no reply recorded)", None
    for pat in MISSING_ACCESS:
        m = re.search(pat, text, re.I)
        if m:
            return "SAYS MISSING ACCESS", m.group(0)
    return "no missing-access phrase", None


def model_of(r):
    asked, got = r.get("model_requested"), r.get("model_actual")
    if got in (None, "", "not available"):
        return "%s (asked; actual not recorded)" % asked if asked else "-", asked, None
    if asked and asked != got:
        return "%s (asked %s)" % (got, asked), asked, got
    return got, asked, got


def build_runs(rows, tz, routines=(), state=None, stall_s=60.0, all_kinds=False):
    """Turn ledger rows into runs. Returns (runs, excluded_counts)."""
    state = state or {}
    by_turn = {}
    for key, v in (state.get("routineResults") or {}).items():
        if isinstance(v, dict) and v.get("turnId"):
            by_turn[(key.split("/")[0], v["turnId"])] = key
    runs, excluded = [], {"no_usable_ts": 0, "not_a_routine_turn": 0}
    for r in rows:
        end = parse_ts(r.get("ts"))
        if end is None:
            excluded["no_usable_ts"] += 1
            continue
        if not all_kinds and r.get("kind") != "routine":
            excluded["not_a_routine_turn"] += 1
            continue
        end = end.astimezone(tz)
        dur, wall = num(r.get("duration_ms")), num(r.get("wall_ms"))
        start = end - dt.timedelta(milliseconds=wall or dur or 0)
        start = start.astimezone(tz)
        if r.get("kind") == "routine" or r.get("routine"):
            name, how, why = attribute(r, start, routines, by_turn)
        else:
            name, how, why = "%s/(%s)" % (r.get("vibe_id", "?"), r.get("kind", "?")), "not a routine", None
        ok = r.get("ok") is not False
        stall = (wall - dur) / 1000.0 if (dur is not None and wall is not None) else None
        model, asked, got = model_of(r)
        check, phrase = reply_check(r, name, ok, state)
        runs.append({
            "date": end.date().isoformat(), "end": end, "start": start,
            "ended_local": end.strftime("%H:%M:%S"), "started_local": start.strftime("%H:%M:%S"),
            "routine": name, "vibe_id": r.get("vibe_id") or name.split("/")[0],
            "attribution": how, "unattributed_reason": why,
            "turn": r.get("turn_id"), "ok": ok,
            "duration_s": None if dur is None else round(dur / 1000.0, 1),
            "wall_s": None if wall is None else round(wall / 1000.0, 1),
            "stall_s": None if stall is None else round(stall, 1),
            "stalled": bool(stall is not None and stall > stall_s),
            "model": model, "model_requested": asked, "model_actual": got,
            "num_turns": num(r.get("num_turns")), "session_id": r.get("session_id"),
            "reply_check": check, "reply_phrase": phrase, "output": None, "output_files": [],
        })
    runs.sort(key=lambda x: x["end"])
    return runs, excluded


# ---------- output check ----------

def check_output(folder, start, end, slack_s=2.0, ignore=NOT_OUTPUT, min_bytes=2):
    """file-in-window | file-outside-window | none | no-workspace.

    file-outside-window: nothing was written inside the window, but the folder has
    a file written that local day, or with that date in its name.
    """
    if not os.path.isdir(folder):
        return {"status": "no-workspace", "files": [], "outside": [], "too_small": []}
    lo = start - dt.timedelta(seconds=slack_s)
    hi = end + dt.timedelta(seconds=slack_s)
    tz = start.tzinfo
    days = {start.date(), end.date()}
    inside, outside, small = [], [], []
    for base, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and d not in ignore and not d.startswith("."))
        for n in sorted(names):
            path = os.path.join(base, n)
            if n.startswith(".") or n in ignore or os.path.islink(path):
                continue
            try:
                st = os.stat(path)
            except OSError:
                continue
            when = dt.datetime.fromtimestamp(st.st_mtime, tz)
            rel = os.path.relpath(path, folder)
            item = {"file": rel, "bytes": st.st_size, "modified": when.strftime("%Y-%m-%d %H:%M:%S")}
            in_window = lo <= when <= hi
            related = when.date() in days or any(d.isoformat() in n for d in days)
            if st.st_size < min_bytes:
                if in_window or related:
                    small.append(item)
            elif in_window:
                inside.append(item)
            elif related:
                outside.append(item)
    status = "file-in-window" if inside else "file-outside-window" if outside else "none"
    return {"status": status, "files": inside, "outside": outside, "too_small": small}


def add_outputs(runs, root, reply_only=(), ignore=NOT_OUTPUT):
    for x in runs:
        if x["routine"] in reply_only:
            x["output"] = "reply-only"
            continue
        vibe = str(x["vibe_id"])
        if os.path.basename(vibe) != vibe or vibe in ("", ".", ".."):
            x["output"] = "no-workspace"
            continue
        res = check_output(os.path.join(root, vibe), x["start"], x["end"], ignore=ignore)
        x["output"] = res["status"]
        x["output_files"] = [f["file"] for f in (res["files"] or res["outside"])]


def public(x):
    return {k: v for k, v in x.items() if k not in ("end", "start", "vibe_id")}


# ---------- modes ----------

def common(p, state=True, schedules=True):
    p.add_argument("--tz", help="IANA zone (else ROUTINE_TZ, else the schedules folder default, else UTC)")
    p.add_argument("--file", default=os.path.expanduser(os.environ.get("ROUTINE_LEDGER", "")),
                   help="run ledger, JSON lines (else ROUTINE_LEDGER)")
    p.add_argument("--routine", help="only routines whose name contains this text")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    if schedules:
        p.add_argument("--schedules", help="folder of <id>.json routine definitions")
    if state:
        p.add_argument("--state", help="runtime state file: saved replies (routineResults) and on/off switches (routineEnabled)")


def day_arg(ap, text, tz, now=None):
    if not text:
        return (now or dt.datetime.now(tz)).astimezone(tz).date()
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        ap.error("--date must be YYYY-MM-DD")


def now_arg(ap, text, tz):
    if not text:
        return dt.datetime.now(tz)
    try:
        t = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        ap.error("not an ISO time: %s" % text)
    return (t.replace(tzinfo=tz) if not t.tzinfo else t).astimezone(tz)


def make_parser(mode):
    prog = "routine_ledger.py" + ("" if mode == "report" else " " + mode)
    if mode == "report":
        ap = argparse.ArgumentParser(
            prog=prog, formatter_class=argparse.RawDescriptionHelpFormatter,
            description="Runs on one local day, by routine. Read-only.",
            epilog="Other modes: due, next, output (each has --help). --selftest checks the tool.\n"
                   "'ok' means the turn finished, not that the routine did its job.")
        common(ap)
        ap.add_argument("--date", help="local day, YYYY-MM-DD (default: today)")
        ap.add_argument("--runs", action="store_true", help="list every run")
        ap.add_argument("--all-kinds", action="store_true", help="include chat and other turns")
        ap.add_argument("--stall-s", type=float, default=60.0, help="startup stall threshold, seconds")
        ap.add_argument("--workspaces", help="folder holding one workspace per id; adds an output check per run")
        ap.add_argument("--reply-only", action="append", default=[], metavar="ROUTINE",
                        help="routine that writes no file by design (repeatable)")
        ap.add_argument("--ignore", action="append", default=[], metavar="NAME",
                        help="extra file or folder name that is not output (repeatable; inbox/, items/ and MEMORY.md never count)")
        ap.add_argument("--selftest", action="store_true", help="check the tool on made-up data")
    elif mode == "due":
        ap = argparse.ArgumentParser(prog=prog, description="What is due on one day. With a ledger, also what ran.")
        common(ap)
        ap.add_argument("--date", help="local day, YYYY-MM-DD (default: today)")
        ap.add_argument("--now", help="ISO time to judge 'not yet due' against (default: now)")
        ap.add_argument("--grace-min", type=float, default=15.0,
                        help="minutes after the scheduled time before a missing row counts (a row is written when a run ends)")
    elif mode == "next":
        ap = argparse.ArgumentParser(prog=prog, description="Next scheduled time of each routine after now.")
        common(ap)
        ap.add_argument("--now", help="ISO time to count from (default: now)")
    else:
        ap = argparse.ArgumentParser(prog=prog, description="Did a workspace get a file during a run window? "
                                     "Prints file-in-window, file-outside-window, none or no-workspace.")
        ap.add_argument("--workspace", required=True, help="the routine's workspace folder")
        ap.add_argument("--start", required=True, help="run start, ISO time")
        ap.add_argument("--end", required=True, help="run end, ISO time")
        ap.add_argument("--tz", help="IANA zone (else ROUTINE_TZ, else UTC)")
        ap.add_argument("--slack-s", type=float, default=2.0, help="seconds of tolerance at both ends")
        ap.add_argument("--count-notes", action="store_true", help="count MEMORY.md, inbox/ and items/ as output")
        ap.add_argument("--ignore", action="append", default=[], metavar="NAME",
                        help="extra file or folder name that is not output (repeatable)")
        ap.add_argument("--json", action="store_true")
    return ap


def mode_output(ap, a):
    name, tz = resolve_tz(ap, a.tz, {})
    start, end = now_arg(ap, a.start, tz), now_arg(ap, a.end, tz)
    if end < start:
        ap.error("--end is before --start")
    res = check_output(a.workspace, start, end, a.slack_s, (() if a.count_notes else NOT_OUTPUT) + tuple(a.ignore))
    if a.json:
        print(json.dumps(res, indent=1))
        return 0
    print(res["status"])
    for label, key in (("in window", "files"), ("outside window", "outside"), ("empty or 1 byte, not counted", "too_small")):
        for f in res[key][:10]:
            print("  %s: %s  %d bytes  %s" % (label, f["file"], f["bytes"], f["modified"]))
        if len(res[key]) > 10:
            print("  %s: and %d more (use --json)" % (label, len(res[key]) - 10))
    if res["status"] == "file-in-window":
        print("A file in the window shows something was written then. Open it to check the content.")
    return 0


def schedule_inputs(ap, a, need):
    if need and not a.schedules:
        ap.error("--schedules is required")
    if a.schedules:
        return load_schedules(a.schedules)
    return [], {}, []


def mode_next(ap, a):
    routines, defaults, problems = schedule_inputs(ap, a, True)
    state = load_state(a.state)
    name, tz = resolve_tz(ap, a.tz, defaults)
    now = now_arg(ap, a.now, tz)
    out = []
    for r in routines:
        if a.routine and a.routine not in r["routine"]:
            continue
        on, source = enabled_of(r, state, defaults)
        when = None
        for i in range(0, 9):
            d = now.date() + dt.timedelta(days=i)
            cand = dt.datetime.combine(d, r["time"], tzinfo=tz)
            if d.weekday() in r["expanded"] and cand > now:
                when = cand
                break
        out.append({"routine": r["routine"], "next_due": when.strftime("%Y-%m-%d %H:%M %Z") if when else None,
                    "_sort": when.timestamp() if when else 0, "enabled": on, "enabled_from": source})
    out.sort(key=lambda x: (not x["enabled"], x["_sort"], x["routine"]))
    for x in out:
        del x["_sort"]
    if a.json:
        print(json.dumps({"meta": {"now": now.isoformat(), "tz": name, "problems": problems}, "next": out}, indent=1))
        return 0
    print("Next due after %s (%s)" % (now.strftime("%Y-%m-%d %H:%M"), name))
    for x in out:
        print("  %-22s %s%s" % (x["next_due"], x["routine"], "" if x["enabled"] else "  [OFF, %s]" % x["enabled_from"]))
    for p in problems:
        print("PROBLEM: %s" % p)
    return 0


def mode_due(ap, a):
    routines, defaults, problems = schedule_inputs(ap, a, True)
    state = load_state(a.state)
    name, tz = resolve_tz(ap, a.tz, defaults)
    now = now_arg(ap, a.now, tz)
    day = day_arg(ap, a.date, tz, now)
    runs, have_ledger = [], bool(a.file)
    if have_ledger:
        rows = load(a.file)[0]
        runs = [x for x in build_runs(rows, tz, routines, state)[0] if x["date"] == day.isoformat()]
    items, scheduled = [], 0
    for r in sorted(routines, key=lambda r: (r["time"], r["routine"])):
        if a.routine and a.routine not in r["routine"]:
            continue
        scheduled += 1
        if day.weekday() not in r["expanded"]:
            continue
        on, source = enabled_of(r, state, defaults)
        at = dt.datetime.combine(day, r["time"], tzinfo=tz)
        mine = [x for x in runs if x["routine"] == r["routine"]]
        if mine:
            status = "ran ok" if mine[-1]["ok"] else "ran FAILED"
        elif not on:
            status = "switched off"
        elif now < at + dt.timedelta(minutes=a.grace_min):
            status = "not yet due"
        elif not have_ledger:
            status = "due (no ledger given)"
        else:
            status = "DUE, NO RUN"
        items.append({"routine": r["routine"], "time": r["time"].strftime("%H:%M"), "enabled": on,
                      "enabled_from": source, "status": status, "runs": len(mine),
                      "reply_check": mine[-1]["reply_check"] if mine else None})
    counts = {"scheduled": scheduled, "due": sum(1 for x in items if x["enabled"] or x["runs"]),
              "ran": sum(1 for x in items if x["runs"]),
              "ok": sum(1 for x in items if x["status"] == "ran ok"),
              "failed": sum(1 for x in items if x["status"] == "ran FAILED"),
              "not_yet_due": sum(1 for x in items if x["status"] == "not yet due"),
              "due_no_run": sum(1 for x in items if x["status"] == "DUE, NO RUN")}
    unmatched = [x["routine"] for x in runs if x["attribution"] == "none"]
    if a.json:
        print(json.dumps({"meta": {"date": day.isoformat(), "tz": name, "counts": counts, "problems": problems,
                                   "unattributed_runs": unmatched}, "due": items}, indent=1))
        return 0
    print("Due on %s, %s (%s)" % (day.isoformat(), DAYS[day.weekday()], name))
    print("  ".join("%s=%d" % kv for kv in counts.items()))
    for x in items:
        extra = "  <- reply says missing access" if x["reply_check"] == "SAYS MISSING ACCESS" else ""
        print("  %s  %-40s %s%s" % (x["time"], x["routine"], x["status"], extra))
    if unmatched:
        print("%d run(s) that day could not be matched to a routine: %s" % (len(unmatched), ", ".join(unmatched)))
    for p in problems:
        print("PROBLEM: %s" % p)
    return 0


def mode_report(ap, a):
    routines, defaults, problems = schedule_inputs(ap, a, False)
    state = load_state(a.state)
    name, tz = resolve_tz(ap, a.tz, defaults)
    day = day_arg(ap, a.date, tz)
    rows, torn, odd = load(a.file)
    st = os.stat(a.file)
    every, excluded = build_runs(rows, tz, routines, state, a.stall_s, a.all_kinds)
    excluded.update({"torn_lines": torn, "not_an_object": odd})
    unnamed_all = sum(1 for x in every if x["attribution"] == "none")
    runs = [x for x in every if x["date"] == day.isoformat()]
    excluded["other_day"] = len(every) - len(runs)
    if a.routine:
        kept = [x for x in runs if a.routine in x["routine"]]
        excluded["routine_filter"] = len(runs) - len(kept)
        runs = kept
    if a.workspaces:
        if not os.path.isdir(a.workspaces):
            raise InputError("not a folder: %s" % a.workspaces)
        add_outputs(runs, a.workspaces, a.reply_only, NOT_OUTPUT + tuple(a.ignore))

    by = {}
    for x in runs:
        g = by.setdefault(x["routine"], {"routine": x["routine"], "runs": 0, "ok": 0, "failed": 0,
                                         "stalls": 0, "dur": [], "wall": [], "last": "", "failed_turns": []})
        g["runs"] += 1
        g["ok" if x["ok"] else "failed"] += 1
        if not x["ok"]:
            g["failed_turns"].append(x["turn"])
        g["stalls"] += 1 if x["stalled"] else 0
        if x["duration_s"] is not None:
            g["dur"].append(x["duration_s"])
        if x["wall_s"] is not None:
            g["wall"].append(x["wall_s"])
        g["last"] = "%s %s" % (x["ended_local"], "ok" if x["ok"] else "FAILED")
    summary = []
    for g in sorted(by.values(), key=lambda g: g["routine"]):
        summary.append({
            "routine": g["routine"], "runs": g["runs"], "ok": g["ok"], "failed": g["failed"],
            "failed_turns": g["failed_turns"], "stalls": g["stalls"],
            "avg_duration_s": round(sum(g["dur"]) / len(g["dur"]), 1) if g["dur"] else None,
            "max_duration_s": max(g["dur"]) if g["dur"] else None,
            "max_wall_s": max(g["wall"]) if g["wall"] else None,
            "last": g["last"],
        })

    newest = max((parse_ts(r.get("ts")) for r in rows if parse_ts(r.get("ts"))), default=None)
    reasons = {}
    for x in runs:
        if x["attribution"] == "none":
            reasons[x["unattributed_reason"]] = reasons.get(x["unattributed_reason"], 0) + 1
    future = day > dt.datetime.now(tz).date()
    meta = {
        "ledger": a.file, "ledger_lines": len(rows), "torn_lines": torn,
        "ledger_modified_local": dt.datetime.fromtimestamp(st.st_mtime, tz).strftime("%Y-%m-%d %H:%M:%S %Z"),
        "newest_row_local": newest.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S %Z") if newest else None,
        "date": day.isoformat(), "tz": name, "future_day": future,
        "runs": len(runs), "ok": sum(1 for x in runs if x["ok"]),
        "failed": sum(1 for x in runs if not x["ok"]),
        "stalls": sum(1 for x in runs if x["stalled"]),
        "routines": len(summary),
        "unattributed": sum(reasons.values()), "unattributed_reasons": reasons,
        "unattributed_all_days": unnamed_all,
        "inferred": sum(1 for x in runs if x["attribution"] == "inferred from schedule"),
        "excluded_rows": excluded,
        "says_missing_access": sum(1 for x in runs if x["reply_check"] == "SAYS MISSING ACCESS"),
        "reply_cannot_tell": sum(1 for x in runs if x["reply_check"].startswith("cannot tell")),
        "problems": problems,
    }

    if a.json:
        out = {"meta": meta, "by_routine": summary}
        if a.runs:
            out["runs"] = [public(x) for x in runs]
        print(json.dumps(out, indent=1))
        return 0

    print("Routine ledger for %s (%s)" % (meta["date"], name))
    print("source: %s  (%d rows, %d torn; file modified %s; newest row %s)" % (
        a.file, meta["ledger_lines"], torn, meta["ledger_modified_local"], meta["newest_row_local"]))
    print("%d runs across %d routines: %d ok, %d FAILED, %d with a startup stall over %.0f s" % (
        meta["runs"], meta["routines"], meta["ok"], meta["failed"], meta["stalls"], a.stall_s))
    print("rows not shown: %s" % (", ".join("%s %d" % kv for kv in excluded.items() if kv[1]) or "none"))
    print("routine rows without a routine name, all days: %d" % unnamed_all)
    for why, n in reasons.items():
        print("  unattributed on this day: %d (%s)" % (n, why))
    if meta["inferred"]:
        print("  named by schedule time, not by the ledger: %d" % meta["inferred"])
    if not runs:
        if future:
            print("This day has not happened yet: nothing is due to have run. Use the due mode to see what is scheduled.")
        else:
            print("No rows for that day. Check --date and --tz before concluding nothing ran:")
            print("the ledger stores UTC, so a late local run can carry the next day's UTC date.")
            print("Then use the due mode: a time that has not arrived yet is not a missed run.")
        return 0
    print()
    w = max(len(s["routine"]) for s in summary)
    print("%-*s  runs  ok  fail  stall  avg_s  max_s  max_wall_s  last" % (w, "routine"))
    for s in summary:
        print("%-*s  %4d  %2d  %4d  %5d  %5s  %5s  %10s  %s" % (
            w, s["routine"], s["runs"], s["ok"], s["failed"], s["stalls"],
            "-" if s["avg_duration_s"] is None else "%.0f" % s["avg_duration_s"],
            "-" if s["max_duration_s"] is None else "%.0f" % s["max_duration_s"],
            "-" if s["max_wall_s"] is None else "%.0f" % s["max_wall_s"], s["last"]))
    bad = [x for x in runs if not x["ok"]]
    if bad:
        print("\nFailed runs:")
        for x in bad:
            print("  %s  %s  %s  ran %s s  session %s" % (
                x["ended_local"], x["turn"], x["routine"],
                "-" if x["duration_s"] is None else "%.0f" % x["duration_s"], x["session_id"]))
    missing = [x for x in runs if x["reply_check"] == "SAYS MISSING ACCESS"]
    if missing:
        print("\nLedger says ok, but the reply says a tool or access was missing (read the reply):")
        for x in missing:
            print("  %s  %s  %s  matched: %s" % (x["ended_local"], x["turn"], x["routine"], x["reply_phrase"]))
    if meta["reply_cannot_tell"]:
        print("\nReply not checked for %d ok run(s): ledger rows carry no reply text. Give --state with the runtime's"
              " saved replies, or read each transcript." % meta["reply_cannot_tell"])
    if a.workspaces:
        print("\nOutput check (files written between run start and end):")
        for x in runs:
            print("  %s  %-*s  %-19s %s" % (x["ended_local"], w, x["routine"], x["output"], ", ".join(x["output_files"][:3]) +
                                          (" (+%d more)" % (len(x["output_files"]) - 3) if len(x["output_files"]) > 3 else "")))
    if a.runs:
        print("\nAll runs (local start, end, turn, routine, result, run s, wall s, stall s, model):")
        for x in runs:
            print("  %s  %s  %-5s %-*s  %-6s  %6s  %6s  %6s  %s" % (
                x["started_local"], x["ended_local"], x["turn"], w, x["routine"],
                "ok" if x["ok"] else "FAILED",
                "-" if x["duration_s"] is None else "%.0f" % x["duration_s"],
                "-" if x["wall_s"] is None else "%.0f" % x["wall_s"],
                "-" if x["stall_s"] is None else "%.0f" % x["stall_s"], x["model"]))
    for p in problems:
        print("PROBLEM: %s" % p)
    print("\nNote: ok means the turn finished, not that the routine did its job. Check the output.")
    return 0


# ---------- self-test ----------

def selftest():
    """Run every mode on made-up data in a temporary folder."""
    import contextlib
    import io
    failures, count = [], [0]

    def check(label, cond):
        count[0] += 1
        if not cond:
            failures.append(label)

    def run(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(args)
        check("exit 0: " + args[0], code == 0)
        return json.loads(buf.getvalue())

    with tempfile.TemporaryDirectory() as tmp:
        sched, ws = os.path.join(tmp, "sched"), os.path.join(tmp, "ws", "alpha")
        os.makedirs(sched)
        os.makedirs(ws)
        with open(os.path.join(sched, "alpha.json"), "w") as f:
            json.dump({"id": "alpha", "routines": [
                {"name": "am", "schedule": {"days": ["weekdays"], "time": "09:00"}},
                {"name": "pm", "schedule": {"days": ["daily"], "time": "17:00"}},
                {"name": "wk", "schedule": {"days": ["sun"], "time": "12:00"}}]}, f)
        ledger = os.path.join(tmp, "l.jsonl")
        base = {"kind": "routine", "vibe_id": "alpha", "duration_ms": 20000, "wall_ms": 30000, "ok": True}
        with open(ledger, "w") as f:
            f.write(json.dumps(dict(base, ts="2030-01-07T09:00:30Z", turn_id="t1")) + "\n")
            f.write("{torn\n")
        state = os.path.join(tmp, "state.json")
        with open(state, "w") as f:
            json.dump({"routineResults": {"alpha/am": {"turnId": "t1", "summary": "The mail tool is not connected."}}}, f)
        out = os.path.join(ws, "note.txt")
        with open(out, "w") as f:
            f.write("hello\n")
        t = dt.datetime(2030, 1, 7, 9, 0, 15, tzinfo=dt.timezone.utc).timestamp()
        os.utime(out, (t, t))
        args = ["--file", ledger, "--schedules", sched, "--state", state, "--tz", "UTC", "--json"]
        r = run(["report", "--date", "2030-01-07", "--runs", "--workspaces", os.path.join(tmp, "ws")] + args)
        check("one run", r["meta"]["runs"] == 1)
        check("torn counted", r["meta"]["excluded_rows"]["torn_lines"] == 1)
        check("missing access flagged", r["meta"]["says_missing_access"] == 1)
        check("output in window", r["runs"][0]["output"] == "file-in-window")
        d = run(["due", "--date", "2030-01-07", "--now", "2030-01-07T12:00:00"] + args)
        check("due counts", d["meta"]["counts"]["due"] == 2 and d["meta"]["counts"]["ran"] == 1
              and d["meta"]["counts"]["not_yet_due"] == 1)
        n = run(["next", "--now", "2030-01-07T12:00:00"] + args)
        check("next due", n["next"][0]["next_due"].startswith("2030-01-07 17:00"))
        o = run(["output", "--workspace", ws, "--start", "2030-01-07T10:00:00", "--end", "2030-01-07T10:01:00", "--tz", "UTC", "--json"])
        check("output outside window", o["status"] == "file-outside-window")
        o = run(["output", "--workspace", ws, "--start", "2030-02-01T10:00:00", "--end", "2030-02-01T10:01:00", "--tz", "UTC", "--json"])
        check("output none", o["status"] == "none")

    for f in failures:
        print("FAIL %s" % f)
    print("selftest: %d checks, %d failed" % (count[0], len(failures)))
    return 1 if failures else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    mode = "report"
    if argv and argv[0] in ("report", "due", "next", "output"):
        mode = argv.pop(0)
    ap = make_parser(mode)
    a = ap.parse_args(argv)
    if mode == "report" and a.selftest:
        return selftest()
    try:
        return {"report": mode_report, "due": mode_due, "next": mode_next, "output": mode_output}[mode](ap, a)
    except InputError as e:
        print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
