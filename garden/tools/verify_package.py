#!/usr/bin/env python3
"""Check the package with its own engine in a fresh extraction and save profile."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import tarfile
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    package = args.package.resolve()
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    with package.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with tempfile.TemporaryDirectory(prefix="forking-paths-check-") as tmp:
        base = Path(tmp)
        with tarfile.open(package, "r:bz2") as archive:
            names = [Path(name) for name in archive.getnames()]
            forbidden = {"source", "release", "direction", "qa", "state", "script", "tools", "design", "assets"}
            for path in names:
                parts = path.parts
                if len(parts) > 1 and parts[1] in forbidden:
                    raise ValueError(f"Production metadata shipped: {path}")
                if len(parts) > 2 and parts[1] == "lib" and parts[2] not in {"py3-linux-x86_64", "python3.12"}:
                    raise ValueError(f"Unexpected platform runtime: {path}")
                if "saves" in parts or path.name in {"persistent", "log.txt", "traceback.txt", "security_keys.txt"}:
                    raise ValueError(f"Local session data shipped: {path}")
                if path.suffix in {".epub", ".save"}:
                    raise ValueError(f"Private source or save shipped: {path}")
            archive.extractall(base, filter="data")
        launchers = list(base.glob("*/ForkingPaths.sh"))
        if len(launchers) != 1:
            raise RuntimeError("Expected a single executable package entry point.")
        launcher = launchers[0]
        project_game = Path(__file__).resolve().parents[1] / "game"
        checked = []
        for original in sorted(project_game.rglob("*")):
            rel = original.relative_to(project_game)
            if not original.is_file() or rel.parts[0] in {"cache", "saves"}:
                continue
            if original.suffix in {".rpyc", ".rpyb", ".pyc"} or rel.name == "script_version.txt":
                continue
            packed = launcher.parent / "game" / rel
            if not packed.exists() or original.read_bytes() != packed.read_bytes():
                raise ValueError(f"Packaged file differs from the editable game: {rel}")
            checked.append(rel.as_posix())
        env = dict(os.environ, RENPY_PATH_TO_SAVES=str(base / "profile"))
        checks = [
            ("first-launch", ["fresh_reader_controls"], {"FORKING_PATHS_FRESH_PROFILE": "1"}),
            ("package-tests", [], {}),
            ("reopened-bookmarks", ["reopened_bookmarks"], {"FORKING_PATHS_REOPEN_PROFILE": "1"}),
        ]
        for name, cases, flags in checks:
            result = subprocess.run([str(launcher), str(launcher.parent), "test", *cases, "--overwrite-screenshots"],
                                    cwd=launcher.parent, env={**env, **flags}, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=900)
            log = evidence / f"{name}.log"
            log.write_text(result.stdout)
            passed = re.search(r"^\[rpytest\] Status: PASSED\s*$", result.stdout, re.M)
            executed = re.search(r"Test cases\s*:\s*\d+\s*\|\s*([1-9]\d*) passed", result.stdout)
            if result.returncode or not passed or not executed:
                raise RuntimeError(f"Packaged {name} failed. Read {log}")
        for image in (launcher.parent / "qa/runtime-frames").glob("*.png"):
            (evidence / image.name).write_bytes(image.read_bytes())
        summary = {
            "package": package.name, "sha256": digest,
            "entry": launcher.relative_to(base).as_posix(),
            "matched_game_files": checked,
            "exit_code": result.returncode,
            "display_driver": env.get("SDL_VIDEODRIVER", "desktop"),
            "audio_driver": env.get("SDL_AUDIODRIVER", "desktop"),
            "process_runs": [
                {"arguments": ["<extracted package directory>", "test", *cases, "--overwrite-screenshots"],
                 "flags": flags, "log": name + ".log"} for name, cases, flags in checks
            ],
        }
        (evidence / "package-test.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
