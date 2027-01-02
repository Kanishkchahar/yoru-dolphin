#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
case ${1:-} in
    --release)
        shift
        exec python3 ./release/install.py "$@"
        ;;
    --deps)
        shift
        if (( $# > 1 )) || [[ $# == 1 && $1 != --dry-run ]]; then
            echo "Usage: ./install.sh --deps [--dry-run]" >&2
            exit 2
        fi
        if command -v pacman >/dev/null; then
            cmd=(sudo pacman -S --needed dolphin breeze breeze-icons gcc pkgconf qt6-base
                 kio kconfig kcoreaddons ki18n python)
        elif command -v dnf >/dev/null; then
            cmd=(sudo dnf install dolphin plasma-breeze-qt6 gcc-c++ pkgconf-pkg-config
                 qt6-qtbase-devel kf6-kio-devel kf6-ki18n-devel kf6-kcoreaddons-devel kf6-kconfig python3)
        else
            echo "See dolphin/README.md for build dependencies." >&2
            exit 1
        fi
        if [[ ${1:-} == --dry-run ]]; then
            echo "Would run ${cmd[*]}"
            exit 0
        fi
        exec "${cmd[@]}"
        ;;
    -h|--help)
        echo "  --deps [--dry-run]  Install only the Arch or Fedora build dependencies"
        echo "  --release [args]    Use the pinned release instead of local source"
        ;;
esac
exec python3 ./dolphin/install.py "$@"
