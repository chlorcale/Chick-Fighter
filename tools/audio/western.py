"""Nhạc chiến thắng miền Viễn Tây cho Gà ác cao bồi (jingle_victory_western.wav) – tổng hợp hoàn toàn bằng code.

Giai điệu tự sáng tác, chỉ mượn KHÔNG KHÍ nhạc cao bồi / spaghetti western: roi quất + đạn bay, guitar điện rung
tremolo vang lò xo, guitar mộc quạt chả nhịp phi ngựa, tiếng huýt sáo, kèn trumpet kiểu mariachi, chuông nhà thờ, trống
trầm. La thứ, ~11 giây, không loop.

	python tools/audio/generate_audio.py <project_root> --only jingle_victory_western
"""
from __future__ import annotations

import numpy as np

import dsp
from dsp import TAU, hz, rng, lp, hp, bp

SR = 24000
BPM = 104.0
BEAT = 60.0 / BPM

NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def m(name: str) -> float:
	"""'A4', 'C#5', 'Bb3' → số MIDI."""
	n = NOTES[name[0]]
	i = 1
	while i < len(name) and name[i] in "#b":
		n += 1 if name[i] == "#" else -1
		i += 1
	return float(n + 12 * (int(name[i:]) + 1))


def _t(n: int) -> np.ndarray:
	return np.arange(n) / SR


# ------------------------------------------------------------------ nhạc cụ

def twang(freq: float, dur: float, vel: float = 0.8, seed: int = 0) -> np.ndarray:
	"""Guitar điện baritone (Karplus–Strong) – tiếng 'tưng' cao bồi, hơi bão hoà."""
	g = rng(seed)
	n = int(dur * SR)
	period = SR / freq
	p = int(period)
	frac = period - p
	buf = g.uniform(-1, 1, p)
	buf = lp(buf, 3800.0, SR, 1)
	out = np.zeros(n)
	idx = 0
	prev = 0.0
	decay = 0.9965
	for i in range(n):
		a = buf[idx]
		b = buf[(idx + 1) % p]
		v = (1.0 - frac) * a + frac * b
		out[i] = v
		nv = decay * 0.5 * (v + prev)
		prev = v
		buf[idx] = nv
		idx = (idx + 1) % p
	out = np.tanh(out * 2.2) * 0.6
	out = dsp.peq(out, SR, 1400.0, 5.0, 1.2)
	env = np.minimum(1.0, _t(n) / 0.004) * np.exp(-_t(n) / max(dur * 0.55, 0.3))
	return dsp.fades(out * env * vel, SR, 0.002, 0.08)


def tremolo(x: np.ndarray, rate: float = 7.0, depth: float = 0.55) -> np.ndarray:
	t = _t(x.shape[-1])
	return x * (1.0 - depth * 0.5 * (1.0 + np.sin(TAU * rate * t)))


def steel(freq: float, dur: float, vel: float = 0.6, seed: int = 0) -> np.ndarray:
	"""Dây guitar mộc (modal, sáng)."""
	g = rng(seed)
	n = int(dur * SR)
	t = _t(n)
	out = np.zeros(n)
	norm = 0.0
	for k in range(1, 14):
		f = freq * k * np.sqrt(1.0 + 8e-5 * k * k)
		if f > 0.45 * SR:
			break
		a = abs(np.sin(np.pi * k * 0.17)) / k ** 0.9
		tau = 1.6 * (110.0 / freq) ** 0.4 / (1.0 + 0.35 * (k - 1))
		out += a * np.exp(-t / tau) * np.sin(TAU * f * t + g.uniform(0, TAU))
		norm += a
	out /= norm
	m_ = int(0.008 * SR)
	out[:m_] += hp(g.standard_normal(m_), 3000.0, SR) * np.exp(-np.arange(m_) / (0.0015 * SR)) * 0.12
	return dsp.fades(out * vel, SR, 0.002, 0.05)


def strum(chord: list[str], dur: float, vel: float = 0.55, down: bool = True, seed: int = 0) -> np.ndarray:
	n = int(dur * SR)
	out = np.zeros(n)
	notes = chord if down else chord[::-1]
	for i, nm in enumerate(notes):
		d = int(i * 0.011 * SR)
		s = steel(hz(m(nm)), dur, vel * (0.85 + 0.15 * (i == 0)), seed + i)
		out[d:] += s[: n - d]
	return out


