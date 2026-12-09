"""Record identifiable Ren'Py execution; metadata never certifies an SDK's honesty."""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import sys

from vn_io import ProjectError, contained, file_hash, read_json, write_text


CORE_FILES = ("renpy/__init__.py", "renpy/bootstrap.py", "renpy/main.py")
HASH = re.compile(r"^[0-9a-f]{64}$")


def version_number(value):
    if not isinstance(value, str):
        return None
    match = re.search(r"(?:^|\b)(\d+\.\d+\.\d+(?:\.[0-9]+)*(?:[a-zA-Z][\w.+-]*)?)", value)
    return match.group(1) if match else None


def resolve_executable(value, cwd):
    if "/" in value or "\\" in value:
        path = Path(value)
        return (path if path.is_absolute() else cwd / path).resolve()
    found = shutil.which(value)
    if not found:
        raise ProjectError(f"Executable is unavailable: {value}")
    return Path(found).resolve()


def engine_invocation(command, cwd, sdk):
    """Allow an SDK launcher, Python + renpy.py, and a transparent env prefix."""
    argv = list(command)
    if not argv:
        raise ProjectError("An actual Ren'Py invocation is required.")
    i = 0
    first = resolve_executable(argv[0], cwd)
    env = shutil.which("env")
    if env and first == Path(env).resolve():
        argv[0] = str(first)
        i = 1
        while i < len(argv) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", argv[i], re.S):
            i += 1
        if i < len(argv) and argv[i] == "--":
            i += 1
    if i >= len(argv):
        raise ProjectError("The env prefix must be followed by the actual SDK launcher.")
    executable = resolve_executable(argv[i], cwd)
    if executable == Path(sys.executable).resolve():
        argv[i] = str(executable)
        i += 1
        if i >= len(argv):
            raise ProjectError("Python engine invocation must name SDK renpy.py; -c and wrapper scripts are not engine identity.")
        executable = (cwd / argv[i]).resolve() if not Path(argv[i]).is_absolute() else Path(argv[i]).resolve()
        if executable != (sdk / "renpy.py").resolve():
            raise ProjectError("Only the actual SDK renpy.py may follow the Python executable in a qualifying engine run.")
    allowed = {(sdk / name).resolve() for name in ("renpy.sh", "renpy.py", "renpy.exe")}
    if executable not in allowed:
        raise ProjectError("The command does not invoke this SDK's actual Ren'Py launcher. Arbitrary commands, wrappers, and matching executable names do not qualify.")
    if not executable.is_file() or not executable.stat().st_size:
        raise ProjectError("The actual SDK launcher is missing or empty.")
    argv[i] = str(executable)
    return argv, i


def command_purpose_error(argv, launcher_index, sdk, project_path, kind):
    args = argv[launcher_index + 1:]
    if not args:
        return "the engine command has no project target"
    if any(arg in {"--help", "-h", "--version", "--list", "--list-tests", "--list-packages", "--dry-run"} for arg in args):
        return "help, version, listing, and dry-run commands are informational; they cannot qualify as engine lint, playtest, or build evidence"
    cwd = Path(project_path)

    def absolute(value):
        p = Path(value)
        return (p if p.is_absolute() else cwd / p).resolve()

    if kind in {"lint", "playtest"}:
        if absolute(args[0]) != cwd.resolve():
            return "engine lint/playtest must target the recorded project"
        tail = args[1:]
        if kind == "lint" and (not tail or tail[0] != "lint"):
            return "a lint receipt must execute Ren'Py lint"
        if kind == "playtest" and tail and tail[0] not in {"run", "test"}:
            return "a playtest receipt must launch the game or execute Ren'Py test; version and lint commands do not demonstrate runtime"
    elif kind == "build":
        if (len(args) < 3 or absolute(args[0]) != (Path(sdk) / "launcher").resolve()
                or args[1] not in {"distribute", "web_build"} or absolute(args[2]) != cwd.resolve()):
            return "a build receipt must execute SDK launcher distribute or web_build for the recorded project"
    else:
        return "only lint, playtest, and build are qualifying engine evidence"
    return None


