# SPDX-License-Identifier: GPL-2.0-or-later
"""Window to find a saved command and run it, and to save, change and delete them"""

import logging

from gi.repository import GLib
from gi.repository import Gdk
from gi.repository import Gtk
from gi.repository import Pango

from guake.saved_commands import SavedCommands
from guake.saved_commands import SavedCommandsError

log = logging.getLogger(__name__)


def show_error(parent, title, details):
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.CLOSE,
        text=title,
    )
    dialog.format_secondary_text(details)
    dialog.run()
    dialog.destroy()


class CommandDialog(Gtk.Dialog):
    """Asks for the name and the text of a command"""

    def __init__(self, parent, title, name="", command=""):
        super().__init__(title=title, transient_for=parent, modal=True)
        self.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.accept = self.add_button(_("Save"), Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        self.set_default_size(480, -1)
        self.name = Gtk.Entry(text=name, activates_default=True, hexpand=True)
        self.command = Gtk.Entry(text=command, activates_default=True, hexpand=True)
        self.command.get_style_context().add_class("monospace")
        grid = Gtk.Grid(row_spacing=10, column_spacing=12)
        for row, (text, entry) in enumerate(((_("Name"), self.name), (_("Command"), self.command))):
            grid.attach(Gtk.Label(label=text, xalign=1), 0, row, 1, 1)
            grid.attach(entry, 1, row, 1, 1)
            entry.connect("changed", self.update)
        content = self.get_content_area()
        content.set_spacing(12)
        content.set_border_width(12)
        content.add(grid)
        self.update()

    def values(self):
        command = self.command.get_text().strip()
        return self.name.get_text().strip() or command, command

    def update(self, *_args):
        self.accept.set_sensitive(bool(self.values()[1]))

    def ask(self):
        """Return the name and the command, or None"""
        self.show_all()
        response = self.run()
        values = self.values()
        self.destroy()
        return values if response == Gtk.ResponseType.OK and values[1] else None


def save_command(parent, filename, command):
    """Ask for the name of a command and save it"""
    commands = SavedCommands(filename)
    try:
        commands.load()
        values = CommandDialog(parent, _("Save command"), command=command).ask()
        if values:
            commands.add(*values)
    except SavedCommandsError as error:
        show_error(parent, _("The commands can not be saved"), f"{commands.path}\n\n{error}")


class CommandFinder(Gtk.Dialog):
    RUN = 1
    WRITE = 2

    def __init__(self, parent, filename):
        super().__init__(title=_("Saved commands"), transient_for=parent, modal=True)
        self.set_default_size(620, 420)
        self.chosen = None
        self.commands = SavedCommands(filename)

        self.search = Gtk.SearchEntry(placeholder_text=_("Find a command"))
        self.search.connect("changed", self.update)
        # Escape closes the window, instead of only removing the text
        self.search.connect("stop-search", lambda _entry: self.response(Gtk.ResponseType.CANCEL))
        self.list = Gtk.ListBox()
        self.list.connect("row-activated", lambda *_args: self.choose(self.RUN))
        self.list.connect("row-selected", self.on_row_selected)
        self.empty = Gtk.Label(wrap=True, margin=24, justify=Gtk.Justification.CENTER)
        self.empty.get_style_context().add_class("dim-label")
        self.empty.show()
        self.list.set_placeholder(self.empty)
        self.scrolled = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scrolled.set_shadow_type(Gtk.ShadowType.IN)
        self.scrolled.add(self.list)

        buttons = Gtk.Box(spacing=6)
        self.new = Gtk.Button(label=_("New…"))
        self.new.connect("clicked", self.on_new)
        self.edit = Gtk.Button(label=_("Edit…"))
        self.edit.connect("clicked", self.on_edit)
        self.delete = Gtk.Button(label=_("Delete"))
        self.delete.connect("clicked", self.on_delete)
        for button in (self.new, self.edit, self.delete):
            buttons.pack_start(button, False, False, 0)
        hint = Gtk.Label(label=_("↩ Run    ⇧↩ Write it without running it"), xalign=1)
        hint.get_style_context().add_class("dim-label")
        buttons.pack_end(hint, True, True, 0)

        content = self.get_content_area()
        content.set_spacing(10)
        content.set_border_width(12)
        for widget in (self.search, self.scrolled, buttons):
            content.add(widget)
        self.connect("key-press-event", self.on_key_press)
        self.load()

    def load(self):
        error = None
        try:
            self.commands.load()
        except SavedCommandsError as problem:
            error = problem
            log.error("The commands can not be read from %s: %s", self.commands.path, problem)
        # Do not replace a file with something that has not been understood
        self.new.set_sensitive(error is None)
        self.error = error
        self.update()

    def update(self, *_args, selected=None):
        for row in self.list.get_children():
            row.destroy()
        text = self.search.get_text()
        found = self.commands.find(text)
        for command in found:
            self.list.add(self.create_row(command))
        self.list.show_all()
        if self.error:
            self.empty.set_text(
                "{}\n{}\n\n{}".format(
                    _("The file of the commands can not be read:"), self.commands.path, self.error
                )
            )
        elif text.strip():
            self.empty.set_text(_("There are no commands with that text"))
        else:
            self.empty.set_text(
                _("Save here the commands that you do not want to remember or write again")
            )
        rows = self.list.get_children()
        chosen = next((row for row in rows if row.command.item is selected), None)
        self.list.select_row(chosen or (rows[0] if rows else None))
        self.on_row_selected()

    @staticmethod
    def create_row(command):
        row = Gtk.ListBoxRow()
        row.command = command
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin=8)
        name = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        name.set_markup(
            "{}<b>{}</b>".format(
                "".join(f"{GLib.markup_escape_text(menu)} › " for menu in command.menus),
                GLib.markup_escape_text(command.name or command.command),
            )
        )
        text = Gtk.Label(label=command.command, xalign=0, ellipsize=Pango.EllipsizeMode.END)
        text.set_single_line_mode(True)
        for style in ("monospace", "dim-label"):
            text.get_style_context().add_class(style)
        box.add(name)
        box.add(text)
        row.add(box)
        row.set_tooltip_text(command.command)
        return row

    def selected(self):
        row = self.list.get_selected_row()
        return row.command if row else None

    def on_row_selected(self, *_args):
        for button in (self.edit, self.delete):
            button.set_sensitive(self.selected() is not None)

    def on_key_press(self, _window, event):
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_Down):
            self.move(-1 if event.keyval == Gdk.KEY_Up else 1)
            return True
        typing = self.search.has_focus() or self.list.get_focus_child()
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and typing:
            self.choose(self.WRITE if event.state & Gdk.ModifierType.SHIFT_MASK else self.RUN)
            return True
        return False

    def move(self, step):
        """Change the selected command, and keep the focus where the user writes"""
        rows = self.list.get_children()
        if not rows:
            return
        current = self.list.get_selected_row()
        index = (rows.index(current) + step if current else 0) % len(rows)
        self.list.select_row(rows[index])
        allocation = rows[index].get_allocation()
        self.scrolled.get_vadjustment().clamp_page(allocation.y, allocation.y + allocation.height)
        if not self.search.has_focus():
            self.search.grab_focus_without_selecting()

    def choose(self, response):
        command = self.selected()
        if command:
            self.chosen = command.command
            self.response(response)

    def change(self, action, *args):
        """Change the file. If it can not be written, show what is in it."""
        try:
            action(*args)
        except SavedCommandsError as error:
            show_error(self, _("The commands can not be saved"), f"{self.commands.path}\n\n{error}")
            self.load()

    def on_new(self, _button):
        text = self.search.get_text().strip()
        values = CommandDialog(self, _("Save command"), name=text).ask()
        if values:
            self.change(self.commands.add, *values)
            self.search.set_text("")
            self.update(selected=self.commands.items[-1] if self.commands.items else None)

    def on_edit(self, _button):
        command = self.selected()
        values = CommandDialog(self, _("Edit command"), command.name, command.command).ask()
        if values:
            self.change(self.commands.change, command, *values)
            self.update(selected=command.item)

    def on_delete(self, _button):
        command = self.selected()
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            text=_("Do you want to delete this command?"),
        )
        dialog.format_secondary_text(command.name or command.command)
        dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(_("Delete"), Gtk.ResponseType.OK)
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            self.change(self.commands.remove, command)
            self.update()

    def ask(self):
        """Return the command and if it has to be run, or None"""
        self.show_all()
        self.search.grab_focus()
        response = self.run()
        chosen = self.chosen
        self.destroy()
        return (chosen, response == self.RUN) if response in (self.RUN, self.WRITE) else None
