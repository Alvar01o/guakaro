# SPDX-License-Identifier: GPL-2.0-or-later
"""Integration of the main window with the macOS window server, through AppKit."""

import ctypes
import logging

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
_gdk = load_library("libgdk-3.0.dylib")
_gdk.gdk_quartz_window_get_nswindow.restype = ctypes.c_void_p
_gdk.gdk_quartz_window_get_nswindow.argtypes = [ctypes.c_void_p]


def send(receiver, selector, *args, restype=None, argtypes=()):
    """Send an Objective-C message."""
    prototype = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes)
    function = prototype(("objc_msgSend", _objc))
    return function(receiver, _objc.sel_registerName(selector.encode()), *args)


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


def setup_window(window, on_top):
    """Show the window on every space, even over full screen applications.

    It must be called every time the window is shown because GDK resets the level.
    """
    # The hash of a PyGObject wrapper is the address of the wrapped object
    ns_window = _gdk.gdk_quartz_window_get_nswindow(hash(window.get_window()))
    send(
        ns_window,
        "setCollectionBehavior:",
        CAN_JOIN_ALL_SPACES | FULL_SCREEN_AUXILIARY,
        argtypes=(ctypes.c_ulong,),
    )
    level = FLOATING_WINDOW_LEVEL if on_top else NORMAL_WINDOW_LEVEL
    send(ns_window, "setLevel:", level, argtypes=(ctypes.c_long,))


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
