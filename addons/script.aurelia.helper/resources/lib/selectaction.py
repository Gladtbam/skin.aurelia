# SPDX-License-Identifier: GPL-3.0-only
"""Make selecting a movie or episode open its details page while Aurelia is the skin.

Kodi decides what a click does, in library views and in the skin's home rows
alike, from its own "Default select action" setting; a skin cannot change a
setting. So while Aurelia is the skin and its click_plays setting is off, this
sets that setting to "Show information" and remembers the value it replaced.
When another skin takes over, or click_plays is turned on, it puts that value
back, unless someone has changed the setting since.
"""
import json
import os

import xbmc
import xbmcvfs

from .common import ADDON_ID, log, rpc

SETTING = "myvideos.selectaction"
SHOW_INFO = 3  # Kodi's ACTION_INFO
SKIN = "skin.aurelia"
STATE_DIR = xbmcvfs.translatePath("special://profile/addon_data/%s" % ADDON_ID)
STATE_FILE = os.path.join(STATE_DIR, "state.json")


def wanted():
    return xbmc.getSkinDir() == SKIN and not xbmc.getCondVisibility("Skin.HasSetting(click_plays)")


def _load():
    try:
        with open(STATE_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def _save(state):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as handle:
        json.dump(state, handle)


def _get():
    result = rpc("Settings.GetSettingValue", {"setting": SETTING})
    return None if result is None else result.get("value")


def _set(value):
    rpc("Settings.SetSettingValue", {"setting": SETTING, "value": value})
    log("%s set to %s" % (SETTING, value), xbmc.LOGINFO)


def sync(show_info):
    current = _get()
    if current is None:
        return
    state = _load()
    if show_info:
        if current != SHOW_INFO:
            state["saved"] = current
            _save(state)
            _set(SHOW_INFO)
    elif "saved" in state:
        saved = state.pop("saved")
        _save(state)
        if current == SHOW_INFO:
            _set(saved)
