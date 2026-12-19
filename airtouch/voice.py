"""Fixed vocabulary. No dictation, audio storage or shell execution."""
from .actions import CMD_FLAG, CTRL_FLAG, SHIFT_FLAG

COMMANDS = {
    "clip that": "Copy screenshot",
    "save screenshot": "Save screenshot",
    "mission control": "Show windows",
    "next window": "Cycle windows",
    "zoom in": "Zoom in",
    "zoom out": "Zoom out",
    "pause tracking": "Pause camera",
    "resume tracking": "Resume camera",
    "stop listening": "Turn off voice",
}
CHORDS = {
    "save screenshot": (20, CMD_FLAG | SHIFT_FLAG),
    "mission control": (126, CTRL_FLAG),
    "next window": (50, CMD_FLAG),
    "zoom in": (24, CMD_FLAG),
    "zoom out": (27, CMD_FLAG),
}


def dispatch(ctl, phrase):
    st = ctl.state
    if phrase not in COMMANDS:
        return ""
    if phrase == "stop listening":
        return "Voice off"
    if st.mode != "live" or ctl.learning:
        return "Finish setup first"
    if phrase in ("pause tracking", "resume tracking"):
        st.paused = phrase == "pause tracking"
        return "Camera paused" if st.paused else "Camera resumed"
    if st.paused or st.dry_run:
        return "Paused" if st.paused else "Dry run"
    if phrase == "clip that":
        return "Screenshot requested" if ctl.actions_.screenshot_to_clipboard() else "Capture failed"
    return COMMANDS[phrase] if ctl.actions_.key_chord(*CHORDS[phrase]) else "Check Accessibility"


def recognizer(delegate):
    from AppKit import NSSpeechRecognizer
    engine = NSSpeechRecognizer.alloc().init()
    if engine is None:
        raise RuntimeError("Speech commands unavailable")
    engine.setCommands_(list(COMMANDS))
    engine.setListensInForegroundOnly_(False)
    engine.setBlocksOtherRecognizers_(False)
    engine.setDelegate_(delegate)
    return engine