def whistle(notes: list[tuple[float, float, str]], seed: int = 0) -> tuple[np.ndarray, float]:
	"""Huýt sáo: sin + chút họa âm 2, luyến giữa các nốt, rung (vibrato) chậm vào, tiếng gió hơi thở.
	notes: [(bắt đầu (beat), dài (beat), tên nốt)]."""
	g = rng(seed)
	end = max(s + d for s, d, _ in notes) * BEAT + 0.4
	n = int(end * SR)
	t = _t(n)
	f = np.zeros(n)
	amp = np.zeros(n)
	for i, (s, d, nm) in enumerate(notes):
		a = int(s * BEAT * SR)
		b = min(n, int((s + d) * BEAT * SR))
		f[a:b] = hz(m(nm))
		seg = b - a
		tt = np.arange(seg) / SR
		env = np.minimum(1.0, tt / 0.035) * np.minimum(1.0, (seg - np.arange(seg)) / (0.05 * SR))
		amp[a:b] = np.maximum(amp[a:b], env * (0.85 if d < 1.0 else 1.0))
		# rung chậm vào trên nốt dài
		if d >= 1.0:
			vib = np.minimum(1.0, np.maximum(0.0, tt - 0.25) / 0.4) * 0.018 * np.sin(TAU * 5.6 * tt)
			f[a:b] *= 2.0 ** (vib * 2.0)
	# luyến: làm mượt đường tần số ~40 ms
	k = int(0.04 * SR)
	fs = np.convolve(np.where(f > 0, np.log(np.maximum(f, 1.0)), 0.0), np.ones(k) / k, mode="same")
	w = np.convolve((f > 0).astype(float), np.ones(k) / k, mode="same")
	f = np.where(w > 1e-3, np.exp(fs / np.maximum(w, 1e-3)), 0.0)
	ph = TAU * np.cumsum(f) / SR
	tone = np.sin(ph) + 0.08 * np.sin(2.0 * ph) + 0.02 * np.sin(3.0 * ph)
	breath = bp(g.standard_normal(n), 1800.0, 6000.0, SR, 2) * 0.05
	out = (tone + breath) * amp
	return out * 0.5, end


def trumpet(notes: list[tuple[float, float, str]], seed: int = 0) -> np.ndarray:
	"""Kèn đồng kiểu mariachi: răng cưa giới hạn băng, độ sáng tăng theo hơi, rung nhanh."""
	g = rng(seed)
	end = max(s + d for s, d, _ in notes) * BEAT + 0.5
	n = int(end * SR)
	out = np.zeros(n)
	for s, d, nm in notes:
		a = int(s * BEAT * SR)
		seg = int(d * BEAT * SR)
		tt = np.arange(seg) / SR
		f0 = hz(m(nm))
		vib = 0.012 * np.minimum(1.0, tt / 0.3) * np.sin(TAU * 6.2 * tt)
		scoop = -0.35 * np.exp(-tt / 0.03)  # vào nốt hơi thấp rồi trườn lên
		fi = f0 * 2.0 ** ((vib * 12.0 + scoop) / 12.0)
		ph = TAU * np.cumsum(fi) / SR + g.uniform(0, TAU)
		bright = np.minimum(1.0, tt / 0.06) * (0.75 + 0.25 * np.exp(-tt / 0.25))
		x = np.zeros(seg)
		for k in range(1, 16):
			if k * f0 > 0.45 * SR:
				break
			x += np.sin(k * ph) / k * bright ** (0.6 * k)
		env = np.minimum(1.0, tt / 0.025) * np.minimum(1.0, (seg - np.arange(seg)) / (0.06 * SR))
		out[a:a + seg] += x * env * 0.35
	out = dsp.peq(out, SR, 1300.0, 4.0, 0.9)
	return lp(out, 5200.0, SR, 2)


def bass_pluck(freq: float, dur: float, vel: float = 0.8) -> np.ndarray:
	n = int(dur * SR)
	t = _t(n)
	x = np.sin(TAU * freq * t) + 0.35 * np.sin(TAU * 2 * freq * t) * np.exp(-t / 0.12)
	env = np.minimum(1.0, t / 0.004) * np.exp(-t / 0.55)
	return dsp.fades(x * env * vel, SR, 0.002, 0.05)


def kick(vel: float = 0.8) -> np.ndarray:
	n = int(0.35 * SR)
	t = _t(n)
	f = 48.0 + 70.0 * np.exp(-t / 0.035)
	x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.16)
	return x * vel


