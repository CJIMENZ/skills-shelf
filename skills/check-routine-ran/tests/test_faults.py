"""One test per fault found in the skill's first real use. Made-up data only.

Run:  python3 -B -m unittest discover -s tests -v
"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("routine_ledger", os.path.join(ROOT, "scripts", "routine_ledger.py"))
rl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rl)
with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as _f:
    SKILL = _f.read()

# 2030-01-07 is a Monday.
MON = "2030-01-07"


def row(ts, turn, routine=None, vibe="alpha", **extra):
    r = {"ts": ts, "turn_id": turn, "vibe_id": vibe, "kind": "routine", "ok": True,
         "duration_ms": 20000, "wall_ms": 30000, "model_requested": "small", "model_actual": "small-1"}
    if routine:
        r["routine"] = routine
    r.update(extra)
    return r


def stamp(text):
    return dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc).timestamp()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.sched = os.path.join(self.dir, "sched")
        os.makedirs(self.sched)
        self.put("sched/_defaults.json", {"timezone": "UTC", "routinesEnabled": True})
        self.put("sched/alpha.json", {"id": "alpha", "routines": [
            {"name": "am", "schedule": {"days": ["weekdays"], "time": "09:00"}},
            {"name": "pm", "schedule": {"days": ["daily"], "time": "17:00"}},
            {"name": "wk", "schedule": {"days": ["mon", "fri"], "time": "12:00"}}]})

    def put(self, rel, content, mtime=None):
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content if isinstance(content, str) else json.dumps(content))
        if mtime:
            os.utime(path, (stamp(mtime), stamp(mtime)))
        return path

    def ledger(self, *rows):
        return self.put("ledger.jsonl", "".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in rows))

    def call(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = rl.main(list(args))
        self.assertEqual(code, 0)
        return buf.getvalue()

    def js(self, *args):
        return json.loads(self.call(*(args + ("--json",))))


class Faults(Base):
    def test_fault01_no_row_dropped_without_a_count(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1"),                       # nameable by time
                          row(MON + "T03:00:30Z", "t2"),                       # fits no schedule
                          row("garbage", "t3"), "{torn", "[1]",
                          row(MON + "T09:05:00Z", "t4", kind="talk"))
        r = self.js("--file", led, "--schedules", self.sched, "--date", MON, "--runs")
        self.assertEqual([x["routine"] for x in r["runs"]], ["alpha/(routine)", "alpha/am"])
        self.assertEqual(r["meta"]["unattributed"], 1)
        self.assertIn("0 schedules", next(iter(r["meta"]["unattributed_reasons"])))
        ex = r["meta"]["excluded_rows"]
        self.assertEqual((ex["torn_lines"], ex["not_an_object"], ex["no_usable_ts"], ex["not_a_routine_turn"]), (1, 1, 1, 1))
        self.assertEqual(r["meta"]["inferred"], 1)
        bare = self.js("--file", led, "--date", MON)
        self.assertEqual((bare["meta"]["runs"], bare["meta"]["unattributed"]), (2, 2))

    def test_fault02_skill_lists_the_real_fields(self):
        for field in ("ts", "kind", "vibe_id", "turn_id", "routine", "ok", "duration_ms", "wall_ms",
                      "model_requested", "model_actual", "session_id"):
            self.assertIn("`%s`" % field, SKILL)

    def test_fault03_due_on_a_day_and_next_due(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1", "alpha/am"))
        d = self.js("due", "--file", led, "--schedules", self.sched, "--date", MON, "--now", MON + "T13:00:00")
        self.assertEqual({x["routine"]: x["status"] for x in d["due"]},
                         {"alpha/am": "ran ok", "alpha/wk": "DUE, NO RUN", "alpha/pm": "not yet due"})
        n = self.js("next", "--schedules", self.sched, "--now", MON + "T18:00:00")
        self.assertEqual([x["next_due"][:16] for x in n["next"]],
                         ["2030-01-08 09:00", "2030-01-08 17:00", "2030-01-11 12:00"])

    def test_fault04_schedule_format_and_day_words(self):
        self.assertEqual(rl.expand_days(["weekdays"]), {0, 1, 2, 3, 4})
        self.assertEqual(rl.expand_days(["daily"]), set(range(7)))
        self.assertEqual(rl.expand_days(["mon", "fri"]), {0, 4})
        for word in ("--schedules", "`daily`", "`weekdays`", '"days"', '"time"'):
            self.assertIn(word, SKILL)
        self.put("sched/beta.json", {"id": "beta", "routines": [{"name": "x", "schedule": {"type": "interval"}}]})
        self.assertIn("beta/x", rl.load_schedules(self.sched)[2][0])

    def test_fault05_workspace_mapping_and_reply_only(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1", "alpha/am"))
        self.put("ws/alpha/outbox/a.md", "report", MON + "T09:00:20")
        args = ("--file", led, "--date", MON, "--tz", "UTC", "--runs", "--workspaces", os.path.join(self.dir, "ws"))
        self.assertEqual(self.js(*args)["runs"][0]["output_files"], [os.path.join("outbox", "a.md")])
        self.assertEqual(self.js(*args, "--reply-only", "alpha/am")["runs"][0]["output"], "reply-only")
        self.assertIn("Reply-only routine", SKILL)
        self.assertIn("one subfolder per id", SKILL)

    def test_fault06_proof_of_output_is_defined_and_applied(self):
        self.assertIn("**Proof of output**", SKILL)
        self.assertNotIn("receipt matcher", SKILL)
        ws = os.path.join(self.dir, "ws")
        for rel, body in (("empty.md", ""), ("one.md", "x"), ("MEMORY.md", "note"), ("inbox/in.md", "input")):
            self.put("ws/" + rel, body, MON + "T09:00:20")
        a, b = [dt.datetime.fromisoformat(MON + t).replace(tzinfo=dt.timezone.utc) for t in ("T09:00:00", "T09:00:30")]
        res = rl.check_output(ws, a, b)
        self.assertEqual((res["status"], len(res["too_small"])), ("none", 2))

    def test_fault07_ok_with_missing_access_is_flagged(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1", "alpha/am"), row(MON + "T12:00:30Z", "t2", "alpha/wk"),
                          row(MON + "T17:00:30Z", "t3", "alpha/pm"))
        st = self.put("state.json", {"routineResults": {
            "alpha/am": {"turnId": "t1", "summary": "The finance tools aren't connected, so nothing was written."},
            "alpha/wk": {"turnId": "t9", "summary": "The tool is not connected."}}})
        r = self.js("--file", led, "--state", st, "--date", MON, "--tz", "UTC", "--runs")
        got = [x["reply_check"] for x in r["runs"]]
        self.assertEqual(got[0], "SAYS MISSING ACCESS")
        self.assertTrue(got[1].startswith("cannot tell"))    # saved reply is for another turn
        self.assertTrue(got[2].startswith("cannot tell"))    # no reply at all: not guessed
        self.assertIn("ledger ok can hide a job that was not done", SKILL)
        fine = rl.reply_check({"reply": "Done. I couldn't find new items, segment saved."}, "a/b", True, {})
        self.assertEqual(fine[0], "no missing-access phrase")

    def test_fault08_write_outside_the_run_window(self):
        self.put("ws/scripts/%s-morning.md" % MON, "text", MON + "T16:00:56")
        ws = os.path.join(self.dir, "ws")
        o = self.js("output", "--workspace", ws, "--tz", "UTC", "--start", MON + "T06:45:10", "--end", MON + "T06:45:40")
        self.assertEqual(o["status"], "file-outside-window")
        o = self.js("output", "--workspace", ws, "--tz", "UTC", "--start", MON + "T16:00:11", "--end", MON + "T16:00:59")
        self.assertEqual(o["status"], "file-in-window")
        o = self.js("output", "--workspace", ws, "--tz", "UTC", "--start", "2030-02-01T01:00:00", "--end", "2030-02-01T01:01:00")
        self.assertEqual(o["status"], "none")
        self.assertIn("unproven", SKILL)

    def test_fault09_actual_and_requested_model(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1", "alpha/am"),
                          row(MON + "T17:00:30Z", "t2", "alpha/pm", model_actual="not available"))
        r = self.js("--file", led, "--date", MON, "--tz", "UTC", "--runs")
        self.assertEqual([x["model"] for x in r["runs"]],
                         ["small-1 (asked small)", "small (asked; actual not recorded)"])
        self.assertEqual((r["runs"][0]["model_requested"], r["runs"][0]["model_actual"]), ("small", "small-1"))

    def test_fault10_effective_enabled_state(self):
        st = self.put("state.json", {"routineEnabled": {"alpha/wk": False}})
        d = self.js("due", "--schedules", self.sched, "--state", st, "--file", self.ledger(),
                    "--date", MON, "--now", MON + "T23:00:00")
        got = {x["routine"]: (x["status"], x["enabled_from"]) for x in d["due"]}
        self.assertEqual(got["alpha/wk"], ("switched off", "saved state"))
        self.assertEqual(got["alpha/am"], ("DUE, NO RUN", "folder default"))
        self.assertEqual(d["meta"]["counts"]["due"], 2)
        self.assertIn("`routineEnabled", SKILL)

    def test_fault11_agents_folder_is_explained(self):
        self.assertIn("agents/openai.yaml", SKILL)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "agents", "openai.yaml")))

    def test_fault12_future_day_is_not_yet_due(self):
        led = self.ledger()
        out = self.call("--file", led, "--date", "2999-01-01", "--tz", "UTC")
        self.assertIn("has not happened yet", out)
        d = self.js("due", "--file", led, "--schedules", self.sched, "--date", "2999-01-01", "--now", MON + "T12:00:00")
        self.assertEqual({x["status"] for x in d["due"]}, {"not yet due"})
        self.assertEqual(d["meta"]["counts"]["due_no_run"], 0)


class Kept(Base):
    def test_old_options_and_json_keys_still_work(self):
        led = self.ledger(row(MON + "T09:00:30Z", "t1", "alpha/am"))
        r = self.js("--file", led, "--date", MON, "--tz", "UTC", "--routine", "am", "--runs",
                    "--all-kinds", "--stall-s", "5")
        self.assertEqual(sorted(k for k in r), ["by_routine", "meta", "runs"])
        for key in ("routine", "turn", "ok", "duration_s", "wall_s", "stall_s", "stalled", "model", "session_id"):
            self.assertIn(key, r["runs"][0])
        self.assertTrue(r["runs"][0]["stalled"])

    def test_missing_ledger_exits_2(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rl.main(["--file", os.path.join(self.dir, "nope")]), 2)

    def test_selftest(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rl.selftest(), 0)


if __name__ == "__main__":
    unittest.main()
