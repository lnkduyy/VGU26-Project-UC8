import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from hold import HoldGate  # noqa: E402


class TestHoldGate(unittest.TestCase):
    def test_enter_sets_reason(self):
        g = HoldGate()
        g.enter("goal_invalid", ["RC", "BI"])
        self.assertTrue(g.holding)
        self.assertIn("goal_invalid", g.reason)

    def test_second_enter_keeps_first_reason(self):
        g = HoldGate()
        g.enter("goal_invalid", ["RC"])
        g.enter("other", ["RC"])
        self.assertIn("goal_invalid", g.reason)

    def test_reset_clears(self):
        g = HoldGate()
        g.enter("no_path_timeout", ["RC", "BI"])
        self.assertTrue(g.reset())
        self.assertFalse(g.holding)
        self.assertEqual(g.reason, "")

    def test_reset_when_not_holding_returns_false(self):
        self.assertFalse(HoldGate().reset())


if __name__ == "__main__":
    unittest.main()
