#!/usr/bin/env python3
"""Generate the skin's textures (media/) and add-on artwork (resources/).

Everything is drawn here: solid/rounded boxes, masks, gradients, the busy
spinner, the mouse pointer and the Default*.png fallback icons that Kodi core
asks the skin for. Icons come from the static Material Symbols font built by
tools/build_fonts.py. Requires Pillow.

    python3 tools/gen_media.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "media"
RES = ROOT / "resources"
ICON_FONT = ROOT / "fonts" / "MaterialSymbolsRounded-Fill.ttf"
CODEPOINTS = {
    line.split()[0]: int(line.split()[1], 16)
    for line in (ROOT / "fonts" / "MaterialSymbolsRounded.codepoints").read_text().splitlines()
    if line.strip()
}
SS = 4  # supersampling factor for anti-aliased shapes

WHITE = (255, 255, 255, 255)
ACCENT = (0, 164, 220)


def save(img: Image.Image, rel: str) -> None:
    path = MEDIA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)


def canvas(w: int, h: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (w * SS, h * SS), (255, 255, 255, 0))
    return img, ImageDraw.Draw(img)


def down(img: Image.Image, w: int, h: int) -> Image.Image:
    return img.resize((w, h), Image.LANCZOS)


def rounded(w: int, h: int, r: int) -> Image.Image:
    img, d = canvas(w, h)
    d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), r * SS, fill=WHITE)
    return down(img, w, h)


def frame(w: int, h: int, r: int, stroke: int) -> Image.Image:
    img, d = canvas(w, h)
    d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), r * SS, outline=WHITE, width=stroke * SS)
    return down(img, w, h)


def ellipse(size: int, stroke: int = 0) -> Image.Image:
    img, d = canvas(size, size)
    box = (0, 0, size * SS - 1, size * SS - 1)
    if stroke:
        d.ellipse(box, outline=WHITE, width=stroke * SS)
    else:
        d.ellipse(box, fill=WHITE)
    return down(img, size, size)


def gradient(w: int, h: int, direction: str) -> Image.Image:
    """White gradient (tint with colordiffuse), opaque at `direction` edge, transparent at the other."""
    img = Image.new("RGBA", (w, h))
    px = img.load()
    length = h if direction in "tb" else w
    for i in range(length):
        t = i / (length - 1)
        if direction in "tl":
            t = 1 - t
        a = int(255 * (t ** 1.6))
        for j in range(w if direction in "tb" else h):
            if direction in "tb":
                px[j, i] = (255, 255, 255, a)
            else:
                px[i, j] = (255, 255, 255, a)
    return img


def shadow(size: int, r: int, blur: int) -> Image.Image:
    pad = blur * 2
    img = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, pad + size, pad + size), r, fill=(0, 0, 0, 200))
    return img.filter(ImageFilter.GaussianBlur(blur))


def spinner(size: int) -> Image.Image:
    img, d = canvas(size, size)
    stroke = size * SS // 10
    steps = 90
    for i in range(steps):
        a0 = -90 + i * 300 / steps
        alpha = int(255 * (i + 1) / steps)
        d.arc((stroke, stroke, size * SS - stroke, size * SS - stroke), a0, a0 + 300 / steps + 1,
              fill=(255, 255, 255, alpha), width=stroke)
    return down(img, size, size)


def icon(name: str, size: int = 256, glyph: float = 0.62, color=WHITE) -> Image.Image:
    cp = CODEPOINTS.get(name)
    if cp is None:
        raise KeyError(f"icon '{name}' not in Material Symbols")
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    font = ImageFont.truetype(str(ICON_FONT), int(size * glyph))
    ImageDraw.Draw(img).text((size / 2, size / 2), chr(cp), font=font, fill=color, anchor="mm")
    return img


def pointer(color) -> Image.Image:
    w, h = 40, 52
    img, d = canvas(w, h)
    pts = [(2, 2), (2, 42), (12, 32), (19, 48), (26, 45), (19, 29), (33, 29)]
    pts = [(x * SS, y * SS) for x, y in pts]
    d.polygon(pts, fill=(0, 0, 0, 255))
    inner = [(5, 9), (5, 35), (12.5, 27.5), (20, 43), (22, 42), (14.5, 26), (25, 26)]
    d.polygon([(x * SS, y * SS) for x, y in inner], fill=color + (255,) if len(color) == 3 else color)
    return down(img, w, h)


# Kodi core falls back to these names for items without artwork.
DEFAULT_ICONS = {
    "DefaultActor": "person", "DefaultActorSolid": "person", "DefaultAddSource": "add_circle",
    "DefaultAddon": "extension", "DefaultAddonAlbumInfo": "album", "DefaultAddonArtistInfo": "artist",
    "DefaultAddonAudioDecoder": "graphic_eq", "DefaultAddonAudioDSP": "graphic_eq",
    "DefaultAddonAudioEncoder": "graphic_eq", "DefaultAddonContextItem": "menu_open",
    "DefaultAddonFont": "match_case", "DefaultAddonGame": "sports_esports", "DefaultAddonHelper": "build",
    "DefaultAddonImageDecoder": "image", "DefaultAddonImages": "photo_library",
    "DefaultAddonInfoLibrary": "library_books", "DefaultAddonInfoProvider": "info",
    "DefaultAddonInputstream": "input", "DefaultAddonLanguage": "translate",
    "DefaultAddonLibrary": "library_books", "DefaultAddonLookAndFeel": "palette",
    "DefaultAddonLyrics": "lyrics", "DefaultAddonMovieInfo": "movie", "DefaultAddonMusic": "music_note",
    "DefaultAddonMusicVideoInfo": "music_video", "DefaultAddonNone": "block",
    "DefaultAddonPeripheral": "gamepad", "DefaultAddonPicture": "photo", "DefaultAddonProgram": "apps",
    "DefaultAddonPVRClient": "live_tv", "DefaultAddonRepository": "inventory_2",
    "DefaultAddonScreensaver": "bedtime", "DefaultAddonService": "settings_applications",
    "DefaultAddonSkin": "palette", "DefaultAddonSubtitles": "subtitles", "DefaultAddonTvInfo": "tv",
    "DefaultAddonUISounds": "volume_up", "DefaultAddonVfs": "folder_zip", "DefaultAddonVideo": "video_library",
    "DefaultAddonVisualization": "equalizer", "DefaultAddonWeather": "partly_cloudy_day",
    "DefaultAddonWebSkin": "web", "DefaultAddonsInstalled": "download_done",
    "DefaultAddonsRecentlyUpdated": "update", "DefaultAddonsRepo": "inventory_2",
    "DefaultAddonsSearch": "search", "DefaultAddonsUpdates": "system_update", "DefaultAddonsZip": "folder_zip",
    "DefaultAlbumCover": "album", "DefaultArtist": "artist", "DefaultAudio": "music_note",
    "DefaultAudioDSP": "graphic_eq", "DefaultBackBanner": "arrow_back", "DefaultBluray": "album",
    "DefaultCDDA": "album", "DefaultCountry": "public", "DefaultDirector": "videocam",
    "DefaultDVDEmpty": "album", "DefaultDVDFull": "album", "DefaultDVDRom": "album",
    "DefaultExtensionInfo": "info", "DefaultFavourites": "star", "DefaultFile": "draft",
    "DefaultFolder": "folder", "DefaultFolderBack": "arrow_back", "DefaultFolderBackPoster": "arrow_back",
    "DefaultFolderBackSquare": "arrow_back", "DefaultFolderSquare": "folder", "DefaultGenre": "theater_comedy",
    "DefaultHardDisk": "hard_drive", "DefaultIconError": "error", "DefaultIconInfo": "info",
    "DefaultIconWarning": "warning", "DefaultInProgressShows": "resume", "DefaultMimetypeInfo": "info",
    "DefaultMovieTitle": "movie", "DefaultMovies": "movie", "DefaultMusicAlbums": "album",
    "DefaultMusicArtists": "artist", "DefaultMusicCompilations": "library_music",
    "DefaultMusicGenres": "category", "DefaultMusicPlaylists": "queue_music",
    "DefaultMusicRecentlyAdded": "new_releases", "DefaultMusicRecentlyPlayed": "history",
    "DefaultMusicRoles": "groups", "DefaultMusicSearch": "search", "DefaultMusicSongs": "music_note",
    "DefaultMusicSources": "folder", "DefaultMusicTop100": "trending_up",
    "DefaultMusicTop100Albums": "trending_up", "DefaultMusicTop100Songs": "trending_up",
    "DefaultMusicVideoTitle": "music_video", "DefaultMusicVideos": "music_video", "DefaultMusicYears": "event",
    "DefaultNetwork": "lan", "DefaultNoPreview": "image_not_supported", "DefaultPartyMode": "celebration",
    "DefaultPicture": "photo", "DefaultPlaylist": "playlist_play", "DefaultProgram": "apps",
    "DefaultPVRChannels": "live_tv", "DefaultPVRGuide": "view_timeline", "DefaultPVRRecordings": "radio_button_checked",
    "DefaultPVRSearch": "search", "DefaultPVRTimerRules": "rule", "DefaultPVRTimers": "alarm",
    "DefaultRecentlyAddedEpisodes": "new_releases", "DefaultRecentlyAddedMovies": "new_releases",
    "DefaultRecentlyAddedMusicVideos": "new_releases", "DefaultRemovableDisk": "usb",
    "DefaultScript": "code", "DefaultSets": "video_library", "DefaultStudios": "business",
    "DefaultTags": "sell", "DefaultTVShows": "tv", "DefaultTVShowTitle": "tv", "DefaultUser": "account_circle",
    "DefaultVCD": "album", "DefaultVideo": "movie", "DefaultVideoCover": "movie",
    "DefaultVideoDeleted": "delete", "DefaultVideoPlaylists": "playlist_play",
    "DefaultVideoVersions": "layers", "DefaultYear": "event",
}

OVERLAYS = {
    "OverlayWatched": "check_circle", "OverlayUnwatched": "radio_button_unchecked",
    "OverlayHD": "hd", "OverlayLocked": "lock", "OverlayRAR": "folder_zip", "OverlayZIP": "folder_zip",
    "OverlaySpoiler": "visibility_off",
}


# --------------------------------------------------------------------------- add-on artwork
# The mark: a flat moon jellyfish (Aurelia) on a TV screen. The four rings in the
# bell are the moon jelly's gonads, the feature that tells the species apart.
# Kodi's own logo is left out on purpose (XBMC Foundation trademark policy).
NAVY_TOP, NAVY_BOT = (16, 42, 64), (9, 22, 36)
ICE = (128, 216, 245)
CJK_FONTS = ROOT / "addons" / "resource.font.aurelia" / "resources"


def deep_sea(n: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Supersampled n x n canvas with the navy backdrop."""
    img, d = canvas(n, n)
    N = n * SS
    for y in range(N):
        t = y / N
        d.line([(0, y), (N, y)], fill=tuple(int(NAVY_TOP[i] + (NAVY_BOT[i] - NAVY_TOP[i]) * t) for i in range(3)) + (255,))
    return img, d


