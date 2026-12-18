"""Tiếng cho độ xe + trường đua (thuần numpy/scipy, sinh bằng code):
  sfx_backfire.wav  pô xăng lửa nổ "bụp" (nổ ngắn trầm + tiếng nổ lốp bốp)
  sfx_rev.wav       rồ ga thử xe trong tiệm (máy hú lên rồi hạ)
  sfx_wrench.wav    siết ốc cờ lê cóc (tạch tạch kim loại)
  sfx_spray.wav     xịt sơn (xì nhiễu cao)
  sfx_punch.wav     đấm trúng (bịch trầm)
  sfx_kick.wav      đạp trúng (bịch + sột)
  sfx_crash.wav     té xe (trượt rào rạo + loảng xoảng kim loại)
  sfx_whoosh.wav    vượt sát (gió vụt)
Chạy: python tools/audio/gen_bike_audio.py  → game/audio/
"""
import os
import wave

import numpy as np
from scipy import signal

SR = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "game", "audio"))
rng = np.random.default_rng(20261215)


def lp(x, f, order=2):
    sos = signal.butter(order, f, "low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, "high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def env(n, attack, decay):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / decay)


def write(name, x, peak=0.85):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    fade = int(SR * 0.004)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    pcm = (np.clip(x, -1, 1) * 32000).astype(np.int16)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def backfire():
    n = int(SR * 0.5)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 30)) * t) * env(n, 0.002, 0.07)
    crack = hp(rng.standard_normal(n), 900) * env(n, 0.0005, 0.018)
    pops = np.zeros(n)
    for k in range(3):
        p = int(SR * (0.06 + k * 0.07 + rng.uniform(0, 0.02)))
        ln = int(SR * 0.05)
        pops[p:p + ln] += lp(rng.standard_normal(ln), 1800) * env(ln, 0.0005, 0.012) * (0.6 - k * 0.15)
    return np.tanh((boom * 1.2 + crack * 0.6 + pops) * 2.0)


def rev():
    n = int(SR * 1.6)
    t = np.arange(n) / SR
    rpm = np.interp(t, [0, 0.15, 0.7, 1.0, 1.6], [38, 40, 150, 120, 45])
    phase = 2 * np.pi * np.cumsum(rpm) / SR
    saw = (phase / (2 * np.pi)) % 1.0 * 2 - 1
    pulse = np.sign(np.sin(phase)) * 0.5
    x = lp(saw * 0.6 + pulse * 0.4, 1600) + lp(rng.standard_normal(n), 3000) * 0.08 * (rpm / 150)
    x *= np.interp(t, [0, 0.05, 1.4, 1.6], [0, 1, 0.8, 0])
    return np.tanh(x * 2.2)


def wrench():
    n = int(SR * 0.9)
    x = np.zeros(n)
    for k in range(6):
        p = int(SR * (0.04 + k * 0.13))
        ln = int(SR * 0.09)
        tt = np.arange(ln) / SR
        ring = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((2300, 0.5), (3900, 0.35), (5600, 0.2)))
        click = hp(rng.standard_normal(ln), 2500) * 0.6
        x[p:p + ln] += (ring + click) * env(ln, 0.0005, 0.02)
    return x


def spray():
    n = int(SR * 0.8)
    t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 3000, 9000) * np.interp(t, [0, 0.04, 0.7, 0.8], [0, 1, 0.9, 0])
    return x


def punch():
    n = int(SR * 0.25)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (110 * np.exp(-t * 18) + 50) * t) * env(n, 0.001, 0.05)
    slap = bp(rng.standard_normal(n), 600, 3500) * env(n, 0.0005, 0.015)
    return np.tanh((thud * 1.4 + slap * 0.7) * 1.8)


def kick():
    n = int(SR * 0.32)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (90 * np.exp(-t * 14) + 42) * t) * env(n, 0.002, 0.08)
    scrape = bp(rng.standard_normal(n), 300, 2000) * env(n, 0.002, 0.04)
    return np.tanh((thud * 1.5 + scrape * 0.5) * 1.8)


def crash():
    n = int(SR * 1.4)
    t = np.arange(n) / SR
    skid = bp(rng.standard_normal(n), 500, 4000) * np.interp(t, [0, 0.05, 0.9, 1.4], [0, 0.6, 0.4, 0])
    x = skid
    for k in range(5):
        p = int(SR * (0.05 + k * 0.17 + rng.uniform(0, 0.05)))
        ln = int(SR * 0.35)
        tt = np.arange(ln) / SR
        fs = rng.uniform(600, 2600, 3)
        clang = sum(np.sin(2 * np.pi * f * tt) for f in fs) / 3.0
        x[p:p + ln] += (clang * 0.6 + hp(rng.standard_normal(ln), 1500) * 0.5) * env(ln, 0.0005, 0.06) * (1.0 - k * 0.15)
    thump = np.sin(2 * np.pi * 55 * t) * env(n, 0.002, 0.12)
    return np.tanh((x + thump) * 1.6)


def whoosh():
    n = int(SR * 0.6)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    # quét băng thông: thấp → cao → thấp
    for i, (lo, hi) in enumerate(((300, 900), (700, 2000), (1500, 4000))):
        w = np.exp(-((t - (0.15 + i * 0.1)) ** 2) / 0.006)
        out += bp(noise, lo, hi) * w
    return out


if __name__ == "__main__":
    for name, fn in (("sfx_backfire.wav", backfire), ("sfx_rev.wav", rev), ("sfx_wrench.wav", wrench),
                     ("sfx_spray.wav", spray), ("sfx_punch.wav", punch), ("sfx_kick.wav", kick),
                     ("sfx_crash.wav", crash), ("sfx_whoosh.wav", whoosh)):
        write(name, fn())
    print("ok")
