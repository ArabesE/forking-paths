"""Structural checks are evidence checks, not judgments of artistic merit."""
from __future__ import annotations

from collections import deque
import io
import math
import re
import tokenize

from vn_io import ProjectError, assert_project_tree, contained, file_hash, inventory, read_json, read_units
from vn_engine import execution_error

IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,95}$")
COVERAGE = {"pending", "retained", "adapted", "transferred", "merged", "moved", "omitted"}
KINDS = {"background", "sprite", "cg", "ui", "font", "music", "ambience", "sfx", "voice", "video", "other"}
AUDIO_KINDS = {"music", "ambience", "sfx", "voice"}
IMAGE_KINDS = {"background", "sprite", "cg", "ui"}
CHANNELS = {"music", "ambience", "sound", "voice"}
STAGES = ("analysis", "direction", "script", "slice", "production", "release")
REVIEW_METHODS = {
    "source_comparison", "editorial_reading", "design_comparison",
    "visual_inspection", "audio_listening", "silent_experience_inspection",
    "accessibility_inspection", "runtime_interaction", "core_interaction_testing",
    "continuous_playthrough", "release_inspection", "automated_check", "waveform_analysis",
}
OBSERVATIONAL_METHODS = {
    "editorial_reading", "design_comparison", "visual_inspection", "audio_listening",
    "silent_experience_inspection", "accessibility_inspection", "runtime_interaction",
    "core_interaction_testing", "continuous_playthrough", "release_inspection",
}
REQUIRED_REVIEW_METHODS = {
    "source": {"source_comparison"},
    "literary": {"editorial_reading"},
    "design": {"design_comparison"},
    "visual": {"visual_inspection"},
    "accessibility": {"accessibility_inspection", "runtime_interaction"},
    "runtime": {"runtime_interaction", "core_interaction_testing"},
    "playthrough": {"continuous_playthrough", "runtime_interaction"},
    "human_playtest": {"continuous_playthrough", "runtime_interaction"},
    "release": {"release_inspection", "runtime_interaction"},
}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def scalar(value):
    return type(value) in {str, bool, int, float} and (type(value) is not float or math.isfinite(value))


def same_type(a, b):
    return type(a) is type(b) and scalar(b)


def index_rows(rows, field, label, errors):
    result = {}
    if not isinstance(rows, list):
        errors.append(f"{label}: expected an array.")
        return result
    for row in rows:
        if not isinstance(row, dict):
            errors.append(f"{label}: each row must be an object.")
            continue
        key = row.get(field)
        if not isinstance(key, str) or not IDENTIFIER.fullmatch(key):
            errors.append(f"{label}: invalid {field}: {key!r}.")
        elif key in result:
            errors.append(f"{label}: duplicate {field}: {key}.")
        else:
            result[key] = row
    return result


def load_project(root):
    assert_project_tree(root)
    project = read_json(contained(root, "project.json"))
    if not isinstance(project, dict) or project.get("schema_version") != 1:
        raise ProjectError("Unsupported or missing project schema_version; expected 1.")
    return project


def renpy_sources(root, project=None):
    """Find editable engine inputs; file presence is not engine execution proof."""
    project = project or load_project(root)
    paths = list(contained(root, "game").rglob("*.rpy"))
    mapping = project.get("native_scene_map", {})
    if isinstance(mapping, dict):
        paths.extend(contained(root, rel) for rel in mapping.values() if isinstance(rel, str))
    return [p for p in paths if p.suffix == ".rpy" and p.is_file() and p.stat().st_size]


