"""Sinh tiếng mưa (amb_rain.wav, lặp liền) và tiếng sấm (sfx_thunder.wav) cho hệ thời tiết (game/sim/weather.gd).
Thuần numpy: nhiễu hồng lọc + giọt nước rời rạc; sấm = nhiễu nâu với bao âm nổ rồi rền. Chạy: python tools/audio/gen_weather_audio.py
"""
import wave
import numpy as np

SR = 22050
rng = np.random.default_rng(20261214)


def lowpass(x, a):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def write(path, stereo):
    data = np.clip(stereo, -1.0, 1.0)
    pcm = (data * 32000).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.reshape(-1).tobytes())


def rain(seconds=8.0):
    n = int(SR * seconds)
    chans = []
    for c in range(2):
        white = rng.standard_normal(n)
        # "hiss" mưa: nhiễu trắng qua thông cao nhẹ + thông thấp mềm → tiếng xào xạc
        lo = lowpass(white, 0.35)
        hiss = lo - lowpass(lo, 0.02)
        # rền nền (mưa rơi xa)
        rumble = lowpass(white, 0.015) * 3.0
        x = hiss * 0.45 + rumble * 0.25
        # giọt rơi lách tách
        drops = np.zeros(n)
        for _ in range(int(seconds * 140)):
            p = rng.integers(0, n - 400)
            ln = rng.integers(60, 300)
            env = np.exp(-np.linspace(0, 6, ln))
            f = rng.uniform(1800, 5200)
            t = np.arange(ln) / SR
            drops[p:p + ln] += np.sin(2 * np.pi * f * t) * env * rng.uniform(0.05, 0.22)
        x += drops
        chans.append(x)
    st = np.stack(chans, axis=1)
    # nối vòng: crossfade 0,5 s đầu/cuối
    fade = int(SR * 0.5)
    ramp = np.linspace(0, 1, fade)[:, None]
    st[:fade] = st[:fade] * ramp + st[-fade:] * (1 - ramp)
    st = st[:-fade]
    st /= np.max(np.abs(st)) / 0.6
    return st


def thunder(seconds=4.5):
    n = int(SR * seconds)
    chans = []
    for c in range(2):
        white = rng.standard_normal(n)
        brown = np.cumsum(white)
        brown -= lowpass(brown, 0.002)
        brown /= np.max(np.abs(brown))
        t = np.linspace(0, seconds, n)
        crack = np.exp(-t * 9.0) * lowpass(white, 0.5) * 0.6
        roll = (1 - np.exp(-t * 6)) * np.exp(-t * 0.9) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.3 * t + c))
        chans.append(brown * roll + crack)
    st = np.stack(chans, axis=1)
    st /= np.max(np.abs(st)) / 0.9
    return st


if __name__ == "__main__":
    write("game/audio/amb_rain.wav", rain())
    write("game/audio/sfx_thunder.wav", thunder())
    print("ok")
