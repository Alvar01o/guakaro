# SPDX-License-Identifier: GPL-2.0-or-later
"""Turn off the restoration of windows of macOS.

After a crash, macOS asks every time if the windows have to be opened again, and nothing works until
somebody answers. Guakaro opens its own tabs again, so there is nothing for macOS to restore.
"""

import ctypes

ctypes.CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")
_objc = ctypes.CDLL("/usr/lib/libobjc.dylib")
_objc.objc_getClass.restype = ctypes.c_void_p
_objc.objc_getClass.argtypes = [ctypes.c_char_p]
_objc.sel_registerName.restype = ctypes.c_void_p
_objc.sel_registerName.argtypes = [ctypes.c_char_p]


def _send(receiver, selector, *args, argtypes=()):
    prototype = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, *argtypes)
    function = prototype(("objc_msgSend", _objc))
    return function(receiver, _objc.sel_registerName(selector), *args)


def turn_off():
    """It has to be called before GDK starts. It is only for this process: nothing is saved."""
    pointer = ctypes.c_void_p
    key = _send(
        _objc.objc_getClass(b"NSString"),
        b"stringWithUTF8String:",
        b"ApplePersistenceIgnoreState",
        argtypes=(ctypes.c_char_p,),
    )
    yes = _send(
        _objc.objc_getClass(b"NSNumber"), b"numberWithBool:", True, argtypes=(ctypes.c_bool,)
    )
    values = _send(
        _objc.objc_getClass(b"NSDictionary"),
        b"dictionaryWithObject:forKey:",
        yes,
        key,
        argtypes=(pointer, pointer),
    )
    defaults = _send(_objc.objc_getClass(b"NSUserDefaults"), b"standardUserDefaults")
    _send(defaults, b"registerDefaults:", values, argtypes=(pointer,))
