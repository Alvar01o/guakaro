# SPDX-License-Identifier: GPL-2.0-or-later
"""Remote control of the running instance, which Linux provides through D-Bus.

This module mimics the subset of dbus-python used by Guake on top of a Unix socket only accessible
by the current user. Each connection carries one JSON request line and one JSON response line.
"""

import fcntl
import json
import logging
import os
import socket

from types import SimpleNamespace

from gi.repository import GLib

from guake.macos import support_dir

log = logging.getLogger(__name__)

CLIENT_TIMEOUT = 10  # The running instance may still be starting
SERVER_TIMEOUT = 1  # The server blocks the interface while it reads a request
MAX_REQUEST_SIZE = 1024 * 1024


class DBusException(Exception):
    pass


def _socket_path():
    return str(support_dir() / "guakaro.sock")


def _read_line(connection):
    data = b""
    while not data.endswith(b"\n"):
        chunk = connection.recv(65536)
        if not chunk:
            break
        data += chunk
        if len(data) > MAX_REQUEST_SIZE:
            raise ValueError("message too long")
    return json.loads(data)


class RemoteObject:
    """Client side: every method call is forwarded to the running instance."""

    def __getattr__(self, method):
        def call(*args):
            try:
                with socket.socket(socket.AF_UNIX) as connection:
                    connection.settimeout(CLIENT_TIMEOUT)
                    connection.connect(_socket_path())
                    request = json.dumps({"method": method, "args": args})
                    connection.sendall(request.encode() + b"\n")
                    response = _read_line(connection)
            except (OSError, ValueError) as ex:
                raise DBusException(f"Unable to reach the running instance: {ex}") from ex
            if "error" in response:
                raise DBusException(response["error"])
            return response.get("result")

        return call


class SessionBus:
    def get_object(self, _name, _path):
        with socket.socket(socket.AF_UNIX) as connection:
            try:
                connection.settimeout(CLIENT_TIMEOUT)
                connection.connect(_socket_path())
            except OSError as ex:
                raise DBusException("No running instance") from ex
        return RemoteObject()


class BusName:
    """Server side: owns the socket. The lock guarantees there is a single instance."""

    def __init__(self, _name, bus=None):
        path = _socket_path()
        # Not inherited by the shells, so they can not hold the lock after quitting
        self.lock = os.open(f"{path}.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as ex:
            os.close(self.lock)
            raise DBusException("Another instance is already running") from ex
        try:
            os.unlink(path)  # Left behind by an instance which did not finish properly
        except FileNotFoundError:
            pass
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.bind(path)
        os.chmod(path, 0o600)
        self.socket.listen()
        self.watch = None

    def close(self):
        if self.watch:
            GLib.source_remove(self.watch)
        self.socket.close()
        os.close(self.lock)


class Object:
    def __init__(self, bus_name, _path):
        self._bus_name = bus_name
        bus_name.watch = GLib.io_add_watch(
            bus_name.socket.fileno(),
            GLib.PRIORITY_DEFAULT,
            GLib.IOCondition.IN,
            self._on_connection,
        )

    def _on_connection(self, *_args):
        connection, _address = self._bus_name.socket.accept()
        with connection:
            connection.settimeout(SERVER_TIMEOUT)
            try:
                request = _read_line(connection)
            except (OSError, ValueError):
                # Usually a client which only checks if there is a running instance
                return GLib.SOURCE_CONTINUE
            response = json.dumps(self._dispatch(request)).encode() + b"\n"
            try:
                connection.sendall(response)
            except OSError as ex:
                log.warning("Unable to send the response: %s", ex)
        return GLib.SOURCE_CONTINUE

    def _dispatch(self, request):
        try:
            function = getattr(type(self), request["method"], None)
            if not getattr(function, "is_remote_method", False):
                return {"error": f"Unknown method: {request['method']}"}
            result = function(self, *request.get("args", ()))
            return {"result": result if function.returns_value else None}
        except Exception as ex:  # pylint: disable=broad-except
            log.exception("Remote call failed")
            return {"error": f"{type(ex).__name__}: {ex}"}


def method(_interface, in_signature="", out_signature=""):
    def decorator(function):
        function.is_remote_method = True
        function.returns_value = bool(out_signature)
        return function

    return decorator


service = SimpleNamespace(BusName=BusName, Object=Object, method=method)
