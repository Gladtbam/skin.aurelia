# SPDX-License-Identifier: GPL-3.0-only
"""Background service: applies track choices when playback starts, goes on to
a show's next episode when one ends, goes back to the details page playback
started from, keeps Kodi's select action in step with the skin setting, and
opens a show's details page when one is selected in the video library."""
import threading

import xbmc

from resources.lib import afterplay, selectaction, shows, tracks, upnext


def start(target, *args):
    threading.Thread(target=target, args=args, daemon=True).start()


class Player(xbmc.Player):
    def __init__(self, monitor, pages):
        super().__init__()
        self.monitor = monitor
        self.pages = pages

    def onAVStarted(self):
        if self.isPlayingVideo():
            # Off the callback thread: applying waits a few seconds.
            start(tracks.apply_choice, self.monitor, self)
            start(upnext.watch, self.monitor, self)
            start(self.pages.playing)

    def onPlayBackEnded(self):
        start(self.ended, upnext.take_open_end())

    def onPlayBackStopped(self):
        upnext.take_open_end()
        start(upnext.stopped, self.monitor)
        start(self.pages.over)

    def ended(self, open_end):
        upnext.reached_end(open_end)
        goes_on = self.pages.goes_on()    # before upnext.ended takes the next episode it opens
        upnext.ended(self.monitor)
        if not goes_on:
            self.pages.over()


def run():
    monitor = xbmc.Monitor()
    pages = afterplay.Pages(monitor)
    player = Player(monitor, pages)  # keeps receiving callbacks while referenced
    start(shows.run, monitor)
    start(pages.run)
    last = None
    while not monitor.abortRequested():
        wanted = selectaction.wanted()
        if wanted != last:
            selectaction.sync(wanted)
            last = wanted
        if monitor.waitForAbort(1):
            break
    del player


if __name__ == "__main__":
    run()
