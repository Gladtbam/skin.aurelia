# SPDX-License-Identifier: GPL-3.0-only
"""Move between details pages, as on the Jellyfin web: show, season, episode.

    RunScript(script.aurelia.helper,jump,tvshow,<tvshowid>)
    RunScript(script.aurelia.helper,jump,season,<seasonid>)
    RunScript(script.aurelia.helper,jump,seasonof,<episodeid>)    the episode's season, on that episode
    RunScript(script.aurelia.helper,jump,episode,<episodeid>)
    RunScript(script.aurelia.helper,jump,movie,<movieid>)
    RunScript(script.aurelia.helper,back)                         the page before

The details dialog closes on the Info action, and Kodi only fills a details page
properly when it opens one for an item of a library listing. So a jump closes
the page and, once Kodi is done with it, opens the skin's invisible dialog 1110
on a listing that holds the item, focuses the item there and sends Info to it.
See xml/Custom_1110_InfoJump.xml; dialog 1111 covers the screen meanwhile.

Waiting for the old page to be gone matters: Kodi keeps the item a page was
opened for until the page closes, and that item must not outlive the list it
came from. Dialog 1110 changes its list on the next jump, so the page it opened
has to be closed by then.

Each jump keeps the page it left in aurelia.jump.back, and Back on a page goes
there (see InfoBack in xml/Includes_Info.xml). Closing a page any other way
clears it. A season page is kept with the season its tabs show and the focused
episode, so Back finds both again (see season.py).

From an episode's page, another episode of its season (its row, see
episodes.py) takes the page's place without a page more for Back: the
episodes of a season are one level, as on the season page. A season page
before it then goes back to the new episode.
"""
import json
import time
from urllib.parse import quote

import xbmc

from . import season as season_page
from .common import clear_prop, info, log, rpc, set_prop, to_int

ROUTER = 1110
LIST = 100
PATH = "aurelia.jump.path"
VEIL = "aurelia.jump.veil"
BACK = "aurelia.jump.back"
PAGE = "aurelia.info.page"     # the open page, set by DialogVideoInfo.xml: see page_item
SWITCH = "aurelia.info.switch"   # set by the skin: the row's episode stays on screen meanwhile
BUTTONS = 5000
DEPTH = 30
TIMEOUT = 5.0
# The router's listing can wait on the library for a while: once playback stops, an add-on
# (Jellyfin for Kodi) writes the played state to it, and Kodi's listings wait until it is done.
FILLING = 30.0


def details(method, key, item_id, properties):
    return (rpc(method, {key: item_id, "properties": properties}) or {}).get(key.replace("id", "details"))


def by_title(kind, title):
    xsp = {"type": kind, "rules": {"and": [{"field": "title", "operator": "is", "value": [title]}]}}
    return "videodb://%s/titles/?xsp=%s" % (kind, quote(json.dumps(xsp)))


def listing(dbtype, dbid):
    """A library listing that holds the item, and the labels that pick it out there."""
    match = {"DBType": dbtype, "DBID": str(dbid)}
    if dbtype == "tvshow":
        show = details("VideoLibrary.GetTVShowDetails", "tvshowid", dbid, ["title"])
        return (by_title("tvshows", show["title"]), match) if show else (None, None)
    if dbtype == "season":
        season = details("VideoLibrary.GetSeasonDetails", "seasonid", dbid, ["tvshowid"])
        return ("videodb://tvshows/titles/%d/" % season["tvshowid"], match) if season else (None, None)
    if dbtype == "episode":
        episode = details("VideoLibrary.GetEpisodeDetails", "episodeid", dbid, ["tvshowid", "season", "episode"])
        if not episode:
            return None, None
        path = "videodb://tvshows/titles/%d/%d/" % (episode["tvshowid"], episode["season"])
        if episode.get("episode", 0) > 0:
            # The season's episodes with its number only: a long season takes a while to list.
            xsp = {"type": "episodes",
                   "rules": {"and": [{"field": "episode", "operator": "is", "value": [str(episode["episode"])]}]}}
            path += "?xsp=" + quote(json.dumps(xsp))
        return path, match
    if dbtype == "movie":
        movie = details("VideoLibrary.GetMovieDetails", "movieid", dbid, ["setid", "title"])
        if not movie:
            return None, None
        if movie.get("setid"):
            return "videodb://movies/sets/%d/" % movie["setid"], match
        return by_title("movies", movie["title"]), match
    return None, None


def wait_for(monitor, condition):
    waited = 0.0
    while waited < TIMEOUT and not monitor.abortRequested():
        if xbmc.getCondVisibility(condition):
            return True
        monitor.waitForAbort(0.05)
        waited += 0.05
    return False


def find(monitor, match):
    """Index of the router list's item with these labels, once the list is filled. While Kodi
    is still filling it, that can take up to FILLING seconds; the router closed (Back) stops it."""
    start = time.monotonic()
    while not monitor.abortRequested():
        active = xbmc.getCondVisibility("Window.IsActive(%d)" % ROUTER)
        filling = active and xbmc.getCondVisibility("Container(%d).IsUpdating" % LIST)
        if active and not filling:
            for index in range(to_int(info("Container(%d).NumItems" % LIST))):
                prefix = "Container(%d).ListItemAbsolute(%d)." % (LIST, index)
                if all(info(prefix + key) == value for key, value in match.items()):
                    return index
        if time.monotonic() - start > (FILLING if filling else TIMEOUT):
            break
        monitor.waitForAbort(0.05)
    return None


