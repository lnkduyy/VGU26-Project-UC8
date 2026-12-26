"""Belt speed estimator and arrival predictor (no ROS imports).

Input is stamped target poses, only the belt-axis coordinate y (ROS frame,
the belt travels toward -y). Speed comes from a least-squares line fit of y
against stamp over the last few poses, so only stamp differences are used.
"""
from collections import deque


class BeltTracker:
    def __init__(self, plane_y=0.0, window=6, min_poses=3,
                 jump_m=0.15, silence_s=1.0):
        self.plane_y = plane_y
        self.min_poses = min_poses
        self.jump_m = jump_m
        self.silence_s = silence_s
        self._poses = deque(maxlen=window)

    def update(self, t, y):
        """Add one stamped pose. Resets the fit on a stream gap or a target switch."""
        if self._poses:
            t_last, y_last = self._poses[-1]
            if t - t_last > self.silence_s or y - y_last > self.jump_m:
                self._poses.clear()
        self._poses.append((t, y))

    def speed(self):
        """Belt speed in m/s toward -y, or None with fewer than min_poses poses."""
        n = len(self._poses)
        if n < self.min_poses:
            return None
        tm = sum(t for t, _ in self._poses) / n
        ym = sum(y for _, y in self._poses) / n
        stt = sum((t - tm) ** 2 for t, _ in self._poses)
        if stt == 0.0:
            return None
        sty = sum((t - tm) * (y - ym) for t, y in self._poses)
        return -sty / stt

    def eta(self):
        """Stamp at which the last pose reaches plane_y, or None if not moving."""
        v = self.speed()
        if v is None or v <= 1e-3:
            return None
        t_last, y_last = self._poses[-1]
        return t_last + (y_last - self.plane_y) / v

    def speed_error(self, true_speed):
        """Estimated minus true speed (m/s), or None without an estimate."""
        v = self.speed()
        return None if v is None else v - true_speed