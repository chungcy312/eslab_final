"""Exercise rhythm-guide geometry and stale-event handling without a GUI."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'python'))
from rhythm_display import PATTERNS, phase


class RhythmDisplayTest(unittest.TestCase):
    def test_target_positions(self):
        targets = lambda pattern: [fraction for fraction, _, target in PATTERNS[pattern][1] if target]
        self.assertEqual(targets(0), [0.5])
        self.assertEqual(targets(1), [1/3, 2/3])
        self.assertEqual(targets(2), [0.0, 0.75])
        self.assertEqual(targets(3), [0.0, 0.25])

    def test_phase_does_not_guess_future_beats(self):
        self.assertIsNone(phase(10, None, 120, True))
        self.assertIsNone(phase(10, 10, 120, False))
        self.assertAlmostEqual(phase(10.25, 10, 120, True), 0.5)
        self.assertEqual(phase(10.6, 10, 120, True), 1.0)
        self.assertIsNone(phase(10.76, 10, 120, True))
        self.assertIsNone(phase(10, 10, 0, True))


if __name__ == '__main__': unittest.main()
