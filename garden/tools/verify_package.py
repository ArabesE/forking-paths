#!/usr/bin/env python3
"""Exercise a genuine Sites WebAssembly export through real Chromium input."""
import argparse
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
from threading import Thread
import time

from playwright.sync_api import sync_playwright

PROFILES = {
    "desktop": (1280, 800, False),
    "phone-portrait": (390, 844, True),
    "phone-landscape": (844, 390, True),
    "tablet": (1024, 768, True),
}
SCREENS = ("main_menu", "say", "save", "load", "confirm", "history", "preferences", "colophon",
           "folio_note_sheet", "folio_compare_sheet", "folio_pocket_menu")
STATE = """dict(width=config.screen_width,height=config.screen_height,
    line=renpy.game.context().translate_identifier,
    screens=[n for n in SCREENS if renpy.get_screen(n)],
    focus=[(f.widget._tts_all(False),[f.x,f.y,f.w,f.h]) for f in renpy.display.focus.focus_list if f.x is not None],
    cps=preferences.text_cps,large=persistent.folio_large,
    slots=renpy.list_slots(),note=folio_note,comparison=folio_compare,
    track=renpy.music.get_playing(),history=len(_history_list))""".replace("SCREENS", repr(SCREENS))
QUERY = """expr => Promise.race([window.renpy_get(expr),
    new Promise((_, reject) => setTimeout(() => reject(new Error('Engine state read timed out')), 35000))])"""


class SiteHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def normalized(label):
    return " ".join(label.split())


