import asyncio
import queue
import sys
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from ble_transport import decode_packet, run_ble, STATE_UUID, COMMAND_UUID


def packet(mode=0):
    b = bytearray(20)
    b[0], b[1], b[2], b[3] = 3, mode, 3, 60
    return b


class PacketTests(unittest.TestCase):
    def test_tuner_signed_cents_and_state(self):
        b = packet(2)
        b[6:10] = (43800).to_bytes(4, 'little')
        b[10:14] = (44000).to_bytes(4, 'little')
        b[14:16] = (-789).to_bytes(2, 'little', signed=True)
        b[5], b[16:18] = 1, b'A4'
        records, beat = decode_packet(b)
        self.assertEqual((records[0]['mode'], records[0]['running'], beat), ('both', True, 0))
        self.assertEqual((records[1]['note'], records[1]['frequency_hz'], records[1]['cents']), ('A4', 438, -7.89))

    def test_training_result_and_summary(self):
        b = packet(3)
        b[5], b[6], b[7] = 1, 0x84, 2
        b[8:10] = (-25).to_bytes(2, 'little', signed=True)
        b[10:12] = (856).to_bytes(2, 'little')
        b[16:18] = (800).to_bytes(2, 'little')
        result = decode_packet(b)[0][1]
        self.assertEqual((result['active'], result['rating'], result['error_ms'], result['threshold']), (True, 1, -25, 800))
        b[5] = 0x80
        for i, v in zip((6, 8, 10, 12), (1, 2, 3, 4)): b[i:i+2] = v.to_bytes(2, 'little')
        b[14:16] = (-25).to_bytes(2, 'little', signed=True)
        result = decode_packet(b)[0][1]
        self.assertEqual((result['hits'], result['miss'], result['mean_tenths']), (6, 4, -25))

    def test_invalid_and_mic_monitor(self):
        self.assertIsNone(decode_packet(b'bad'))
        b = packet(3); b[5] = 4; b[8:10] = (120).to_bytes(2, 'little'); b[18:20] = (4000).to_bytes(2, 'little')
        result = decode_packet(b)[0][1]
        self.assertEqual((result['estimated_bpm'], result['peak'], result['active']), (120, 4000, False))

    def test_worker_connects_reads_notifies_and_writes(self):
        events, commands, stopped = queue.Queue(), queue.Queue(), threading.Event()
        writes = []
        class Scanner:
            @staticmethod
            async def find_device_by_filter(predicate, timeout):
                device = types.SimpleNamespace(address='AA', name='MusicStudio')
                self.assertTrue(predicate(device, types.SimpleNamespace(local_name='MusicStudio')))
                return device
        class Client:
            def __init__(self, device, disconnected_callback, timeout): self.is_connected = True
            async def __aenter__(self): return self
            async def __aexit__(self, *args): pass
            async def start_notify(self, uuid, callback):
                self.assert_uuid = uuid; self.callback = callback
            async def read_gatt_char(self, uuid):
                self.callback(None, packet(1)); b = packet(1); b[2] |= 8; self.callback(None, b)
                return b
            async def write_gatt_char(self, uuid, data, response):
                writes.append((uuid, data, response))
                if data == b'STATUS': commands.put('BPM 90')
                else: stopped.set()
        fake = types.ModuleType('bleak'); fake.BleakClient = Client; fake.BleakScanner = Scanner
        exceptions = types.ModuleType('bleak.exc'); exceptions.BleakError = type('BleakError', (Exception,), {})
        with patch.dict(sys.modules, {'bleak': fake, 'bleak.exc': exceptions}):
            asyncio.run(run_ble(commands, events, stopped))
        self.assertEqual(writes, [(COMMAND_UUID, b'STATUS', True), (COMMAND_UUID, b'BPM 90', True)])
        lines = list(events.queue)
        self.assertIn(('line', b'{"type":"beat"}'), lines)
        self.assertTrue(any(k == 'connection' and 'Connected' in v for k, v in lines))

if __name__ == '__main__': unittest.main()
