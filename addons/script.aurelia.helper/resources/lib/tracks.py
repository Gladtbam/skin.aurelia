# SPDX-License-Identifier: GPL-3.0-only
"""Audio, subtitle and video track choices on the details page.

When the details page opens the skin runs load(). It reads the item's streams
from Kodi's library (for add-on items such as JellyCon's, from the
ListItem.Property(AudioCodec.N) labels Kodi fills in) and publishes, as Home
window properties, what the skin's buttons show:

    aurelia.tracks.audio / .subtitle / .video                 the current choice
    aurelia.tracks.audiocount / .subtitlecount / .videocount  how many tracks

select() lets the user pick a track and keeps the choice in aurelia.tracks.choice.
When that item starts playing, apply_choice() (run by the service) finds each
chosen track in the player's own stream list, by language, channels and codec
and in order, and switches to it. Nothing is changed for a track left at
"Default", so Kodi's and the Jellyfin add-ons' own preferences still apply.
"""
import time

import xbmc
import xbmcgui

from .common import clear_prop, get_json, info, log, rpc, set_json, set_prop, to_int, tr

KINDS = ("video", "audio", "subtitle")
PLAYABLE = ("movie", "episode", "musicvideo")
PROP_DATA = "aurelia.tracks.data"
PROP_CHOICE = "aurelia.tracks.choice"
EXPIRY = 600  # seconds a choice waits for its item to start playing
DETAILS = {
    "movie": ("VideoLibrary.GetMovieDetails", "movieid", "moviedetails"),
    "episode": ("VideoLibrary.GetEpisodeDetails", "episodeid", "episodedetails"),
    "musicvideo": ("VideoLibrary.GetMusicVideoDetails", "musicvideoid", "musicvideodetails"),
}

# ------------------------------------------------------------------ labels

LANGUAGES = {
    "jpn": 32100, "chi": 32101, "eng": 32102, "kor": 32103, "fre": 32104, "ger": 32105,
    "spa": 32106, "ita": 32107, "rus": 32108, "por": 32109, "tha": 32110, "vie": 32111,
    "ara": 32112, "hin": 32113, "yue": 32114, "dut": 32115, "swe": 32116, "pol": 32117,
    "tur": 32118, "ind": 32119, "may": 32120,
}
# ISO 639-2 has two codes for some languages; Kodi and files use either.
B_CODES = {
    "zho": "chi", "fra": "fre", "deu": "ger", "nld": "dut", "msa": "may", "ces": "cze",
    "ell": "gre", "fas": "per", "ron": "rum", "slk": "slo", "hye": "arm", "eus": "baq",
    "mya": "bur", "kat": "geo", "isl": "ice", "mkd": "mac", "mri": "mao", "sqi": "alb",
    "bod": "tib", "cym": "wel",
}
UNKNOWN = ("", "und", "unk", "unknown", "mis", "mul", "zxx")
CODECS = {
    "aac": "AAC", "ac3": "Dolby Digital", "eac3": "Dolby Digital+", "truehd": "TrueHD",
    "dts": "DTS", "dca": "DTS", "dtshd_ma": "DTS-HD MA", "dtshd_hra": "DTS-HD HRA",
    "flac": "FLAC", "alac": "ALAC", "mp3": "MP3", "mp2": "MP2", "opus": "Opus",
    "vorbis": "Vorbis", "wmapro": "WMA Pro", "h264": "H.264", "avc1": "H.264",
    "hevc": "HEVC", "h265": "HEVC", "av1": "AV1", "vp9": "VP9", "vp8": "VP8",
    "mpeg2video": "MPEG-2", "mpeg4": "MPEG-4", "vc1": "VC-1", "wvc1": "VC-1",
}
HDR = {"hdr10": "HDR10", "hdr10plus": "HDR10+", "dolbyvision": "Dolby Vision", "hlg": "HLG"}


