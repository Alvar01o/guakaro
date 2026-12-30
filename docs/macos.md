# Guakaro on macOS

Guakaro keeps the GTK 3 and VTE interface of Guake and replaces the Linux desktop services it
depends on. It is tested on macOS 26 with Apple Silicon.

## Run it from the source code

You need [Homebrew](https://brew.sh) and the Xcode command line tools.

```sh
make macos-dev   # Install the dependencies and prepare the working copy
make macos-run   # Run it in the foreground. Add V=1 for the debug log
```

`make macos-app` creates `build/Guakaro.app`, which runs the working copy without a terminal. It is
not self-contained, so it can not be copied to another computer.

## Use it

Press <kbd>F12</kbd> to show or hide the terminal. On the built-in keyboard this is
<kbd>fn</kbd>+<kbd>F12</kbd>, unless the function keys are set as standard function keys in System
Settings. Change it in the preferences, which open from the menu bar icon or with `guake -p`.

| Shortcut | Action |
| --- | --- |
| <kbd>⌘T</kbd> / <kbd>⇧⌘T</kbd> | New tab / new tab in the current directory |
| <kbd>⌘D</kbd> / <kbd>⇧⌘D</kbd> | Split side by side / top and bottom |
| <kbd>⌘W</kbd> / <kbd>⇧⌘W</kbd> | Close the pane / the tab |
| <kbd>⌘←</kbd> <kbd>⌘→</kbd>, <kbd>⌘1</kbd>…<kbd>⌘9</kbd> | Switch between tabs |
| <kbd>⌥⌘</kbd> + arrows | Move between panes |
| <kbd>⌘↑</kbd> <kbd>⌘↓</kbd> | Change the height |
| <kbd>⌘↩</kbd> | Fill the screen |
| <kbd>⌘C</kbd> <kbd>⌘V</kbd> <kbd>⌘F</kbd> | Copy, paste, search |

The settings and the saved tabs are in `~/.config/guakaro`.

## How the port works

Everything specific to macOS is in `guake/macos`. The changes in the other files are kept small so
that updates from Guake can still be merged.

| Linux | macOS | Module |
| --- | --- | --- |
| Keybinder | Carbon hot keys, which need no special permission | `hotkeys.py` |
| D-Bus | Unix socket only accessible by the user | `dbus.py` |
| dconf | Key file | `settings.py` |
| `/proc` | libproc | `process.py` |
| libnotify | `osascript` | `notifications.py` |
| XDG autostart | Launch agent | `login_item.py` |
| X11 window hints | AppKit | `application.py` |

The default settings for macOS are in `guake/macos/guakaro.gschema.override`. Run
`make macos-build` after changing them.

## Known limitations

- There is no self-contained application or installer yet.
- The interface still says Guake.
- Tab sets for each space (`workspace-specific-tab-sets`) are not available.
- Notifications are shown on behalf of Script Editor.

## Tests

`make macos-test` runs the test suite. It opens windows briefly and uses temporary settings.