def disc_stroke(d: ImageDraw.ImageDraw, pts, w: float, fill) -> None:
    """Round-capped stroke made of stamped discs (PIL's wide lines spike on curves)."""
    r = w / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / (r / 3)))
        for i in range(steps + 1):
            x, y = x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def jellyfish(d: ImageDraw.ImageDraw, cx: float, top: float, u: float) -> None:
    """Flat moon jellyfish; u is the size unit (the bell is 0.62u wide)."""
    rim, hw = top + 0.35 * u, 0.31 * u
    for k, x0 in enumerate((-0.15, -0.05, 0.05, 0.15)):          # four soft tentacles
        length = (0.25 if k in (1, 2) else 0.20) * u
        phase = 0 if k < 2 else math.pi
        pts = [(cx + x0 * u + math.sin(t / 40 * math.pi * 1.5 + phase) * 0.02 * u, rim - 0.03 * u + t / 40 * length)
               for t in range(41)]
        disc_stroke(d, pts, 0.05 * u, ICE + (255,))
    dome = [(cx - math.cos(math.pi * i / 240) * hw, rim - math.sin(math.pi * i / 240) * (rim - top)) for i in range(241)]
    d.polygon(dome, fill=ACCENT + (255,))
    d.rounded_rectangle((cx - hw, rim - 0.06 * u, cx + hw, rim + 0.035 * u), radius=0.035 * u, fill=ACCENT + (255,))
    shine = [(cx - math.cos(math.radians(a)) * hw * 0.78, rim - 0.02 * u - math.sin(math.radians(a)) * (rim - top) * 0.80)
             for a in range(38, 74, 2)]
    disc_stroke(d, shine, 0.026 * u, (255, 255, 255, 110))
    ccx, ccy = cx, top + (rim - top) * 0.58
    r = 0.031 * u
    for ang in (0, 90, 180, 270):                                 # the four rings
        x = ccx + math.cos(math.radians(ang)) * 0.062 * u
        y = ccy + math.sin(math.radians(ang)) * 0.044 * u
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 240), width=int(0.013 * u))