def editorial_errors(root, units, scenes, project):
    """Check an actual editorial record, never infer spelling or literary merit."""
    relative = "source/editorial-review.json"
    path = contained(root, relative)
    if not path.is_file():
        return ["Missing source/editorial-review.json. To migrate an older project, read the source editorially, record reviewed units and actual anomaly decisions, then rerun the script gate. A byte comparison cannot create a pass."]
    record = read_json(path)
    errors = []
    if not isinstance(record, dict) or record.get("schema_version") != 1:
        return ["source/editorial-review.json must be an object with schema_version 1; migrate it using the current project contract."]
    unit_path = contained(root, "source/units.jsonl")
    if not units or not unit_path.is_file():
        return ["Source editorial review requires an actual imported source before editorial acceptance."]
    if record.get("source_units_sha256") != file_hash(unit_path):
        errors.append("Source editorial review is missing its source_units_sha256 or concerns an older source. Review the changed units and update the actual review; do not just replace the hash.")
    ids = record.get("reviewed_unit_ids")
    if not isinstance(ids, list) or any(not isinstance(uid, str) for uid in ids):
        errors.append("Source editorial review requires reviewed_unit_ids listing the units actually read.")
    elif len(ids) != len(set(ids)) or set(ids) != set(units):
        errors.append("Source editorial review must cover every current source unit exactly once; missing or unknown units remain unreviewed.")

    def source_evidence(rel, label):
        try:
            if not isinstance(rel, str) or not rel.startswith("source/"):
                raise ProjectError(f"{label} must be stored beneath source/ so source-review snapshots track it.")
            evidence = contained(root, rel)
            if not evidence.is_file() or not evidence.stat().st_size:
                raise ProjectError(f"{label} is missing or empty: {rel}")
        except ProjectError as exc:
            errors.append(str(exc))

    source_evidence(record.get("findings_path"), "Source editorial findings")
    anomalies = index_rows(record.get("anomalies"), "id", "source anomalies", errors)
    for aid, anomaly in anomalies.items():
        prefix = f"Source anomaly {aid}"
        uid_list = anomaly.get("unit_ids")
        valid_units = isinstance(uid_list, list) and bool(uid_list) and all(isinstance(uid, str) and uid in units for uid in uid_list)
        if not valid_units:
            errors.append(f"{prefix}: known source unit_ids are required.")
        excerpt = anomaly.get("excerpt")
        if not nonempty(excerpt) or not nonempty(anomaly.get("issue")):
            errors.append(f"{prefix}: quote the suspected text and describe the actual issue.")
        elif valid_units and excerpt not in "".join(units[uid]["text"] for uid in uid_list):
            errors.append(f"{prefix}: excerpt does not occur in the referenced imported source units.")
        decision = anomaly.get("decision")
        if decision not in {"unresolved", "retain", "correct", "annotate"}:
            errors.append(f"{prefix}: decision must be unresolved, retain, correct, or annotate.")
            continue
        if decision == "unresolved":
            errors.append(f"{prefix}: unresolved suspect text blocks the script and release gates; investigate or make an evidenced retention/annotation/correction decision.")
            continue
        if not nonempty(anomaly.get("rationale")):
            errors.append(f"{prefix}: a specific rationale is required, including for faithful retention.")
        evidence = anomaly.get("evidence_paths")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{prefix}: resolved decisions require existing source evidence_paths.")
        else:
            for rel in evidence:
                source_evidence(rel, prefix + " evidence")
        if decision in {"correct", "annotate"}:
            field = "replacement_text" if decision == "correct" else "annotation_text"
            text = anomaly.get(field)
            if not nonempty(text):
                errors.append(f"{prefix}: {field} must record the implemented wording.")
            targets = anomaly.get("scene_ids")
            if not isinstance(targets, list) or not targets or any(not isinstance(sid, str) or sid not in scenes for sid in targets):
                errors.append(f"{prefix}: correction/annotation requires valid implemented scene_ids.")
                continue
            mapped = [sid for sid in targets if valid_units and set(uid_list) & set(scenes[sid].get("source_units", []))]
            if len(mapped) != len(targets):
                errors.append(f"{prefix}: every implemented scene must be mapped to the affected source units; unrelated scene text cannot resolve this anomaly.")
            beats = [b for sid in mapped for b in scenes[sid].get("beats", []) if isinstance(b, dict)]
            beat_ids = anomaly.get("beat_ids", [])
            if not isinstance(beat_ids, list) or any(not isinstance(bid, str) or bid not in {b.get('id') for b in beats} for bid in beat_ids):
                errors.append(f"{prefix}: beat_ids must reference beats in the implemented scenes.")
            elif beat_ids:
                beats = [b for b in beats if b.get("id") in beat_ids]
            if project.get("authoring_mode") == "scene-json" and nonempty(text):
                displayed = []
                for beat in beats:
                    if beat.get("type") == "say":
                        displayed.append(str(beat.get("text", "")))
                    elif beat.get("type") == "choice":
                        displayed.append(str(beat.get("prompt", "")))
                        displayed.extend(str(option.get("text", "")) for option in beat.get("options", []) if isinstance(option, dict))
                actual_text = "\n".join(displayed)
                if text not in actual_text:
                    errors.append(f"{prefix}: {field} is not present in its mapped script text; a planned edit cannot be marked implemented.")
    return errors


def native_audio_hint(path):
    """Conservative syntax hints, with quoted prose/comments excluded.

    Native Python can generate sound dynamically. These hints cannot replace
    the explicit audio_mode declaration and actual listening/inspection.
    """
    groups, current = [], []
    try:
        for token in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline):
            if token.type in {tokenize.NEWLINE, tokenize.ENDMARKER}:
                groups.append(current)
                current = []
            elif token.type not in {tokenize.COMMENT, tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING}:
                current.append(token)
    except (tokenize.TokenError, IndentationError):
        # Keep complete lexical groups; an unsupported native construct remains
        # a review obligation instead of being inferred to mean silence.
        pass
    for tokens in groups:
        code = " ".join("_STRING_" if t.type == tokenize.STRING else t.string for t in tokens)
        if re.match(r"\s*play\s+(?!movie\b)[A-Za-z_]\w*\s+", code) or re.match(r"\s*voice\s+", code):
            return True
        if (re.search(r"\brenpy\s*\.\s*(?:music|sound|audio)\s*\.\s*(?:play|queue)\s*\(", code)
                or re.search(r"\b(?:Play|Queue)\s*\(", code)):
            return True
        if re.search(r"\bconfig\s*\.\s*main_menu_music\s*=", code):
            rhs = tokens[next(i for i, t in enumerate(tokens) if t.string == "=") + 1:]
            if len(rhs) == 1 and rhs[0].string in {"None", "False", '""', "''"}:
                continue
            return True
    return False


