#!/usr/bin/env python3
"""Replay fresh-reader rollback, seen-only skip and automatic reading in Chromium."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
from threading import Thread
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from verify_package import identity, Reader, QUERY, SiteHandler


def await_preference(page, value, timeout=12):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if page.evaluate(QUERY, "preferences.afm_enable") == value:
            return
        page.wait_for_timeout(80)
    raise AssertionError(f"Auto-forward did not reach requested state {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    report = {"content_sha256": identity(args.dist), "passed": False, "checkpoints": []}
    host = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=str(args.dist.resolve())))
    Thread(target=host.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as worker:
            b = worker.chromium.launch(executable_path=shutil.which("chromium"), args=[
                "--use-angle=swiftshader", "--enable-webgl", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"])
            page = b.new_page(viewport={"width": 1280, "height": 800})
            reader = Reader(page, "desktop", args.evidence, f"http://127.0.0.1:{host.server_port}/")
            report["browser"] = b.version
            report["actions"] = reader.actions
            try:
                reader.visit()
                reader.click("开始阅读")
                reader.line("p01_00")
                reader.menu("preferences", "设置")
                reader.click("整页")
                reader.click("较快")
                reader.close("p01_00")
                for line in ("p02_00", "p03_00", "p03_01", "p03_02", "p03_03"):
                    reader.click("下一段")
                    reader.line(line)
                if page.evaluate(QUERY, "preferences.skip_unseen or Skip().get_sensitive()"):
                    raise AssertionError("Fresh unread text allowed skipping.")
                report["checkpoints"].append("Skip unavailable on unseen p03_03")
                page.keyboard.press("PageUp")
                reader.line("p03_02")
                if not page.evaluate(QUERY, "Skip().get_sensitive()"):
                    raise AssertionError("Seen text was unavailable after rollback.")
                report["checkpoints"].append("PageUp returned to seen p03_02")
                page.keyboard.press("Tab")
                reader.line("p04_00")
                if page.evaluate(QUERY, "renpy.is_skipping() or Skip().get_sensitive()"):
                    raise AssertionError("Skipping continued on unread p04_00.")
                report["checkpoints"].append("Tab skipped seen pages and stopped on first unread p04_00")
                reader.capture("seen-only-skip")
                reader.click("自动推进")
                await_preference(page, True)
                auto = reader.wait(lambda s: s["line"] not in {None,"p04_00"} and "say" in s["screens"],
                                   "Automatic advance without reader input", timeout=30)
                reader.click("自动推进")
                await_preference(page, False)
                report["checkpoints"].append(f"Auto-forward reached {auto['line']} with no advance input and stopped on request")
                report["passed"] = not reader.errors
                if reader.errors:
                    raise AssertionError(reader.errors)
            except Exception as error:
                report["failure"] = str(error)
                reader.capture("failure")
                raise
            finally:
                b.close()
    finally:
        host.shutdown()
        (args.evidence/"controls-run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
