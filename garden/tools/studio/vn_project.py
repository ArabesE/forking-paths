#!/usr/bin/env python3
"""Project tools for Novel Visual Studio. No service credentials are required."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
import zipfile
import xml.etree.ElementTree as ET

from vn_io import (ProjectError, contained, extract_source, file_hash, inventory,
                   now, read_json, take_snapshot, write_json, write_text)
from vn_checks import REVIEW_METHODS, STAGES, gate, load_project, review_method_error, review_status, validate
from vn_engine import capture_engine, execution_error, version_number


def init_project(args):
    root = args.project
    if (root / "project.json").exists():
        raise ProjectError("Project already exists. Resume it; init will not overwrite it.")
    if root.exists() and any(root.iterdir()):
        raise ProjectError("Choose an empty directory to avoid overwriting existing work.")
    slug = args.id
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ProjectError("Project ID must be lowercase kebab-case.")
    for rel in ("source/original", "source/notes", "direction", "script", "assets",
                "state", "qa/reviews", "qa/snapshots", "qa/tool-runs", "game", "release"):
        contained(root, rel).mkdir(parents=True, exist_ok=True)
    value = {"schema_version": 1, "id": slug, "title": args.title, "language": args.language,
             "scope": "full", "authoring_mode": "scene-json", "engine": "renpy",
             "engine_version": None, "targets": [], "entry_scene": None,
             "required_audio": False, "audio_mode": None, "public_release": False, "ui_status": "scaffold",
             "font_asset": None, "native_scene_map": {}, "additional_inputs": []}
    write_json(root / "project.json", value)
    for rel, data in {
        "source/coverage.json": [], "source/reading-log.json": [],
        "script/scenes.json": {"characters": [], "variables": {}, "scenes": []},
        "assets/registry.json": {"assets": []}, "state/tasks.json": {"tasks": []},
        "state/dependencies.json": {"edges": []}, "qa/defects.json": []
    }.items():
        write_json(contained(root, rel), data)
    return {"ok": True, "project": str(root), "next": "Import the complete source, probe actual tools, and read the source before selecting a design."}


def import_source(args):
    load_project(args.project)
    root, source = args.project, args.source.resolve()
    if (root / "source/units.jsonl").exists():
        raise ProjectError("A source is already imported. Preserve stable IDs and perform an explicit version migration; no blind replacement is offered.")
    if not source.is_file():
        raise ProjectError("Source file does not exist.")
    units, warnings = extract_source(source, args.encoding)
    original = contained(root, "source/original/" + source.name)
    if original.exists():
        raise ProjectError("The source destination already exists; inspect the interrupted import before retrying.")
    shutil.copy2(source, original)
    write_text(root / "source/units.jsonl", "".join(json.dumps(u, ensure_ascii=False) + "\n" for u in units))
    write_json(root / "source/coverage.json", [
        {"unit_id": u["id"], "status": "pending", "scene_ids": [], "rationale": "", "reviewed": False}
        for u in units])
    record = {"source_file": original.relative_to(root).as_posix(), "sha256": file_hash(original),
              "imported_at": now(), "encoding": args.encoding, "units": len(units),
              "characters": sum(len(u["text"]) for u in units),
              "warnings": warnings, "extraction_review_required": True}
    write_json(root / "source/import.json", record)
    return {"ok": True, **record, "next": "Compare the extraction against the original and document the result in source/extraction-review.md. Reading and adaptation are still pending."}


def invalidate(args):
    root = args.project
    load_project(root)
    dependencies = read_json(root / "state/dependencies.json")
    edges = dependencies.get("edges") if isinstance(dependencies, dict) else None
    if not isinstance(edges, list):
        raise ProjectError("Dependencies must contain an edges array.")
    affected, pending = set(args.node), list(args.node)
    graph = {}
    for edge in edges:
        if not isinstance(edge, dict) or not all(isinstance(edge.get(k), str) for k in ("from", "to")):
            raise ProjectError("Malformed dependency edge.")
        graph.setdefault(edge["from"], set()).add(edge["to"])
    while pending:
        for child in graph.get(pending.pop(), ()):
            if child not in affected:
                affected.add(child)
                pending.append(child)
    for rel, key, prefix in [("assets/registry.json", "assets", "asset:"), ("state/tasks.json", "tasks", "task:")]:
        data = read_json(root / rel)
        for item in data[key]:
            if prefix + item["id"] in affected:
                item["status"] = "stale"
                item["stale_reason"] = args.reason
        write_json(root / rel, data)
    for path in (root / "qa/reviews").glob("*.json"):
        item = read_json(path)
        if "review:" + item.get("id", "") in affected:
            item["stale"] = True
            item["stale_reason"] = args.reason
            write_json(path, item)
    path = root / "state/invalidations.json"
    log = read_json(path, [])
    event = {"at": now(), "roots": args.node, "affected": sorted(affected), "reason": args.reason}
    log.append(event)
    write_json(path, log)
    return {"ok": True, **event, "note": "Unregistered dependencies cannot be inferred. Snapshot checks also detect changed files."}


def record_run(args):
    project = load_project(args.project)
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise ProjectError("Pass an actual reviewed command after --. No command is inferred.")
    if args.timeout <= 0:
        raise ProjectError("timeout must be positive.")
    identifier = "run_" + uuid.uuid4().hex[:16]
    sdk, provenance = getattr(args, "renpy_sdk", None), getattr(args, "engine_provenance", None)
    identity = None
    if bool(sdk) != bool(provenance):
        raise ProjectError("Use --renpy-sdk and --engine-provenance together for an identifiable engine run.")
    if sdk:
        if project.get("engine") != "renpy":
            raise ProjectError("Ren'Py is mandatory. Migrate the actual project before recording engine acceptance.")
        command, identity = capture_engine(args.project, command, sdk, provenance,
                                           identifier, args.kind, args.timeout)
        if version_number(project.get("engine_version")) != version_number(identity["version"]):
            raise ProjectError("The probed SDK version differs from project.engine_version. Record the verified version and revalidate affected inputs before retrying.")
    snap = take_snapshot(args.project)
    record = {"id": identifier, "label": args.label, "kind": args.kind,
              "command": command, "cwd": str(args.project), "started_at": now(),
              "snapshot_id": snap["id"], "status": "running", "exit_code": None,
              "engine": identity}
    target = args.project / "qa/tool-runs" / f"{identifier}.json"
    write_json(target, record)
    try:
        completed = subprocess.run(command, cwd=args.project, capture_output=True,
                                   text=True, errors="replace", timeout=args.timeout, shell=False)
        record.update(status="completed", exit_code=completed.returncode)
        stdout, stderr = completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as exc:
        record.update(status="timeout", exit_code=None)
        stdout, stderr = exc.stdout or b"", exc.stderr or b""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", "replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
    except OSError as exc:
        record.update(status="failed_to_start", exit_code=None)
        stdout, stderr = "", str(exc)
    log_path = args.project / "qa/tool-runs" / f"{identifier}.log"
    write_text(log_path, "STDOUT\n" + stdout + "\nSTDERR\n" + stderr)
    record.update(finished_at=now(), log_path=log_path.relative_to(args.project).as_posix(),
                  log_sha256=file_hash(log_path), inputs_unchanged=snap["files"] == inventory(args.project))
    if identity is not None:
        record["engine_evidence_error"] = execution_error(args.project, project, record, inventory(args.project))
        record["engine_evidence_valid"] = record["engine_evidence_error"] is None
    write_json(target, record)
    return {"ok": record["status"] == "completed" and record["exit_code"] == 0 and record.get("engine_evidence_valid", True),
            **record, "note": "This records command execution and supplied provenance, not SDK authenticity or experience quality. Runs without bound Ren'Py identity cannot satisfy engine gates. A reviewer must inspect the actual log, origin and runtime behavior."}


def record_review(args):
    root = args.project
    load_project(root)
    findings = contained(root, args.findings_file).read_text(encoding="utf-8").strip()
    if not findings:
        raise ProjectError("Actual review findings are required.")
    if args.kind == "human_playtest" and args.reviewer_type != "human":
        raise ProjectError("An agent/tool cannot be recorded as a human playtester.")
    methods = list(dict.fromkeys(getattr(args, "method", []) or []))
    observations = getattr(args, "observed", []) or []
    proposed = {"kind": args.kind, "result": args.result, "methods": methods,
                "observations": observations, "reviewer": {"type": args.reviewer_type}}
    method_error = review_method_error(root, proposed)
    if method_error:
        raise ProjectError(method_error)
    evidence = list(dict.fromkeys([args.findings_file, *args.evidence]))
    hashes = {}
    for rel in evidence:
        path = contained(root, rel)
        if not path.is_file() or not path.stat().st_size:
            raise ProjectError(f"Missing/empty evidence: {rel}")
        hashes[rel] = file_hash(path)
    snap = take_snapshot(root)
    identifier = "review_" + uuid.uuid4().hex[:16]
    record = {"id": identifier, "kind": args.kind, "scope": args.scope, "result": args.result,
              "reviewer": {"type": args.reviewer_type, "name": args.reviewer},
              "snapshot_id": snap["id"], "evidence_paths": evidence, "evidence_sha256": hashes,
              "methods": methods, "observations": observations,
              "findings": findings, "created_at": now()}
    write_json(root / "qa/reviews" / f"{identifier}.json", record)
    return {"ok": True, "review_id": identifier, "snapshot_id": snap["id"],
            "note": "Recorded the supplied review. This command does not perform the review or certify its conclusions."}


def freeze(args):
    root = args.project
    result = gate(root, "release")
    if not result["ok"]:
        return result
    snap = take_snapshot(root)
    project = load_project(root)
    evidence = {}
    for rel in ("state/tasks.json", "qa/defects.json", "release/README.md"):
        path = contained(root, rel)
        if not path.is_file():
            raise ProjectError(f"Release bookkeeping is missing: {rel}")
        evidence[rel] = file_hash(path)
    for folder in ("qa/reviews", "qa/tool-runs"):
        for path in contained(root, folder).rglob("*"):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                contained(root, rel)
                evidence[rel] = file_hash(path)
    for path in (root / "qa/reviews").glob("*.json"):
        review = read_json(path)
        if review_status(root, review, snap["files"])[0]:
            for rel in review["evidence_paths"]:
                evidence[rel] = file_hash(contained(root, rel))
    packages = {}
    for rel in args.package:
        path = contained(root, rel)
        if not path.is_file() or not path.stat().st_size:
            raise ProjectError(f"Release package is missing/empty: {rel}")
        if not rel.startswith("release/") or rel.endswith("manifest.json"):
            raise ProjectError("Release packages must be files under release/, distinct from the manifest.")
        if path.suffix.lower() in {".html", ".htm"}:
            raise ProjectError("A standalone HTML file is not a complete Ren'Py distribution. Package the actual desktop build or the complete Ren'Py Web export with its runtime files.")
        packages[rel] = file_hash(path)
    if not packages:
        raise ProjectError("Pass at least one real built package with --package. A manifest is not a playable release.")
    value = {"schema_version": 1, "created_at": now(), "snapshot_id": snap["id"],
             "project_id": project["id"], "engine_version": project["engine_version"],
             "targets": project["targets"], "files": snap["files"], "evidence": evidence,
             "packages": packages, "human_playtest_verified": result["human_playtest_verified"],
             "public_release": bool(project.get("public_release")),
             "delivery_status": "release_candidate" if project.get("public_release") else "reviewed_candidate"}
    target = root / "release/manifest.json"
    if target.exists():
        previous = read_json(target)
        archive = root / "release/manifests" / (previous.get("snapshot_id", "previous") + ".json")
        if archive.exists() and read_json(archive) != previous:
            archive = archive.with_name(archive.stem + "_" + uuid.uuid4().hex[:8] + ".json")
        write_json(archive, previous)
    write_json(target, value)
    return {"ok": True, "manifest": str(target), "snapshot_id": snap["id"],
            "packages": list(packages), "human_playtest_verified": result["human_playtest_verified"],
            "delivery_status": value["delivery_status"],
            "note": "Frozen local delivery. This does not publish to a store or certify untested target devices."}


def verify_freeze(args):
    root = args.project
    load_project(root)
    manifest = read_json(root / "release/manifest.json")
    if not isinstance(manifest, dict) or any(not isinstance(manifest.get(k), dict) for k in ("files", "evidence", "packages")):
        raise ProjectError("Release manifest must contain files, evidence, and packages objects.")
    errors = []
    current = inventory(root)
    if current != manifest.get("files"):
        expected = manifest.get("files", {})
        changed = sorted(k for k in set(current) | set(expected) if current.get(k) != expected.get(k))
        errors.append({"changed_inputs": changed})
    for section in ("evidence", "packages"):
        for rel, sha in manifest.get(section, {}).items():
            path = contained(root, rel)
            if not path.is_file() or file_hash(path) != sha:
                errors.append({"changed_" + section: rel})
    if not manifest.get("packages"):
        errors.append("No package is frozen.")
    return {"ok": not errors, "errors": errors, "snapshot_id": manifest.get("snapshot_id")}


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    subs = ap.add_subparsers(dest="action", required=True)
    for name in ("init", "import-source", "status", "check", "gate", "snapshot", "invalidate",
                 "compile-renpy", "record-run", "record-review", "freeze", "verify-freeze"):
        sub = subs.add_parser(name)
        sub.add_argument("--project", type=lambda x: Path(x).expanduser().resolve(), required=True)
        if name == "init":
            sub.add_argument("--id", required=True)
            sub.add_argument("--title", required=True)
            sub.add_argument("--language", default="en")
        elif name == "import-source":
            sub.add_argument("--source", type=Path, required=True)
            sub.add_argument("--encoding", default="utf-8-sig")
        elif name == "check":
            sub.add_argument("--release", action="store_true")
            sub.add_argument("--state-limit", type=int, default=10000)
        elif name == "gate":
            sub.add_argument("--stage", choices=STAGES, required=True)
        elif name == "invalidate":
            sub.add_argument("--node", action="append", required=True)
            sub.add_argument("--reason", required=True)
        elif name == "compile-renpy":
            sub.add_argument("--allow-draft", action="store_true", help="Allow existing unapproved media for a prototype; never certifies release readiness.")
        elif name == "record-run":
            sub.add_argument("--label", required=True)
            sub.add_argument("--kind", choices=("lint", "build", "playtest", "other"), default="other")
            sub.add_argument("--timeout", type=int, default=300)
            sub.add_argument("--renpy-sdk", type=Path, help="Real installed Ren'Py SDK; required with engine provenance for qualifying engine evidence.")
            sub.add_argument("--engine-provenance", help="Existing direction/*.json recording engine='renpy', actual source, and origin verification.")
            sub.add_argument("command", nargs=argparse.REMAINDER)
        elif name == "record-review":
            sub.add_argument("--kind", choices=("source", "literary", "design", "visual", "audio", "accessibility", "runtime", "playthrough", "human_playtest", "release"), required=True)
            sub.add_argument("--reviewer-type", choices=("agent", "human", "tool"), required=True)
            sub.add_argument("--reviewer", required=True)
            sub.add_argument("--scope", choices=("full", "slice"), required=True)
            sub.add_argument("--result", choices=("pass", "fail", "unverified"), required=True)
            sub.add_argument("--findings-file", required=True, help="Existing project-relative file containing the actual completed review.")
            sub.add_argument("--evidence", nargs="*", default=[])
            sub.add_argument("--method", action="append", choices=sorted(REVIEW_METHODS), default=[], help="Repeat for methods actually used; measurements cannot stand in for reading, viewing, or listening.")
            sub.add_argument("--observed", action="append", default=[], help="Repeat for actual observations: inspected artifacts/scenes, method/environment and what happened. Required for pass.")
        elif name == "freeze":
            sub.add_argument("--package", action="append", required=True)
    return ap


def main():
    args = parser().parse_args()
    try:
        if args.action == "init":
            result = init_project(args)
        elif args.action == "import-source":
            result = import_source(args)
        elif args.action == "status":
            checked = validate(args.project)
            result = {"ok": True, "title": load_project(args.project)["title"], "metrics": checked["metrics"],
                      "errors": checked["errors"], "warnings": checked["warnings"],
                      "note": "Counts describe recorded artifacts; they do not certify reading, artistic quality or human playtesting."}
        elif args.action == "check":
            if args.state_limit < 1:
                raise ProjectError("state-limit must be positive.")
            result = validate(args.project, args.release, args.state_limit)
        elif args.action == "gate":
            result = gate(args.project, args.stage)
        elif args.action == "snapshot":
            load_project(args.project)
            snap = take_snapshot(args.project)
            result = {"ok": True, "id": snap["id"], "sha256": snap["sha256"],
                      "file_count": len(snap["files"]), "path": f"qa/snapshots/{snap['id']}.json"}
        elif args.action == "invalidate":
            result = invalidate(args)
        elif args.action == "compile-renpy":
            from vn_renpy import compile_project
            result = compile_project(args.project, args.allow_draft)
        elif args.action == "record-run":
            result = record_run(args)
        elif args.action == "record-review":
            result = record_review(args)
        elif args.action == "freeze":
            result = freeze(args)
        else:
            result = verify_freeze(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (ProjectError, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, ET.ParseError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

