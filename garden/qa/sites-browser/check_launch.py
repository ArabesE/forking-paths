#!/usr/bin/env python3
"""Verify startup and an ordinary reader advance on the exact deployment directory."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from verify_package import identity, Reader, SiteHandler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    host = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=str(args.dist.resolve())))
    Thread(target=host.serve_forever, daemon=True).start()
    report = {"content_sha256": identity(args.dist), "passed": False}
    try:
        with sync_playwright() as worker:
            browser = worker.chromium.launch(executable_path=shutil.which("chromium"),
                        args=["--use-angle=swiftshader", "--enable-webgl", "--enable-unsafe-swiftshader"])
            page = browser.new_page(viewport={"width":1280,"height":800})
            reader = Reader(page,"desktop",args.evidence,f"http://127.0.0.1:{host.server_port}/")
            report.update(browser=browser.version, viewport=[1280,800], actions=reader.actions, errors=reader.errors)
            reader.visit()
            reader.click("开始阅读")
            reader.line("p01_00")
            reader.click("下一段")
            state = reader.line("p02_00")
            reader.capture("dedication")
            report.update(last_line=state["line"], launches=reader.launches, passed=not reader.errors)
            if reader.errors:
                raise AssertionError(reader.errors)
            browser.close()
    finally:
        host.shutdown()
        (args.evidence / "launch.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(report, ensure_ascii=False))

if __name__ == "__main__":
    main()
