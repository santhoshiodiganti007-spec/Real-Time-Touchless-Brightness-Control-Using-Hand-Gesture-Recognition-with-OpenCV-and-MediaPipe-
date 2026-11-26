import unittest
from types import SimpleNamespace
from control import Controller, gesture_ratio


class ControlTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(Controller().update(-5), 10)
        self.assertEqual(Controller().update(10), 100)

    def test_smoothing_and_reacquisition(self):
        controller = Controller()
        controller.update(0)
        self.assertTrue(10 < controller.update(2) < 100)
        controller.reset()
        self.assertEqual(controller.update(2), 100)

    def test_throttles_and_ignores_jitter(self):
        controller = Controller()
        self.assertTrue(controller.due(50, 0))
        controller.mark_sent(50, 0)
        self.assertFalse(controller.due(80, 0.1))
        self.assertFalse(controller.due(51, 0.2))
        self.assertTrue(controller.due(52, 0.2))

    def test_distance_invariance(self):
        points = [SimpleNamespace(x=0.0, y=0.0) for _ in range(21)]
        points[9].y = 0.2
        points[8].x = 0.2
        self.assertAlmostEqual(gesture_ratio(points, 640, 480), 4 / 3)
        self.assertAlmostEqual(gesture_ratio(points, 1280, 960), 4 / 3)
        points[9].y = 0
        self.assertIsNone(gesture_ratio(points, 640, 480))


if __name__ == '__main__':
    unittest.main()
