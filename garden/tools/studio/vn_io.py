"""Portable project IO and conservative source extraction. Python 3.10+."""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import tempfile
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote
import xml.etree.ElementTree as ET


class ProjectError(Exception):
    pass


def assert_project_tree(root):
    """Reject symlinked project artifacts before any multi-file mutation."""
    root = Path(root)
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ProjectError(f"Symlink is not a project artifact: {path.relative_to(root).as_posix()}")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def contained(root, rel):
    if not isinstance(rel, str) or not rel or "\\" in rel:
        raise ProjectError(f"Invalid relative path: {rel!r}")
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or ":" in p.parts[0]:
        raise ProjectError(f"Path must stay inside the project: {rel!r}")
    base = Path(root).resolve()
    result = base.joinpath(*p.parts)
    if not result.resolve().is_relative_to(base):
        raise ProjectError(f"Path escapes the project: {rel!r}")
    # Reject symlinks even when they currently resolve inside the project.
    current = base
    for part in p.parts:
        current = current / part
        if current.is_symlink():
            raise ProjectError(f"Symlink is not a project artifact: {rel!r}")
    return result


def read_json(path, default=None):
    p = Path(path)
    if not p.exists() and default is not None:
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProjectError(f"Cannot read JSON {p}: {exc}") from exc


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{p.name}.", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, p)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def read_units(root):
    p = contained(root, "source/units.jsonl")
    if not p.exists():
        return []
    result = []
    try:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError("expected an object")
                result.append(value)
    except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ProjectError(f"Invalid source unit at line {i}: {exc}") from exc
    return result


def source_units(sections):
    """Preserve every extracted character, including separators, in ordered units."""
    units = []
    for locator, text in sections:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text:
            continue
        offset = 0
        # Units are paragraph-oriented storage, never mandatory display chunks.
        for match in re.finditer(r".+?(?:\n[ \t]*\n+|\Z)", text, re.S):
            chunk = match.group(0)
            if not chunk:
                continue
            units.append({"id": f"u{len(units)+1:06d}", "text": chunk,
                          "locator": {**locator, "char_start": offset,
                                      "char_end": offset + len(chunk)},
                          "sha256": digest(chunk.encode("utf-8"))})
            offset += len(chunk)
        if offset != len(text):
            raise ProjectError("Extraction segmentation lost text; import aborted.")
    return units


def checked_zip(path):
    z = zipfile.ZipFile(path)
    if len(z.infolist()) > 20000 or sum(i.file_size for i in z.infolist()) > 256 * 1024**2:
        z.close()
        raise ProjectError("Archive exceeds extraction limits; inspect it separately.")
    return z


class BookHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0
        self.images = 0
        self.special = set()

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "head"}:
            self.hidden += 1
        if self.hidden:
            return
        if tag in {"p", "div", "section", "h1", "h2", "h3", "h4", "li", "tr", "blockquote"}:
            self.parts.append("\n\n")
        if tag == "br":
            self.parts.append("\n")
        if tag == "td":
            self.parts.append("\t")
        if tag in {"ruby", "svg", "table", "audio", "video"}:
            self.special.add(tag)
        if tag == "img":
            self.images += 1
            alt = dict(attrs).get("alt", "")
            self.parts.append(f"[Image: {alt}]" if alt else "[Image without text alternative]")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "head"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def extract_source(path, encoding="utf-8-sig"):
    p = Path(path)
    suffix = p.suffix.lower()
    warnings = []
    sections = []
    if suffix in {".txt", ".md"}:
        sections = [({"file": p.name}, p.read_text(encoding=encoding))]
        warnings.append("Compare headings, blank lines and special typography against the original.")
    elif suffix == ".docx":
        with checked_zip(p) as z:
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            for name in ["word/document.xml", "word/footnotes.xml", "word/endnotes.xml"]:
                if name not in z.namelist():
                    continue
                doc = ET.fromstring(z.read(name))
                paragraphs = []
                for paragraph in doc.findall(".//w:p", ns):
                    text = []
                    for item in paragraph.iter():
                        tag = item.tag.rsplit("}", 1)[-1]
                        if tag == "t" and item.text:
                            text.append(item.text)
                        elif tag == "tab":
                            text.append("\t")
                        elif tag in {"br", "cr"}:
                            text.append("\n")
                        elif tag in {"footnoteReference", "endnoteReference"}:
                            text.append(f"[{tag}: {item.get('{'+ns['w']+'}id', '?')}]")
                    paragraphs.append("".join(text))
                sections.append(({"file": p.name, "part": name}, "\n\n".join(paragraphs)))
            warnings.append("DOCX layout, tables, images, fields, notes and revision visibility require source comparison; text extraction is not layout preservation.")
    elif suffix == ".epub":
        with checked_zip(p) as z:
            container = ET.fromstring(z.read("META-INF/container.xml"))
            rootfile = container.find(".//{*}rootfile")
            if rootfile is None:
                raise ProjectError("EPUB has no package document.")
            opf = rootfile.attrib["full-path"]
            package = ET.fromstring(z.read(opf))
            items = {item.attrib["id"]: item for item in package.findall(".//{*}manifest/{*}item")}
            for index, ref in enumerate(package.findall(".//{*}spine/{*}itemref"), 1):
                item = items.get(ref.get("idref"))
                if item is None:
                    raise ProjectError("EPUB spine references a missing manifest entry.")
                href = unquote(item.attrib["href"].split("#", 1)[0])
                part = posixpath.normpath(posixpath.join(posixpath.dirname(opf), href))
                if part.startswith("../") or part.startswith("/") or ":" in part:
                    raise ProjectError(f"Unsafe EPUB resource path: {part}")
                parser = BookHTML()
                parser.feed(z.read(part).decode("utf-8-sig"))
                sections.append(({"file": p.name, "part": part, "spine": index}, "".join(parser.parts)))
                if parser.images or parser.special:
                    warnings.append(f"Inspect rich content in {part}: {parser.images} images; {sorted(parser.special)}.")
            if "META-INF/encryption.xml" in z.namelist():
                warnings.append("EPUB declares encrypted/obfuscated resources; verify whether required content was extracted.")
            warnings.append("Verify EPUB spine order, linked notes outside the spine, ruby, illustration text and typography. No external resource was fetched.")
    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ProjectError("PDF import needs pypdf. Use a verified text extraction/OCR workflow or provide text; no OCR is inferred.") from exc
        reader = PdfReader(str(p))
        if reader.is_encrypted:
            raise ProjectError("Encrypted PDF requires an authorized readable source.")
        for index, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if not text.strip():
                warnings.append(f"Page {index} has no extractable text; inspect/OCR it before claiming full coverage.")
            sections.append(({"file": p.name, "page": index}, text))
        warnings.append("PDF reading order, columns, page furniture, notes and image-only text require page-level comparison.")
    else:
        raise ProjectError("Supported input: TXT, MD, DOCX, EPUB, or text PDF with pypdf.")
    if not any(text.strip() for _, text in sections):
        raise ProjectError("No readable text was extracted. Nothing was imported.")
    return source_units(sections), warnings


TRACKED = ("project.json", "source", "direction", "script", "assets", "game", "state/dependencies.json")
EXCLUDED_SUFFIXES = {".rpyc", ".rpyb", ".pyc", ".save"}


def inventory(root):
    result = {}
    tracked = list(TRACKED)
    project = read_json(contained(root, "project.json"), {})
    if isinstance(project, dict):
        extras = project.get("additional_inputs", [])
        if not isinstance(extras, list):
            raise ProjectError("additional_inputs must be an array of project-relative source paths.")
        for rel in extras:
            if not isinstance(rel, str) or rel in {".", ""} or rel.split("/")[0] in {"qa", "release", "state"}:
                raise ProjectError("Additional source inputs cannot include bookkeeping or output trees.")
            tracked.append(rel)
        native = project.get("native_scene_map", {})
        if isinstance(native, dict):
            tracked.extend(native.values())
    registry = read_json(contained(root, "assets/registry.json"), {"assets": []})
    if isinstance(registry, dict) and isinstance(registry.get("assets"), list):
        tracked.extend(a["path"] for a in registry["assets"] if isinstance(a, dict) and "path" in a)
    readings = read_json(contained(root, "source/reading-log.json"), [])
    if isinstance(readings, list):
        tracked.extend(r["notes_path"] for r in readings if isinstance(r, dict) and "notes_path" in r)
    for rel in tracked:
        target = contained(root, rel)
        paths = [target] if target.is_file() else sorted(target.rglob("*")) if target.exists() else []
        for path in paths:
            relative = path.relative_to(root).as_posix()
            contained(root, relative)
            if not path.is_file() or path.suffix in EXCLUDED_SUFFIXES:
                continue
            if any(part in {"cache", "saves", "__pycache__"} for part in path.relative_to(root).parts):
                continue
            result[relative] = file_hash(path)
    return result


def take_snapshot(root):
    files = inventory(root)
    signature = digest(json.dumps(files, sort_keys=True).encode())
    value = {"id": "snap_" + signature[:20], "sha256": signature, "created_at": now(), "files": files}
    path = contained(root, f"qa/snapshots/{value['id']}.json")
    if not path.exists():
        write_json(path, value)
    return value

