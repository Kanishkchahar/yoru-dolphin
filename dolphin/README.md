# Yoru Dolphin

Yoru Dolphin pairs a dark violet file view with two borderless, opaque panels. Places uses small uppercase headings and a soft violet highlight for the current folder. Information scales the preview with the panel height and aligns file details in two columns beneath the filename. Both panels keep Dolphin’s own shortcuts, context menus and device controls.

![Dolphin with the Yoru theme applied to sample folders](../docs/images/yoru-dolphin.png)

In Icons view, a lavender mark above the focused icon leaves room for long filenames. Details view uses an outline around the focused row. Both views use a soft violet fill for selected items. Rounded menus keep the native shortcuts, check marks and submenu arrows. The slim scrollbar keeps Breeze’s full drag area.

The toolbar uses borderless lavender breadcrumbs. Press **Ctrl+L** to edit the path in a focused text field. With Yoru Line selected, Dolphin uses lavender folders, matching Places symbols and toolbar icons. Favorites, Network and locked folders have distinct emblems, and a lifted lid shows when Trash contains files. Video files without thumbnails use a lavender play icon. If you use another icon theme, Dolphin keeps that theme.

KDE generates folder collages separately using the desktop icon theme. For plain lavender folders, uncheck **Folders** in Dolphin’s **Previews** settings. Leave the image formats checked to keep previews of individual pictures. The installer preserves your preview choices.

Folders that explicitly request `folder-blue` also appear lavender in Dolphin. Their saved icon settings stay intact. When no preview is available, TXT, DOCX and PDF files use mint, periwinkle and rose page icons.

![Dolphin showing lavender folders with mint TXT, periwinkle DOCX and rose PDF icons](../docs/images/yoru-documents.png)

Source files, scripts, packages, certificates and archives use the same folded pages, each with a symbol and a short label. The set also covers common configuration files, spreadsheets, presentations, images, audio and fonts. Dolphin shows available thumbnails first. KDE chooses icons by file type, so a file identified as plain text, such as `.gitignore`, uses TXT. Other types inherit icons from Yoru Line and its fallback themes.

![Dolphin showing pastel icons for XML, APK, shell, Python, YAML, JSON, HTML, P12, C++, Markdown, ZIP and CSS files](../docs/images/yoru-formats.png)

### Project folders and layout

With Yoru Line, local folders named `src`, `.git`, `build` and `node_modules` get small code, branch, hammer and package badges. The overlay plugin uses Dolphin’s cached folder information. It skips symlinks and leaves the folders and their contents untouched.

![Dolphin with both panels, 128px icons, project folder badges and a full-width status bar](../docs/images/yoru-layout.png)

## Install

Use a Plasma 6 session with Dolphin, Breeze, Python 3, Bash, a C++20 compiler, pkg-config, Qt 6 development tools including moc and rcc, KDE Frameworks 6 KIO development headers and the KConfig command-line tools. On Arch the main packages are `dolphin breeze gcc pkgconf qt6-base kio kconfig python`. On Fedora use the corresponding development packages including `gcc-c++ qt6-qtbase-devel kf6-kio-devel pkgconf-pkg-config`.

From the repository root, run the following as your desktop user.

```sh
./dolphin/install.py --dry-run
./dolphin/install.py
```

Run `./install.sh --all` for all dotfiles, automatic Yoru Line icon selection and this theme. The main installer offers to install build dependencies. Use `./install.sh --dolphin` for the dotfiles and Dolphin theme with your current global icon selection. The standalone command above only affects Dolphin.

To use the layout pictured above, run `./dolphin/install.py --layout`. This sets Icons view to 128px with previews on or off and shows a full-width status bar with free space. It works on new and existing installs. Without this option the installer keeps your zoom and status bar preferences. You can adjust the zoom afterwards. Rebuilds preserve those changes.

Reopen Dolphin after installation. If the installer added a Qt plugin search path, sign out and back in first. Press **F9** to show Places and **F11** to show Information. Drag either separator to resize a panel. The theme keeps existing bookmarks, open tabs, hidden-file preferences, window geometry and desktop effects.

## What gets installed

| File | Purpose |
| --- | --- |
| `~/.local/lib/qt6/plugins/styles/YoruPlaces.so` | Native Qt style compiled from [places.cpp](places.cpp), [yoru.json](yoru.json) and [icons.py](icons.py) |
| `~/.local/lib/qt6/plugins/kf6/overlayicon/YoruOverlays.so` | Project folder badges from [overlays.cpp](overlays.cpp) |
| `~/.local/share/color-schemes/YoruDolphin.colors` | Dolphin color scheme |
| `~/.local/share/kxmlgui5/dolphin/dolphinui.rc` | Main toolbar and menu icon choices |
| `~/.local/share/yoru-dolphin/` | Source, rebuild script and notes |
| `~/.config/dolphinrc` | Widget style, color scheme, two Places icon settings and optional Icons view sizes and status bar mode |
| `~/.config/environment.d/90-yoru-dolphin.conf` | User Qt plugin search path if missing |

The data, configuration and state locations respect XDG directories. The plugin directory stays under the home folder. Run `./dolphin/install.py` again after a Qt or KDE upgrade. A rebuild replaces the plugin atomically. The installer stops if it finds local edits to previously installed theme files.

## Restore

```sh
./dolphin/install.py --remove
```

This restores the original files and settings recorded in `~/.local/state/yoru-dolphin/` on the first install. Files or settings edited later are kept. Reopen Dolphin afterwards. If you were already using a manually installed version, removal returns to that version. After `--all`, the main uninstaller includes this step automatically for a new Dolphin installation. Use `./uninstall.sh --dolphin` to include an independently installed theme.

## Development

[icons.py](icons.py) generates the shared folder, Trash and file artwork. Run `python3 dolphin/icons.py --desktop icons/Yoru-Line` from the repository root after changing these designs. Commit the updated SVG files with the generator. Run `./install.sh --icons-only` to refresh the desktop and `./dolphin/install.py` to rebuild Dolphin’s embedded copy.

Run `./dolphin/build.sh /tmp/yoru-build` to build into a separate directory. The outputs are `styles/YoruPlaces.so` and `kf6/overlayicon/YoruOverlays.so` inside that directory. The source uses Qt’s Breeze proxy style and keeps KDE’s original Places delegate for input and device operations. The toolbar layout targets Dolphin 26.12. Check the toolbar after major upgrades because KDE may migrate older XML layouts.
