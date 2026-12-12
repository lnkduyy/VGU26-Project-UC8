"""Ordered planner chain: try each planner id until one succeeds.

Pure Python, no ROS imports, so it can be unit tested without ROS.
"""
from dataclasses import dataclass
from typing import Any, Callable, List, Optional, Tuple

# Ids as used by experiments/week08/planner_benchmark.py (set_planner_id).
PLANNER_CHAIN = ["RRTConnect", "BiTRRT"]

# A different planner cannot fix an invalid start or goal.
STOP_OUTCOMES = ("start_invalid", "goal_invalid")


@dataclass
class AttemptResult:
    outcome: str
    plan: Optional[Any]
    seconds: float


@dataclass
class ChainResult:
    success: bool
    plan: Optional[Any]
    planner_used: str
    outcome: str
    attempts: List[Tuple[str, str, float]]


def run_chain(plan_once: Callable[[str], AttemptResult],
              planner_ids: List[str]) -> ChainResult:
    attempts = []
    last_outcome = "other"
    for pid in planner_ids:
        r = plan_once(pid)
        attempts.append((pid, r.outcome, r.seconds))
        if r.outcome == "success":
            return ChainResult(True, r.plan, pid, "success", attempts)
        last_outcome = r.outcome
        if r.outcome in STOP_OUTCOMES:
            break
    return ChainResult(False, None, "", last_outcome, attempts)


# ---- MoveIt adapter (ROS imports kept inside functions) ----

def _validity_checker(group):
    # Same call pattern as experiments/week08/planner_benchmark.py
    import rospy
    from moveit_msgs.srv import GetStateValidity, GetStateValidityRequest
    rospy.wait_for_service("/check_state_validity", 10)
    srv = rospy.ServiceProxy("/check_state_validity", GetStateValidity)
    names = group.get_active_joints()

    def valid(joints):
        req = GetStateValidityRequest()
        req.group_name = group.get_name()
        req.robot_state.joint_state.name = names
        req.robot_state.joint_state.position = list(joints)
        return srv(req).valid
    return valid


def moveit_plan_once(group, planner_id, goal_joints):
    import time
    from moveit_msgs.msg import MoveItErrorCodes as E
    valid = _validity_checker(group)
    # Validity first: MoveIt can silently repair a bad start, and raw error
    # codes mislabel invalid goals (TIMED_OUT from RRTConnect), per Week 8.
    if not valid(group.get_current_joint_values()):
        return AttemptResult("start_invalid", None, 0.0)
    if not valid(goal_joints):
        return AttemptResult("goal_invalid", None, 0.0)
    group.set_planner_id(planner_id)
    group.set_planning_time(5.0)
    group.set_num_planning_attempts(1)
    group.allow_replanning(False)
    group.set_joint_value_target(goal_joints)
    t0 = time.time()
    res = group.plan()
    dt = time.time() - t0
    if isinstance(res, tuple):  # Noetic: (ok, trajectory, time, error_code)
        ok, plan = res[0], res[1]
        code = res[3].val if len(res) > 3 else (E.SUCCESS if ok else E.PLANNING_FAILED)
    else:  # bare plan, as move_to_joints also handles
        plan = res
        ok = len(plan.joint_trajectory.points) > 0
        code = E.SUCCESS if ok else E.PLANNING_FAILED
    if ok and code == E.SUCCESS:
        return AttemptResult("success", plan, dt)
    if code == E.INVALID_MOTION_PLAN:
        return AttemptResult("invalid_motion_plan", None, dt)
    if code in (E.TIMED_OUT, E.PLANNING_FAILED):
        return AttemptResult("no_path_timeout", None, dt)
    return AttemptResult("other", None, dt)


def plan_transit(group, goal_joints):
    return run_chain(lambda pid: moveit_plan_once(group, pid, goal_joints), PLANNER_CHAIN)
