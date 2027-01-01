# Yoru Dolphin

[Planned features and release checklist](TODO.md)

Yoru Dolphin uses the Midnight Lavender palette. A dark toolbar and narrow gaps frame three rounded panes. The lighter file view stands out against the violet side panels. Drag the gaps to resize the panels or split views. In split view, a lavender outline marks the active pane.

Places marks the current location with a slim lavender bar. Hover and selection transitions follow the Qt style’s animation setting. Information scales the preview with the panel height and separates file details from tags, ratings and comments. Rectangular previews have rounded corners in Information and in Quick Look for images and videos. The file grid uses Dolphin’s native thumbnails.

![Dolphin with the Yoru theme applied to sample folders](../docs/images/yoru-dolphin.png)

In Icons view, a lavender mark above the focused icon leaves room for long filenames. Details view uses an outline around the focused row. Both views use a soft violet fill for selected items. Rounded menus keep the native shortcuts, check marks and submenu arrows. Tooltips and inline renaming use matching dark surfaces. The slim scrollbar keeps Breeze’s full drag area. Empty folders show a lavender illustration above Dolphin’s translated message when space permits.

The toolbar highlights the current folder in lavender. Press **Ctrl+L** to edit the path in a focused text field. The storage bar turns peach at 85% used and rose at 95%.

With Yoru Line selected, Dolphin uses mint for Downloads, blue for Documents and rose for Pictures. Ordinary folders stay lavender and the small Places symbols stay monochrome. Favorites, Network and locked folders have distinct emblems, and a lifted lid shows when Trash contains files. Video files without thumbnails use a lavender play icon. If you use another icon theme, Dolphin keeps that theme.

KDE generates folder collages separately using the desktop icon theme. For plain lavender folders, uncheck **Folders** in Dolphin’s **Previews** settings. Leave the image formats checked to keep previews of individual pictures. The installer preserves your preview choices.

Folders that explicitly request `folder-blue` also appear lavender in Dolphin. Their saved icon settings stay intact. When no preview is available, TXT, DOCX and PDF files use mint, periwinkle and rose page icons.

![Dolphin showing lavender folders with mint TXT, periwinkle DOCX and rose PDF icons](../docs/images/yoru-documents.png)

Source files, scripts, packages, certificates and archives use the same folded pages, each with a symbol and a short label. The set also covers common configuration files, spreadsheets, presentations, images, audio and fonts. Dolphin shows available thumbnails first. KDE chooses icons by file type, so a file identified as plain text, such as `.gitignore`, uses TXT. Other types inherit icons from Yoru Line and its fallback themes.

![Dolphin showing pastel icons for XML, APK, shell, Python, YAML, JSON, HTML, P12, C++, Markdown, ZIP and CSS files](../docs/images/yoru-formats.png)

### Project folders and layout

With Yoru Line, local folders named `src`, `.git`, `build` and `node_modules` get small code, branch, hammer and package badges. The overlay plugin uses Dolphin’s cached folder information. It skips symlinks and leaves the folders and their contents untouched.

![Dolphin with both panels, 128px icons, project folder badges and a full-width status bar](../docs/images/yoru-layout.png)

## Install

Use a Plasma 6 session with Dolphin, Breeze, Python 3, Bash, a C++20 compiler, pkg-config, Qt 6 development tools including moc and rcc, KDE Frameworks 6 KIO and KI18n development headers and the KConfig command-line tools. On Arch the main packages are `dolphin breeze gcc pkgconf qt6-base kio ki18n kconfig python`. On Fedora use the corresponding development packages including `gcc-c++ qt6-qtbase-devel kf6-kio-devel kf6-ki18n-devel pkgconf-pkg-config`.

From the repository root, run the following as your desktop user.

```sh
./dolphin/install.py --dry-run
./dolphin/install.py
```

