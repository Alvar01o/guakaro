# Contributing to Guakaro

Thank you for helping! You do not need to write code: trying Guakaro on a different Mac and telling
us what happened is one of the most useful things you can do right now.

## Report a bug or suggest an idea

Search the [existing issues](https://github.com/Alvar01o/guakaro/issues) and open a new one if
nobody has mentioned it. For bugs, the template asks for the information we need.

If the problem also happens with Guake on Linux, report it to
[Guake](https://github.com/Guake/guake/issues) instead, so both projects benefit.

## Good places to start

- Test it on an Intel Mac, on another version of macOS or with several monitors.
- Package it as a self-contained and signed app.
- Translate the texts which are new in Guakaro, such as those of the preferences. Spanish is done.
- Notifications under its own name instead of Script Editor.

For big changes, open an issue first so we can agree on the approach.

## Set up the project

You need [Homebrew](https://brew.sh) and the Xcode command line tools (`xcode-select --install`).
Fork the repository and run:

```sh
git clone https://github.com/YOUR_USER/guakaro.git
cd guakaro
make macos-dev        # Install the dependencies
make macos-run V=1    # Run it with the debug log
```

Quit any other running instance first: a second one only shows or hides the first one.

| Command | Use it |
| --- | --- |
| `make macos-build` | After changing the default settings, the translations or `paths.py.in` |
| `make macos-test` | Before sending a change. It opens windows briefly and uses temporary settings |
| `make macos-app` | To create `build/Guakaro.app`, which runs the code in this folder |
| `scripts/macos/make-icons.sh` | After changing the logo in `scripts/macos/icons` |

## Where things go

- Code that only makes sense on macOS goes in `guake/macos`. [docs/macos.md](docs/macos.md)
  describes each module.
- Keep the changes in the other files small, so that updates from Guake can still be merged. Use
  `if IS_MACOS:` instead of removing the Linux code.
- Improvements which are not specific to macOS are better sent to Guake. They will arrive here.

## Send a pull request

1. Create a branch from `main`.
2. Make the change and add a test when possible.
3. Format and check the code:

   ```sh
   .venv/bin/black guake
   .venv/bin/flake8 guake
   make macos-test
   ```

4. Open the pull request. The tests run automatically on macOS and Linux. Explain what changes for
   the user and include a screenshot if it is visible.

By contributing you agree to license your work under the GPL, version 2 or later. Be kind and
assume good intentions: everybody here is a volunteer.
