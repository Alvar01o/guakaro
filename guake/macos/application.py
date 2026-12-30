# SPDX-License-Identifier: GPL-2.0-or-later
"""Integration of the main window with the macOS window server, through AppKit."""

import ctypes
import logging
import platform

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib
from gi.repository import Gtk

from guake.macos.libraries import load_library

log = logging.getLogger(__name__)

# NSApplicationActivationPolicyAccessory: no Dock icon and no menu bar
ACTIVATION_POLICY_ACCESSORY = 1
# NSWindowLevel
NORMAL_WINDOW_LEVEL = 0
FLOATING_WINDOW_LEVEL = 3
# NSWindowCollectionBehavior
CAN_JOIN_ALL_SPACES = 1 << 0
FULL_SCREEN_AUXILIARY = 1 << 8

ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
_objc = ctypes.CDLL("/usr/lib/libobjc.dylib")
_objc.objc_getClass.restype = ctypes.c_void_p
_objc.objc_getClass.argtypes = [ctypes.c_char_p]
_objc.sel_registerName.restype = ctypes.c_void_p
_objc.sel_registerName.argtypes = [ctypes.c_char_p]
_objc.object_getClass.restype = ctypes.c_void_p
_objc.object_getClass.argtypes = [ctypes.c_void_p]
_objc.class_getInstanceMethod.restype = ctypes.c_void_p
_objc.class_getInstanceMethod.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_objc.method_getImplementation.restype = ctypes.c_void_p
_objc.method_getImplementation.argtypes = [ctypes.c_void_p]
_objc.method_getTypeEncoding.restype = ctypes.c_char_p
_objc.method_getTypeEncoding.argtypes = [ctypes.c_void_p]
_objc.class_replaceMethod.restype = ctypes.c_void_p
_objc.class_replaceMethod.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_char_p]
_gdk = load_library("libgdk-3.0.dylib")
_gdk.gdk_quartz_window_get_nswindow.restype = ctypes.c_void_p
_gdk.gdk_quartz_window_get_nswindow.argtypes = [ctypes.c_void_p]


class Size(ctypes.Structure):
    """NSSize"""

    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


def send(receiver, selector, *args, restype=None, argtypes=()):
    """Send an Objective-C message."""
    prototype = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes)
    # Intel processors return the big structures in another way
    big = isinstance(restype, type(ctypes.Structure)) and ctypes.sizeof(restype) > 16
    name = "objc_msgSend_stret" if big and platform.machine() == "x86_64" else "objc_msgSend"
    function = prototype((name, _objc))
    return function(receiver, _objc.sel_registerName(selector.encode()), *args)


def get_class(name):
    return _objc.objc_getClass(name.encode())


def get_ns_window(window):
    """The NSWindow of a realized GTK window"""
    # The hash of a PyGObject wrapper is the address of the wrapped object
    return _gdk.gdk_quartz_window_get_nswindow(hash(window.get_window()))


def allow_outside_screen(ns_window):
    """Allow a window without borders to leave the screen. Return a function to undo it.

    macOS keeps the windows below the menu bar by asking them for a corrected frame. Meanwhile
    the answer comes from another method, which returns the same frame when there are no borders.
    """
    window_class = _objc.object_getClass(ns_window)
    selector = _objc.sel_registerName(b"constrainFrameRect:toScreen:")
    method = _objc.class_getInstanceMethod(window_class, selector)
    encoding = _objc.method_getTypeEncoding(method)
    original = _objc.method_getImplementation(method)
    identity = _objc.method_getImplementation(
        _objc.class_getInstanceMethod(
            window_class, _objc.sel_registerName(b"contentRectForFrameRect:")
        )
    )
    _objc.class_replaceMethod(window_class, selector, identity, encoding)
    return lambda: _objc.class_replaceMethod(window_class, selector, original, encoding)


def shared_application():
    return send(_objc.objc_getClass(b"NSApplication"), "sharedApplication", restype=ctypes.c_void_p)


def is_active():
    return send(shared_application(), "isActive", restype=ctypes.c_bool)


