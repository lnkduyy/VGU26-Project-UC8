#!/usr/bin/env python3
"""S1: /check_state_validity latency with 5 swept boxes."""
import random, time
import rospy, moveit_commander
from geometry_msgs.msg import PoseStamped
from moveit_msgs.srv import GetStateValidity, GetStateValidityRequest

rospy.init_node("s1_validity_latency")
group = moveit_commander.MoveGroupCommander("manipulator")
scene = moveit_commander.PlanningSceneInterface(synchronous=True)
rospy.wait_for_service("/check_state_validity")
check = rospy.ServiceProxy("/check_state_validity", GetStateValidity, persistent=True)
names, base = group.get_active_joints(), group.get_current_joint_values()
boxes = ["spike_%d" % i for i in range(5)]
random.seed(1)
try:
    for i, name in enumerate(boxes):
        p = PoseStamped()
        p.header.frame_id = "base_link"
        p.pose.position.x, p.pose.position.y, p.pose.position.z = -0.6, 1.2 - 0.6 * i, 0.21
        p.pose.orientation.w = 1.0
        scene.add_box(name, p, (0.12, 0.5, 0.12))
    times, valid = [], 0
    for _ in range(500):
        req = GetStateValidityRequest()
        req.group_name = "manipulator"
        req.robot_state.is_diff = True
        req.robot_state.joint_state.name = names
        req.robot_state.joint_state.position = [q + random.uniform(-0.3, 0.3) for q in base]
        t = time.monotonic()
        res = check(req)
        times.append((time.monotonic() - t) * 1000)
        valid += res.valid
    times.sort()
    print("n=%d valid=%d median=%.2f ms p95=%.2f ms max=%.2f ms"
          % (len(times), valid, times[250], times[475], times[-1]))
finally:
    for name in boxes:
        scene.remove_world_object(name)
