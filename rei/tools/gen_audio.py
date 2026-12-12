#!/usr/bin/env python3
"""Synthesises all game audio as 16-bit mono WAV files (22.05 kHz). Needs numpy only."""
import os
import wave
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "audio")
os.makedirs(OUT, exist_ok=True)
SR = 22050
rng = np.random.default_rng(42)


def save(name, data, gain=0.9):
    data = np.asarray(data, np.float32)
    peak = max(1e-6, float(np.max(np.abs(data))))
    data = data / peak * gain
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def t_(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, a=0.005, d=0.1, sustain=0.0, r=0.0):
    e = np.ones(n, np.float32)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    nd = max(1, int(d * SR))
    seg = e[na:na + nd]
    e[na:na + nd] = np.linspace(1, sustain, len(seg)) if len(seg) else seg
    e[na + nd:] = sustain
    if r > 0:
        nr = int(r * SR)
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = (1 - a) * x[i] + a * prev
        y[i] = prev
    return y


def fast_lp(x, k):
    """moving-average low-pass (fast)"""
    k = max(1, min(int(k), len(x)))
    c = np.cumsum(np.insert(x, 0, 0))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k - 1, y[0]), y])


def noise(n):
    return rng.standard_normal(n).astype(np.float32)


def saw(f, t):
    return 2 * ((f * t) % 1.0) - 1


def square(f, t):
    return np.sign(np.sin(2 * np.pi * f * t))


def distort(x, drive):
    return np.tanh(x * drive)


# --------------------------------------------------------------- SFX
def sfx_swing(name, dur, f0, f1, vol=1.0):
    n = int(SR * dur)
    x = noise(n)
    sweep = np.linspace(f0, f1, n)
    # band-pass-ish: low-pass noise at moving cutoff approximated by blocks
    out = np.zeros(n, np.float32)
    block = 256
    for i in range(0, n, block):
        k = max(2, int(SR / max(200, sweep[min(i, n - 1)]) * 1.2))
        seg = x[i:i + block + k]
        res = fast_lp(seg, k)
        m = min(block, n - i, len(res))
        out[i:i + m] = res[:m]
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    save(name, out * e * vol)


def sfx_hit(name, dur=0.28, base=110, crunch=1.0):
    t = t_(dur)
    n = len(t)
    thud = np.sin(2 * np.pi * (base * np.exp(-t * 14)) * t) * np.exp(-t * 16)
    snap = noise(n) * np.exp(-t * 55) * 0.9 * crunch
    chord = (saw(196, t) + saw(196 * 1.5, t) + saw(196 * 2.0, t)) * 0.2 * np.exp(-t * 11)
    x = thud * 1.4 + snap + distort(chord, 4) * 0.6
    save(name, x)


def sfx_guitar_hit(name, dur=0.6, root=82.4):
    t = t_(dur)
    f = [root, root * 1.5, root * 2.0, root * 3.0]
    x = sum(saw(fi * (1 + 0.003 * np.sin(2 * np.pi * 5 * t)), t) for fi in f)
    x = distort(x * 0.5, 6.0) * np.exp(-t * 5.0)
    x += noise(len(t)) * np.exp(-t * 90) * 0.7
    save(name, x)


def sfx_step(name, base, variant):
    t = t_(0.12)
    x = noise(len(t)) * np.exp(-t * 55)
    x = fast_lp(x, 6 + variant * 2) * 2.5
    x += np.sin(2 * np.pi * base * t) * np.exp(-t * 40) * 0.6
    save(name, x, 0.7)


def sfx_dodge(name):
    sfx_swing(name, 0.28, 3200, 900, 1.0)


def sfx_growl(name, dur, f0, f1, rough=1.0):
    t = t_(dur)
    f = np.linspace(f0, f1, len(t))
    ph = np.cumsum(f) / SR
    x = square(1.0, ph) * 0.0
    x = np.sign(np.sin(2 * np.pi * ph)) * 0.5 + np.sin(2 * np.pi * ph * 2.01) * 0.3
    x *= (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t * rough))
    x += noise(len(t)) * 0.25
    x = fast_lp(x, 5)
    x *= env(len(t), 0.02, dur * 0.6, 0.2, 0.1)
    save(name, distort(x * 3, 1.5))