def project_uses_audio(root, include_declared=True):
    project = load_project(root)
    if include_declared and project.get("audio_mode") == "sound":
        return True
    if project.get("required_audio"):
        return True
    registry = read_json(contained(root, "assets/registry.json"), {"assets": []})
    if isinstance(registry, dict) and any(isinstance(a, dict) and a.get("kind") in AUDIO_KINDS and a.get("status") == "approved" for a in registry.get("assets", [])):
        return True
    script = read_json(contained(root, "script/scenes.json"), {"scenes": []})
    if isinstance(script, dict) and any(isinstance(b, dict) and b.get("type") == "play" for s in script.get("scenes", []) if isinstance(s, dict) for b in s.get("beats", [])):
        return True
    return any(native_audio_hint(p) for p in renpy_sources(root, project))


def review_method_error(root, review):
    methods = review.get("methods", [])
    if not isinstance(methods, list) or any(not isinstance(m, str) or m not in REVIEW_METHODS for m in methods):
        return "review methods are missing/invalid; redo the applicable observation and migrate with repeated --method (old pass records are not automatically upgraded)"
    methods = set(methods)
    if review.get("result") != "pass":
        return None
    if not methods:
        return "review methods are missing; redo the applicable observation and migrate with repeated --method (old pass records are not automatically upgraded)"
    observations = review.get("observations")
    if not isinstance(observations, list) or not observations or any(not nonempty(o) for o in observations):
        return "a pass requires actual observations recorded with --observed, including what was inspected and what happened"
    if review.get("reviewer", {}).get("type") == "tool" and methods & OBSERVATIONAL_METHODS:
        return "tool-only measurement cannot claim editorial, sensory, or experiential observation; record fail/unverified or obtain an actual capable reviewer"
    kind = review.get("kind")
    required = REQUIRED_REVIEW_METHODS.get(kind)
    if kind == "audio":
        mode = load_project(root).get("audio_mode")
        if mode not in {"sound", "silent"}:
            return "audio_mode is undeclared; inspect the actual design and migrate project.json to audio_mode='sound' or 'silent'. Missing perception stays unverified; no silent pass is inferred"
        if mode == "silent" and project_uses_audio(root, include_declared=False):
            return "declared audio_mode='silent' conflicts with required, registered, or native sound. Resolve the actual design; sound requires audio_listening"
        required = {"audio_listening" if mode == "sound" else "silent_experience_inspection"}
    if required is None:
        return "unknown review kind"
    missing = required - methods
    if missing:
        return "review lacks required actual method(s): " + ", ".join(sorted(missing))
    return None


