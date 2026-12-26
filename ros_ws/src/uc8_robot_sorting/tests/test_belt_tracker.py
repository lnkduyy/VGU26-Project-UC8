import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from belt_tracker import BeltTracker  # noqa: E402

DT = 0.13  # about 7.6 Hz, the rate seen in Step 1 check 2


def feed(tr, t0, y0, v, n, dt=DT):
    """Feed n poses of a cube moving toward -y at v m/s. Returns last (t, y)."""
    t, y = t0, y0
    for i in range(n):
        t, y = t0 + i * dt, y0 - v * i * dt
        tr.update(t, y)
    return t, y


class TestBeltTracker(unittest.TestCase):
    def test_single_pose_gives_nothing(self):
        tr = BeltTracker()
        tr.update(0.0, 0.5)
        self.assertIsNone(tr.speed())
        self.assertIsNone(tr.eta())

    def test_two_poses_are_not_enough(self):
        tr = BeltTracker()
        feed(tr, 0.0, 0.5, 0.1, 2)
        self.assertIsNone(tr.speed())

    def test_normal_approach(self):
        tr = BeltTracker()
        t, y = feed(tr, 0.0, 0.5, 0.1, 6)
        self.assertAlmostEqual(tr.speed(), 0.1, places=6)
        self.assertAlmostEqual(tr.eta(), t + y / 0.1, places=6)

    def test_jittered_stamps_stay_within_10_percent(self):
        tr = BeltTracker()
        jit = [0.0, 0.02, -0.02, 0.015, -0.015, 0.01, 0.0, -0.01]
        for i, j in enumerate(jit):
            t = i * DT + j
            tr.update(t, 0.6 - 0.1 * t)
        self.assertLess(abs(tr.speed() - 0.1) / 0.1, 0.10)

    def test_silence_resets(self):
        tr = BeltTracker()
        feed(tr, 0.0, 0.5, 0.1, 6)
        tr.update(10.0, 0.4)  # more than 1 s after the last pose
        self.assertIsNone(tr.speed())
        feed(tr, 10.0, 0.4, 0.1, 3)
        self.assertAlmostEqual(tr.speed(), 0.1, places=6)

    def test_speed_change_is_followed(self):
        tr = BeltTracker()
        t, y = feed(tr, 0.0, 0.5, 0.1, 6)
        for i in range(1, 7):  # six poses at 0.2 m/s fill the window
            t, y = t + DT, y - 0.2 * DT
            tr.update(t, y)
            if i == 3:
                self.assertTrue(0.1 < tr.speed() < 0.2)
        self.assertAlmostEqual(tr.speed(), 0.2, places=6)

    def test_takeover_jump_resets(self):
        tr = BeltTracker()
        t, y = feed(tr, 0.0, 0.2, 0.3, 4)  # leading cube leaves the window
        tr.update(t + 0.1, y + 0.55)       # next cube takes over, y jumps up
        self.assertIsNone(tr.speed())
        feed(tr, t + 0.1, y + 0.55, 0.3, 3)
        self.assertAlmostEqual(tr.speed(), 0.3, places=6)

    def test_small_upward_step_does_not_reset(self):
        tr = BeltTracker()
        feed(tr, 0.0, 0.5, 0.1, 5)
        tr.update(5 * DT, 0.5 - 0.1 * 5 * DT + 0.01)  # 1 cm of noise
        self.assertIsNotNone(tr.speed())

    def test_stopped_belt_has_no_eta(self):
        tr = BeltTracker()
        feed(tr, 0.0, 0.5, 0.0, 6)
        self.assertIsNone(tr.eta())

    def test_speed_error_against_truth(self):
        tr = BeltTracker()
        self.assertIsNone(tr.speed_error(0.1))
        feed(tr, 0.0, 0.5, 0.11, 6)
        self.assertAlmostEqual(tr.speed_error(0.1), 0.01, places=6)

    def test_plane_is_configurable(self):
        tr = BeltTracker(plane_y=0.2)
        t, y = feed(tr, 0.0, 0.5, 0.1, 6)
        self.assertAlmostEqual(tr.eta(), t + (y - 0.2) / 0.1, places=6)


if __name__ == "__main__":
    unittest.main()