# SPDX-License-Identifier: GPL-2.0-or-later
"""System-wide shortcuts, which Linux provides through Keybinder.

The Carbon hot key API is the only one that works without asking the user for the Accessibility
or Input Monitoring permissions. This module exposes the subset of Keybinder used by Guake.
"""

import ctypes
import logging
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import GLib
from gi.repository import Gdk
from gi.repository import Gtk

log = logging.getLogger(__name__)


def _four_char_code(text):
    return int.from_bytes(text.encode("ascii"), "big")


NO_ERR = 0
EVENT_NOT_HANDLED = -9874
EVENT_CLASS_KEYBOARD = _four_char_code("keyb")
EVENT_HOT_KEY_PRESSED = 5
EVENT_PARAM_DIRECT_OBJECT = _four_char_code("----")
TYPE_EVENT_HOT_KEY_ID = _four_char_code("hkid")
SIGNATURE = _four_char_code("GUAK")

MODIFIERS = (
    (Gdk.ModifierType.META_MASK, 1 << 8),  # Command
    (Gdk.ModifierType.SUPER_MASK, 1 << 8),
    (Gdk.ModifierType.SHIFT_MASK, 1 << 9),
    (Gdk.ModifierType.MOD1_MASK, 1 << 11),  # Option
    (Gdk.ModifierType.CONTROL_MASK, 1 << 12),
)


class EventTypeSpec(ctypes.Structure):
    _fields_ = [("event_class", ctypes.c_uint32), ("event_kind", ctypes.c_uint32)]


class EventHotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


EventHandler = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)

_carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
_carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
_carbon.InstallEventHandler.argtypes = [
    ctypes.c_void_p,
    EventHandler,
    ctypes.c_ulong,
    ctypes.POINTER(EventTypeSpec),
    ctypes.c_void_p,
    ctypes.c_void_p,
]
_carbon.RegisterEventHotKey.argtypes = [
    ctypes.c_uint32,
    ctypes.c_uint32,
    EventHotKeyID,
    ctypes.c_void_p,
    ctypes.c_uint32,
    ctypes.POINTER(ctypes.c_void_p),
]
_carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]
_carbon.GetEventParameter.argtypes = [
    ctypes.c_void_p,
    ctypes.c_uint32,
    ctypes.c_uint32,
    ctypes.c_void_p,
    ctypes.c_ulong,
    ctypes.c_void_p,
    ctypes.c_void_p,
]


def current_time_ms():
    """Milliseconds since boot, the clock used by the GDK events on macOS."""
    return int(time.monotonic() * 1000) & 0xFFFFFFFF


def parse_accelerator(accelerator):
    """Convert a GTK accelerator to a (key code, Carbon modifiers) pair, or None if invalid."""
    keyval, mask = Gtk.accelerator_parse(accelerator)
    if not keyval:
        return None
    keymap = Gdk.Keymap.get_for_display(Gdk.Display.get_default())
    found, entries = keymap.get_entries_for_keyval(keyval)
    if not found or not entries:
        return None
    keycode = min(entries, key=lambda entry: (entry.group, entry.level)).keycode
    modifiers = 0
    for gdk_modifier, carbon_modifier in MODIFIERS:
        if mask & gdk_modifier:
            modifiers |= carbon_modifier
    return keycode, modifiers


class Hotkeys:
    def __init__(self):
        self._bindings = {}  # accelerator -> (id, reference, callback)
        self._last_id = 0
        self._handler = None

    def init(self):
        if self._handler:
            return
        # Keep a reference, otherwise the callback would be garbage collected
        self._handler = EventHandler(self._on_event)
        spec = EventTypeSpec(EVENT_CLASS_KEYBOARD, EVENT_HOT_KEY_PRESSED)
        status = _carbon.InstallEventHandler(
            _carbon.GetApplicationEventTarget(), self._handler, 1, ctypes.byref(spec), None, None
        )
        if status != NO_ERR:
            log.error("Unable to install the hot key handler: error %s", status)

    def set_use_cooked_accelerators(self, use_cooked):
        """Only meaningful for Keybinder."""

    def get_current_event_time(self):
        return current_time_ms()

    def bind(self, accelerator, callback):
        self.unbind(accelerator)
        parsed = parse_accelerator(accelerator)
        if parsed is None:
            return False
        keycode, modifiers = parsed
        self._last_id += 1
        reference = ctypes.c_void_p()
        status = _carbon.RegisterEventHotKey(
            keycode,
            modifiers,
            EventHotKeyID(SIGNATURE, self._last_id),
            _carbon.GetApplicationEventTarget(),
            0,
            ctypes.byref(reference),
        )
        if status != NO_ERR:
            log.error("Unable to register the hot key %s: error %s", accelerator, status)
            return False
        self._bindings[accelerator] = (self._last_id, reference, callback)
        return True

    def unbind(self, accelerator):
        binding = self._bindings.pop(accelerator, None)
        if binding:
            _carbon.UnregisterEventHotKey(binding[1])

    def _on_event(self, _next_handler, event, _user_data):
        hotkey = EventHotKeyID()
        status = _carbon.GetEventParameter(
            event,
            EVENT_PARAM_DIRECT_OBJECT,
            TYPE_EVENT_HOT_KEY_ID,
            None,
            ctypes.sizeof(hotkey),
            None,
            ctypes.byref(hotkey),
        )
        if status == NO_ERR and hotkey.signature == SIGNATURE:
            for accelerator, (hotkey_id, _reference, callback) in self._bindings.items():
                if hotkey_id == hotkey.id:
                    # Leave the Carbon event handler before touching any window
                    GLib.idle_add(self._run, accelerator, callback)
                    return NO_ERR
        return EVENT_NOT_HANDLED

    @staticmethod
    def _run(accelerator, callback):
        callback(accelerator)
        return GLib.SOURCE_REMOVE
