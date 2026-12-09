# Cross-browser checks

Use an actual, already-built deployment directory. Install the matching Playwright browser for the requested engine and its shared library dependencies, then run on a display where WebGL 2 is available.

```sh
python qa/browser-engines/check.py /path/to/dist firefox /path/to/firefox-report
python qa/browser-engines/check.py /path/to/dist webkit /path/to/webkit-report
```

Each run captures the title, progressive reading default, two notes and their return path, settings, a saved paragraph and a full refresh and restore. The driver observes the engine after actual pointer or keyboard input. Every result carries a digest of the deployment files. The independent Chromium suite also covers touch, both phone orientations, tablet, the long manuscript and the ending. Linux WebKitGTK is a separate browser implementation from Safari on a physical Apple device.

In a development WebKitGTK run, a synthetic pointer moved and pressed in the same instant that the engine exposed an annotation. The following page appeared. A separate run on another candidate reached both annotations and saved successfully but missed the first synthetic title click after refreshing. The check now moves a real pointer to the target and waits until the engine reports that actual hovered control before pressing. Records retain any unmatched targets or repeated clicks. The startup budget also allows for a software-only renderer and the first WebAssembly compilation.

At the owner-requested pause, Firefox 153 and WebKitGTK 26.5 had rendered real text, changed reading settings and opened the dedication note. The Firefox probe failed during a later read-only hover query. The WebKit rehearsal missed a rapidly exposed note target. Neither was recorded as a completed save/load or complete-route result for the final public payload. The Chromium runs and 136-address native comparison have their own separately identified builds and coverage.