class Reader:
    def __init__(self, page, profile, directory, url):
        self.page = page
        self.profile = profile
        self.touch = PROFILES[profile][2]
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.url = url
        self.actions = []
        self.pages = []
        self.errors = []
        self.launches = []
        self.console = []
        self.recent = {}
        page.on("console", lambda message: self.console.append(message.text))
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on("response", lambda response: self.errors.append(f"HTTP {response.status} {response.url}")
                if response.status >= 400 else None)

    def inspect(self):
        self.recent = self.page.evaluate(QUERY, STATE)
        return self.recent

    def wait(self, predicate, why, timeout=25):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = self.inspect()
            if predicate(state):
                return state
            self.page.wait_for_timeout(75)
        raise AssertionError(f"{why}: {self.recent}")

    def screen(self, name):
        return self.wait(lambda s: name in s["screens"], f"Open {name}")

    def line(self, name):
        return self.wait(lambda s: "say" in s["screens"] and s["line"] == name, f"Read {name}")

    def visit(self, reload=False):
        started = time.monotonic()
        if reload:
            self.page.reload(wait_until="domcontentloaded")
        else:
            self.page.goto(self.url, wait_until="domcontentloaded")
        self.page.wait_for_function("typeof window.renpy_get === 'function' && !document.querySelector('#presplash')",
                                    timeout=150000)
        self.screen("main_menu")
        self.launches.append({"refresh": reload, "seconds_to_title": round(time.monotonic() - started, 2)})

    def target(self, state, names):
        for name in names:
            for label, rect in state["focus"]:
                clean = normalized(label)
                if (clean == name or clean.startswith(name + " ") or clean.endswith(" " + name)
                        or ("：" + name + ":") in clean or clean.endswith(("：" + name, ":" + name))):
                    return rect
        return None

    def click(self, *names, current=None):
        state = current if current and self.target(current, names) else self.wait(
            lambda s: self.target(s, names), "Read control " + "/".join(names))
        x, y, w, h = self.target(state, names)
        box = self.page.locator("#canvas").bounding_box()
        scale = min(box["width"] / state["width"], box["height"] / state["height"])
        ox = box["x"] + (box["width"] - state["width"] * scale) / 2
        oy = box["y"] + (box["height"] - state["height"] * scale) / 2
        cx, cy = ox + (x+w/2)*scale, oy + (y+h/2)*scale
        if not (0 <= cx <= box["width"] + box["x"] and 0 <= cy <= box["height"] + box["y"]):
            raise AssertionError(f"Off-screen control: {names}, {(cx, cy)}")
        if self.touch:
            self.page.touchscreen.tap(cx, cy)
        else:
            self.page.mouse.click(cx, cy)
        label = next(label for label, bounds in state["focus"] if bounds == [x, y, w, h])
        self.actions.append({"control": normalized(label), "input": "touch" if self.touch else "mouse",
                             "line": state["line"], "screen": state["screens"],
                             "css_position": [round(cx, 2), round(cy, 2)]})

    def menu(self, destination, *names):
        if self.target(self.inspect(), ("菜单",)):
            self.click("菜单")
            self.screen("folio_pocket_menu")
        self.click(*names)
        self.screen(destination)

    def close(self, line):
        self.click("返回阅读", "返回")
        self.line(line)

    def advance_keyboard(self, line):
        # Let the browser deliver keydown and keyup in distinct frames. A
        # newly revealed line can consume a first dismiss while entering say.
        for attempt in (1, 2):
            before = self.line(line)
            self.page.keyboard.down("Space")
            self.page.wait_for_timeout(100)
            self.page.keyboard.up("Space")
            action = {"control": "Space", "input": "keyboard", "line": line, "attempt": attempt,
                      "text_cps": before["cps"], "element": self.page.evaluate("document.activeElement.tagName")}
            self.actions.append(action)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                state = self.inspect()
                if state["line"] != line:
                    action["observed_line"] = state["line"]
                    return
                if state["screens"] != ["say"]:
                    raise AssertionError(f"Keyboard opened an unexpected screen: {state['screens']}")
                self.page.wait_for_timeout(90)
            action["observed_line"] = line
        raise AssertionError(f"Two separate Space presses did not advance {line}.")

    def capture(self, name):
        self.page.screenshot(path=str(self.directory / f"{name}.png"))

    def note(self, line, label):
        self.click("查看原注", "原注")
        self.screen("folio_note_sheet")
        self.capture(label)
        if self.profile == "desktop" and line == "p02_00":
            self.page.keyboard.press("Escape")
            self.actions.append({"control": "Escape", "input": "keyboard", "screen": ["folio_note_sheet"]})
        else:
            self.click("合上注页")
        self.wait(lambda s: s["line"] == line and "folio_note_sheet" not in s["screens"], "Return from note")

    def bookmark(self, number, line):
        self.menu("save", "存档")
        self.click(f"书签 {number:02d}")
        self.wait(lambda s: f"1-{number}" in s["slots"], f"Persist slot {number}")
        self.close(line)

    def load(self, number, line, title=False):
        if title:
            self.click("读档")
            self.screen("load")
        else:
            self.menu("load", "读档")
        self.click(f"书签 {number:02d}")
        state = self.wait(lambda s: "confirm" in s["screens"] or "load" not in s["screens"], "Load slot")
        if "confirm" in state["screens"]:
            self.click("确定")
        self.line(line)

    def run(self, expected, full):
        self.visit()
        title = self.inspect()
        self.capture("title")
        if title["cps"] != 45:
            raise AssertionError(f"Unexpected initial text speed: {title['cps']}")
        self.click("开始阅读")
        self.line(expected[0])
        self.capture("first-reading")
        self.menu("preferences", "设置", "阅读设置")
        self.click("整页")
        self.wait(lambda s: s["cps"] == 0, "Instant page text")
        self.click("大字")
        self.wait(lambda s: s["large"], "Large reading type")
        self.capture("settings")
        self.close(expected[0])
        for beat in expected:
            state = self.line(beat)
            if len(self.pages) % 30 == 0:
                print(f"{self.profile}: reading {beat}", flush=True)
            self.pages.append({"line": beat, "track": state["track"], "history": state["history"]})
            if beat == "p02_00":
                self.note(beat, "dedication-note")
            if beat == "p04_01":
                self.note(beat, "editor-note")
                self.bookmark(1, beat)
                self.visit(reload=True)
                self.load(1, beat, title=True)
                state = self.line(beat)
                if state["note"] != 2 or state["comparison"] or state["cps"] or not state["large"]:
                    raise AssertionError(f"Reload lost reading state: {state}")
                self.menu("history", "回顾")
                self.click("原编者注", "编者注")
                self.screen("folio_note_sheet")
                self.click("合上注页")
                self.close(beat)
            if beat == "p04_03" and not full:
                self.capture("ordinary-reading")
                return
            if beat == "p04_12":
                self.capture("ordinary-reading")
            if beat == "p28_00":
                self.click("对读两种写法", "对读")
                self.screen("folio_compare_sheet")
                text = self.page.evaluate(QUERY, "renpy.get_screen('folio_compare_sheet')._tts_all(False)")
                if not all(fragment in text for fragment in ("荒山", "宫殿", "英雄们就这样战斗")):
                    raise AssertionError("The displayed collation is missing an account or its common ending.")
                self.capture("collation")
                self.click("合上手稿")
                self.wait(lambda s: "folio_compare_sheet" not in s["screens"], "Close collation")
                self.bookmark(2, beat)
            if beat == "p37_00":
                self.capture("garden-return")
            if beat == expected[-1]:
                self.capture("last-reading")
            if self.profile == "desktop" and beat == "p04_02":
                self.advance_keyboard(beat)
            else:
                self.click("下一段", current=state if beat not in {"p02_00", "p04_01", "p28_00"} else None)

        self.screen("colophon")
        self.capture("colophon")
        self.click("合卷")
        self.screen("main_menu")
        self.visit(reload=True)
        self.load(2, "p28_00", title=True)
        if not self.inspect()["comparison"]:
            raise AssertionError("Later bookmark lost access to collation.")
        self.click("对读两种写法", "对读")
        self.screen("folio_compare_sheet")
        self.capture("restored-collation")


