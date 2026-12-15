# SPDX-License-Identifier: GPL-3.0-only
"""Goes on to a show's next episode when one ends, as Jellyfin web does.

Nothing is decided while an episode plays: only once its end is near (when the
card is due, see below) does this look at what follows it.

- In Kodi's video playlist, an item already after it is what Kodi plays next,
  and it is left alone: the card shows it when it is an episode.
- When nothing follows it, the show's next episode is added after it, so Kodi
  goes straight on without leaving the player. That is only done when the
  episode was played on its own, or is one added here: a playlist of your own is
  never made longer.
- Played some other way (not from the playlist), the next episode is opened
  once this one has ended.

An episode can end before its end was near: skipped straight to the end, past
its end credits. Nothing was decided then, so it is decided as it ends, and the
next episode opens as for one played outside the playlist (unless it was the
end of a playlist of your own).

When playback is stopped, an episode added here and not yet started is taken
back out of the playlist.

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

from resources.lib.common import HOME, clear_prop, log, rpc, set_prop, to_int, tr

SKIN = "skin.aurelia"
CARD = 1112
VIDEO_PLAYLIST = 1
PROPS = ("title", "season", "episode", "thumb", "countdown")  # aurelia.upnext.<name>
# The episode added to the playlist here, until it starts; and the one to open when
# an episode played outside the playlist ends.
QUEUED = "aurelia.upnext.queued"
PENDING = "aurelia.upnext.pending"
MIN_LENGTH = 600
MIN_LEFT = 20
# The episode playing while nothing has been decided for it, in case it ends so (see
# reached_end). Only the service uses it.
_open_end = None
# The card shows only while nothing else is up over the video: no dialog, and not the
# skin's bottom bar either (the OSD, a seek, a pause, the info overlay; osd_bar_visible).
FREE = ("Window.IsActive(fullscreenvideo) + !Window.IsVisible(videoosd) + !System.HasActiveModalDialog"
        " + !Player.Seeking + !Player.HasPerformedSeek(3) + !Player.Paused + !Player.Forwarding"
        " + !Player.Rewinding + !Player.ShowInfo + !Window.IsVisible(fullscreeninfo)")
# Something plays, or is being started (a plugin such as Jellyfin for Kodi resolving it).
BUSY = "Player.HasMedia | Window.IsVisible(busydialog) | Window.IsVisible(busydialognocancel)"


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


def current_episode(playerid):
    """The library episode playing, with its show, season and episode; None for anything else."""
    fields = ["tvshowid", "season", "episode", "file"]
    item = (rpc("Player.GetItem", {"playerid": playerid, "properties": fields}) or {}).get("item") or {}
    if item.get("type") != "episode" or to_int(item.get("id"), -1) <= 0:
        return None
    if to_int(item.get("tvshowid"), -1) <= 0:
        details = (rpc("VideoLibrary.GetEpisodeDetails", {"episodeid": item["id"], "properties": fields})
                   or {}).get("episodedetails")
        if not details or to_int(details.get("tvshowid"), -1) <= 0:
            return None
        item.update(details)
    return item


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


def holds(item, current):
    """Whether a playlist item is the episode playing."""
    if item.get("type") == "episode" and item.get("id") == current["id"]:
        return True
    return bool(item.get("file")) and item.get("file") == current.get("file")


def decide(playerid, current, ours):
    """The episode that plays after this one, or None. Called once, near the end.
    ours: this episode is one added here."""
    where = rpc("Player.GetProperties", {"playerid": playerid, "properties": ["playlistid", "position"]}) or {}
    position = where.get("position", -1)
    if where.get("playlistid") == VIDEO_PLAYLIST and position >= 0:
        items = (rpc("Playlist.GetItems", {"playlistid": VIDEO_PLAYLIST, "properties": ["file"]})
                 or {}).get("items") or []
        if position < len(items) and holds(items[position], current):
            if position + 1 < len(items):
                after = items[position + 1]
                log("next episode: the playlist goes on to %s" % (after.get("label") or after.get("file")),
                    xbmc.LOGINFO)
                return after.get("id") if after.get("type") == "episode" and after.get("id") else None
            if position > 0 and not ours:
                log("next episode: end of a playlist of your own, nothing added", xbmc.LOGINFO)
                return None
            episodeid = following(current)
            if episodeid is not None:
                rpc("Playlist.Add", {"playlistid": VIDEO_PLAYLIST, "item": {"episodeid": episodeid}})
                set_prop(QUEUED, str(episodeid))
                log("next episode: added episode %d after %d" % (episodeid, current["id"]), xbmc.LOGINFO)
            return episodeid
    episodeid = following(current)
    if episodeid is not None:
        set_prop(PENDING, str(episodeid))
        log("next episode: episode %d opens when %d ends (playlist %s, position %s)"
            % (episodeid, current["id"], where.get("playlistid"), position), xbmc.LOGINFO)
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
    """Runs while one video plays (started from Player.onAVStarted)."""
    global _open_end
    _open_end = None
    queued = HOME.getProperty(QUEUED)
    clear_prop(QUEUED)
    clear_prop(PENDING)
    if not enabled():
        return
    playerid = video_player()
    if playerid is None:
        return
    current = current_episode(playerid)
    if current is None:
        return
    ours = queued == str(current["id"])
    where = rpc("Player.GetProperties", {"playerid": playerid, "properties": ["playlistid", "position"]}) or {}
    if not (where.get("playlistid") == VIDEO_PLAYLIST and where.get("position", -1) > 0 and not ours):
        _open_end = current    # not in a playlist of your own
    try:
        playing = player.getPlayingFile()
    except RuntimeError:
        return
    decided = shown = False
    episodeid = None
    while not monitor.waitForAbort(0.5):
        try:
            if not player.isPlayingVideo() or player.getPlayingFile() != playing:
                break
            length = player.getTotalTime()
            left = length - player.getTime()
        except RuntimeError:
            break
        if length <= 0:
            continue
        if not decided:
            if left > lead(length):
                continue
            decided = True
            _open_end = None
            if enabled():
                episodeid = decide(playerid, current, ours)
            if episodeid is None:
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


def take_open_end():
    """The episode that ended or stopped, if nothing was decided for it. Called from the player's
    own callbacks, which come in order: before the next item's watch() can start."""
    global _open_end
    current, _open_end = _open_end, None
    return current


