# Guakaro on Linux: plan

Status: not started. The Linux code of Guake is still in this repository and its tests pass on Ubuntu
in every pull request, but Guakaro has never been opened in a real Linux desktop.

The goal is a test version that can be installed next to Guake, without touching its settings, its
tabs or its shortcut. Packages come later.

## Before running anything

Until step 1 is done, the code uses the same names as Guake. On a computer with Guake:

- `guake` talks to the Guake that is already open, through D-Bus.
- Opening the app changes the settings of the real Guake, in `/org/guake/` in dconf, and its saved
  tabs in `~/.config/guake`.
- `make reset` deletes the settings of the real Guake, and `make install` replaces its files. Do not
  run them.

The tests can be run, with their own display, bus and settings in memory, as below.

## Set up on Ubuntu

The packages are the ones in the `linux` job of `.github/workflows`:

```sh
sudo apt-get install --no-install-recommends \
    dbus-x11 dconf-cli dconf-gsettings-backend gettext gir1.2-gtk-3.0 gir1.2-keybinder-3.0 \
    gir1.2-notify-0.7 gir1.2-vte-2.91 gir1.2-wnck-3.0 gsettings-desktop-schemas \
    libglib2.0-bin libutempter0 python3-cairo python3-dbus python3-gi python3-gi-cairo \
    python3-venv python3-yaml xvfb
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/pip install colorlog pytest pytest-mock pyfakefs black==24.10.0 flake8==7.1.1
make generate-paths compile-glib-schemas-dev
.venv/bin/pip install --editable .
GSETTINGS_BACKEND=memory XDG_CONFIG_HOME=$(mktemp -d) \
    xvfb-run -a dbus-run-session -- .venv/bin/python -m pytest guake
```

## Steps

### 1. Its own identity

| What | Now, on Linux | Where |
| --- | --- | --- |
| Settings | `/org/guake/`, schema `guake` | `guake/data/org.guake.gschema.xml`, `guake/settings.py`, `guake/utils.py` |
| Saved tabs and commands | `~/.config/guake` | `get_xdg_config_directory` in `guake/guake_app.py`, `custom-command-file` in the schema |
| Recordings | `~/.local/share/guake/recordings` | `folder` in `guake/recordings.py` |
| D-Bus | `org.guake3.RemoteControl` | `guake/dbusiface.py`, `guake/guake_toggle.py` |
| Command | `guake`, `guake-toggle` | `setup.cfg` |
| Name and icon | Guake | `guake/macos/branding.py` does it for the Mac |
| Installed files | `share/guake`, desktop files | `Makefile`, `guake/paths.py.in` |

One option for the settings is to use on Linux what the Mac already has: a file in
`~/.config/guakaro` (`guake/macos/settings.py`). It does not need dconf nor installed schemas. Check
first which parts of that module are only for macOS.

### 2. Try it in a real desktop

- X11: the shortcut uses Keybinder. It can not be F12 if Guake already uses it.
- Wayland: Guake runs through XWayland (`GDK_BACKEND=x11` in `guake/main.py`) and the shortcut has to
  be set in the desktop, with the command that shows and hides it. See if the global shortcuts portal
  is a better option.
- Each feature of 0.5.0: paste, saved commands, highlighted words, recordings and search on the web.
- The version of VTE. Recordings need `get_text_range_format`, and are hidden without it.

### 3. Details that are only for the Mac today

- The welcome window, `guake/macos/welcome.py`.
- The sliding animation, `guake/macos/animation.py`.
- Following the dark mode of the system, `guake/theme.py`.
- Texts that mention the Mac, the menu bar or the ⌘ key.

### 4. Packages

Decide after using it for some days: AUR, `.deb` or Flatpak. A Flatpak needs permission to run
commands outside its sandbox.

## Rules of the project

- Keep the differences with Guake small, so its updates can still be merged. What is only for a
  system goes in its own module, behind a condition.
- Everything new needs tests, and has to pass on macOS and Linux.
- Improvements that are also good for Guake can be proposed there.
