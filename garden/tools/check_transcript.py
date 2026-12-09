"""Compare native reading beats and optional notes against the original XHTML."""
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

project = Path(__file__).resolve().parents[1]
body = ET.parse(project / "source/original/chapter007.xhtml").getroot().find("{*}body")


def source_text(node):
    if node.tag.endswith("}img"):
        assert node.attrib["src"] == "../Images/image1.jpg"
        return "㝡"
    content = (node.text or "") + "".join(source_text(child) + (child.tail or "") for child in node)
    return "{b}" + content + "{/b}" if node.tag.endswith("}b") else content


original = [source_text(element).strip() for element in body]
original = [text for text in original if text]
script = (project / "game/story.rpy").read_text(encoding="utf-8")
assembled = {}
beat_count = 0
for literal, unit, ordinal in re.findall(r'^    (".*?")(?: \(name="(?:提灯人|余准|艾伯特)"\))? id p(\d+)_(\d+)$', script, re.M):
    assembled.setdefault(int(unit), []).append(json.loads(literal).replace("[[", "["))
    assert int(ordinal) == len(assembled[int(unit)]) - 1
    beat_count += 1
for index, number in enumerate(("one", "two"), start=41):
    literal = re.search(rf"^define folio_note_{number} = (.+)$", script, re.M).group(1)
    assembled[index] = [f"[{index - 40}] " + json.loads(literal)]
assert set(assembled) == set(range(1, len(original) + 1))
for index, text in enumerate(original, start=1):
    assert "".join(assembled[index]) == text, f"Transcript mismatch in source unit {index}"
print(f"Matched {len(original)} XHTML blocks to {beat_count} reading beats and two marginal notes.")
print("Punctuation, repeated quotations, embedded ideographs and emphasis spans match.")
