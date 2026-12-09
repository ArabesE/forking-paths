# Touch reading and rotation

The compact layout uses the same Ren'Py say statements, character names, notes, manuscript text, history list and save slots as desktop. The adaptation keeps the original advance, auto-forward, skip and rollback mechanics. Touch readers reach marginalia directly from the line it annotates. Reading settings and the archive sit behind a single menu.

The initial Sites edition scaled its 1280 × 720 scene down to a narrow horizontal strip in portrait. At 390 CSS pixels wide, its original note button was about 32 × 14 CSS pixels. The first phone study let an independent reviewer open the printed dedication note and close it at the same line. The reviewer observed roughly 16–17 CSS pixels for the note text. Subsequent button sizing and the final viewport checks are recorded by the current run.

The portrait reading sheet retains the complete horizontal illustration above the testimony. Landscape uses a cropped band with the figures' hands and faces in view, with its reading panel adjusted for large type. Newspaper passages retain the narrator's attribution on paper. The last sentence stands by itself and advances on the reader's normal gesture.

## Reproduce the browser check

Run this command from the garden project root against a built Sites directory. It requires Chromium at /usr/bin/chromium, Python 3, Playwright and permission to serve the files on loopback.

    python qa/phone/check_rotation.py /path/to/dist /path/to/evidence --ending

The test inspects the active Ren'Py focus rectangles and dispatches actual browser touch events. It opens the original note, changes type size, reads the longest opening testimony beat, rotates without restarting, opens history in each orientation, writes a real manual bookmark in landscape and restores that page in portrait. The optional ending pass adds the pointing hand, Albert's smile, the newspaper and the final private sentence in landscape, followed by the colophon and return. The JSON records the exact tested distribution hash, browser version, input actions, final state and renderer projection. Hardware sound, device cutouts, operating-system gestures, physical Safari/Android and human comfort require separate device or reader evaluation.

## Composition check

The four images in staging-candidate are actual captures of a 844 × 390 Chromium touch viewport at enlarged type. At p22_00 the hand, gesture direction and Albert's face are visible together. At p36_00 the upper band shows the smile as the line describes it. The newspaper page still labels the passage as testimony. The last sentence stays centered with the normal next-page button. This review also traversed the three orientations and the ending through 163 inputs. The candidate directory was finalized while that browser session was open, so these captures document composition only. The frozen distribution needs its own hash-bound runtime evidence.

A separate Chromium 156 desktop session opened and closed the browser's actual Fullscreen API through the Chinese settings. After closing reading settings, a real Space key advanced from p01_00 to p02_00. The companion desktop-display.json records the interaction. The SDK's named dismiss event can wait indefinitely when focus remains on another widget in an automation script. The restored-page tests exercise the visible Next button and assert the adjacent narrative ID.

## Frozen package result

The exact distribution with content SHA-256 71c140ba7f2979c07f65b7388d25cc86896a7c2627a6cbf7228916ea12d78bcc passed check_rotation.py in Chromium 156.0.8078.79 using SwiftShader WebGL. Its checksum matched both the build receipt and a second digest after the test. The qualified folder contains the 39 input actions, screenshots, renderer rectangles and final state. No page errors occurred. On each rotation the enlarged text of p04_07 and the active reading position survived. A bookmark written in landscape restored that page in the smaller portrait viewport.

| Browser viewport, CSS px | Ren'Py virtual stage | Rendered viewport, CSS px |
| --- | --- | --- |
| 390 × 844 | 1280 × 2800 | 385 × 844, centered horizontally |
| 844 × 390 | 1280 × 720 | 693 × 390, centered horizontally |
| 360 × 640 | 1280 × 2240 | 360 × 630, centered vertically |

Device pixel ratio was 1. The shorter frozen-package test covers opening, note, history, preferences, orientation and save/load. The longer candidate test above covered the later compositions. Whole-story verification of the frozen export is tracked separately in the release evidence.
