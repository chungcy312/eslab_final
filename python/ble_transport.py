"""BLE transport for the Music Studio 20-byte GATT protocol."""
import asyncio
import json
import queue

SERVICE_UUID = '71a70000-3c31-4e37-a634-3beed64d2ca1'
COMMAND_UUID = '71a70001-3c31-4e37-a634-3beed64d2ca1'
STATE_UUID = '71a70002-3c31-4e37-a634-3beed64d2ca1'
MODES = ('tuner', 'metronome', 'both', 'training')
STATUSES = ('NO_SIGNAL', 'FLAT', 'IN_TUNE', 'SHARP', 'AUDIO_ERROR')


def decode_packet(data):
    """Return UART-compatible records, and beat parity, from a BLE state packet."""
    b = bytes(data)
    if len(b) != 20 or b[0] not in (1, 2, 3) or b[1] >= len(MODES):
        return None
    u16 = lambda n: int.from_bytes(b[n:n + 2], 'little')
    i16 = lambda n: int.from_bytes(b[n:n + 2], 'little', signed=True)
    u32 = lambda n: int.from_bytes(b[n:n + 4], 'little')
    version, mode = b[0], MODES[b[1]]
    running = bool(b[2] & 1) if version >= 2 else bool(b[2])
    sound = bool(b[2] & 2) if version >= 2 else (bool(b[17] & 1) if mode == 'metronome' and b[17] & 0x80 else None)
    beat = (b[2] >> 3) & 1 if version >= 2 else (b[16] if mode == 'metronome' else None)
    records = [{'type': 'state', 'mode': mode, 'running': running, 'bpm': u16(3), 'sound': sound}]
    if version == 3 and mode == 'training':
        if b[5] & 0x80:
            counts = [u16(i) for i in (6, 8, 10, 12)]
            records.append({'type': 'training_summary', 'perfect': counts[0], 'great': counts[1],
                            'good': counts[2], 'miss': counts[3], 'hits': sum(counts[:3]),
                            'mean_tenths': i16(14), 'mean_abs_tenths': u16(16), 'sd_tenths': u16(18)})
        else:
            pattern, encoded_rating = b[5], b[7]
            records.append({'type': 'training', 'pattern': pattern, 'ready': b[6] & 0x7f,
                            'active': bool(b[6] & 0x80) and pattern != 4,
                            'has_result': encoded_rating != 0, 'rating': max(0, encoded_rating - 1),
                            'error_ms': i16(8), 'score_tenths': u16(10), 'combo': u16(12),
                            'total': u16(14), 'threshold': u16(16),
                            'max_combo': u16(18) if pattern != 4 else 0,
                            'peak': u16(18) if pattern == 4 else 0,
                            'estimated_bpm': u16(8) if pattern == 4 else 0})
    elif mode in ('tuner', 'both'):
        status = STATUSES[min(b[5], 4)]
        note = b[16:20].split(b'\0', 1)[0].decode('ascii', errors='replace')
        records.append({'a4_hz': 440, 'status': status, 'note': note,
                        'frequency_hz': u32(6) / 100, 'target_hz': u32(10) / 100,
                        'cents': i16(14) / 100})
    return records, beat


def clear_commands(commands):
    try:
        while True: commands.get_nowait()
    except queue.Empty:
        pass


async def run_ble(commands, events, stopped, address=None):
    from bleak import BleakClient, BleakScanner
    from bleak.exc import BleakError
    while not stopped.is_set():
        clear_commands(commands)
        try:
            events.put(('connection', '●  BLE: searching for MusicStudio…'))
            device = await BleakScanner.find_device_by_filter(
                lambda d, a: (d.address.lower() == address.lower() if address else
                              (a.local_name or d.name) == 'MusicStudio'), timeout=6.0)
            if stopped.is_set(): break
            if device is None:
                events.put(('connection', '●  BLE: MusicStudio not found · retrying'))
                await asyncio.sleep(1)
                continue
            events.put(('connection', '●  BLE: connecting…'))
            disconnected = asyncio.Event()
            async with BleakClient(device, disconnected_callback=lambda _client: disconnected.set(), timeout=15) as client:
                previous_beat = None
                def receive(_sender, data):
                    nonlocal previous_beat
                    decoded = decode_packet(data)
                    if decoded is None: return
                    records, beat = decoded
                    for record in records:
                        events.put(('line', json.dumps(record).encode('utf-8')))
                    if beat is not None and previous_beat is not None and beat != previous_beat:
                        events.put(('line', b'{"type":"beat"}'))
                    previous_beat = beat
                await client.start_notify(STATE_UUID, receive)
                receive(None, await client.read_gatt_char(STATE_UUID))
                clear_commands(commands)
                await client.write_gatt_char(COMMAND_UUID, b'STATUS', response=True)
                events.put(('connection', '●  Connected · BLE MusicStudio'))
                while not stopped.is_set() and not disconnected.is_set() and client.is_connected:
                    try:
                        command = commands.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(.05)
                        continue
                    data = command.encode('ascii')
                    if len(data) <= 20:
                        await client.write_gatt_char(COMMAND_UUID, data, response=True)
                if not stopped.is_set(): events.put(('connection', '●  BLE disconnected · reconnecting'))
        except (BleakError, OSError, asyncio.TimeoutError) as exc:
            events.put(('connection', f'●  BLE unavailable · {exc} · retrying'))
            await asyncio.sleep(2)
        except Exception as exc:
            # Windows backends can surface platform-specific connection exceptions.
            events.put(('connection', f'●  BLE error · {exc} · retrying'))
            await asyncio.sleep(2)
    clear_commands(commands)


def ble_worker(commands, events, stopped, address=None):
    asyncio.run(run_ble(commands, events, stopped, address))
