# SPDX-License-Identifier: GPL-3.0-only
"""Small shared helpers: logging, strings, JSON-RPC and Home window properties."""
import json

import xbmc
import xbmcaddon
import xbmcgui

ADDON = xbmcaddon.Addon()
ADDON_ID = ADDON.getAddonInfo("id")
HOME = xbmcgui.Window(10000)


def log(message, level=xbmc.LOGDEBUG):
    xbmc.log("[%s] %s" % (ADDON_ID, message), level)


def tr(string_id):
    return ADDON.getLocalizedString(string_id)


def info(label):
    return xbmc.getInfoLabel(label)


def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def rpc(method, params=None):
    request = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        request["params"] = params
    response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    if "error" in response:
        log("%s failed: %s" % (method, response["error"]), xbmc.LOGWARNING)
        return None
    return response.get("result")


def get_json(name):
    value = HOME.getProperty(name)
    if not value:
        return None
    try:
        return json.loads(value)
    except ValueError:
        return None


def set_json(name, value):
    HOME.setProperty(name, json.dumps(value))


def set_prop(name, value):
    HOME.setProperty(name, value)


def clear_prop(name):
    HOME.clearProperty(name)
