"""RViz picture of a bin transit: red = obstacle-blind motion (never executed), green = what the arm runs."""


def interpolate(start, goal, n=100):
    """Every joint moves straight from start to goal; obstacles are ignored."""
    return [[a + (b - a) * i / n for a, b in zip(start, goal)] for i in range(n + 1)]


WORLD_OBJECT = 1  # moveit_msgs/ContactInformation


def obstacle_hits(states, check):
    """(joints, contact) where each obstacle is first touched, in path order."""
    hits = {}
    for q in states:
        res = check(q)
        if res.valid:
            continue
        for c in res.contacts:
            name = c.contact_body_1 if c.body_type_1 == WORLD_OBJECT else c.contact_body_2
            hits.setdefault(name, (q, c))
    return list(hits.values())


def unity_picture(markers):
    """What Unity draws for a batch of RViz markers: {topic: points}."""
    parts = {m.ns: m.points for m in markers if m.ns in ("direct", "planned")}
    if "direct" not in parts:
        return parts
    hits = [m for m in markers if m.ns == "hit"]
    parts.setdefault("planned", [])  # new transit: drop the old green line
    parts["hits"] = [m.pose.position for m in hits if not m.text]
    return parts


class PathViz:
    def __init__(self, group):
        import rospy
        from moveit_msgs.msg import DisplayRobotState
        from moveit_msgs.srv import GetPositionFK, GetStateValidity
        from visualization_msgs.msg import MarkerArray
        self.group = group
        self.frame = group.get_planning_frame()
        self.markers = rospy.Publisher("/uc8/path_markers", MarkerArray, queue_size=5, latch=True)
        self.ghost = rospy.Publisher("/uc8/collision_state", DisplayRobotState, queue_size=1, latch=True)
        from geometry_msgs.msg import PoseArray
        self.unity = {n: rospy.Publisher("/uc8/path/" + n, PoseArray, queue_size=5, latch=True)
                      for n in ("direct", "planned", "hits")}
        self.fk = rospy.ServiceProxy("/compute_fk", GetPositionFK)
        self.validity = rospy.ServiceProxy("/check_state_validity", GetStateValidity)

    def direct(self, goal_joints):
        """Red line to the bin, plus a ghost arm and label at the first collision."""
        import rospy
        from visualization_msgs.msg import Marker
        try:
            states = interpolate(self.group.get_current_joint_values(), goal_joints)
            clear = self._marker("clear", 0, Marker.CUBE, (0, 0, 0))
            clear.action = Marker.DELETEALL
            out = [clear, self._line("direct", states[::2], (1.0, 0.1, 0.1))]
            hits = obstacle_hits(states, self._check)
            for i, (joints, contact) in enumerate(hits):
                out += self._collision(joints, contact, i)
            if not hits:
                rospy.loginfo("[PathViz] direct path is collision free")
            self._publish(out)
        except Exception as e:  # drawing must never stop a cycle that is holding a cube
            rospy.logwarn(f"[PathViz] direct path not drawn: {e}")

    def planned(self, traj):
        """Green line for the trajectory about to be executed."""
        import rospy
        try:
            points = traj.joint_trajectory.points
            picked = points[::max(1, len(points) // 50)] + [points[-1]]
            self._publish([self._line("planned", [p.positions for p in picked], (0.1, 0.9, 0.2))])
        except Exception as e:
            rospy.logwarn(f"[PathViz] planned path not drawn: {e}")

    def _state(self, joints):
        from moveit_msgs.msg import RobotState
        state = RobotState(is_diff=True)  # keeps the attached cube
        state.joint_state.name = self.group.get_active_joints()
        state.joint_state.position = list(joints)
        return state

    def _check(self, joints):
        return self.validity(robot_state=self._state(joints), group_name=self.group.get_name())

    def _publish(self, markers):
        from visualization_msgs.msg import MarkerArray
        self.markers.publish(MarkerArray(markers=markers))
        from geometry_msgs.msg import Pose, PoseArray, Quaternion
        for name, points in unity_picture(markers).items():
            msg = PoseArray(poses=[Pose(position=p, orientation=Quaternion(w=1.0)) for p in points])
            msg.header.frame_id = self.frame
            self.unity[name].publish(msg)

    def _marker(self, ns, ident, kind, rgb):
        from visualization_msgs.msg import Marker
        m = Marker(ns=ns, id=ident, type=kind, action=Marker.ADD)
        m.header.frame_id = self.frame
        m.pose.orientation.w = 1.0
        m.color.r, m.color.g, m.color.b = rgb
        m.color.a = 1.0
        return m

    def _line(self, ns, states, rgb):
        from std_msgs.msg import Header
        from visualization_msgs.msg import Marker
        m = self._marker(ns, 0, Marker.LINE_STRIP, rgb)
        m.scale.x = 0.012
        for q in states:
            res = self.fk(header=Header(frame_id=self.frame), fk_link_names=["tool0"], robot_state=self._state(q))
            m.points.append(res.pose_stamped[0].pose.position)
        return m

    def _collision(self, joints, c, index):
        import rospy
        from moveit_msgs.msg import ContactInformation, DisplayRobotState, ObjectColor
        from visualization_msgs.msg import Marker
        bodies = [(c.contact_body_1, c.body_type_1), (c.contact_body_2, c.body_type_2)]
        links = [n for n, t in bodies if t == ContactInformation.ROBOT_LINK]
        other = next((n for n, t in bodies if t == ContactInformation.WORLD_OBJECT), bodies[1][0])
        movers = ", ".join(n for n, t in bodies if t != ContactInformation.WORLD_OBJECT)
        carried = any(t == ContactInformation.ROBOT_ATTACHED for _, t in bodies)
        red = []
        for link in links:
            color = ObjectColor(id=link)
            color.color.r, color.color.a = 1.0, 0.8
            red.append(color)
        if index == 0:  # one ghost arm, at the first collision
            self.ghost.publish(DisplayRobotState(state=self._state(joints), highlight_links=red))
        dot = self._marker("hit", 2 * index, Marker.SPHERE, (1.0, 0.1, 0.1))
        dot.scale.x = dot.scale.y = dot.scale.z = 0.06
        dot.pose.position = c.position
        text = self._marker("hit", 2 * index + 1, Marker.TEXT_VIEW_FACING, (1.0, 1.0, 1.0))
        text.scale.z = 0.07
        text.pose.position.x, text.pose.position.y = c.position.x, c.position.y
        text.pose.position.z = c.position.z + 0.15
        text.text = ("carried cube " if carried else "") + f"would hit {other}"
        rospy.loginfo(f"[PathViz] direct path would hit {other} with {movers}")
        return [dot, text]