def validate(root, release=False, state_limit=10000):
    errors, warnings = [], []
    p = load_project(root)
    units = read_units(root)
    u = index_rows(units, "id", "source units", errors)
    for uid, unit in u.items():
        if not isinstance(unit.get("text"), str) or not isinstance(unit.get("locator"), dict):
            errors.append(f"Source {uid}: text and locator are required.")
        elif unit.get("sha256"):
            from vn_io import digest
            if digest(unit["text"].encode()) != unit["sha256"]:
                errors.append(f"Source {uid}: text changed after import; migrate the source deliberately.")
    if not units:
        warnings.append("No source has been imported.")
    if p.get("scope") != "full":
        warnings.append("Project scope is not full; the user must have explicitly requested the reduced scope.")
    if p.get("authoring_mode") not in {"scene-json", "renpy-native"}:
        errors.append("authoring_mode must be scene-json or renpy-native.")
    if p.get("engine") != "renpy":
        errors.append("Ren'Py is mandatory: engine must be 'renpy'. Migrate browser-only or other-engine work into a real Ren'Py project; do not relabel its metadata.")
    data = read_json(contained(root, "script/scenes.json"), {"characters": [], "variables": {}, "scenes": []})
    if not isinstance(data, dict):
        raise ProjectError("script/scenes.json must be an object.")
    characters = index_rows(data.get("characters", []), "id", "characters", errors)
    scenes = index_rows(data.get("scenes", []), "id", "scenes", errors)
    variables = data.get("variables", {})
    if not isinstance(variables, dict):
        errors.append("variables must be an object of scalar initial values.")
        variables = {}
    for key, value in variables.items():
        if not IDENTIFIER.fullmatch(key) or not scalar(value):
            errors.append(f"Invalid variable declaration: {key!r}.")
    for cid, character in characters.items():
        if not nonempty(character.get("name")):
            errors.append(f"Character {cid} has no display name.")

    registry = read_json(contained(root, "assets/registry.json"), {"assets": []})
    if not isinstance(registry, dict):
        raise ProjectError("assets/registry.json must be an object.")
    assets = index_rows(registry.get("assets", []), "id", "assets", errors)
    for aid, asset in assets.items():
        if asset.get("kind") not in KINDS:
            errors.append(f"Asset {aid}: unsupported kind.")
        if asset.get("status") not in {"planned", "draft", "approved", "rejected", "stale"}:
            errors.append(f"Asset {aid}: invalid status.")
        try:
            path = contained(root, asset.get("path"))
            if asset.get("status") == "approved":
                if not path.is_file() or path.stat().st_size == 0:
                    errors.append(f"Approved asset {aid}: actual nonempty file is missing.")
                elif asset.get("sha256") != file_hash(path):
                    errors.append(f"Approved asset {aid}: hash is missing or no longer matches.")
                provenance, rights = asset.get("provenance", {}), asset.get("rights", {})
                if not isinstance(provenance, dict) or not all(nonempty(provenance.get(k)) for k in ("method", "detail")):
                    errors.append(f"Approved asset {aid}: actual provenance is missing.")
                if not isinstance(rights, dict) or rights.get("status") != "cleared" or not nonempty(rights.get("basis")):
                    errors.append(f"Approved asset {aid}: rights basis has not been recorded.")
            elif release and asset.get("required", True):
                errors.append(f"Required asset {aid} is {asset.get('status')}, not approved.")
        except ProjectError as exc:
            errors.append(f"Asset {aid}: {exc}")

    entry = p.get("entry_scene")
    if scenes and entry not in scenes:
        errors.append("entry_scene must reference an existing scene.")
    if not scenes:
        warnings.append("No scenes exist yet; this is not a playable or complete adaptation.")
    beat_ids, option_ids, referenced_assets = set(), set(), set()
    adjacency = {sid: set() for sid in scenes}
    for sid, scene in scenes.items():
        source_ids = scene.get("source_units", [])
        if not isinstance(source_ids, list) or any(not isinstance(x, str) or x not in u for x in source_ids):
            errors.append(f"Scene {sid}: unknown or malformed source_units.")
        if not nonempty(scene.get("purpose")):
            errors.append(f"Scene {sid}: specify its dramatic/literary purpose.")
        knowledge = scene.get("knowledge", {})
        if not isinstance(knowledge, dict) or not all(k in knowledge for k in ("world", "characters", "player", "presentation")):
            errors.append(f"Scene {sid}: four information layers must be recorded.")
        next_id = scene.get("next")
        if next_id is not None:
            if not isinstance(next_id, str) or next_id not in scenes:
                errors.append(f"Scene {sid}: dangling next reference {next_id!r}.")
            else:
                adjacency[sid].add(next_id)
        if type(scene.get("ending", False)) is not bool:
            errors.append(f"Scene {sid}: ending must be a boolean.")
        if scene.get("ending") and next_id is not None:
            errors.append(f"Scene {sid}: an ending cannot also have next.")
        beats = scene.get("beats", [])
        if not isinstance(beats, list):
            errors.append(f"Scene {sid}: beats must be an array.")
            continue
        if not beats and p.get("authoring_mode") == "scene-json":
            errors.append(f"Scene {sid} has no executable beats.")
        choice_seen = False
        for bi, beat in enumerate(beats):
            if not isinstance(beat, dict):
                errors.append(f"Scene {sid}: beat must be an object.")
                continue
            bid = beat.get("id")
            if not isinstance(bid, str) or not IDENTIFIER.fullmatch(bid) or bid in beat_ids:
                errors.append(f"Scene {sid}: beat ID is invalid or duplicated: {bid!r}.")
            else:
                beat_ids.add(bid)
            kind = beat.get("type")
            prefix = f"Beat {bid}"
            if kind == "say":
                if not isinstance(beat.get("text"), str) or not beat["text"]:
                    errors.append(f"{prefix}: dialogue text is missing.")
                if beat.get("speaker") is not None and beat.get("speaker") not in characters:
                    errors.append(f"{prefix}: unknown speaker.")
            elif kind in {"scene", "show", "hide", "play"}:
                aid = beat.get("asset")
                if not isinstance(aid, str) or aid not in assets:
                    errors.append(f"{prefix}: missing asset reference {aid!r}.")
                else:
                    referenced_assets.add(aid)
                    expected = AUDIO_KINDS if kind == "play" else IMAGE_KINDS
                    if assets[aid].get("kind") not in expected:
                        errors.append(f"{prefix}: wrong asset kind for {kind}.")
                    if release and assets[aid].get("status") != "approved":
                        errors.append(f"{prefix}: referenced asset {aid} is not approved.")
                if kind == "play":
                    if beat.get("channel", "music") not in CHANNELS or type(beat.get("loop", False)) is not bool:
                        errors.append(f"{prefix}: invalid audio channel or loop flag.")
                if kind == "show" and beat.get("position", "center") not in {"left", "center", "right"}:
                    errors.append(f"{prefix}: unsupported prototype position; use project-specific staging for other placement.")
            elif kind == "stop":
                if beat.get("channel") not in CHANNELS:
                    errors.append(f"{prefix}: invalid audio channel.")
            elif kind == "pause":
                seconds = beat.get("seconds")
                if type(seconds) not in {int, float} or not math.isfinite(seconds) or seconds < 0:
                    errors.append(f"{prefix}: pause seconds must be a finite nonnegative number.")
            elif kind == "set":
                key = beat.get("variable")
                if key not in variables or not same_type(variables.get(key), beat.get("value")):
                    errors.append(f"{prefix}: assignment must match a declared variable type.")
            elif kind == "choice":
                choice_seen = True
                if bi != len(beats) - 1 or next_id is not None or scene.get("ending"):
                    errors.append(f"{prefix}: choice must terminate a scene, without next or ending.")
                options = beat.get("options")
                if not isinstance(options, list) or not options:
                    errors.append(f"{prefix}: choices require options.")
                    continue
                if not isinstance(beat.get("prompt", ""), str):
                    errors.append(f"{prefix}: prompt must be text.")
                for option in options:
                    if not isinstance(option, dict):
                        errors.append(f"{prefix}: option must be an object.")
                        continue
                    oid = option.get("id")
                    if not isinstance(oid, str) or not IDENTIFIER.fullmatch(oid) or oid in option_ids:
                        errors.append(f"{prefix}: option ID invalid or duplicated: {oid!r}.")
                    else:
                        option_ids.add(oid)
                    if not nonempty(option.get("text")):
                        errors.append(f"{prefix}: option text missing.")
                    target = option.get("target")
                    if not isinstance(target, str) or target not in scenes:
                        errors.append(f"{prefix}: dangling choice target {target!r}.")
                    else:
                        adjacency[sid].add(target)
                    when = option.get("when")
                    if when is not None:
                        if not isinstance(when, dict) or when.get("variable") not in variables or not same_type(variables.get(when.get("variable")), when.get("equals")):
                            errors.append(f"{prefix}: invalid typed condition.")
                    assignments = option.get("set", {})
                    if not isinstance(assignments, dict) or any(k not in variables or not same_type(variables.get(k), v) for k, v in assignments.items()):
                        errors.append(f"{prefix}: invalid typed option assignments.")
            else:
                errors.append(f"{prefix}: unsupported beat type {kind!r}; implement the expression explicitly, do not silently drop it.")
        if not choice_seen and next_id is None and not scene.get("ending") and p.get("authoring_mode") == "scene-json":
            errors.append(f"Scene {sid}: terminal scene must explicitly mark ending=true.")
    reachable = set()
    queue = deque([entry] if isinstance(entry, str) and entry in scenes else [])
    while queue:
        sid = queue.popleft()
        if sid not in reachable:
            reachable.add(sid)
            queue.extend(adjacency[sid])
    for sid in scenes.keys() - reachable:
        errors.append(f"Scene {sid} is structurally unreachable from entry_scene.")

    coverage = read_json(contained(root, "source/coverage.json"), [])
    coverage_index = index_rows(coverage, "unit_id", "coverage", errors)
    covered = 0
    for uid, record in coverage_index.items():
        if uid not in u:
            errors.append(f"Coverage has unknown source unit {uid}.")
        state = record.get("status")
        if state not in COVERAGE:
            errors.append(f"Coverage {uid}: invalid status.")
        if state != "pending":
            targets = record.get("scene_ids", [])
            if not nonempty(record.get("rationale")):
                errors.append(f"Coverage {uid}: a concrete adaptation rationale is required.")
            if not isinstance(targets, list) or any(not isinstance(t, str) or t not in scenes for t in targets):
                errors.append(f"Coverage {uid}: invalid scene reference.")
            elif state != "omitted" and not targets:
                errors.append(f"Coverage {uid}: mapped scenes are required.")
            elif isinstance(targets, list):
                for target in targets:
                    if target in scenes and uid not in scenes[target].get("source_units", []):
                        errors.append(f"Coverage {uid}: scene {target} does not declare the same source association.")
            if record.get("reviewed") is True and state in COVERAGE:
                covered += 1
            elif release:
                errors.append(f"Coverage {uid}: editorial review is incomplete.")
        elif release:
            errors.append(f"Coverage {uid}: source content is still pending.")
    for uid in u.keys() - coverage_index.keys():
        errors.append(f"Source unit {uid} has no coverage record.")
    for sid, scene in scenes.items():
        for uid in scene.get("source_units", []) if isinstance(scene.get("source_units"), list) else []:
            record = coverage_index.get(uid, {}) if isinstance(uid, str) else {}
            if record.get("status") not in {None, "pending"} and sid not in record.get("scene_ids", []):
                errors.append(f"Scene {sid}: source association {uid} is missing from its coverage record.")

    log = read_json(contained(root, "source/reading-log.json"), [])
    read_ids = set()
    if not isinstance(log, list):
        errors.append("Reading log must be an array.")
        log = []
    for item in log:
        if not isinstance(item, dict) or not isinstance(item.get("unit_ids"), list):
            errors.append("Malformed reading log entry.")
            continue
        try:
            note = contained(root, item.get("notes_path"))
            if not note.is_file() or not note.stat().st_size:
                errors.append("Reading log points to a missing or empty note.")
                continue
            for uid in item["unit_ids"]:
                if not isinstance(uid, str) or uid not in u:
                    errors.append(f"Reading log references unknown unit {uid!r}.")
                else:
                    read_ids.add(uid)
        except ProjectError as exc:
            errors.append(str(exc))

    task_data = read_json(contained(root, "state/tasks.json"), {"tasks": []})
    if not isinstance(task_data, dict):
        raise ProjectError("state/tasks.json must be an object.")
    tasks = index_rows(task_data.get("tasks", []), "id", "tasks", errors)
    for tid, task in tasks.items():
        if task.get("status") not in {"todo", "in_progress", "uncertain", "done", "blocked", "stale"}:
            errors.append(f"Task {tid}: invalid status.")
        outputs = task.get("outputs", [])
        if not isinstance(outputs, list):
            errors.append(f"Task {tid}: outputs must be an array.")
            continue
        for output in outputs:
            try:
                file = contained(root, output)
                if task.get("status") == "done" and (not file.is_file() or not file.stat().st_size):
                    errors.append(f"Task {tid}: done output {output} is missing/empty.")
            except ProjectError as exc:
                errors.append(str(exc))
        if task.get("status") == "done" and (not outputs or not nonempty(task.get("evidence"))):
            errors.append(f"Task {tid}: completion needs actual outputs and evidence.")
        if release and task.get("required", True) and task.get("status") != "done":
            errors.append(f"Required task {tid} is incomplete.")

    state_metrics = {"state_exploration": "not_run"}
    if p.get("authoring_mode") == "renpy-native":
        mapping = p.get("native_scene_map", {})
        if not isinstance(mapping, dict):
            errors.append("native_scene_map must be an object.")
            mapping = {}
        for sid in scenes:
            try:
                path = contained(root, mapping.get(sid))
                if path.suffix != ".rpy" or not path.is_file():
                    errors.append(f"Native scene {sid}: missing mapped .rpy source.")
            except ProjectError as exc:
                errors.append(f"Native scene {sid}: {exc}")
        warnings.append("Native mode: Python checks do not prove native control flow, text coverage or runtime behavior. Inspect and run the actual engine.")
    elif scenes and not errors:
        state_metrics = explore_states(scenes, variables, entry, state_limit, errors, warnings)
    if release:
        if not units or not scenes:
            errors.append("Release requires source and complete scenes.")
        if len(read_ids) != len(u):
            errors.append("Full-source reading is not documented.")
        if covered != len(u):
            errors.append("Full adaptation coverage has not been reviewed.")
        errors.extend(editorial_errors(root, u, scenes, p))
        if not renpy_sources(root, p):
            errors.append("Release requires actual nonempty .rpy source. An HTML file or scene index alone is not a Ren'Py project.")
        if not nonempty(p.get("engine_version")) or not isinstance(p.get("targets"), list) or not p["targets"]:
            errors.append("Release needs a verified engine_version and explicit target platforms.")
        if p.get("ui_status") != "designed":
            errors.append("The engineering UI scaffold has not been replaced or explicitly adapted and reviewed as this work's design.")
        if p.get("required_audio") and not any(a.get("kind") in AUDIO_KINDS and a.get("status") == "approved" for a in assets.values()):
            errors.append("The project requires audio but has no approved audio file.")
        if str(p.get("language", "")).lower().startswith(("zh", "ja", "ko")):
            font = assets.get(p.get("font_asset"), {})
            if font.get("kind") != "font" or font.get("status") != "approved":
                errors.append("CJK release requires a registered, approved font and glyph/layout review.")
        defects = read_json(contained(root, "qa/defects.json"), [])
        if not isinstance(defects, list):
            errors.append("Defects must be an array.")
        else:
            for defect in defects:
                if not isinstance(defect, dict):
                    errors.append("Malformed defect record.")
                elif defect.get("severity") in {"blocker", "major"} and defect.get("status") != "verified":
                    errors.append(f"Unverified {defect.get('severity')} defect: {defect.get('id')}.")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "metrics": {"source_units": len(u), "read_units": len(read_ids), "reviewed_coverage_units": covered,
                        "scenes": len(scenes), "reachable_scenes": len(reachable), "assets": len(assets),
                        "approved_assets": sum(a.get("status") == "approved" for a in assets.values()),
                        "tasks": len(tasks), **state_metrics}}


