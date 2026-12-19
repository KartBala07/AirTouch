"""The custom-gesture editor window.

A list of rules, each a row you can switch off or delete, plus one line of
controls to add a new one. Rebuilt from the model on every change, so the file
and the window can never disagree.
"""

from __future__ import annotations

from typing import List

import time
import objc
from AppKit import (
    NSBackingStoreBuffered,
    NSButton,
    NSColor,
    NSFont,
    NSImageView,
    NSTimer,
    NSMakeRect,
    NSObject,
    NSPopUpButton,
    NSSwitchButton,
    NSTextField,
    NSView,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskTitled,
)

from . import custom, glass

WIDTH, HEIGHT = 672, 622
ROW_H = 30


def _label(text: str, x: float, y: float, w: float, size: float = 12.5,
           secondary: bool = False, bold: bool = False) -> NSTextField:
    field = NSTextField.alloc().initWithFrame_(NSMakeRect(x, HEIGHT - y, w, 18))
    field.setStringValue_(text)
    field.setBezeled_(False)
    field.setDrawsBackground_(False)
    field.setEditable_(False)
    field.setSelectable_(False)
    font = NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size)
    field.setFont_(font)
    if secondary:
        field.setTextColor_(NSColor.secondaryLabelColor())
    return field


class GesturesEditor(NSObject):
    """One window, rebuilt from `controller.custom_gestures` on every edit."""

    def initWithController_(self, ctl):
        self = objc.super(GesturesEditor, self).init()
        if self is None:
            return None
        self.ctl = ctl
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, WIDTH, HEIGHT),
            NSWindowStyleMaskTitled | NSWindowStyleMaskClosable,
            NSBackingStoreBuffered,
            False,
        )
        self.window.setTitle_("Custom gestures")
        self.panel = glass.GestureSurface.alloc().initWithFrame_(NSMakeRect(0, 0, WIDTH, HEIGHT))
        glass.install(self.window, self.panel)
        self.window.center()
        self.window.setReleasedWhenClosed_(False)
        self.window.setDelegate_(self)
        self.rebuild()
        return self

    # ------------------------------------------------------------------
    @property
    def model(self) -> "custom.CustomGestures":
        return self.ctl.custom_gestures

    def rebuild(self) -> None:
        self.panel.subviews() and [
            v.removeFromSuperview() for v in list(self.panel.subviews())
        ]
        view = self.panel

        title = _label("Custom gestures", 28, 48, 340, size=23, bold=True)
        title.setFrame_(NSMakeRect(28, HEIGHT - 52, 340, 34))
        view.addSubview_(title)
        view.addSubview_(
            _label("Hold a pose, then click Capture. Tracking actions are off.",
                   32, 103, 417, secondary=True)
        )

        # ---- existing rules
        self.preview = NSImageView.alloc().initWithFrame_(NSMakeRect(476, HEIGHT - 177, 162, 92))
        view.addSubview_(self.preview)
        self.recorded = None
        self.name = NSTextField.alloc().initWithFrame_(NSMakeRect(32, HEIGHT - 140, 208, 24))
        self.name.setPlaceholderString_("Name your pose")
        view.addSubview_(self.name)
        capture = NSButton.alloc().initWithFrame_(NSMakeRect(248, HEIGHT - 143, 110, 30))
        capture.setTitle_("Capture")
        capture.setBezelStyle_(1)
        capture.setBezelColor_(glass.BLUE)
        capture.setTarget_(self)
        capture.setAction_("capturePose:")
        view.addSubview_(capture)
        self.feedback = _label("Hold still for one second.", 32, 172, 434, secondary=True)
        view.addSubview_(self.feedback)
        view.addSubview_(_label("Saved gestures", 32, 245, 320, 15, bold=True))
        y = 260
        capacity = max(1, (HEIGHT - 182 - 260) // ROW_H)   # room before the add row
        shown = self.model.rules[:capacity]
        if not self.model.rules:
            view.addSubview_(
                _label("No rules yet - pick a trigger below and press Add.", 32, y + 18, WIDTH - 64,
                       secondary=True)
            )
            y += ROW_H
        for i, rule in enumerate(shown):
            box = NSButton.alloc().initWithFrame_(NSMakeRect(30, HEIGHT - y - 18, 18, 18))
            box.setButtonType_(NSSwitchButton)
            box.setTitle_("")
            box.setState_(1 if rule.enabled else 0)
            box.setTag_(i)
            box.setTarget_(self)
            box.setAction_("toggleRule:")
            view.addSubview_(box)

            title = rule.label if rule.enabled else rule.label + "  (off)"
            view.addSubview_(_label(title, 60, y + 18, WIDTH - 160, size=12.5))

            drop = NSButton.alloc().initWithFrame_(NSMakeRect(WIDTH - 97, HEIGHT - y - 20, 65, 20))
            drop.setTitle_("Remove")
            drop.setBordered_(False)
            drop.setFont_(NSFont.systemFontOfSize_(11.5))
            drop.setTag_(i)
            drop.setTarget_(self)
            drop.setAction_("removeRule:")
            view.addSubview_(drop)
            y += ROW_H
        if len(self.model.rules) > capacity:
            view.addSubview_(
                _label(f"+{len(self.model.rules) - capacity} more - remove some to see them",
                       60, y + 16, WIDTH - 140, size=11.5, secondary=True)
            )

        # ---- add a rule
        y = HEIGHT - 108
        view.addSubview_(_label("New action", 32, y, 170, size=15, secondary=False, bold=True))

        self.trigger_popup = NSPopUpButton.alloc().initWithFrame_pullsDown_(
            NSMakeRect(32, HEIGHT - y - 44, 172, 26), False
        )
        self.trigger_popup.addItemsWithTitles_([label for _, label in custom.TRIGGERS])
        view.addSubview_(self.trigger_popup)

        self.action_popup = NSPopUpButton.alloc().initWithFrame_pullsDown_(
            NSMakeRect(212, HEIGHT - y - 44, 136, 26), False
        )
        self.action_popup.addItemsWithTitles_([label for _, label in custom.ACTIONS])
        self.action_popup.setTarget_(self)
        self.action_popup.setAction_("actionChanged:")
        view.addSubview_(self.action_popup)

        self.value_field = NSTextField.alloc().initWithFrame_(NSMakeRect(356, HEIGHT - y - 42, 210, 24))
        self.value_field.setPlaceholderString_("cmd+shift+4")
        self.value_field.setFont_(NSFont.systemFontOfSize_(12.5))
        view.addSubview_(self.value_field)

        add = NSButton.alloc().initWithFrame_(NSMakeRect(576, HEIGHT - y - 44, 64, 28))
        add.setTitle_("Add")
        add.setBezelStyle_(1)
        add.setBezelColor_(glass.BLUE)
        add.setTarget_(self)
        add.setAction_("addRule:")
        view.addSubview_(add)

        view.addSubview_(
            _label("Close this window to try your gesture. Keyboard shortcuts need Accessibility.",
                   32, HEIGHT - 39, WIDTH - 32, size=11, secondary=True)
        )

    # ------------------------------------------------------------------
    def capturePose_(self, sender):
        try:
            self.recorded = self.ctl.poses.capture(time.monotonic())
        except ValueError as exc:
            self.feedback.setStringValue_(str(exc))
            return
        if self.trigger_popup.numberOfItems() == len(custom.TRIGGERS):
            self.trigger_popup.addItemWithTitle_("Captured pose")
        self.trigger_popup.selectItemAtIndex_(len(custom.TRIGGERS))
        self.feedback.setStringValue_("Captured. Enter a name, choose an action below and click Add.")

    def addRule_(self, sender=None) -> None:
        index = max(0, self.trigger_popup.indexOfSelectedItem())
        pose = None
        if index == len(custom.TRIGGERS):
            name = self.name.stringValue().strip()
            if not name:
                self.feedback.setStringValue_("Give this pose a name.")
                return
            trigger, pose = "Pose: " + name, self.recorded
        else:
            trigger = custom.TRIGGERS[index][0]
        action = custom.ACTIONS[max(0, self.action_popup.indexOfSelectedItem())][0]
        value = self.value_field.stringValue()
        if not value.strip():
            self.feedback.setStringValue_("Enter an action value below.")
            return
        self.model.add(trigger, action, value, pose)
        self.ctl.state.last_event = f"added gesture: {trigger} → {action}"
        self.rebuild()

    def removeRule_(self, sender) -> None:
        self.model.remove(int(sender.tag()))
        self.rebuild()

    def toggleRule_(self, sender) -> None:
        index = int(sender.tag())
        if 0 <= index < len(self.model.rules):
            self.model.rules[index].enabled = bool(sender.state())
            self.model.save()
        self.rebuild()

    def actionChanged_(self, sender=None) -> None:
        action = custom.ACTIONS[max(0, self.action_popup.indexOfSelectedItem())][0]
        self.value_field.setPlaceholderString_(
            {
                "key": "cmd+shift+4",
                "app": "Safari",
                "url": "https://example.com",
                "shell": "say hello",
            }.get(action, "")
        )

    def previewTick_(self, timer):
        from .ui import image_from_rgb
        frame = self.ctl.state.preview_rgb
        self.preview.setImage_(None if frame is None or self.ctl.state.paused else image_from_rgb(frame))

    def windowWillClose_(self, note) -> None:
        self.timer.invalidate()
        self.ctl.poses.samples.clear()
        self.ctl.state.preview_rgb = None
        self.ctl.learning = False
        self.ctl.gestures_editor = None

    def show(self) -> None:
        if not self.ctl.learning:
            self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                .1, self, "previewTick:", None, True)
        self.ctl.learning = True
        self.window.makeKeyAndOrderFront_(None)


def open_editor(ctl) -> None:
    if getattr(ctl, "gestures_editor", None) is None:
        ctl.gestures_editor = GesturesEditor.alloc().initWithController_(ctl)
    ctl.gestures_editor.show()
