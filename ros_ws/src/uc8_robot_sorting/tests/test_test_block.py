import os, sys, unittest, unittest.mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from test_block import block_spec, configure_test_block

class T(unittest.TestCase):
    def test_off_returns_none(self): self.assertIsNone(block_spec("off", (0,0,0), (1,1,1)))
    def test_detour_uses_mid_point(self): self.assertEqual(block_spec("detour", (0,0,0), (1,1,1)), ((0,0,0), 0.15))
    def test_blocked_uses_goal_point(self): self.assertEqual(block_spec("blocked", (0,0,0), (1,1,1)), ((1,1,1), 0.15))
    def test_bad_mode_raises(self):
        with self.assertRaises(ValueError): block_spec("wall", (0,0,0), (1,1,1))
    def test_off_mode_clears_stale_block(self):
        scene = unittest.mock.Mock()
        configure_test_block(scene, "off", (0,0,0), (1,1,1))
        scene.remove_world_object.assert_called_once_with("test_block")
        scene.add_box.assert_not_called()

if __name__ == "__main__":
    unittest.main()
