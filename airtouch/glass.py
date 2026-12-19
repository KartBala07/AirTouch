"""Shared, static AppKit materials for AirTouch windows."""
import objc
import AppKit as A

BLUE = A.NSColor.colorWithSRGBRed_green_blue_alpha_(.08, .43, 1., 1.)


def rgba(r, g, b, a=1):
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(r, g, b, a)


def appearance(dark):
    name = A.NSAppearanceNameDarkAqua if dark else A.NSAppearanceNameAqua
    A.NSApplication.sharedApplication().setAppearance_(A.NSAppearance.appearanceNamed_(name))


def install(window, view):
    window.setOpaque_(False)
    window.setBackgroundColor_(A.NSColor.clearColor())
    window.setTitlebarAppearsTransparent_(True)
    try:
        host = objc.lookUpClass("NSGlassEffectView").alloc().initWithFrame_(view.bounds())
        host.setCornerRadius_(18)
        host.setContentView_(view)
    except (AttributeError, objc.nosuchclass_error):
        host = A.NSVisualEffectView.alloc().initWithFrame_(view.bounds())
        host.setMaterial_(A.NSVisualEffectMaterialHUDWindow)
        host.setBlendingMode_(A.NSVisualEffectBlendingModeBehindWindow)
        host.setState_(A.NSVisualEffectStateActive)
        host.addSubview_(view)
    window.setContentView_(host)


def gradient(path, start, end, angle):
    A.NSGradient.alloc().initWithStartingColor_endingColor_(start, end).drawInBezierPath_angle_(path, angle)


def paint(view, cards):
    dark = view.effectiveAppearance().bestMatchFromAppearancesWithNames_(
        [A.NSAppearanceNameAqua, A.NSAppearanceNameDarkAqua]) == A.NSAppearanceNameDarkAqua
    w, h = view.bounds().size
    bg = A.NSBezierPath.bezierPathWithRect_(view.bounds())
    if dark:
        gradient(bg, rgba(.008,.014,.033,.95), rgba(.025,.067,.14,.84), -68)
    else:
        gradient(bg, rgba(.94,.96,1,.95), rgba(.78,.87,1,.88), -68)
    # Blue light reflected across the upper right edge.
    for i in range(3):
        path = A.NSBezierPath.bezierPathWithOvalInRect_(A.NSMakeRect(w-250+i*40,-219+i*24,380,310))
        gradient(path, rgba(.02,.28,1,.04), rgba(.04,.44,1,.34 if dark else .16), -60)
        rgba(.52,.8,1,.23).setStroke()
        path.setLineWidth_(.8)
        path.stroke()
    for y, height in cards:
        path = A.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            A.NSMakeRect(14,y,w-28,height), 19,19)
        if dark:
            gradient(path, rgba(.28,.37,.53,.35),rgba(.075,.103,.16,.73),66)
        else:
            gradient(path,rgba(1,1,1,.86),rgba(.96,.98,1,.58),66)
        rgba(.74,.87,1,.29 if dark else .95).setStroke()
        path.setLineWidth_(1)
        path.stroke()


class GestureSurface(A.NSView):
    def drawRect_(self, rect):
        A.NSGraphicsContext.saveGraphicsState()
        try:
            t = A.NSAffineTransform.transform()
            t.translateXBy_yBy_(0,self.bounds().size.height)
            t.scaleXBy_yBy_(1,-1)
            t.concat()
            paint(self, [(66,130),(210,254),(478,128)])
        finally:
            A.NSGraphicsContext.restoreGraphicsState()