def tom(freq: float = 110.0, vel: float = 0.6, seed: int = 0) -> np.ndarray:
	g = rng(seed)
	n = int(0.45 * SR)
	t = _t(n)
	f = freq * (1.0 + 0.35 * np.exp(-t / 0.05))
	x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.22)
	x += lp(g.standard_normal(n), 2500.0, SR) * np.exp(-t / 0.02) * 0.25
	return x * vel


def shaker(vel: float = 0.25, seed: int = 0) -> np.ndarray:
	g = rng(seed)
	n = int(0.09 * SR)
	t = _t(n)
	x = hp(g.standard_normal(n), 5000.0, SR) * np.minimum(1.0, t / 0.012) * np.exp(-t / 0.03)
	return x * vel


def whip(vel: float = 0.9, seed: int = 0) -> np.ndarray:
	"""Roi da quất: tiếng vút lên rồi 'chát'."""
	g = rng(seed)
	n = int(0.5 * SR)
	t = _t(n)
	swish_n = int(0.16 * SR)
	sw = bp(g.standard_normal(swish_n), 900.0, 4000.0, SR, 2) * np.linspace(0.0, 1.0, swish_n) ** 2 * 0.35
	crack = hp(g.standard_normal(n - swish_n), 1800.0, SR) * np.exp(-np.arange(n - swish_n) / (0.012 * SR)) * 1.6
	x = np.concatenate([sw, crack])
	return x * vel


def ricochet(vel: float = 0.45) -> np.ndarray:
	"""Đạn bay 'víu…' trượt xuống."""
	n = int(0.6 * SR)
	t = _t(n)
	f = 3200.0 * np.exp(-t / 0.5) + 900.0
	x = np.sin(TAU * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.01) * np.exp(-t / 0.22)
	return x * vel


def bell(freq: float = 392.0, vel: float = 0.5, dur: float = 4.0) -> np.ndarray:
	"""Chuông nhà thờ thị trấn: họa âm lệch (hum, prime, tierce, quint, nominal)."""
	n = int(dur * SR)
	t = _t(n)
	ratios = [0.5, 1.0, 1.19, 1.5, 2.0, 2.52, 3.0, 4.07]
	taus = [3.0, 2.2, 1.6, 1.2, 1.0, 0.6, 0.45, 0.3]
	amps = [0.5, 1.0, 0.6, 0.35, 0.55, 0.25, 0.2, 0.12]
	x = sum(a * np.exp(-t / tu) * np.sin(TAU * freq * r * t) for r, tu, a in zip(ratios, taus, amps))
	x[: int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))
	return x * vel / 2.5


# ------------------------------------------------------------------ bản nhạc

