"""Static boxes for MoveIt, copied from Unity. ROS (x, y, z) = Unity (z, -x, y). No ROS imports.

Change these when the Unity scene changes.
"""


def scene_boxes():
    """List of (name, centre, size) in base_link, metres."""
    boxes = [
        # 1 mm under Unity's surfaces, so resting contact does not count as a collision
        ("table", (0.0, 0.0, -0.051), (2.0, 4.0, 0.10)),
        ("conveyor_body", (-0.60, 0.0, 0.0745), (0.35, 3.70, 0.149)),
        # side rails, filled down to the table to cover the legs and beams
        ("rail_front", (-0.415, 0.0, 0.09375), (0.025, 3.64, 0.1875)),
        ("rail_back", (-0.785, 0.0, 0.09375), (0.025, 3.64, 0.1875)),
        ("sensor_post", (-0.40, 0.0, 0.18), (0.025, 0.025, 0.10)),
        ("sensor_led", (-0.42, 0.0, 0.22), (0.025, 0.03, 0.025)),
        ("gearbox", (-0.36, 1.75, 0.10), (0.10, 0.16, 0.14)),
        ("motor", (-0.28, 1.75, 0.10), (0.14, 0.10, 0.10)),
    ]
    # open bins: a floor and four walls each
    for colour, x, y in (("red", -0.10, 0.55), ("yellow", -0.10, -0.55), ("blue", 0.50, 0.0)):
        boxes.append(("bin_%s_floor" % colour, (x, y, 0.01625), (0.297, 0.297, 0.0125)))
        for side, sign in (("near", -1), ("far", 1)):
            boxes.append(("bin_%s_x_%s" % (colour, side), (x + sign * 0.1485, y, 0.06), (0.02025, 0.297, 0.10)))
            boxes.append(("bin_%s_y_%s" % (colour, side), (x, y + sign * 0.1485, 0.06), (0.297, 0.02025, 0.10)))
    return boxes
