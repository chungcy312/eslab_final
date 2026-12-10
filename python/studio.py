#!/usr/bin/env python3
"""STM32 Music Studio, UART version. Use --demo without hardware."""
import argparse
import json
import math
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from tuner import BAUD, Reading, find_port, parse_reading

BG = '#f4f5f6'
CARD = '#ffffff'
TEXT = '#18262c'
MUTED = '#61767d'
ACCENT = '#178b83'


class App:
    def __init__(self, root, demo, port):
        self.root, self.demo, self.port = root, demo, port
        self.commands, self.events = queue.Queue(), queue.Queue()
        self.stop_event = threading.Event()
        self.mode, self.running, self.bpm = 'tuner', False, 60
        self.sound_enabled = True if demo else None
        self.next_beat = self.last_reading = 0
        self.reading = Reading(440, 'IN_TUNE', 'A4', 440.8, 440, 3.0) if demo else None
        root.title('Music Studio · UART')
        root.geometry('720x780')
        root.minsize(520, 580)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.configure('Studio.TButton', font=('Helvetica', 12), padding=(10, 6))
        header = tk.Frame(root, bg=BG)
        header.pack(fill='x', padx=28, pady=(20, 8))
        tk.Label(header, text='Music Studio', font=('Helvetica', 23, 'bold'), bg=BG, fg=TEXT).pack(side='left')
        self.connection = tk.StringVar(value='●  Demo · no STM32' if demo else '●  Connecting…')
        tk.Label(header, textvariable=self.connection, bg=BG, fg=ACCENT, font=('Helvetica', 11)).pack(side='right')
        bar = tk.Frame(root, bg=BG)
        bar.pack(pady=8)
        for title, mode in [('Tuner', 'TUNER'), ('Metronome', 'METRONOME'), ('Both', 'BOTH')]:
            ttk.Button(bar, text=title, style='Studio.TButton', command=lambda m=mode: self.send('MODE ' + m)).pack(side='left', padx=4)
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill='both', expand=True, padx=28, pady=8)
        self.tuner_frame = tk.Frame(self.body, bg=CARD, padx=20, pady=14, highlightbackground='#dfe7e7', highlightthickness=1)
        tk.Label(self.tuner_frame, text='TUNER', font=('Helvetica', 14, 'bold'), bg=CARD, fg=ACCENT).pack()
        self.note_text = tk.StringVar(value='—')
        tk.Label(self.tuner_frame, textvariable=self.note_text, font=('Helvetica', 54, 'bold'), bg=CARD, fg=TEXT).pack()
        self.pitch_text = tk.StringVar(value='Waiting for sound')
        tk.Label(self.tuner_frame, textvariable=self.pitch_text, font=('Helvetica', 15), bg=CARD, fg=MUTED).pack()
        self.gauge = tk.Canvas(self.tuner_frame, height=40, bg=CARD, highlightthickness=0)
        self.gauge.pack(fill='x', padx=15, pady=5)
        self.gauge.bind('<Configure>', lambda _e: self.draw_gauge())
        self.tuner_status = tk.StringVar(value='Waiting for sound')
        tk.Label(self.tuner_frame, textvariable=self.tuner_status, font=('Helvetica', 13, 'bold'), bg=CARD, fg=ACCENT).pack()
        self.metro_frame = tk.Frame(self.body, bg=CARD, padx=20, pady=14, highlightbackground='#dfe7e7', highlightthickness=1)
        top = tk.Frame(self.metro_frame, bg=CARD); top.pack(fill='x')
        tk.Label(top, text='METRONOME', font=('Helvetica', 14, 'bold'), bg=CARD, fg=ACCENT).pack(side='left')
        self.sound_text = tk.StringVar()
        self.sound_button = ttk.Button(top, textvariable=self.sound_text, style='Studio.TButton', command=lambda: self.send('SOUND OFF' if self.sound_enabled else 'SOUND ON'))
        self.sound_button.pack(side='right')
        row = tk.Frame(self.metro_frame, bg=CARD); row.pack(pady=5)
        self.tempo_text = tk.StringVar(value='60 BPM')
        tk.Label(row, textvariable=self.tempo_text, font=('Helvetica', 40, 'bold'), bg=CARD, fg=TEXT).pack(side='left')
        self.beat = tk.Canvas(row, width=30, height=30, bg=CARD, highlightthickness=0); self.beat.pack(side='left', padx=20)
        self.dot = self.beat.create_oval(4, 4, 26, 26, fill='#d5dfdf', outline='')
        self.tempo = tk.IntVar(value=60)
        self.scale = ttk.Scale(self.metro_frame, from_=40, to=240, orient='horizontal', variable=self.tempo)
        self.scale.pack(fill='x', padx=16, pady=4)
        self.scale.bind('<ButtonRelease-1>', lambda e: self.send(f'BPM {self.tempo.get()}'))
        controls = tk.Frame(self.metro_frame, bg=CARD); controls.pack(pady=10)
        for label, amount in [('−10', -10), ('−1', -1)]:
            ttk.Button(controls, text=label, style='Studio.TButton', command=lambda n=amount: self.adjust(n)).pack(side='left', padx=4)
        self.start_text = tk.StringVar(value='Start')
        ttk.Button(controls, textvariable=self.start_text, style='Studio.TButton', command=lambda: self.send('STOP' if self.running else 'START')).pack(side='left', padx=4)
        for label, amount in [('+1', 1), ('+10', 10)]:
            ttk.Button(controls, text=label, style='Studio.TButton', command=lambda n=amount: self.adjust(n)).pack(side='left', padx=4)
        tk.Label(self.metro_frame, text='Say UP / DOWN to adjust by 10 BPM', bg=CARD, fg=MUTED, font=('Helvetica', 11)).pack()
        self.show_mode(); self.draw_reading()
        if not demo:
            threading.Thread(target=self.serial_worker, daemon=True).start()
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.poll()

    def draw_gauge(self):
        c = self.gauge; c.delete('all'); width = max(100, c.winfo_width()); left, right = 20, width - 20
        c.create_line(left, 12, right, 12, fill='#b8c9c9', width=4)
        for cents in (-50, 0, 50):
            x = left + (cents + 50) * (right-left) / 100
            c.create_text(x, 31, text=f'{cents:+d}' if cents > 0 else str(cents), fill=MUTED, font=('Helvetica', 10))
        if self.reading and self.reading.note:
            x = left + (max(-50, min(50, self.reading.cents)) + 50) * (right-left) / 100
            c.create_oval(x-7, 5, x+7, 19, fill=ACCENT, outline='')

    def draw_reading(self):
        r = self.reading
        self.note_text.set(r.note if r and r.note else '—')
        self.pitch_text.set(f'{r.frequency_hz:.1f} Hz  ·  {r.cents:+.1f} cents' if r and r.note else 'Waiting for sound')
        self.tuner_status.set(r.status.replace('_', ' ') if r else 'WAITING')
        self.draw_gauge()

    def adjust(self, amount):
        self.send(f'BPM {max(40, min(240, self.bpm + amount))}')

    def show_mode(self):
        self.tuner_frame.pack_forget(); self.metro_frame.pack_forget()
        if self.mode in ('tuner', 'both'): self.tuner_frame.pack(fill='both', expand=True, pady=(0, 6))
        if self.mode in ('metronome', 'both'): self.metro_frame.pack(fill='both', expand=True, pady=(6, 0))
        self.tempo.set(self.bpm); self.tempo_text.set(f'{self.bpm} BPM')
        self.start_text.set('Stop' if self.running else 'Start')
        self.sound_text.set('Sound unavailable' if self.sound_enabled is None else ('Sound: ON' if self.sound_enabled else 'Sound: OFF'))
        self.sound_button.configure(state='disabled' if self.sound_enabled is None else 'normal')

    def send(self, cmd):
        if self.demo:
            if cmd.startswith('MODE '):
                new_mode = cmd.split()[1].lower()
                if new_mode == 'tuner' or self.mode == 'tuner': self.running = False
                self.mode = new_mode
            elif cmd.startswith('BPM '): self.bpm = int(cmd.split()[1]); self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'START' and self.mode != 'tuner': self.running = True; self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'STOP': self.running = False
            elif cmd == 'SOUND ON': self.sound_enabled = True
            elif cmd == 'SOUND OFF': self.sound_enabled = False
            self.show_mode()
        else: self.commands.put(cmd)

    def flash(self):
        self.beat.itemconfig(self.dot, fill=ACCENT)
        self.root.after(80, lambda: self.beat.itemconfig(self.dot, fill='#d5dfdf'))

    def serial_worker(self):
        import serial
        from serial.tools import list_ports
        while not self.stop_event.is_set():
            port = self.port or find_port(list_ports)
            if not port:
                self.events.put(('connection', '●  Connect STM32 or use --port')); self.stop_event.wait(1); continue
            try:
                with serial.Serial(port, BAUD, timeout=0.05, write_timeout=0.2) as link:
                    self.events.put(('connection', f'●  Connected · {port}'))
                    while not self.commands.empty(): self.commands.get_nowait()
                    link.write(b'STATUS\n'); pending = bytearray()
                    while not self.stop_event.is_set():
                        try:
                            while True: link.write((self.commands.get_nowait() + '\n').encode('ascii'))
                        except queue.Empty: pass
                        for byte in link.read(link.in_waiting or 1):
                            if byte == 10:
                                if len(pending) <= 512: self.events.put(('line', bytes(pending)))
                                pending.clear()
                            elif len(pending) <= 512: pending.append(byte)
            except (OSError, serial.SerialException):
                self.events.put(('connection', f'●  UART unavailable · {port}')); self.stop_event.wait(1)

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'connection': self.connection.set(value); continue
                reading = parse_reading(value)
                if reading: self.reading = reading; self.last_reading = time.monotonic(); self.draw_reading()
                try:
                    obj = json.loads(value)
                    if obj.get('type') == 'state':
                        self.mode, self.running, self.bpm = obj['mode'], obj['running'], obj['bpm']
                        self.sound_enabled = obj.get('sound') if isinstance(obj.get('sound'), bool) else None
                        self.show_mode()
                        if obj.get('error'): self.connection.set('STM32: ' + obj['error'])
                    elif obj.get('type') == 'beat': self.flash()
                except (ValueError, KeyError, TypeError): pass
        except queue.Empty: pass
        now = time.monotonic()
        if self.demo and self.running and now >= self.next_beat: self.flash(); self.next_beat = now + 60 / self.bpm
        if not self.demo and self.last_reading and now - self.last_reading > 1 and self.mode != 'metronome':
            self.reading = None; self.draw_reading(); self.last_reading = 0
        self.root.after(20, self.poll)

    def close(self): self.stop_event.set(); self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true'); parser.add_argument('--port')
    args = parser.parse_args()
    if not args.demo:
        try: import serial
        except ImportError: parser.exit(1, 'Install pyserial: python3 -m pip install pyserial\n')
    root = tk.Tk(); App(root, args.demo, args.port); root.mainloop()


if __name__ == '__main__': main()