def explore_states(scenes, variables, entry, limit, errors, warnings):
    keys = sorted(variables)
    initial = (entry, tuple(variables[k] for k in keys))
    queue, visited, reverse, endings = deque([initial]), set(), {}, set()
    while queue and len(visited) < limit:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        sid, values = node
        state = dict(zip(keys, values))
        scene, successors = scenes[sid], []
        for beat in scene["beats"]:
            if beat["type"] == "set":
                state[beat["variable"]] = beat["value"]
            elif beat["type"] == "choice":
                for option in beat["options"]:
                    when = option.get("when")
                    if when and state[when["variable"]] != when["equals"]:
                        continue
                    changed = {**state, **option.get("set", {})}
                    successors.append((option["target"], tuple(changed[k] for k in keys)))
                if not successors:
                    errors.append(f"Reachable state at {sid} offers no available choice.")
        if scene.get("next"):
            successors.append((scene["next"], tuple(state[k] for k in keys)))
        if scene.get("ending"):
            endings.add(node)
        for successor in successors:
            reverse.setdefault(successor, set()).add(node)
            if successor not in visited:
                queue.append(successor)
    complete = not queue
    if not complete:
        warnings.append(f"State exploration reached its {limit} state budget; this is not exhaustive path coverage.")
    else:
        ending_reachable, pending = set(endings), deque(endings)
        while pending:
            node = pending.popleft()
            for parent in reverse.get(node, ()):
                if parent not in ending_reachable:
                    ending_reachable.add(parent)
                    pending.append(parent)
        for sid in sorted({sid for sid, _ in visited - ending_reachable}):
            errors.append(f"A reachable state in {sid} cannot reach any declared ending.")
        actual_scenes = {sid for sid, _ in visited}
        for sid in sorted(scenes.keys() - actual_scenes):
            errors.append(f"Scene {sid} is unreachable under the actual declared conditions.")
    return {"state_exploration": "complete" if complete else "bounded", "explored_states": len(visited),
            "reachable_ending_states": len(endings)}


