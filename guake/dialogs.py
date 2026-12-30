import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib
from gi.repository import Gtk


class RenameDialog(Gtk.Dialog):
    def __init__(self, window, current_name):
        super().__init__(
            _("Rename tab"),
            window,
            Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT,
            (
                Gtk.STOCK_CANCEL,
                Gtk.ResponseType.REJECT,
                Gtk.STOCK_OK,
                Gtk.ResponseType.ACCEPT,
            ),
        )
        self.entry = Gtk.Entry()
        self.entry.set_text(current_name)
        self.entry.set_property("can-default", True)
        self.entry.show()

        vbox = Gtk.VBox()
        vbox.set_border_width(6)
        vbox.show()

        self.set_size_request(300, -1)
        self.vbox.pack_start(vbox, True, True, 0)
        self.set_border_width(4)
        self.set_default_response(Gtk.ResponseType.ACCEPT)
        self.add_action_widget(self.entry, Gtk.ResponseType.ACCEPT)
        self.entry.reparent(vbox)

    def get_text(self):
        return self.entry.get_text()


class ProjectCommandsDialog(Gtk.Dialog):
    """Shows the commands of a project before running them for the first time."""

    RUN = 1
    ONLY_OPEN = 2

    def __init__(self, parent, project):
        super().__init__(title=_("Open project"), transient_for=parent, modal=True)
        self.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(_("Open without running them"), self.ONLY_OPEN)
        self.add_button(_("Run commands"), self.RUN)
        self.set_default_response(Gtk.ResponseType.CANCEL)
        self.set_default_size(560, -1)

        title = Gtk.Label(xalign=0, wrap=True)
        title.set_markup(
            "<b>{}</b>\n{}".format(
                GLib.markup_escape_text(_("Do you want to run the commands of this project?")),
                GLib.markup_escape_text(project.directory),
            )
        )
        commands = Gtk.Label(xalign=0, yalign=0, selectable=True, can_focus=False)
        commands.set_text(
            "\n\n".join(
                f"{name}  ({directory})\n    {command}"
                for name, directory, command in project.commands()
            )
        )
        scrolled = Gtk.ScrolledWindow(max_content_height=300, propagate_natural_height=True)
        scrolled.set_shadow_type(Gtk.ShadowType.IN)
        commands.set_property("margin", 12)
        scrolled.add(commands)
        note = Gtk.Label(
            label=_(
                "Only run them if you trust its author. You will be asked again if they change."
            ),
            xalign=0,
            wrap=True,
        )
        content = self.get_content_area()
        content.set_spacing(12)
        content.set_border_width(12)
        for widget in (title, scrolled, note):
            content.add(widget)
        self.show_all()

    def ask(self):
        response = self.run()
        self.destroy()
        return response


