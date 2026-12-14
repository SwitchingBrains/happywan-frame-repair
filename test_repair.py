import unittest

from repair import detect, detect_motion_jumps


class CadenceTests(unittest.TestCase):
    def test_detects_phase_and_skips_hard_cut(self):
        scores = [0.05 if index % 4 == 2 else 1.0 for index in range(1, 49)]
        scores[18] = 45
        phase, observed, eligible = detect(scores)
        self.assertEqual(phase, 2)
        self.assertEqual(observed, list(range(2, 49, 4)))
        self.assertEqual(eligible, [index for index in observed if index != 18])

    def test_static_and_steady_movement_do_not_qualify(self):
        for scores in ([0.0] * 40, [1.0] * 40, [0.02] + [1.0] * 39):
            self.assertEqual(detect(scores), (None, [], []))

    def test_weak_motion_cadence(self):
        comparisons = [12.0, 3.0, 10.0, 11.0] * 18
        comparisons[2] = 38.0
        phase, observed, eligible = detect(comparisons)
        self.assertEqual(phase, 2)
        self.assertEqual(len(observed), 18)
        self.assertEqual(eligible, list(range(6, len(comparisons), 4)))

    def test_strength_changes_selection_without_changing_cadence(self):
        comparisons = [12.0, 3.0, 10.0, 11.0] * 16
        comparisons[1] = 5.0
        comparisons[5] = 7.0
        comparisons[10] = 38.0
        low = detect(comparisons, 'Low')
        medium = detect(comparisons, 'Medium')
        high = detect(comparisons, 'High')
        self.assertEqual([low[0], medium[0], high[0]], [2, 2, 2])
        self.assertEqual(set(medium[2]) - set(low[2]), {2})
        self.assertEqual(set(high[2]) - set(medium[2]), {6})
        self.assertNotIn(10, high[2])

    def test_motion_jumps_require_a_recurring_phase(self):
        scores = [10.0] * 144
        for frame in range(24, 145, 24):
            scores[frame - 1] = 15.0
        self.assertEqual(detect_motion_jumps(scores),
                         (0, [24, 48, 72, 96, 120, 144], [24, 48, 72, 96, 120, 143]))
        for frame in range(24, 121, 24):
            scores[frame - 1] = 10.0
        self.assertEqual(detect_motion_jumps(scores), (None, [], []))

    def test_periodic_cut_sized_changes_are_not_repaired(self):
        scores = [10.0] * 144
        for frame in range(24, 145, 24):
            scores[frame - 1] = 55.0
        self.assertEqual(detect_motion_jumps(scores), (None, [], []))

    def test_terminal_hold_is_reported_but_not_repaired(self):
        scores = [0.05 if index % 4 == 2 else 1.0 for index in range(1, 47)]
        _, observed, eligible = detect(scores)
        self.assertEqual(observed[-1], 46)
        self.assertEqual(eligible[-1], 42)


if __name__ == '__main__':
    unittest.main()