def jingle(sr: int = SR) -> np.ndarray:
	assert sr == SR
	total = 14.2
	n = int(total * SR)
	L = np.zeros((2, n))

	def put(x: np.ndarray, at_beat: float, pan: float = 0.0, gain: float = 1.0, at_sec: float | None = None) -> None:
		a = int((at_sec if at_sec is not None else at_beat * BEAT) * SR)
		if a >= n:
			return
		y = dsp.pan_mono(x[: n - a] * gain, pan)
		L[:, a:a + y.shape[1]] += y

	# -- mở: roi quất, đạn bay, guitar điện ngân rung tremolo (E trầm)
	put(whip(0.9, 1), 0, pan=-0.25, at_sec=0.0)
	put(ricochet(0.35), 0, pan=0.5, at_sec=0.35)
	put(tremolo(twang(hz(m("E2")), 2.4, 0.9, 3), 8.0, 0.6), 0, pan=-0.1, at_sec=0.12, gain=0.8)
	# beat 0 của phần chính sau ~1,3 s
	t0 = 1.3 / BEAT

	# -- nhịp phi ngựa: guitar mộc quạt chả "đùng – chát chát" (6 nhịp mỗi ô 2 phách) + trống
	prog = [(["A2", "E3", "A3", "C4", "E4"], 0), (["G2", "D3", "G3", "B3", "D4"], 4), (["F2", "C3", "F3", "A3", "C4"], 8),
		(["E2", "B2", "E3", "G#3", "B3"], 12)]
	for chord, start in prog:
		for k in range(8):  # 4 phách × 2 nửa phách
			b = t0 + start + k * 0.5
			strong = k % 2 == 0
			put(strum(chord if strong else chord[2:], 0.9, 0.5 if strong else 0.32, down=strong, seed=start * 10 + k), b,
				pan=0.35, gain=0.55)
			put(shaker(0.22 if strong else 0.14, k), b + 0.25, pan=0.55)
		# bass + kick "đùng… đùng-đùng" kiểu vó ngựa
		root = chord[0]
		for b, v in ((0, 0.95), (1.5, 0.7), (2.0, 0.85), (3.5, 0.6)):
			put(bass_pluck(hz(m(root)), 0.6, v * 0.7), t0 + start + b, pan=-0.05)
			put(kick(v * 0.6), t0 + start + b, pan=0.0)
		put(tom(98.0 if start % 8 == 0 else 87.0, 0.45, start), t0 + start + 3.0, pan=-0.3)

	# -- huýt sáo: câu hỏi (ô 1–2) – giai điệu tự sáng tác, la thứ
	w_notes = [
		(0.0, 0.5, "E5"), (0.5, 0.5, "A5"), (1.0, 1.5, "B5"), (2.5, 0.5, "C6"), (3.0, 1.0, "B5"),
		(4.0, 0.5, "A5"), (4.5, 0.5, "G5"), (5.0, 2.5, "D5"),
	]
	wx, _ = whistle(w_notes, 7)
	put(wx, t0, pan=0.1, gain=0.85)
	# -- kèn đáp (ô 3–4), bè ba phía dưới
	tp = [(8.0, 0.5, "A4"), (8.5, 0.5, "C5"), (9.0, 1.0, "F5"), (10.0, 0.5, "E5"), (10.5, 0.5, "D5"), (11.0, 1.0, "C5"),
		(12.0, 0.75, "B4"), (12.75, 0.25, "C5"), (13.0, 0.5, "D5"), (13.5, 0.5, "B4"), (14.0, 2.0, "G#4")]
	tp_lo = [(s, d, {"A4": "F4", "C5": "A4", "F5": "C5", "E5": "C5", "D5": "B4", "B4": "G#4", "G#4": "E4"}[nm])
		for s, d, nm in tp]
	put(trumpet(tp, 11), t0, pan=-0.2, gain=0.75)
	put(trumpet(tp_lo, 12), t0, pan=0.25, gain=0.45)
	# guitar điện điểm xuyết cuối mỗi câu
	for b, nm in ((7.0, "E3"), (7.5, "D3"), (15.0, "B2"), (15.5, "G#2")):
		put(tremolo(twang(hz(m(nm)), 1.0, 0.6, int(b * 10)), 9.0, 0.4), t0 + b, pan=-0.35, gain=0.55)

	# -- kết: hợp âm La thứ ngân dài, chuông nhà thờ, huýt sáo nốt La ngân rung, guitar điện tremolo, trống dồn
	fin = t0 + 16.0
	for k, b in enumerate((fin - 1.0, fin - 0.75, fin - 0.5, fin - 0.25)):
		put(tom(120.0 - 10.0 * k, 0.5, 40 + k), b, pan=-0.3 + 0.2 * k)
	put(strum(["A2", "E3", "A3", "C4", "E4", "A4"], 3.4, 0.7, seed=99), fin, pan=0.3, gain=0.8)
	put(tremolo(twang(hz(m("A2")), 3.5, 0.95, 5), 6.5, 0.55), fin, pan=-0.2, gain=0.85)
	put(bass_pluck(hz(m("A1")), 2.5, 0.9), fin)
	put(kick(0.9), fin)
	put(bell(hz(m("A4")), 0.55, 4.5), fin, pan=0.15)
	wf, _ = whistle([(0.0, 0.5, "E5"), (0.5, 3.0, "A5")], 8)
	put(wf, fin - 0.5, pan=0.1, gain=0.8)
	put(whip(0.5, 2), fin + 2.0, pan=0.4, gain=0.6)

	# vang: phòng rộng (xa mạc) + vang lò xo ngắn cho guitar điện
	ir = dsp.make_ir(SR, seconds=2.6, rt=(2.4, 2.0, 1.2, 0.6), predelay=0.03, seed=41)
	wet = dsp.reverb(L, ir, loop=False)
	y = L * 0.82 + wet * 0.32
	echo = dsp.pingpong(L, SR, BEAT * 0.75, fb=0.3, taps=4, lp_hz=2600.0, hp_hz=400.0, loop=False)
	y = y + echo * 0.12
	y = dsp.master(y, SR, -16.0, -1.0, drive=1.2, loop=False)
	return dsp.fades(y, SR, 0.002, 0.6)
