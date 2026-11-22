#!/usr/bin/env bash
# Download official PyPI wheels for each planned release (Linux x86_64, CPython 3.12) into a local
# wheelhouse, then record SHA-256 of every file. Images are later built OFFLINE from these wheels.
# Usage: scripts/prepare_wheelhouse.sh <wheelhouse_dir> <package>==<version> [...]
set -euo pipefail
WH=$1; shift
PLAT="--python-version 3.12 --implementation cp --only-binary=:all: --platform manylinux_2_28_x86_64 \
 --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 --platform linux_x86_64 --platform any"
for spec in "$@"; do
  name=${spec%%==*}; ver=${spec##*==}; dest="$WH/$name-$ver"
  pip download -q "$spec" $PLAT -d "$dest"
  (cd "$dest" && sha256sum * > ../"$name-$ver".sha256)
  echo "$spec -> $dest ($(ls "$dest" | wc -l) files)"
done
