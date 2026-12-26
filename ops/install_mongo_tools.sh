#!/usr/bin/env bash
set -euo pipefail
# Versioned official vendor package supporting ubuntu-22.04 and ubuntu-24.04 x86_64 runners.
version=100.18.0
ubuntu_version="$(. /etc/os-release && printf '%s' "${VERSION_ID:-}")"
case "${ubuntu_version}" in
  22.04) platform="ubuntu2204" ;;
  24.04) platform="ubuntu2404" ;;
  *) echo "Unsupported Ubuntu version for MongoDB tools installer: ${ubuntu_version}" >&2; exit 1 ;;
esac
name="mongodb-database-tools-${platform}-x86_64-${version}"
curl --fail --silent --show-error --location "https://fastdl.mongodb.org/tools/db/${name}.tgz" -o "${RUNNER_TEMP}/${name}.tgz"
tar -xzf "${RUNNER_TEMP}/${name}.tgz" -C "${RUNNER_TEMP}"
printf '%s\n' "${RUNNER_TEMP}/${name}/bin" >> "$GITHUB_PATH"