def show(monitor, dbtype, dbid):
    """Open the item's details page, once no page is open. False if it could not."""
    path, match = listing(dbtype, dbid)
    if path is None:
        log("jump: no %s %s in the library" % (dbtype, dbid), xbmc.LOGWARNING)
        return False
    # IsVisible, not IsActive: a page still fading out counts as visible, not as active.
    if not wait_for(monitor, "!Window.IsVisible(movieinformation) + !Window.IsVisible(%d)" % ROUTER):
        log("jump: the details page did not close", xbmc.LOGWARNING)
        return False
    set_prop(PATH, path)
    xbmc.executebuiltin("ActivateWindow(%d)" % ROUTER)
    index = find(monitor, match)
    if index is None:
        log("jump: %s %s not found in %s" % (dbtype, dbid, path), xbmc.LOGWARNING)
    else:
        xbmc.executebuiltin("SetFocus(%d,%d,absolute)" % (LIST, index))
        xbmc.executebuiltin("Action(Info,%d)" % ROUTER)
    # Queued after Info, so it runs once the new page is open (its loop handles the queue).
    xbmc.executebuiltin("Dialog.Close(%d,true)" % ROUTER)
    return index is not None


def go(dbtype, dbid):
    """Swap the open page for the item's page, under the veil. False if it could not."""
    monitor = xbmc.Monitor()
    set_prop(VEIL, "1")    # before closing the page: its unload keeps the history while this is set
    xbmc.executebuiltin("Dialog.Close(movieinformation)")
    opened = show(monitor, dbtype, dbid)
    if not (opened and dbtype == "season"):
        clear_prop(season_page.FOCUS)    # no season page will take it
    if not opened and dbtype == "season":
        # A show with one season can be listed flattened, with its episodes in place of the season.
        season = details("VideoLibrary.GetSeasonDetails", "seasonid", dbid, ["tvshowid"])
        opened = bool(season) and show(monitor, "tvshow", season["tvshowid"])
    xbmc.executebuiltin("ClearProperty(%s,Home)" % VEIL)    # queued: once the new page is open
    return opened


def page_item(page):
    """The item of a page entry, "<dbtype>:<dbid>:<tvshowid>:<season>[:<episodeid>]". A season
    page can carry its show's id as its own (Kodi swaps it in when it opens one), so a season
    goes by number."""
    dbtype, dbid, tvshowid, season = (page.split(":") + ["", "", "", ""])[:4]
    if dbtype != "season":
        return dbtype, to_int(dbid, -1)
    seasons = (rpc("VideoLibrary.GetSeasons", {"tvshowid": to_int(tvshowid, -1),
                                               "properties": ["season"]}) or {}).get("seasons") or []
    for item in seasons:
        if str(item["season"]) == season:
            return "season", item["seasonid"]
    return "season", -1


def this_page():
    """The open page's entry; for a season page, the season and episode it shows now."""
    page = info("Window(Home).Property(%s)" % PAGE)
    parts = page.split(":")
    if parts[0] == "season" and len(parts) >= 4:
        shown = info("Container(%d).ListItem.Season" % season_page.EPISODES)
        episode = info("Container(%d).ListItem.DBID" % season_page.EPISODES)
        if shown and episode:
            page = ":".join(parts[:3] + [shown, episode])
    return page


def history():
    return [entry for entry in info("Window(Home).Property(%s)" % BACK).split("|") if entry]


def jump(dbtype, dbid):
    dbid = to_int(dbid, -1)
    page = this_page()
    if dbtype == "episode" and page.startswith("episode:"):
        if dbid == page_item(page)[1]:
            clear_prop(SWITCH)
            xbmc.executebuiltin("SetFocus(%d)" % BUTTONS)
        elif dbid < 0 or not go(dbtype, dbid):
            clear_prop(SWITCH)
        else:
            xbmc.executebuiltin("ClearProperty(%s,Home)" % SWITCH)    # queued, as in go
            refocus_season(page, dbid)
        return
    if dbtype == "seasonof":
        episode = details("VideoLibrary.GetEpisodeDetails", "episodeid", dbid, ["seasonid"])
        set_prop(season_page.FOCUS, str(dbid))
        dbtype, dbid = "season", (episode or {}).get("seasonid", -1)
    if dbid < 0:
        clear_prop(season_page.FOCUS)
        return
    stack = history()
    if go(dbtype, dbid) and page:
        set_prop(BACK, "|".join((stack + [page])[-DEPTH:]))


def refocus_season(page, episodeid):
    """If the page before is this episode's season page, Back there finds the episode now shown."""
    stack = history()
    if not stack:
        return
    before = (stack[-1].split(":") + [""] * 5)[:5]
    shown = (page.split(":") + [""] * 4)[:4]
    if before[0] == "season" and before[2:4] == shown[2:4]:
        stack[-1] = ":".join(before[:4] + [str(episodeid)])
        set_prop(BACK, "|".join(stack))


def back():
    stack = history()
    if not stack:
        clear_prop(VEIL)
        return
    page = stack.pop()
    dbtype, dbid = page_item(page)
    set_prop(BACK, "|".join(stack))
    episode = (page.split(":") + [""] * 5)[4]
    if dbtype == "season" and episode:
        set_prop(season_page.FOCUS, episode)
    if dbid < 0 or not go(dbtype, dbid):
        clear_prop(BACK)
        clear_prop(VEIL)
