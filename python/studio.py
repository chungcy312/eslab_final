#!/usr/bin/env python3
"""STM32 Music Studio, UART version. Use --demo without hardware."""
import argparse
import json
import math
import queue
import threading
import time
import tkinter as tk

from tuner import BAUD, Reading, find_port, parse_reading

BG = '#f4f5f6'
CARD = '#ffffff'
TEXT = '#18262c'
MUTED = '#61767d'
ACCENT = '#178b83'


class PillButton(tk.Canvas):
    """Draw our own controls so macOS dark appearance cannot alter their colors."""
    def __init__(self, parent, label, command, width=82, primary=False, textvariable=None):
        super().__init__(parent, width=width, height=38, bg=parent.cget('bg'),
                         highlightthickness=0, bd=0, cursor='pointinghand', takefocus=True)
        self.label, self.command, self.primary = label, command, primary
        self.selected, self.enabled, self.hover = False, True, False
        self.textvariable = textvariable
        if textvariable is not None:
            textvariable.trace_add('write', lambda *_: self.draw())
        self.bind('<Configure>', lambda _e: self.draw())
        self.bind('<Enter>', lambda _e: self.set_hover(True))
        self.bind('<Leave>', lambda _e: self.set_hover(False))
        self.bind('<Button-1>', self.activate)
        self.bind('<Return>', self.activate)
        self.bind('<space>', self.activate)
        self.draw()

    def set_hover(self, value):
        self.hover = value
        self.draw()

    def activate(self, _event=None):
        if self.enabled:
            self.command()

    def configure_state(self, enabled=True, selected=False):
        self.enabled, self.selected = enabled, selected
        self.configure(cursor='pointinghand' if enabled else 'arrow')
        self.draw()

    def draw(self):
        self.delete('all')
        w, h = max(self.winfo_width(), int(self['width'])), 38
        active = self.primary or self.selected
        fill = ('#12766f' if self.hover else ACCENT) if active else ('#e1efed' if self.hover else '#edf3f2')
        color = '#ffffff' if active else TEXT
        if not self.enabled:
            fill, color = '#f1f3f3', '#a7b4b5'
        radius = 12
        self.create_polygon(1, radius, 1, 1, radius, 1, w-radius, 1, w-1, 1, w-1, radius,
                            w-1, h-radius, w-1, h-1, w-radius, h-1, radius, h-1, 1, h-1,
                            1, h-radius, smooth=True, fill=fill, outline='')
        self.create_text(w/2, h/2, text=self.textvariable.get() if self.textvariable else self.label,
                         fill=color, font=('Helvetica', 12, 'bold'))


class TempoSlider(tk.Canvas):
    def __init__(self, parent, on_change):
        super().__init__(parent, height=34, bg=CARD, highlightthickness=0, bd=0, cursor='pointinghand')
        self.value, self.on_change, self.dragging = 60, on_change, False
        self.bind('<Configure>', lambda _e: self.draw())
        self.bind('<Button-1>', self.drag)
        self.bind('<B1-Motion>', self.drag)
        self.bind('<ButtonRelease-1>', self.release)
        self.bind('<Left>', lambda _e: self.step(-1))
        self.bind('<Right>', lambda _e: self.step(1))
        self.configure(takefocus=True)

    def set(self, value):
        if not self.dragging:
            self.value = max(40, min(240, int(value)))
            self.draw()

    def drag(self, event):
        self.dragging = True
        self.focus_set()
        length = max(1, self.winfo_width() - 24)
        self.value = max(40, min(240, round(40 + 200 * (event.x - 12) / length)))
        self.draw()

    def release(self, _event):
        if self.dragging:
            self.dragging = False
            self.on_change(self.value)

    def step(self, delta):
        self.value = max(40, min(240, self.value + delta))
        self.draw()
        self.on_change(self.value)

    def draw(self):
        self.delete('all')
        end = max(13, self.winfo_width() - 12)
        x = 12 + (end - 12) * (self.value - 40) / 200
        self.create_line(12, 17, end, 17, fill='#d8e3e2', width=6, capstyle='round')
        self.create_line(12, 17, x, 17, fill=ACCENT, width=6, capstyle='round')
        self.create_oval(x-8, 9, x+8, 25, fill=ACCENT, outline=CARD, width=2)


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
        header = tk.Frame(root, bg=BG)
        header.pack(fill='x', padx=28, pady=(20, 8))
        tk.Label(header, text='Music Studio', font=('Helvetica', 23, 'bold'), bg=BG, fg=TEXT).pack(side='left')
        self.connection = tk.StringVar(value='●  Demo · no STM32' if demo else '●  Connecting…')
        tk.Label(header, textvariable=self.connection, bg=BG, fg=ACCENT, font=('Helvetica', 11)).pack(side='right')
        bar = tk.Frame(root, bg=BG)
        bar.pack(pady=8)
        self.mode_buttons = {}
        for title, mode in [('Tuner', 'TUNER'), ('Metronome', 'METRONOME'), ('Both', 'BOTH')]:
            button = PillButton(bar, title, lambda m=mode: self.send('MODE ' + m), width=125)
            button.pack(side='left', padx=4)
            self.mode_buttons[mode.lower()] = button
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
        self.sound_button = PillButton(top, '', lambda: self.send('SOUND OFF' if self.sound_enabled else 'SOUND ON'), width=150, textvariable=self.sound_text)
        self.sound_button.pack(side='right')
        row = tk.Frame(self.metro_frame, bg=CARD); row.pack(pady=5)
        self.tempo_text = tk.StringVar(value='60 BPM')
        tk.Label(row, textvariable=self.tempo_text, font=('Helvetica', 40, 'bold'), bg=CARD, fg=TEXT).pack(side='left')
        self.beat = tk.Canvas(row, width=30, height=30, bg=CARD, highlightthickness=0); self.beat.pack(side='left', padx=20)
        self.dot = self.beat.create_oval(4, 4, 26, 26, fill='#d5dfdf', outline='')
        self.scale = TempoSlider(self.metro_frame, lambda bpm: self.send(f'BPM {bpm}'))
        self.scale.pack(fill='x', padx=16, pady=4)
        controls = tk.Frame(self.metro_frame, bg=CARD); controls.pack(pady=10)
        for label, amount in [('−10', -10), ('−1', -1)]:
            PillButton(controls, label, lambda n=amount: self.adjust(n), width=64).pack(side='left', padx=4)
        self.start_text = tk.StringVar(value='Start')
        PillButton(controls, '', lambda: self.send('STOP' if self.running else 'START'), width=104, primary=True, textvariable=self.start_text).pack(side='left', padx=6)
        for label, amount in [('+1', 1), ('+10', 10)]:
            PillButton(controls, label, lambda n=amount: self.adjust(n), width=64).pack(side='left', padx=4)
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
        self.scale.set(self.bpm); self.tempo_text.set(f'{self.bpm} BPM')
        for name, button in self.mode_buttons.items(): button.configure_state(selected=name == self.mode)
        self.start_text.set('Stop' if self.running else 'Start')
        self.sound_text.set('Sound unavailable' if self.sound_enabled is None else ('Sound: ON' if self.sound_enabled else 'Sound: OFF'))
        self.sound_button.configure_state(enabled=self.sound_enabled is not None)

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
