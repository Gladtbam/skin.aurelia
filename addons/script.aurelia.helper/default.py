# SPDX-License-Identifier: GPL-3.0-only
"""Entry point for the skin's RunScript calls:

    RunScript(script.aurelia.helper,tracks)          details page opened
    RunScript(script.aurelia.helper,select,audio)    choose a track (audio, subtitle or video)
    RunScript(script.aurelia.helper,jump,season,12)  open another item's details page (see jump.py)
    RunScript(script.aurelia.helper,back)            back to the details page before
    RunScript(script.aurelia.helper,season,3,1)      season page opened (see season.py)
    RunScript(script.aurelia.helper,episoderow,25)   episode page opened (see episodes.py)
    RunScript(script.aurelia.helper,play,25)         play an episode, resuming (",start": from the start)
    RunScript(script.aurelia.helper,playshow,3)      play a show's next episode
    RunScript(script.aurelia.helper,upnext)          the next-episode card's Play now (see upnext.py)
"""
import sys

from resources.lib import episodes, jump, season, tracks, upnext


def main(args):
    if args[:1] == ["tracks"]:
        tracks.load()
    elif args[:1] == ["select"] and len(args) > 1 and args[1] in tracks.KINDS:
        tracks.select(args[1])
    elif args[:1] == ["jump"] and len(args) > 2:
        jump.jump(args[1], args[2])
    elif args[:1] == ["back"]:
        jump.back()
    elif args[:1] == ["episoderow"] and len(args) > 1:
        episodes.load(args[1])
    elif args[:1] == ["season"] and len(args) > 2:
        season.load(args[1], args[2])
    elif args[:1] == ["play"] and len(args) > 1:
        season.play(args[1], from_start=args[2:3] == ["start"])
    elif args[:1] == ["playshow"] and len(args) > 1:
        season.play_show(args[1])
    elif args[:1] == ["upnext"]:
        upnext.play_now()


if __name__ == "__main__":
    main(sys.argv[1:])
