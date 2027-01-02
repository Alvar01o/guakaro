# Guakaro on Linux: plan

Status: Guakaro has been tried on Ubuntu with GNOME on X11, and there is a `.deb` for Ubuntu 22.04
and 24.04 (see "Install the package"). There is no apt repository, Flatpak or AUR package yet.

The goal is a test version that can be installed next to Guake, without touching its settings, its
tabs or its shortcut.

## Install the package

Download `guakaro_VERSION_all.deb` from the
[releases](https://github.com/Alvar01o/guakaro/releases?q=linux) that are *for Linux*, and:

```sh
sha256sum -c SHA256SUMS     # optional, the file is in the same release
sudo apt install ./guakaro_VERSION_all.deb
guakaro
```

`apt` installs what it needs. The package has only Python code, so it is the same file for every
Ubuntu and Debian; it has no signature and there is no apt repository yet, so to update it download
the new file. To remove it: `sudo apt remove guakaro` (the settings in `~/.config/guakaro` stay).

The files are in `/usr/bin/guakaro*`, `/usr/share/guakaro` and `/usr/lib/guakaro`. The Python package
is still called `guake`, so it goes in its own folder, `/usr/lib/guakaro`, and the two commands add
it to the path. That is why it can be installed with the `guake` package of the distribution.

### Build the package

```sh
sudo apt-get install python3-pip python3-setuptools python3-wheel gettext libglib2.0-bin make dpkg-dev
scripts/linux/make-deb.sh 0.6.0 dist       # dist/guakaro_0.6.0_all.deb
```

`scripts/linux/test-deb.sh FILE.deb with-guake` tries it in a clean Ubuntu (run it as root in a
container, for example `docker run --rm -v "$PWD":/repo:ro -v "$PWD/dist":/deb:ro ubuntu:24.04 sh -c
'cp -a /repo /tmp/repo && /tmp/repo/scripts/linux/test-deb.sh /deb/*.deb with-guake'`): it installs
the package next to the `guake` one, checks that Guake does not change, runs the simulations of the
context bar and of the running command on a virtual display, and removes it.

### Publish a version

The workflow `.github/workflows/linux-deb.yml` does it when a tag `linux-vX.Y.Z` is pushed: it builds
the `.deb`, tries it in Ubuntu 22.04 and 24.04 and creates a release (not marked as the latest one,
so it does not replace the one of the Mac) with the file and `SHA256SUMS`. The text of the release is
`docs/release-notes/linux-X.Y.Z.md`, which has to exist. The tags `linux-v*` do not change the
version of anything else: `setup.py` only reads the tags `v*`.

## Next to Guake

Guakaro uses its own names, so it does not mix with a Guake that is installed:

- Settings in `~/.config/guakaro/settings.ini`, not in dconf. Tabs and commands in `~/.config/guakaro`.
- Recordings in `~/.local/share/guakaro/recordings`.
- D-Bus name `org.guakaro.RemoteControl`. Commands `guakaro` and `guakaro-toggle`.
- Installed files in `share/guakaro` (own schema folder, `guakaro.desktop`, `guakaro.mo`).
- The Python package is still called `guake`, to keep the merges with Guake easy. Because of that,
  the `.deb` puts it in `/usr/lib/guakaro`, and from the source code use a virtual environment with
  `pip install --editable .`, not a system install.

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

### Rounded tabs

The bar with the tabs has rounded tabs over a soft gray background, the same one of the context bar
below it. It is on by default and the preferences have a switch (`modern-tabs`) to go back to the
tabs of the theme of the system. It is not on the Mac yet.

### What each terminal is connected to

Each terminal gets a red line on top, and its tab a red dot, when its AWS profile, Kubernetes context or SSH host has `prod`,
`production` or `prd` in its name, and a bar at the bottom with one chip for each shows the AWS profile, Kubernetes context,
git branch (with the short hash of its last commit, like `main - 1a2b3c4`) and SSH host of the terminal that has the focus. It is on by default, can be turned off in
the preferences (`context-bar`), and the words that mean production are in
`context-production-patterns` (for example `['prod', 'live', 'eks-*-1']`). It is not on the Mac yet.

It is meant to be safe to use near production systems, so it only reads local files: it never runs
`aws`, `kubectl`, `git` or anything else and never opens a connection. Of the kubeconfig it reads a
single line, `current-context`, and never the tokens. It only shows names. Limits: the AWS profile
is the one that the shell started with, an `export AWS_PROFILE=...` made later is not seen, and
the Kubernetes context is the one of the file, as `kubectl config use-context` leaves it.

To try it without touching anything real, see `scripts/simulate-context.sh`.

### The running command, when you scroll up

While a command runs for more than 3 seconds and the output of a terminal is scrolled up, a strip
floats at the top of that panel with the command and its time. Clicking it goes to the end of the
output. When the command ends it stays 10 seconds in green with `finished`. Each panel of a split has
its own, and as the strips float over the window the terminals never change their size. It is on by
default (`sticky-command`). It works out what is running from the processes of the terminal, so it
does not know the exit code, and the arguments of the command are shown as they are.

To try it with harmless commands, see `scripts/simulate-running.sh`.

### A prompt only for Guakaro

`terminal-prompt` (empty by default) sets the prompt of the bash terminals that Guakaro opens, and
`terminal-prompt-color` its ANSI color (`92` is bright green). It is set with a `PROMPT_COMMAND`, so
`~/.bashrc` is not edited and the other terminals of the system do not change. The title of the tab
keeps showing `user@host: directory`, because the prompt also sends it. Example, in
`~/.config/guakaro/settings.ini`: `terminal-prompt='#>:'`.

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
