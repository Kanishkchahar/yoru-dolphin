#!/usr/bin/env bash
# Build against the local Qt and KDE libraries, outside the source tree.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:?Pass an output directory for the Qt plugin}
mkdir -p "$out/styles" "$out/kf6/overlayicon"
tools="$(pkg-config --variable=libexecdir Qt6Core)"
kf="$(pkg-config --variable=includedir KF6CoreAddons)/.."
[[ -x "$tools/moc" && -x "$tools/rcc" && -f "$kf/KIOFileWidgets/KFilePlacesView" ]] || {
    echo "Install Qt 6 development tools and KDE Frameworks 6 KIO headers." >&2
    exit 1
}
read -ra flags <<< "$(pkg-config --cflags --libs Qt6Widgets Qt6Xml Qt6DBus Qt6Network)"
"$tools/moc" "$src/places.cpp" -o "$out/places.moc"
python3 "$src/icons.py" "$out"
"$tools/rcc" --name yoru_dolphin "$out/icons.qrc" -o "$out/icons.cpp"
"${CXX:-c++}" -std=c++20 -Wall -O2 -shared -fPIC -Wl,--no-undefined \
    -I"$out" -I"$kf"/{KIOFileWidgets,KIOCore,KCoreAddons,KBookmarks,Solid,KIO,KConfigCore} \
    "$src/places.cpp" "$out/icons.cpp" -o "$out/styles/YoruPlaces.so" "${flags[@]}" -lKF6KIOFileWidgets
"$tools/moc" "$src/overlays.cpp" -o "$out/overlays.moc"
"${CXX:-c++}" -std=c++20 -Wall -O2 -shared -fPIC -Wl,--no-undefined \
    -I"$out" -isystem "$kf/KIOCore" -I"$kf"/{KCoreAddons,KIO,KConfigCore} \
    "$src/overlays.cpp" -o "$out/kf6/overlayicon/YoruOverlays.so" "${flags[@]}" -lKF6KIOCore
