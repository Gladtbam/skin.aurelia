# SPDX-License-Identifier: GPL-3.0-only
"""Tracks read from the video file and its folder, for what Kodi's library leaves out.

The library keeps a track's language only, so a file's "简体" and "繁體" subtitles
both read "chi", and it lists the subtitle files beside a video as they were when
the video was scanned. This reads a Matroska file's own track list (names,
language tags) and looks for subtitle files as Kodi's player does, so the details
page offers the tracks playback will.
"""
import re

import xbmc
import xbmcvfs

from . import mkv
from .common import log

# Read directly: local files and file shares. Add-on (plugin://) and streamed
# (http://) items are left alone; reading those could start a stream on a server.
SCHEMES = ("smb", "nfs", "dav", "davs", "sftp", "afp", "special")
MATROSKA = (".mkv", ".mk3d", ".webm")
SUBTITLES = (".srt", ".ass", ".ssa", ".vtt", ".smi", ".sup", ".utf", ".utf8", ".utf-8")
SUB_FOLDERS = ("subs", "subtitles", "sub", "subtitle")
FLAGS = ("none", "default", "forced")


def readable(path):
    if not path:
        return False
    if "://" not in path:
        return True
    return path.split("://", 1)[0].lower() in SCHEMES


def stem_of(name):
    return name.rsplit(".", 1)[0] if "." in name else name


def kodi_external(stem, filename):
    """The language, name and forced flag Kodi's player gives a subtitle file
    (CUtil::GetExternalStreamDetailsFromFilename): what follows the video's name,
    split at spaces, dots and dashes and read from the end. Kodi reads only from
    the first ASCII letter or digit, so "Movie.繁體中文.srt" has neither."""
    rest = stem_of(filename)
    if rest.lower().startswith(stem.lower()):
        rest = rest[len(stem):]
    start = next((i for i, c in enumerate(rest) if c.isascii() and c.isalnum()), None)
    lang, flags, name = "", set(), []
    if start is not None:
        for token in reversed([t for t in re.split(r"[ .\-]", rest[start:]) if t]):
            low = token.lower()
            if low in FLAGS:
                flags.add(low)
                continue
            if not lang:
                code = xbmc.convertLanguage(token, xbmc.ISO_639_2)
                if code:
                    lang = code
                    continue
            name.insert(0, token)
    return lang, " ".join(name), "forced" in flags


def external(path):
    """Subtitle files whose names start with the video's, beside it or in a Subs folder."""
    sep = "/" if "/" in path else "\\"
    folder, _, name = path.rpartition(sep)
    folder += sep
    stem = stem_of(name)
    try:
        dirs, files = xbmcvfs.listdir(folder)
        places = [files]
        for sub in dirs:
            if sub.lower() in SUB_FOLDERS:
                places.append(xbmcvfs.listdir(folder + sub + sep)[1])
    except Exception as error:  # an unreachable share
        log("could not list %s: %s" % (folder, error), xbmc.LOGWARNING)
        return []
    found = []
    for files in places:
        for filename in sorted(files, key=str.lower):
            low = filename.lower()
            if filename == name or not low.startswith(stem.lower()) or not low.endswith(SUBTITLES):
                continue
            lang, kodi_name, forced = kodi_external(stem, filename)
            found.append({"lang": lang, "name": kodi_name, "raw": stem_of(filename)[len(stem):],
                          "ietf": "", "forced": forced, "external": True})
    return found


def embedded(path):
    """The tracks of a Matroska file, or None."""
    if not path.lower().endswith(MATROSKA):
        return None
    handle = xbmcvfs.File(path)
    try:
        return mkv.read_tracks(handle)
    except Exception as error:
        log("could not read the tracks of %s: %s" % (path, error), xbmc.LOGWARNING)
        return None
    finally:
        handle.close()


def read(path):
    """What the file and its folder tell, or None if the file is not read here:
    {"audio": [...] or None, "subtitle": [...] or None, "external": [...]}.
    audio and subtitle are None for files other than Matroska."""
    if not readable(path):
        return None
    result = {"audio": None, "subtitle": None, "external": external(path)}
    tracks = embedded(path)
    if tracks is not None:
        result["audio"] = [{"lang": t["language"], "name": t["name"], "ietf": t["ietf"]}
                           for t in tracks if t["kind"] == "audio"]
        result["subtitle"] = [{"lang": t["language"], "name": t["name"], "ietf": t["ietf"], "raw": "",
                               "forced": t["forced"], "external": False}
                              for t in tracks if t["kind"] == "subtitle"]
    return result
