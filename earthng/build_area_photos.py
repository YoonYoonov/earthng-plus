"""Cache georeferenced Sentinel-2 RGB sheets for a Map Builder selection.

Only the builder uses the WMS. Packs contain mipmapped DXT sheets and an index, so all
map views in the game remain offline.

The sheets are a pyramid (levels): the finest level the budget of FINE sheets allows (a town at
10 m a pixel, Ukraine at 100 m), and under it coarser levels two zooms apart down to a handful of
sheets, so a wide view draws a few small textures and a close one only the fine sheets under it
(planetMap.lua drawPhotos: a sheet shows between its minZoom and maxZoom and the finer level
comes in over it). Until 24.11 a selection had one level of at most 64 sheets: a country was
300 m a pixel, a blur at any zoom a driver looks at.

Only the finest level is fetched. A coarser sheet is put together here from the sixteen under
it: the service mosaics its 10 m source for every request, and a sheet a thousand kilometres
wide timed out (Ukraine's zoom 5, 24.11).

An existing pack gets its imagery as a second ZIP that installs beside it (the same paths in the
game's file system), without rebuilding the pack:

    python earthng/build_area_photos.py --pack earthng_ukraine.zip --out out/photos
"""
import io
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image
from map_photo_codec import save_photo
import tls

SERVICE = 'https://titiler.terrascope.be/wms'
LAYER = 'esa-worldcover-s2rgbnir-10m-2021-v2_tcc'
CREDIT = 'ESA WorldCover 2021 / Copernicus Sentinel-2'
ATTRIBUTION = ('© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data '
               '(2021) processed by ESA WorldCover consortium')
EOX_TILE = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'
EOX_CREDIT = ('EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH '
              '(Contains modified Copernicus Sentinel data 2016)')
ORIGIN = math.pi * 6378137
SIZE, ZOOM = 512, 13
FINE = 520           # sheets of the finest level at most
MAX_SHEETS = 600     # of the whole pyramid
STEP = 2             # zooms between two levels: a sheet of one covers 16 of the next
FLOOR = 6            # a sheet shows from this zoom at the least (the planet's own picture ends there)
# The service is a public one and says when it has had enough (HTTP 429 after ~350 sheets asked
# four at a time, 24.11): one request at a time with a pause, and a 429 or 503 is waited out as
# long as its Retry-After says (WAIT at most, RETRIES times) before the build gives the sheet up.
# A passing fault (HTTP 500, 502, 504, a dropped connection, a read that timed out) is asked again
# after a short wait (SHORT, 2 SHORT, ...): until issue #50 it failed the sheet at once, and three
# such sheets anywhere in a country stopped its imagery. The build gives up after GIVE_UP sheets
# failed in a row. What was fetched stays in the cache, so the next run only asks for the rest.
WORKERS = 1          # sheets asked for at once
PAUSE = .6           # s between two requests
WAIT, RETRIES = 120, 3
BUSY, FLAKY = (429, 503), (500, 502, 504)
SHORT = 5            # s, the first wait after a passing fault
GIVE_UP = 3          # sheets failed in a row
# The composite is surface reflectance: true to the ground and dark as a map (a forest is 25 of
# 255, a field 70), names and roads sink in it. A sheet is lifted before it is saved: gamma, gain,
# saturation (Kyiv oblast side by side, 24.11: .70 / 1.15 / 1.2 reads, .60 / 1.2 / 1.3 washes out).
TONE = (.70, 1.15, 1.2)
# the cache: sheets as the service gave them (until 24.11 a pack carried these) and the toned ones
RAW, TONED = 'worldcover-2021-v2', 'worldcover-2021-v2-tone1'


def mercator(lon, lat):
    lat = max(-85.05112878, min(85.05112878, lat))
    return (lon + 180) / 360, max(0, min(1, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2))


def _valid(box):
    w, s, e, n = box
    if not all(math.isfinite(v) for v in box) or not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        raise ValueError('invalid imagery bounds')


def _level(z, boxes):
    """The sheets of zoom z that touch any of the boxes, in reading order."""
    scale, found = 2 ** z, set()
    for w, s, e, n in boxes:
        x0, y0 = mercator(w, n)
        x1, y1 = mercator(e, s)
        a, b = max(0, math.floor(x0 * scale)), max(0, math.floor(y0 * scale))
        c, d = min(scale - 1, math.ceil(x1 * scale) - 1), min(scale - 1, math.ceil(y1 * scale) - 1)
        if (c - a + 1) * (d - b + 1) > 4 * MAX_SHEETS:
            return None       # far too many: not worth listing
        found.update((x, y) for y in range(b, d + 1) for x in range(a, c + 1))
    return sorted(found, key=lambda t: (t[1], t[0]))


