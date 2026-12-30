# SPDX-License-Identifier: GPL-2.0-or-later
"""Process information, which Linux exposes through /proc."""

import ctypes
import os

from typing import Optional

# From <sys/proc_info.h>
PROC_PIDVNODEPATHINFO = 9
VNODE_INFO_SIZE = 152
MAXPATHLEN = 1024
VNODE_PATH_INFO_SIZE = 2 * (VNODE_INFO_SIZE + MAXPATHLEN)

_libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
_libproc.proc_pidinfo.argtypes = [
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint64,
    ctypes.c_void_p,
    ctypes.c_int,
]
_libproc.proc_name.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]


def get_process_cwd(pid: int) -> Optional[str]:
    """Return the working directory of a process, or None if it can not be read."""
    info = ctypes.create_string_buffer(VNODE_PATH_INFO_SIZE)
    size = _libproc.proc_pidinfo(pid, PROC_PIDVNODEPATHINFO, 0, info, len(info))
    if size != VNODE_PATH_INFO_SIZE:
        return None
    path = info.raw[VNODE_INFO_SIZE:][:MAXPATHLEN].split(b"\0", 1)[0]
    return os.fsdecode(path) or None


def get_process_name(pid: int) -> Optional[str]:
    """Return the name of a process, or None if it can not be read."""
    name = ctypes.create_string_buffer(256)
    if _libproc.proc_name(pid, name, len(name)) <= 0:
        return None
    return os.fsdecode(name.value)
