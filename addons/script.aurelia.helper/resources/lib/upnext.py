# SPDX-License-Identifier: GPL-3.0-only
"""Goes on to a show's next episode when one ends, as Jellyfin web does.

When a library episode starts and nothing follows it in Kodi's video playlist,
the show's next episode is added there, so Kodi goes straight on to it without
leaving the player. Kodi plays an episode from that playlist however it was
started: the details page, a season's page or a library list. A playlist of
your own is left alone, unless it ends on an episode of the same show as the
one before.

Near the end, Custom_1112_UpNext.xml shows the next episode with a countdown.
Play now goes to it at once; Hide (or Back) only hides the card. The timing is
Jellyfin web's: for episodes of 10 minutes or more, 30 seconds before the end
(35 from 40 minutes, 40 from 50 minutes), and not once less than 20 seconds are
left. Shorter episodes still go on to the next one, without the card.

Nothing happens when Aurelia is not the skin, when its setting is off, or when
the Up Next add-on is enabled: Jellyfin for Kodi and Kodi's library both feed
that add-on, which then shows its own card and plays the next episode itself.
"""
import xbmc

from resources.lib.common import clear_prop, log, rpc, set_prop, to_int, tr

SKIN = "skin.aurelia"
CARD = 1112
VIDEO_PLAYLIST = 1
PROPS = ("title", "season", "episode", "thumb", "countdown")  # aurelia.upnext.<name>
MIN_LENGTH = 600
MIN_LEFT = 20
# The card shows only while nothing else is up over the video: no dialog, and not the
# skin's bottom bar either (the OSD, a seek, a pause, the info overlay; osd_bar_visible).
FREE = ("Window.IsActive(fullscreenvideo) + !Window.IsVisible(videoosd) + !System.HasActiveModalDialog"
        " + !Player.Seeking + !Player.HasPerformedSeek(3) + !Player.Paused + !Player.Forwarding"
        " + !Player.Rewinding + !Player.ShowInfo + !Window.IsVisible(fullscreeninfo)")


def enabled():
    return (xbmc.getSkinDir() == SKIN
            and not xbmc.getCondVisibility("Skin.HasSetting(no_autoplay_next)")
            and not xbmc.getCondVisibility("System.AddonIsEnabled(service.upnext)"))


def video_player():
    for player in rpc("Player.GetActivePlayers") or []:
        if player.get("type") == "video":
            return player["playerid"]
    return None


def lead(length):
    """Seconds before the end at which the card shows."""
    if length >= 50 * 60:
        return 40
    if length >= 40 * 60:
        return 35
    return 30


def following(current):
    """The show's episode after this one, by season and episode; specials only follow specials."""
    result = rpc("VideoLibrary.GetEpisodes", {"tvshowid": current["tvshowid"],
                                              "properties": ["season", "episode"]}) or {}
    special = current["season"] == 0
    after = [item for item in result.get("episodes") or []
             if (item["season"] == 0) == special
             and (item["season"], item["episode"]) > (current["season"], current["episode"])]
    if not after:
        return None
    return min(after, key=lambda item: (item["season"], item["episode"]))["episodeid"]


def queue_next(playerid, current):
    """The episode Kodi plays after this one, added to the playlist when nothing follows it.
    None when playback is not from the video playlist or something else follows."""
    where = rpc("Player.GetProperties", {"playerid": playerid, "properties": ["playlistid", "position"]}) or {}
    position = where.get("position", -1)
    if where.get("playlistid") != VIDEO_PLAYLIST or position < 0:
        return None
    items = (rpc("Playlist.GetItems", {"playlistid": VIDEO_PLAYLIST, "properties": ["tvshowid"]}) or {}).get("items") or []
    if position >= len(items) or items[position].get("id") != current["id"]:
        return None
    if position + 1 < len(items):
        after = items[position + 1]
        return after["id"] if after.get("type") == "episode" else None
    if position > 0:
        before = items[position - 1]
        if before.get("type") != "episode" or before.get("tvshowid") != current["tvshowid"]:
            return None
    episodeid = following(current)
    if episodeid is not None:
        rpc("Playlist.Add", {"playlistid": VIDEO_PLAYLIST, "item": {"episodeid": episodeid}})
        log("queued episode %d after %d" % (episodeid, current["id"]))
    return episodeid


def describe(episodeid):
    details = (rpc("VideoLibrary.GetEpisodeDetails", {
        "episodeid": episodeid, "properties": ["title", "season", "episode", "art"]}) or {}).get("episodedetails")
    if not details:
        return False
    art = details.get("art") or {}
    set_prop("aurelia.upnext.title", details.get("title") or details.get("label") or "")
    set_prop("aurelia.upnext.season", str(details.get("season", "")))
    set_prop("aurelia.upnext.episode", str(details.get("episode", "")))
    set_prop("aurelia.upnext.thumb", art.get("thumb") or art.get("tvshow.fanart") or art.get("fanart") or "")
    return True


def countdown(left):
    set_prop("aurelia.upnext.countdown", tr(32123) % max(int(left + 0.5), 0))


def close_card():
    if xbmc.getCondVisibility("Window.IsVisible(%d)" % CARD):
        xbmc.executebuiltin("Dialog.Close(%d)" % CARD)
    for name in PROPS:
        clear_prop("aurelia.upnext." + name)


def watch(monitor, player):
    """Runs while one episode plays (started from Player.onAVStarted)."""
    if not enabled():
        return
    playerid = video_player()
    if playerid is None:
        return
    current = (rpc("Player.GetItem", {"playerid": playerid,
                                      "properties": ["tvshowid", "season", "episode"]}) or {}).get("item") or {}
    if (current.get("type") != "episode" or to_int(current.get("id"), -1) <= 0
            or to_int(current.get("tvshowid"), -1) <= 0):
        return
    episodeid = queue_next(playerid, current)
    if episodeid is None:
        return
    try:
        playing = player.getPlayingFile()
    except RuntimeError:
        return
    shown = False
    while not monitor.waitForAbort(0.5):
        try:
            if not player.isPlayingVideo() or player.getPlayingFile() != playing:
                break
            length = player.getTotalTime()
            left = length - player.getTime()
        except RuntimeError:
            break
        if shown:
            if xbmc.getCondVisibility("Window.IsVisible(%d)" % CARD):
                countdown(left)
            continue
        if (length >= MIN_LENGTH and MIN_LEFT <= left <= lead(length)
                and xbmc.getCondVisibility(FREE) and enabled() and describe(episodeid)):
            countdown(left)
            xbmc.executebuiltin("ActivateWindow(%d)" % CARD)
            shown = True
    if shown:
        close_card()


def play_now():
    """The card's Play now: straight to the next item of the playlist. It opens that
    position rather than sending Next: PlayerControl(Next) moves to the next chapter in a
    file that has chapters, and Kodi drops Player.GoTo's action while the card is closing."""
    playerid = video_player()
    if playerid is None:
        return
    where = rpc("Player.GetProperties", {"playerid": playerid, "properties": ["playlistid", "position"]}) or {}
    if where.get("playlistid") == VIDEO_PLAYLIST and where.get("position", -1) >= 0:
        rpc("Player.Open", {"item": {"playlistid": VIDEO_PLAYLIST, "position": where["position"] + 1}})
