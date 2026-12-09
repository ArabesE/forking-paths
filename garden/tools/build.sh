#!/usr/bin/env bash
# Build the private Sites deployment from the authoritative Ren'Py project.
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
sdk=${RENPY_SDK:?Set RENPY_SDK to RenPy 8.6.2 with the matching web support installed}
sdk=$(cd "$sdk" && pwd)
output=${1:?Pass an empty directory outside the project for the Web export}
mkdir -p "$output"
output=$(cd "$output" && pwd)
[[ -z "$(ls -A "$output")" ]] || { echo "The output directory must be empty." >&2; exit 1; }
case "$output/" in "$project/"*) echo "Choose an output directory outside garden/." >&2; exit 1;; esac
[[ "$("$sdk/renpy.sh" --version)" == "8.6.2.26112614" && -f "$sdk/web/renpy.wasm" ]] || {
    echo "Install the official Ren'Py 8.6.2.26112614 SDK and its matching web support." >&2
    exit 1
}

# Use the same exact tracked files in a disposable project. Ren'Py writes local
# save mirrors and generated files beside the game, even with a separate profile.
work=$(mktemp -d -t forking-paths-web-XXXXXXXX)
cleanup() {
    # Retain every receipt, including failed runs, with existing evidence.
    for records in snapshots tool-runs; do
        if [[ -d "$work/project/qa/$records" ]]; then
            mkdir -p "$project/qa/$records"
            cp -an "$work/project/qa/$records/." "$project/qa/$records/"
        fi
    done
    if [[ -d "$work/project/qa/runtime-frames" ]]; then
        cp -a "$work/project/qa/runtime-frames" "$output/engine-frames"
    fi
    rm -rf -- "$work"
}
trap cleanup EXIT
python3 - "$project" "$work/project" <<'PY'
import gzip
import hashlib
import shutil
import sys
from pathlib import Path

source, stage = map(Path, sys.argv[1:])
def ignored(directory, names):
    here = Path(directory)
    if here == source:
        return {"qa", "release", ".git", "log.txt", "traceback.txt", "errors.txt"}
    ignored = {name for name in names if name == "__pycache__" or name.endswith((".pyc", ".rpyc", ".rpyb"))}
    if here == source / "game":
        ignored.update({"cache", "saves"})
    return ignored

shutil.copytree(source, stage, ignore=ignored)
# Ren'Py merges published statement addresses from old-game when it compiles
# the editable game. The earlier compiled script is never a player asset.
baseline = gzip.decompress((stage / "tools/compat/v2-story.rpyc.gz").read_bytes())
if hashlib.sha256(baseline).hexdigest() != "6dcd080ee45d00769d93f5d465447ac14e53ed24f279d579c757a0aabbcd8f84":
    raise ValueError("The published v2 story address baseline does not match its provenance.")
(stage / "old-game").mkdir(exist_ok=True)
(stage / "old-game/story.rpyc").write_bytes(baseline)
PY
export RENPY_PATH_TO_SAVES="$work/profile"
export SDL_VIDEODRIVER=${SDL_VIDEODRIVER:-offscreen}
export SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-dummy}
record() {
    local kind="$1"
    shift
    python3 "$work/project/tools/studio/vn_project.py" record-run --project "$work/project" \
        --kind "$kind" --label "sites-web-$kind" --timeout 900 --renpy-sdk "$sdk" \
        --engine-provenance direction/engine-provenance.json -- "$sdk/renpy.sh" "$@"
}
record lint "$work/project" lint --error-code
record playtest "$work/project" test --overwrite-screenshots
record build "$sdk/launcher" web_build "$work/project" --destination "$work/dist"
python3 "$work/project/tools/finalize_web.py" "$work/dist" --sdk "$sdk" --output "$output" --require-receipts
mv "$work/dist" "$output/dist"
echo "Site entry: $output/dist/index.html"