class PasteDialog(Gtk.Dialog):
    """Shows a text of several lines before pasting it"""

    MAX_LINES = 200

    def __init__(self, parent, lines):
        super().__init__(title=_("Paste"), transient_for=parent, modal=True)
        self.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(_("Paste"), Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        self.set_default_size(560, -1)

        title = Gtk.Label(xalign=0, wrap=True)
        question = _("Do you want to paste {} lines?").format(len(lines))
        title.set_markup(
            "<b>{}</b>\n{}".format(
                GLib.markup_escape_text(question),
                GLib.markup_escape_text(_("The shell could run each one of them as a command.")),
            )
        )
        shown = lines[: self.MAX_LINES] + (["…"] if len(lines) > self.MAX_LINES else [])
        # A long line would make the window slow, and the control characters can not be shown
        shown = ["".join(c if c.isprintable() else " " for c in line[:300]) for line in shown]
        text = Gtk.Label(xalign=0, yalign=0, can_focus=False, margin=12)
        text.set_text("\n".join(shown))
        text.get_style_context().add_class("monospace")
        scrolled = Gtk.ScrolledWindow(max_content_height=260, propagate_natural_height=True)
        scrolled.set_shadow_type(Gtk.ShadowType.IN)
        scrolled.add(text)
        self.never = Gtk.CheckButton(label=_("Do not ask again"))
        content = self.get_content_area()
        content.set_spacing(12)
        content.set_border_width(12)
        for widget in (title, scrolled, self.never):
            content.add(widget)

    def ask(self):
        """Return if it has to be pasted, and if the next time it has to ask"""
        self.show_all()
        self.get_widget_for_response(Gtk.ResponseType.OK).grab_focus()
        response = self.run()
        never = self.never.get_active()
        self.destroy()
        return response == Gtk.ResponseType.OK, not never


class RecordDialog(Gtk.FileChooserDialog):
    """Asks for the file to save a session"""

    def __init__(self, parent, name):
        super().__init__(
            title=_("Record to a file"), transient_for=parent, action=Gtk.FileChooserAction.SAVE
        )
        self.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(_("Record"), Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        self.set_do_overwrite_confirmation(True)
        self.set_current_folder(GLib.get_home_dir())
        self.set_current_name(name)
        self.set_extra_widget(
            Gtk.Label(
                label=_("It will have everything shown in the terminal from now on, as text."),
                xalign=0,
            )
        )
        self.get_extra_widget().show()

    def ask(self):
        response = self.run()
        filename = self.get_filename()
        self.destroy()
        return filename if response == Gtk.ResponseType.OK else None


class PromptQuitDialog(Gtk.MessageDialog):
    """Prompts the user whether to quit/close a tab."""

    def __init__(self, parent, procs, tabs, notebooks):
        super().__init__(
            parent,
            Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT,
            Gtk.MessageType.QUESTION,
            Gtk.ButtonsType.YES_NO,
        )

        if tabs == -1:
            primary_msg = _("Do you want to close the tab?")
            tab_str = ""
            notebooks_str = ""
        else:
            primary_msg = _("Do you really want to quit Guake?")
            if tabs == 1:
                tab_str = _(" and one tab open")
            else:
                tab_str = _(" and {0} tabs open").format(tabs)
            if notebooks > 1:
                notebooks_str = _(" on {0} workspaces").format(notebooks)
            else:
                notebooks_str = ""

        if not procs:
            proc_str = _("There are no processes running")
        elif len(procs) == 1:
            proc_str = _("There is a process still running")
        else:
            proc_str = _("There are {0} processes still running").format(len(procs))

        if procs:
            proc_list = "\n\n" + "\n".join(f"{name} ({pid})" for pid, name in procs)
        else:
            proc_list = ""

        self.set_markup(primary_msg)
        self.format_secondary_markup(f"<b>{proc_str}{tab_str}{notebooks_str}.</b>{proc_list}")

    def quit(self):
        """Run the "are you sure" dialog for quitting Guake"""
        # Stop an open "close tab" dialog from obstructing a quit
        response = self.run() == Gtk.ResponseType.YES
        self.destroy()
        # Keep Guake focussed after dismissing tab-close prompt
        # if tab == -1:
        #     self.window.present()
        return response

    def close_tab(self):
        response = self.run() == Gtk.ResponseType.YES
        self.destroy()
        # Keep Guake focussed after dismissing tab-close prompt
        # if tab == -1:
        #     self.window.present()
        return response


class PromptResetColorsDialog(Gtk.MessageDialog):
    """Prompts the user whether to reset tab colors."""

    def __init__(self, parent):
        super().__init__(
            parent,
            Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT,
            Gtk.MessageType.QUESTION,
            Gtk.ButtonsType.YES_NO,
        )

        primary_msg = _("Do you want to reset custom colors for this tab?")

        self.set_markup(primary_msg)

    def reset_tab_custom_colors(self):
        """Run the "are you sure" dialog for resetting tab colors"""
        # Stop an open "close tab" dialog from obstructing a quit
        response = self.run() == Gtk.ResponseType.YES
        self.destroy()
        # Keep Guake focussed after dismissing tab-close prompt
        # if tab == -1:
        #     self.window.present()
        return response


class SaveTerminalDialog(Gtk.FileChooserDialog):
    def __init__(self, terminal, window):
        super().__init__(
            _("Save to..."),
            window,
            Gtk.FileChooserAction.SAVE,
            (
                Gtk.STOCK_CANCEL,
                Gtk.ResponseType.CANCEL,
                Gtk.STOCK_SAVE,
                Gtk.ResponseType.OK,
            ),
        )
        self.set_default_response(Gtk.ResponseType.OK)
        self.terminal = terminal
        self.parent_window = window

    def run(self):
        # row from get_cursor_position takes the scrollback rows into account automatically
        row = self.terminal.get_cursor_position()[1]
        # Get the max col, not where the cursor is, to avoid losing text at the end
        col = self.terminal.get_column_count()
        content = self.terminal.get_text_range(0, 0, row, col)

        if content and content[0]:
            selection = content[0].rstrip().lstrip()
        else:  # Call the original method if get_text_range fails for some reason.  (Can it fail?)
            self.terminal.select_all()
            self.terminal.copy_clipboard()
            self.terminal.unselect_all()
            clipboard = Gtk.Clipboard.get_default(self.parent_window.get_display())
            selection = clipboard.wait_for_text()
            if not selection:
                return
            selection = selection.rstrip()

        filter = Gtk.FileFilter()
        filter.set_name(_("All files"))
        filter.add_pattern("*")
        self.add_filter(filter)

        filter = Gtk.FileFilter()
        filter.set_name(_("Text and Logs"))
        filter.add_pattern("*.log")
        filter.add_pattern("*.txt")
        self.add_filter(filter)

        response = super().run()
        if response == Gtk.ResponseType.OK:
            filename = self.get_filename()
            with open(filename, "w", encoding="utf-8") as f:
                f.write(selection)
        self.destroy()