def norm_lang(code):
    code = (code or "").strip().lower()
    if code in UNKNOWN:
        return ""
    base = code.replace("_", "-").split("-")[0]
    if len(base) == 2:
        base = (xbmc.convertLanguage(base, xbmc.ISO_639_2) or base).lower()
    return B_CODES.get(base, base)


def lang_name(code):
    code = norm_lang(code)
    if not code:
        return tr(32002)
    if code in LANGUAGES:
        return tr(LANGUAGES[code])
    return xbmc.convertLanguage(code, xbmc.ENGLISH_NAME) or code


def codec_family(codec):
    codec = (codec or "").lower()
    if codec.startswith("pcm"):
        return "pcm"
    if codec.startswith("dts") or codec == "dca":
        return "dts"
    return {"avc1": "h264", "avc": "h264", "h265": "hevc", "hvc1": "hevc", "hev1": "hevc",
            "ac-3": "ac3", "ec-3": "eac3", "wvc1": "vc1"}.get(codec, codec)


def codec_name(codec):
    codec = (codec or "").lower()
    if codec.startswith("pcm"):
        return "PCM"
    return CODECS.get(codec, codec.upper())


def channels_name(channels):
    if not channels:
        return ""
    return {1: tr(32003), 2: tr(32004), 3: "2.1", 6: "5.1", 7: "6.1", 8: "7.1"}.get(channels, "%dch" % channels)


def video_label(stream):
    width, height = stream["width"], stream["height"]
    if width >= 7000:
        res = "8K"
    elif width >= 3200 or height >= 2000:
        res = "4K"
    elif width >= 1800 or height >= 1000:
        res = "1080p"
    elif width >= 1200 or height >= 700:
        res = "720p"
    else:
        res = "%dp" % height if height else ""
    hdr = HDR.get((stream["hdr"] or "").lower(), "")
    return " ".join(part for part in (res, codec_name(stream["codec"]), hdr) if part)


def audio_label(stream):
    details = " ".join(part for part in (codec_name(stream["codec"]), channels_name(stream["channels"])) if part)
    return " · ".join(part for part in (lang_name(stream["lang"]), details) if part)


def labels(kind, streams):
    if kind == "video":
        names = [video_label(s) for s in streams]
    elif kind == "audio":
        names = [audio_label(s) for s in streams]
    else:
        names = [lang_name(s["lang"]) for s in streams]
    # Number tracks that would otherwise read the same.
    seen = {}
    result = []
    for name in names:
        if names.count(name) > 1:
            seen[name] = seen.get(name, 0) + 1
            name = "%s (%d)" % (name, seen[name])
        result.append(name)
    return result


# ------------------------------------------------------------------ the item

def current_item():
    return {
        "dbtype": info("ListItem.DBType"),
        "dbid": to_int(info("ListItem.DBID"), -1),
        "title": info("ListItem.Title"),
    }


def same_item(a, b):
    if not a or not b:
        return False
    if a["dbid"] > 0 and b["dbid"] > 0:
        return a["dbid"] == b["dbid"] and a["dbtype"] == b["dbtype"]
    return bool(a["title"]) and a["title"] == b["title"]


def library_streams(item):
    method = DETAILS.get(item["dbtype"])
    if not method or item["dbid"] <= 0:
        return None
    result = rpc(method[0], {method[1]: item["dbid"], "properties": ["streamdetails"]})
    if not result:
        return None
    details = result.get(method[2], {}).get("streamdetails") or {}
    return {
        "video": [{"codec": s.get("codec", ""), "width": s.get("width", 0), "height": s.get("height", 0),
                   "hdr": s.get("hdrtype", "")} for s in details.get("video", [])],
        "audio": [{"codec": s.get("codec", ""), "channels": s.get("channels", 0), "lang": s.get("language", "")}
                  for s in details.get("audio", [])],
        "subtitle": [{"lang": s.get("language", "")} for s in details.get("subtitle", [])],
    }