def capture_engine(root, command, sdk, provenance_rel, identifier, kind, timeout):
    sdk = Path(sdk).expanduser().resolve()
    if not sdk.is_dir():
        raise ProjectError("--renpy-sdk must name the real installed SDK directory.")
    hashes = {}
    for rel in CORE_FILES:
        path = sdk / rel
        if not path.is_file() or not path.stat().st_size:
            raise ProjectError(f"Incomplete Ren'Py SDK: {rel} is missing/empty. A mock launcher is not an installed engine.")
        hashes[rel] = file_hash(path)
    if not isinstance(provenance_rel, str) or not provenance_rel.startswith("direction/"):
        raise ProjectError("--engine-provenance must name an existing JSON file under direction/ so its origin verification is tracked.")
    provenance_path = contained(root, provenance_rel)
    provenance = read_json(provenance_path)
    if (not isinstance(provenance, dict) or provenance.get("engine") != "renpy"
            or any(not isinstance(provenance.get(k), str) or not provenance[k].strip() for k in ("source", "verification"))):
        raise ProjectError("Engine provenance needs engine='renpy', its actual source, and how that origin was verified. Never invent SDK provenance.")
    argv, launcher_index = engine_invocation(command, root, sdk)
    purpose = command_purpose_error(argv, launcher_index, sdk, root, kind)
    if purpose:
        raise ProjectError(purpose)
    probe_command = [*argv[:launcher_index + 1], "--version"]
    try:
        probe = subprocess.run(probe_command, cwd=root, capture_output=True, text=True,
                               errors="replace", timeout=min(timeout, 30), shell=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ProjectError(f"Ren'Py version probe could not complete: {exc}") from exc
    output = (probe.stdout + "\n" + probe.stderr).strip()
    if probe.returncode or not re.fullmatch(r"(?:Ren'Py\s+)?\d+\.\d+\.\d+[\w.+-]*", output):
        raise ProjectError("The SDK version probe failed to identify a real Ren'Py version; inspect the installation before recording engine acceptance.")
    log_rel = f"qa/tool-runs/{identifier}.version.log"
    write_text(contained(root, log_rel), "STDOUT\n" + probe.stdout + "\nSTDERR\n" + probe.stderr)
    identity = {
        "name": "renpy", "sdk_root": str(sdk), "launcher_index": launcher_index,
        "launcher": argv[launcher_index], "launcher_sha256": file_hash(Path(argv[launcher_index])),
        "sdk_files_sha256": hashes, "version": output,
        "provenance_path": provenance_rel, "provenance_sha256": file_hash(provenance_path),
        "version_probe": {"command": probe_command, "exit_code": probe.returncode,
                          "log_path": log_rel, "log_sha256": file_hash(contained(root, log_rel))},
    }
    return argv, identity


def testcase_result_error(log):
    """Ren'Py can exit zero after finding no cases; require actual passed cases."""
    cases = re.search(r"(?m)^\[rpytest\]\s+Test cases\s*:\s*(\d+)\s*\|\s*(\d+)\s+passed\b", log)
    status = re.search(r"(?m)^\[rpytest\]\s+Status:\s*([A-Z]+)\s*$", log)
    if not cases or not status:
        return "Ren'Py test completion/counts are absent or unrecognized; inspect the real test log instead of assuming exit zero proves a playtest"
    if int(cases[1]) <= 0 or int(cases[2]) <= 0 or status[1] != "PASSED":
        return "Ren'Py test ran zero passing cases or ended skipped/unsuccessful; add and execute meaningful cases, or record an actual interactive launch"
    return None


def execution_error(root, project, record, current):
    """Validate retained execution receipts, not claimed artistic/runtime truth."""
    if not isinstance(record, dict) or record.get("status") != "completed" or record.get("exit_code") != 0:
        return "execution did not complete successfully"
    identity = record.get("engine")
    if not isinstance(identity, dict) or identity.get("name") != "renpy":
        return "missing bound Ren'Py identity; rerun using --renpy-sdk and --engine-provenance"
    if version_number(identity.get("version")) != version_number(project.get("engine_version")) or not version_number(identity.get("version")):
        return "recorded Ren'Py version does not match project.engine_version"
    hashes = identity.get("sdk_files_sha256", {})
    if not isinstance(hashes, dict) or any(not HASH.fullmatch(str(hashes.get(rel, ""))) for rel in CORE_FILES) or not HASH.fullmatch(str(identity.get("launcher_sha256", ""))):
        return "SDK core/launcher hashes are missing"
    command, index = record.get("command"), identity.get("launcher_index")
    if not isinstance(command, list) or any(not isinstance(a, str) for a in command) or type(index) is not int or index < 0 or index >= len(command):
        return "invalid captured engine command"
    if command[index] != identity.get("launcher") or not isinstance(identity.get("sdk_root"), str) or not isinstance(record.get("cwd"), str):
        return "engine command is not bound to the captured launcher/project"
    if Path(identity["launcher"]).parent != Path(identity["sdk_root"]) or Path(identity["launcher"]).name not in {"renpy.sh", "renpy.py", "renpy.exe"}:
        return "captured launcher is not inside the identified SDK"
    purpose = command_purpose_error(command, index, identity["sdk_root"], record["cwd"], record.get("kind"))
    if purpose:
        return purpose
    try:
        probe = identity.get("version_probe", {})
        if not isinstance(probe, dict) or probe.get("exit_code") != 0 or probe.get("command") != command[:index + 1] + ["--version"]:
            return "actual version probe is missing or inconsistent"
        for data, path_key, hash_key in ((record, "log_path", "log_sha256"), (probe, "log_path", "log_sha256"), (identity, "provenance_path", "provenance_sha256")):
            path = contained(root, data.get(path_key))
            if not path.is_file() or not path.stat().st_size or file_hash(path) != data.get(hash_key):
                return "engine execution/provenance evidence is missing or changed"
        probe_text = contained(root, probe["log_path"]).read_text(encoding="utf-8")
        if version_number(probe_text) != version_number(identity["version"]):
            return "captured version differs from the actual retained probe log"
        args = command[index + 1:]
        if record.get("kind") == "playtest" and len(args) >= 2 and args[1] == "test":
            test_error = testcase_result_error(contained(root, record["log_path"]).read_text(encoding="utf-8"))
            if test_error:
                return test_error
        if not identity["provenance_path"].startswith("direction/") or current.get(identity["provenance_path"]) != identity["provenance_sha256"]:
            return "engine provenance is not a tracked input"
        snap_id = record.get("snapshot_id")
        if not isinstance(snap_id, str) or not re.fullmatch(r"snap_[0-9a-f]{20}", snap_id):
            return "invalid execution snapshot"
        snap = read_json(contained(root, f"qa/snapshots/{snap_id}.json"))
        if not isinstance(snap, dict) or snap.get("files") != current or record.get("inputs_unchanged") is not True:
            return "execution does not concern the unchanged current inputs"
    except ProjectError as exc:
        return str(exc)
    return None

