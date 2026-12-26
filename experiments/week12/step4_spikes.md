# Week 12 Step 4 spikes (2026-12-22)

| Spike | Result |
|---|---|
| Clock offset | about 1797919132.33 s (std about 13 ms), later stepped up about 4.4 s; cause not determined |
| S1 validity latency | n=500, valid=409, 5 swept boxes: median 0.16 ms, p95 0.92 ms, max 10.67 ms |
| S2 cancel to stop (ROS side) | 85-98 ms, 5 trials; resolution 100 ms (joint_states period) |
| S3 grasp radius | 0.09 m |
| S4 gripper | open width 11.2 cm, pad gap 8.4 / 5.3 cm, fingertip 7.2 cm from gripper root |
| S5 contact | no arm/gripper contact callbacks; gripper part colliders are destroyed; arm link colliders not checked |

Not measured: Unity arm lag behind ROS.