def identity(dist):
    hashes = {}
    for path in sorted(dist.rglob("*")):
        if path.is_file() and path.name != "pwa_catalog.json":
            with path.open("rb") as stream:
                hashes[path.relative_to(dist).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--profiles", nargs="+", choices=PROFILES, default=list(PROFILES))
    parser.add_argument("--full", nargs="+", choices=PROFILES, default=["desktop", "phone-portrait"])
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    expected = re.findall(r'\bid (p\d+_\d+)\s*$', (Path(__file__).resolve().parents[1] / "game/story.rpy").read_text(), re.M)
    if len(expected) != len(set(expected)) or not expected:
        raise ValueError("Missing or duplicate reading beat identifiers.")
    dist = args.dist.resolve()
    host = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=str(dist)))
    Thread(target=host.serve_forever, daemon=True).start()
    report = {"content_sha256": identity(dist), "virtual_target": "Ren'Py Web + Chromium/SwiftShader",
              "targets": {}, "scope": "Browser-controlled reading tasks on emulated viewports. No physical devices."}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=args.chromium,
                args=["--use-angle=swiftshader", "--enable-webgl", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"])
            report["browser"] = browser.version
            for profile in args.profiles:
                width, height, touch = PROFILES[profile]
                context = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch,
                                              is_mobile=touch, device_scale_factor=1)
                reader = Reader(context.new_page(), profile, args.evidence / profile,
                                f"http://127.0.0.1:{host.server_port}/")
                result = {"viewport_css": [width,height], "touch": touch, "passed": False,
                          "full": profile in args.full, "pages": reader.pages, "actions": reader.actions,
                          "browser_errors": reader.errors, "launches": reader.launches}
                report["targets"][profile] = result
                try:
                    reader.run(expected, profile in args.full)
                    if reader.errors:
                        raise AssertionError(reader.errors)
                    result["passed"] = True
                except Exception as error:
                    result["failure"] = str(error)
                    reader.capture("failure")
                    (reader.directory / "browser-console.log").write_text("\n".join(reader.console), encoding="utf-8")
                    print(f"{profile}: {error}", flush=True)
                finally:
                    result["last_state"] = reader.recent
                    context.close()
                    print(f"{profile}: read {len(reader.pages)} beats; pass={result['passed']}", flush=True)
                    (args.evidence / "browser-run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
            browser.close()
    finally:
        host.shutdown()
    raise SystemExit(0 if all(target["passed"] for target in report["targets"].values()) else 1)


if __name__ == "__main__":
    main()
