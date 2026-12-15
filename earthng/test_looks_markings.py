"""Country-based road marking appearance and compatibility with older packs."""
import unittest

import looks


class MarkingLookTests(unittest.TestCase):
    def test_country_rules_are_the_default_for_every_region(self):
        for place in ('us', 'canada', 'norway', 'great-britain', 'germany', 'australia'):
            with self.subTest(place=place):
                self.assertEqual(looks.recommended(place, {})['markings'], 'country')

    def test_legacy_white_and_yellow_settings_migrate_to_country_rules(self):
        for legacy in ('white', 'yellow'):
            with self.subTest(legacy=legacy):
                value = looks.canonical({'block': 'north-america', 'markings': legacy})
                self.assertEqual(value['markings'], 'country')

    def test_no_markings_setting_is_preserved(self):
        value = looks.canonical({'block': 'north-america', 'markings': 'none'})
        self.assertEqual(value['markings'], 'none')

    def test_only_country_rules_or_none_are_offered(self):
        self.assertEqual(set(looks.SLOTS['markings']), {'country', 'none'})


if __name__ == '__main__':
    unittest.main()
