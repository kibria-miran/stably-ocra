"""Procedural arcade sound effects synthesized in pure Python (no external assets)."""
import io
import math
import struct
import wave

import pygame
import config

SAMPLE_RATE = 22050


def _encode_wav(samples):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            val = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(val * 32767)))
        wf.writeframes(bytes(frames))
    buf.seek(0)
    return buf


def _tone(freq_start, freq_end=None, dur=0.1, vol=0.35, wave_type="sine", decay=6.0):
    if freq_end is None:
        freq_end = freq_start
    n = max(1, int(SAMPLE_RATE * dur))
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        freq = freq_start + (freq_end - freq_start) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        if wave_type == "sine":
            val = math.sin(phase)
        elif wave_type == "triangle":
            val = 2.0 / math.pi * math.asin(math.sin(phase))
        elif wave_type == "square":
            val = 0.55 if math.sin(phase) >= 0 else -0.55
        elif wave_type == "noise":
            # Deterministic lightweight pseudo-noise for explosions
            x = math.sin(i * 12.9898 + phase * 0.1) * 43758.5453
            val = (x - math.floor(x)) * 2.0 - 1.0
        else:
            val = math.sin(phase)
        attack = min(1.0, i / max(1, SAMPLE_RATE * 0.005))
        env = attack * math.exp(-decay * t)
        out.append(val * vol * env)
    return out


def _mix(*tracks):
    length = max((len(t) for t in tracks), default=0)
    out = [0.0] * length
    for track in tracks:
        for i, v in enumerate(track):
            out[i] += v
    return out


def _seq(*parts):
    out = []
    for part in parts:
        out.extend(part)
    return out


class SFXManager:
    def __init__(self):
        self.enabled = bool(config.CONFIG.get("sfx_enabled", True))
        self.volume = float(config.CONFIG.get("sfx_volume", 0.45))
        self.sounds = {}
        self.available = False
        self._init_mixer()

    def _init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self.available = True
            self._build_sounds()
        except pygame.error:
            self.available = False

    def _add(self, name, samples):
        try:
            snd = pygame.mixer.Sound(file=_encode_wav(samples))
            snd.set_volume(self.volume)
            self.sounds[name] = snd
        except pygame.error:
            pass

    def _build_sounds(self):
        self._add("type_ok", _tone(660, 740, dur=0.045, vol=0.22, wave_type="triangle", decay=9.0))
        self._add("type_err", _tone(160, 110, dur=0.09, vol=0.28, wave_type="square", decay=8.0))
        self._add("fire", _mix(
            _tone(780, 260, dur=0.14, vol=0.30, wave_type="triangle", decay=7.0),
            _tone(1200, 420, dur=0.08, vol=0.16, wave_type="sine", decay=10.0),
        ))
        self._add("hit", _mix(
            _tone(240, 70, dur=0.24, vol=0.34, wave_type="noise", decay=6.5),
            _tone(520, 780, dur=0.12, vol=0.20, wave_type="triangle", decay=7.0),
        ))
        self._add("recall_hit", _seq(
            _tone(523, 523, dur=0.06, vol=0.26, wave_type="triangle", decay=5.0),
            _tone(659, 659, dur=0.06, vol=0.26, wave_type="triangle", decay=5.0),
            _tone(784, 880, dur=0.16, vol=0.30, wave_type="triangle", decay=4.5),
        ))
        self._add("miss", _mix(
            _tone(190, 95, dur=0.28, vol=0.32, wave_type="triangle", decay=4.5),
            _tone(150, 75, dur=0.22, vol=0.20, wave_type="square", decay=5.5),
        ))
        self._add("boss_start", _seq(
            _tone(330, 330, dur=0.09, vol=0.28, wave_type="triangle", decay=4.0),
            _tone(440, 440, dur=0.09, vol=0.28, wave_type="triangle", decay=4.0),
            _tone(554, 659, dur=0.22, vol=0.32, wave_type="triangle", decay=3.5),
        ))
        self._add("boss_clear", _seq(
            _tone(523, 523, dur=0.08, vol=0.28, wave_type="triangle", decay=4.0),
            _tone(659, 659, dur=0.08, vol=0.28, wave_type="triangle", decay=4.0),
            _tone(784, 784, dur=0.08, vol=0.28, wave_type="triangle", decay=4.0),
            _tone(1047, 1047, dur=0.28, vol=0.34, wave_type="triangle", decay=3.2),
        ))
        self._add("level_clear", _seq(
            _tone(523, 523, dur=0.09, vol=0.30, wave_type="sine", decay=3.5),
            _tone(659, 659, dur=0.09, vol=0.30, wave_type="sine", decay=3.5),
            _tone(784, 784, dur=0.09, vol=0.30, wave_type="sine", decay=3.5),
            _tone(988, 988, dur=0.09, vol=0.30, wave_type="sine", decay=3.5),
            _tone(1047, 1047, dur=0.35, vol=0.35, wave_type="sine", decay=2.8),
        ))
        self._add("ui_move", _tone(520, 620, dur=0.03, vol=0.14, wave_type="sine", decay=12.0))
        self._add("ui_click", _tone(660, 880, dur=0.055, vol=0.20, wave_type="triangle", decay=9.0))

    def play(self, name):
        if not (self.enabled and self.available):
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass

    def toggle(self):
        self.enabled = not self.enabled
        return self.enabled


_sfx = None


def get_sfx():
    global _sfx
    if _sfx is None:
        _sfx = SFXManager()
    return _sfx
