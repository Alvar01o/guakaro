# SPDX-License-Identifier: GPL-2.0-or-later
"""Show what each terminal is connected to, and mark production in red.

It works out of the setup of the shell, with what guake.context can read. A red border means that
the AWS profile, the Kubernetes context or the SSH host of a terminal looks like production, and a
bar at the bottom describes the terminal that has the focus.

The AWS profile is the one the shell started with: an `export AWS_PROFILE=...` made later is not
seen. The Kubernetes context, the git branch and the SSH host are followed as they change.
"""

import logging

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk
from gi.repository import Gtk
from gi.repository import Pango

from guake import context
from guake.command_watcher import CommandWatcher

log = logging.getLogger(__name__)

SECONDS_BETWEEN_CHECKS = 2
LABELS = {"ssh": "SSH", "aws": "AWS", "kube": "K8S", "git": "GIT"}
# The color of each kind, so that they can be told apart without reading
CSS = b"""
.guakaro-context { border-top: 3px solid transparent; }
.guakaro-context.guakaro-production { border-top-color: #e5484d; }
.guakaro-context-bar {
    padding: 4px 10px;
    background-color: #303030;
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.07);
    border-top: 1px solid rgba(128, 128, 128, 0.28);
}
.guakaro-context-bar.guakaro-production {
    background-color: #3a2020;
    background-color: mix(@theme_bg_color, #e5484d, 0.18);
    border-top-color: #e5484d;
}
.guakaro-badge {
    padding: 0 10px; border-radius: 9px; background-color: #e5484d; color: #ffffff;
    font-size: 80%; font-weight: bold; letter-spacing: 1px;
}
.guakaro-dot { font-size: 70%; }
.guakaro-dot-ssh { color: #8e4ec6; }
.guakaro-dot-aws { color: #f5a524; }
.guakaro-dot-kube { color: #3e63dd; }
.guakaro-dot-git { color: #30a46c; }
.guakaro-kind { font-size: 70%; letter-spacing: 1px; opacity: 0.6; }
.guakaro-name { font-size: 90%; }
"""


def describe(found):
    """Text of the bar, for the tooltip and for whoever reads it with a screen reader"""
    text = "  ·  ".join(f"{LABELS[kind]} {name}" for kind, name in found.items())
    return f"{_('PRODUCTION')}  ·  {text}" if found.production else text


def make_label(text, *classes, **options):
    label = Gtk.Label(label=text, **options)
    for name in classes:
        label.get_style_context().add_class(name)
    return label


def make_chip(kind, name):
    chip = Gtk.Box(spacing=5)
    chip.pack_start(make_label("●", "guakaro-dot", f"guakaro-dot-{kind}"), False, False, 0)
    chip.pack_start(make_label(LABELS[kind], "guakaro-kind"), False, False, 0)
    name_label = make_label(name, "guakaro-name", ellipsize=Pango.EllipsizeMode.END)
    name_label.set_max_width_chars(32)
    chip.pack_start(name_label, False, False, 0)
    return chip


class ContextWatcher:
    def __init__(self, guake):
        self.guake = guake
        self.enabled = False
        self.shown = None
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.bar = Gtk.Box(spacing=14, no_show_all=True)
        self.bar.get_style_context().add_class("guakaro-context-bar")
        guake.mainframe.pack_end(self.bar, False, False, 0)

    def settings(self):
        general = self.guake.settings.general
        return general.get_boolean("context-bar"), general.get_strv("context-production-patterns")

    def check(self):
        """Called every few seconds. Returns True so that the timer goes on."""
        enabled, patterns = self.settings()
        if not enabled:
            if self.enabled:
                self.clear()
            return True
        if self.guake.hidden:
            return True
        self.enabled = True
        current = self.focused_terminal()
        shown = False
        for notebook in self.guake.notebook_manager.iter_notebooks():
            for page in notebook.iter_pages():
                alert = False
                for terminal in page.iter_terminals():
                    found = self.read(terminal, patterns)
                    self.mark(terminal, found)
                    alert = alert or bool(found and found.production)
                    if terminal is current and found and found.items():
                        self.show_bar(found)
                        shown = True
                label = notebook.get_tab_label(page)
                if hasattr(label, "set_alert"):
                    label.set_alert(alert)
        if not shown:
            self.shown = None
            self.bar.hide()
        return True

    def focused_terminal(self):
        notebook = self.guake.notebook_manager.get_current_notebook()
        return notebook.get_current_terminal() if notebook else None

    @staticmethod
    def read(terminal, patterns):
        try:
            return context.for_terminal(
                terminal.pid,
                CommandWatcher.foreground_process(terminal),
                terminal.get_current_directory(),
                patterns,
            )
        except Exception:  # pylint: disable=broad-except
            # A terminal which is closing. Nothing here may break the terminals.
            return None

    def mark(self, terminal, found):
        box = terminal.get_parent()
        if box is None:
            return
        style = box.get_style_context()
        style.add_class("guakaro-context")
        if found is not None and found.production:
            style.add_class("guakaro-production")
        else:
            style.remove_class("guakaro-production")

    def show_bar(self, found):
        if found != self.shown:
            self.shown = found
            self.fill_bar(found)
        self.bar.show()

    def fill_bar(self, found):
        for child in self.bar.get_children():
            self.bar.remove(child)
        if found.production:
            self.bar.pack_start(make_label(_("PRODUCTION"), "guakaro-badge"), False, False, 0)
        for kind, name in found.items():
            self.bar.pack_start(make_chip(kind, name), False, False, 0)
        self.bar.set_tooltip_text(describe(found))
        # show_all() does nothing in a widget with no_show_all, so each child is shown
        for child in self.bar.get_children():
            child.show_all()
        style = self.bar.get_style_context()
        if found.production:
            style.add_class("guakaro-production")
        else:
            style.remove_class("guakaro-production")

    def clear(self):
        self.enabled = False
        self.bar.hide()
        for notebook in self.guake.notebook_manager.iter_notebooks():
            for page in notebook.iter_pages():
                for terminal in page.iter_terminals():
                    box = terminal.get_parent()
                    if box is not None:
                        style = box.get_style_context()
                        style.remove_class("guakaro-context")
                        style.remove_class("guakaro-production")
                label = notebook.get_tab_label(page)
                if hasattr(label, "set_alert"):
                    label.set_alert(False)