def levels(box, coverage=None):
    """The pyramid of a selection, coarsest first: [(zoom, [(x, y), ...]), ...]. coverage: the
    boxes the pack really covers inside its bounds (a sheet over none of them is not fetched)."""
    _valid(box)
    boxes = [box]
    if coverage:
        for c in coverage:
            _valid(c)
        boxes = [list(c) for c in coverage]
    fine = None
    for z in range(ZOOM, -1, -1):
        sheets = _level(z, boxes)
        if sheets is not None and len(sheets) <= FINE:
            fine = (z, sheets)
            break
    out = [fine]
    # coarser levels while they still save a wide view anything, and not past the zoom the
    # planet's own picture takes over at (a sheet of zoom z is whole at view zoom z + 1)
    while len(out[0][1]) > 4 and out[0][0] - STEP >= FLOOR - 1:
        z = out[0][0] - STEP
        out.insert(0, (z, _level(z, boxes)))
    return out


def plan(box, coverage=None):
    """Fixed Web Mercator sheets of every level, at most MAX_SHEETS for any valid selection."""
    return [(z, x, y) for z, sheets in levels(box, coverage) for x, y in sheets]


def zooms(box, coverage=None):
    """zoom of a level -> (minZoom, maxZoom) its sheets show at: the coarsest from FLOOR, each up
    to the zoom before the next level's, the finest to the end."""
    pyramid = [z for z, _ in levels(box, coverage)]
    out = {}
    for k, z in enumerate(pyramid):
        low = FLOOR if k == 0 else max(FLOOR, z)
        high = 18 if k == len(pyramid) - 1 else max(low, max(FLOOR, pyramid[k + 1]) - 1)
        out[z] = (low, high)
    return out


def request_url(z, x, y):
    step = 2 * ORIGIN / 2 ** z
    left, top = -ORIGIN + x * step, ORIGIN - y * step
    params = dict(service='WMS', version='1.3.0', request='GetMap', layers=LAYER,
                  styles='', crs='EPSG:3857', bbox=','.join(map(str, (left, top - step, left + step, top))),
                  width=SIZE, height=SIZE, format='image/png', transparent='TRUE', time='2021-01-01')
    return SERVICE + '?' + urlencode(params)