def tv_frame(d: ImageDraw.ImageDraw, N: int) -> None:
    w = 0.034 * N
    d.rounded_rectangle((0.10 * N, 0.17 * N, 0.90 * N, 0.75 * N), radius=0.06 * N, outline=ICE + (255,), width=int(w))
    d.rounded_rectangle((0.36 * N, 0.81 * N, 0.64 * N, 0.81 * N + w), radius=w / 2, fill=ICE + (255,))   # stand


def skin_icon(n: int = 512) -> Image.Image:
    img, d = deep_sea(n)
    N = n * SS
    tv_frame(d, N)
    jellyfish(d, N / 2, 0.256 * N, 0.79 * N)
    return down(img, n, n)


def font_icon(n: int = 512) -> Image.Image:
    """The font add-on: the same screen showing Latin, CJK and Hangul in the shipped font."""
    img, d = deep_sea(n)
    N = n * SS
    tv_frame(d, N)
    big = ImageFont.truetype(str(CJK_FONTS / "NotoSansCJKsc-Medium.ttf"), int(0.25 * N))
    small = ImageFont.truetype(str(CJK_FONTS / "NotoSansCJKsc-Regular.ttf"), int(0.115 * N))
    d.text((N / 2, 0.385 * N), "Aa", font=big, fill=WHITE, anchor="mm")
    d.text((N / 2, 0.605 * N), "字あ한", font=small, fill=ICE + (255,), anchor="mm")
    return down(img, n, n)


