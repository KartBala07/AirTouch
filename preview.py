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
    import numpy as np
    import time
    from airtouch.core import tracking_preview
    shell.togglePreview_(None)
    pts=np.array([(0,105),(-35,78),(-62,45),(-83,10),(-94,-20),
                  (-43,-1),(-51,-57),(-54,-89),(-56,-118),
                  (-8,-10),(-9,-72),(-10,-108),(-11,-140),
                  (25,-3),(32,-58),(36,-93),(38,-119),
                  (54,14),(68,-23),(75,-45),(81,-66)])
    hands=[SimpleNamespace(points=pts+ [192,217]), SimpleNamespace(points=pts*[-1,1]+[522,217])]
    frame=np.full((405,720,3),(34,20,10),dtype=np.uint8)
    rgb=tracking_preview(frame,hands,hands[1],[])
    shell.state.monitor.append((time.monotonic(),rgb,2,'Tracking'))
    shell.monitorTick_(None)
    v=shell.monitor_window.contentView()
    container=PreviewBackground.alloc().initWithFrame_(v.bounds())
    shell.monitor_window.setContentView_(container)
    container.addSubview_(v)
    render(container,'Camera')
    shell.togglePreview_(None)
except Exception:
    traceback.print_exc()
for p in out.glob('*.png'):
    data=base64.b64encode(p.read_bytes()).decode()
    for i in range(0,len(data),3500):print('PNGDATA',p.stem,data[i:i+3500])
