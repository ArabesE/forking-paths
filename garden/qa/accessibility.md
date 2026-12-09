# Desktop reading and accessibility review

## Environment and coverage

The reviewer used the authoritative Ren'Py game in two Linux x86_64 runtime configurations. The engine's virtual stage was 1280 × 720. The native testcase rendered at 1280 × 720; a second session ran in an actual SDL X11 window resized with XResizeWindow on an independent Xvfb display. Both xwininfo and the engine reported an actual drawable of 960 × 540 in the second session. XTest delivered mouse and keyboard input to that window. Screenshots in access-frames/ are captures of its X11 pixels at native size. This measures a resized desktop window; no phone, touch interaction, or physical monitor was tested.

Confirm the dimensions in access-frames/window.txt and the virtual/physical pairs in access-frames/actions.jsonl. The disposable game copy had only a read-only screen-state observer added for the input log. It read scene/overlay state and dimensions without changing story variables or advancing it. The controls/, runtime-frames/ and layout/ records cover additional reading and geometry checks.

## Reading and adjustment

At 960 × 540 the Chinese serif runs continuously across the historian's page without touching its edge. The dark note button and dark body text stand out against the cream paper, while the testimony uses light text on the dark field. The default text is 30 virtual pixels; selecting 大字 changes it to 36. The reviewer entered settings from the reading strip, selected 大字, and returned to the same historian sentence. This preserved the page. The volume and reading preferences remain reachable from the same menu. Enlarging the type reduces the exposed height of the image during testimony, while retaining its portion above the text.

An actual enlarged view of the longest deposition passage previously pressed against the toolbar. Raising the enlarged panel by 42 virtual pixels cleared the fourth line. The full-size large and standard comparison frames are runtime-frames/long-enlarged.png and runtime-frames/long-standard.png. Both bundled CJK faces contain 㝡; the native transcript uses this character where the EPUB inserts the image glyph. Introductory sections use a different paper field, with their own text placement and essentially more room.

## Recovery, pacing and notes

From an empty save profile, the reviewer opened the Ocampo note on the dedication and dismissed it with Escape. The dedication remained in view. In the native control testcase, the history index offered the two original notes after both anchors had appeared. It omitted the unreached manuscript comparison. The reviewer opened the editor's note from history, closed it back to history and returned to the same testimony sentence. On page two of the manual bookmarks, saving into slot three, moving past the longest sentence, and restoring it recovered that sentence and its note availability.

The isolated seen-state run checked disabled skipping at an unread line, enabled skipping after rollback, and a stop at the first unread telephone line. The automatic-reading toggle could be turned on and off from the strip. The print leaf, paper note and reading toolbar all retained live text after the new typography was applied.

The tested settings included large text, instant reveal, gradual reveal, direct transitions and audio mute. No claim is made for comprehension of synthesized Chinese speech: the system narration uses the user's speech service and available voices. A human assistive-technology or device review remains separate.

## Comparison, focus and ending at 960 × 540

After the two versions and their common refrain had been read, the reader opened 对读两种写法. The actual large-type sheet shows the hardship of the march in the left column and the continuation of a feast in the right, separated by a fine vertical rule. Their repeated martial line occupies one full-width block below. All three texts and the close control are simultaneously visible. No horizontal scroll or route selection was necessary. Right-arrow followed by Return closed the sheet. The X11 capture and state log show the same “从那一刻开始” sentence after return. The history view at that point contained both reached notes and the manuscript shortcut.

The final confession stayed visible until space was pressed. In the credits, Right-arrow visibly illuminated the 合卷 button with a rectangular focus field. Return activated it and took the reader to the title. See access-frames/compare-kbd.jpg, compared-return.jpg, history.jpg, final-line.jpg, colophon-focus.jpg and finish.jpg. The input log records both the active screen and underlying text. At 960 × 540 the footer labels are visibly finer than the prose; the large-type option enlarges reading material, including both note sheets and the comparison. Desktop keyboard shortcuts remain available independent of footer scale.

## Version and conclusion

The resized-window copy preceded the final additional lane/study plates, letter inscription and bedroom reframe. It used the same interface file, dialogue, comparison/notes, and input definitions as the final game. After checking the native script diff, the reviewer also inspected the newer captured compositions in qa/independent/revised-inscription.jpg and final-room-and-study.jpg. The inscription becomes visible at Yu's reading and is reproduced as full-size live text; neither enlarged nor standard text covers the face in the finalized study composition. The final bedroom composition gives the bed rail its own space above the solid dialogue panel. The two full traversals summarized in qa/layout/full/README.md cover all 136 native text interactions in both sizes, including the revised placements.

On the tested Linux desktop configurations, the two structured reading tasks can be completed, reviewed, and dismissed without a state loss. After the large-type repair no remaining overflow, missing note control or blocked return was encountered in the stated coverage.
