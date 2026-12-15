"""Offline imagery fallback tests; all network responses are mocked."""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_area_photos as photos


class EOXFallbackTests(unittest.TestCase):
    def tile(self, color):
        image = Image.new('RGB', (256, 256), color)
        data = io.BytesIO()
        image.save(data, format='JPEG')
        data.seek(0)
        return Image.open(data).copy()

    def test_eox_builds_512_sheet_from_xyz_children_in_y_x_order(self):
        colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
        urls = []
        def child(url, sleep=None):
            urls.append(url)
            return self.tile(colors[len(urls) - 1])

        with mock.patch.object(photos, '_fetch_eox_tile', side_effect=child):
            result = photos.fetch_eox(13, 100, 200, sleep=lambda _: None)

        self.assertEqual(result.size, (512, 512))
        self.assertEqual(result.getpixel((20, 20))[:3], colors[0])
        self.assertEqual(result.getpixel((300, 20))[:3], colors[1])
        self.assertEqual(result.getpixel((20, 300))[:3], colors[2])
        self.assertEqual(result.getpixel((300, 300))[:3], colors[3])
        self.assertEqual(urls, [
            photos.EOX_TILE.format(z=14, x=200, y=400),
            photos.EOX_TILE.format(z=14, x=201, y=400),
            photos.EOX_TILE.format(z=14, x=200, y=401),
            photos.EOX_TILE.format(z=14, x=201, y=401),
        ])

    def test_primary_failure_uses_eox_and_returns_eox_attribution(self):
        image = Image.new('RGBA', (512, 512), (20, 40, 60, 255))
        with mock.patch.object(photos, '_fetch_terrascope', side_effect=OSError('TLS failed')), \
             mock.patch.object(photos, 'fetch_eox', return_value=image) as fallback:
            result, credit = photos.fetch_with_source(13, 4, 5, sleep=lambda _: None)
        fallback.assert_called_once_with(13, 4, 5, mock.ANY)
        self.assertEqual(result.size, (512, 512))
        self.assertEqual(credit, photos.EOX_CREDIT)

    def test_eox_cache_is_separate_and_sheet_keeps_source_credit(self):
        image = Image.new('RGBA', (512, 512), (40, 80, 120, 255))
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            with mock.patch.object(photos, 'fetch_with_source', return_value=(image, photos.EOX_CREDIT)), \
                 mock.patch.object(photos, 'save_photo', side_effect=lambda im, path: im.save(path, format='PNG')):
                name, credit = photos._obtain(cache, 13, 7, 9)
            self.assertEqual(name, 'eox-13-7-9.dds')
            self.assertEqual(credit, photos.EOX_CREDIT)
            self.assertTrue((cache / name).is_file())
            self.assertFalse((cache / 's2-13-7-9.dds').exists())

    def test_composed_sheet_retains_all_child_attributions(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            names, credits = {}, {}
            for dy in range(4):
                for dx in range(4):
                    key = (15, 20 + dx, 28 + dy)
                    name = f'{dx}-{dy}.png'
                    Image.new('RGBA', (512, 512), (dx * 20, dy * 20, 40, 255)).save(cache / name)
                    names[key] = name
                    credits[key] = photos.EOX_CREDIT if dx == 0 else photos.CREDIT
            with mock.patch.object(photos, 'save_photo',
                                   side_effect=lambda im, path: im.save(path, format='PNG')):
                name, credit = photos._compose(cache, 'test', 13, 5, 7, names, credits)
            self.assertTrue((cache / name).is_file())
            self.assertIn(photos.EOX_CREDIT, credit)
            self.assertIn(photos.CREDIT, credit)


if __name__ == '__main__':
    unittest.main()
