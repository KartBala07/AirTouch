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
    render(shell.settings_window.contentView(),'Settings')
    editor=gestures_ui.GesturesEditor.alloc().initWithController_(c)
    content=editor.window.contentView()
    container=PreviewBackground.alloc().initWithFrame_(content.bounds())
    editor.window.setContentView_(container)
    container.addSubview_(content)
    render(container,'Gestures')
except Exception:
    traceback.print_exc()
try:
    for m,name in [(shell.item.menu(),'Menu'),(shell.item.menu().itemWithTitle_('What can I say?').submenu(),'Voice')]:
        rows=[i for i in m.itemArray() if not i.isHidden()]
        h=16+sum(10 if i.isSeparatorItem() else 27 for i in rows)
        win=NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0,0,382,h),NSWindowStyleMaskTitled,NSBackingStoreBuffered,False)
        view=PreviewBackground.alloc().initWithFrame_(NSMakeRect(0,0,382,h))
        win.setContentView_(view)
        y=8
        for i in rows:
            if i.isSeparatorItem():
                line=NSBox.alloc().initWithFrame_(NSMakeRect(14,y+4,354,1))
                line.setBoxType_(NSBoxSeparator)
                view.addSubview_(line)
                y+=10
                continue
            view.addSubview_(ui._label(i.title(),29,y+4,313,14,secondary=not i.isEnabled() and name=='Menu'))
            if i.state():view.addSubview_(ui._label('✓',9,y+4,17))
            view.addSubview_(ui._label('›' if i.submenu() else ('⌘'+i.keyEquivalent().upper() if i.keyEquivalent() else ''),343,y+4,38,13,secondary=True))
            y+=27
        render(view,name)
except Exception:
    traceback.print_exc()
for p in out.glob('*.png'):
    data=base64.b64encode(p.read_bytes()).decode()
    for i in range(0,len(data),3500):print('PNGDATA',p.stem,data[i:i+3500])
