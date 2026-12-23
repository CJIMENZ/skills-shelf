"""Compare the tool with a hand-made table on a real ledger. Read only.

Skipped unless these are set: ROUTINE_LEDGER, ROUTINE_SCHEDULES, ROUTINE_REAL_DATE,
ROUTINE_EXPECT ("scheduled,due,ran,ok,failed"). Optional: ROUTINE_STATE, ROUTINE_TZ.
"""
import contextlib
import importlib.util
import io
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("routine_ledger", os.path.join(ROOT, "scripts", "routine_ledger.py"))
rl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rl)
NEED = ("ROUTINE_LEDGER", "ROUTINE_SCHEDULES", "ROUTINE_REAL_DATE", "ROUTINE_EXPECT")


@unittest.skipUnless(all(os.environ.get(n) for n in NEED), "set %s to run" % ", ".join(NEED))
class RealLedger(unittest.TestCase):
    def test_totals(self):
        args = ["due", "--file", os.environ["ROUTINE_LEDGER"], "--schedules", os.environ["ROUTINE_SCHEDULES"],
                "--date", os.environ["ROUTINE_REAL_DATE"], "--json"]
        if os.environ.get("ROUTINE_STATE"):
            args += ["--state", os.environ["ROUTINE_STATE"]]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(rl.main(args), 0)
        counts = json.loads(buf.getvalue())["meta"]["counts"]
        got = [counts[k] for k in ("scheduled", "due", "ran", "ok", "failed")]
        print("\nscheduled,due,ran,ok,failed =", got)
        self.assertEqual(got, [int(x) for x in os.environ["ROUTINE_EXPECT"].split(",")])


if __name__ == "__main__":
    unittest.main()