def listitem_streams():
    """Add-on items (JellyCon) are not in the library; Kodi still exposes their streams."""
    audio, subtitle = [], []
    for n in range(1, 41):
        codec = info("ListItem.Property(AudioCodec.%d)" % n)
        lang = info("ListItem.Property(AudioLanguage.%d)" % n)
        channels = info("ListItem.Property(AudioChannels.%d)" % n)
        if not (codec or lang or channels):
            break
        audio.append({"codec": codec, "channels": to_int(channels), "lang": lang})
    for n in range(1, 41):
        lang = info("ListItem.Property(SubtitleLanguage.%d)" % n)
        if not lang:
            break
        subtitle.append({"lang": lang})
    # Kodi labels only describe the first video stream, so there is nothing to choose from.
    return {"video": [], "audio": audio, "subtitle": subtitle}


def publish(data, choice):
    choice = choice or {}
    for kind in KINDS:
        streams = data["streams"][kind]
        names = labels(kind, streams)
        value = choice.get(kind)
        if value == "off":
            label = tr(32001)
        elif isinstance(value, int) and 0 <= value < len(names):
            label = names[value]
        elif len(names) == 1 and kind != "subtitle":
            label = names[0]
        else:
            label = tr(32000)
        set_prop("aurelia.tracks.%s" % kind, label)
        set_prop("aurelia.tracks.%scount" % kind, str(len(streams)))


def clear():
    clear_prop(PROP_DATA)
    for kind in KINDS:
        clear_prop("aurelia.tracks.%scount" % kind)


def load():
    """The details page opened: read its item's tracks."""
    item = current_item()
    if item["dbtype"] not in PLAYABLE:
        clear()
        return
    streams = library_streams(item) or listitem_streams()
    data = {"item": item, "streams": streams}
    set_json(PROP_DATA, data)
    choice = get_json(PROP_CHOICE)
    if choice and not same_item(choice.get("item"), item):
        clear_prop(PROP_CHOICE)
        choice = None
    publish(data, choice)


def select(kind):
    data = get_json(PROP_DATA)
    if not data:
        return
    streams = data["streams"][kind]
    choice = get_json(PROP_CHOICE)
    if not choice or not same_item(choice.get("item"), data["item"]):
        choice = {}
    options = [(None, tr(32000))]
    if kind == "subtitle":
        options.append(("off", tr(32001)))
    options += list(enumerate(labels(kind, streams)))
    current = choice.get(kind)
    preselect = next((i for i, (value, _) in enumerate(options) if value == current), 0)
    heading = tr({"video": 32007, "audio": 32005, "subtitle": 32006}[kind])
    picked = xbmcgui.Dialog().select(heading, [label for _, label in options], preselect=preselect)
    if picked < 0:
        return
    value = options[picked][0]
    if value is None:
        choice.pop(kind, None)
    else:
        choice[kind] = value
    if any(k in choice for k in KINDS):
        choice.update(item=data["item"], streams=data["streams"], time=time.time())
        set_json(PROP_CHOICE, choice)
    else:
        clear_prop(PROP_CHOICE)
    publish(data, choice)


# ------------------------------------------------------------------ playback

def playing_matches(item):
    dbid = to_int(info("VideoPlayer.DBID"), -1)
    if item["dbid"] > 0 and dbid > 0:
        return dbid == item["dbid"] and xbmc.getCondVisibility("VideoPlayer.Content(%ss)" % item["dbtype"])
    # Add-on playback may not keep the library id; the title still tells.
    return bool(item["title"]) and info("VideoPlayer.Title") == item["title"]


def score(kind, want, stream):
    points = 0
    if kind in ("audio", "subtitle"):
        a, b = norm_lang(want["lang"]), norm_lang(stream.get("language"))
        if a and b:
            if a != b:
                return 0
            points += 4
    if kind == "audio":
        if want["channels"] and want["channels"] == stream.get("channels"):
            points += 2
        if want["codec"] and codec_family(want["codec"]) == codec_family(stream.get("codec")):
            points += 1
    elif kind == "video":
        if want["codec"] and codec_family(want["codec"]) == codec_family(stream.get("codec")):
            points += 2
        if want["height"] and abs(want["height"] - stream.get("height", 0)) < 60:
            points += 1
    return points


