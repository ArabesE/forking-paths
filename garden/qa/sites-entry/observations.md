# Browser host observations

Chromium 156 on Debian, isolated profiles. The unsupported test uses the real browser switch that disables WebGL. The supported test uses software WebGL 2. A 390 by 844 viewport showed a Chinese explanation and focused retry button, and made no WASM request. A supported run passed the illustrated load screen and opened the native engine. From the running canvas, Shift+F10 opened the archive tools, Tab moved to export, and Escape closed them and returned focus to their button.

A warm service-worker cache in the stock export returned the old text A after an online server update. Revalidation via a fetch cache option preserved the original Request and returned the new text B. With networking then disabled, the same client retrieved B from cache. The probe uses the exported service worker on a disposable local origin. It does not test cold offline startup or access to an existing reader's IndexedDB.

Reproduce with `python check_entry.py /path/to/dist /path/to/evidence` and `python check_cache.py /path/to/dist`. The two PNGs capture the changed launch shell; full gameplay evidence is stored separately.
