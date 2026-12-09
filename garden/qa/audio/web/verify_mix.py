"""Audit the exported game's real stereo destination while a reader advances."""
import argparse
import base64
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GARDEN = HERE.parents[2]
sys.path.insert(0, str(GARDEN / "tools"))
from verify_package import PROFILES, QUERY, Reader, SiteHandler, identity


def capture(dist, profile, evidence, delay_decode=0, pickup_only=False, rapid=False):
    width, height, touch = PROFILES[profile]
    host = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=str(dist)))
    Thread(target=host.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{host.server_port}/"
    evidence.mkdir(parents=True, exist_ok=True)
    report = {"profile": profile, "export_sha256": identity(dist), "events": []}
    marks = {"p01_00":"opening","p05_09":"train","p06_06":"halt","p07_02":"lane",
             "p08_08":"distant","p17_00":"before-record","p17_01":"record",
             "p19_02":"room","p28_00":"disturbance","p37_00":"silence"}
    expected = re.findall(r'\bid (p\d+_\d+)\s*$', (GARDEN / "game/story.rpy").read_text(), re.M)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path="/usr/bin/chromium",
                ignore_default_args=["--mute-audio"], args=["--use-angle=swiftshader",
                "--enable-webgl","--enable-unsafe-swiftshader","--disable-dev-shm-usage"])
            report["chromium"] = browser.version
            ctx = browser.new_context(viewport={"width":width,"height":height}, has_touch=touch,
                                      is_mobile=touch, device_scale_factor=1)
            page = ctx.new_page()
            page.add_init_script(path=HERE / "audit-output.js")
            if delay_decode:
                # The third and fourth distinct decodes follow the rail and lane
                # and belong to the two record perspectives in this cold profile.
                page.add_init_script(script="""
                    (() => {
                        const original = BaseAudioContext.prototype.decodeAudioData;
                        let count = 0;
                        window.deferredAudioDecodes = [];
                        window.returnedAudioDecodes = [];
                        BaseAudioContext.prototype.decodeAudioData = function(bytes, ok, fail) {
                            const number = ++count;
                            if ((number === 3 || number === 4) && ok) {
                                deferredAudioDecodes.push(number);
                                return original.call(this,bytes,buffer => setTimeout(() => {
                                    returnedAudioDecodes.push({number,wall_ms:performance.now(),
                                                              context_s:this.currentTime});
                                    ok(buffer);
                                }, DELAY),fail);
                            }
                            return original.call(this,bytes,ok,fail);
                        };
                    })();
                """.replace("DELAY", str(delay_decode)))
                report["injected_decode_driver_delay_ms"] = delay_decode
            reader = Reader(page, profile, evidence, url)

            def event(name, beat):
                web = page.evaluate("auditTransport()")
                value = {"name":name,"beat":beat,"web":web,
                         "sources":page.evaluate("audioAudit.events.slice()")}
                report["events"].append(value)
                (evidence / "transport.json").write_text(json.dumps(report, indent=2))
                print(profile, name, [(c["name"], round(c["position_ms"])) for c in web["channels"]], flush=True)
                return value

            def mute_click():
                state = reader.inspect()
                # Ren'Py supplies self-voicing strings for desktop actions and labels
                # for pocket buttons. The score mixer is first on both settings pages.
                labels = [name for name, _ in state["focus"] if "静音" in name or "恢复" in name]
                if not labels:
                    raise AssertionError(("Mute control offscreen", state["focus"]))
                reader.click(" ".join(labels[0].split()), current=state)

            reader.visit()
            reader.click("开始阅读")
            reader.line(expected[0])
            reader.menu("preferences", "设置", "阅读设置")
            reader.click("整页")
            reader.wait(lambda s:s["cps"] == 0, "Instant reading")
            reader.close(expected[0])
            assert page.evaluate("beginAudit()")
            report["start_wall_ms"] = page.evaluate("audioAudit.started")
            report["start_context_s"] = page.evaluate("renpyAudio.context.currentTime")
            for beat in expected:
                state = reader.line(beat)
                if rapid and beat in ("p08_08","p17_01","p19_02"):
                    # Real next buttons traversed the entire lane and study.
                    # Hold at the room until the delayed record callbacks arrive.
                    if beat == "p19_02":
                        event("room-entered-under-delay",beat)
                        page.wait_for_function("window.returnedAudioDecodes.length === 2",timeout=110000)
                        page.wait_for_timeout(2700)
                        e = event("room-after-abandoned-arrival", beat)
                        returned = page.evaluate("window.returnedAudioDecodes")
                        assert sorted(x["number"] for x in returned) == [3,4], returned
                        report["callback_deliveries"] = returned
                        # playing_name may still list a canceled, zero-position
                        # queue entry. Check the actual connected output sources.
                        running = [c["name"] for c in e["web"]["channels"] if c["position_ms"] > 0]
                        assert running == ["audio/room_study.ogg"], running
                        assert e["web"]["peak"] > 0
                        starts = [op for op in e["sources"] if op["event"] == "start"]
                        # A slow reader may pass the end of the room loop. A new
                        # source for the same decoded buffer is an ordinary lap.
                        unique = {op["buffer"]:op["duration"] for op in starts}
                        assert list(unique.values()) == [37.6,48,46], unique
                        (evidence / "transport.json").write_text(json.dumps(report,indent=2))
                        reader.load(3,"p17_01")
                        page.wait_for_function("""() => {
                            const c=auditTransport().channels.filter(x => x.name.includes('disc_'));
                            return c.length===2 && c.every(x => x.position_ms>100);
                        }""",timeout=90000)
                        page.wait_for_timeout(2300)
                        loaded = event("loaded-pending-bookmark","p17_01")
                        active = [c for c in loaded["web"]["channels"] if c["position_ms"] > 0]
                        assert len(active)==2 and all("disc_" in c["name"] for c in active), active
                        assert abs(active[0]["position_ms"]-active[1]["position_ms"]) < 150
                        break
                    event("rapid-" + marks[beat],beat)
                    if beat == "p17_01":
                        reader.bookmark(3,beat)
                elif beat in marks and not rapid:
                    delay = {"p06_06":1200,"p08_08":2600,"p17_00":400,
                             "p17_01":1200,"p19_02":3600,"p37_00":2500}.get(beat,1700)
                    page.wait_for_timeout(delay)
                    e = event(marks[beat], beat)
                    if beat == "p08_08" and profile == "phone-portrait":
                        # Hold the actual page through a complete turn of the disc.
                        page.wait_for_function("""() => {
                            const events = audioAudit.events.filter(e => e.event === 'start' && e.duration === 48);
                            return events.length >= 5;
                        }""", timeout=150000)
                        page.wait_for_timeout(400)
                        lap = event("record-next-lap",beat)
                        channels = [c for c in lap["web"]["channels"] if "disc_" in c["name"]]
                        assert len(channels) == 2
                        assert abs(channels[0]["position_ms"] - channels[1]["position_ms"]) < 150
                    if beat in ("p17_00","p17_01"):
                        channels = [c for c in e["web"]["channels"] if "disc_" in c["name"]]
                        assert len(channels) == 2
                        assert abs(channels[0]["position_ms"]-channels[1]["position_ms"]) < 100
                        # The SDK connects fade, master, secondary perspective and relative
                        # gains in order after the stereo panner. Inspect the graph
                        # the browser actually built, including a loop successor.
                        all_starts = [s for s in e["sources"] if s["event"] == "start" and s["duration"] == 48]
                        disc_buffers = list(dict.fromkeys(s["buffer"] for s in all_starts))[-2:]
                        current_starts = [next(s for s in reversed(all_starts) if s["buffer"] == buf)
                                          for buf in disc_buffers]
                        gains = {p["id"]: p["gains"] for p in e["web"]["paths"]}
                        pair = [round(gains[s["id"]][2], 2) for s in current_starts]
                        assert pair == ([1.0,0.0] if beat == "p17_00" else [0.0,1.0]), pair
                        if beat == "p17_00":
                            lane = all_starts[0]
                            lane_stop = next(s for s in e["sources"] if s["event"] == "stop"
                                             and s["id"] == lane["id"] and s["args"])
                            # Even the fade's beginning must follow actual pickup.
                            disc_start = next(s for s in all_starts if s["buffer"] == disc_buffers[0])
                            assert lane_stop["at"] >= disc_start["at"]
                            starts_before = list(e["sources"])
                        else:
                            assert e["sources"] == starts_before, "Pickup restarted the source"
                    if beat == "p17_01":
                        reader.menu("preferences","设置","阅读设置")
                        mute_click()
                        page.wait_for_timeout(1600)
                        assert page.evaluate(QUERY, "preferences.get_mute('music')")
                        muted = event("mute",beat)
                        assert muted["web"]["peak"] == 0
                        mute_click()
                        page.wait_for_timeout(1600)
                        assert not page.evaluate(QUERY, "preferences.get_mute('music')")
                        restored = event("restore",beat)
                        assert restored["web"]["peak"] > 0
                        reader.close(beat)
                        if pickup_only:
                            break
                        if profile == "desktop" and not rapid:
                            reader.bookmark(3,beat)
                    if beat == "p19_02" and profile == "desktop" and not (pickup_only or rapid):
                        reader.load(3,"p17_01")
                        page.wait_for_function("""() => {
                            const c = auditTransport().channels.filter(x => x.name.includes('disc_'));
                            return c.length === 2 && c.every(x => x.position_ms > 100);
                        }""",timeout=60000)
                        page.wait_for_timeout(500)
                        loaded = event("loaded-record","p17_01")
                        channels = loaded["web"]["channels"]
                        assert len(channels) == 2 and all("disc_" in c["name"] for c in channels)
                        # The SDK restores loops on a load. Compare the two
                        # resumed perspectives after they have both started.
                        assert abs(channels[0]["position_ms"] - channels[1]["position_ms"]) < 150
                        section = expected[expected.index("p17_01"):expected.index(beat)]
                        for again in section:
                            state = reader.line(again)
                            reader.click("下一段",current=state)
                        state = reader.line(beat)
                        page.wait_for_timeout(2600)
                        restored_room = event("room-after-bookmark",beat)
                        assert [c["name"] for c in restored_room["web"]["channels"]] == ["audio/room_study.ogg"]
                    if beat == "p37_00":
                        assert e["web"]["peak"] == 0
                reader.click("下一段",current=state)
            if not (pickup_only or rapid):
                reader.screen("colophon")
                page.wait_for_timeout(2200)
                closing = event("colophon",None)
                assert closing["web"]["peak"] == 0
            if delay_decode:
                report["deferred_decodes"] = page.evaluate("window.deferredAudioDecodes")
                assert report["deferred_decodes"] == [3, 4]
            data = page.evaluate("endAudit()")
            (evidence / "web-mix.webm").write_bytes(base64.b64decode(data))
            report["errors"] = reader.errors
            report["passed"] = True
            (evidence / "transport.json").write_text(json.dumps(report,indent=2))
            browser.close()
    finally:
        host.shutdown()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dist",type=Path)
    p.add_argument("profile",choices=PROFILES)
    p.add_argument("evidence",type=Path)
    p.add_argument("--delay-decode-ms", type=int, default=0)
    p.add_argument("--pickup-only", action="store_true")
    p.add_argument("--rapid", action="store_true")
    o = p.parse_args()
    capture(o.dist.resolve(),o.profile,o.evidence,o.delay_decode_ms,o.pickup_only,o.rapid)
