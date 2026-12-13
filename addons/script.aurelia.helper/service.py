# SPDX-License-Identifier: GPL-3.0-only
"""Background service: applies track choices when playback starts, and keeps
Kodi's select action in step with the skin setting."""
import threading

import xbmc

from resources.lib import selectaction, tracks


class Player(xbmc.Player):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor

    def onAVStarted(self):
        if self.isPlayingVideo():
            # Off the callback thread: applying waits a few seconds.
            threading.Thread(target=tracks.apply_choice, args=(self.monitor, self), daemon=True).start()


def run():
    monitor = xbmc.Monitor()
    player = Player(monitor)  # keeps receiving callbacks while referenced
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