REVIEW_INPUTS = {
    "source": ("source", "direction/source-analysis.md", "direction/characters.md"),
    "literary": ("source", "script", "direction/characters.md", "direction/creative-direction.md", "game"),
    "design": ("source", "direction", "project.json"),
    "visual": ("script", "assets", "game", "direction/visual-direction.md"),
    "audio": ("project.json", "script", "assets", "game", "direction/audio-direction.md"),
    "accessibility": ("project.json", "game", "script", "assets"),
}


def relevant(files, roots):
    return {k: v for k, v in files.items() if any(k == root.rstrip("/") or k.startswith(root.rstrip("/") + "/") for root in roots)}


def review_status(root, review, current=None):
    if not isinstance(review, dict):
        return False, "review is not an object"
    if review.get("stale") or review.get("result") != "pass":
        return False, "not a current pass"
    reviewer = review.get("reviewer", {})
    if not isinstance(reviewer, dict) or reviewer.get("type") not in {"agent", "human", "tool"} or not nonempty(reviewer.get("name")):
        return False, "reviewer identity/type missing"
    if review.get("kind") == "human_playtest" and reviewer.get("type") != "human":
        return False, "an agent/tool cannot be recorded as a human playtester"
    if not nonempty(review.get("findings")) or review.get("scope") not in {"full", "slice"}:
        return False, "scope or actual findings missing"
    method_error = review_method_error(root, review)
    if method_error:
        return False, method_error
    evidence = review.get("evidence_paths")
    if not isinstance(evidence, list) or not evidence:
        return False, "evidence paths missing"
    try:
        evidence_hashes = review.get("evidence_sha256", {})
        if not isinstance(evidence_hashes, dict):
            return False, "invalid evidence hashes"
        for rel in evidence:
            path = contained(root, rel)
            if not path.is_file() or not path.stat().st_size:
                return False, f"evidence missing/empty: {rel}"
            if evidence_hashes.get(rel) != file_hash(path):
                return False, f"evidence changed or was never hashed: {rel}"
        sid = review.get("snapshot_id")
        if not isinstance(sid, str) or not IDENTIFIER.fullmatch(sid):
            return False, "invalid snapshot ID"
        snap = read_json(contained(root, f"qa/snapshots/{sid}.json"))
        if not isinstance(snap, dict) or not isinstance(snap.get("files"), dict):
            return False, "invalid snapshot"
        current = current if current is not None else inventory(root)
        roots = REVIEW_INPUTS.get(review.get("kind"))
        if roots:
            roots = list(roots)
            kind = review.get("kind")
            if kind in {"source", "literary", "design"}:
                readings = read_json(contained(root, "source/reading-log.json"), [])
                if isinstance(readings, list):
                    roots.extend(r["notes_path"] for r in readings if isinstance(r, dict) and isinstance(r.get("notes_path"), str))
            if kind in {"visual", "audio", "accessibility"}:
                registry = read_json(contained(root, "assets/registry.json"), {"assets": []})
                if isinstance(registry, dict) and isinstance(registry.get("assets"), list):
                    roots.extend(a["path"] for a in registry["assets"] if isinstance(a, dict) and isinstance(a.get("path"), str))
            if kind == "literary":
                native = load_project(root).get("native_scene_map", {})
                if isinstance(native, dict):
                    roots.extend(v for v in native.values() if isinstance(v, str))
            fresh = relevant(snap["files"], roots) == relevant(current, roots)
        else:
            fresh = snap["files"] == current
        if not fresh:
            return False, "reviewed inputs changed after the snapshot"
    except ProjectError as exc:
        return False, str(exc)
    return True, "current"


