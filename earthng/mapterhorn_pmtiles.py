"""Read individual raster tiles from a release-pinned Mapterhorn PMTiles v3 archive.

The caller MUST supply an ETag obtained from a trusted release binding. We deliberately do
not treat an archive's size, MD5 catalogue entry, or matching header as proof that a mirror
copy is the pinned release. Every range request is conditional (If-Match), and every response
is checked before bytes are accepted.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path
from functools import lru_cache
import re
import struct
import tempfile
import zlib
import urllib.error
import urllib.request
from urllib.parse import urlparse

MIRRORS = (
    "https://data.source.coop/mapterhorn/mapterhorn/{name}",
    "https://download.mapterhorn.com/{name}",
)
USER_AGENT = "EarthNG-Plus/NextGen-Terrain (+https://github.com/YoonYoonov/earthng-plus)"
HEADER_BYTES = 127
HEAD_BYTES = 16384
MAX_RANGE_BYTES = 16 * 1024 * 1024
MAX_DIRECTORY_BYTES = 16 * 1024 * 1024
MAX_DIRECTORY_ENTRIES = 1_000_000
MAX_TILE_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 4
PMT_COMPRESSION_NONE = 1
PMT_COMPRESSION_GZIP = 2
PMT_TILE_COMPRESSION_NONE = 1
PMT_TILE_TYPE_WEBP = 4
_STRONG_ETAG = re.compile(r'"[!#-~]{0,126}"\Z')


def _atomic_write(path: Path, data: bytes):
    """Atomically publish cache bytes using a unique same-directory temporary file.

    Multiple tile workers may populate the same archive header/root/leaf cache concurrently.
    PID-only temporary names collide between threads in the same process.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".part", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


class ArchiveUnavailable(OSError):
    """No mirror can serve a range for this release."""


class ArchiveMismatch(OSError):
    """A mirror did not prove that it serves the requested pinned archive."""


