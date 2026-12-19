import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from airtouch.custom import CustomGestures
from airtouch.intent import FaceGuard, Intent, Poses, feature
from airtouch.main import Controller


def hand(x):
    return SimpleNamespace(points=np.arange(42).reshape(21, 2) + [x, 150],
                           tip=(x/1000, .5), wrist=(x/1000, .6), pointing=True, scale=.14)


class InputTests(unittest.TestCase):
    def test_face(self):
        self.assertEqual(len(FaceGuard().scan(np.zeros((480,640,3), np.uint8), 1)), 0)
        gate = Intent()
        resting, free = hand(220), hand(650)
        boxes = [(200, 50, 120, 110)]
        self.assertIsNone(gate.select([resting], boxes, 0, .08)[0])
        for i in range(5):
            h, reason = gate.select([resting, free][::(-1)**i], boxes, i*.1, .08)
            self.assertIs(h, free)
            self.assertEqual(bool(reason), i < 3)
        self.assertIsNone(gate.select([resting], [], .5, .08)[0])

    def test_record(self):
        poses = Poses()
        with self.assertRaises(ValueError):
            poses.capture(1)
        for i in range(8):
            poses.samples.append((i*.08, feature(hand(620+i))))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"rules.json"
            CustomGestures(path).add("Pose: hello", "key", "cmd+c", poses.capture(.6))
            rules = CustomGestures(path).load().rules
            self.assertEqual(len(rules), 1)
            for t, fires in [(1, False), (1.4, True), (2, False)]:
                rule, consumed = poses.update(hand(500), rules, t)
                self.assertTrue(consumed)
                self.assertEqual(bool(rule), fires)

    def test_calibration_and_release(self):
        c = Controller(SimpleNamespace(no_preview=True, dry_run=True, no_motion_gate=True))
        self.assertEqual(len(c.grid), 9)
        c.start_calibration()
        c._record_calib_point(120, 180)
        c._record_calib_point(123, 184)
        self.assertEqual(len(c.calib_points), 1)
        c.actions_ = Mock()
        c._right_down = True
        for t in (1,2):
            c._live_step(None, None, [], t)
        c.actions_.right_up.assert_called_once()

class CrowdedFrameTests(unittest.TestCase):
    def test_six_hands(self):
        owner = hand(400)
        gate = Intent()
        for i in range(5):
            selected, reason = gate.select([owner], [], i*.08, .08)
        self.assertFalse(reason)
        others = [hand(x) for x in (70,220,575,745,900)]
        for i in range(6):
            crowd = others.copy()
            crowd.insert(i,owner)
            selected, reason = gate.select(crowd, [], .4+i*.05, .08)
            self.assertIs(selected,owner)
            self.assertFalse(reason)
        self.assertIsNone(gate.select(others, [], .72, .08)[0])
        self.assertIsNone(gate.select([others[0]], [], 1.5, .08)[0])

    def test_crossing_and_preference(self):
        a,b = hand(300),hand(350)
        a.side,b.side = "Right","Left"
        gate = Intent()
        self.assertIsNone(gate.select([a,b], [], 0, .08)[0])
        self.assertIs(gate.select([a,b], [], .1, .08, preferred="Right")[0],a)
        self.assertIsNone(gate.select([b,a], [], .2, .08)[0])
        a.pointing = False
        gate.select([a], [], .3, .08)
        a.pointing = True
        self.assertTrue(gate.select([a], [], .4, .08)[1])
        self.assertFalse(gate.select([a], [], .68, .08)[1])

class PreviewTests(unittest.TestCase):
    def test_preview_is_optional_and_keeps_source(self):
        from airtouch.core import tracking_preview
        from airtouch.main import State
        self.assertIsNone(State().monitor)
        frame = np.zeros((480, 720, 3), np.uint8)
        left, right = hand(100), hand(480)
        rgb = tracking_preview(frame, [left,right], right, [(260,100,100,100)])
        self.assertTrue(np.any(rgb[:, :180]))
        self.assertTrue(np.any(rgb[:, 230:400]))
        self.assertGreater(rgb[167,496,2], rgb[167,496,0])
        self.assertFalse(frame.any())
        self.assertFalse(tracking_preview(frame, [], None, []).any())
