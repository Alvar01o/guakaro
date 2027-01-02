The first Linux package of Guakaro, for Ubuntu 22.04 and 24.04 (and Debian with GNOME or any desktop
with GTK 3). It installs next to Guake without touching it: its own command (`guakaro`), settings
(`~/.config/guakaro`) and D-Bus name.

## Install

Download `guakaro_0.6.0_all.deb` below and run:

```sh
sudo apt install ./guakaro_0.6.0_all.deb
guakaro
```

`apt` brings the GTK, VTE and Python libraries that it needs. To remove it: `sudo apt remove guakaro`.
Check the file with `sha256sum -c SHA256SUMS`.

## What it has

- **What each terminal is connected to.** A bar at the bottom with the AWS profile, the Kubernetes
  context, the git branch (with the short hash of its last commit) and the SSH host, and a red line
  and a red dot on the tab when a name looks like production. It only reads local files: it never
  runs `aws`, `kubectl` or `git`, and never opens a connection.
- **The running command, when you scroll up.** A strip over each panel with the command and its time,
  without changing the size of any terminal. Click it to go back to the end.
- **Rounded tabs** and opaque bars, so the window stays readable with transparency.
- **Move between splits** with <kbd>Ctrl</kbd>+arrows. With no neighbor the key goes to the shell.
- **A prompt only for Guakaro** (`terminal-prompt`), without editing `~/.bashrc`.
- Everything that the Mac version has: themes, saved commands, recordings, projects, highlighted words.

## Notes

- The Linux version is a test version, tried on Ubuntu with GNOME on X11. Wayland is not tested.
- The version for the Mac is not changed by this release. It is published apart, with Homebrew.
- The package is unsigned and there is no apt repository yet, so it is not updated by `apt upgrade`:
  download the new `.deb` to update.
