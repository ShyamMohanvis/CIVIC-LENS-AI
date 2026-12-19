"""Offline integrity checks for the confirmation model and review split."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vision_trial'))
import local_advisor as advisor


class DamageTests(unittest.TestCase):
    def test_review_split(self):
        def manifest(name):
            return json.loads((ROOT / 'tests' / name).read_text(encoding='utf8'))

        rows = manifest('screen5.json') + manifest('screen6.json') + manifest('screen7.json')
        self.assertEqual({r['split'] for r in rows}, {'train', 'test'})
        self.assertEqual(len(rows), len({r['sha256'] for r in rows}))
        self.assertEqual(len(rows), len({r['source'] for r in rows}))
        self.assertTrue(all(r['license'] and r['author'] and r['distance'] > 8 for r in rows))
        earlier = {r['sha256'] for name in ['photo-screen.json', 'fresh-screen.json', 'screen4.json']
                   for r in manifest(name)}
        self.assertTrue(earlier.isdisjoint(r['sha256'] for r in rows))
        self.assertEqual({r['expected'] for r in rows if r['split'] == 'test'}, {key or 'background' for key in advisor.keys})

    def test_corruption_rejected(self):
        advisor.verification_head.cache_clear()
        with patch.object(Path, 'read_bytes', return_value=b'incomplete'):
            with self.assertRaisesRegex(ValueError, 'checksum'):
                advisor.verification_head('damage')
        self.assertEqual(advisor.verification_head.cache_info().currsize, 0)

    def test_scores(self):
        features = np.eye(7, 512, dtype=np.float32)
        for name in ('damage', 'incident', 'street'):
            scores = advisor.damage_scores(features, name)
            self.assertEqual(scores.shape, (7, 4))
            np.testing.assert_allclose(scores.sum(1), 1, atol=1e-6)


if __name__ == '__main__':
    unittest.main()