def find_stream(kind, library, chosen, player):
    """The player stream index for library track number `chosen`."""
    if not isinstance(chosen, int) or not 0 <= chosen < len(library) or not player:
        return None
    want = library[chosen]
    scores = [score(kind, want, stream) for stream in player]
    best = max(scores)
    if best == 0:
        # Nothing to go by: files list their streams in the same order.
        return player[chosen]["index"] if chosen < len(player) else None
    # Library tracks the player cannot tell apart (two Chinese subtitles, say)
    # keep their order: the second of them is the second best-fitting stream.
    rank = sum(1 for track in library[:chosen] if [score(kind, track, s) for s in player] == scores)
    candidates = [stream for stream, points in zip(player, scores) if points == best]
    return candidates[min(rank, len(candidates) - 1)]["index"]


def video_player():
    for player in rpc("Player.GetActivePlayers") or []:
        if player.get("type") == "video":
            return player["playerid"]
    return None


def set_streams(playerid, targets):
    if "video" in targets:
        rpc("Player.SetVideoStream", {"playerid": playerid, "stream": targets["video"]})
    if "audio" in targets:
        rpc("Player.SetAudioStream", {"playerid": playerid, "stream": targets["audio"]})
    if targets.get("subtitle") == "off":
        rpc("Player.SetSubtitle", {"playerid": playerid, "subtitle": "off"})
    elif "subtitle" in targets:
        rpc("Player.SetSubtitle", {"playerid": playerid, "subtitle": targets["subtitle"], "enable": True})


def streams_set(playerid, targets):
    now = rpc("Player.GetProperties", {"playerid": playerid, "properties": [
        "currentvideostream", "currentaudiostream", "currentsubtitle", "subtitleenabled"]}) or {}
    if "video" in targets and (now.get("currentvideostream") or {}).get("index") != targets["video"]:
        return False
    if "audio" in targets and (now.get("currentaudiostream") or {}).get("index") != targets["audio"]:
        return False
    if targets.get("subtitle") == "off":
        return not now.get("subtitleenabled")
    if "subtitle" in targets:
        return bool(now.get("subtitleenabled")) and (now.get("currentsubtitle") or {}).get("index") == targets["subtitle"]
    return True


def apply_choice(monitor, player):
    choice = get_json(PROP_CHOICE)
    if not choice:
        return
    if time.time() - choice.get("time", 0) > EXPIRY:
        clear_prop(PROP_CHOICE)
        return
    if not playing_matches(choice["item"]):
        return  # an intro or another item; keep the choice for the item itself
    clear_prop(PROP_CHOICE)
    playerid = video_player()
    if playerid is None:
        return
    have = rpc("Player.GetProperties", {"playerid": playerid, "properties": [
        "videostreams", "audiostreams", "subtitles"]}) or {}
    player_streams = {"video": have.get("videostreams") or [], "audio": have.get("audiostreams") or [],
                      "subtitle": have.get("subtitles") or []}
    targets = {}
    for kind in KINDS:
        if choice.get(kind) == "off":
            targets[kind] = "off"
        elif kind in choice:
            index = find_stream(kind, choice["streams"][kind], choice[kind], player_streams[kind])
            if index is not None:
                targets[kind] = index
    log("applying %s" % targets, xbmc.LOGINFO)
    if not targets:
        return
    set_streams(playerid, targets)
    # Jellyfin for Kodi (add-on playback) sets the server's default tracks about
    # two seconds after playback starts; put the chosen ones back.
    fixes, end = 0, time.time() + 8
    while time.time() < end and fixes < 3:
        if monitor.waitForAbort(0.5) or not player.isPlayingVideo():
            return
        if not streams_set(playerid, targets):
            set_streams(playerid, targets)
            fixes += 1