GATE_FILES = {
    "analysis": ["direction/source-analysis.md", "direction/characters.md", "source/extraction-review.md"],
    "direction": ["direction/creative-direction.md", "direction/experience-design.md", "direction/production-plan.md"],
    "script": [],
    "slice": ["direction/slice-plan.md"],
    "production": [],
    "release": ["release/README.md", "direction/save-compatibility.md"],
}
GATE_REVIEWS = {
    "analysis": ["source"], "direction": ["design"], "script": ["literary"],
    "slice": ["visual", "audio", "accessibility", "runtime"],
    "production": ["playthrough"], "release": ["release"],
}


def gate(root, stage):
    if stage not in STAGES:
        raise ProjectError(f"Unknown gate: {stage}")
    result = validate(root, release=stage == "release")
    errors = result["errors"]
    index = STAGES.index(stage)
    for name in STAGES[:index + 1]:
        for rel in GATE_FILES[name]:
            path = contained(root, rel)
            if not path.is_file() or not path.stat().st_size:
                errors.append(f"Gate {stage}: missing nonempty artifact {rel}.")
    metrics = result["metrics"]
    if not metrics["source_units"] or metrics["read_units"] != metrics["source_units"]:
        errors.append("Gate requires documented reading of every imported source unit.")
    if index >= STAGES.index("script"):
        if not metrics["scenes"] or metrics["reviewed_coverage_units"] != metrics["source_units"]:
            errors.append("Gate requires whole-work scenes and reviewed coverage for every source unit.")
        if stage != "release":
            script = read_json(contained(root, "script/scenes.json"))
            source = {u["id"]: u for u in read_units(root)}
            scenes = {s["id"]: s for s in script.get("scenes", []) if isinstance(s, dict) and isinstance(s.get("id"), str)}
            errors.extend(editorial_errors(root, source, scenes, load_project(root)))
    current, reviews, invalid = inventory(root), [], []
    directory = contained(root, "qa/reviews")
    for path in sorted(directory.glob("*.json")):
        contained(root, path.relative_to(root).as_posix())
        review = read_json(path)
        valid, reason = review_status(root, review, current)
        if valid:
            reviews.append(review)
        else:
            invalid.append({"file": path.name, "reason": reason})
    required = [kind for name in STAGES[:index + 1] for kind in GATE_REVIEWS[name]]
    p = load_project(root)
    if stage == "release" and p.get("public_release"):
        required.append("human_playtest")
    for kind in required:
        allow_slice = stage == "slice" and kind in {"visual", "audio", "accessibility", "runtime"}
        if not any(r.get("kind") == kind and (r.get("scope") == "full" or allow_slice) for r in reviews):
            errors.append(f"Gate {stage}: current {kind} review with appropriate scope is missing.")
    if index >= STAGES.index("slice"):
        runs, invalid_runs = [], []
        if not renpy_sources(root, p):
            errors.append("A playable slice or delivery requires actual nonempty Ren'Py .rpy source; an HTML reader cannot satisfy this gate.")
        for path in contained(root, "qa/tool-runs").glob("*.json"):
            record = read_json(path)
            reason = execution_error(root, p, record, current)
            if reason is None:
                runs.append(record)
            else:
                invalid_runs.append({"file": path.name, "reason": reason})
        for kind in ({"playtest", "build"} if stage == "release" else {"playtest"}):
            if not any(r.get("kind") == kind for r in runs):
                errors.append(f"No successful recorded Ren'Py {kind} for current inputs exists. Rerun the actual SDK with --renpy-sdk and --engine-provenance; lint, arbitrary commands, and screenshots cannot substitute.")
        result["invalid_runs"] = invalid_runs
    result.update({"ok": not errors, "stage": stage, "invalid_reviews": invalid,
                   "human_playtest_verified": any(r.get("kind") == "human_playtest" and r.get("scope") == "full" for r in reviews)})
    return result

