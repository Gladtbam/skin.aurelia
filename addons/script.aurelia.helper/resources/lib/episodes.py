# SPDX-License-Identifier: GPL-3.0-only
"""An episode's page: the row of its season's episodes starts on it.

    RunScript(script.aurelia.helper,episoderow,<episodeid>)    page opened

The row (52) fills a moment after the page opens, on its first episode. This
moves it to the page's own episode with Control.Move, which leaves the focus
where it is, and then sets aurelia.info.row to that episode. From then on the
details follow the episode focused in the row, and the page becomes that
episode's page when focus leaves the row upwards (see info_row_preview in
xml/Includes_Info.xml, and jump.py).
"""
import xbmc

from .common import info, set_prop, to_int

ROW = 52
SHOWN = "aurelia.info.row"    # the page's episode, once the row is on it
TIMEOUT = 5.0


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
