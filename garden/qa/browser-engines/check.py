"""Check reading and bookmark persistence in a real Firefox or WebKit session."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import time
from threading import Thread

from playwright.sync_api import sync_playwright

project = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project / "tools"))
from verify_package import QUERY, Reader, SiteHandler, identity


class BrowserReader(Reader):
    def click(self, *names, current=None):
        state = self.wait(lambda value: self.target(value, names), "Visible control " + names[0])
        target = self.target(state, names)
        x, y, width, height = target
        box = self.page.locator("#canvas").bounding_box()
        scale = min(box["width"] / state["width"], box["height"] / state["height"])
        cx = box["x"] + (box["width"] - state["width"] * scale) / 2 + (x + width / 2) * scale
        cy = box["y"] + (box["height"] - state["height"] * scale) / 2 + (y + height / 2) * scale
        self.page.mouse.move(cx, cy, steps=5)
        # Real mouse events take time to travel from the browser to SDL.
        # Wait for the game to show the intended hover before clicking.
        query = "(renpy.get_mouse_pos(), next((f.widget._tts_all(False) for f in renpy.display.focus.focus_list if f.widget is renpy.display.focus.get_focused() and f.x is not None), ''))"
        deadline = time.monotonic() + 15
        while True:
            # Some menu transitions briefly have a focused container instead
            # of a text-bearing control. Preserve a persistent query error.
            result = self.page.evaluate("""async expr => {
                try { return {value: await renpy_get(expr)}; }
                catch (error) { return {error: error.name + ': ' + error.message}; }
            }""", query)
            if "error" in result:
                if time.monotonic() >= deadline:
                    raise AssertionError(f"Hover query failed at {names}: {result['error']}")
                self.page.wait_for_timeout(100)
                continue
            position, label = result["value"]
            if self.target({"focus": [(label or "", target)]}, names):
                break
            if time.monotonic() >= deadline:
                raise AssertionError(f"Hover missed {names}: screen {target}, CSS {(cx, cy)}, native {position}, label {label}")
            self.page.wait_for_timeout(100)
        self.page.mouse.down()
        self.page.wait_for_timeout(100)
        self.page.mouse.up()
        self.actions.append({"control": label, "input": "mouse", "line": state["line"], "css_position": [cx, cy]})

    def visit(self, reload=False):
        started = time.monotonic()
        if reload:
            self.page.reload(wait_until="domcontentloaded", timeout=90000)
        else:
            self.page.goto(self.url, wait_until="domcontentloaded", timeout=90000)
        self.page.wait_for_function("typeof renpy_get === 'function' && !document.querySelector('#presplash')", timeout=360000)
        self.screen("main_menu")
        self.launches.append({"refresh": reload, "seconds_to_title": round(time.monotonic() - started, 2)})
        print("Title reached", self.launches[-1], flush=True)
        # A native menu can report controls during its first painted transition.
        # Capture the visible title before sending the next physical input.
        self.capture("restored-title" if reload else "initial-title")
        self.page.wait_for_timeout(600)

    def load(self, number, line, title=False):
        if title:
            self.click("读档")
            try:
                self.wait(lambda state: "load" in state["screens"], "Title Load", timeout=3)
            except AssertionError:
                # Repeat only when still visibly at title; never click into a
                # newly opened slot screen without identifying its controls.
                self.screen("main_menu")
                self.actions.append({"control": "first title Load did not open; reader clicked again"})
                self.click("读档")
            self.screen("load")
            self.click(f"书签 {number:02d}")
            result = self.wait(lambda state: "confirm" in state["screens"] or "load" not in state["screens"], "Reopen saved page")
            if "confirm" in result["screens"]:
                self.click("确定")
            self.line(line)
        else:
            super().load(number, line, title=False)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("dist", type=Path)
parser.add_argument("engine", choices=("firefox", "webkit"))
parser.add_argument("evidence", type=Path)
parser.add_argument("--headless", action="store_true")
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=str(args.dist.resolve())))
Thread(target=server.serve_forever, daemon=True).start()
expected = re.findall(r"\bid (p\d+_\d+)", (project / "game/story.rpy").read_text())
assert len(expected) == 136
record = {"engine": args.engine, "export_digest": identity(args.dist), "profile": "Desktop keyboard and mouse on Debian Linux"}
try:
    with sync_playwright() as pw:
        options = {"firefox_user_prefs": {"webgl.force-enabled": True}} if args.engine == "firefox" else {}
        browser = getattr(pw, args.engine).launch(headless=args.headless, **options)
        record["version"] = browser.version
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("console", lambda message: print(f"{time.monotonic():.1f}", message.type, message.text[:180], flush=True))
        record["webgl2"] = page.evaluate("!!document.createElement('canvas').getContext('webgl2')")
        assert record["webgl2"], "The host failed to supply WebGL 2"
        reader = BrowserReader(page, "desktop", args.evidence, f"http://127.0.0.1:{server.server_port}")
        try:
            reader.run(expected, full=False)
            assert not reader.errors, reader.errors
            record["passed"] = True
        finally:
            record.update(actions=reader.actions, launches=reader.launches, observed_pages=reader.pages,
                          browser_errors=reader.errors, console_tail=reader.console[-12:])
            if not record.get("passed"):
                try:
                    page.screenshot(path=str(args.evidence / "last.png"), timeout=10000)
                except Exception as capture_error:
                    record["capture_error"] = str(capture_error)
        browser.close()
except Exception as error:
    record.update(passed=False, failure=str(error))
    raise
finally:
    (args.evidence / "report.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    server.shutdown()
