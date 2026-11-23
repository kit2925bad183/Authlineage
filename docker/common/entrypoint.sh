#!/usr/bin/env bash
set -euo pipefail

# Ensure unprivileged execution
if [ "$(id -u)" -eq 0 ]; then
    echo "ERROR: Running as root is forbidden in AuthLineage sandboxes." >&2
    exit 1
fi

exec "$@"