def _varint(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while True:
        if pos >= len(data) or shift >= 70:
            raise ValueError("truncated or overlong PMTiles varint")
        byte = data[pos]
        pos += 1
        if shift < 64:
            value |= (byte & 0x7f) << shift
        if byte < 0x80:
            return value, pos
        shift += 7


def _decompress_directory(data: bytes, compression: int) -> bytes:
    if compression == PMT_COMPRESSION_NONE:
        result = data
    elif compression == PMT_COMPRESSION_GZIP:
        try:
            decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            result = decoder.decompress(data, MAX_DIRECTORY_BYTES + 1)
            if len(result) <= MAX_DIRECTORY_BYTES:
                result += decoder.flush(MAX_DIRECTORY_BYTES + 1 - len(result))
            if len(result) > MAX_DIRECTORY_BYTES or not decoder.eof or decoder.unused_data:
                raise ValueError("gzip directory exceeds limit, is truncated, or has trailing data")
        except zlib.error as exc:
            raise ValueError(f"invalid gzip PMTiles directory: {exc}") from None
    else:
        raise ValueError(f"unsupported PMTiles internal compression: {compression}")
    if len(result) > MAX_DIRECTORY_BYTES:
        raise ValueError("decompressed PMTiles directory exceeds safety limit")
    return result


def parse_header(data: bytes, expected_size: int | None = None) -> dict:
    if len(data) < HEADER_BYTES or data[:7] != b"PMTiles" or data[7] != 3:
        raise ValueError("not a PMTiles v3 archive")
    u64 = lambda offset: struct.unpack_from("<Q", data, offset)[0]
    h = {
        "root_offset": u64(8), "root_length": u64(16),
        "metadata_offset": u64(24), "metadata_length": u64(32),
        "leaf_offset": u64(40), "leaf_length": u64(48),
        "tile_offset": u64(56), "tile_length": u64(64),
        "addressed_tiles": u64(72), "tile_entries": u64(80), "tile_contents": u64(88),
        "clustered": data[96], "internal_compression": data[97],
        "tile_compression": data[98], "tile_type": data[99],
        "min_zoom": data[100], "max_zoom": data[101],
    }
    if h["clustered"] not in (0, 1):
        raise ValueError("invalid PMTiles clustered flag")
    if h["min_zoom"] < 6 or h["max_zoom"] > 30 or h["min_zoom"] > h["max_zoom"]:
        raise ValueError("invalid PMTiles zoom range")
    if h["root_length"] <= 0 or h["root_length"] > MAX_DIRECTORY_BYTES:
        raise ValueError("invalid PMTiles root directory length")
    if h["root_offset"] < HEADER_BYTES:
        raise ValueError("PMTiles root directory overlaps its header")
    sections = (
        (h["root_offset"], h["root_length"]),
        (h["metadata_offset"], h["metadata_length"]),
        (h["leaf_offset"], h["leaf_length"]),
        (h["tile_offset"], h["tile_length"]),
    )
    for offset, length in sections:
        if offset > (1 << 63) or length > (1 << 63) or offset + length > (1 << 63):
            raise ValueError("PMTiles section offset overflow")
        if expected_size is not None and offset + length > expected_size:
            raise ValueError("PMTiles section extends beyond archive size")
    return h


@lru_cache(maxsize=16)
def parse_directory(data: bytes, compression: int) -> list[tuple[int, int, int, int]]:
    raw = _decompress_directory(data, compression)
    count, pos = _varint(raw, 0)
    if count <= 0 or count > MAX_DIRECTORY_ENTRIES or count > len(raw):
        raise ValueError("invalid PMTiles directory entry count")
    ids = []
    last = 0
    for _ in range(count):
        delta, pos = _varint(raw, pos)
        last += delta
        if last > (1 << 63) - 1:
            raise ValueError("PMTiles tile ID overflow")
        ids.append(last)
    runs = []
    lengths = []
    offsets = []
    for target in (runs, lengths, offsets):
        for _ in range(count):
            value, pos = _varint(raw, pos)
            target.append(value)
    entries = []
    previous_end = 0
    for i, (tile_id, run, length, encoded_offset) in enumerate(zip(ids, runs, lengths, offsets)):
        if length <= 0:
            raise ValueError("zero-length PMTiles directory entry")
        offset = previous_end if encoded_offset == 0 and i > 0 else encoded_offset - 1
        if encoded_offset == 0 and i == 0:
            raise ValueError("invalid first PMTiles directory offset")
        if offset < 0 or offset + length > (1 << 63):
            raise ValueError("PMTiles directory entry offset overflow")
        entries.append((tile_id, offset, length, run))
        previous_end = offset + length
    if pos != len(raw):
        # The spec does not permit trailing bytes in the decoded directory.
        raise ValueError("unexpected trailing bytes in PMTiles directory")
    if any(entries[i][0] >= entries[i + 1][0] for i in range(len(entries) - 1)):
        raise ValueError("PMTiles directory tile IDs are not strictly increasing")
    return entries


def find_entry(entries: list[tuple[int, int, int, int]], tile_id: int):
    lo, hi = 0, len(entries) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if tile_id < entries[mid][0]:
            hi = mid - 1
        elif tile_id > entries[mid][0]:
            lo = mid + 1
        else:
            return entries[mid]
    if hi >= 0:
        entry = entries[hi]
        if entry[3] == 0 or tile_id - entry[0] < entry[3]:
            return entry
    return None


def tile_id(z: int, x: int, y: int) -> int:
    if type(z) is not int or not 0 <= z <= 30:
        raise ValueError("invalid tile zoom")
    limit = 1 << z
    if type(x) is not int or type(y) is not int or not (0 <= x < limit and 0 <= y < limit):
        raise ValueError("tile coordinates outside zoom")
    distance = 0
    tx, ty = x, y
    scale = limit >> 1
    while scale:
        rx = 1 if tx & scale else 0
        ry = 1 if ty & scale else 0
        distance += scale * scale * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                tx = scale - 1 - tx
                ty = scale - 1 - ty
            tx, ty = ty, tx
        scale >>= 1
    return ((1 << (2 * z)) - 1) // 3 + distance


def _content_range(value: str, start: int, end: int, size: int):
    match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", value.strip())
    if not match:
        raise ArchiveMismatch("missing or malformed Content-Range")
    a, b, total = map(int, match.groups())
    if (a, b, total) != (start, end - 1, size):
        raise ArchiveMismatch("Content-Range does not match the requested pinned archive range")


class RangeArchive:
    """A single PMTiles archive pinned by an externally verified strong ETag."""

    def __init__(self, name: str, size: int, md5: str, etags: dict | str,
                 cache, mirrors=MIRRORS, timeout=30):
        if not re.fullmatch(r"6-[0-9]+-[0-9]+\.pmtiles", name):
            raise ValueError("invalid regional archive name")
        if type(size) is not int or size <= HEAD_BYTES:
            raise ValueError("invalid regional archive size")
        if not re.fullmatch(r"[0-9a-f]{32}", md5):
            raise ValueError("invalid regional archive MD5")
        if isinstance(etags, str):
            etags = {urlparse(template.format(name=name)).hostname: etags for template in mirrors}
        if not isinstance(etags, dict) or not etags or any(
                host not in ("data.source.coop", "download.mapterhorn.com")
                or not isinstance(tag, str) or not _STRONG_ETAG.fullmatch(tag)
                for host, tag in etags.items()):
            raise ValueError("strong release-bound ETags are required for at least one trusted mirror")
        self.name, self.size, self.md5 = name, size, md5
        self.etags = dict(etags)
        self.cache = Path(cache) / "terrain" / "mapterhorn" / "archives" / md5
        self.cache.mkdir(parents=True, exist_ok=True)
        self.mirrors, self.timeout = tuple(mirrors), timeout
        self.head_path = self.cache / "head.bin"
        self.root_path = self.cache / "root.bin"
        self.header = None
        self._head_bytes = None
        self._root_bytes = None

    def _range(self, start: int, end: int) -> bytes:
        if not (0 <= start < end <= self.size) or end - start > max(MAX_RANGE_BYTES, HEAD_BYTES):
            raise ValueError("invalid or oversized PMTiles range")
        last_error = None
        for template in self.mirrors:
            url = template.format(name=self.name)
            etag = self.etags.get(urlparse(url).hostname)
            if etag is None:
                continue
            request = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Range": f"bytes={start}-{end - 1}",
                "If-Match": etag,
                "Accept-Encoding": "identity",
            })
            try:
                with urllib.request.urlopen(request, timeout=self.timeout,
                                           context=__import__("tls").context()) as response:
                    if response.status != 206:
                        raise ArchiveMismatch(f"HTTP {response.status}, expected 206")
                    if response.headers.get("ETag", "").strip() != etag:
                        raise ArchiveMismatch("mirror ETag differs from the release binding")
                    _content_range(response.headers.get("Content-Range", ""), start, end, self.size)
                    body = response.read(end - start + 1)
                    if len(body) != end - start:
                        raise ArchiveMismatch("short or oversized HTTP range response")
                    return body
            except urllib.error.HTTPError as exc:
                if exc.code == 412:
                    last_error = ArchiveMismatch("mirror rejected the release-bound If-Match")
                else:
                    last_error = OSError(f"archive HTTP {exc.code}: {url}")
            except (OSError, ValueError) as exc:
                last_error = exc
        raise ArchiveUnavailable(f"no mirror supplied a verified range for {self.name}: {last_error}")

    def _head(self):
        if self.head_path.is_file():
            body = self.head_path.read_bytes()
            if len(body) == min(HEAD_BYTES, self.size):
                return body
        body = self._range(0, min(HEAD_BYTES, self.size))
        if len(body) < HEADER_BYTES:
            raise ArchiveMismatch("archive header is truncated")
        parse_header(body, self.size)
        _atomic_write(self.head_path, body)
        return body

    def read_tile(self, z: int, x: int, y: int) -> bytes | None:
        if self.header is None:
            head = self._head()
            self.header = parse_header(head, self.size)
            self._head_bytes = head
            h = self.header
            start, end = h["root_offset"], h["root_offset"] + h["root_length"]
            if end <= len(head):
                self._root_bytes = head[start:end]
            elif self.root_path.is_file() and self.root_path.stat().st_size == h["root_length"]:
                self._root_bytes = self.root_path.read_bytes()
            else:
                self._root_bytes = self._range(start, end)
                _atomic_write(self.root_path, self._root_bytes)
        h = self.header
        if h["internal_compression"] not in (PMT_COMPRESSION_NONE, PMT_COMPRESSION_GZIP):
            raise ArchiveMismatch(f"unsupported PMTiles internal compression {h['internal_compression']}")
        if h["tile_compression"] != PMT_TILE_COMPRESSION_NONE or h["tile_type"] != PMT_TILE_TYPE_WEBP:
            raise ArchiveMismatch(f"unexpected regional tile encoding: compression={h['tile_compression']} type={h['tile_type']}")
        if z < h["min_zoom"] or z > h["max_zoom"]:
            return None
        target = tile_id(z, x, y)
        entries = parse_directory(self._root_bytes, h["internal_compression"])
        for depth in range(MAX_DEPTH):
            entry = find_entry(entries, target)
            if entry is None:
                return None
            _, offset, length, run = entry
            if run != 0:
                if target >= entry[0] + run:
                    return None
                if length > MAX_TILE_BYTES:
                    raise ArchiveMismatch("tile blob exceeds safety limit")
                start = h["tile_offset"] + offset
                end = start + length
                if end > h["tile_offset"] + h["tile_length"]:
                    raise ArchiveMismatch("tile blob points outside PMTiles tile section")
                return self._range(start, end)
            if length > MAX_DIRECTORY_BYTES:
                raise ArchiveMismatch("leaf directory exceeds safety limit")
            start = h["leaf_offset"] + offset
            end = start + length
            if end > h["leaf_offset"] + h["leaf_length"]:
                raise ArchiveMismatch("leaf directory points outside PMTiles leaf section")
            leaf_path = self.cache / "leaf" / f"{offset}_{length}.bin"
            if leaf_path.is_file() and leaf_path.stat().st_size == length:
                leaf_bytes = leaf_path.read_bytes()
            else:
                leaf_bytes = self._range(start, end)
                _atomic_write(leaf_path, leaf_bytes)
            entries = parse_directory(leaf_bytes, h["internal_compression"])
        raise ArchiveMismatch("PMTiles directory nesting exceeds supported depth")


def open_catalog_archive(archive: dict, cache, bindings: dict | None = None) -> RangeArchive:
    """Create a reader using only ETags bound to this exact catalogue archive entry."""
    from mapterhorn_coverage import binding_etags
    tags = binding_etags(archive, bindings)
    return RangeArchive(archive["name"], archive["size"], archive["md5"], tags, cache)
