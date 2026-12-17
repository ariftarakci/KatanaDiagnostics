import unittest
from pathlib import Path
from unittest.mock import patch
import Katana_V01 as app

SAMPLE = (Path(__file__).parent / 'examples' / 'axis1.txt').read_bytes()


class LogTests(unittest.TestCase):
    def test_axis1(self):
        version, rows, alerts, _ = app.parse(SAMPLE)
        self.assertEqual(version, 'V2.2.0')
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0][-1], 'Heartbeat hatası')
        self.assertEqual(rows[5][1:4], ('2.0.2', '1.2.2', '2.0'))
        self.assertEqual(len(alerts), 3)

    def test_last_boot_only(self):
        data = SAMPLE + b'\nstarting controlbox\nControlbox version: V2.3.1\n'
        version, rows, alerts, _ = app.parse(data)
        self.assertEqual(version, 'V2.3.1')
        self.assertEqual(rows[0][-1], 'Canlı durum bilinmiyor')
        self.assertFalse(alerts)

    def test_missing_columns(self):
        data = b'controlbox firmware V2.2.0\r\nfirmware : 1 | 2'
        self.assertEqual(app.parse(data)[1][0][1], '—')

    def test_invalid(self):
        for data in (b'', b'<html>', b'x' * (app.LIMIT + 1)):
            with self.assertRaises(ValueError):
                app.parse(data)

    @patch('Katana_V01.http.client.HTTPConnection')
    def test_read_only(self, http):
        client = http.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = SAMPLE
        self.assertEqual(app.read_robot(), SAMPLE)
        http.assert_called_once_with('192.168.1.9', 80, timeout=5,
                                     source_address=('192.168.1.100', 0))
        client.request.assert_called_once_with('GET', '/general_log.txt',
                                               headers={'Connection':'close'})
        client.close.assert_called_once()

    @patch('Katana_V01.http.client.HTTPConnection')
    def test_no_redirect(self, http):
        client = http.return_value
        client.getresponse.return_value.status = 302
        with self.assertRaises(ValueError):
            app.read_robot()
        self.assertEqual(client.request.call_count, 1)
        client.close.assert_called_once()
