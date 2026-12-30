# Guakaro on macOS

Guakaro keeps the GTK 3 and VTE interface of Guake and replaces the Linux desktop services it
depends on. It is tested on macOS 26 with Apple Silicon.

See the [README](../README.md) to install and use it, and the [contributing guide](../CONTRIBUTING.md) to
set up the project.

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

`launcher.py` starts Guakaro in the background when it is run from a terminal. Use `--verbose` or set
`GUAKARO_FOREGROUND=1` to keep it in the foreground.

The default settings for macOS are in `guake/macos/guakaro.gschema.override`. Run
`make macos-build` after changing them.