def sfx_parry(name):
    t = t_(0.5)
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((880, 1), (1320, 0.6), (2110, 0.4), (3140, 0.25)))
    x *= np.exp(-t * 7)
    x += noise(len(t)) * np.exp(-t * 80) * 0.8
    save(name, x)


def sfx_hurt(name):
    t = t_(0.35)
    x = (noise(len(t)) * np.exp(-t * 20) + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 9) * 2.0)
    x += saw(220 * np.exp(-t * 3), t) * np.exp(-t * 14) * 0.7
    save(name, distort(x, 1.6))


def sfx_pickup(name):
    t = t_(0.6)
    x = np.zeros_like(t)
    for i, f in enumerate((660, 880, 1320, 1760)):
        s = int(i * 0.07 * SR)
        seg = np.sin(2 * np.pi * f * t[: len(t) - s]) * np.exp(-t[: len(t) - s] * 7)
        x[s:] += seg
    save(name, x)


def sfx_death(name):
    t = t_(1.2)
    x = saw(90 * np.exp(-t * 0.8), t) * np.exp(-t * 2.2) + noise(len(t)) * np.exp(-t * 3) * 0.4
    save(name, distort(fast_lp(x, 4) * 3, 1.4))


def sfx_ui(name, f=520):
    t = t_(0.12)
    save(name, np.sin(2 * np.pi * f * t) * np.exp(-t * 30))


# --------------------------------------------------------------- loops
def crossfade_loop(x, fade):
    n = len(x)
    f = int(fade * SR)
    head = x[:f].copy()
    tail = x[n - f:].copy()
    ramp = np.linspace(0, 1, f)
    blended = tail * (1 - ramp) + head * ramp
    return np.concatenate([blended, x[f:n - f]])


def rain_loop(name, dur=8.0):
    n = int(SR * (dur + 1.0))
    x = noise(n)
    hiss = x - fast_lp(x, 3)
    body = fast_lp(x, 12) * 0.7
    drops = np.zeros(n, np.float32)
    for _ in range(int(60 * dur)):
        i = rng.integers(0, n - 400)
        d = noise(300) * np.exp(-np.arange(300) / 40.0)
        drops[i:i + 300] += d * rng.uniform(0.3, 1.0)
    out = hiss * 0.6 + body * 0.9 + fast_lp(drops, 2) * 0.8
    out = crossfade_loop(out, 1.0)
    save(name, out, 0.55)


def wind_ambience(name, dur=16.0):
    n = int(SR * (dur + 2.0))
    x = noise(n)
    low = fast_lp(x, 60)
    t = np.arange(n) / SR
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * (1.0 / 7.0) * t + 1.0) * np.sin(2 * np.pi * (1.0 / 11.0) * t)
    howl = fast_lp(x, 18) * (0.4 + 0.6 * np.sin(2 * np.pi * 0.13 * t) ** 2)
    out = low * mod * 1.6 + howl * 0.7
    out += np.sin(2 * np.pi * 43.65 * t) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    out = crossfade_loop(out, 2.0)
    save(name, out, 0.6)


def music_explore(name, dur=32.0):
    """Dark ambient: low drone, slow minor pad, sparse reverb-ish guitar notes."""
    n = int(SR * (dur + 2.0))
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    out += np.sin(2 * np.pi * 55.0 * t) * 0.5 + np.sin(2 * np.pi * 55.0 * 2.003 * t) * 0.15
    chords = [(110.0, 130.8, 164.8), (98.0, 123.5, 146.8), (87.3, 110.0, 130.8), (98.0, 116.5, 146.8)]
    seg = dur / len(chords)
    for ci, ch in enumerate(chords):
        s = int(ci * seg * SR)
        e = int((ci + 1) * seg * SR) + int(2 * SR)
        e = min(e, n)
        tt = t[s:e] - t[s]
        pad = np.zeros(e - s, np.float32)
        for f in ch:
            pad += (saw(f, tt) + saw(f * 1.004, tt)) * 0.06
        pad = fast_lp(pad, 28)
        pad *= np.sin(np.linspace(0, np.pi, e - s)) ** 1.2
        out[s:e] += pad * 1.6
    # sparse guitar notes with long decay
    notes = [(2.0, 220.0), (7.5, 196.0), (12.0, 164.8), (17.5, 146.8), (22.0, 196.0), (27.0, 130.8)]
    for st, f in notes:
        s = int(st * SR)
        tt = np.arange(int(5.0 * SR)) / SR
        tone = (saw(f, tt) * 0.5 + np.sin(2 * np.pi * f * 2 * tt) * 0.3) * np.exp(-tt * 1.1)
        tone = fast_lp(distort(tone, 2.5), 6)
        # fake delay
        for k, g in ((0.45, 0.5), (0.9, 0.3), (1.35, 0.18)):
            d = int(k * SR)
            tone[d:] += tone[:-d] * g
        end = min(n, s + len(tone))
        out[s:end] += tone[: end - s] * 0.35
    out = crossfade_loop(out, 2.0)
    save(name, out, 0.7)


