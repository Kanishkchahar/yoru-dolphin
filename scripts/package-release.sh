#!/usr/bin/env bash
# Create the source asset used by the standalone and dotfiles installers.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
version=${1:?Pass the release version, e.g. 1.0.0}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 2
ref=${2:-v$version}
name=yoru-dolphin-$version
mkdir -p build
git -c tar.umask=0022 archive --format=tar --prefix="$name/" "$ref" | gzip -n > "build/$name.tar.gz"
cd build
sha256sum "$name.tar.gz" > "$name.tar.gz.sha256"
cat "$name.tar.gz.sha256"
