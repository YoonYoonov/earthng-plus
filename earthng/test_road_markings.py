"""Jurisdiction-aware road marking colours; needs the existing lupa test runtime."""
import unittest

import test_generator as tg


class RoadMarkingTests(unittest.TestCase):
    def setUp(self):
        self.T = tg.GeneratorTests('test_road_centre_clears_conflicting_buildings_only')
        self.T.setUp()

    def draw(self, country, tags, width=8, block=None, choice='white', points=None):
        road = {
            'id': 'r',
            'nodes': ['a', 'b'],
            'width': width,
            'tags': {'highway': 'primary', 'sidewalk': 'no', **tags},
            'points': points or tg.line(0, 250, 500, 250, 10),
        }
        look = {'block': block or 'general', 'markings': choice}
        manifest = self.T.build([{'roads': [road]}], country=country, look=look)[0]
        return {
            'white': list(self.T.triangles(manifest, 'e2rf_mark')),
            'yellow': list(self.T.triangles(manifest, 'e2rf_mark_yellow')),
        }

    @staticmethod
    def mean_y(triangle):
        return sum(point[1] for point in triangle) / 3

    def test_us_two_way_road_has_yellow_centre_and_white_edges(self):
        marks = self.draw('us', {}, width=8, block='north-america', choice='yellow')
        self.assertTrue(marks['yellow'], 'opposing-flow centre line must be yellow')
        self.assertTrue(marks['white'], 'both outer edge lines must stay white')
        self.assertTrue(all(abs(self.mean_y(t)) < .2 for t in marks['yellow']))
        self.assertTrue(all(abs(self.mean_y(t)) > 2.5 for t in marks['white']))

    def test_us_multilane_road_keeps_same_direction_lane_lines_white(self):
        marks = self.draw('us', {'lanes': '4', 'lanes:forward': '2', 'lanes:backward': '2'},
                          width=14, block='north-america', choice='yellow')
        self.assertTrue(marks['yellow'])
        self.assertTrue(marks['white'])
        self.assertTrue(all(abs(self.mean_y(t)) < .3 for t in marks['yellow']))
        self.assertTrue(any(2.5 < abs(self.mean_y(t)) < 4.5 for t in marks['white']))

    def test_us_divided_oneway_uses_yellow_left_edge_and_white_right_edge(self):
        marks = self.draw('us', {'oneway': 'yes', 'lanes': '2'}, width=8,
                          block='north-america', choice='yellow')
        self.assertTrue(any(self.mean_y(t) > 2.5 for t in marks['yellow']))
        self.assertTrue(any(self.mean_y(t) < -2.0 for t in marks['white']))
        self.assertTrue(any(abs(self.mean_y(t)) < .5 for t in marks['white']))

    def test_reversed_oneway_swaps_the_yellow_edge(self):
        marks = self.draw('us', {'oneway': '-1', 'lanes': '2'}, width=8,
                          block='north-america', choice='yellow')
        self.assertTrue(any(self.mean_y(t) < -2.5 for t in marks['yellow']))
        self.assertTrue(any(self.mean_y(t) > 2.0 for t in marks['white']))

    def test_canada_uses_the_yellow_opposing_flow_convention(self):
        marks = self.draw('canada', {}, width=8, block='north-america', choice='yellow')
        self.assertTrue(marks['yellow'])
        self.assertTrue(marks['white'])

    def test_norway_uses_yellow_centre_but_white_other_lines(self):
        marks = self.draw('norway', {}, width=8, block='nordic', choice='white')
        self.assertTrue(marks['yellow'])
        self.assertTrue(marks['white'])
        self.assertTrue(all(abs(self.mean_y(t)) < .2 for t in marks['yellow']))
        self.assertTrue(all(abs(self.mean_y(t)) > 2.5 for t in marks['white']))

    def test_uk_keeps_longitudinal_markings_white(self):
        marks = self.draw('great-britain', {}, width=8, block='british', choice='white')
        self.assertTrue(marks['white'])
        self.assertFalse(marks['yellow'])

    def test_none_option_removes_every_road_marking(self):
        marks = self.draw('us', {}, width=8, block='north-america', choice='none')
        self.assertFalse(marks['white'])
        self.assertFalse(marks['yellow'])


if __name__ == '__main__':
    unittest.main()
