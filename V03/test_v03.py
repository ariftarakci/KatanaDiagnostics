import tempfile
import unittest
from pathlib import Path
from .Katana_V03 import summarize, record

DATA = [(1,-31616),(8,31000),(8,-29536),(8,23920),(8,-31000),(8,-31000)]


class MonitorTest(unittest.TestCase):
    def test_reported(self):
        rows = summarize([DATA]*5)
        self.assertEqual(len(rows),6)
        self.assertIn('teyitsiz',rows[0][2])
        self.assertTrue(all(row[-2:] == (0,0) for row in rows))

    def test_variation(self):
        changed = DATA.copy()
        changed[2] = (40,-29531)
        self.assertEqual(summarize([DATA,changed,DATA])[2][-2:], (5,2))

    def test_local_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'r.csv'
            record(path,[DATA])
            record(path,[DATA],'CRC')
            lines = path.read_text(encoding='utf-8-sig').splitlines()
            self.assertEqual(len(lines),8)
            self.assertIn('-31616',lines[1])
            self.assertIn('CRC',lines[-1])
