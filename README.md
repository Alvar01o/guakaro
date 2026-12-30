<img src="docs/images/logo.png" width="112" alt="A cat whose tail is a terminal prompt">

# Guakaro

**A drop-down terminal for macOS.** Press a key and your terminal slides in over whatever you are
doing. Press it again and you are back in the app you came from.

[Website](https://alvar01o.github.io/guakaro/) ·
[Install](#install) ·
[Shortcuts](#shortcuts) ·
[Projects](#projects) ·
[Contributing](CONTRIBUTING.md) ·
[Releases](https://github.com/Alvar01o/guakaro/releases)

![Guakaro slides in over the desktop when a key is pressed](docs/images/guakaro.gif)

Guakaro is a macOS port of [Guake](https://github.com/Guake/guake), the drop-down terminal for
GNOME. It is an independent project, not affiliated with or endorsed by the Guake team.

> [!NOTE]
> This is an early version. It has only been tested on macOS 26 with Apple Silicon.

## Features

- **Slides in** from the edge of the screen. Drag its border to change the height.
- **Global shortcut**, without asking for the Accessibility or Input Monitoring permissions.
- **Gives the focus back** to the previous app when it hides.
- **Tabs and split panes**, restored the next time you open it.
- **Works on every space**, with adjustable size, position and monitor.
- **Mac shortcuts**: <kbd>⌘T</kbd>, <kbd>⌘D</kbd>, <kbd>⌘W</kbd>, <kbd>⌘C</kbd>, <kbd>⌘V</kbd>…
- **Your style**: dozens of color palettes, transparency, background image and fonts.
- **Follows the dark mode** of the system.
- **Projects**: open the tabs, panes and commands of a repository with [`guakaro .`](#projects).
- **Scriptable** from the command line.

![The appearance preferences](docs/images/preferences.png)

## Requirements

| | |
| --- | --- |
| macOS | 26 (Tahoe) is the only version tested so far |
| Processor | Apple Silicon. Intel has not been tested |
| [Homebrew](https://brew.sh) | Installs Guakaro along with GTK 3, VTE, PyGObject and Python |
| Disk space | About 1 GB, mostly for the Homebrew packages |

Reports from other versions of macOS and from Intel Macs are very welcome.

## Install

```sh
brew install alvar01o/tap/guakaro
guakaro
```

`guakaro` starts the app in the background, shows the terminal and gives you the prompt back. The
first time, a window helps you to choose the shortcut and whether to open Guakaro when you log in.

After that, press the shortcut or run `guakaro` again to show or hide the terminal. Guakaro has no
Dock icon: look for the cat in the menu bar.

### Update

```sh
brew upgrade guakaro
```

Then quit Guakaro with <kbd>⌘Q</kbd> and open it again.

### Uninstall

Turn off **Start Guakaro at login**, quit Guakaro and run:

```sh
brew uninstall guakaro
brew autoremove
```

Your settings stay in `~/.config/guakaro` and `~/Library/Application Support/Guakaro`. Remove both
if you do not want them.

### From the source code

See the [contributing guide](CONTRIBUTING.md#set-up-the-project).

## Shortcuts

Press <kbd>F12</kbd>, or the shortcut you chose, to show or hide the terminal. On most Mac keyboards
that is <kbd>fn</kbd>+<kbd>F12</kbd>. Every shortcut can be changed in the preferences.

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

The `guakaro` command controls the running instance:

```sh
guakaro                          # Show or hide the terminal
guakaro -n ~/projects            # Open a tab in a directory
guakaro -e "npm run dev"         # Run a command in a new tab
guakaro .                        # Open the project in this directory, or a tab if there is none
guakaro -r "server"              # Rename the tab it runs in
guakaro --split-vertical 50      # Split the current pane
guakaro --help                   # Everything else
```

## Settings

The settings and the saved tabs are in `~/.config/guakaro`. Use `guakaro --save-preferences FILE`
and `guakaro --restore-preferences FILE` to move them to another Mac.

The window does not slide if **Reduce motion** is on in the accessibility settings of macOS. You can
also turn it off in the preferences, under **Main Window**.

With a background image, the transparency setting controls how much of the image is visible. Remove
the image to see the desktop through the terminal.

## Projects

Add a `.guakaro.yml` file to a repository to open everything you need to work on it:

```yaml
tabs:
  - name: server
    color: green
    directory: web          # Relative to the file
    command: npm run dev
  - name: work
    layout: columns         # Or rows
    panes:
      - git status
      -                     # An empty pane
      - command: npm test
        directory: web
```

Then run `guakaro .` in that folder. If the project is already open, it takes you to its tabs.

The first time, Guakaro shows you the commands and asks before running them, and it asks again if the
file changes. You can also open the tabs without running anything. After restarting Guakaro the tabs
are still there, and `guakaro .` runs their commands again.

| Option | Where | Meaning |
| --- | --- | --- |
| `name` | Tab | Title. By default, the first command or the name of the folder |
| `color` | Tab | Color of the dot next to the title, like `red` or `"#ff8800"` |
| `layout` | Tab | `columns`, side by side, or `rows` |
| `panes` | Tab | Up to 12 panes: a command, nothing, or `command` and `directory` |
| `command` | Tab or pane | A single line to run in the shell |
| `directory` | Tab or pane | Relative to the file or, in a pane, to the folder of its tab |

## Known limitations

- There is no self-contained app to download yet.
- It has not been tested with several monitors.
- Separate tabs for each space are not available.
- Notifications are shown on behalf of Script Editor.
- It is only meant for macOS. Use [Guake](https://github.com/Guake/guake) on Linux.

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
