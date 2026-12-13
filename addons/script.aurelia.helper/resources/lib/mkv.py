# SPDX-License-Identifier: GPL-3.0-only
"""Read the track list of a Matroska (MKV, WebM) file: each track's type, language,
IETF language tag (zh-Hans, zh-TW, ...) and name ("简体", "繁體", "Commentary").

Kodi's library keeps a track's ISO 639-2 language and drops the rest, so two
Chinese subtitles both read "chi". The names are in the file's Tracks element,
near its start: this reads element headers and skips what it does not need, so
only a few kilobytes are read, also over SMB, NFS or HTTP.
"""
EBML = 0x1A45DFA3
SEGMENT = 0x18538067
SEEKHEAD = 0x114D9B74
SEEK = 0x4DBB
SEEKID = 0x53AB
SEEKPOSITION = 0x53AC
TRACKS = 0x1654AE6B
TRACKENTRY = 0xAE
CLUSTER = 0x1F43B675
TRACKTYPE = 0x83
NAME = 0x536E
LANGUAGE = 0x22B59C
LANGUAGE_IETF = 0x22B59D
CODECID = 0x86
FLAGDEFAULT = 0x88
FLAGFORCED = 0x55AA

KINDS = {1: "video", 2: "audio", 17: "subtitle"}
LIMIT = 64 * 1024 * 1024    # give up past this far into the file
UNKNOWN = -1


class Reader:
    """A file read through a small buffer, so element headers cost no extra reads."""

    def __init__(self, handle):
        self.handle = handle
        self.pos = 0
        self.buf = b""
        self.buf_pos = 0

    def seek(self, pos):
        self.pos = pos

    def read(self, size):
        start = self.pos - self.buf_pos
        if start < 0 or start + size > len(self.buf):
            self.handle.seek(self.pos, 0)
            self.buf = bytes(self.handle.readBytes(max(size, 16384)))
            self.buf_pos = self.pos
            start = 0
        data = self.buf[start:start + size]
        self.pos += len(data)
        return data


def vint(reader, keep_marker):
    first = reader.read(1)
    if not first:
        return None
    byte = first[0]
    length = 1
    mask = 0x80
    while length <= 8 and not byte & mask:
        mask >>= 1
        length += 1
    if length > 8:
        return None
    rest = reader.read(length - 1)
    if len(rest) != length - 1:
        return None
    value = byte if keep_marker else byte & (mask - 1)
    all_ones = not keep_marker and value == mask - 1
    for b in rest:
        value = (value << 8) | b
        all_ones = all_ones and b == 0xFF
    return UNKNOWN if all_ones else value


def header(reader):
    """(id, size, data start) of the element at the reader's position, or None."""
    element = vint(reader, True)
    size = vint(reader, False)
    if element is None or size is None:
        return None
    return element, size, reader.pos


def children(reader, start, size):
    end = start + size if size != UNKNOWN else LIMIT
    reader.seek(start)
    while reader.pos < end:
        found = header(reader)
        if found is None:
            return
        element, length, data = found
        yield element, length, data
        if length == UNKNOWN:
            return
        reader.seek(data + length)


def uint(reader, start, size):
    reader.seek(start)
    return int.from_bytes(reader.read(size), "big") if 0 < size <= 8 else 0


def text(reader, start, size):
    reader.seek(start)
    return reader.read(min(size, 1024)).split(b"\0")[0].decode("utf-8", "replace").strip()


def track(reader, start, size):
    entry = {"kind": "", "language": "eng", "ietf": "", "name": "", "codec": "",
             "default": True, "forced": False}
    for element, length, data in children(reader, start, size):
        if element == TRACKTYPE:
            entry["kind"] = KINDS.get(uint(reader, data, length), "")
        elif element == LANGUAGE:
            entry["language"] = text(reader, data, length)
        elif element == LANGUAGE_IETF:
            entry["ietf"] = text(reader, data, length)
        elif element == NAME:
            entry["name"] = text(reader, data, length)
        elif element == CODECID:
            entry["codec"] = text(reader, data, length)
        elif element == FLAGDEFAULT:
            entry["default"] = bool(uint(reader, data, length))
        elif element == FLAGFORCED:
            entry["forced"] = bool(uint(reader, data, length))
    return entry


def tracks_at(reader, start, size):
    return [track(reader, data, length)
            for element, length, data in children(reader, start, size) if element == TRACKENTRY]


def read_tracks(handle):
    """The file's tracks, in file order, or None if it is no Matroska file."""
    reader = Reader(handle)
    first = header(reader)
    if first is None or first[0] != EBML:
        return None
    reader.seek(first[2] + first[1])
    segment = header(reader)
    if segment is None or segment[0] != SEGMENT:
        return None
    _, segment_size, segment_start = segment
    seek_tracks = None
    for element, length, data in children(reader, segment_start, segment_size):
        if element == TRACKS:
            return tracks_at(reader, data, length)
        if element == SEEKHEAD and seek_tracks is None:
            for seek, seek_length, seek_data in children(reader, data, length):
                if seek != SEEK:
                    continue
                target, position = None, None
                for item, item_length, item_data in children(reader, seek_data, seek_length):
                    if item == SEEKID:
                        reader.seek(item_data)
                        target = int.from_bytes(reader.read(item_length), "big")
                    elif item == SEEKPOSITION:
                        position = uint(reader, item_data, item_length)
                if target == TRACKS and position is not None:
                    seek_tracks = segment_start + position
            reader.seek(data + length)
        if element == CLUSTER or data > LIMIT:
            break
    if seek_tracks is not None:
        reader.seek(seek_tracks)
        found = header(reader)
        if found and found[0] == TRACKS:
            return tracks_at(reader, found[2], found[1])
    return None
