# Pinned release launcher

Use `./install.sh` at the repository root for the local source. The optional
`--release` mode runs the published archive named in [release.sha256](release.sha256).
It verifies the SHA-256 before extracting the source into a temporary directory.

```sh
./install.sh --release --dry-run
./install.sh --release --fetch-only
YORU_DOLPHIN_OFFLINE=1 ./install.sh --release
./install.sh --release --settings
./install.sh --release --remove
```

The archive lives in `$XDG_CACHE_HOME/yoru-dolphin` or `~/.cache/yoru-dolphin`.
Install build dependencies before working offline. The offline flag only controls
archive downloads. The release and local source use the same backup record.

To change versions, verify the published source asset and replace the pin with
its matching checksum file. Test the launcher before committing the new pin.
