# SPDX-License-Identifier: GPL-2.0-or-later
"""Contents of the pages of the preferences, except Appearance.

The texts of Guake are used when they are clear, since they are already translated.
"""

from gi.repository import Gtk

from guake import recordings
from guake.appearance import AppearancePage
from guake.macos import IS_MACOS
from guake.prefs_layout import Card
from guake.prefs_layout import Page
from guake.prefs_layout import plain
from guake.prefs_layout import replace_page
from guake.recorder import SessionRecorder


class ControlsPage(Page):
    def label(self, name):
        return plain(self.get(name).get_text())

    def switches(self, card, *names):
        for name in names:
            card.add_switch(None, self.get(name))

    def row(self, card, text, name, control=None, description=None):
        """A row which is disabled together with its control"""
        widget = self.get(name)
        row = card.add_row(text, control or widget, description=description)
        widget.bind_property("sensitive", row, "sensitive")
        row.set_sensitive(widget.get_sensitive())
        return row


class GeneralPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        self.switches(card, "start_at_login")
        card.add_switch(_("Icon in the menu bar") if IS_MACOS else None, self.get("use_trayicon"))
        card.add_switch(_("Notification when it starts"), self.get("use_popup"))
        self.add_section(_("Start"), card)

        card = Card()
        card.add_switch(_("Open the tabs of the last session"), self.get("restore-tabs-startup"))
        card.add_switch(
            _("Save the tabs when they change"),
            self.get("save-tabs-when-changed"),
            _("If not, use Save Tabs in the menu of the terminal"),
        )
        card.add_switch(_("Notification when they are opened"), self.get("restore-tabs-notify"))
        self.add_section(_("Session"), card)

        card = Card()
        general = dialog.settings.general
        card.add_setting(
            _("Notification when a long command ends"),
            general,
            "notify-finished-commands",
            _("If it takes over 10 seconds and you are not looking at it"),
        )
        if not IS_MACOS:
            card.add_setting(
                _("Rounded tabs"),
                general,
                "modern-tabs",
                _("A softer look for the bar with the tabs"),
            )
            card.add_setting(
                _("Show the running command when scrolling up"),
                general,
                "sticky-command",
                _("A strip at the top with the command and its time. Click it to go to the end"),
            )
            card.add_setting(
                _("Show what each terminal is connected to"),
                general,
                "context-bar",
                _("AWS profile, Kubernetes context, git branch and SSH host. Production in red"),
            )
        card.add_setting(
            _("Ask before pasting several lines"),
            general,
            "confirm-paste",
            _("If a shell could run them"),
        )
        self.switches(card, "copy_on_select")
        card.add_setting(
            _("Let programs copy to the clipboard"),
            general,
            "copy-from-programs",
            _("Also from a server, with vim or tmux. For the new tabs (OSC 52)."),
        )
        self.switches(card, "use_audible_bell")
        card.add_switch(None, self.get("prompt_on_quit"))
        self.row(card, self.label("lbl_prompt_on_close_tab"), "prompt_on_close_tab")
        self.row(
            card,
            _("Search engine for the selected text"),
            "search_engine_select",
            description=_("For Search on Web, in the menu of the terminal"),
        )
        self.get("custom_search").set_width_chars(28)
        self.row(card, self.label("lbl_custom_search"), "custom_search")
        self.add_section(_("Behavior"), card)

        if SessionRecorder.is_supported():
            self.add_section(_("Recordings"), self.create_recordings())

        card = Card()
        self.switches(card, "gtk_use_system_default_theme")
        self.row(card, self.label("label1"), "gtk_theme_name")
        self.switches(card, "gtk_prefer_dark_theme")
        self.add_section(_("Interface"), card)

        card = Card()
        card.add_switch(
            _("Read the settings of each folder"),
            self.get("load-guake-yml"),
            _("From a file called .guake.yml"),
        )
        self.row(card, self.label("label12"), "custom_command_file_chooser")
        if not IS_MACOS:
            self.switches(card, "workspace-specific-tab-sets")
        self.add_section(_("Advanced"), card)

    def create_recordings(self):
        card = Card()
        card.add_setting(
            _("Record all the terminals"),
            self.dialog.settings.general,
            "record-terminals",
            _("Everything they show, also a password or a key if a command shows it"),
        )
        button = Gtk.Button(label=_("Open"))
        button.connect("clicked", lambda _button: recordings.open_folder())
        card.add_row(
            _("Folder of the recordings"),
            button,
            description=_("Only you can read them. They are deleted after {} days.").format(
                recordings.DAYS_KEPT
            ),
        )
        return card


class MainWindowPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        self.scale("window_height")
        self.scale("window_width")
        self.row(card, self.label("win_height_lab_id1"), "window_height")
        self.row(card, self.label("win_width_lab_id1"), "window_width")
        card.add_row(self.label("label11"), self.get("horizontal_align_box"))
        self.row(
            card,
            _("Distance to the side"),
            "window_horizontal_displacement",
            description=_("In pixels, when it is on the left or on the right"),
        )
        self.row(
            card,
            _("Distance to the edge"),
            "window_vertical_displacement",
            description=_("In pixels"),
        )
        card.add_switch(_("Open from the bottom of the screen"), self.get("top_align"))
        card.add_switch(_("Open on the screen where the mouse is"), self.get("mouse_display"))
        self.row(card, self.label("lblDisplay"), "display_n")
        self.add_section(_("Size and position"), card)

        card = Card()
        self.switches(card, "window_ontop")
        if dialog.animation_option:
            card.add_switch(None, dialog.animation_option)
        card.add_switch(_("Hide when another app is used"), self.get("window_losefocus"))
        card.add_switch(
            _("Wait before hiding"),
            self.get("lazy_lose_focus"),
            _("It stays if you come back to it soon"),
        )
        card.add_switch(
            _("Focus the terminal if it is already open"),
            self.get("window_refocus"),
            _("The shortcut only hides it when you are using it"),
        )
        self.switches(card, "start_fullscreen")
        self.add_section(_("Behavior"), card)

        card = Card()
        self.switches(
            card, "window_tabbar", "hide_tabs_if_one_tab", "fullscreen_hide_tabbar", "tab_ontop"
        )
        self.switches(card, "tab-close-buttons", "new_tab_after")
        card.add_switch(
            _("Name the tabs with the title of their program"), self.get("use_vte_titles")
        )
        self.row(card, self.label("lbl_tab_name_display"), "tab_name_display")
        self.row(card, self.label("lbl_max_tab_name_length"), "max_tab_name_length")
        self.switches(card, "set_window_title", "display_tab_activity")
        for name in ("tab_activity_new_tab_grace", "tab_activity_focus_loss_grace"):
            self.row(card, self.label(f"lbl_{name}"), name)
        self.add_section(_("Tabs"), card)


class ShellPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        self.row(card, self.label("lblChooseShell2"), "default_shell")
        card.add_switch(
            None, self.get("use_login_shell"), _("The shell has to support the --login option")
        )
        self.switches(card, "open_tab_cwd")
        self.add_section(_("Shell"), card)


class ScrollingPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        self.switches(card, "use_scrollbar", "infinite_history")
        self.row(card, self.label("lblChooseShell3"), "history_size")
        self.add_section(self.label("label11_11"), card)

        card = Card()
        card.add_switch(_("When something is written"), self.get("scroll_output"))
        card.add_switch(_("When a key is pressed"), self.get("scroll_keystroke"))
        self.add_section(_("Scroll to the bottom"), card)


class ShortcutsPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        card.add_text(self.get("label29").get_text())
        keys = self.get("scrolledwindow1")
        keys.get_parent().remove(keys)
        keys.set_shadow_type(Gtk.ShadowType.NONE)
        # The page already scrolls
        keys.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        card.add_widget(keys)
        self.add_section(_("Keyboard shortcuts"), card)


class QuickOpenPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        card.add_switch(
            _("Open files with Command + click") if IS_MACOS else None,
            self.get("quick_open_enable"),
            self.get("label31").get_text(),
        )
        self.get("quick_open_command_line").set_width_chars(34)
        self.row(
            card,
            self.label("label25"),
            "quick_open_command_line",
            self.get("quick_open_command_line").get_ancestor(Gtk.ComboBoxText),
        )
        self.switches(card, "quick_open_in_current_terminal")
        card.add_text(self.get("label26").get_text().strip())
        self.add_section(_("Quick Open"), card)

        card = Card()
        patterns = self.get("quick_open_supported_patterns").get_parent()
        patterns.get_parent().remove(patterns)
        patterns.set_property("margin", 10)
        patterns.set_size_request(-1, 180)
        card.add_widget(patterns)
        self.add_section(_("Files it recognizes"), card)


class HooksPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        card.add_text(self.get("label4831").get_text())
        for label, name in (
            ("lbl_startup_script", "startup_script"),
            ("label_hook_on_show", "hook_show"),
        ):
            self.get(name).set_size_request(380, -1)
            self.row(card, self.label(label), name)
        self.add_section(_("Hooks"), card)


class CompatibilityPage(ControlsPage):
    def __init__(self, dialog):
        super().__init__(dialog)
        card = Card()
        card.add_text(self.get("label51").get_text())
        for name in ("backspace-binding-combobox", "delete-binding-combobox"):
            self.row(card, self.label(f"{name}-label"), name)
        self.get("word_chars_entry").set_width_chars(28)
        self.row(card, self.label("word_chars_label"), "word_chars_entry")
        button = self.get("reset-compat-defaults-button")
        button.get_parent().remove(button)
        button.set_property("margin", 14)
        button.set_halign(Gtk.Align.END)
        card.add_widget(button)
        self.add_section(_("Compatibility"), card)


PAGES = (
    GeneralPage,
    MainWindowPage,
    ShellPage,
    ScrollingPage,
    AppearancePage,
    ShortcutsPage,
    QuickOpenPage,
    HooksPage,
    CompatibilityPage,
)


def set_up_pages(dialog):
    for index, page in enumerate(PAGES):
        replace_page(dialog, index, page(dialog))
