"""Run a two-size Ren'Py layout sweep in an isolated copy of the editable project."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

project = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sdk", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
story = (project / "game/story.rpy").read_text()
leaves = re.findall(r'^    (".*")(?: \(name="(?:提灯人|余准|艾伯特)"\))? id (p\d+_\d+)$', story, flags=re.M)
captures = {"p02_00", "p03_03", "p04_07", "p04_12", "p08_07", "p07_02", "p09_00", "p17_00",
            "p25_00", "p25_01", "p25_02", "p27_00", "p28_00", "p37_02", "p39_00", "p40_04"}
test = [Path(__file__).with_name("probe.rpy.txt").read_text()]
for mode in ("normal", "large"):
    test.extend([f"testcase inspect_{mode}:", "    $ _test.timeout = 20.0", "    $ _test.transition_timeout = 0.08", f"    $ persistent.folio_large = {mode == 'large'}",
                 '    run Start("start")'])
    for literal, beat in leaves:
        # Wait for each actual say interaction, including completion of transitions.
        test.append('    pause until screen "say"')
        test.append(f'    $ inspect_leaf("{mode}", "{beat}", {literal})')
        if beat in captures:
            test.extend(["    pause 0.12", f'    $ renpy.screenshot(config.basedir + "/{mode}-{beat}.png")'])
        if beat == "p28_00":
            test.extend(['    click "对读两种写法"', '    pause 0.12',
                         f'    $ renpy.screenshot(config.basedir + "/{mode}-comparison.png")',
                         '    click "合上手稿"', '    assert "对读两种写法"'])
        test.append('    advance until screen "colophon"' if beat == leaves[-1][1] else "    advance")
    test.extend(['    pause until screen "colophon"', '    click "合卷"', '    pause until screen "main_menu"'])
with tempfile.TemporaryDirectory(prefix="garden-layout-") as scratch:
    root = Path(scratch)
    shutil.copytree(project/"game", root/"game", ignore=shutil.ignore_patterns("cache","saves","*.rpyc","*tests.rpy"))
    (root/"game/probe.rpy").write_text("\n".join(test)+"\n")
    env = dict(os.environ, SDL_VIDEODRIVER="offscreen", SDL_AUDIODRIVER="dummy",
               RENPY_PATH_TO_SAVES=str(root/"profile"))
    run = subprocess.run([args.sdk/"renpy.sh", root, "test", "inspect_normal", "inspect_large"],
                         env=env, capture_output=True, text=True, timeout=600)
    (args.output/"run.log").write_text(run.stdout + run.stderr)
    for path in [*root.glob("*.png"), *root.glob("leaf*.jsonl")]:
        shutil.copy2(path,args.output/path.name)
    if run.returncode or "Status: PASSED" not in run.stdout:
        raise SystemExit("Runtime failure; inspect run.log")
for mode in ("normal","large"):
    rows = [json.loads(line) for line in (args.output/f"leaf-{mode}.jsonl").read_text().splitlines()]
    assert len(rows)==len(leaves)
    bottom = max(row["bottom"] for row in rows)
    print(f"{mode}: {len(rows)} interactions; lowest text edge y={bottom}; controls begin at y=665")
    assert bottom <= 665
