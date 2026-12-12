import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from summarize_trials import summarize_trials

def row(ts, obj, grasp="True", place="True", fb="False", out="success"):
    return {"timestamp": ts, "object_type": obj, "grasp_success": grasp,
            "place_success": place, "fallback_used": fb, "plan_outcome": out}

class T(unittest.TestCase):
    def test_counts_per_colour_since_cutoff(self):
        rows = [row("2026-12-11 10:00:00", "Red"),
                row("2026-12-12 10:00:00", "Red", fb="True"),
                row("2026-12-12 10:05:00", "Blue", place="False", fb="True", out="goal_invalid")]
        s = summarize_trials(rows, since="2026-12-12 00:00:00")
        self.assertEqual(s["Red"], {"n": 1, "success": 1, "fallback": 1, "hold": 0})
        self.assertEqual(s["Blue"], {"n": 1, "success": 0, "fallback": 1, "hold": 1})

    def test_short_old_rows_do_not_crash(self):
        s = summarize_trials([{"timestamp": "2026-12-12 10:00:00", "object_type": "Red",
                               "grasp_success": "True", "place_success": "True"}],
                             since="2026-12-12 00:00:00")
        self.assertEqual(s["Red"], {"n": 1, "success": 1, "fallback": 0, "hold": 0})

if __name__ == "__main__":
    unittest.main()
