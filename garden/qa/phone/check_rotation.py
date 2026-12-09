#!/usr/bin/env python3
"""Check WebGL projection, touch and the reading position across device rotation."""
import argparse
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from verify_package import Reader, SiteHandler, QUERY, identity


def layout(reader):
    geometry = reader.page.evaluate(QUERY,
        "[renpy.display.draw.virtual_size, renpy.display.draw.physical_size, renpy.display.draw.physical_box]")
    css = reader.page.locator("#canvas").bounding_box()
    return {"virtual": geometry[0], "surface": geometry[1], "render_box": geometry[2], "canvas": css}


def verify_projection(reader, width, height):
    reader.page.set_viewport_size({"width": width, "height": height})
    expected_tall = height > width
    reader.wait(lambda s: (s["height"] > 1280) == expected_tall, "Reflow screens for orientation")
    reader.page.wait_for_function(
        "([w,h]) => canvas.width === w && canvas.height === h", arg=[width, height])
    # The physical WebGL box must agree with the intended virtual stage before
    # inspecting text layout or mapping real touch input to a Ren'Py button.
    for attempt in range(20):
        view = layout(reader)
        vw, vh = view["virtual"]
        ratio = min(width/vw, height/vh)
        _, _, bw, bh = view["render_box"]
        if (vh > 1280) == expected_tall and abs(bw-vw*ratio)<2 and abs(bh-vh*ratio)<2:
            return view
        reader.page.wait_for_timeout(150)
    raise AssertionError(f"Renderer still using former orientation: {view}")


def run(reader, ending):
    reader.visit()
    assert reader.inspect()["cps"] == 45
    reader.capture("title")
    reader.click("开始阅读")
    reader.line("p01_00")
    reader.menu("preferences", "阅读设置")
    reader.click("大字")
    reader.wait(lambda s: s["large"], "Enable large type")
    reader.click("整页")
    reader.wait(lambda s: s["cps"] == 0, "Enable instant page text")
    reader.close("p01_00")
    beat = ""
    for attempt in range(30):
        state = reader.screen("say")
        beat = state["line"]
        if beat == "p02_00":
            reader.note(beat, "dedication-note")
        if beat == "p04_07":
            break
        reader.click("下一段")
        reader.wait(lambda s: s["line"] != beat and "say" in s["screens"], "Turn page")
    assert beat == "p04_07"
    records = {}
    for name, width, height in [("portrait",390,844), ("landscape",844,390), ("small-portrait",360,640)]:
        records[name] = verify_projection(reader, width, height)
        assert reader.line(beat)["large"]
        reader.capture(name)
        reader.menu("history","回顾")
        reader.screen("history")
        reader.close(beat)
        if name == "landscape":
            reader.bookmark(1, beat)
        if name == "small-portrait":
            reader.click("下一段")
            reader.wait(lambda s: s["line"] != beat, "Leave bookmarked page")
            reader.load(1, beat)
            reader.capture("restored")
    if ending:
        records["landscape-after-load"] = verify_projection(reader,844,390)
        captures = {"p22_00":"point", "p36_00":"smile", "p40_01":"newspaper", "p40_04":"last-line"}
        while True:
            state = reader.screen("say")
            beat = state["line"]
            if beat in captures:
                reader.page.wait_for_timeout(650)
                reader.capture(captures[beat])
            reader.click("下一段")
            if beat == "p40_04":
                reader.screen("colophon")
                reader.click("合卷")
                reader.screen("main_menu")
                break
            reader.wait(lambda s: s["line"] != beat and "say" in s["screens"], "Advance the testimony")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist",type=Path)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("--ending",action="store_true",help="Continue through the last line and inspect landscape staging.")
    args = parser.parse_args()
    args.evidence.mkdir(parents=True,exist_ok=True)
    host = ThreadingHTTPServer(("127.0.0.1",0),partial(SiteHandler,directory=str(args.dist.resolve())))
    Thread(target=host.serve_forever,daemon=True).start()
    report = {"distribution_sha256": identity(args.dist), "input": "emulated touch", "passed": False}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/usr/bin/chromium",
                args=["--use-angle=swiftshader","--enable-webgl","--enable-unsafe-swiftshader","--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,device_scale_factor=1)
            reader = Reader(page,"phone-portrait",args.evidence,"http://127.0.0.1:%d/" % host.server_port)
            try:
                report["browser"] = browser.version
                report["projection"] = run(reader, args.ending)
                if reader.errors:
                    raise AssertionError(reader.errors)
                report["passed"] = True
            finally:
                report["actions"] = reader.actions
                report["errors"] = reader.errors
                report["last_state"] = reader.recent
                (args.evidence/"rotation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
                browser.close()
    finally:
        host.shutdown()


if __name__ == "__main__":
    main()
