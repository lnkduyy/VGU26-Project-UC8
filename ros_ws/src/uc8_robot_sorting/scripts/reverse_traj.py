"""Return path = the outbound path played backwards. No ROS imports."""
import copy


def starts_at(points, joints, tol=0.01):
    """True if the path begins at these joints (0.01 rad is MoveIt's default start tolerance)."""
    return all(abs(a - b) <= tol for a, b in zip(points[0].positions, joints))


def reverse_to(points, target, max_gap=0.3):
    """Reverse trajectory points and end exactly on the target joints, or None if never near them."""
    end = points[-1].time_from_start
    out = []
    for p in reversed(points):
        q = copy.deepcopy(p)
        q.time_from_start = end - p.time_from_start
        q.velocities = [-v for v in p.velocities]
        out.append(q)
    gap = [max(abs(a - b) for a, b in zip(q.positions, target)) for q in out]
    if min(gap) > max_gap:
        return None
    out = out[:gap.index(min(gap)) + 1]
    out[-1].positions = list(target)  # no extra planning step for the last few millimetres
    # shortcut: stops dead at the cut point, fine with fake execution, re-time before a real arm
    out[-1].velocities = [0.0] * len(out[-1].velocities)
    out[-1].accelerations = [0.0] * len(out[-1].accelerations)
    return out
