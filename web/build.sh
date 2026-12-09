#!/usr/bin/env bash
set -euo pipefail
exec bash "$(dirname "$0")/../garden/tools/build.sh" "$@"
