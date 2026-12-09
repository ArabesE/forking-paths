"""Finalize the official SDK export for static hosting without changing narrative or media."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools import subset
from fontTools.ttLib import TTFont

GAME = Path(__file__).resolve().parents[1] / "game"
FONTS = ("NotoSansSC.otf", "NotoSerifSC.otf")


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def subset_font(path, characters):
    font = TTFont(path, recalcTimestamp=False)
    needed = set(font.getBestCmap()) & {ord(c) for c in characters}
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    worker = subset.Subsetter(options=options)
    worker.populate(unicodes=needed)
    worker.subset(font)
    data = io.BytesIO()
    font.save(data)
    data.seek(0)
    with TTFont(data) as reopened:
        if not needed <= reopened.getBestCmap().keys():
            raise ValueError(f"Lost a required character in {path.name}.")
    return data.getvalue()


def browser_fonts(root):
    characters = set()
    for script in GAME.rglob("*.rpy"):
        characters.update(script.read_text(encoding="utf-8"))
    for start, end in [(32, 127), (0x3000, 0x3040), (0xFF01, 0xFF61)]:
        characters.update(map(chr, range(start, end)))
    fonts = {f"game/fonts/{name}": subset_font(GAME / "fonts" / name, characters) for name in FONTS}
    game_zip = root / "game.zip"
    temporary = game_zip.with_suffix(".tmp")
    with ZipFile(game_zip) as src, ZipFile(temporary, "w") as dst:
        if not fonts.keys() <= set(src.namelist()):
            raise ValueError("The SDK export did not include both reading fonts.")
        for member in sorted(src.infolist(), key=lambda entry: entry.filename):
            data = fonts[member.filename] if member.filename in fonts else src.read(member)
            # The SDK timestamps temporary project directories with build time.
            member.date_time = (1980, 1, 1, 0, 0, 0)
            dst.writestr(member, data)
    temporary.replace(game_zip)


def localize(root):
    html = root / "index.html"
    text = html.read_text().replace('lang="en-us"', 'lang="zh-CN"')
    text = text.replace('src="web-presplash.jpg"', 'src="game/art/folio.webp"')
    for before, after in (("Import Saves","导入存档"), ("Export Saves","导出存档"),
                          ("Download Log","下载日志"), ("Powered by Ren'Py","使用 Ren’Py 制作")):
        text = text.replace(before, after)
    html.write_text(text)
    js = root / "renpy-pre.js"
    js.write_text(js.read_text().replace("Downloading engine...", "正在载入引擎…")
                  .replace("Downloading game data...", "正在载入《小径分岔的花园》…"))
    manifest = root / "manifest.json"
    data = json.loads(manifest.read_text())
    data["lang"] = "zh-CN"
    manifest.write_text(json.dumps(data, ensure_ascii=False))


def verify_export(root, sdk):
    for name in ("renpy.wasm", "renpy.js", "renpy.data"):
        if file_digest(root / name) != file_digest(sdk / "web" / name):
            raise ValueError(f"Web runtime differs from the recorded SDK: {name}")
    checked = []
    with ZipFile(root / "game.zip") as game_zip:
        if game_zip.testzip():
            raise ValueError("Damaged game.zip in export.")
        names = set(game_zip.namelist())
        if any("/saves/" in name or "old-game/" in name or name.endswith((".epub", ".rpyc.gz")) for name in names):
            raise ValueError("Private book, save data or compilation baseline in export.")
        for file in sorted(GAME.rglob("*")):
            rel = file.relative_to(GAME)
            if not file.is_file() or rel.parts[0] in {"cache", "saves"} or file.suffix in {".rpyc", ".rpyb", ".pyc"}:
                continue
            if file.name in FONTS:
                continue
            member = "game/" + rel.as_posix()
            external = root / member
            content = external.read_bytes() if external.is_file() else game_zip.read(member)
            if content != file.read_bytes():
                raise ValueError(f"Source content changed in site: {rel}")
            checked.append(member)
    return checked


def engine_receipts(dist):
    """Bind the final payload to the three actual SDK invocations that built it."""
    records = {}
    for path in (GAME.parent / "qa/tool-runs").glob("run_*.json"):
        run = json.loads(path.read_text(encoding="utf-8"))
        kind = run.get("kind")
        if kind in {"lint", "playtest", "build"} and run.get("engine_evidence_valid") is True:
            if kind in records:
                raise ValueError("Expected an isolated project with one qualifying run per kind.")
            if kind == "build" and ("web_build" not in run["command"] or str(dist) not in run["command"]):
                raise ValueError("Build receipt belongs to a different Web export.")
            records[kind] = {key: run[key] for key in ("id", "snapshot_id", "log_sha256")}
    if set(records) != {"lint", "playtest", "build"} or len({r["snapshot_id"] for r in records.values()}) != 1:
        raise ValueError("Lint, playtest and Web build must all qualify on the same input snapshot.")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--require-receipts", action="store_true")
    args = parser.parse_args()
    root = args.dist.resolve()
    runs = engine_receipts(root) if args.require_receipts else {}
    sdk_game = file_digest(root / "game.zip")
    browser_fonts(root)
    localize(root)
    from web_shell import finish_web_shell
    finish_web_shell(root)
    checked = verify_export(root, args.sdk)
    files = sorted(path for path in root.rglob("*") if path.is_file() and path.name != "pwa_catalog.json")
    hashes = {p.relative_to(root).as_posix(): file_digest(p) for p in files}
    identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    (root / "pwa_catalog.json").write_text(json.dumps({"files": list(hashes), "version": int(identity[:12], 16)}))
    archive = args.output / "ForkingPaths-Web-qa.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                entry = ZipInfo(path.relative_to(root).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                entry.compress_type = ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                bundle.writestr(entry, path.read_bytes(), compresslevel=6)
    receipt = {"runtime": "Ren'Py 8.6.2.26112614 WebAssembly", "entry": "index.html",
               "content_sha256": identity, "archive_sha256": file_digest(archive),
               "sdk_game_zip_sha256": sdk_game, "sdk_runs": runs,
               "sdk_matched": ["renpy.wasm","renpy.js","renpy.data"], "source_files_matched": checked,
               "fonts_subset_verified": list(FONTS), "deployment_files": hashes}
    (args.output / "export.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
    print(f"Verified {len(checked)} source files, both fonts and the matching SDK runtime.")


if __name__ == "__main__":
    main()
