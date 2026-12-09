define build.name = "ForkingPaths"
define build.executable_name = "ForkingPaths"

init python:
    # Include the game and Ren'Py runtime. Keep the original EPUB, production
    # records, verification evidence and previous packages outside player builds.
    build.classify("game/saves/**", None)
    build.classify("game/cache/**", None)
    build.classify("game/**", "all")
    build.classify("**", None)
    build.package("linux-x86_64", "tar.bz2", "linux renpy all", "Linux x86_64")
