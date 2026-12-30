BLENDER_USER_CONFIG="$PWD/uicheck/config" TMPDIR="$PWD/uicheck/tmp" XDG_CACHE_HOME="$PWD/uicheck/cache" ./blender.sh window verify_ui.py > uilog 2>&1; tail -10 uilog
