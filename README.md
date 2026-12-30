# Guakaro

**A drop-down terminal for macOS.** Press a key and your terminal slides in over whatever you are
doing. Press it again and you are back in the app you came from.

[Website](https://alvar01o.github.io/guakaro/) ·
[Install](#install) ·
[Shortcuts](#shortcuts) ·
[Contributing](CONTRIBUTING.md) ·
[Releases](https://github.com/Alvar01o/guakaro/releases)

![Guakaro with three panes over the desktop](docs/images/guakaro.png)

Guakaro is a macOS port of [Guake](https://github.com/Guake/guake), the drop-down terminal for
GNOME. It is an independent project, not affiliated with or endorsed by the Guake team.

> [!NOTE]
> This is an early version. It is installed from the source code, and it has only been tested on
> macOS 26 with Apple Silicon.

## Features

- **Global shortcut**, without asking for the Accessibility or Input Monitoring permissions.
- **Gives the focus back** to the previous app when it hides.
- **Tabs and split panes**, restored the next time you open it.
- **Works on every space**, with adjustable size, position and monitor.
- **Mac shortcuts**: <kbd>⌘T</kbd>, <kbd>⌘D</kbd>, <kbd>⌘W</kbd>, <kbd>⌘C</kbd>, <kbd>⌘V</kbd>…
- **Your style**: dozens of color palettes, transparency, background image and fonts.
- **Follows the dark mode** of the system.
- **Scriptable** from the command line.

![The appearance preferences](docs/images/preferences.png)

## Requirements

| | |
| --- | --- |
| macOS | 26 (Tahoe) is the only version tested so far |
| Processor | Apple Silicon. Intel has not been tested |
| [Homebrew](https://brew.sh) | Installs GTK 3, VTE, PyGObject and Python |
| Xcode command line tools | `xcode-select --install` |
| Disk space | About 1 GB, mostly for the Homebrew packages |

Reports from other versions of macOS and from Intel Macs are very welcome.

## Install

```sh
git clone https://github.com/Alvar01o/guakaro.git
cd guakaro
make macos-dev    # Install the dependencies with Homebrew
make macos-app    # Create build/Guakaro.app
open build/Guakaro.app
```

Guakaro has no Dock icon: look for it in the menu bar. The app runs the code in this folder, so
keep the folder where it is.

To start it when you log in, turn on **Start Guake at login** in the preferences.

### Update

```sh
git pull
make macos-app
```

Then quit Guakaro with <kbd>⌘Q</kbd> and open it again.

### Uninstall

Turn off **Start Guake at login**, quit Guakaro, and remove this folder, `~/.config/guakaro` and
`~/Library/Application Support/Guakaro`. The Homebrew packages can be removed with
`brew uninstall gtk+3 vte3 pygobject3 adwaita-icon-theme gettext && brew autoremove`, unless
something else needs them.

## Shortcuts

Press <kbd>F12</kbd> to show or hide the terminal. On most Mac keyboards that is
<kbd>fn</kbd>+<kbd>F12</kbd>. Every shortcut can be changed in the preferences.

| Shortcut | Action |
| --- | --- |
| <kbd>⌘T</kbd> | New tab |
| <kbd>⇧⌘T</kbd> | New tab in the current directory |
| <kbd>⌘W</kbd> / <kbd>⇧⌘W</kbd> | Close the pane / the tab |
| <kbd>⌘←</kbd> <kbd>⌘→</kbd> or <kbd>⌘1</kbd>…<kbd>⌘9</kbd> | Switch between tabs |
| <kbd>⌘D</kbd> / <kbd>⇧⌘D</kbd> | Split side by side / top and bottom |
| <kbd>⌥⌘</kbd> + arrows | Move between panes |
| <kbd>⌘↑</kbd> <kbd>⌘↓</kbd> | Change the height |
| <kbd>⌘↩</kbd> | Fill the screen |
| <kbd>⌘F</kbd> | Search |
| <kbd>⇧⌘B</kbd> / <kbd>⇧⌘N</kbd> | More / less transparency |
| <kbd>⌘Q</kbd> | Quit |

## Command line

The `guake` command controls the running instance:

```sh
.venv/bin/guake                          # Show or hide the terminal
.venv/bin/guake -n ~/projects            # Open a tab in a directory
.venv/bin/guake -e "npm run dev"         # Run a command in a new tab
.venv/bin/guake --split-vertical 50      # Split the current pane
.venv/bin/guake --help                   # Everything else
```

## Settings

The settings and the saved tabs are in `~/.config/guakaro`. Use `guake --save-preferences FILE` and
`guake --restore-preferences FILE` to move them to another Mac.

With a background image, the transparency setting controls how much of the image is visible. Remove
the image to see the desktop through the terminal.

## Known limitations

- There is no installer or self-contained app yet.
- The interface still says Guake.
- Separate tabs for each space are not available.
- Notifications are shown on behalf of Script Editor.
- The changes have not been tested on Linux. Use [Guake](https://github.com/Guake/guake) there.

## Contributing

Contributions are open: bug reports, ideas, tests on other Macs, documentation and code. Start with
the [contributing guide](CONTRIBUTING.md). [docs/macos.md](docs/macos.md) explains how the port
works.

Please report problems with Guakaro [here](https://github.com/Alvar01o/guakaro/issues), not to the
Guake project.

## License and credits

Guakaro is free software under the [GNU General Public License](COPYING), version 2 or later, like
Guake. All the credit for the original work goes to the
[Guake authors](https://github.com/Guake/guake/graphs/contributors), whose commit history is
preserved in this repository. The original README is in [README.guake.rst](README.guake.rst).
