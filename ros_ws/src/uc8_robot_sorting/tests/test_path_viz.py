import os, sys, unittest
from types import SimpleNamespace as P
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from path_viz import interpolate, obstacle_hits, unity_picture


class TestPathViz(unittest.TestCase):
    def test_interpolate_ends_on_both_poses(self):
        self.assertEqual(interpolate([0.0, 2.0], [1.0, 0.0], n=2), [[0.0, 2.0], [0.5, 1.0], [1.0, 0.0]])

    def test_unity_picture(self):
        line = P(ns="direct", points=[1, 2])
        dot = P(ns="hit", points=[], text="", pose=P(position=3))
        label = P(ns="hit", points=[], text="would hit box", pose=P(position=4))
        self.assertEqual(unity_picture([line, dot, label]),
                         {"direct": [1, 2], "planned": [], "hits": [3]})
        self.assertEqual(unity_picture([P(ns="planned", points=[5])]), ({"planned": [5]}))

    def test_each_obstacle_once_at_its_first_touch(self):
        wall = P(contact_body_1="wall", body_type_1=1, contact_body_2="wrist", body_type_2=0)
        box = P(contact_body_1="cube", body_type_1=2, contact_body_2="box", body_type_2=1)
        found = {1: [wall], 2: [wall], 3: [box]}
        check = lambda q: P(valid=q[0] not in found, contacts=found.get(q[0], []))
        hits = obstacle_hits([[0], [1], [2], [3]], check)
        self.assertEqual(hits, [([1], wall), ([3], box)])
        self.assertEqual(obstacle_hits([[0]], check), [])
