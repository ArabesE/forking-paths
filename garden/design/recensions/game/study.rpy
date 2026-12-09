
define config.name = "校读"
define config.screen_width = 1280
define config.screen_height = 720
define config.save_directory = "forking-paths-private-study"
define config.main_menu_music = None
define left_reading = "一支军队翻越荒山投入战斗，困苦万状的山地行军使他们不惜生命，因而轻而易举地打了胜仗。"
define right_reading = "同一支军队穿过一座正在欢宴的宫殿，兴高采烈的战斗像是宴会的继续，他们也夺得了胜利。"
define refrain = "英雄们就这样战斗，可敬的心胸无畏无惧，手中的钢剑凌厉无比，只求杀死对手或者沙场捐躯。"
style leaf is text:
    font "leaf.otf"
    color "#282f2a"
    size 32
    line_spacing 10
    language "unicode"
screen collate(phase):
    add Solid("#e3d9c2")
    add Solid("#973f32") xpos 82 ypos 95 xsize 42 ysize 6
    text "余准的证言　／　同一章的两种写法" style "leaf" xpos 82 ypos 123 size 22
    if phase < 2:
        text ("其一" if phase == 0 else "其二") style "leaf" xpos 160 ypos 225 size 61
        text (left_reading if phase == 0 else right_reading) style "leaf" xpos 160 ypos 335 xsize 930
    else:
        add Solid("#b8ab93") xpos 638 ypos 212 xsize 2 ysize 240
        for idx, variant in enumerate([left_reading, right_reading]):
            text ("其一" if idx == 0 else "其二") style "leaf" xpos (86+idx*616) ypos 216 size 40
            text variant style "leaf" xpos (86+idx*616) ypos 300 xsize 493 size 29
        add Solid("#8f806c") xpos 86 ypos 492 xsize 1108 ysize 1
        text refrain style "leaf" xpos 86 ypos 522 xsize 1108 size 26
    key "dismiss" action Return()
    if capture:
        timer 0.6 action Function(renpy.screenshot, config.basedir + "/plate-%d.png" % phase)
        timer 1.0 action Return()
init python:
    import os
    capture = os.environ.get("VN_CAPTURE") == "1"
label main_menu:
    jump start
label start:
    call screen collate(0)
    call screen collate(1)
    call screen collate(2)
    $ renpy.quit()
