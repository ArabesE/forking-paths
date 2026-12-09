"""Verify two bookmarks previously created by playing the public v2 build.

Use a dedicated browser profile. Reader data is loaded and inspected through
the game's normal controls. This check never creates or overwrites a bookmark.
"""

import argparse
import hashlib
import json
import mimetypes
import os
import shutil
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright


SCREEN_STATE = """
[[s for s in ('main_menu','say','load','confirm') if renpy.get_screen(s)],
 renpy.get_translation_identifier(),
 [(f.widget._tts_all(False).strip(), [f.x,f.y,f.w,f.h])
  for f in renpy.display.focus.focus_list if f.x is not None]]
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Origin where the v2 profile created the saves")
    parser.add_argument("profile", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--only-slot", choices=["02", "03", "04"], help="Repeat a specific saved-state regression")
    parser.add_argument("--with-speaker", action="store_true", help="Also check the old chess reply and its current speaker")
    parser.add_argument("--expected-game-sha256", help="Require this issued game.zip digest on the public site")
    parser.add_argument("--expect-revision", action="store_true", help="Require the revised lacquer close-up when restoring the late v2 bookmark")
    parser.add_argument("--export-fixture", type=Path, help="Backup the dedicated QA saves through the in-game web menu")
    parser.add_argument("--candidate-dir", type=Path, help="Test an unpublished export using an isolated profile clone and offline HTTP fixtures")
    args = parser.parse_args()
    if not args.profile.is_dir():
        parser.error("Use the dedicated existing v2 profile")
    args.evidence.mkdir(parents=True, exist_ok=True)

    proxy = os.environ.get("HTTPS_PROXY") if args.url.startswith("https://") else None
    with tempfile.TemporaryDirectory(prefix="garden-bookmark-rehearsal-") as sandbox, sync_playwright() as driver:
        profile = args.profile
        if args.candidate_dir:
            profile = Path(sandbox) / "profile"
            # A preinstalled worker may serve v2 even when new worker registration
            # is blocked. Keep the actual saved-game database, not the old worker
            # registrations or HTTP cache.
            shutil.copytree(args.profile / "Default" / "IndexedDB", profile / "Default" / "IndexedDB")
        context = driver.chromium.launch_persistent_context(
            profile, executable_path=args.chromium, headless=True,
            args=["--use-angle=swiftshader", "--enable-webgl", "--enable-unsafe-swiftshader",
                  "--disable-dev-shm-usage"],
            proxy={"server": proxy} if proxy else None, locale="zh-CN",
            viewport={"width": 1280, "height": 800},
            service_workers="block" if args.candidate_dir else "allow",
        )
        if args.candidate_dir:
            # All responses come from the candidate directory. The live site and
            # the original v2 profile receive no changes during this rehearsal.
            root = args.candidate_dir.resolve()

            def fixture(route):
                url = urlsplit(route.request.url)
                if url.netloc != urlsplit(args.url).netloc:
                    return route.abort()
                relative = unquote(url.path).lstrip("/") or "index.html"
                file = (root / relative).resolve()
                if not file.is_relative_to(root) or not file.is_file():
                    return route.fulfill(status=404)
                mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
                route.fulfill(path=str(file), content_type=mime)
            context.route("**/*", fixture)

        page = context.pages[0]
        observations = {"origin": args.url, "browser": context.browser.version, "tasks": []}

        observations["delivery"] = "offline_candidate_rehearsal" if args.candidate_dir else "live_origin"
        if args.candidate_dir:
            observations["game_zip_sha256"] = hashlib.sha256((root / "game.zip").read_bytes()).hexdigest()
        archive_responses = []
        observations["received_game_packages"] = []

        def verify_package():
            for response in archive_responses:
                digest = hashlib.sha256(response.body()).hexdigest()
                record = {"status": response.status, "service_worker": response.from_service_worker,
                          "sha256": digest}
                observations["received_game_packages"].append(record)
                print("Received package", record, flush=True)
                if args.expected_game_sha256 and digest != args.expected_game_sha256:
                    raise AssertionError(f"Unexpected live game archive: {digest}")
                if args.candidate_dir and (digest != observations["game_zip_sha256"] or response.from_service_worker):
                    raise AssertionError("A prior worker or mismatched build supplied game.zip")
            if not archive_responses:
                raise AssertionError("The loaded game.zip response could not be identified")
            archive_responses.clear()

        def track_package(response):
            if urlsplit(response.url).path.endswith("/game.zip"):
                archive_responses.append(response)

        page.on("response", track_package)

        def state():
            value = page.evaluate("(s) => renpy_get(s)", " ".join(SCREEN_STATE.split()))
            return json.loads(value) if isinstance(value, str) else value

        def await_state(screen, identifier=None, timeout=120):
            end = time.monotonic() + timeout
            observed = None
            while time.monotonic() < end:
                current = state()
                if current[:2] != observed:
                    print(f"Waiting for {screen} {identifier or ''}; saw {current[:2]}", flush=True)
                    observed = current[:2]
                if screen in current[0] and (identifier is None or current[1] == identifier):
                    return current
                page.wait_for_timeout(150)
            page.screenshot(timeout=120000, path=args.evidence / "unexpected.jpg", type="jpeg", quality=88)
            raise AssertionError(f"Expected {screen}, {identifier}. Observed {current[:2]}.")

        def choose(matches):
            controls = [(label, rect) for label, rect in state()[2] if matches(label)]
            if len(controls) != 1:
                raise AssertionError(f"Expected a single matching visible control: {controls}")
            _, (x, y, w, h) = controls[0]
            box = page.locator("#canvas").bounding_box()
            # Ren'Py letterboxes inside the Emscripten canvas on this desktop.
            scale = min(box["width"] / 1280, box["height"] / 720)
            left = box["x"] + (box["width"] - 1280 * scale) / 2
            top = box["y"] + (box["height"] - 720 * scale) / 2
            page.mouse.click(left + (x + w / 2) * scale, top + (y + h / 2) * scale)

        def load_title():
            page.wait_for_function(
                """typeof renpy_get === 'function' && !document.querySelector('#presplash')
                   && (!document.querySelector('#folio-entry') || document.querySelector('#folio-entry').hidden)""",
                timeout=150000,
            )
            return await_state("main_menu")

        cases = [("02", "p04_04", "p04_05"), ("03", "p39_02", "p39_03")]
        if args.with_speaker or args.only_slot == "04":
            cases.append(("04", "p33_00", "p34_00"))
        selected = [case for case in cases if not args.only_slot or case[0] == args.only_slot]
        for index, (slot, expected, following) in enumerate(selected):
            if index == 0:
                page.goto(args.url, wait_until="domcontentloaded", timeout=90000)
                load_title()
                verify_package()
                observations["folio_shell"] = page.locator("#folio-entry").count() == 1
            if slot == "02" and args.export_fixture:
                page.locator("#ContextButton").click()
                with page.expect_download(timeout=90000) as download:
                    page.get_by_text("导出存档", exact=True).click()
                download.value.save_as(str(args.export_fixture))
            choose(lambda label: label == "读档")
            await_state("load")
            choose(lambda label: f"书签 {slot}" in label and "空位" not in label)
            deadline = time.monotonic() + 50
            while time.monotonic() < deadline:
                screens = state()[0]
                if "confirm" in screens:
                    choose(lambda label: "确定" in label)
                    break
                if "say" in screens:
                    break
                page.wait_for_timeout(120)
            restored = await_state("say")
            page.wait_for_timeout(1700)
            restored = state()
            task = {"slot": slot, "expected": expected, "restored": restored[1]}
            if restored[1] != expected:
                print("Wrong restored sentence", task, flush=True)
                observations["tasks"].append(task)
                page.screenshot(timeout=120000, path=args.evidence / f"wrong-restore-{slot}.jpg", type="jpeg", quality=88)
                continue
            if slot == "03":
                task["lacquer_after_restore"] = page.evaluate(
                    """() => renpy_get('bool(renpy.showing("plate closed_view"))')"""
                )
            if slot == "04":
                task["speaker"] = page.evaluate(
                    """() => renpy_get("renpy.get_screen('say').scope.get('who')")"""
                )
            print(task, flush=True)
            page.screenshot(timeout=120000, path=args.evidence / f"restored-{slot}.jpg", type="jpeg", quality=88)
            end = time.monotonic() + 8
            while state()[1] == expected and time.monotonic() < end:
                page.keyboard.press("Space")
                page.wait_for_timeout(300)
            advanced = await_state("say", following)
            if slot == "03":
                page.wait_for_timeout(1000)
                page.screenshot(timeout=120000, path=args.evidence / "after-03.jpg", type="jpeg", quality=88)
                task["lacquer_on_next"] = page.evaluate(
                    """() => renpy_get('bool(renpy.showing("plate closed_view"))')"""
                )
            task["next"] = advanced[1]
            observations["tasks"].append(task)
        (args.evidence / "compatibility.json").write_text(
            json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        context.close()
        if any(task["expected"] != task["restored"] for task in observations["tasks"]):
            raise AssertionError(f"Bookmarks restored to different sentences: {observations['tasks']}")
        if args.expect_revision and args.only_slot in (None, "03"):
            late = next(task for task in observations["tasks"] if task["slot"] == "03")
            if late["lacquer_after_restore"] is not True or late["lacquer_on_next"] is not False:
                raise AssertionError(f"Unexpected restored shot: {late}")
        if args.expect_revision and any(task.get("speaker") != "余准" for task in observations["tasks"] if task["slot"] == "04"):
            raise AssertionError("The restored chess reply lost Yu’s speaker label")


if __name__ == "__main__":
    main()
