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
