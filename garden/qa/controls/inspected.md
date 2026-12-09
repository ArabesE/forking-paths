# Reader controls and typography

The interface reviewer inspected actual Ren'Py 8.6.2 frames and exercised the same native controls from the automated test driver. The renderer was Mesa llvmpipe on Linux x86_64. The game canvas was 1280 × 720. These runs used SDL's offscreen video and dummy sound drivers. Audio quality and a physical device were outside these observations.

## Opening and ordinary reading

The full-height tree plate at the right balances the offset two-line title at the left. Entering the story opens a cream leaf with a single centered title. On the dedication screen, the note button has its own dark field on the paper. The historian uses dark text on that same field, giving the reader a visible shift to light-on-dark type when the testimony begins. The plain dark strip at the foot retains the reading controls across both forms. See the current images under qa/runtime-frames.

The longest testimony beat, p04_07, exposed a fault at large size in the initial implementation. The fourth line touched the toolbar divider. Moving the enlarged pane upward to y=372 allowed all four lines of the sentence to sit clearly above the divider in the corrected frame. The standard 30px text uses three lines here. The window remains visible above both versions. Compared long-enlarged.png and long-standard.png after restoration. The Chinese serif and sans faces include U+3761 (㝡) in their character maps.

## Reader tasks

- Enabled large text and direct transitions on the history frame. Saved the longest testimony passage using the third slot on the second page of bookmarks, advanced to the next line, reopened page two, loaded the slot and recovered the named passage. An earlier screen-local tab variable did not reliably reflect the visible page; the top-level screen now owns it.
- Opened the reading history after both original notes had been reached. Used the original editor's note shortcut, closed the note back to history, and returned to the testimony sentence just restored. The manuscript comparison was absent at this point. The history index records the note number and availability of the comparison for each visited page. Reading an earlier save limits the index to that save's history.
- Advanced from the first title using the footer control, then rolled back from the restored longest passage. The footer button uses Ren'Py's native interaction return. It replaced an event-queue approach that failed a direct pointer-target test.
- Started with a clean disposable project and save directory. New-game entry appeared and Continue was absent. The skip control was unavailable on the first visit to the missing-pages sentence. After rolling back, skip became available and retraced the known statement, stopped on the first unread telephone line, and became unavailable there. Auto mode switched on and off from the reading strip. The test ended at the line about Madden in Runeberg's house. See fresh-skip.log and its source in this directory. To reproduce, copy game/ into an empty temporary project excluding saves/, cache/, and *.rpyc; add fresh-skip.rpy.txt under game/ as probe.rpy; run the named test with a new RENPY_PATH_TO_SAVES directory.
- Independent regression traces for the full-source control path are in bookmark-history.log and the qualified engine records. The isolated fresh-skip log concerns only the dedicated fresh-profile task. No human playtest is represented.

The user-selectable system narration depends on the host's speech service and installed voices. These tests did not verify Chinese TTS output on an end user's computer.
