# Exercise font size and bookmark pages with the longest actual paragraph.
testcase folio_large_and_bookmark:
    screenshot "entry"
    if "从头阅读":
        click "从头阅读"
    else:
        click "开始阅读"
    pause until screen "say"
    pause 0.45
    screenshot "leaf-title"
    click "下一段"
    assert "献给维多利亚"
    screenshot "dedication"
    click "下一段"
    assert "利德尔·哈特"
    click "设置"
    click "大字"
    click "直接切换"
    click "整页"
    click "返回阅读"
    screenshot "frame-enlarged"
    # Use the same visible page control as a reader returning from settings.
    click "下一段"
    assert eval (renpy.game.context().translate_identifier == "p03_01")
    click "下一段" until "马登那张叫人难以容忍" timeout 60.0
    screenshot "long-enlarged"
    click "存档"
    click "书签 2"
    click "书签 03"
    if screen "confirm":
        click "确定"
    assert eval renpy.can_load("2-3")
    click "返回阅读"
    click "下一段"
    assert "准备轰击"
    click "读档"
    click "书签 2"
    click "书签 03"
    if screen "confirm":
        click "确定"
    assert "马登那张叫人难以容忍"
    click "设置"
    click "标准"
    click "渐变"
    click "返回阅读"

    click "回顾"
    assert "题献注"
    assert "原编者注"
    assert not "对读两种写法"
    click "原编者注"
    assert screen "folio_note_sheet"
    click "合上注页"
    assert screen "history"
    click "返回阅读"
    assert "马登那张叫人难以容忍"
    screenshot "long-standard"
    keysym "rollback"
    assert "随后我想"