def setup_application():
    """Behave as a background utility which only shows up on demand."""
    send(
        shared_application(),
        "setActivationPolicy:",
        ACTIVATION_POLICY_ACCESSORY,
        restype=ctypes.c_bool,
        argtypes=(ctypes.c_long,),
    )


def is_dark_mode():
    defaults = send(
        _objc.objc_getClass(b"NSUserDefaults"), "standardUserDefaults", restype=ctypes.c_void_p
    )
    key = send(
        _objc.objc_getClass(b"NSString"),
        "stringWithUTF8String:",
        b"AppleInterfaceStyle",
        restype=ctypes.c_void_p,
        argtypes=(ctypes.c_char_p,),
    )
    # The key only exists in dark mode
    style = send(
        defaults, "stringForKey:", key, restype=ctypes.c_void_p, argtypes=(ctypes.c_void_p,)
    )
    return bool(style)


def activate():
    """Bring the application to the front so it gets the keyboard focus."""
    application = shared_application()
    send(application, "unhideWithoutActivation")
    send(application, "activateIgnoringOtherApps:", True, argtypes=(ctypes.c_bool,))


def setup_window(window, on_top, level=FLOATING_WINDOW_LEVEL):
    """Show the window on every space, even over full screen applications.

    It must be called every time the window is shown because GDK resets the level.
    """
    ns_window = get_ns_window(window)
    send(
        ns_window,
        "setCollectionBehavior:",
        CAN_JOIN_ALL_SPACES | FULL_SCREEN_AUXILIARY,
        argtypes=(ctypes.c_ulong,),
    )
    level = level if on_top else NORMAL_WINDOW_LEVEL
    send(ns_window, "setLevel:", level, argtypes=(ctypes.c_long,))


def items(array):
    """List the items of a NSArray."""
    return [
        send(array, "objectAtIndex:", index, restype=ctypes.c_void_p, argtypes=(ctypes.c_ulong,))
        for index in range(send(array, "count", restype=ctypes.c_ulong))
    ]


def find_view(views, class_name):
    """Find the first view of a class among the views and everything inside them."""
    view_class = _objc.objc_getClass(class_name)
    pending = [view for view in views if view]
    while pending:
        view = pending.pop(0)
        if send(
            view,
            "isKindOfClass:",
            view_class,
            restype=ctypes.c_bool,
            argtypes=(ctypes.c_void_p,),
        ):
            return view
        pending += items(send(view, "subviews", restype=ctypes.c_void_p))
    return None


def setup_status_item(filename, size):
    """Draw the status icon as a template, which follows the color of the menu bar.

    GTK only knows how to draw it with fixed colors and at the resolution of old displays.
    """
    windows = send(shared_application(), "windows", restype=ctypes.c_void_p)
    views = [send(window, "contentView", restype=ctypes.c_void_p) for window in items(windows)]
    button = find_view(views, b"NSStatusBarButton")
    path = send(
        _objc.objc_getClass(b"NSString"),
        "stringWithUTF8String:",
        filename.encode(),
        restype=ctypes.c_void_p,
        argtypes=(ctypes.c_char_p,),
    )
    image = send(
        send(_objc.objc_getClass(b"NSImage"), "alloc", restype=ctypes.c_void_p),
        "initWithContentsOfFile:",
        path,
        restype=ctypes.c_void_p,
        argtypes=(ctypes.c_void_p,),
    )
    if not button or not image:
        log.warning("The status icon keeps the image set by GTK")
        return False
    send(image, "setSize:", Size(size, size), argtypes=(Size,))
    send(image, "setTemplate:", True, argtypes=(ctypes.c_bool,))
    send(button, "setImage:", image, argtypes=(ctypes.c_void_p,))
    send(image, "release")
    return True


def give_focus_back():
    """Return the focus to the previous application once no window is left.

    It is deferred because Guake hides its window right before showing it again or before opening
    a dialog.
    """

    def hide_application():
        if not any(
            window.get_visible() and window.get_window_type() == Gtk.WindowType.TOPLEVEL
            for window in Gtk.Window.list_toplevels()
        ):
            send(shared_application(), "hide:", None, argtypes=(ctypes.c_void_p,))
        return GLib.SOURCE_REMOVE

    GLib.idle_add(hide_application)
