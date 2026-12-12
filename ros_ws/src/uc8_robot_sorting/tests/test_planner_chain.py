import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from planner_chain import AttemptResult, run_chain  # noqa: E402


def attempt(outcome, plan=None):
    return AttemptResult(outcome, plan, 0.03)


class TestRunChain(unittest.TestCase):
    def test_first_success_stops_chain(self):
        calls = []

        def plan_once(pid):
            calls.append(pid)
            return attempt("success", "P1")

        r = run_chain(plan_once, ["RC", "BI"])
        self.assertTrue(r.success)
        self.assertEqual(r.planner_used, "RC")
        self.assertEqual(calls, ["RC"])
        self.assertEqual(r.plan, "P1")

    def test_invalid_motion_plan_falls_back(self):
        outs = {"RC": attempt("invalid_motion_plan", "BAD"),
                "BI": attempt("success", "P2")}
        r = run_chain(lambda pid: outs[pid], ["RC", "BI"])
        self.assertEqual(r.planner_used, "BI")
        self.assertEqual(r.plan, "P2")
        self.assertEqual(len(r.attempts), 2)

    def test_goal_invalid_stops_chain(self):
        calls = []

        def plan_once(pid):
            calls.append(pid)
            return attempt("goal_invalid")

        r = run_chain(plan_once, ["RC", "BI"])
        self.assertFalse(r.success)
        self.assertEqual(r.outcome, "goal_invalid")
        self.assertEqual(calls, ["RC"])

    def test_start_invalid_stops_chain(self):
        calls = []

        def plan_once(pid):
            calls.append(pid)
            return attempt("start_invalid")

        r = run_chain(plan_once, ["RC", "BI"])
        self.assertFalse(r.success)
        self.assertEqual(r.outcome, "start_invalid")
        self.assertEqual(calls, ["RC"])

    def test_exhausted_chain_reports_last_outcome(self):
        r = run_chain(lambda pid: attempt("no_path_timeout"), ["RC", "BI"])
        self.assertFalse(r.success)
        self.assertEqual(r.outcome, "no_path_timeout")
        self.assertIsNone(r.plan)
        self.assertEqual(r.planner_used, "")
        self.assertEqual(len(r.attempts), 2)


if __name__ == "__main__":
    unittest.main()
