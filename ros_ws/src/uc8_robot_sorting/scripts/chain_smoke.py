#!/usr/bin/env python3
"""Live smoke check: plan standby -> each bin through the chain. Executes nothing
except the first move to standby. Usage: chain_smoke.py [group_name]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moveit_commander  # noqa: E402
import rospy  # noqa: E402
from planner_chain import plan_transit  # noqa: E402

# shortcut: copied from task_state_machine.py (lines 81, 116-120), update if those change
STANDBY = [0.2945, -1.4760, -2.1278, -1.1022, 1.5708, 0.2945]
BINS = {
    "Red":    [-1.0741, -1.4731, -2.2727, -0.9602, 1.5708, 0.2945],
    "Yellow": [1.7077, -1.4731, -2.2727, -0.9602, 1.5708, 0.2945],
    "Blue":   [-2.7858, -1.3576, -2.3651, -0.9833, 1.5708, 0.2945],
}

moveit_commander.roscpp_initialize(sys.argv[:1])
rospy.init_node("chain_smoke", anonymous=True)
group = moveit_commander.MoveGroupCommander(sys.argv[1] if len(sys.argv) > 1 else "manipulator")
group.set_joint_value_target(STANDBY)
group.go(wait=True)  # fake execution in demo.launch
for name, goal in BINS.items():
    r = plan_transit(group, goal)
    print(f"standby->{name}: {r.outcome} planner_used={r.planner_used or '-'} attempts={r.attempts}")
