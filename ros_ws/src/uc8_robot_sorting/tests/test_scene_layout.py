import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from scene_layout import scene_boxes


def top(box):
    return box[1][2] + box[2][2] / 2


class TestSceneLayout(unittest.TestCase):
    def test_heights_match_unity(self):
        boxes = {b[0]: b for b in scene_boxes()}
        self.assertEqual(len(boxes), len(scene_boxes()))  # names are unique
        self.assertAlmostEqual(top(boxes["conveyor_body"]), 0.149)  # Unity 0.15
        self.assertAlmostEqual(top(boxes["rail_front"]), 0.1875)
        self.assertAlmostEqual(top(boxes["bin_red_x_near"]), 0.11)
        self.assertEqual(sum(n.startswith("bin_") for n in boxes), 15)
