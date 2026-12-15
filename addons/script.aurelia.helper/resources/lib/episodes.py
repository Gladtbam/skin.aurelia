# SPDX-License-Identifier: GPL-3.0-only
"""An episode's page: the row of its season's episodes starts on it.

    RunScript(script.aurelia.helper,episoderow,<episodeid>)    page opened

The row (52) fills a moment after the page opens, on its first episode. This
moves it to the page's own episode with Control.Move, which leaves the focus
where it is, and then sets aurelia.info.row to that episode. From then on the
page shows the episode focused in the row, and becomes that episode's page when
focus leaves the row upwards (see info_row_preview in xml/Includes_Info.xml,
and jump.py).

The skin draws that episode from the row's own labels. Its tracks are not
among them, so while the page is open this goes on reading the tracks of the
episode focused there, as its page would show them, into aurelia.row.tracks.*
(the page's own are in aurelia.tracks.*, see tracks.py). aurelia.row.tracks.id
names the episode they are for.
"""
import xbmc

from . import tracks
from .common import clear_prop, info, set_prop, to_int

ROW = 52
SHOWN = "aurelia.info.row"    # the page's episode, once the row is on it
PREVIEW = "aurelia.row.tracks"
TIMEOUT = 5.0
POLL = 0.1


def page_is(episodeid):
    return (xbmc.getCondVisibility("Window.IsActive(movieinformation)")
            and to_int(info("ListItem.DBID"), -1) == episodeid
            and info("ListItem.DBType") == "episode")


def index_of(episodeid):
    """Where the episode is in the row, once the row is filled with its season."""
    if xbmc.getCondVisibility("Container(%d).IsUpdating" % ROW):
        return None
    for index in range(to_int(info("Container(%d).NumItems" % ROW))):
        if to_int(info("Container(%d).ListItemAbsolute(%d).DBID" % (ROW, index)), -1) == episodeid:
            return index
    return None


def wait(monitor, check):
    waited = 0.0
    while waited < TIMEOUT and not monitor.abortRequested():
        result = check()
        if result is not None:
            return result
        monitor.waitForAbort(0.05)
        waited += 0.05
    return None


def load(episodeid):
    episodeid = to_int(episodeid, -1)
    monitor = xbmc.Monitor()
    index = wait(monitor, lambda: index_of(episodeid) if page_is(episodeid) else False)
    if index is None or index is False:
        return
    current = to_int(info("Container(%d).CurrentItem" % ROW)) - 1
    if index != current:
        xbmc.executebuiltin("Control.Move(%d,%d)" % (ROW, index - current))
        if not wait(monitor, lambda: True if to_int(info("Container(%d).ListItem.DBID" % ROW), -1)
                    == episodeid else None):
            return
    if page_is(episodeid):
        set_prop(SHOWN, str(episodeid))
        follow(monitor, episodeid)


def follow(monitor, episodeid):
    """Until the page closes: the tracks of the episode focused in the row, once it rests there."""
    known = {}
    shown = last = None
    try:
        while page_is(episodeid) and not monitor.abortRequested():
            focused = to_int(info("Container(%d).ListItem.DBID" % ROW), -1)
            if focused == last and focused not in (shown, episodeid, -1):
                item = {"dbtype": "episode", "dbid": focused, "title": ""}
                if focused not in known:
                    known[focused] = tracks.item_streams(item) or {kind: [] for kind in tracks.KINDS}
                clear_prop(PREVIEW + ".id")
                tracks.publish({"item": item, "streams": known[focused]}, None, PREVIEW)
                set_prop(PREVIEW + ".id", str(focused))
                shown = focused
            last = focused
            if monitor.waitForAbort(POLL):
                break
    finally:
        clear_prop(PREVIEW + ".id")
