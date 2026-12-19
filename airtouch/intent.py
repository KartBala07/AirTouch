"""Local face exclusion, hand ownership and user-trained poses."""
import math
from collections import deque

import cv2
import numpy as np


class FaceGuard:
    def __init__(self):
        self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if self.detector.empty():
            raise RuntimeError("Missing OpenCV face detector")
        self.boxes = []
        self.checked = self.seen = -10

    def scan(self, frame, now):
        if now - self.checked >= .12:
            self.checked = now
            scale = 400 / frame.shape[1]
            small = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            gray = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
            faces = self.detector.detectMultiScale(gray, 1.12, 5, minSize=(42, 42))
            if len(faces):
                self.boxes = np.asarray(faces) / scale
                self.seen = now
        # Keep the last face briefly while the hand covers the chin.
        return self.boxes if now - self.seen < 1.2 else []


def near_face(hand, boxes):
    for x, y, w, h in boxes:
        u, v = ((hand.points - [x, y]) / [w, h]).T
        inside = (u > -.15) & (u < 1.15) & (v > -.1) & (v < 1.35)
        if inside.sum() >= 3 or inside[8]:
            return True
    return False


class Intent:
    def __init__(self):
        self.wrist = None
        self.ready = False
        self.last = self.since = self.pointed = -10

    def select(self, hands, boxes, now, minimum, dwell=.25):
        candidates = [h for h in hands if h.scale >= minimum and
                      .02 <= h.tip[0] <= .98 and .03 <= h.tip[1] <= .99]
        safe = [h for h in candidates if not near_face(h, boxes)]
        if not safe:
            self.__init__()
            return None, "near face" if candidates else ("out of range" if hands else "")
        if self.wrist is not None and now - self.last < .3:
            hand = min(safe, key=lambda h: math.dist(h.wrist, self.wrist))
            if math.dist(hand.wrist, self.wrist) > .16:
                self.__init__()
                return None, "hand changed"
        else:
            hand = max(safe, key=lambda h: (h.pointing, h.scale))
            self.ready = False
            self.since = now
        self.last, self.wrist = now, hand.wrist
        if hand.pointing:
            self.pointed = now
            self.ready |= now - self.since >= dwell
        else:
            self.since = now
            if now - self.pointed > 2:
                self.ready = False
        return hand, "" if self.ready else "point to activate"


def feature(hand):
    p = hand.points - hand.points[0]
    return (p / max(1., np.linalg.norm(p[9]))).reshape(-1)


class Poses:
    def __init__(self):
        self.samples = deque(maxlen=32)
        self.reset()

    def reset(self):
        self.match = None
        self.since = 0
        self.fired = False

    def capture(self, now):
        recent = [p for t, p in self.samples.copy() if 0 <= now - t < .75]
        if len(recent) < 5:
            raise ValueError("Hold one visible pose away from your face for 0.7 seconds.")
        center = np.median(recent, axis=0)
        if np.max(np.sqrt(np.mean((recent - center)**2, axis=1))) > .13:
            raise ValueError("Hand moved. Hold still and try again.")
        return center.tolist()

    def update(self, hand, rules, now):
        p = feature(hand)
        scores = sorted((float(np.sqrt(np.mean((p - r.pose)**2))), i)
                        for i, r in enumerate(rules) if r.enabled and r.pose)
        if not scores or scores[0][0] > .115:
            self.reset()
            return None, False
        if len(scores) > 1 and scores[1][0] - scores[0][0] < .025:
            self.reset()
            return None, True
        rule = rules[scores[0][1]]
        if self.match is not rule:
            self.match, self.since, self.fired = rule, now, False
        if not self.fired and now - self.since >= .32:
            self.fired = True
            return rule, True
        return None, True
