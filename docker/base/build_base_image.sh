#!/usr/bin/env bash
# Build the AuthLineage base image WITHOUT a container registry (used where Docker Hub is blocked).
# On a normal machine (e.g. Windows + Docker Desktop) you can skip this and use BASE_IMAGE=python:3.12-slim.
set -euo pipefail
ROOT=${1:-/tmp/authlineage-rootfs}
sudo debootstrap --variant=minbase --components=main,universe \
  --include=python3,python3-venv,python3-pip,ca-certificates,sqlite3,curl \
  noble "$ROOT" https://archive.ubuntu.com/ubuntu
sudo tar -C "$ROOT" -c . | docker import -c 'ENV LANG=C.UTF-8' -c 'CMD ["/bin/bash"]' - authlineage/base:noble-py312
