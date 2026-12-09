# The soundtrack follows the reader's actual advances and uses one mixer.
# A working SDL output backend is required; SDL's dummy driver accepts PCM
# on headless Linux. These assertions cover transport, never listening quality.
testcase audio_sequence:
    if "从头阅读":
        click "从头阅读"
    else:
        click "开始阅读"
    advance until "证言记录缺了前两页" timeout 60.0
    assert eval renpy.music.get_playing() is None
    advance until "列车终于开动" timeout 90.0
    pause until eval (renpy.music.get_pos() or 0) > 0.15
    assert eval renpy.music.get_playing() == "audio/room_rail.ogg"
    advance until "没有人报站名" timeout 30.0
    pause until eval renpy.music.get_playing() is None
    advance until "走上那条僻静的路" timeout 30.0
    pause until eval renpy.music.get_playing() == "audio/air_lane.ogg"
    advance until "一阵清越的乐声" timeout 30.0
    pause until eval (renpy.music.get_pos(channel="record_garden") or 0) > 1.0
    pause until eval garden_record_wait_from is None and renpy.music.get_playing() is None
    assert eval renpy.music.get_playing(channel="record_garden") == "audio/disc_far.ogg"
    assert eval renpy.music.get_playing(channel="record_study") == "audio/disc_near.ogg"
    assert eval renpy.audio.audio.get_channel("record_study").context.secondary_volume == 0
    advance until "留声机上的唱片还在旋转" timeout 60.0
    assert eval renpy.audio.audio.get_channel("record_study").context.secondary_volume == 1
    assert eval renpy.audio.audio.get_channel("record_garden").context.secondary_volume == 0
    assert eval abs(renpy.music.get_pos(channel="record_study") - renpy.music.get_pos(channel="record_garden")) < 0.15
    keysym "rollback"
    assert "永乐大典"
    assert eval renpy.audio.audio.get_channel("record_study").context.secondary_volume == 0
    assert eval renpy.audio.audio.get_channel("record_garden").context.secondary_volume == 1
    advance until "留声机上的唱片还在旋转"
    assert eval renpy.audio.audio.get_channel("record_study").context.secondary_volume == 1
    advance until "我的不可挽回的决定可以等待" timeout 30.0
    pause until eval renpy.music.get_playing() == "audio/room_study.ogg"
    pause until eval renpy.music.get_playing(channel="record_garden") is None and renpy.music.get_playing(channel="record_study") is None
    click "设置"
    click id "folio_mute_music"
    assert eval preferences.get_mute("music")
    click id "folio_mute_music"
    assert eval not preferences.get_mute("music")
    click "返回阅读"
    pause until eval renpy.music.get_playing() == "audio/room_study.ogg"
    click "存档"
    click "书签 03"
    if screen "confirm":
        click "确定"
    assert eval renpy.can_load("1-3")
    click "返回阅读"
    advance until "我又感到刚才说过的躁动" timeout 90.0
    pause until eval renpy.music.get_playing() is None
    click "读档"
    click "书签 03"
    if screen "confirm":
        click "确定"
    assert "我的不可挽回的决定可以等待"
    pause until eval renpy.music.get_playing() == "audio/room_study.ogg"
    advance until "我又感到刚才说过的躁动" timeout 90.0
    pause until eval renpy.music.get_playing() is None
    advance until screen "colophon" timeout 60.0
    assert eval renpy.music.get_playing() is None
