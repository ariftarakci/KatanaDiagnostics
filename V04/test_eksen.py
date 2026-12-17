import unittest
from unittest.mock import MagicMock, patch
from . import eksen as e


def packet(body):
    return body + e.checksum(body)


def version(a):
    return packet(bytes([118,1,0,a,0,a])+bytes(7))


class VersionTests(unittest.TestCase):
    @patch('builtins.print')
    @patch.object(e.socket, 'create_connection')
    def test_sequence(self, connect, output):
        c = connect.return_value.__enter__.return_value
        c.recv.side_effect = [packet(b'z'),version(2),version(0)]
        self.assertEqual(e.compare(),0)
        self.assertEqual([call.args[0] for call in c.sendall.call_args_list],
                         [e.ECHO]+[bytes.fromhex('011803')+packet(bytes([86,i,32])) for i in (2,1)])
        self.assertIn('sıfır',output.call_args.args[0])

    @patch('builtins.print')
    @patch.object(e.socket, 'create_connection')
    def test_unexpected_reference_stops(self, connect, output):
        c = connect.return_value.__enter__.return_value
        c.recv.side_effect = [packet(b'z'),version(0)]
        self.assertEqual(e.compare(),1)
        self.assertEqual(c.sendall.call_count,2)

    def test_invalid(self):
        for reply in (packet(b'v'+bytes(12)), version(2)[:-2]+bytes(2), b'', b'!'):
            c = MagicMock()
            c.recv.side_effect = [reply]
            with self.assertRaises(ValueError):
                e.read_version(c,1)
            self.assertEqual(c.sendall.call_count,1)

    def test_error(self):
        c = MagicMock()
        c.recv.side_effect = [packet(bytes([192])),packet(bytes([193,86,255,1])+bytes(51))]
        with self.assertRaisesRegex(ValueError,'Kod -1 .*Eksen 1'):
            e.read_version(c,1)
        self.assertEqual(c.sendall.call_count,2)
