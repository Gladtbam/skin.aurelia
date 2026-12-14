# SPDX-License-Identifier: GPL-3.0-only
"""Background service: applies track choices when playback starts, goes on to
a show's next episode when one ends, keeps Kodi's select action in step with
the skin setting, and opens a show's details page when one is selected in the
video library."""
import threading

import xbmc

from resources.lib import selectaction, shows, tracks, upnext


class Player(xbmc.Player):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor

    def onAVStarted(self):
        if self.isPlayingVideo():
            # Off the callback thread: applying waits a few seconds.
            threading.Thread(target=tracks.apply_choice, args=(self.monitor, self), daemon=True).start()
            threading.Thread(target=upnext.watch, args=(self.monitor, self), daemon=True).start()

    def onPlayBackEnded(self):
        threading.Thread(target=upnext.ended, args=(self.monitor,), daemon=True).start()

    def onPlayBackStopped(self):
        threading.Thread(target=upnext.stopped, args=(self.monitor,), daemon=True).start()


def run():
    monitor = xbmc.Monitor()
    player = Player(monitor)  # keeps receiving callbacks while referenced
    threading.Thread(target=shows.run, args=(monitor,), daemon=True).start()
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
