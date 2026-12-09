#!/usr/bin/env python3
"""Archive the editable project for a private handoff. Run after evidence is saved."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOP = "ForkingPaths-editable"
LOCAL_LOGS = {"log.txt", "traceback.txt", "errors.txt"}


def include(path):
    relative = path.relative_to(ROOT)
    parts = relative.parts
    if "__pycache__" in parts or path.suffix in {".rpyc", ".rpyb", ".pyc", ".save"}:
        return False
    if any(parts[i:i + 2] in {("game", "cache"), ("game", "saves")}
           for i in range(len(parts) - 1)):
        return False
    if path.name in LOCAL_LOGS and (path.parent / "game").is_dir():
        return False
    return True


def project_files():
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not include(path):
            continue
        if path.is_symlink():
            raise ValueError(f"Resolve symlink before archiving: {path.relative_to(ROOT)}")
        if path.is_file():
            files.append(path)
    return files


def create(output):
    if output.is_relative_to(ROOT):
        raise ValueError("Choose an output path outside the editable project.")
    output.parent.mkdir(parents=True, exist_ok=True)
    files = project_files()
    with tempfile.NamedTemporaryFile(prefix=".editable-", dir=output.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with zipfile.ZipFile(temporary_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                name = TOP + "/" + path.relative_to(ROOT).as_posix()
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.compress_type = zipfile.ZIP_DEFLATED
                mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
                info.external_attr = (0o100000 | mode) << 16
                with path.open("rb") as source, archive.open(info, "w", force_zip64=True) as target:
                    shutil.copyfileobj(source, target)
        with zipfile.ZipFile(temporary_path) as result:
            current = project_files()
            if current != files or len(result.namelist()) != len(files):
                raise ValueError("The project file list changed during archiving.")
            for path in current:
                name = TOP + "/" + path.relative_to(ROOT).as_posix()
                with path.open("rb") as source, result.open(name) as data:
                    source_hash = hashlib.file_digest(source, "sha256").digest()
                    if hashlib.file_digest(data, "sha256").digest() != source_hash:
                        raise ValueError(f"Archive bytes differ from source: {name}")
        os.replace(temporary_path, output)
    finally:
        temporary_path.unlink(missing_ok=True)
    with output.open("rb") as data:
        checksum = hashlib.file_digest(data, "sha256").hexdigest()
    print(f"{output}\n{len(files)} project files\nSHA-256 {checksum}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT.parent / "ForkingPaths-1.0-editable.zip")
    parser.add_argument("--list", action="store_true", help="Print included paths without creating an archive.")
    args = parser.parse_args()
    if args.list:
        for path in project_files():
            print(path.relative_to(ROOT).as_posix())
    else:
        create(args.output.expanduser().resolve())


if __name__ == "__main__":
    main()
