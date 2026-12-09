"""Compare canonical import units to the chapter in the original EPUB."""
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

project = Path(__file__).resolve().parents[1]
with ZipFile(project / "source/original/supplied.epub") as edition:
    toc = ElementTree.fromstring(edition.read("OEBPS/toc.ncx"))
    story = next(point for point in toc.findall(".//{*}navPoint")
                 if point.findtext("{*}navLabel/{*}text") == "小径分岔的花园")
    chapter = story.find("{*}content").attrib["src"].split("#")[0]
    raw = edition.read("OEBPS/" + chapter)
    body = ElementTree.fromstring(raw).find("{*}body")
    images = body.findall(".//{*}img")
    for image in images:
        assert image.attrib["src"] == "../Images/image1.jpg"
        image.text = "㝡"
    assert (project / "source/edition/image1.jpg").read_bytes() == edition.read("OEBPS/Images/image1.jpg")
    assert raw == (project / "source/edition/chapter007.xhtml").read_bytes()

blocks = [text for child in body if (text := "".join(child.itertext()).strip())]
units = [json.loads(line)["text"].rstrip("\n") for line in
         (project / "source/units.jsonl").read_text().splitlines()]
assert units == blocks
print(f"{len(blocks)} nonempty blocks exactly agree after removal of block separators.")
print(f"{len(images)} inline glyphs. {len(body.findall('.//{*}b'))} bold spans. "
      f"{len(body.findall('.//{*}sup'))} superscript note references.")
