#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
sdk=${RENPY_SDK:?Set RENPY_SDK to the unpacked RenPy 8.6.2 SDK directory}
cli=${VN_PROJECT_TOOL:-"$project/tools/studio/vn_project.py"}
expected=8.6.2.26112614

if [[ "$("$sdk/renpy.sh" --version)" != "$expected" ]]; then
    echo "Rebuild requires Ren'Py $expected." >&2
    exit 1
fi
mkdir -p "$project/release"
record() {
    local kind="$1"
    shift
    python3 "$cli" record-run --project "$project" --label "desktop-$kind" \
        --kind "$kind" --timeout 900 --renpy-sdk "$sdk" \
        --engine-provenance direction/engine-provenance.json -- "$sdk/renpy.sh" "$@"
}
# Ren'Py mirrors saves beside the game as well as under the profile. Protect
# that directory while exercising actual Save/Load buttons in the build tree.
mkdir -p "$project/qa"
exec 9>"$project/qa/.desktop-build.lock"
flock -n 9 || { echo "A desktop build is already running." >&2; exit 1; }
session=$(mktemp -d -t forking-paths-build-XXXXXXXX)
local_saves="$project/game/saves"
if [[ -e "$local_saves" ]]; then
    mv -- "$local_saves" "$session/original-game-saves"
fi
restore_local_saves() {
    if [[ -d "$local_saves" ]]; then mv -- "$local_saves" "$session/test-game-saves"; fi
    if [[ -d "$session/original-game-saves" ]]; then mv -- "$session/original-game-saves" "$local_saves"; fi
}
trap restore_local_saves EXIT
export RENPY_PATH_TO_SAVES="$session/profile"
record lint "$project" lint --error-code
record playtest "$project" test --overwrite-screenshots
record build "$sdk/launcher" distribute "$project" \
    --destination "$project/release" --package linux-x86_64 --no-update