def reached_end(current):
    """Player.onPlayBackEnded, first: an episode that ended without its end having been near
    (skipped to the end) is decided now. Its next episode opens as for one played outside the
    playlist, unless Kodi goes on by itself (a playlist of yours, or repeat)."""
    if current is None or HOME.getProperty(PENDING) or not enabled():
        return
    episodeid = following(current)
    if episodeid is not None:
        set_prop(PENDING, str(episodeid))
        log("next episode: %d ended before its end was near, episode %d follows unless something else does"
            % (current["id"], episodeid), xbmc.LOGINFO)


def ended(monitor):
    """Player.onPlayBackEnded: opens the episode decided for one played outside the playlist."""
    episodeid = to_int(HOME.getProperty(PENDING), -1)
    clear_prop(PENDING)
    if episodeid <= 0 or not enabled():
        return
    # Give Kodi a moment to go on to a playlist item of its own first.
    if monitor.waitForAbort(1.5) or xbmc.getCondVisibility(BUSY):
        return
    log("next episode: opening episode %d" % episodeid, xbmc.LOGINFO)
    rpc("Player.Open", {"item": {"episodeid": episodeid}, "options": {"resume": False}})


def stopped(monitor):
    """Player.onPlayBackStopped: takes an added episode that never started back out of the playlist."""
    clear_prop(PENDING)
    queued = HOME.getProperty(QUEUED)
    if not queued:
        return
    # Play now and the player's Next stop the episode too; then the added one starts.
    if monitor.waitForAbort(2) or HOME.getProperty(QUEUED) != queued or xbmc.getCondVisibility(BUSY):
        return
    clear_prop(QUEUED)
    items = (rpc("Playlist.GetItems", {"playlistid": VIDEO_PLAYLIST}) or {}).get("items") or []
    if len(items) > 1 and items[-1].get("type") == "episode" and str(items[-1].get("id")) == queued:
        rpc("Playlist.Remove", {"playlistid": VIDEO_PLAYLIST, "position": len(items) - 1})
        log("next episode: removed episode %s, playback stopped before it" % queued, xbmc.LOGINFO)


def play_now():
    """The card's Play now: straight to the next episode. In the playlist it opens that
    position rather than sending Next: PlayerControl(Next) moves to the next chapter in a
    file that has chapters, and Kodi drops Player.GoTo's action while the card is closing."""
    pending = to_int(HOME.getProperty(PENDING), -1)
    if pending > 0:
        clear_prop(PENDING)
        rpc("Player.Open", {"item": {"episodeid": pending}, "options": {"resume": False}})
        return
    playerid = video_player()
    if playerid is None:
        return
    where = rpc("Player.GetProperties", {"playerid": playerid, "properties": ["playlistid", "position"]}) or {}
    if where.get("playlistid") == VIDEO_PLAYLIST and where.get("position", -1) >= 0:
        rpc("Player.Open", {"item": {"playlistid": VIDEO_PLAYLIST, "position": where["position"] + 1}})
