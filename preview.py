from pathlib import Path
from types import SimpleNamespace
from AppKit import *
from airtouch import main, ui, gestures_ui
from airtouch.custom import Rule
import base64, traceback
app=NSApplication.sharedApplication()
app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
out=Path('shots')
out.mkdir(exist_ok=True)
c=main.Controller(SimpleNamespace(no_preview=True,dry_run=False,no_motion_gate=True))
c.state.hand=True
c.state.hand_count=4
c.state.pointing=True
c.state.status_txt='Tracking screen'
c.state.accessibility=True
c.state.control='absolute'
c.state.cam_fps=30
c.state.det_fps=28
c.custom_gestures.rules=[Rule('Pose: Focus','key','cmd+shift+4'),Rule('pinch_double','app','Safari')]
shell=ui.AppShell.alloc().initWithController_(c)
class PreviewBackground(ui.BaseView):
    def paint_(self,rect):
        NSColor.windowBackgroundColor().set()
        NSBezierPath.fillRect_(self.bounds())

def render(view,name):
    view.layoutSubtreeIfNeeded()
    view.displayIfNeeded()
    rep=view.bitmapImageRepForCachingDisplayInRect_(view.bounds())
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(),rep)
    data=rep.representationUsingType_properties_(NSBitmapImageFileTypePNG,{})
    data.writeToFile_atomically_(str(out/(name+'.png')),True)
try:
    shell.start()
    shell.show_settings()
    render(shell.panel,'Settings')
    editor=gestures_ui.GesturesEditor.alloc().initWithController_(c)
    render(editor.panel,'Gestures')
    shell.toggleDark_(None)
    render(shell.panel,'Light')
    shell.toggleDark_(None)
except Exception:
    traceback.print_exc()
for p in out.glob('*.png'):
    data=base64.b64encode(p.read_bytes()).decode()
    for i in range(0,len(data),3500):print('PNGDATA',p.stem,data[i:i+3500])
