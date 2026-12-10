#!/usr/bin/env python3
"""Tuner and metronome controller. Use --demo without a board."""
import argparse
import json
import math
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from tuner import BAUD, Reading, TunerWindow, find_port, parse_reading

BG = '#0D2333'
TEXT = '#F1F7F9'
MUTED = '#B5D3D6'
ACCENT = '#7DD9D0'


class App:
    def __init__(self, root, demo, port):
        self.root, self.demo, self.port = root, demo, port
        self.commands, self.events = queue.Queue(), queue.Queue()
        self.stop_event = threading.Event()
        self.mode, self.running, self.bpm = 'tuner', False, 60
        self.sound_enabled = True if demo else None
        self.next_beat = 0
        self.last_reading = 0
        root.title('STM32 Music Studio')
        root.geometry('780x620')
        root.minsize(550, 500)
        root.configure(bg=BG)
        header = tk.Frame(root, bg=BG)
        header.pack(fill='x', padx=24, pady=(16, 2))
        tk.Label(header, text='MUSIC STUDIO', bg=BG, fg=ACCENT, font=('Helvetica', 16, 'bold')).pack(side='left')
        self.connection = tk.StringVar(value='DEMO · no hardware' if demo else 'Connecting…')
        tk.Label(header, textvariable=self.connection, bg=BG, fg=MUTED).pack(side='right')
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill='x', padx=20, pady=6)
        tk.Button(bar, text='Tuner', command=lambda: self.send('MODE TUNER')).pack(side='left', padx=4)
        tk.Button(bar, text='Metronome', command=lambda: self.send('MODE METRONOME')).pack(side='left', padx=4)
        self.status = tk.StringVar(value='Tuner')
        tk.Label(bar, textvariable=self.status, bg=BG, fg=TEXT).pack(side='right')
        self.content = tk.Frame(root, bg=BG)
        self.content.pack(fill='both', expand=True)
        self.tuner_frame = tk.Frame(self.content, bg=BG)
        self.tuner = TunerWindow(root, self.tuner_frame)
        self.metro_frame = tk.Frame(self.content, bg=BG)
        tk.Label(self.metro_frame, text='METRONOME', bg=BG, fg=ACCENT, font=('Helvetica', 16, 'bold')).pack(pady=(38, 10))
        self.beat = tk.Canvas(self.metro_frame, width=130, height=130, bg=BG, highlightthickness=0)
        self.beat.pack(pady=8)
        self.dot = self.beat.create_oval(20, 20, 110, 110, fill='#264654', outline='')
        self.tempo = tk.IntVar(value=60)
        self.tempo_text = tk.StringVar(value='60 BPM')
        tk.Label(self.metro_frame, textvariable=self.tempo_text, bg=BG, fg=TEXT, font=('Helvetica', 32, 'bold')).pack(pady=5)
        self.scale = tk.Scale(self.metro_frame, from_=40, to=240, orient='horizontal', variable=self.tempo,
                              command=lambda v: self.tempo_text.set(f'{int(float(v))} BPM'),
                              length=340, showvalue=False, bg=BG, fg=TEXT, highlightthickness=0)
        self.scale.pack()
        self.scale.bind('<ButtonRelease-1>', lambda e: self.send(f'BPM {self.tempo.get()}'))
        controls = tk.Frame(self.metro_frame, bg=BG)
        controls.pack(pady=18)
        tk.Button(controls, text='− 10', command=lambda: self.adjust(-10)).pack(side='left', padx=6)
        tk.Button(controls, text='− 1', command=lambda: self.adjust(-1)).pack(side='left', padx=6)
        tk.Button(controls, text='Start', command=lambda: self.send('START')).pack(side='left', padx=6)
        tk.Button(controls, text='Stop', command=lambda: self.send('STOP')).pack(side='left', padx=6)
        tk.Button(controls, text='+ 1', command=lambda: self.adjust(1)).pack(side='left', padx=6)
        tk.Button(controls, text='+ 10', command=lambda: self.adjust(10)).pack(side='left', padx=6)
        self.sound_text = tk.StringVar(value='Sound: ON' if demo else 'Sound unavailable')
        self.sound_button = tk.Button(self.metro_frame, textvariable=self.sound_text,
                                      command=lambda: self.send('SOUND OFF' if self.sound_enabled else 'SOUND ON'))
        self.sound_button.pack()
        tk.Label(self.metro_frame, text='40–240 BPM  ·  Say UP / DOWN to change by 10 BPM', bg=BG, fg=MUTED).pack(pady=8)
        self.show_mode()
        if demo:
            self.tuner.update(Reading(440, 'IN_TUNE', 'A4', 440.8, 440, 1200 * math.log2(440.8 / 440)), 'Demo')
        else:
            threading.Thread(target=self.serial_worker, daemon=True).start()
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.poll()

    def adjust(self, amount):
        self.tempo.set(max(40, min(240, self.tempo.get() + amount)))
        self.tempo_text.set(f'{self.tempo.get()} BPM')
        self.send(f'BPM {self.tempo.get()}')

    def show_mode(self):
        self.tuner_frame.pack_forget()
        self.metro_frame.pack_forget()
        (self.tuner_frame if self.mode == 'tuner' else self.metro_frame).pack(fill='both', expand=True)
        self.status.set('Tuner' if self.mode == 'tuner' else ('Metronome · running' if self.running else 'Metronome · stopped'))
        self.sound_text.set('Sound unavailable' if self.sound_enabled is None else ('Sound: ON' if self.sound_enabled else 'Sound: OFF'))
        self.sound_button.configure(state='disabled' if self.sound_enabled is None else 'normal')

    def send(self, cmd):
        if self.demo:
            if cmd.startswith('MODE '):
                self.mode = cmd.split()[1].lower()
                self.running = False
            elif cmd.startswith('BPM '):
                self.bpm = int(cmd.split()[1])
                self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'START' and self.mode == 'metronome':
                self.running = True
                self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'STOP':
                self.running = False
            elif cmd == 'SOUND ON':
                self.sound_enabled = True
            elif cmd == 'SOUND OFF':
                self.sound_enabled = False
            self.show_mode()
        else:
            self.commands.put(cmd)

    def flash(self):
        self.beat.itemconfig(self.dot, fill=ACCENT)
        self.root.after(80, lambda: self.beat.itemconfig(self.dot, fill='#264654'))

    def serial_worker(self):
        import serial
        from serial.tools import list_ports
        while not self.stop_event.is_set():
            port = self.port or find_port(list_ports)
            if not port:
                self.events.put(('connection', 'Connect STM32 or use --port'))
                self.stop_event.wait(1)
                continue
            try:
                with serial.Serial(port, BAUD, timeout=0.05, write_timeout=0.2) as link:
                    self.events.put(('connection', f'Connected · {port}'))
                    # Discard stale controls after a disconnect; query the board's real state.
                    while not self.commands.empty(): self.commands.get_nowait()
                    link.write(b'STATUS\n')
                    pending = bytearray()
                    while not self.stop_event.is_set():
                        try:
                            while True: link.write((self.commands.get_nowait() + '\n').encode('ascii'))
                        except queue.Empty:
                            pass
                        chunk = link.read(link.in_waiting or 1)
                        for byte in chunk:
                            if byte == 10:
                                if len(pending) <= 512: self.events.put(('line', bytes(pending)))
                                pending.clear()
                            elif len(pending) <= 512:
                                pending.append(byte)
            except (OSError, serial.SerialException) as exc:
                self.events.put(('connection', f'UART unavailable · {port}'))
                self.stop_event.wait(1)

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'connection':
                    self.connection.set(value)
                else:
                    reading = parse_reading(value)
                    if reading:
                        self.last_reading = time.monotonic()
                        self.tuner.update(reading, self.connection.get())
                    try:
                        obj = json.loads(value)
                        if obj.get('type') == 'state':
                            self.mode, self.running, self.bpm = obj['mode'], obj['running'], obj['bpm']
                            self.sound_enabled = obj.get('sound') if isinstance(obj.get('sound'), bool) else None
                            self.tempo.set(self.bpm)
                            self.tempo_text.set(f'{self.bpm} BPM')
                            self.show_mode()
                            if obj.get('error'): self.connection.set('STM32: ' + obj['error'])
                        elif obj.get('type') == 'beat': self.flash()
                    except (ValueError, KeyError, TypeError):
                        pass
        except queue.Empty:
            pass
        now = time.monotonic()
        if self.demo and self.running and now >= self.next_beat:
            self.flash()
            self.next_beat = now + 60 / self.bpm
        if not self.demo and self.last_reading and now - self.last_reading > 1 and self.mode == 'tuner':
            self.tuner.update(None, 'Waiting for fresh UART data')
            self.last_reading = 0
        self.root.after(20, self.poll)

    def close(self):
        self.stop_event.set()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--port')
    args = parser.parse_args()
    if not args.demo:
        try: import serial
        except ImportError: parser.exit(1, 'Install pyserial: python3 -m pip install pyserial\n')
    root = tk.Tk()
    App(root, args.demo, args.port)
    root.mainloop()


if __name__ == '__main__': main()
