# Used by scripts/simulate-context.sh: drives real terminals with invented data
import builtins
import os
import time

sim = os.environ["SIM"]
# Everything the shells of the terminals will see is invented
os.environ.update(
    HOME=f"{sim}/home",
    AWS_PROFILE="demo-dev",
    PATH="/usr/bin:/bin",
    XDG_CONFIG_HOME=f"{sim}/config",
    XDG_DATA_HOME=f"{sim}/data",
    SHELL="/bin/bash",
)
for name in [
    n
    for n in os.environ
    if n.startswith(("AWS_SECRET", "AWS_ACCESS", "AWS_SESSION", "KUBE", "SSH_"))
]:
    del os.environ[name]
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gtk
from guake.naming import translate
from locale import gettext as _g

builtins._ = translate(_g)
from guake.guake_app import Guake


def pump(t=0.5):
    end = time.time() + t
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.01)


results = []


def expect(name, got, want):
    ok = got == want
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  (got {got!r}, want {want!r})"))


g = Guake()
g.window.set_default_size(1000, 500)
g.show()
pump(2)
w = g.context_watcher
term = g.get_notebook().get_current_terminal()
box = term.get_parent()


def shot(name):
    """A picture of the window of Guakaro only, if SHOT is a folder"""
    if os.environ.get("SHOT"):
        from gi.repository import GdkX11  # noqa: F401  pylint: disable=import-outside-toplevel

        xid = g.window.get_window().get_xid()
        os.system(f"import -window {xid} {os.environ['SHOT']}/{name}.png")


def state():
    w.check()
    pump(0.2)
    s = box.get_style_context()
    return s.has_class("guakaro-production"), (
        w.bar.get_tooltip_text() if w.bar.get_visible() else None
    )


pump(1.5)
print(
    "shell pid",
    term.pid,
    "; AWS_PROFILE del shell:",
    __import__("guake.context", fromlist=["x"]).read_environ(term.pid).get("AWS_PROFILE"),
)
prod, text = state()
expect("entorno de desarrollo: no es produccion", prod, False)
print("   barra:", text)
shot("desarrollo")
expect(
    "la barra muestra aws y k8s",
    text is not None and "AWS demo-dev" in text and "K8S local-dev" in text,
    True,
)

kube = f"{sim}/home/.kube/config"
open(kube, "w").write("current-context: demo-prod\nusers:\n- name: x\n  user:\n    token: FAKE\n")
prod, text = state()
expect("cambia a un contexto de kube con 'prod': se marca", prod, True)
expect(
    "la barra dice PRODUCTION",
    text is not None and text.startswith("PRODUCTION") and "K8S demo-prod" in text,
    True,
)
print("   barra:", text)
shot("produccion")

open(kube, "w").write("current-context: local-dev\n")
prod, text = state()
expect("vuelve a desarrollo: se desmarca", prod, False)

term.feed_child("(exec -a ssh yes deploy@prod-db-1 >/dev/null)\n")
pump(1.5)
prod, text = state()
expect("ssh a un host 'prod': se marca", prod, True)
shot("ssh")
expect("la barra muestra el host sin usuario", text is not None and "SSH prod-db-1" in text, True)
print("   barra:", text)
term.feed_child("\x03")
pump(1.0)
prod, text = state()
expect("al terminar ssh se desmarca", prod, False)

g.settings.general.set_boolean("context-bar", False)
prod, text = state()
expect("desactivado: sin marca ni barra", (prod, text), (False, None))
g.settings.general.set_boolean("context-bar", True)
g.window.destroy()
print(
    "RESULTADO:", "todo bien" if all(results) else "HAY FALLOS", f"({sum(results)}/{len(results)})"
)
