NAME = "test_block"

def block_spec(mode, mid_xyz, goal_xyz, size=0.15):
    if mode == "off":
        return None
    if mode == "detour":
        return (mid_xyz, size)
    if mode == "blocked":
        return (goal_xyz, size)
    raise ValueError(f"bad test_block_mode: {mode}")

def configure_test_block(scene, mode, mid_xyz, goal_xyz, frame="base_link"):
    scene.remove_world_object(NAME)  # always clear a stale block first
    spec = block_spec(mode, mid_xyz, goal_xyz)
    if spec is None:
        return
    from geometry_msgs.msg import PoseStamped
    (x, y, z), size = spec
    p = PoseStamped()
    p.header.frame_id = frame
    p.pose.position.x, p.pose.position.y, p.pose.position.z = x, y, z
    p.pose.orientation.w = 1.0
    scene.add_box(NAME, p, (size, size, size))