def _fetch_terrascope(z, x, y, sleep=None):
    import http.client
    import ssl
    import time
    from urllib.error import HTTPError, URLError
    sleep = sleep or time.sleep
    request = Request(request_url(z, x, y), headers={'User-Agent': 'EarthNG MapBuilder (offline map imagery)'})
    for attempt in range(RETRIES + 1):
        try:
            with urlopen(request, timeout=40, context=tls.context()) as response:
                data = response.read(12 * 1024 * 1024 + 1)
            break
        except HTTPError as exc:
            if exc.code not in BUSY + FLAKY or attempt == RETRIES:
                raise
            if exc.code in FLAKY:
                sleep(SHORT * (attempt + 1))
                continue
            try:
                asked = float(exc.headers.get('Retry-After') or 0)
            except (TypeError, ValueError):
                asked = 0
            sleep(min(WAIT, max(asked, 15 * (attempt + 1))))
        except (URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            # a certificate the builder does not trust stays untrusted however often it is asked
            if isinstance(getattr(exc, 'reason', None), ssl.SSLError) or attempt == RETRIES:
                if isinstance(exc, OSError):
                    raise
                raise OSError(f'imagery response broken off ({exc!r})') from exc
            sleep(SHORT * (attempt + 1))
    sleep(PAUSE)
    if len(data) > 12 * 1024 * 1024:
        raise ValueError('imagery response too large')
    with Image.open(io.BytesIO(data)) as source:
        if source.size != (SIZE, SIZE):
            raise ValueError('unexpected imagery dimensions')
        image = source.convert('RGBA')
        image.load()
    return image



def _fetch_eox_tile(url, sleep=None):
    """Fetch one public EOX 2016 XYZ tile (256 px, Web Mercator), with the builder's retry policy."""
    import http.client
    import ssl
    import time
    from urllib.error import HTTPError, URLError
    sleep = sleep or time.sleep
    request = Request(url, headers={'User-Agent': 'EarthNG MapBuilder (offline map imagery)'})
    for attempt in range(RETRIES + 1):
        try:
            with urlopen(request, timeout=40, context=tls.context()) as response:
                data = response.read(4 * 1024 * 1024 + 1)
            break
        except HTTPError as exc:
            if exc.code not in BUSY + FLAKY or attempt == RETRIES:
                raise
            if exc.code in FLAKY:
                sleep(SHORT * (attempt + 1))
                continue
            try:
                asked = float(exc.headers.get('Retry-After') or 0)
            except (TypeError, ValueError):
                asked = 0
            sleep(min(WAIT, max(asked, 15 * (attempt + 1))))
        except (URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            if isinstance(getattr(exc, 'reason', None), ssl.SSLError) or attempt == RETRIES:
                if isinstance(exc, OSError):
                    raise
                raise OSError(f'EOX imagery response broken off ({exc!r})') from exc
            sleep(SHORT * (attempt + 1))
    sleep(PAUSE)
    if len(data) > 4 * 1024 * 1024:
        raise ValueError('EOX imagery response too large')
    with Image.open(io.BytesIO(data)) as source:
        if source.size != (256, 256):
            raise ValueError(f'unexpected EOX tile dimensions: {source.size}')
        image = source.convert('RGB')
        image.load()
    return image


def fetch_eox(z, x, y, sleep=None):
    """Build one 512 px EarthNG sheet from the four 256 px EOX children at z+1."""
    if z < 0 or z + 1 > 14:
        raise ValueError(f'EOX zoom outside its supported range: {z}')
    canvas = Image.new('RGB', (SIZE, SIZE))
    for dy in range(2):
        for dx in range(2):
            url = EOX_TILE.format(z=z + 1, x=x * 2 + dx, y=y * 2 + dy)
            tile = _fetch_eox_tile(url, sleep)
            canvas.paste(tile, (dx * 256, dy * 256))
    return canvas.convert('RGBA')


def fetch_with_source(z, x, y, sleep=None):
    """Prefer the retrying Terrascope WMS; use the openly licensed EOX 2016 mosaic on failure."""
    try:
        return _fetch_terrascope(z, x, y, sleep), CREDIT
    except (OSError, ValueError) as primary:
        try:
            return fetch_eox(z, x, y, sleep), EOX_CREDIT
        except (OSError, ValueError) as fallback:
            raise OSError(f'primary imagery unavailable ({primary}); EOX fallback unavailable ({fallback})') from fallback


def fetch(z, x, y, sleep=None):
    """Compatibility wrapper returning only the image, regardless of which source supplied it."""
    return fetch_with_source(z, x, y, sleep)[0]


def tone(image):
    """The sheet lifted for a map (TONE); its alpha stays."""
    from PIL import ImageEnhance
    gamma, gain, saturation = TONE
    lut = [min(255, round(255 * (i / 255) ** gamma * gain)) for i in range(256)]
    rgba = image.convert('RGBA')
    out = ImageEnhance.Color(rgba.convert('RGB').point(lut * 3)).enhance(saturation).convert('RGBA')
    out.putalpha(rgba.getchannel('A'))
    return out


def _obtain(cache, z, x, y):
    """Return the cached sheet and its source credit; keep primary and fallback caches separate."""
    primary_name = f's2-{z}-{x}-{y}.dds'
    eox_name = f'eox-{z}-{x}-{y}.dds'
    primary_path, eox_path = cache / primary_name, cache / eox_name
    name, path, credit = primary_name, primary_path, CREDIT
    try:
        if primary_path.is_file():
            pass
        elif eox_path.is_file():
            name, path, credit = eox_name, eox_path, EOX_CREDIT
        else:
            raw = cache.parent / RAW / primary_name
            if raw.is_file():
                with Image.open(raw) as kept:
                    image = kept.convert('RGBA')
            else:
                image, credit = fetch_with_source(z, x, y)
                if credit == EOX_CREDIT:
                    name, path = eox_name, eox_path
            if not image.convert('RGBA').getchannel('A').getbbox() and name == primary_name:
                image = fetch_eox(z, x, y)
                name, path, credit = eox_name, eox_path, EOX_CREDIT
            tmp = path.with_suffix(f'.{x}-{y}.tmp')
            save_photo(tone(image), tmp)
            tmp.replace(path)
        with Image.open(path) as cached:
            if cached.size != (SIZE, SIZE):
                raise ValueError('invalid cached imagery dimensions')
            empty = not cached.convert('RGBA').getchannel('A').getbbox()
        if empty:
            if name == primary_name:
                path.unlink(missing_ok=True)
                image = fetch_eox(z, x, y)
                name, path, credit = eox_name, eox_path, EOX_CREDIT
                tmp = path.with_suffix(f'.{x}-{y}.tmp')
                save_photo(tone(image), tmp)
                tmp.replace(path)
                with Image.open(path) as check:
                    if not check.convert('RGBA').getchannel('A').getbbox():
                        return None, credit
            else:
                return None, credit
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        raise
    return name, credit


def _compose(cache, key, z, x, y, names, credits):
    """Compose a coarse sheet and retain every source attribution used by its children."""
    side = 2 ** STEP
    canvas, any_child, used_credits = Image.new('RGBA', (SIZE * side, SIZE * side), (0, 0, 0, 0)), False, []
    for j in range(side):
        for i in range(side):
            child_key = (z + STEP, x * side + i, y * side + j)
            child = names.get(child_key)
            if child:
                with Image.open(cache / child) as image:
                    canvas.paste(image.convert('RGBA'), (i * SIZE, j * SIZE))
                any_child = True
                credit = credits.get(child_key, CREDIT)
                if credit not in used_credits:
                    used_credits.append(credit)
    if not any_child:
        return None, None
    name = f'c{key}-{z}-{x}-{y}.dds'
    tmp = (cache / name).with_suffix('.tmp')
    save_photo(canvas.resize((SIZE, SIZE), Image.Resampling.BOX), tmp)
    tmp.replace(cache / name)
    return name, ' / '.join(used_credits) if used_credits else CREDIT


def build(box, cache, emit=print, cancel=None, coverage=None):
    """Prepare the selection's photo index. Reuse each completed tile on retry.

    Service failure keeps already completed imagery and leaves the chart available;
    the next build retries missing sheets. GIVE_UP sheets failed in a row stop the fetching.
    Cancellation always stops the export.
    """
    from concurrent.futures import ThreadPoolExecutor
    cache = Path(cache) / TONED
    cache.mkdir(parents=True, exist_ok=True)
    import hashlib
    key = hashlib.sha256(json.dumps([box, coverage]).encode()).hexdigest()[:16]
    pyramid = levels(box, coverage)
    shown = zooms(box, coverage)
    # the finest level is fetched, the others are put together from it
    tasks = [(pyramid[-1][0], x, y) for x, y in pyramid[-1][1]]
    emit(f'Map imagery: {len(tasks)} offline sheets, {len(pyramid)} levels (Terrascope WMS, EOX 2016 fallback)')
    names, credits, failed, answered, at = {}, {}, 0, False, 0

    def stopped():
        return cancel is not None and cancel.is_set()

    def one(task):
        if stopped():
            raise InterruptedError('build stopped')
        return _obtain(cache, *task)

    with ThreadPoolExecutor(WORKERS) as pool:
        while at < len(tasks) and failed < GIVE_UP:
            if stopped():
                raise InterruptedError('build stopped')
            # one at a time until the service has answered: an unavailable service must not
            # delay a whole country by dozens of timeouts
            batch = tasks[at:at + (WORKERS if answered else 1)]
            at += len(batch)
            for task, job in [(task, pool.submit(one, task)) for task in batch]:
                try:
                    names[task], credits[task] = job.result()
                    answered, failed = True, 0
                except InterruptedError:
                    raise
                except (OSError, ValueError) as exc:
                    failed += 1
                    emit(f'Map imagery: s2-{task[0]}-{task[1]}-{task[2]} unavailable ({exc}); keeping the chart there')
            if at % 80 < len(batch) and at < len(tasks):
                emit(f'Map imagery: {at} of {len(tasks)} sheets')
    if failed >= GIVE_UP and at < len(tasks):
        emit(f'Map imagery: {GIVE_UP} sheets in a row unavailable; the other {len(tasks) - at} keep the chart '
             'until the next build')
    if stopped():
        raise InterruptedError('build stopped')
    for z, tiles in reversed(pyramid[:-1]):
        for x, y in tiles:
            names[(z, x, y)], credits[(z, x, y)] = _compose(cache, key, z, x, y, names, credits)
    sheets = []
    for z, tiles in pyramid:
        for x, y in tiles:
            name = names.get((z, x, y))
            if name:
                scale = 2 ** z
                low, high = shown[z]
                sheets.append(dict(file=name, box=[x / scale, y / scale, (x + 1) / scale, (y + 1) / scale],
                                   minZoom=low, maxZoom=high, credit=credits.get((z, x, y), CREDIT)))
    # A per-selection index avoids including unrelated cached tiles in a new pack.
    target = cache / ('selection-' + key + '.json')
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps(sheets, separators=(',', ':')), encoding='utf8')
    tmp.replace(target)
    return target


def write_archive(archive, index, prefix):
    import zipfile
    index = Path(index)
    sheets = json.loads(index.read_text(encoding='utf8'))
    archive.writestr(prefix + '/index.json', json.dumps(sheets, separators=(',', ':')),
                     compress_type=zipfile.ZIP_DEFLATED)
    for sheet in sheets:
        archive.write(index.parent / sheet['file'], prefix + '/' + sheet['file'],
                      compress_type=zipfile.ZIP_STORED)


def pack_targets(pack):
    """What an installed pack covers: [(folder in the game's file system, bounds, coverage)], one
    for the country or for each of its sections, from the manifests in the ZIP (a section's is
    sections/<id>/section.json, build_country.py and pack_sections.py; until issue #50 only a
    manifest.json there was read, and a section pack had "no manifest with coverage")."""
    import zipfile
    found = []
    with zipfile.ZipFile(pack) as archive:
        for name in archive.namelist():
            parts = name.split('/')
            country = len(parts) == 4 and parts[:2] == ['earthng', 'countries'] and parts[3] == 'manifest.json'
            section = (len(parts) == 6 and parts[:2] == ['earthng', 'countries'] and parts[3] == 'sections'
                       and parts[5] in ('section.json', 'manifest.json'))
            if not (country or section):
                continue
            manifest = json.loads(archive.read(name))
            coverage = [c[:4] for c in manifest.get('coverage') or [] if len(c) >= 4]
            if not coverage:
                continue
            bounds = [min(c[0] for c in coverage), min(c[1] for c in coverage),
                      max(c[2] for c in coverage), max(c[3] for c in coverage)]
            found.append(('/'.join(parts[:-1]), bounds, coverage))
    # a country whose sections carry their own manifests: the sections are what is installed
    sections = [f for f in found if '/sections/' in f[0]]
    return sections or found


def addon(pack, out, cache, emit=print):
    """<pack>_photos.zip in `out`: the imagery of an installed pack, to install beside it."""
    import zipfile
    pack, out = Path(pack), Path(out)
    targets = pack_targets(pack)
    if not targets:
        raise ValueError(f'{pack.name}: no manifest with coverage')
    out.mkdir(parents=True, exist_ok=True)
    path = out / (pack.stem + '_photos.zip')
    tmp = path.with_suffix('.tmp')
    total = 0
    with zipfile.ZipFile(tmp, 'w') as archive:
        for folder, bounds, coverage in targets:
            index = build(bounds, cache, emit, coverage=coverage)
            total += len(json.loads(index.read_text(encoding='utf8')))
            write_archive(archive, index, folder + '/photos')
    tmp.replace(path)
    emit(f'{path.name}: {total} sheets, {path.stat().st_size / 2**20:.0f} MB')
    return path


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Map imagery for an installed pack, as a ZIP to install beside it')
    parser.add_argument('--pack', required=True, type=Path, action='append', help='earthng_<id>.zip (repeatable)')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--cache', type=Path, default=Path(__file__).resolve().parents[1] / 'data' / 'map-imagery')
    parser.add_argument('--plan', action='store_true', help='only say how many sheets each level takes')
    args = parser.parse_args()
    for pack in args.pack:
        if args.plan:
            for folder, bounds, coverage in pack_targets(pack):
                shown = zooms(bounds, coverage)
                for z, sheets in levels(bounds, coverage):
                    metres = 2 * ORIGIN / 2 ** z / SIZE * math.cos(math.radians((bounds[1] + bounds[3]) / 2))
                    print(f'{folder}: zoom {z}: {len(sheets)} sheets, {metres:.0f} m a pixel, shown at {shown[z][0]}-{shown[z][1]}')
        else:
            addon(pack, args.out, args.cache)
