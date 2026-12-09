"""Sample the actual Web Audio destination in WebKitGTK's release build."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import re
from threading import Thread
from playwright.sync_api import sync_playwright

from verify_mix import GARDEN, QUERY, Reader, SiteHandler, identity

OBSERVER = """
const taps = new WeakMap();
const connect = AudioNode.prototype.connect;
AudioNode.prototype.connect = function(target,...args) {
    const value = connect.call(this,target,...args);
    if (target === this.context.destination) {
        let tap = taps.get(this.context);
        if (!tap) {
            tap = this.context.createAnalyser();
            taps.set(this.context,tap);
        }
        connect.call(this,tap);
    }
    return value;
};
window.outputSample = () => {
    const ctx = renpyAudio.context;
    const tap = taps.get(ctx);
    const samples = new Float32Array(tap.fftSize);
    tap.getFloatTimeDomainData(samples);
    return {context_s:ctx.currentTime, state:ctx.state, maximum_channels:ctx.destination.maxChannelCount,
            destination_channels:ctx.destination.channelCount,
            peak: samples.reduce((peak,x) => Math.max(peak,Math.abs(x)),0)};
};
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dist",type=Path)
    p.add_argument("evidence",type=Path)
    args = p.parse_args()
    args.evidence.mkdir(parents=True,exist_ok=True)
    dist = args.dist.resolve()
    host = ThreadingHTTPServer(("127.0.0.1",0),partial(SiteHandler,directory=str(dist)))
    Thread(target=host.serve_forever,daemon=True).start()
    expected = re.findall(r'\bid (p\d+_\d+)\s*$', (GARDEN / "game/story.rpy").read_text(),re.M)
    report = {"export_sha256":identity(dist),"samples":[]}
    try:
        with sync_playwright() as pw:
            browser = pw.webkit.launch(headless=False)
            report["engine"] = browser.version
            page = browser.new_page(viewport={"width":1280,"height":800})
            page.add_init_script(script=OBSERVER)
            reader = Reader(page,"desktop",args.evidence,f"http://127.0.0.1:{host.server_port}/")
            reader.visit()
            reader.click("开始阅读")
            reader.line(expected[0])
            reader.menu("preferences","设置")
            reader.click("整页")
            reader.close(expected[0])
            for beat in expected:
                state = reader.line(beat)
                if beat == "p05_09":
                    page.wait_for_timeout(3000)
                    for _ in range(2):
                        data = page.evaluate("outputSample()")
                        data["play_position"] = page.evaluate(QUERY,"renpy.music.get_pos()")
                        data["beat"] = beat
                        report["samples"].append(data)
                        page.wait_for_timeout(1150)
                    assert all(r["peak"] > 0 for r in report["samples"])
                    assert report["samples"][1]["play_position"] > report["samples"][0]["play_position"]
                if beat == "p06_06":
                    page.wait_for_timeout(1600)
                    data = page.evaluate("outputSample()")
                    data["beat"] = beat
                    report["samples"].append(data)
                    assert data["peak"] == 0
                    break
                reader.click("下一段",current=state)
            report["console_audio"] = [s for s in reader.console if "Can play" in s or "channel count" in s]
            report["js_errors"] = reader.errors
            report["passed"] = True
            browser.close()
    finally:
        (args.evidence / "webkit-output.json").write_text(json.dumps(report,indent=2))
        host.shutdown()


if __name__ == "__main__":
    main()