def music_combat(name, dur=16.0):
    """Industrial combat layer: kick/noise hits and a distorted low riff at 96 BPM."""
    bpm = 96
    beat = 60.0 / bpm
    n = int(SR * (dur + 1.0))
    out = np.zeros(n, np.float32)
    t_all = np.arange(n) / SR
    total_beats = int(dur / beat) + 2
    riff = [82.4, 82.4, 98.0, 82.4, 73.4, 82.4, 110.0, 98.0]
    for b in range(total_beats):
        s = int(b * beat * SR)
        if s >= n - SR // 2:
            break
        k = np.arange(int(0.35 * SR)) / SR
        kick = np.sin(2 * np.pi * (140 * np.exp(-k * 18) + 45) * k) * np.exp(-k * 9)
        if b % 2 == 0:
            e = min(n, s + len(kick))
            out[s:e] += kick[: e - s] * 1.2
        if b % 4 == 2:
            sn = noise(int(0.25 * SR)) * np.exp(-np.arange(int(0.25 * SR)) / SR * 22)
            e = min(n, s + len(sn))
            out[s:e] += fast_lp(sn, 2)[: e - s] * 0.8
        hat = noise(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90)
        e = min(n, s + len(hat))
        out[s:e] += (hat - fast_lp(hat, 4))[: e - s] * 0.35
        # riff on 8th notes
        for h in range(2):
            ss = s + int(h * beat / 2 * SR)
            f = riff[(b * 2 + h) % len(riff)]
            ln = int(beat / 2 * SR * 0.9)
            tt = np.arange(ln) / SR
            note = distort((saw(f, tt) + saw(f * 1.01, tt) * 0.6 + saw(f * 2, tt) * 0.3) * 0.7, 7.0)
            note = fast_lp(note, 3) * np.exp(-tt * 3.0)
            e = min(n, ss + ln)
            out[ss:e] += note[: e - ss] * 0.5
    out = crossfade_loop(out, 1.0)
    save(name, out, 0.75)


def main():
    sfx_swing("swing_light.wav", 0.22, 3600, 1200)
    sfx_swing("swing_heavy.wav", 0.42, 1800, 500, 1.2)
    sfx_swing("whoosh_charge.wav", 0.5, 400, 2400, 0.6)
    sfx_hit("hit_flesh.wav", 0.3, 120)
    sfx_hit("hit_heavy.wav", 0.45, 80, 1.3)
    sfx_guitar_hit("guitar_hit.wav", 0.7, 82.4)
    sfx_guitar_hit("guitar_hit_heavy.wav", 1.0, 65.4)
    sfx_dodge("dodge.wav")
    sfx_parry("parry.wav")
    sfx_hurt("player_hurt.wav")
    sfx_death("player_death.wav")
    sfx_growl("husk_idle.wav", 0.9, 70, 62, 1.0)
    sfx_growl("husk_attack.wav", 0.6, 95, 60, 1.6)
    sfx_growl("husk_hurt.wav", 0.4, 130, 80, 1.2)
    sfx_growl("husk_death.wav", 1.1, 90, 40, 0.8)
    sfx_pickup("pickup.wav")
    sfx_ui("ui_click.wav", 520)
    sfx_ui("ui_open.wav", 380)
    for i in range(3):
        sfx_step("step_%d.wav" % (i + 1), 90 + i * 14, i)
    rain_loop("rain_loop.wav")
    wind_ambience("wind_loop.wav")
    music_explore("music_explore.wav")
    music_combat("music_combat.wav")
    print("audio done")


if __name__ == "__main__":
    main()
