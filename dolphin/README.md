# Yoru Dolphin

Yoru Dolphin adds opaque, resizable Places and Information panels, rose section headings, a navy file view and Yoru Line toolbar icons. The panels keep Dolphin’s own shortcuts, context menus and device controls.

![Dolphin with the Yoru theme applied to sample folders](../docs/images/yoru-dolphin.png)

## Install

Use a Plasma 6 session with Dolphin, Breeze, Python 3, Bash, a C++20 compiler, pkg-config, Qt 6 development tools including moc, KDE Frameworks 6 KIO development headers and the KConfig command-line tools. On Arch the main packages are `dolphin breeze gcc pkgconf qt6-base kio kconfig python`. On Fedora use the corresponding development packages including `gcc-c++ qt6-qtbase-devel kf6-kio-devel pkgconf-pkg-config`.

From the repository root, run the following as your desktop user.

```sh
./dolphin/install.py --dry-run
./dolphin/install.py
```

For a full dotfiles installation including the Yoru Line icons, use `./install.sh --dolphin` instead. To install only the icons alongside the standalone theme, copy [Yoru-Line](../icons/Yoru-Line/) to `~/.local/share/icons/`. Choose **Yoru Line** in **System Settings → Colors & Themes → Icons**. The installer leaves your global icon selection alone.

Reopen Dolphin after installation. If the installer added a Qt plugin search path, sign out and back in first. Press **F9** to show Places and **F11** to show Information. Drag either separator to resize a panel. The theme keeps existing folder zoom, bookmarks, open tabs, hidden-file preferences, window geometry and desktop effects.

## What gets installed

| File | Purpose |
| --- | --- |
| `~/.local/lib/qt6/plugins/styles/YoruPlaces.so` | Native Qt style compiled from [places.cpp](places.cpp) and [yoru.json](yoru.json) |
| `~/.local/share/color-schemes/YoruDolphin.colors` | Dolphin color scheme |
| `~/.local/share/kxmlgui5/dolphin/dolphinui.rc` | Main toolbar and menu icon choices |
| `~/.local/share/yoru-dolphin/` | Source, rebuild script and notes |
| `~/.config/dolphinrc` | Only the widget style, color scheme and two Places icon settings |
| `~/.config/environment.d/90-yoru-dolphin.conf` | User Qt plugin search path if missing |

The data, configuration and state locations respect XDG directories. The plugin directory stays under the home folder. Run `./dolphin/install.py` again after a Qt or KDE upgrade. A rebuild replaces the plugin atomically. The installer stops if it finds local edits to previously installed theme files.

## Restore

```sh
./dolphin/install.py --remove
```

This restores the original files and settings recorded in `~/.local/state/yoru-dolphin/` on the first install. Files or settings edited later are kept. Reopen Dolphin afterwards. If you were already using a manually installed version, removal returns to that version. Use `./uninstall.sh --dolphin` to include this step when uninstalling the other dotfiles.

## Development

Run `./dolphin/build.sh /tmp/yoru-build` to build into a separate directory. The output is `styles/YoruPlaces.so` inside that directory. The source uses Qt’s Breeze proxy style and keeps KDE’s original Places delegate for input and device operations. The toolbar layout targets Dolphin 26.12. Check the toolbar after major upgrades because KDE may migrate older XML layouts.
