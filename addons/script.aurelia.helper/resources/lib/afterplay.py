# SPDX-License-Identifier: GPL-3.0-only
"""Back to the details page playback started from, as on Jellyfin web.

Kodi closes a details page before it plays from it, and once playback is over it
shows the window that was under the page: Home, or a library list. So the service
keeps an eye on the open page. When the page closes and the video player comes up
(after the resume menu, say, or the busy dialog of an add-on resolving the item),
that page is kept. Once playback is over, stopped or ended with nothing to follow
(see goes_on), the page opens again under the veil of jump.py, with the pages
before it for Back. A season page comes back on the season it showed, on the last
episode played when that is in it.

A page closed without playing is forgotten. So is the page once the video plays on
behind another window (Back in the player), or when playback ends or stops there.

Kodi can take seconds to stop: when an add-on (Jellyfin for Kodi) writes to the
library just then, Kodi waits for it, with the window under shown or on its way
and the video still going, and says playback stopped only then. So the time since
the video was full screen does not tell where it stopped; seeing it play on behind
another window does (AWAY), as long as Kodi does not hang meanwhile (STALL). And
the service asks about the player through
JSON-RPC (players): a Player condition would hold Kodi's frame loop while the
player keeps it waiting, xbmc.Player would hold Python for every add-on, the one
writing included.
"""
import time

import xbmc

from . import jump, season as season_page, upnext
from .common import HOME, clear_prop, info, log, rpc, set_prop, to_int

PAGE_OPEN = "Window.IsVisible(movieinformation)"
FULLSCREEN = "Window.IsActive(fullscreenvideo)"
# What can come between a page closing and the video player: the resume menu, a dialog
# of an add-on, the busy dialog while an add-on resolves the item or the file opens.
STARTING = ("System.HasActiveModalDialog | Window.IsVisible(busydialog)"
            " | Window.IsVisible(busydialognocancel)")
# Kodi is back from the player, and no dialog (an add-on's, after playback) is up.
SETTLED = "!Window.IsActive(fullscreenvideo) + !Player.HasMedia + !System.HasActiveModalDialog"
GRACE = 2.0     # seconds a closed page waits for the player
AWAY = 1.0      # seconds the video plays behind another window before the page is forgotten
STALL = 1.0     # seconds between two looks at it that mean Kodi hung meanwhile


def players():
    """The types of Kodi's active players (see the module's docstring)."""
    return {player.get("type") for player in rpc("Player.GetActivePlayers") or []}


class Pages:
    def __init__(self, monitor):
        self.monitor = monitor
        self.seen = None        # (page, the pages before it) while a page is open
        self.closed = None      # the same once that page has closed, waiting for the player
        self.closed_at = 0.0
        self.origin = None      # the page playback started from
        self.away_since = None  # since when the video plays behind another window
        self.away_seen = 0.0    # when it was last seen there
        self.where = {}         # playlist, position and repeat of the video playing
        self.episode = None     # the last episode played (upnext.current_episode)

    def run(self):
        while not self.monitor.waitForAbort(0.25):
            if xbmc.getSkinDir() == upnext.SKIN:
                self.tick()

    def tick(self):
        now = time.time()
        fullscreen = xbmc.getCondVisibility(FULLSCREEN)
        if xbmc.getCondVisibility(PAGE_OPEN) and not fullscreen:
            page = jump.this_page()
            if page:
                self.seen = (page, info("Window(Home).Property(%s)" % jump.BACK))
            self.closed = None
            return
        # Swapped for another page under the veil (jump.py, shows.py): not closed for playback.
        if self.seen is not None and not HOME.getProperty(jump.VEIL):
            self.closed, self.closed_at = self.seen, now
        self.seen = None
        if fullscreen:
            self.away_since = None
            if self.closed is not None:
                self.origin, self.closed = self.closed, None
                log("pages: playback started from %s" % self.origin[0])
            return
        if self.closed is not None and now - self.closed_at > GRACE and not xbmc.getCondVisibility(STARTING):
            self.closed = None
        # Not at once: a video that starts is up a moment before the player shows it.
        if self.origin is not None and "video" in players():
            now = time.time()    # the looks before can take a while when Kodi hangs
            if self.away_since is None or now - self.away_seen > STALL:
                self.away_since = now
            self.away_seen = now
            if now - self.away_since > AWAY:
                log("pages: the video plays on behind another window, %s forgotten" % self.origin[0])
                self.origin = self.away_since = None
        else:
            self.away_since = None

    def playing(self):
        """Player.onAVStarted: where the video plays from, and the episode it is."""
        playerid = upnext.video_player()
        if playerid is None:
            return
        self.where = rpc("Player.GetProperties", {"playerid": playerid,
                                                  "properties": ["playlistid", "position", "repeat"]}) or {}
        episode = upnext.current_episode(playerid)
        if episode is not None:
            self.episode = episode

    def goes_on(self):
        """Player.onPlayBackEnded: whether something plays next, Kodi's playlist (or repeat)
        or the next episode upnext.ended opens."""
        if HOME.getProperty(upnext.PENDING) and upnext.enabled():
            return True
        if self.where.get("repeat", "off") != "off":
            return True
        position = self.where.get("position", -1)
        if self.where.get("playlistid") == upnext.VIDEO_PLAYLIST and position >= 0:
            items = (rpc("Playlist.GetItems", {"playlistid": upnext.VIDEO_PLAYLIST}) or {}).get("items") or []
            return position + 1 < len(items)
        return False

    def focus(self, page):
        """The episode a season page comes back on: the last one played when it is in that
        season, or else none (season.py then picks the next one to watch)."""
        parts = (page.split(":") + [""] * 5)[:5]
        episode = self.episode
        if (episode is not None and str(episode.get("tvshowid")) == parts[2]
                and str(episode.get("season")) == parts[3]):
            return str(episode["id"])
        return None

    def over(self):
        """Playback is over: open the page it started from again."""
        origin, self.origin = self.origin, None
        if origin is None or xbmc.getSkinDir() != upnext.SKIN:
            return
        page, before = origin
        dbtype, dbid = jump.page_item(page)
        if dbid < 0:
            return
        set_prop(jump.VEIL, "1")
        if not jump.wait_for(self.monitor, SETTLED) or xbmc.getCondVisibility(PAGE_OPEN):
            clear_prop(jump.VEIL)
            return
        focus = self.focus(page) if dbtype == "season" else None
        if focus:
            set_prop(season_page.FOCUS, focus)
        log("pages: back to %s" % page, xbmc.LOGINFO)
        if jump.show(self.monitor, dbtype, dbid):
            if before:
                set_prop(jump.BACK, before)
        else:
            clear_prop(season_page.FOCUS)
        # Queued after the page's Info, so it runs once the page is open.
        xbmc.executebuiltin("ClearProperty(%s,Home)" % jump.VEIL)
