import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from airtouch.voice import dispatch, CHORDS


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.ctl = SimpleNamespace(actions_=Mock(), learning=False,
                                   state=SimpleNamespace(mode="live", paused=False, dry_run=False))

    def test_capture(self):
        dispatch(self.ctl, "clip that")
        self.ctl.actions_.screenshot_to_clipboard.assert_called_once_with()
        for text, chord in CHORDS.items():
            dispatch(self.ctl, text)
            self.ctl.actions_.key_chord.assert_called_with(*chord)

    def test_guard(self):
        dispatch(self.ctl, "please clip that")
        dispatch(self.ctl, "pause tracking")
        self.assertTrue(self.ctl.state.paused)
        dispatch(self.ctl, "clip that")
        dispatch(self.ctl, "resume tracking")
        self.assertFalse(self.ctl.state.paused)
        self.ctl.state.dry_run = True
        dispatch(self.ctl, "clip that")
        self.ctl.state.dry_run = False
        self.ctl.learning = True
        dispatch(self.ctl, "save screenshot")
        self.ctl.learning = False
        self.ctl.state.mode = "calibrate"
        dispatch(self.ctl, "zoom in")
        self.assertFalse(self.ctl.actions_.mock_calls)
