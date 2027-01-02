<img src="docs/images/logo.png" width="112" alt="A cat whose tail is a terminal prompt">

# Guakaro: drop-down terminal for Mac and Linux

**A Quake-style drop-down terminal for macOS, ported from Guake, with a test version for Linux.** Press a key and your terminal slides
in over whatever you are doing. Press it again and you are back in the app you came from.

[Website](https://alvar01o.github.io/guakaro/) ·
[Install](#install) ·
[Linux](#linux) ·
[Shortcuts](#shortcuts) ·
[Themes](#themes) ·
[Projects](#projects) ·
[Contributing](CONTRIBUTING.md) ·
[Releases](https://github.com/Alvar01o/guakaro/releases)

![Guakaro slides in over the desktop when a key is pressed](docs/images/guakaro.gif)

[Guake](https://github.com/Guake/guake), the drop-down terminal for GNOME, has no version for the Mac.
Guakaro is [Guake for Mac](https://alvar01o.github.io/guakaro/guake-for-mac.html): an independent
port, not affiliated with or endorsed by the Guake team. It also runs on Linux, next to Guake
without touching it (see [Linux](#linux)).

> [!NOTE]
> This is an early version. On the Mac it has only been tested on macOS 26 with Apple Silicon. The
> Linux version is a test version: it has been tried on Ubuntu with GNOME on X11, and it has a
> [`.deb` to download](#linux).

## Features

- **Slides in** from the edge of the screen. Drag its border to change the height.
- **Global shortcut**, without asking for the Accessibility or Input Monitoring permissions.
- **Gives the focus back** to the previous app when it hides.
- **Tabs and split panes**, restored the next time you open it.
- **Works on every space**, with adjustable size, position and monitor.
- **Mac shortcuts**: <kbd>⌘T</kbd>, <kbd>⌘D</kbd>, <kbd>⌘W</kbd>, <kbd>⌘C</kbd>, <kbd>⌘V</kbd>…
- **Themes you can read**: [34 modern ones](#themes), such as Tokyo Night, Catppuccin or Rose Pine,
  with a live preview. Transparency, background image and fonts too.
- **Tells you when a long command ends**, if you are doing something else.
- **Asks before pasting several lines** into a shell, so nothing runs by accident.
- **Saved commands**: find one and run it with [<kbd>⇧⌘P</kbd>](#saved-commands).
- **Highlights words** such as ERROR in the output.
- **Records what the terminals show**, [one or all of them](#recordings), to find an error that is
  no longer on the screen.
- **Copies from a server** to the clipboard of your Mac, [if you allow it](#copy-from-a-server).
- **Follows the dark mode** of the system.
- **Projects**: open the tabs, panes and commands of a repository with [`guakaro .`](#projects).
- **Scriptable** from the command line.

![The appearance preferences](docs/images/preferences.png)

## Requirements on the Mac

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

## Linux

Download the `.deb` from the [releases](https://github.com/Alvar01o/guakaro/releases?q=linux) (the
ones called *for Linux*) and install it. `apt` brings what it needs (GTK 3, VTE, PyGObject and
Keybinder, the same packages as Guake):

```sh
sudo apt install ./guakaro_0.6.0_all.deb
guakaro
```

It is built for Ubuntu 22.04 and 24.04, and tried in both. To remove it: `sudo apt remove guakaro`.
It is a test version: it has been used on Ubuntu with GNOME on X11, and the package is unsigned and
is not in an apt repository yet, so it does not update with `apt upgrade`.

Guakaro uses its own names, so it can be installed next to Guake (the package of the distribution is
not touched): the commands are `guakaro` and `guakaro-toggle`, the settings are in
`~/.config/guakaro/settings.ini` (not in dconf) and the D-Bus name is `org.guakaro.RemoteControl`.
To work on the code, use a virtual environment instead; [docs/linux.md](docs/linux.md) has the
packages, the commands and what has been tried.

On Linux it has a few things more than on the Mac, which the Mac version will get later:

- **What each terminal is connected to.** A bar with the AWS profile, the Kubernetes context, the git
  branch with the short hash of its last commit and the SSH host, and a red line on the terminal and
  a red dot on its tab when a name looks like production. It only reads local files and never runs
  `aws`, `kubectl` or `git`.
- **The running command.** While a command runs and you scroll up in its output, a strip over the
  panel shows the command and its time. Click it to go to the end.
- **Rounded tabs** and a **prompt only for Guakaro** (`terminal-prompt`, without editing `~/.bashrc`).
- **<kbd>Ctrl</kbd>+arrows** move between split panes.

The global shortcut works on X11. On Wayland it has to be set in the desktop, with
`guakaro-toggle` as the command, and it has not been tested yet.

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
| <kbd>⇧⌘P</kbd> | Saved commands |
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

The background image has its own opacity, apart from the transparency of the window.

### Long commands

When a command takes over 10 seconds and you are not looking at its terminal, a notification tells
you that it has finished. It works with any shell and there is nothing to set up. It does not know if
the command failed.

### Paste several lines

If you paste several lines and a shell could run them, Guakaro shows them and asks first. It does not
ask inside other programs, such as vim. When you paste a single line, its line break is removed, so
you can read the command before running it.

Turn it off in **Preferences → General → Ask before pasting several lines**.

### Saved commands

Press <kbd>⇧⌘P</kbd> and type part of the name or of the command. <kbd>↩</kbd> runs it, and
<kbd>⇧↩</kbd> only writes it, so that you can change it first. You can add, edit and delete commands
in the same window, or select one in the terminal and choose **Save as command...** in its menu.

They are in `~/.config/guakaro/custom_command.json`, in the same format as the custom commands of
Guake, so you can bring yours.

### Highlight words

Turn on **Highlight words in the terminal** in **Preferences → Appearance** to mark words such as
`error` or `warning` with a color. You choose the words for red, yellow and green. They are only
marked on the screen: what the programs write does not change.

### Recordings

Right click on a terminal and choose **Record to a file...** to save what it shows from then on. The
file has plain text, without the codes of the colors, and it leaves out programs that take up the
whole screen, such as vim.

To record every terminal without having to remember it, turn on **Record all the terminals** in
**Preferences → General**. It is off by default. Each terminal has its own file, named with the date
and the time, and **Open recordings** in the menu of the terminal takes you to them.

- The recordings are deleted after 7 days, and the oldest ones before that if they take over 1 GB.
  Rename the ones you want to keep, or move them to another folder.
- **Stop recording** in the menu stops only that terminal, and **Resume recording** starts it again.
- They stay in `~/Library/Application Support/Guakaro/Recordings`, and nothing is sent anywhere.

Only your user can read the recordings, but they have everything that is shown, also a password or a
key if a command shows it. Check them before you share them.

### Copy from a server

Turn on **Let programs copy to the clipboard** in **Preferences → General**, and what you copy in vim
or tmux on a server will be in the clipboard of your Mac. It works in the tabs that you open after
that, with the programs which support OSC 52.

It is off by default, because any program that writes in the terminal could replace what you have
copied. No program can read your clipboard with it.

## Themes

Choose one in **Preferences → Appearance**. The terminal changes while you move through the list, and
<kbd>Esc</kbd> goes back to the one you had. You can then change any of its colors.

| Collection | Themes |
| --- | --- |
| Cool | Catppuccin Macchiato and Mocha, Duskfox, Iceberg Dark, Kanagawa Wave, Night Owl, Nightfox, Poimandres, Rose Pine, Rose Pine Moon, Tokyo Night, Tokyo Night Storm |
| Neutral | Ayu Dark, Carbonfox, GitHub Dark, GitHub Dark Dimmed, Horizon, Moonfly, One Dark Pro, Snazzy |
| Natural | Everblush, Everforest Dark, Flexoki Dark, Gruvbox Material, Terafox |
| Light | Catppuccin Latte, Flexoki Light, GitHub Light, Gruvbox Light, Iceberg Light, Kanagawa Lotus, One Half Light, Rose Pine Dawn, Tokyo Night Day |

They are not there just for their looks. The tests check that the text has enough contrast, that every
color can be read, and that red and green are different enough to tell an error from a success. The
palettes of Guake are also there, under **Classic**.

From the command line: `guakaro --change-palette "Tokyo Night"`.

The colors come from [iTerm2 Color Schemes](https://github.com/mbadolato/iTerm2-Color-Schemes), and
each theme belongs to its author.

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
- The Linux version is a test version: only tried on Ubuntu with GNOME on X11, with an unsigned
  `.deb` and no apt repository, and no tests on Wayland.
  [Guake](https://github.com/Guake/guake) is still the safe choice there.
- The new things of the Linux version (the context bar, the strip of the running command, rounded
  tabs and the prompt) are not in the Mac version yet.

## Contributing

Contributions are open: bug reports, ideas, tests on other Macs and Linux desktops, documentation and code. Start with
the [contributing guide](CONTRIBUTING.md). [docs/macos.md](docs/macos.md) and [docs/linux.md](docs/linux.md) explain how the
ports work.

Please report problems with Guakaro [here](https://github.com/Alvar01o/guakaro/issues), not to the
Guake project.

## License and credits

Guakaro is free software under the [GNU General Public License](COPYING), version 2 or later, like
Guake. All the credit for the original work goes to the
[Guake authors](https://github.com/Guake/guake/graphs/contributors), whose commit history is
preserved in this repository. The original README is in [README.guake.rst](README.guake.rst).
