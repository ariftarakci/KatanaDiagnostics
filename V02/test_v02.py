import unittest
from unittest.mock import patch, MagicMock
from . import Katana_V02 as k


class ReadTests(unittest.TestCase):
    def test_crc_reference_vectors(self):
        for frame in (k.ECHO, k.STATUS, k.POSITION):
            self.assertEqual(k.checksum(frame[3:-2]), frame[-2:])
        self.assertEqual(k.checksum(b'n' + bytes(12)), bytes.fromhex('2e97'))

    @patch.object(k.socket, 'create_connection')
    def test_fragmented(self, connect):
        c = connect.return_value.__enter__.return_value
        flags = b'n' + bytes(range(12))
        pos = b'n' + bytes.fromhex('8000 ffff 0000 0001 0100 7fff')
        c.recv.side_effect = [b'z', bytes.fromhex('e381'), flags, k.checksum(flags),
                              pos[:4], pos[4:] + k.checksum(pos)]
        self.assertEqual(k.snapshot(), list(zip(range(6), [-32768,-1,0,1,256,32767])))
        self.assertEqual([x.args[0] for x in c.sendall.call_args_list],
                         [k.ECHO, k.STATUS, k.POSITION])

    @patch.object(k.socket, 'create_connection')
    def test_stop(self, connect):
        for reply in (b'', b'!', b'z00', TimeoutError()):
            c = connect.return_value.__enter__.return_value
            c.reset_mock()
            c.recv.side_effect = [reply]
            with self.assertRaises(ValueError):
                k.snapshot()
            c.sendall.assert_called_once_with(k.ECHO)

    def test_unknown_never_sent(self):
        c = MagicMock()
        with self.assertRaises(KeyError):
            k.query(c, b'?')
        c.sendall.assert_not_called()

    @patch.object(k.socket, 'create_connection')
    def test_real_error_and_synthetic_detail(self, connect):
        c = connect.return_value.__enter__.return_value
        detail = bytes([193, 90, 254, 1]) + b'Example'.ljust(51, bytes(1))
        c.recv.side_effect = [bytes.fromhex('c0'), bytes.fromhex('5000'),
                              detail[:5], detail[5:] + k.checksum(detail)]
        with self.assertRaisesRegex(ValueError, 'Kod -2 .*Eksen 1 .*0x5A .*Example'):
            k.snapshot()
        self.assertEqual([x.args[0] for x in c.sendall.call_args_list],
                         [k.ECHO, bytes.fromhex('00 00 00 c1')])

    def test_nested_error_stops(self):
        c = MagicMock()
        c.recv.side_effect = [bytes.fromhex('c05000')]*2
        with self.assertRaisesRegex(ValueError, 'Ayrıntı alınamadı'):
            k.query(c, k.STATUS)
        self.assertEqual(c.sendall.call_count, 2)

    def test_invalid_error_crc_stops(self):
        c = MagicMock()
        c.recv.side_effect = [bytes.fromhex('c05001')]
        with self.assertRaisesRegex(ValueError, 'CRC'):
            k.query(c, k.ECHO)
        c.sendall.assert_called_once_with(k.ECHO)
