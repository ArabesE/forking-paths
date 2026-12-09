# Runtime-only QA. Screenshots and manual-slot checks are isolated by the build
# script's temporary save directory. These cases use the game's normal controls.
testsuite global:
    before testcase:
        $ _test.timeout = 12.0
        $ _test.transition_timeout = 0.08
        $ _test.screenshot_directory = "qa/runtime-frames"
        if not screen "main_menu":
            run MainMenu(confirm=False)

testcase settings_and_navigation:
    screenshot "title.png"
    click "设置"
    assert screen "preferences"
    click "大字"
    assert eval persistent.folio_large
    screenshot "preferences.png"
    click "逐字"
    assert eval (preferences.text_cps > 0)
    click "整页"
    click "标准"
    click "操作说明"
    assert screen "help"
    click "题记"
    assert screen "about"
    click "返回书名页"
    assert screen "main_menu"

testcase interrupted_testimony:
    if "从头阅读":
        click "从头阅读"
    else:
        click "开始阅读"
    advance until "查看原注"
    click "查看原注"
    assert screen "folio_note_sheet"
    assert eval ("Victoria Ocampo" in renpy.get_screen("folio_note_sheet")._tts_all(False))
    screenshot "dedication-note.png"
    keysym "game_menu"
    assert not screen "folio_note_sheet"
    assert "查看原注"
    assert not "对读两种写法"
    assert eval (renpy.game.context().translate_identifier == "p02_00")
    click "存档"
    click "书签 01"
    if screen "confirm":
        click "确定"
    assert eval renpy.can_load("1-1")
    click "返回阅读"
    advance repeat 3
    click "回顾"
    assert screen "history"
    screenshot "testimony-history.png"
    click "返回阅读"
    click "读档"
    click "书签 01"
    if screen "confirm":
        click "确定"
    assert screen "say"
    assert eval (renpy.game.context().translate_identifier == "p02_00")
    assert "查看原注"
    assert not "对读两种写法"
    # Exercise automatic pacing after the exact-position save/load assertion.
    # A busy runner may legitimately advance the page while auto is enabled.
    click "自动"
    assert eval preferences.afm_enable
    click "自动"
    assert eval not preferences.afm_enable

testcase two_accounts_and_ending:
    if "从头阅读":
        click "从头阅读"
    else:
        click "开始阅读"
    advance until "对读两种写法" timeout 100.0
    click "对读两种写法" until screen "folio_compare_sheet"
    assert screen "folio_compare_sheet"
    assert eval all(fragment in renpy.get_screen("folio_compare_sheet")._tts_all(False) for fragment in ("荒山", "宫殿", "英雄们就这样战斗"))
    screenshot "collation.png"
    keysym "game_menu"
    assert not screen "folio_compare_sheet"
    assert "对读两种写法"
    keysym "rollback"
    assert not "对读两种写法"
    advance until "对读两种写法"
    click "存档"
    click "书签 02"
    if screen "confirm":
        click "确定"
    assert eval renpy.can_load("1-2")
    click "返回阅读"
    assert screen "say"
    assert not screen "confirm"
    assert not screen "folio_compare_sheet"
    assert eval (renpy.game.context().translate_identifier == "p28_00")
    # Explicitly turn the page after the menu context releases keyboard focus.
    click "下一段"
    assert eval (renpy.game.context().translate_identifier == "p28_01")
    click "下一段" until screen "colophon" timeout 100.0
    screenshot "colophon.png"
    click "合卷"
    assert screen "main_menu"
    click "读档"
    click "书签 02"
    if screen "confirm":
        click "确定"
    assert "对读两种写法"

# Each packaged installation runs this first on a new profile. The separate
# process in verify_package.py guarantees that previously seen lines cannot
# make a false pass (or a false failure) in the seen-text skip check.
testcase fresh_reader_controls:
    enabled __import__("os").environ.get("FORKING_PATHS_FRESH_PROFILE") == "1"
    assert "开始阅读"
    assert not "接续前读"
    click "开始阅读"
    advance until "证言记录缺了前两页"
    assert eval not preferences.skip_unseen
    assert eval not Skip().get_sensitive()
    keysym "rollback"
    assert "青岛大学前英语教师"
    assert eval Skip().get_sensitive()
    click "快进"
    pause until eval not renpy.is_skipping()
    assert "我挂上电话听筒"
    assert eval not Skip().get_sensitive()
    screenshot "fresh-reader-skip-stop.png"

# Start the installed executable a second time, then check both saves via the
# on-screen Load menu. These checks consume state created by the previous run.
testcase reopened_bookmarks:
    enabled __import__("os").environ.get("FORKING_PATHS_REOPEN_PROFILE") == "1"
    assert "接续前读"
    click "读档"
    click "书签 01"
    if screen "confirm":
        click "确定"
    assert "献给维多利亚"
    assert "查看原注"
    assert not "对读两种写法"
    click "查看原注"
    assert screen "folio_note_sheet"
    keysym "game_menu"
    click "读档"
    click "书签 02"
    if screen "confirm":
        click "确定"
    assert "从那一刻开始"
    assert "对读两种写法"
    click "对读两种写法"
    assert screen "folio_compare_sheet"
    screenshot "restored-collation.png"
