#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sdk=${RENPY_SDK:?Set RENPY_SDK to the RenPy SDK with matching web support}
[[ "$("$sdk/renpy.sh" --version)" == "8.6.2.26112614" ]] || { echo "Ren'Py 8.6.2.26112614 required" >&2; exit 1; }
output=${1:?Pass an empty output directory for the site and ZIP}
mkdir -p "$output"
output=$(cd "$output" && pwd)
[[ -z "$(ls -A "$output")" ]] || { echo "Choose an empty output directory" >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export RENPY_PATH_TO_SAVES="$work/profile"
python3 - "$here/../garden/game" "$work" <<'PY'
import shutil, sys
from pathlib import Path
source, work = map(Path, sys.argv[1:])
game = work / 'project' / 'game'
shutil.copytree(source, game, ignore=shutil.ignore_patterns('cache', 'saves', '*.rpyc'))
chars = set(''.join(file.read_text(encoding='utf-8') for file in game.rglob('*.rpy')))
for start, end in [(32, 127), (0x3000, 0x3040), (0xff01, 0xff61)]:
    chars.update(map(chr, range(start, end)))
(work / 'glyphs.txt').write_text(''.join(sorted(chars)), encoding='utf-8')
PY
for font in NotoSansSC NotoSerifSC; do
    pyftsubset "$here/../garden/game/fonts/$font.otf" --text-file="$work/glyphs.txt" \
        --layout-features='*' --name-IDs='*' --output-file="$work/project/game/fonts/$font.otf"
done
"$sdk/renpy.sh" "$sdk/launcher" web_build "$work/project" --destination "$work/dist"
mv "$work/dist" "$output/dist"
python3 "$here/finalize.py" "$output/dist" "$work/glyphs.txt" "$output/ForkingPaths-1.0-web.zip"
