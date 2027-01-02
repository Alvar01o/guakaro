# SPDX-License-Identifier: GPL-2.0-or-later
"""Look of the bar with the tabs: rounded tabs on a soft background, like the bar of the context.

It only changes the colors and the shape, with the same translucent gray as the context bar, so it
fits any theme, light or dark. It can be turned off with the setting `modern-tabs`.
"""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk
from gi.repository import Gtk

# The window has an alpha channel, so a translucent color would let the desktop through. These
# are mixes of the colors of the theme, which are opaque: some text color over the background.
CSS = b"""
#notebook-teminals > header {
    background-color: #303030;
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.07);
    background-image: none;
    box-shadow: none;
    border: 0 solid rgba(128, 128, 128, 0.28);
    padding: 3px 6px;
    min-height: 0;
}
#notebook-teminals > header.bottom { border-top-width: 1px; }
#notebook-teminals > header.top { border-bottom-width: 1px; }
#notebook-teminals > header tab {
    background-color: transparent;
    background-image: none;
    box-shadow: none;
    border: none;
    border-radius: 10px;
    margin: 0 3px;
    padding: 1px 6px;
    min-height: 22px;
    min-width: 0;
}
#notebook-teminals > header tab:hover {
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.14);
}
#notebook-teminals > header tab:checked {
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.24);
}
#notebook-teminals > header tab:checked label { font-weight: 600; }
#notebook-teminals > header button {
    background-image: none;
    background-color: transparent;
    box-shadow: none;
    border: none;
    border-radius: 10px;
    min-height: 22px;
    min-width: 22px;
    padding: 0 6px;
}
#notebook-teminals > header button:hover {
    background-color: mix(@theme_bg_color, @theme_fg_color, 0.20);
}
"""


class TabStyle:
    def __init__(self, settings):
        self.provider = Gtk.CssProvider()
        self.provider.load_from_data(CSS)
        self.applied = False
        self.settings = settings
        settings.general.onChangedValue("modern-tabs", lambda *_args: self.update())
        self.update()

    def update(self):
        """Add or remove the style, following the setting"""
        wanted = self.settings.general.get_boolean("modern-tabs")
        if wanted == self.applied:
            return
        screen = Gdk.Screen.get_default()
        if wanted:
            Gtk.StyleContext.add_provider_for_screen(
                screen, self.provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        else:
            Gtk.StyleContext.remove_provider_for_screen(screen, self.provider)
        self.applied = wanted
