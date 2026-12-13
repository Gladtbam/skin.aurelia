# SPDX-License-Identifier: GPL-3.0-only
"""Entry point for the skin's RunScript calls:

    RunScript(script.aurelia.helper,tracks)          details page opened
    RunScript(script.aurelia.helper,select,audio)    choose a track (audio, subtitle or video)
    RunScript(script.aurelia.helper,jump,season,12)  open another item's details page (see jump.py)
    RunScript(script.aurelia.helper,back)            back to the details page before
"""
import sys

from resources.lib import jump, tracks


def main(args):
    if args[:1] == ["tracks"]:
        tracks.load()
    elif args[:1] == ["select"] and len(args) > 1 and args[1] in tracks.KINDS:
        tracks.select(args[1])
    elif args[:1] == ["jump"] and len(args) > 2:
        jump.jump(args[1], args[2])
    elif args[:1] == ["back"]:
        jump.back()


if __name__ == "__main__":
    main(sys.argv[1:])
