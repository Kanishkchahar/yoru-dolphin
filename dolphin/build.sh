#!/usr/bin/env bash
# Build against the local Qt and KDE libraries, outside the source tree.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:?Pass an output directory for the Qt plugin}
mkdir -p "$out/styles" "$out/kf6/overlayicon" "$out/kf6/kfileitemaction"
tools="$(pkg-config --variable=libexecdir Qt6Core)"
kf="$(pkg-config --variable=includedir KF6CoreAddons)/.."
[[ -x "$tools/moc" && -x "$tools/rcc" && -f "$kf/KIOFileWidgets/KFilePlacesView" && -f "$kf/KI18n/KLocalizedString" ]] || {
    echo "Install Qt 6 development tools and KDE Frameworks 6 KIO and KI18n headers." >&2
    exit 1
}
packages=(Qt6Widgets Qt6Xml Qt6DBus Qt6Network Qt6Concurrent)
defines=()
units=(places overlays)
actions=false
IFS=, read -ra features <<< "${2:-}"
for feature in "${features[@]}"; do
    case "$feature" in
        git) packages+=(libgit2) ;;
        preview)
            if pkg-config --exists Qt6MultimediaWidgets; then
                packages+=(Qt6MultimediaWidgets)
                defines+=(-DYORU_MEDIA)
            fi ;;
        menu|sizes) actions=true ;;
        projects) ;;
        *) echo "Unknown feature: $feature" >&2; exit 1 ;;
    esac
    defines+=("-DYORU_${feature^^}")
done
pkg-config --print-errors --exists "${packages[@]}"
read -ra flags <<< "$(pkg-config --cflags --libs "${packages[@]}")"
compile() {
    "${CXX:-c++}" -std=c++20 -Wall -O2 -shared -fPIC -Wl,--no-undefined,--as-needed \
        -I"$out" -isystem "$kf/KIOCore" -I"$kf"/{KIOFileWidgets,KIOWidgets,KIOGui,KI18n,KCoreAddons,KBookmarks,Solid,KIO,KConfigCore} \
        "${defines[@]}" "$@" "${flags[@]}"
}
if $actions; then
    units+=(actions)
fi
for unit in "${units[@]}"; do
    "$tools/moc" -I"$kf/KCoreAddons" "${defines[@]}" "$src/$unit.cpp" -o "$out/$unit.moc"
done
extra=()
if [[ ",${2:-}," == *,preview,* ]]; then
    "$tools/moc" "$src/preview.cpp" -o "$out/preview.moc"
    extra+=("$src/preview.cpp")
fi
python3 "$src/icons.py" "$out"
"$tools/rcc" --name yoru_dolphin "$out/icons.qrc" -o "$out/icons.cpp"
compile "$src/places.cpp" "${extra[@]}" "$out/icons.cpp" -o "$out/styles/YoruPlaces.so" \
    -lKF6I18n -lKF6KIOFileWidgets -lKF6KIOGui -lKF6KIOCore -lKF6CoreAddons
compile "$src/overlays.cpp" -o "$out/kf6/overlayicon/YoruOverlays.so" -lKF6KIOCore
if $actions; then
    compile "$src/actions.cpp" -o "$out/kf6/kfileitemaction/YoruActions.so" \
        -lKF6KIOWidgets -lKF6KIOCore -lKF6CoreAddons
fi
