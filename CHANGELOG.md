# Changes

## v1.1.0 · 2027-01-01

- See the branch, working tree counts and local ahead/behind counts in Dolphin’s full-width status bar. Click to open the repository, VS Code, Kitty or GitHub.
- Use the toolbar star to pin folders and discover projects.
- Review duplicate groups and reveal matches in Dolphin. The scanner never deletes files.
- Crop, rotate and save images as clean PNG copies without the source metadata.
- Convert videos to MP4, WebM or MKV with FFmpeg.
- Give a folder one of six pastel colors and restore its previous icon.
- Preview four appearance presets and import or export settings as JSON.
- Check GitHub for stable releases manually or opt in to a daily check when Settings opens.

The new file dialogs need PySide6. Install FFmpeg for video conversion. Existing installs keep their feature selection. Run `./install.sh --features all` to enable all five groups after installing the [dependencies](https://github.com/Kanishkchahar/yoru-dolphin/blob/v1.1.0/dolphin/README.md#optional-tools). Reopen Dolphin after upgrading.

## v1.0.0 · 2027-01-01

- Added Yoru Settings with a live preview, appearance controls, optional tools and a reset button.
- Compare two local files in VS Code from the optional Yoru Tools menu.
- Extracted Yoru Dolphin from yoru-dotfiles with its tests, sample screenshots and file history.
- Added standalone installation and removal commands that reuse the existing per-user backup record.
- Rounded the file view and side panels. Added split-view focus, active breadcrumbs and a storage usage indicator.
- Added rounded media previews to Information and Quick Look. Use the arrow keys to move through adjacent files.
