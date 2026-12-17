import unittest
from unittest.mock import MagicMock, patch
from . import rapor as r


def packet(body):
    return body + r.checksum(body)


class Tests(unittest.TestCase):
    def test_recorded_v(self):
        c = MagicMock()
        c.recv.return_value = packet(bytes.fromhex('76 01 20 02 00 02 00 08 00 00 00 00 74'))
        self.assertEqual(r.read_axis(c, 1, True), ('2.0.2',0,8))

    def test_d(self):
        c = MagicMock()
        msg = packet(bytes.fromhex('64 01 08 79 18 ff fe 80'))
        c.recv.side_effect = [msg[:1], msg[1:]]
        self.assertEqual(r.read_axis(c,2,False),(8,31000,-2,128))

    def test_bad(self):
        for msg in (packet(b'd'+bytes(7)), b'd'+bytes(9), b'', b'x'):
            c = MagicMock()
            c.recv.side_effect = [msg]
            with self.assertRaises(ValueError):
                r.read_axis(c,1,False)
            c.sendall.assert_called_once()

    @patch.object(r.time,'sleep')
    @patch.object(r,'read_robot',return_value=(r.ROOT/'examples/axis1.txt').read_bytes())
    @patch.object(r.socket,'create_connection')
    def test_report(self,connect,log,sleep):
        c = connect.return_value.__enter__.return_value
        replies = [packet(b'z')]
        for axis in (2,1,3,4,5,6):
            replies += [packet(bytes([118,axis,32,2,0,2])+bytes(7)),packet(b'd\x01'+bytes(6))]
        c.recv.side_effect = replies
        lines = []
        self.assertEqual(r.report(lines.append),0)
        self.assertTrue(any('farklı' in x for x in lines))
        self.assertEqual([x.args[0][3] for x in c.sendall.call_args_list],list(b'Z'+b'VD'*6))

    def test_error(self):
        c = MagicMock()
        c.recv.side_effect = [bytes.fromhex('c05000'),packet(bytes([193,68,250,1])+bytes(51))]
        with self.assertRaisesRegex(ValueError,'Kod -6 .*Eksen 1'):
            r.read_axis(c,1,False)
        self.assertEqual(c.sendall.call_count,2)

    @patch.object(r.socket, 'create_connection')
    def test_log_only(self, connect):
        data = (r.ROOT/'examples/axis1.txt').read_bytes()
        extra = b'\nCAN EMERGENCY AXIS 4: CAN_BUS_ERR 3\nStopperThread: axis 1: no longer receiving heartbeat\n'
        lines = []
        with patch.object(r, 'read_robot', return_value=data+extra):
            self.assertEqual(r.report(lines.append, True), 0)
        connect.assert_not_called()
        self.assertTrue(all(line in lines for line in extra.decode().splitlines() if line))
