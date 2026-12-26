#!/usr/bin/env python3
"""S2: delay from trajectory cancel to the last change in /joint_states."""
import time
import rospy, moveit_commander
from actionlib_msgs.msg import GoalID
from sensor_msgs.msg import JointState

log = []
rospy.init_node("s2_abort_delay")
group = moveit_commander.MoveGroupCommander("manipulator")
group.set_max_velocity_scaling_factor(1.0)
rospy.Subscriber("/joint_states", JointState,
                 lambda m: log.append((time.monotonic(), m.position)))
cancel = rospy.Publisher("/execute_trajectory/cancel", GoalID, queue_size=1)
rospy.sleep(1.0)
start = group.get_current_joint_values()
target = [start[0] + 1.2] + start[1:]

for trial in range(5):
    group.set_joint_value_target(target)
    ok, traj = group.plan()[:2]
    assert ok, "plan failed"
    duration = traj.joint_trajectory.points[-1].time_from_start.to_sec()
    del log[:]
    group.execute(traj, wait=False)
    rospy.sleep(duration * 0.4)
    t_cancel = time.monotonic()
    cancel.publish(GoalID())
    rospy.sleep(2.0)
    samples = list(log)
    moves = [b[0] for a, b in zip(samples, samples[1:])
             if max(abs(x - y) for x, y in zip(a[1], b[1])) > 1e-4]
    assert moves and abs(group.get_current_joint_values()[0] - target[0]) > 0.05, \
        "arm did not move, or finished before the stop"
    period = (samples[-1][0] - samples[0][0]) / (len(samples) - 1)
    print("trial %d: stop delay %.0f ms (joint_states period %.0f ms, move %.2f s)"
          % (trial, max(0.0, moves[-1] - t_cancel) * 1000, period * 1000, duration))
    assert group.go(start, wait=True), "return to start failed"
