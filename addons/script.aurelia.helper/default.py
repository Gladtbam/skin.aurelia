# SPDX-License-Identifier: GPL-3.0-only
"""Entry point for the skin's RunScript calls:

    RunScript(script.aurelia.helper,tracks)          details page opened
    RunScript(script.aurelia.helper,select,audio)    choose a track (audio, subtitle or video)
"""
import sys

from resources.lib import tracks


def main(args):
    if args[:1] == ["tracks"]:
        tracks.load()
    elif args[:1] == ["select"] and len(args) > 1 and args[1] in tracks.KINDS:
        tracks.select(args[1])


if __name__ == "__main__":
    main(sys.argv[1:])
