#!/usr/bin/env python3
"""STM32 Music Studio. Use --ble for Bluetooth or --demo without hardware."""
import argparse
import json
import math
import queue
import threading
import time
import tkinter as tk

from tuner import BAUD, Reading, find_port, parse_reading
from rhythm_display import PATTERNS, phase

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
    def __init__(self, root, demo, port, ble=False, ble_address=None):
        self.root, self.demo, self.port = root, demo, port
        self.ble = ble
        self.connected = demo
        self.commands, self.events = queue.Queue(), queue.Queue()
        self.stop_event = threading.Event()
        self.mode, self.running, self.bpm = 'tuner', False, 60
        self.sound_enabled = True if demo else None
        self.training_threshold = 800
        self.training_pattern = 0
        self.training_ready = 0
        self.training_active = False
        self.training_result = None
        self.training_summary = ''
        self.next_beat = self.last_reading = 0
        self.last_training_beat = None
        self.reading = Reading(440, 'IN_TUNE', 'A4', 440.8, 440, 3.0) if demo else None
        root.title('Music Studio · ' + ('Demo' if demo else 'BLE' if ble else 'UART'))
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
        for title, mode in [('Tuner', 'TUNER'), ('Metronome', 'METRONOME'), ('Both', 'BOTH'), ('Training', 'TRAINING')]:
            button = PillButton(bar, title, lambda m=mode: self.send('MODE ' + m), width=108)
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
        self.training_frame = tk.Frame(self.body, bg=CARD, padx=20, pady=14, highlightbackground='#dfe7e7', highlightthickness=1)
        training_header = tk.Frame(self.training_frame, bg=CARD); training_header.pack(fill='x', pady=8)
        tk.Label(training_header, text='RHYTHM TRAINING', font=('Helvetica', 16, 'bold'), bg=CARD, fg=ACCENT).pack(side='left')
        self.training_sound_button = PillButton(training_header, '', lambda: self.send('SOUND OFF' if self.sound_enabled else 'SOUND ON'), width=150, textvariable=self.sound_text)
        self.training_sound_button.pack(side='right')
        self.training_tempo_text = tk.StringVar(value='60 BPM')
        tk.Label(self.training_frame, textvariable=self.training_tempo_text, font=('Helvetica', 32, 'bold'), bg=CARD, fg=TEXT).pack(pady=6)
        tempo_buttons = tk.Frame(self.training_frame, bg=CARD); tempo_buttons.pack(pady=4)
        self.training_tempo_buttons = []
        for label, amount in [('−10', -10), ('−1', -1), ('+1', 1), ('+10', 10)]:
            button = PillButton(tempo_buttons, label, lambda n=amount: self.adjust(n), width=64)
            button.pack(side='left', padx=4); self.training_tempo_buttons.append(button)
        self.rhythm_guide_visible = True
        self.rhythm_toggle_text = tk.StringVar(value='節拍引導：開')
        PillButton(self.training_frame, '', self.toggle_rhythm_guide, width=150,
                   textvariable=self.rhythm_toggle_text).pack(pady=(8, 0))
        guide_slot = tk.Frame(self.training_frame, bg=CARD); guide_slot.pack(fill='x')
        self.rhythm_guide_frame = tk.Frame(guide_slot, bg=CARD); self.rhythm_guide_frame.pack(fill='x')
        self.rhythm_label = tk.StringVar(value=PATTERNS[0][0])
        tk.Label(self.rhythm_guide_frame, textvariable=self.rhythm_label, bg=CARD, fg=MUTED, font=('Helvetica', 11)).pack(pady=(8, 0))
        self.rhythm_canvas = tk.Canvas(self.rhythm_guide_frame, height=60, bg=CARD, highlightthickness=0)
        self.rhythm_canvas.pack(fill='x', padx=12)
        self.rhythm_canvas.bind('<Configure>', lambda _event: self.draw_rhythm())
        tk.Label(self.rhythm_guide_frame, text='青綠點為拍手目標 · 畫面可能稍有延遲', bg=CARD, fg=MUTED, font=('Helvetica', 10)).pack()
        tk.Label(self.training_frame, text='選擇節奏開始，先安靜聽四拍預備', bg=CARD, fg=MUTED, font=('Helvetica', 12)).pack(pady=(12,4))
        exercises = tk.Frame(self.training_frame, bg=CARD); exercises.pack()
        for label, command in [('Offbeat', 'TRAIN'), ('Triplet', 'TRAIN 3'), ('Horse 1–4', 'TRAIN 14'), ('Horse 1–2', 'TRAIN 12')]:
            PillButton(exercises, label, lambda c=command: self.send(c), width=100).pack(side='left', padx=3)
        training_controls = tk.Frame(self.training_frame, bg=CARD); training_controls.pack(pady=10)
        PillButton(training_controls, '麥克風測試', lambda: self.send('MIC'), width=110).pack(side='left', padx=3)
        PillButton(training_controls, '停止', lambda: self.send('STOP'), width=70, primary=True).pack(side='left', padx=3)
        PillButton(training_controls, '−', lambda: self.send(f'THRESH {max(10, self.training_threshold - 100)}'), width=48).pack(side='left', padx=3)
        self.threshold_text = tk.StringVar(value='門檻 800')
        tk.Label(training_controls, textvariable=self.threshold_text, bg=CARD, fg=TEXT, font=('Helvetica', 12)).pack(side='left', padx=4)
        PillButton(training_controls, '+', lambda: self.send(f'THRESH {min(30000, self.training_threshold + 100)}'), width=48).pack(side='left', padx=3)
        self.training_text = tk.StringVar(value='預備 0 / 4')
        tk.Label(self.training_frame, textvariable=self.training_text, font=('Helvetica', 16, 'bold'), bg=CARD, fg=ACCENT, justify='center').pack(pady=15)
        tk.Label(self.training_frame, text='訓練使用板載麥克風，調音與語音辨識會暫停', bg=CARD, fg=MUTED, font=('Helvetica', 11)).pack()
        self.show_mode(); self.draw_reading()
        if not demo:
            if ble:
                from ble_transport import ble_worker
                threading.Thread(target=ble_worker, args=(self.commands, self.events, self.stop_event, ble_address), daemon=True).start()
            else:
                threading.Thread(target=self.serial_worker, daemon=True).start()
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.poll()

    def toggle_rhythm_guide(self):
        self.rhythm_guide_visible = not self.rhythm_guide_visible
        self.rhythm_toggle_text.set('節拍引導：開' if self.rhythm_guide_visible else '節拍引導：關')
        if self.rhythm_guide_visible:
            self.rhythm_guide_frame.pack(fill='x')
            self.draw_rhythm()
        else:
            self.rhythm_guide_frame.pack_forget()

    def draw_rhythm(self):
        canvas = self.rhythm_canvas
        canvas.delete('all')
        if self.training_pattern not in PATTERNS:
            self.rhythm_label.set('麥克風測試')
            return
        title, markers = PATTERNS[self.training_pattern]
        self.rhythm_label.set(title)
        left, right, y = 24, max(25, canvas.winfo_width() - 24), 20
        canvas.create_line(left, y, right, y, fill='#d8e3e2', width=5, capstyle='round')
        for fraction, label, target in markers:
            x = left + fraction * (right - left)
            color = (ACCENT if self.training_active else '#8fc5bf') if target else '#aab9b8'
            canvas.create_oval(x-5, y-5, x+5, y+5, fill=color, outline='')
            canvas.create_text(x, 43, text=label, fill=color, font=('Helvetica', 11, 'bold'))
        progress = phase(time.monotonic(), self.last_training_beat, self.bpm,
                         self.running and self.mode == 'training')
        if progress is not None:
            x = left + progress * (right-left)
            canvas.create_oval(x-9, y-9, x+9, y+9, fill=ACCENT, outline=CARD, width=2)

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
        self.tuner_frame.pack_forget(); self.metro_frame.pack_forget(); self.training_frame.pack_forget()
        if self.mode in ('tuner', 'both'): self.tuner_frame.pack(fill='both', expand=True, pady=(0, 6))
        if self.mode in ('metronome', 'both'): self.metro_frame.pack(fill='both', expand=True, pady=(6, 0))
        if self.mode == 'training': self.training_frame.pack(fill='both', expand=True)
        self.training_tempo_text.set(f'{self.bpm} BPM')
        self.threshold_text.set(f'門檻 {self.training_threshold}')
        self.scale.set(self.bpm); self.tempo_text.set(f'{self.bpm} BPM')
        for name, button in self.mode_buttons.items(): button.configure_state(selected=name == self.mode)
        self.start_text.set('Stop' if self.running else 'Start')
        self.sound_text.set('Sound unavailable' if self.sound_enabled is None else ('Sound: ON' if self.sound_enabled else 'Sound: OFF'))
        self.sound_button.configure_state(enabled=self.sound_enabled is not None)
        self.training_sound_button.configure_state(enabled=self.sound_enabled is not None)
        for button in self.training_tempo_buttons: button.configure_state(enabled=not self.running)

    def send(self, cmd):
        if cmd in ('TRAIN', 'TRAIN 3', 'TRAIN 14', 'TRAIN 12'):
            self.last_training_beat = None
        if self.demo:
            if cmd.startswith('MODE '):
                new_mode = cmd.split()[1].lower()
                if new_mode in ('tuner', 'training') or self.mode in ('tuner', 'training'): self.running = False
                self.mode = new_mode
            elif cmd.startswith('THRESH '): self.training_threshold = int(cmd.split()[1])
            elif cmd == 'MIC': self.mode = 'training'; self.running = False; self.training_pattern = 4; self.last_training_beat = None; self.training_text.set('麥克風測試 · 無板示範')
            elif cmd in ('TRAIN', 'TRAIN 3', 'TRAIN 14', 'TRAIN 12'):
                self.mode = 'training'; self.running = True; self.training_ready = 0; self.training_active = False; self.training_pattern = {'TRAIN': 0, 'TRAIN 3': 1, 'TRAIN 14': 2, 'TRAIN 12': 3}[cmd]; self.training_summary = ''; self.training_text.set('預備 0 / 4'); self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd.startswith('BPM '): self.bpm = int(cmd.split()[1]); self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'START' and self.mode != 'tuner': self.running = True; self.next_beat = time.monotonic() + 60 / self.bpm
            elif cmd == 'STOP': self.running = False
            elif cmd == 'SOUND ON': self.sound_enabled = True
            elif cmd == 'SOUND OFF': self.sound_enabled = False
            self.show_mode()
        elif not self.ble or self.connected: self.commands.put(cmd)

    def flash(self):
        if self.mode == 'training' and self.running:
            self.last_training_beat = time.monotonic()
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
                if kind == 'connection':
                    self.connection.set(value)
                    if self.ble: self.connected = value.startswith('●  Connected')
                    continue
                reading = parse_reading(value)
                if reading: self.reading = reading; self.last_reading = time.monotonic(); self.draw_reading()
                try:
                    obj = json.loads(value)
                    if obj.get('type') == 'state':
                        previous = (self.mode, self.running, self.bpm)
                        self.mode, self.running, self.bpm = obj['mode'], obj['running'], obj['bpm']
                        if self.mode != 'training' or not self.running or previous != (self.mode, self.running, self.bpm):
                            self.last_training_beat = None
                        self.sound_enabled = obj.get('sound') if isinstance(obj.get('sound'), bool) else None
                        self.show_mode()
                        if obj.get('error'): self.connection.set('STM32: ' + obj['error'])
                    elif obj.get('type') == 'training':
                        self.training_pattern = obj['pattern']; self.training_threshold = obj['threshold']
                        self.training_ready = obj['ready']; self.training_active = bool(obj['active'])
                        self.threshold_text.set(f"門檻 {self.training_threshold}")
                        if self.training_pattern == 4:
                            self.training_text.set(f"麥克風峰值 {obj['peak']} · 拍手速度 {obj['estimated_bpm']} BPM")
                        else:
                            text = ('已停止' if not self.running else ('GO · 按節奏拍手' if obj['active'] else f"預備 {obj['ready']} / 4"))
                            if obj['has_result']:
                                rating = ('EXTRA' if obj['rating'] == 3 and obj['error_ms'] == 10001 else ('PERFECT', 'GREAT', 'GOOD', 'MISS')[min(3, obj['rating'])])
                                error = '' if obj['rating'] == 3 else f"  {obj['error_ms']:+d} ms"
                                text += f"\n{rating}{error}\n{obj['score_tenths'] / 10:.1f} / 100 · Combo {obj['combo']} · Max {obj['max_combo']} · {obj['total']} 次"
                            if not self.running and self.training_summary: text += '\n' + self.training_summary
                            self.training_text.set(text)
                    elif obj.get('type') == 'training_summary':
                        self.training_summary = f"PERFECT {obj['perfect']} · GREAT {obj['great']} · GOOD {obj['good']} · MISS / EXTRA {obj['miss']}"
                        if obj['hits']:
                            self.training_summary += f"\n平均偏差 {obj['mean_tenths']/10:+.1f} ms · 平均絕對誤差 {obj['mean_abs_tenths']/10:.1f} ms · 標準差 {obj['sd_tenths']/10:.1f} ms"
                        else:
                            self.training_summary += '\n沒有偵測到拍手，請檢查麥克風與門檻。'
                    elif obj.get('type') == 'beat': self.flash()
                except (ValueError, KeyError, TypeError): pass
        except queue.Empty: pass
        now = time.monotonic()
        if self.demo and self.running and now >= self.next_beat:
            self.flash(); self.next_beat = now + 60 / self.bpm
            if self.mode == 'training':
                self.training_ready += 1
                self.training_active = self.training_ready > 4
                self.training_text.set(f'預備 {self.training_ready} / 4' if self.training_ready <= 4 else 'GO · 無板示範，不會偵測拍手')
        if self.mode == 'training' and self.rhythm_guide_visible: self.draw_rhythm()
        if not self.demo and self.last_reading and now - self.last_reading > 1 and self.mode != 'metronome':
            self.reading = None; self.draw_reading(); self.last_reading = 0
        self.root.after(20, self.poll)

    def close(self): self.stop_event.set(); self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--demo', action='store_true')
    mode.add_argument('--ble', action='store_true', help='Connect to MusicStudio using BLE')
    parser.add_argument('--port', help='UART port (for example COM3)')
    parser.add_argument('--ble-address', help='Optional BLE device address or identifier')
    args = parser.parse_args()
    if args.ble_address and not args.ble: parser.error('--ble-address requires --ble')
    if args.port and (args.demo or args.ble): parser.error('--port is only for UART mode')
    if args.ble:
        try: import bleak
        except ImportError: parser.exit(1, 'Install bleak: python -m pip install bleak\n')
    elif not args.demo:
        try: import serial
        except ImportError: parser.exit(1, 'Install pyserial: python3 -m pip install pyserial\n')
    root = tk.Tk(); App(root, args.demo, args.port, args.ble, args.ble_address); root.mainloop()


if __name__ == '__main__': main()
