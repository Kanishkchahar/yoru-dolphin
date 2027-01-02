# Yoru Dolphin

Midnight Lavender for KDE Dolphin on Plasma 6. Rounded panes, a quieter sidebar and a lavender outline make the active folder easy to spot in split view.

![Dolphin showing the Midnight Lavender theme with Places and Information](docs/images/yoru-dolphin.png)

[Install](#install) · [Yoru Settings](#yoru-settings) · [Optional tools](dolphin/README.md#optional-tools) · [Gallery and guide](dolphin/README.md) · [Roadmap](dolphin/TODO.md) · [Changes](CHANGELOG.md)

## Install

[Download v1.1.0](https://github.com/Kanishkchahar/yoru-dolphin/releases/tag/v1.1.0) or clone the stable tag below. For the release archive, download the matching `.sha256` file and run `sha256sum -c yoru-dolphin-1.1.0.tar.gz.sha256` before extracting.

Use a regular desktop account with Dolphin, Breeze, Python 3, a C++20 compiler and the Qt 6 and KDE Frameworks 6 development packages. Check the [Arch and Fedora dependencies](dolphin/README.md#install) first.

```sh
git clone --branch v1.1.0 https://github.com/Kanishkchahar/yoru-dolphin.git
cd yoru-dolphin
./install.sh --dry-run
./install.sh
```

Reopen Dolphin. If the installer adds a Qt plugin path, sign out and back in. **F9** shows Places, **F11** shows Information and **F3** toggles split view.

The installer keeps your bookmarks, zoom, thumbnail choices and desktop layout. For the pastel icons in the screenshot, select [Yoru Line](https://github.com/Kanishkchahar/yoru-dotfiles#yoru-line). The theme also works with your existing icons.

### Installing from a development checkout

Run `./install.sh --deps --dry-run` to preview the Arch or Fedora packages and
`./install.sh --deps` to install them. Then run `./install.sh` as your desktop user.
The default installer builds this checkout locally. For a verified archive or
offline installation, see the [pinned release launcher](release/README.md).

When Yoru Line is installed in your account, the local installer also supplies
its missing Dolphin launcher icons. It leaves existing icons and your global
theme selection alone. Use `./settings.sh` and `./uninstall.sh` here to manage
the installation, including an earlier installation made through the dotfiles.

## Yoru Settings

![Yoru Settings showing the live layout preview, color controls and spacing sliders](docs/images/yoru-settings.png)

With PySide6 installed, run `./settings.sh`. Choose an accent and a dark background, adjust panel corners and gaps, and preview the layout before applying. The **Optional tools** tab controls all five extras.

**Apply changes** builds the theme for your account. Reopen Dolphin to see the result. **Restore defaults** previews Midnight Lavender, 128px icons and thumbnails, and all extras off. Theme changes wait until you apply them.

In **Profiles & updates**, preview Midnight Lavender, Sea Glass, Rosewood or Slate. Export the current settings to JSON or import a profile for review. GitHub release checks are optional and never install an update.

### Optional tools

Run `./install.sh --features preview,menu` for Spacebar previews and the Yoru Tools context menu. Use the arrow keys to browse adjacent files. Select two local files to use **Yoru Tools → Compare in VS Code** when the `code` command is available. With Qt Multimedia Widgets, you can play audio and video in the preview.

Add project bookmarks, Git status, badges and folder size charts with `./install.sh --features all` after installing the [extra dependencies](dolphin/README.md#optional-tools). Each explicit feature list replaces the previous one. Use `--features none` to turn them all off.

![Dolphin with a project star in the toolbar and Git status in the bottom bar](docs/images/yoru-projects.png)

Click the toolbar star to pin a folder. Click the branch in the full-width status bar to open the repository or a developer tool. With PySide6 installed, right-click a folder to review duplicates or pick a color in **Yoru Tools**. Right-click an image to crop and rotate a clean copy, or a video to convert it with FFmpeg.

## Update or remove

To update a tagged checkout, run `git fetch --tags`, switch to the desired release with `git switch --detach <tag>` and run `./install.sh`. For a checkout on `main`, use `git pull --ff-only` and `./install.sh`. Rebuild after Qt or KDE upgrades. If you installed Yoru Dolphin through [yoru-dotfiles](https://github.com/Kanishkchahar/yoru-dotfiles), the standalone installer reuses the same backup record. You can switch without uninstalling.

Run `./uninstall.sh --dry-run` to preview removal and `./uninstall.sh` to restore the original settings. Later edits are preserved. [See all managed files](dolphin/README.md#what-gets-installed).

## Development

The style, installer and icon generator are in [dolphin/](dolphin/). Run `python3 -m unittest discover -s tests -v` as a regular user. Tests use temporary homes and skip components whose development tools are missing. To compile without installing, run `./dolphin/build.sh build`.

This project preserves the Dolphin-specific history from [yoru-dotfiles](https://github.com/Kanishkchahar/yoru-dotfiles/commit/3a4db4c). Commit IDs changed when unrelated files were filtered out. The color scheme retains its KDE copyright and license notices. The toolbar layout is based on KDE Dolphin 26.12.
