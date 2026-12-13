# SPDX-License-Identifier: GPL-3.0-only
"""Home rows built from Kodi's video library, filled the way Jellyfin web fills them.

    continue   movies and episodes with a resume point, most recently played first
    nextup     for each show being watched, the episode after the last one watched,
               shows most recently played first; an episode with a resume point is
               left out, as it is already under continue
    nextup&tvshowid=N
               one show's next episode, for its details page: the episode after the
               last one watched, or the first episode if none was (Jellyfin web's
               series page, which also keeps one with a resume point)

The library is the one Kodi holds: its own, or the one Jellyfin for Kodi syncs.
"""
import xbmc
import xbmcgui
import xbmcplugin

from .common import log, rpc, to_int

LIMIT = 25
INPROGRESS = {"field": "inprogress", "operator": "true", "value": ""}
RECENT = {"method": "lastplayed", "order": "descending"}

COMMON = ["title", "file", "art", "resume", "lastplayed", "playcount", "plot", "runtime",
          "rating", "director", "writer", "dateadded", "uniqueid", "streamdetails"]
MOVIE = COMMON + ["year", "genre", "mpaa", "premiered", "tagline", "studio"]
EPISODE = COMMON + ["showtitle", "season", "episode", "tvshowid", "firstaired"]


def library(method, key, params):
    return (rpc(method, params) or {}).get(key) or []


def continue_watching(limit):
    query = {"filter": INPROGRESS, "sort": RECENT, "limits": {"start": 0, "end": limit}}
    movies = library("VideoLibrary.GetMovies", "movies", dict(query, properties=MOVIE))
    episodes = library("VideoLibrary.GetEpisodes", "episodes", dict(query, properties=EPISODE))
    items = [("movie", item) for item in movies] + [("episode", item) for item in episodes]
    items.sort(key=lambda entry: entry[1].get("lastplayed") or "", reverse=True)
    return items[:limit]


def next_episode(tvshowid, series_page=False):
    """The episode after the last one watched, by season and number, leaving out specials."""
    episodes = library("VideoLibrary.GetEpisodes", "episodes", {
        "tvshowid": tvshowid, "properties": ["season", "episode", "playcount", "resume"]})
    episodes = sorted((item for item in episodes if item["season"] > 0),
                      key=lambda item: (item["season"], item["episode"]))
    watched = [i for i, item in enumerate(episodes) if item["playcount"] > 0]
    following = watched[-1] + 1 if watched else (0 if series_page else None)
    if following is None or following >= len(episodes):
        return None
    if episodes[following]["resume"]["position"] > 0 and not series_page:
        return None
    return episodes[following]["episodeid"]


def episode_details(episode_id):
    return (rpc("VideoLibrary.GetEpisodeDetails", {
        "episodeid": episode_id, "properties": EPISODE}) or {}).get("episodedetails")


def next_up(limit):
    shows = library("VideoLibrary.GetInProgressTVShows", "tvshows", {
        "properties": ["watchedepisodes", "lastplayed"]})
    shows.sort(key=lambda show: show.get("lastplayed") or "", reverse=True)
    items = []
    for show in shows:
        if show["watchedepisodes"] == 0:
            continue
        episode_id = next_episode(show["tvshowid"])
        if episode_id is None:
            continue
        details = episode_details(episode_id)
        if details:
            items.append(("episode", details))
            if len(items) == limit:
                break
    return items


def list_item(mediatype, item):
    li = xbmcgui.ListItem(item["title"], offscreen=True)
    li.setArt(item.get("art") or {})
    li.setProperty("IsPlayable", "true")
    tag = li.getVideoInfoTag()
    tag.setMediaType(mediatype)
    tag.setDbId(item[mediatype + "id"])
    tag.setTitle(item["title"])
    tag.setFilenameAndPath(item["file"])
    tag.setPlot(item.get("plot") or "")
    tag.setDuration(item.get("runtime") or 0)
    tag.setRating(item.get("rating") or 0.0)
    tag.setPlaycount(item.get("playcount") or 0)
    tag.setLastPlayed(item.get("lastplayed") or "")
    tag.setDateAdded(item.get("dateadded") or "")
    tag.setDirectors(item.get("director") or [])
    tag.setWriters(item.get("writer") or [])
    tag.setUniqueIDs(item.get("uniqueid") or {})
    resume = item.get("resume") or {}
    if resume.get("position"):
        tag.setResumePoint(resume["position"], resume.get("total") or 0.0)
    if mediatype == "movie":
        tag.setYear(item.get("year") or 0)
        tag.setGenres(item.get("genre") or [])
        tag.setMpaa(item.get("mpaa") or "")
        tag.setPremiered(item.get("premiered") or "")
        tag.setTagLine(item.get("tagline") or "")
        tag.setStudios(item.get("studio") or [])
    else:
        tag.setTvShowTitle(item.get("showtitle") or "")
        tag.setSeason(item.get("season") or 0)
        tag.setEpisode(item.get("episode") or 0)
        tag.setFirstAired(item.get("firstaired") or "")
    streams = item.get("streamdetails") or {}
    for video in streams.get("video") or []:
        tag.addVideoStream(xbmc.VideoStreamDetail(
            video.get("width", 0), video.get("height", 0), video.get("aspect", 0.0),
            video.get("duration", 0), video.get("codec", ""), video.get("stereomode", ""),
            video.get("language", ""), video.get("hdrtype", "")))
    for audio in streams.get("audio") or []:
        tag.addAudioStream(xbmc.AudioStreamDetail(
            audio.get("channels", 0), audio.get("codec", ""), audio.get("language", "")))
    for subtitle in streams.get("subtitle") or []:
        tag.addSubtitleStream(xbmc.SubtitleStreamDetail(subtitle.get("language", "")))
    return li


CONTENT = {"continue": (continue_watching, "videos"), "nextup": (next_up, "episodes")}


def show_next_up(tvshowid):
    episode_id = next_episode(tvshowid, series_page=True)
    details = episode_details(episode_id) if episode_id is not None else None
    return [("episode", details)] if details else []


def main(handle, params):
    build, content = CONTENT.get(params.get("content"), (None, ""))
    if build is None:
        log("unknown list: %s" % params)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return
    if params.get("content") == "nextup" and "tvshowid" in params:
        items = show_next_up(to_int(params["tvshowid"]))
    else:
        items = build(to_int(params.get("limit"), LIMIT))
    xbmcplugin.setContent(handle, content)
    xbmcplugin.addDirectoryItems(handle, [(item["file"], list_item(mediatype, item), False)
                                          for mediatype, item in items])
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
