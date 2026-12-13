# SPDX-License-Identifier: GPL-3.0-only
"""Selecting a show in the video library opens its details page, as on Jellyfin web.

Kodi opens a show's seasons when one is selected (with one season, its
episodes), and no setting or skin can change that. So while the Videos window
lists shows, the service watches it: when the listing turns into one show's
seasons or episodes, this goes back up to the shows, where Kodi focuses the
show again, and opens its details page. aurelia.nav.shows tells the skin a list
of shows is open, so it can hide the seasons as soon as they show
(xml/MyVideoNav.xml); the veil of jump.py covers the rest.
"""
import re

import xbmc

from .common import clear_prop, info, log, set_prop, to_int
from .jump import VEIL

SHOWS = "aurelia.nav.shows"
TIMEOUT = 5.0


def show_of(path):
    """The show whose seasons or episodes a library path lists, or None."""
    if not path.startswith("videodb://tvshows/"):
        return None
    base, _, query = path.partition("?")
    found = re.search(r"(?:^|&)tvshowid=(\d+)", query)
    if found:
        return int(found.group(1))
    numbers = [part for part in base.rstrip("/").split("/") if part.isdigit()]
    return int(numbers[-1]) if numbers else None


class Watcher:
    def __init__(self, monitor):
        self.monitor = monitor
        self.shows = None    # the list of shows last seen

    def forget(self):
        if self.shows is not None:
            self.shows = None
            clear_prop(SHOWS)

    def tick(self):
        """Look at the Videos window once. Returns how long to wait before the next look."""
        if not xbmc.getCondVisibility("Window.IsActive(videos)"):
            self.forget()
            return 0.5
        path = info("Container.FolderPath")
        content = info("Container.Content")
        # Add-on listings (JellyCon's, say) hold no library shows to open.
        if content == "tvshows" and not path.startswith("plugin://"):
            if self.shows is None:
                set_prop(SHOWS, "1")
            self.shows = path
            return 0.1
        tvshowid = show_of(path) if content in ("seasons", "episodes") else None
        if self.shows is not None and path != self.shows and tvshowid is not None:
            self.open(tvshowid)
        self.forget()
        return 0.25

    def wait_for(self, condition):
        waited = 0.0
        while waited < TIMEOUT:
            if condition():
                return True
            if self.monitor.waitForAbort(0.05):
                return False
            waited += 0.05
        return False

    def open(self, tvshowid):
        set_prop(VEIL, "1")
        shows = self.shows
        xbmc.executebuiltin("Action(ParentDir)")
        if not self.wait_for(lambda: info("Container.FolderPath") == shows
                             and not xbmc.getCondVisibility("Container.IsUpdating")):
            log("shows: the list of shows did not come back", xbmc.LOGWARNING)
            clear_prop(VEIL)
            return
        if to_int(info("ListItem.DBID"), -1) != tvshowid or info("ListItem.DBType") != "tvshow":
            view = to_int(info("System.CurrentControlId"), -1)
            for index in range(to_int(info("Container.NumItems")) + 1):
                prefix = "Container.ListItemAbsolute(%d)." % index
                if info(prefix + "DBType") == "tvshow" and to_int(info(prefix + "DBID"), -1) == tvshowid:
                    xbmc.executebuiltin("SetFocus(%d,%d,absolute)" % (view, index))
                    break
            if not self.wait_for(lambda: to_int(info("ListItem.DBID"), -1) == tvshowid):
                log("shows: show %d is not in the list" % tvshowid, xbmc.LOGWARNING)
                clear_prop(VEIL)
                return
        xbmc.executebuiltin("Action(Info)")
        # Queued after Info, so it runs once the details page is open.
        xbmc.executebuiltin("ClearProperty(%s,Home)" % VEIL)


def run(monitor):
    watcher = Watcher(monitor)
    try:
        while not monitor.waitForAbort(watcher.tick()):
            pass
    finally:
        clear_prop(SHOWS)
