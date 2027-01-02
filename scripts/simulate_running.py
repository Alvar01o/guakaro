# Used by scripts/simulate-running.sh: drives a real terminal with harmless commands
import builtins
import os
import time

sim = os.environ["SIM"]
os.environ.update(
    HOME=f"{sim}/home",
    PATH="/usr/bin:/bin",
    XDG_CONFIG_HOME=f"{sim}/config",
    XDG_DATA_HOME=f"{sim}/data",
    SHELL="/bin/bash",
)
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
from locale import gettext as _g

from gi.repository import Gtk

from guake.naming import translate

builtins._ = translate(_g)
from guake.guake_app import Guake


def pump(t=0.5):
    end = time.time() + t
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.01)


results = []


def expect(name, ok):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def shot(name):
    if os.environ.get("SHOT"):
        from gi.repository import GdkX11  # noqa: F401  pylint: disable=import-outside-toplevel

        xid = g.window.get_window().get_xid()
        os.system(f"import -window {xid} {os.environ['SHOT']}/{name}.png")


g = Guake()
g.window.set_default_size(1000, 500)
g.show()
pump(2)
s = g.running_strip
term = g.get_notebook().get_current_terminal()
adj = term.get_vadjustment()


def strip_of(terminal):
    return s.strips.get(terminal)


def shown(terminal):
    strip = strip_of(terminal)
    return strip is not None and strip.get_visible()


def wait_history(terminal=None):
    a = (terminal or term).get_vadjustment()
    for _ in range(50):
        if a.get_upper() > a.get_page_size() + 50:
            return
        pump(0.2)


def tick(t=1.0):
    pump(t)
    s.check()
    pump(0.2)


def scroll_up(terminal=None):
    a = (terminal or term).get_vadjustment()
    a.set_value(0)
    pump(0.2)


tick()
expect("sin comando: la franja no se ve", not shown(term))
rows = term.get_row_count()

term.feed_child("seq 1 300; sleep 9\n")
pump(1.5)
wait_history()
scroll_up()
tick(0.5)
expect("comando corto en curso (<3 s): no se muestra", not shown(term))
tick(3)
scroll_up()
tick(0.2)
expect("pasados 3 s y con scroll arriba: se muestra", shown(term))
strip = strip_of(term)
print("   texto:", strip.text.get_text(), "|", strip.time.get_text())
expect("dice el comando", "sleep 9" in strip.text.get_text())
expect("la terminal no cambia de tamano (mismas filas)", term.get_row_count() == rows)
box = term.get_parent()
x, y = box.translate_coordinates(s.overlay, 0, 0)
expect(
    "la franja flota arriba del panel",
    (strip.get_allocation().x + strip.get_margin_start(), strip.get_margin_top()) == (x, y)
    and strip.get_allocation().width == box.get_allocated_width(),
)
shot("corriendo")

adj.set_value(adj.get_upper() - adj.get_page_size())
tick(0.2)
expect("con el final a la vista: se oculta", not shown(term))
expect("ocultarla tampoco cambia las filas", term.get_row_count() == rows)

scroll_up()
tick(0.2)
strip.on_click()
pump(0.3)
expect("clic: vuelve al final", adj.get_value() + adj.get_page_size() >= adj.get_upper() - 1)

scroll_up()
tick(7)
scroll_up()
tick(0.2)
print("   texto:", strip.text.get_text(), "|", strip.time.get_text())
expect("al terminar dice 'finished'", shown(term) and "finished" in strip.time.get_text())
tick(11)
scroll_up()
tick(0.2)
expect("10 s despues desaparece", not shown(term))

# Two panels: each one has its own strip
g.get_notebook().get_current_terminal().get_parent().split_v(50)
pump(1.5)
panels = list(g.notebook_manager.iter_terminals())
expect("hay dos paneles", len(panels) == 2)
left, right = panels
pump(1)
rows2 = [p.get_row_count() for p in panels]
left.feed_child("seq 1 300; sleep 8\n")
right.feed_child("seq 1 300; sleep 12 # otro\n")
pump(1.5)
wait_history(left)
wait_history(right)
tick(4)
scroll_up(left)
scroll_up(right)
tick(0.2)
expect("cada panel tiene su franja", shown(left) and shown(right))
print("   paneles:", strip_of(left).text.get_text(), "|", strip_of(right).text.get_text())
expect(
    "las franjas estan en sitios distintos",
    strip_of(left).get_margin_start() != strip_of(right).get_margin_start(),
)
expect("las filas no cambian con las franjas", [p.get_row_count() for p in panels] == rows2)
shot("dos-paneles")
right.get_vadjustment().set_value(right.get_vadjustment().get_upper())
tick(0.2)
expect("solo se oculta la del panel con el final a la vista", shown(left) and not shown(right))

g.settings.general.set_boolean("sticky-command", False)
tick(0.5)
expect("desactivado: se ocultan todas", not shown(left) and not shown(right))
g.window.destroy()
print(
    "RESULTADO:", "todo bien" if all(results) else "HAY FALLOS", f"({sum(results)}/{len(results)})"
)
