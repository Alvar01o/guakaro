# Guakaro on Linux: plan

Status: step 1 is done and Guakaro has been tried on Ubuntu with GNOME on X11 (see step 2). The
packaging (`make install`, `.deb`...) has not been tried.

The goal is a test version that can be installed next to Guake, without touching its settings, its
tabs or its shortcut. Packages come later.

## Next to Guake

Guakaro uses its own names, so it does not mix with a Guake that is installed:

- Settings in `~/.config/guakaro/settings.ini`, not in dconf. Tabs and commands in `~/.config/guakaro`.
- Recordings in `~/.local/share/guakaro/recordings`.
- D-Bus name `org.guakaro.RemoteControl`. Commands `guakaro` and `guakaro-toggle`.
- Installed files in `share/guakaro` (own schema folder, `guakaro.desktop`, `guakaro.mo`).
- The Python package is still called `guake`, to keep the merges with Guake easy. Because of that,
  do not install it in the system: use a virtual environment with `pip install --editable .`.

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
.venv/bin/pip install --editable . --config-settings editable_mode=compat
GSETTINGS_BACKEND=memory XDG_CONFIG_HOME=$(mktemp -d) \
    xvfb-run -a dbus-run-session -- .venv/bin/python -m pytest guake
```

### Moving between splits

<kbd>Ctrl</kbd>+arrows move the focus to the terminal next to the current one, also up and down. If
there is nothing in that direction the key goes to the shell, so that <kbd>Ctrl</kbd>+<kbd>←</kbd> and
<kbd>Ctrl</kbd>+<kbd>→</kbd> still jump over words in a tab without splits. The shortcuts
(`focus-terminal-*`) can be changed in the preferences. On the Mac they stay at <kbd>⌃⌥</kbd>+arrows,
because <kbd>⌃</kbd>+arrows belong to Mission Control.

### If Guake is installed

The virtual environment sees the packages of the system. Without `editable_mode=compat`, `import guake`
finds the package of the installed Guake before this one, and `guakaro` would run Guake: its commands
would reach the Guake that is open (it happened while testing, and `--quit` closed it). Check with
`.venv/bin/python -c "import guake; print(guake.__file__)"` from another folder.

To try it, use its own D-Bus session, so that nothing can reach the real Guake:
`dbus-run-session -- bash -c '.venv/bin/guakaro & sleep 5; .venv/bin/guakaro --show'`.

## Steps

### 1. Its own identity (done)

Done: settings, saved tabs and commands, recordings, D-Bus, commands, name in the interface (`guake/naming.py`,
used on both systems), icon and desktop files, installed files.

Left: the Python package, the metainfo texts and the translations of the `.desktop` files still say Guake.
The settings use the key file of the Mac (`guake/macos/settings.py`), which works the same on Linux.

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
