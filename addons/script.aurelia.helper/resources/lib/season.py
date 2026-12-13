# SPDX-License-Identifier: GPL-3.0-only
"""The season page: the season's episodes side by side, the details above
following the focused one, and the show's seasons as tabs above that.

    RunScript(script.aurelia.helper,season,<tvshowid>,<season>)    page opened
    RunScript(script.aurelia.helper,play,<episodeid>)               play, resuming
    RunScript(script.aurelia.helper,play,<episodeid>,start)         play from the start
    RunScript(script.aurelia.helper,playshow,<tvshowid>)            a show's next episode

The page lists come from the library and fill a moment after the page opens,
on their first items. load() then moves the tabs to the page's season and the
episodes to the one asked for (aurelia.season.focus, set by jump.py), or else
to the one after the last watched, as Jellyfin web's next up does. The skin
keeps the lists out of sight until aurelia.season.ready is set. While the page
is open, a season picked on the tabs gets the same: its next episode.
"""
import time

import xbmc

from .common import clear_prop, info, rpc, set_prop, to_int
from .widgets import library, next_episode

TABS = 57
EPISODES = 58
READY = "aurelia.season.ready"
FOCUS = "aurelia.season.focus"
TOKEN = "aurelia.season.page"    # which load() follows the open page
TIMEOUT = 5.0


def filled(monitor, list_id, check=None):
    """Wait until the list is filled (and passes check). Its number of items, or 0."""
    waited = 0.0
    while waited < TIMEOUT and not monitor.abortRequested():
        if not xbmc.getCondVisibility("Window.IsActive(movieinformation)"):
            return 0
        count = to_int(info("Container(%d).NumItems" % list_id))
        if count and not xbmc.getCondVisibility("Container(%d).IsUpdating" % list_id) \
                and (check is None or check()):
            return count
        monitor.waitForAbort(0.05)
        waited += 0.05
    return 0


def label(list_id, index, name):
    return info("Container(%d).ListItemAbsolute(%d).%s" % (list_id, index, name))


def holds(list_id, tvshowid, season=None):
    """Whether the list is filled with this show's seasons (or episodes of this season).
    The page keeps a list's items from the page before until it has filled it again."""
    if xbmc.getCondVisibility("Container(%d).IsUpdating" % list_id):
        return False
    if label(list_id, 0, "TvShowDBID") != tvshowid:
        return False
    return season is None or label(list_id, 0, "Season") == season


def episode_index(count, wanted):
    """The episode asked for, or the one after the last watched (the first if none was)."""
    if wanted >= 0:
        for index in range(count):
            if to_int(label(EPISODES, index, "DBID"), -1) == wanted:
                return index
    following = 0
    for index in range(count):
        if to_int(label(EPISODES, index, "PlayCount")) > 0:
            following = index + 1
    return following if following < count else 0


def load(tvshowid, season):
    monitor = xbmc.Monitor()
    token = "%s:%s:%f" % (tvshowid, season, time.time())
    set_prop(TOKEN, token)
    wanted = to_int(info("Window(Home).Property(%s)" % FOCUS), -1)
    clear_prop(FOCUS)
    try:
        tabs = filled(monitor, TABS, lambda: holds(TABS, tvshowid))
        for index in range(tabs):
            if label(TABS, index, "Season") == season:
                xbmc.executebuiltin("SetFocus(%d,%d,absolute)" % (TABS, index))
                break
        # The episode list follows the focused tab: wait for the season's own episodes.
        count = filled(monitor, EPISODES, lambda: holds(EPISODES, tvshowid, season))
        if count:
            xbmc.executebuiltin("SetFocus(%d,%d,absolute)" % (EPISODES, episode_index(count, wanted)))
    finally:
        set_prop(READY, "1")
    follow(monitor, token, tvshowid, season)


def follow(monitor, token, tvshowid, shown):
    """While the page is open: when the tabs show another season, move its episodes
    to the next one to watch. Control.Move leaves the focus where it is."""
    while not monitor.waitForAbort(0.1):
        if info("Window(Home).Property(%s)" % TOKEN) != token \
                or not xbmc.getCondVisibility("Window.IsActive(movieinformation)"):
            return
        tab = info("Container(%d).ListItem.Season" % TABS)
        if not tab or tab == shown:
            continue
        if not holds(EPISODES, tvshowid, tab):
            continue    # not filled with that season yet
        target = episode_index(to_int(info("Container(%d).NumItems" % EPISODES)), -1)
        current = to_int(info("Container(%d).CurrentItem" % EPISODES)) - 1
        if target != current:
            xbmc.executebuiltin("Control.Move(%d,%d)" % (EPISODES, target - current))
        shown = tab


def play(episodeid, from_start=False):
    """Close the page and play the episode, from its resume point unless from_start."""
    episodeid = to_int(episodeid, -1)
    if episodeid < 0:
        return
    monitor = xbmc.Monitor()
    xbmc.executebuiltin("Dialog.Close(all,true)")
    waited = 0.0
    while xbmc.getCondVisibility("Window.IsVisible(movieinformation)") and waited < TIMEOUT:
        if monitor.waitForAbort(0.05):
            return
        waited += 0.05
    rpc("Player.Open", {"item": {"episodeid": episodeid}, "options": {"resume": not from_start}})


def play_show(tvshowid):
    """Play the show's next episode, as Jellyfin web's series page does; once all are
    watched, the first one again."""
    tvshowid = to_int(tvshowid, -1)
    episode = next_episode(tvshowid, series_page=True)
    if episode is None:
        episodes = library("VideoLibrary.GetEpisodes", "episodes", {
            "tvshowid": tvshowid, "properties": ["season", "episode"]})
        regular = sorted((item for item in episodes if item["season"] > 0),
                         key=lambda item: (item["season"], item["episode"]))
        episode = regular[0]["episodeid"] if regular else None
    if episode is not None:
        play(episode)