For the matching desktop and toolbar artwork, install [Yoru Line](https://github.com/Kanishkchahar/yoru-dotfiles#yoru-line) using `./install.sh --icons-only` **in the dotfiles checkout** and select Yoru Line in Plasma. Installing Dolphin alone preserves your global icon theme.

To use the layout pictured above, run `./dolphin/install.py --layout`. This sets Icons view to 128px with previews on or off and shows a full-width status bar with free space. It works on new and existing installs. Without this option the installer keeps your zoom and status bar preferences. You can adjust the zoom afterwards. Rebuilds preserve those changes.

Reopen Dolphin after installation. If the installer added a Qt plugin search path, sign out and back in first. Press **F9** to show Places and **F11** to show Information. Drag either separator to resize a panel. The theme keeps existing bookmarks, open tabs, hidden-file preferences, window geometry and desktop effects.

## Yoru Settings

Install PySide6 for your system Python, then run `python3 dolphin/settings.py` from the checkout. The panel previews the colors, corner radius and panel spacing. Choose a light accent and dark file area for readable labels. Set the transition to 0 ms to turn off the sidebar animation. You can also change icon and thumbnail sizes independently and switch features on the **Optional tools** tab.

**Apply changes** uses the same installer and backups as the terminal commands. Reopen Dolphin after applying. **Restore defaults** selects Midnight Lavender, 128px icons and previews, and turns all five optional tools off. You can close the panel without applying to discard your edits.

### Profiles and updates

![Settings showing the preset menu, import and export controls and optional update checks](../docs/images/yoru-profiles.png)

Select **Preview preset** for Midnight Lavender, Sea Glass, Rosewood or Slate. Presets change appearance alone. **Export settings** saves your current preview, icon and thumbnail sizes and optional tools in a JSON file. **Import settings** previews those values before applying. Files are limited to 16 KiB. Bookmarks, machine paths and update preferences stay local.

**Check for updates** queries the latest stable release on GitHub. Daily checks are off by default. Enabling them saves that preference immediately and checks on opening Settings at most once per day. Follow the release link to update manually. There is no background service.

## Optional tools

![Dolphin displaying Docker, Terraform, Python and Node.js folders and Git file badges](../docs/images/yoru-tools.png)

Fresh installs leave these tools off. To enable all five, install Filelight and the libgit2 development files (`libgit2` on Arch or `libgit2-devel` on Fedora), then run `./dolphin/install.py --features all`. Install PySide6 for the new file dialogs and FFmpeg for video conversion. Reopen Dolphin after each change.

| Feature | How to use it |
| --- | --- |
| `preview` | Select one local file and press **Space**. Use **←** and **→** to preview adjacent files in the same folder, following the visible sort order and filter. Navigation skips folders and stops at either end. **Space** or **Esc** closes the preview and leaves the original selection in place. Text previews show up to 64 KiB. Other formats use KDE thumbnailers. With Qt 6 Multimedia Widgets installed at build time, press Play for audio or video, then drag the timeline to seek in supported files. Volume starts at 70% and changes only this preview. Moving to a different file stops playback. |
| `menu` | Right-click local items and choose **Yoru Tools** to copy full paths. For one item you can also open the Git root, Kitty, VS Code or Neovim in Kitty. Launchers appear when installed. Regular files offer SHA-256, and images can be saved as new PNG, JPG or WebP files when Qt supports the format. Existing files stay intact. Ark supplies Dolphin’s usual Compress and Extract actions. |
| `sizes` | Right-click a local folder and choose **Yoru Tools → Explore Folder Sizes** to open its interactive chart in Filelight. |
| `projects` | With Yoru Line, local folders get a badge for the first detected project type. Detection checks Node.js (`package.json`), Python (`pyproject.toml`, `requirements.txt`, `setup.py`), Docker (Dockerfile or Compose files), then Terraform (`*.tf` or `*.tf.json`). |
| `git` | With Yoru Line, an amber pencil marks modified files, a green check marks staged files, a blue question mark indicates untracked files and a rose exclamation mark flags conflicts. Unstaged edits take priority over staged edits. Clean files stay unmarked. |

### Project bookmarks and Git status

With **projects** enabled, click the toolbar star. Pin or unpin the current folder, or choose **Discover projects here** to add its immediate subfolders to the search. The default roots are `~/Setup` and `~/Projects`. Discovery checks up to 500 visible folders per root and shows up to 40 results. It recognizes the badge markers above plus Git, Go, Rust and CMake projects.

With **git** enabled, use Dolphin’s full-width status bar in a local working tree. The branch button shows modified, staged, untracked and conflicting entries. An untracked directory counts as one entry. The arrows compare against the locally known upstream without fetching. Hover for the full summary in smaller panes. The button hides in very narrow panes. Click it to refresh, go to the repository root or open VS Code, Kitty or GitHub when available.

### Yoru Tools shortcuts

The following actions use PySide6 and a single local selection. The media tools save new `-export` copies beside the source, adding a number when needed. They require a writable filesystem with hard link support.

- **Find Duplicate Files…** scans the selected folder recursively. It groups nonempty files by size and SHA-256, skipping symlinks, repeated hard links and Git metadata. Double-click a match to reveal it. The scanner never removes files.
- **Folder Color…** changes the KDE icon in the selected folder’s `.directory` file. Choose Lavender, Mint, Sky, Rose, Peach or Gold. **Restore** returns to the previous icon if the Yoru color is still active. The exact colors depend on your icon theme.
- **Crop, Rotate or Remove Metadata…** previews the first frame. Enter pixel margins and a rotation. **Save clean copy** exports a PNG without source text, EXIF or color profiles.
- **Convert Video…** uses FFmpeg to export the first video stream and optional first audio stream. MP4 and MKV use H.264 and AAC. WebM uses VP9 and Opus. The corresponding encoders must be available. Cancel discards the unfinished copy.

### Other shortcuts

- **Compare in VS Code** opens two files side by side. Select exactly two readable local files and right-click to find it in **Yoru Tools**. Requires the `code` command. Folders and symbolic links are excluded.
- **Copy as Markdown Link** copies a local file or folder link for Obsidian. With multiple items the clipboard gets one link per line. The links use absolute file URLs on this computer.
- **Open on GitHub** uses the Git command-line tool to read the selected item’s repository. It checks the local origin and then upstream, and opens a clean GitHub HTTPS address in the default browser.
- **Resize, Compress or Convert…** works with one or more local images. Choose WebP, JPG or PNG and optionally limit the longest side in pixels. Lower JPG or WebP quality for smaller copies. PNG is lossless. Images keep their proportions, JPG uses a white background for transparency, and animations export the first frame. Each copy gets an `-export` suffix and a number if needed. The quick **Save Copy as** actions keep the original stem and refuse to overwrite a file.

The badges update in the background. File watches are limited in large directories. The plugins skip symbolic links when checking badges and never write project metadata or stage changes.

To choose a subset, run `./dolphin/install.py --features preview,menu`. The list replaces the previous selection. Rebuilds without that flag keep the selection. Run `./dolphin/install.py --features none` to disable all five while keeping the theme. Thumbnail preferences and folder zoom stay unchanged.

## What gets installed

| File | Purpose |
| --- | --- |
| `~/.local/lib/qt6/plugins/styles/YoruPlaces.so` | Native Qt style compiled from [places.cpp](places.cpp), [yoru.json](yoru.json) and [icons.py](icons.py) |
| `~/.local/lib/qt6/plugins/kf6/overlayicon/YoruOverlays.so` | Project and Git badges from [overlays.cpp](overlays.cpp) and [badges.h](badges.h) |
| `~/.local/lib/qt6/plugins/kf6/kfileitemaction/YoruActions.so` | [Yoru Tools](actions.cpp) when `menu` or `sizes` is enabled |
| `~/.local/share/color-schemes/YoruDolphin.colors` | Dolphin color scheme |
| `~/.local/share/kxmlgui5/dolphin/dolphinui.rc` | Main toolbar and menu icon choices |
| `~/.local/share/yoru-dolphin/` | Source, rebuild script, file dialogs and notes |
| `~/.config/dolphinrc` | Widget style, color scheme, two Places icon settings and optional Icons view sizes and status bar mode |
| `~/.config/environment.d/90-yoru-dolphin.conf` | User Qt plugin search path if missing |

Project bookmarks and search roots are saved in `~/.config/yoru-dolphin-projects.ini`. Update preferences and the last release check are saved in `~/.config/yoru-dolphin-settings.ini`. These user preferences, exported copies and per-folder colors remain after uninstalling. Restore custom folder colors before removal if desired.

The data, configuration and state locations respect XDG directories. The plugin directory stays under the home folder. Run `./dolphin/install.py` again after a Qt or KDE upgrade. A rebuild replaces the plugin atomically. The installer stops if it finds local edits to previously installed theme files.

## Restore

```sh
./dolphin/install.py --remove
```

This restores the original files and settings recorded in `~/.local/state/yoru-dolphin/` on the first install. Files or settings edited later are kept. Reopen Dolphin afterwards. If you were already using a manually installed version, removal returns to that version.

## Development

[icons.py](icons.py) generates the embedded folder, Trash and file artwork. Yoru Line lives in [yoru-dotfiles](https://github.com/Kanishkchahar/yoru-dotfiles). To update its shared artwork in a sibling checkout, run `python3 dolphin/icons.py --desktop ../yoru-dotfiles/icons/Yoru-Line` and review the SVG changes there.

Run `./dolphin/build.sh /tmp/yoru-build` to build into a separate directory. The outputs are `styles/YoruPlaces.so` and `kf6/overlayicon/YoruOverlays.so` inside that directory. The source uses Qt’s Breeze proxy style and keeps KDE’s original Places delegate for input and device operations. The toolbar layout targets Dolphin 26.12. Check the toolbar after major upgrades because KDE may migrate older XML layouts.
