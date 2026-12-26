"""Pinned Mapterhorn z12 source-class map.

The map is build-time metadata only. It is not copied into game packs and does not
classify regional PMTiles tiles. Unknown/possible-DTM classes are never treated as DSM.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import ssl
import tempfile
import urllib.request

RELEASE = "0.0.13"
URL = "https://raw.githubusercontent.com/TecnaGamer/BeamNG.Earth/8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b/server/data/class12.bin"
NOTICE_URL = "https://raw.githubusercontent.com/TecnaGamer/BeamNG.Earth/8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b/server/data/class12.NOTICE.md"
SHA256 = "13d9af370da8bbb0fa800ef391134166e7c4c110f22cdfce0b975c1360c498a1"
REGISTRY_SHA256 = "820b664450c80c40293e1ce7a33a2d15fe347bf670282d7ebe9dbea79883c3a3"
COVERAGE_INDEX_SHA256 = "b21777a5dd56af562fae1bc9fc965dd87f8b9aea081f16ee92e8849ea4163061"
TILE_COUNT = 1 << 12
RAW_SIZE = TILE_COUNT * TILE_COUNT // 4
MAX_COMPRESSED_BYTES = 4 * 1024 * 1024

SEA = 0
GLO30_DSM = 1
CONFIRMED_DTM = 2
POSSIBLE_DTM = 3

_NAMES = {
    SEA: "sea_or_unknown",
    GLO30_DSM: "glo30_dsm",
    CONFIRMED_DTM: "confirmed_dtm",
    POSSIBLE_DTM: "possible_dtm",
}


def _decode_pinned_zstd(data: bytes) -> bytes:
    """Decode the deliberately simple raw/RLE Zstandard frame used by class12.bin.

    This accepts only the exact single-segment frame profile documented by the
    upstream class-map encoder. Compressed blocks, dictionaries, checksums and
    alternate frame descriptors fail closed rather than requiring a native codec.
    """
    if len(data) < 9 or data[:4] != bytes.fromhex("28b52ffd") or data[4] != 0xA0:
        raise ValueError("unsupported Mapterhorn class12 Zstandard frame")
    expected = int.from_bytes(data[5:9], "little")
    if expected != RAW_SIZE:
        raise ValueError(f"class12 decompressed size is {expected}, expected {RAW_SIZE}")

    offset = 9
    output = bytearray()
    last = False
    while not last:
        if offset + 3 > len(data):
            raise ValueError("truncated class12 Zstandard block header")
        header = int.from_bytes(data[offset:offset + 3], "little")
        offset += 3
        last = bool(header & 1)
        block_type = (header >> 1) & 3
        size = header >> 3
        if size > 128 * 1024 or len(output) + size > expected:
            raise ValueError("class12 Zstandard block exceeds bounds")
        if block_type == 0:  # raw block
            end = offset + size
            if end > len(data):
                raise ValueError("truncated class12 raw block")
            output.extend(data[offset:end])
            offset = end
        elif block_type == 1:  # RLE block
            if offset >= len(data):
                raise ValueError("truncated class12 RLE block")
            output.extend(data[offset:offset + 1] * size)
            offset += 1
        else:
            raise ValueError("class12 contains an unsupported compressed/reserved block")

    if offset != len(data) or len(output) != expected:
        raise ValueError("class12 frame has trailing bytes or an invalid output length")
    return bytes(output)


class ClassMap:
    """Decoded 4096×4096 z12 map; each tile class occupies two row-major bits."""

    __slots__ = ("_data",)

    def __init__(self, data: bytes):
        if len(data) != RAW_SIZE:
            raise ValueError(f"class12 map has {len(data)} bytes, expected {RAW_SIZE}")
        self._data = data

    def tile_class(self, zoom: int, x: int, y: int) -> str | None:
        """Return a class only for global z12 tiles; regional zooms remain unknown."""
        if zoom != 12:
            return None
        if not (0 <= x < TILE_COUNT and 0 <= y < TILE_COUNT):
            raise ValueError(f"tile coordinate outside z12: {x}/{y}")
        index = y * TILE_COUNT + x
        value = (self._data[index >> 2] >> ((index & 3) * 2)) & 3
        return _NAMES[value]

    def is_known_global_dsm(self, zoom: int, x: int, y: int) -> bool:
        return self.tile_class(zoom, x, y) == "glo30_dsm"


def _cache_path(cache) -> Path:
    return Path(cache) / "terrain" / "mapterhorn" / RELEASE / "class12.bin"


def load(cache, refresh: bool = False) -> ClassMap:
    """Load the pinned upstream class map, validating SHA-256 before decoding."""
    path = _cache_path(cache)
    payload = None
    if path.is_file() and not refresh:
        try:
            candidate = path.read_bytes()
            if hashlib.sha256(candidate).hexdigest() == SHA256:
                payload = candidate
        except OSError:
            pass

    if payload is None:
        request = urllib.request.Request(URL, headers={
            "User-Agent": "EarthNG-Plus/NextGen-Terrain",
            "Accept": "application/octet-stream",
        })
        with urllib.request.urlopen(request, timeout=30, context=ssl.create_default_context()) as response:
            if response.status != 200:
                raise OSError(f"Mapterhorn class12 HTTP {response.status}")
            payload = response.read(MAX_COMPRESSED_BYTES + 1)
        if len(payload) > MAX_COMPRESSED_BYTES:
            raise ValueError("Mapterhorn class12 exceeds compressed size limit")
        digest = hashlib.sha256(payload).hexdigest()
        if digest != SHA256:
            raise ValueError(f"Mapterhorn class12 SHA-256 mismatch: {digest}")

        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".part", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, path)
        finally:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass

    return ClassMap(_decode_pinned_zstd(payload))


def source_class(cache, zoom: int, x: int, y: int) -> str | None:
    """Convenience lookup. Returns None for all regional tiles by design."""
    return load(cache).tile_class(zoom, x, y)