def badged_icon(glyph_name: str, n: int = 512) -> Image.Image:
    """The skin icon with a round badge in the corner."""
    img = skin_icon(n)
    badge, d = canvas(n, n)
    N = n * SS
    cx = cy = 0.80 * N
    r, ring = 0.14 * N, 0.022 * N
    d.ellipse((cx - r - ring, cy - r - ring, cx + r + ring, cy + r + ring), fill=NAVY_BOT + (255,))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ACCENT + (255,))
    img.alpha_composite(down(badge, n, n))
    glyph = icon(glyph_name, int(0.28 * n), 0.62, NAVY_BOT + (255,))
    img.alpha_composite(glyph, (int(0.80 * n - glyph.width / 2), int(0.80 * n - glyph.height / 2)))
    return img


def repo_icon(n: int = 512) -> Image.Image:
    """The repository add-on: a package badge."""
    return badged_icon("package_2", n)


def helper_icon(n: int = 512) -> Image.Image:
    """The helper add-on (track choices): a subtitles badge."""
    return badged_icon("subtitles", n)


def main() -> None:
    # Solid and rounded boxes. Use with <texture border="N"> where N = radius.
    save(Image.new("RGBA", (16, 16), WHITE), "common/white.png")
    for r in (4, 6, 8, 12, 16, 24, 32):
        save(rounded(max(64, r * 2 + 8), max(64, r * 2 + 8), r), f"common/box_r{r}.png")
    save(frame(64, 64, 16, 4), "common/frame_r16.png")
    save(frame(64, 64, 32, 3), "common/frame_pill.png")
    save(ellipse(128), "common/circle.png")
    save(ellipse(128, 8), "common/ring.png")
    save(shadow(96, 16, 16), "common/shadow.png")

    # Diffuse masks: white keeps, transparent cuts. Radius scales to 12 px at the usual card widths (236 / 400).
    save(rounded(400, 600, 20), "masks/poster.png")
    save(rounded(640, 360, 19), "masks/landscape.png")
    save(rounded(400, 400, 20), "masks/square.png")
    save(ellipse(400), "masks/circle.png")

    for d in "tblr":
        save(gradient(8, 512, d) if d in "tb" else gradient(512, 8, d), f"common/gradient_{d}.png")

    save(spinner(128), "common/spinner.png")

    # Toggle switch for radio buttons (tinted with colordiffuse).
    img, d = canvas(72, 40)
    d.rounded_rectangle((0, 0, 72 * SS - 1, 40 * SS - 1), 20 * SS, fill=WHITE)
    d.ellipse((38 * SS, 6 * SS, 66 * SS, 34 * SS), fill=(255, 255, 255, 0))
    save(down(img, 72, 40), "toggle/on.png")
    img, d = canvas(72, 40)
    d.rounded_rectangle((2 * SS, 2 * SS, 70 * SS, 38 * SS), 18 * SS, outline=WHITE, width=3 * SS)
    d.ellipse((10 * SS, 10 * SS, 30 * SS, 30 * SS), fill=WHITE)
    save(down(img, 72, 40), "toggle/off.png")
    save(icon("expand_less", 64, 0.9), "arrows/up.png")
    save(icon("expand_more", 64, 0.9), "arrows/down.png")
    save(icon("chevron_left", 64, 0.9), "arrows/left.png")
    save(icon("chevron_right", 64, 0.9), "arrows/right.png")
    save(ellipse(32), "slider/nib.png")
    # Track as tall as the nib, so Kodi scales the nib to the control height; the
    # visible 8 px line sits in the middle.
    img, d = canvas(64, 32)
    d.rounded_rectangle((0, 12 * SS, 64 * SS - 1, 20 * SS - 1), radius=4 * SS, fill=WHITE)
    save(down(img, 64, 32), "slider/bar.png")
    # Screen calibration: corner marker (flipped in XML for bottom-right) and subtitle bar.
    save(icon("north_west", 128, 0.9), "calibration/corner.png")
    save(icon("restart_alt", 128, 0.7), "calibration/reset.png")
    img, d = canvas(800, 64)
    d.rectangle((0, 28 * SS, 800 * SS, 36 * SS), fill=WHITE)
    for x in (0, 792 * SS):
        d.rectangle((x, 8 * SS, x + 8 * SS, 56 * SS), fill=WHITE)
    save(down(img, 800, 64), "calibration/subtitles.png")
    save(pointer(WHITE), "pointer/arrow.png")
    save(pointer(ACCENT), "pointer/click.png")

    for name, glyph in {**DEFAULT_ICONS}.items():
        save(icon(glyph), f"{name}.png")
    for name, glyph in OVERLAYS.items():
        save(icon(glyph, 64, 0.8), f"{name}.png")

    # Add-on artwork (see skin_icon).
    RES.mkdir(exist_ok=True)
    skin_icon().save(RES / "icon.png", optimize=True)
    font_icon().save(CJK_FONTS / "icon.png", optimize=True)
    repo_icon().save(ROOT / "addons" / "repository.aurelia" / "icon.png", optimize=True)
    helper_icon().save(ROOT / "addons" / "script.aurelia.helper" / "resources" / "icon.png", optimize=True)

    fan = Image.new("RGB", (1920, 1080), NAVY_BOT)
    glow = Image.new("RGB", (1920, 1080), NAVY_BOT)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((1100, -300, 2300, 700), fill=(0, 90, 125))
    gd.ellipse((-300, 500, 900, 1500), fill=NAVY_TOP)
    fan = Image.blend(fan, glow.filter(ImageFilter.GaussianBlur(220)), 0.9).convert("RGBA")
    mark, md = canvas(1920, 1080)                       # a faint, large jellyfish on the right
    jellyfish(md, 1440 * SS, 210 * SS, 900 * SS)
    mark = down(mark, 1920, 1080)
    mark.putalpha(mark.getchannel("A").point(lambda v: v * 22 // 100))
    fan.alpha_composite(mark)
    fan = fan.convert("RGB")
    fan.save(RES / "fanart.jpg", quality=88)

    print(f"generated {sum(1 for _ in MEDIA.rglob('*.png'))} textures")


if __name__ == "__main__":
    main()
