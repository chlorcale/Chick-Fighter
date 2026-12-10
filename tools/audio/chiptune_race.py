"""Nhạc đua xe 8-bit "Đường Quê Phát Lộc" – bài chiptune NGUYÊN BẢN (không lời) cho màn đua xe đường quê.

Chủ dự án muốn một bản remix 8-bit bài "Tài Lộc Quá Lớn"; bài đó có bản quyền nên ở đây KHÔNG chép giai điệu
của nó: đây là giai điệu tự sáng tác, ngũ cung trưởng (C D E G A) kiểu nhạc Tết rộn ràng, 160 BPM, 48 ô nhịp
(72 giây), vòng lặp liền mạch. Muốn dùng bản remix có bản quyền thì bỏ file vào game/audio/music_race_custom.ogg
(hoặc .wav/.mp3) – AudioDirector ưu tiên file đó (xem audio_director.gd, _music_stream()).

Kênh kiểu máy NES: 2 xung vuông (giai điệu 25%, hoà âm 12.5/50% + hợp âm rải nhanh), 1 tam giác (bass,
trống tom/kick), 1 nhiễu LFSR (snare, hi-hat, chập chõa, pháo nổ), thêm "mõ" tam giác cao cho chất lân Tết.
Cấu trúc: A (chủ đề) · A' (biến tấu) · B (điệp khúc) · C (múa lân + pháo) · A · B' → quay về A.

Chạy:  python tools/audio/chiptune_race.py <project_root>   → game/audio/music_race.wav (24 kHz stereo, loop)
Tất định (seed cố định).
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dsp  # noqa: E402

SR = 24000
BPM = 160.0
E8 = 60.0 / BPM / 2.0          # một móc đơn (giây)
BAR = E8 * 8.0
SEED = 20260128

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
CHORD = {  # tên → (gốc MIDI quãng 2–3, các quãng)
	"C": (36, (0, 4, 7)), "Am": (45, (0, 3, 7)), "F": (41, (0, 4, 7)), "G": (43, (0, 4, 7)),
	"Em": (40, (0, 3, 7)), "Dm": (38, (0, 3, 7)),
}


def midi(name: str) -> int:
	pc = NOTE[name[0]]
	rest = name[1:]
	if rest.startswith("#"):
		pc += 1
		rest = rest[1:]
	elif rest.startswith("b"):
		pc -= 1
		rest = rest[1:]
	return 12 * (int(rest) + 1) + pc


def freq(m: float) -> float:
	return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


# ------------------------------------------------------------------ giai điệu (đơn vị = móc đơn, mỗi ô = 8)

MEL_A = [
	"E5:1 G5:1 A5:1 G5:1 E5:2 D5:1 C5:1",
	"D5:1 E5:1 G5:2 A5:1 G5:1 E5:2",
	"A5:1 C6:1 A5:1 G5:1 A5:2 C6:2",
	"D6:2 C6:1 A5:1 G5:4",
	"E5:1 G5:1 A5:1 C6:1 D6:2 C6:1 A5:1",
	"C6:1 A5:1 G5:1 E5:1 A5:2 G5:2",
	"F5:1 A5:1 C6:2 D6:1 B5:1 G5:2",
	"C6:4 r:2 G5:1 A5:1",
]
MEL_A2 = [
	"C6:1 r:1 C6:1 A5:1 G5:1 A5:1 C6:2",
	"E6:2 D6:1 C6:1 A5:2 G5:2",
	"A5:1 G5:1 A5:1 C6:1 F6:2 E6:1 D6:1",
	"D6:3 B5:1 G5:2 A5:1 B5:1",
	"C6:1 E6:1 D6:1 C6:1 A5:1 G5:1 E5:2",
	"A5:1 C6:1 E6:2 D6:1 C6:1 A5:2",
	"C6:1 A5:1 F5:2 G5:1 A5:1 B5:2",
	"C6:2 G5:1 E5:1 C5:2 r:2",
]
MEL_B = [
	"A5:3 G5:1 F5:2 A5:2",
	"B5:3 A5:1 G5:2 D5:2",
	"E5:1 G5:1 B5:2 E6:2 D6:2",
	"C6:3 B5:1 A5:4",
	"F5:1 A5:1 C6:1 F6:1 E6:2 C6:2",
	"D6:2 B5:2 G5:2 B5:2",
	"A5:2 F5:2 G5:1 A5:1 B5:2",
	"D6:1 C6:1 B5:1 A5:1 G5:2 r:2",
]
MEL_C = [
	"A5:1 r:1 A5:1 C6:1 r:1 A5:1 E6:2",
	"D6:1 C6:1 A5:1 G5:1 A5:2 E5:2",
	"F5:1 r:1 F5:1 A5:1 r:1 C6:1 F6:2",
	"E6:1 D6:1 C6:1 B5:1 G5:2 D6:2",
	"A5:1 r:1 A5:1 C6:1 r:1 E6:1 A6:2",
	"G6:1 E6:1 D6:1 C6:1 A5:2 C6:2",
	"F6:1 E6:1 C6:1 A5:1 F5:2 A5:2",
	"G5:1 A5:1 B5:1 D6:1 G6:2 r:2",
]
CH_A = ["C", "Am", "F", "G", "C", "Am", "F|G", "C"]
CH_B = ["F", "G", "Em", "Am", "F", "G", "Dm|G", "G"]
CH_C = ["Am", "Am", "F", "G", "Am", "Am", "F", "G"]

# (tên đoạn, giai điệu, hợp âm, kiểu đệm)
SECTIONS = [
	("A", MEL_A, CH_A, "stab"),
	("A2", MEL_A2, CH_A, "arp16"),
	("B", MEL_B, CH_B, "sync"),
	("C", MEL_C, CH_C, "lion"),
	("A", MEL_A, CH_A, "arp16"),
	("B2", MEL_B, CH_B, "double"),
]


def parse_bar(line: str) -> list[tuple[float, int | None, float]]:
	"""→ [(nhịp bắt đầu tính bằng móc đơn, midi|None, độ dài móc đơn)]"""
	out = []
	pos = 0.0
	for tok in line.split():
		name, d = tok.split(":")
		dur = float(d)
		out.append((pos, None if name == "r" else midi(name), dur))
		pos += dur
	assert abs(pos - 8.0) < 1e-6, (line, pos)
	return out


# ------------------------------------------------------------------ kênh âm

def _lfsr(short: bool) -> np.ndarray:
	reg = 1
	length = 93 if short else 32767
	out = np.empty(length)
	tap = 6 if short else 1
	for i in range(length):
		bit = (reg ^ (reg >> tap)) & 1
		reg = (reg >> 1) | (bit << 14)
		out[i] = 1.0 if reg & 1 else -1.0
	return out


NOISE_LONG = _lfsr(False)
NOISE_SHORT = _lfsr(True)


def _env(n: int, gate_n: int, decay: float, sustain: float, release: float = 0.012, steps: int = 15) -> np.ndarray:
	"""Đường bao kiểu NES: vào ngay, giảm về sustain, nhả nhanh; lượng tử 15 nấc."""
	t = np.arange(n) / SR
	e = sustain + (1.0 - sustain) * np.exp(-t / max(decay, 1e-4))
	rel = np.ones(n)
	rn = max(1, int(release * SR))
	if gate_n < n:
		tail = np.arange(n - gate_n)
		rel[gate_n:] = np.clip(1.0 - tail / rn, 0.0, 1.0)
	e = np.round(e * rel * steps) / steps
	a = min(n, int(0.002 * SR))
	e[:a] *= np.linspace(0.0, 1.0, a, endpoint=False)
	return e


def pulse(freqs, dur: float, duty: float, vol: float, gate: float = 0.88, decay: float = 0.09,
		sustain: float = 0.62, vibrato: bool = False) -> np.ndarray:
	"""Xung vuông; freqs = số (một nốt) hoặc danh sách (hợp âm rải nhanh 60 Hz kiểu NES)."""
	gate_n = int(dur * gate * SR)
	n = gate_n + int(0.015 * SR)
	t = np.arange(n) / SR
	if isinstance(freqs, (list, tuple)):
		seq = np.asarray(freqs, float)
		f = seq[(np.floor(t * 60.0).astype(int)) % seq.size]
	else:
		f = np.full(n, float(freqs))
		if vibrato and dur > 0.3:
			depth = np.clip((t - 0.18) / 0.2, 0.0, 1.0) * 0.22
			f = f * 2.0 ** (depth * np.sin(2.0 * np.pi * 5.8 * t) / 12.0)
	ph = np.cumsum(f) / SR
	w = np.where(np.mod(ph, 1.0) < duty, 1.0, -1.0) - (2.0 * duty - 1.0)
	return w * _env(n, gate_n, decay, sustain) * vol


def triangle(f0: float, dur: float, vol: float, gate: float = 0.92, sweep: tuple | None = None) -> np.ndarray:
	"""Tam giác 16 bậc (như kênh tam giác NES); sweep = (f_cuối, tau) để làm trống."""
	gate_n = int(dur * gate * SR)
	n = gate_n + int(0.004 * SR)
	t = np.arange(n) / SR
	if sweep is not None:
		f_end, tau = sweep
		f = f_end + (f0 - f_end) * np.exp(-t / tau)
	else:
		f = np.full(n, f0)
	ph = np.mod(np.cumsum(f) / SR, 1.0)
	tri = 1.0 - 4.0 * np.abs(ph - 0.5)
	tri = np.round(tri * 7.5) / 7.5
	e = np.ones(n)
	e[gate_n:] = np.linspace(1.0, 0.0, n - gate_n)
	a = min(n, int(0.002 * SR))
	e[:a] *= np.linspace(0.0, 1.0, a, endpoint=False)
	return tri * e * vol


def noise(rate: float, dur: float, vol: float, decay: float, short: bool = False, offset: int = 0) -> np.ndarray:
	n = int(dur * SR)
	t = np.arange(n) / SR
	seq = NOISE_SHORT if short else NOISE_LONG
	idx = (np.floor(t * rate).astype(int) + offset) % seq.size
	e = np.exp(-t / decay)
	e = np.round(e * 15.0) / 15.0
	e[-min(n, 48):] *= np.linspace(1.0, 0.0, min(n, 48))
	return seq[idx] * e * vol


# ------------------------------------------------------------------ trống

def _sum(*parts: np.ndarray) -> np.ndarray:
	out = np.zeros(max(p.size for p in parts))
	for p in parts:
		out[:p.size] += p
	return out


def kick() -> np.ndarray:
	return _sum(triangle(170.0, 0.13, 0.95, gate=1.0, sweep=(48.0, 0.028)), noise(9000.0, 0.012, 0.25, 0.006))


def snare(vol: float = 0.5) -> np.ndarray:
	return _sum(triangle(210.0, 0.06, 0.35, gate=1.0, sweep=(150.0, 0.02)), noise(11000.0, 0.16, vol, 0.055))


def hat(vol: float, open_: bool = False) -> np.ndarray:
	return noise(22000.0, 0.14 if open_ else 0.035, vol, 0.06 if open_ else 0.012)


def cymbal(vol: float = 0.3, length: float = 0.9) -> np.ndarray:
	"""Chập chõa (nhiễu ngắn = tiếng kim loại)."""
	return _sum(noise(13500.0, length, vol, length * 0.35, short=True) * 0.7, noise(20000.0, length, vol * 0.5, length * 0.3))


def tom(vol: float = 0.6) -> np.ndarray:
	"""Trống lân (tam giác quét xuống)."""
	return triangle(140.0, 0.2, vol, gate=1.0, sweep=(66.0, 0.05))


def woodblock(vol: float = 0.25) -> np.ndarray:
	"""Mõ: tam giác cao tắt rất nhanh."""
	x = triangle(1180.0, 0.05, vol, gate=1.0)
	return x * np.exp(-np.arange(x.size) / (0.012 * SR))


# ------------------------------------------------------------------ dựng bài

def render() -> np.ndarray:
	bars = sum(len(s[1]) for s in SECTIONS)
	n = int(round(bars * BAR * SR))
	mix = dsp.Mix(SR, n, loop=True)
	g = np.random.default_rng(SEED)

	def at(bar: int, eighth: float) -> float:
		return (bar * 8.0 + eighth) * E8

	def chords_of(spec: str) -> list[tuple[float, float, str]]:
		parts = spec.split("|")
		span = 8.0 / len(parts)
		return [(i * span, span, p) for i, p in enumerate(parts)]

	def tones(name: str, octave_shift: int) -> list[float]:
		root, iv = CHORD[name]
		base = root + 24 + 12 * octave_shift  # gốc quãng 4–5
		return [freq(base + i) for i in iv]

	bar = 0
	for sec_name, melody, chords, style in SECTIONS:
		for k in range(8):
			b = bar + k
			# ---- giai điệu (xung 25%) + "vọng" stereo bằng pingpong sau khi trộn
			for start, m, d in parse_bar(melody[k]):
				if m is None:
					continue
				dur = d * E8
				x = pulse(freq(m), dur, 0.25, 0.5, gate=0.86 if d < 2 else 0.93, vibrato=True)
				mix.place("lead", x, at(b, start), pan=-0.08)
				if style == "double":
					mix.place("harm", pulse(freq(m - 12), dur, 0.5, 0.2, gate=0.8), at(b, start), pan=0.32)
			# ---- hoà âm + bass theo từng hợp âm (cả ô hoặc nửa ô)
			for c_start, c_len, name in chords_of(chords[k]):
				root, iv = CHORD[name]
				third, fifth = iv[1], iv[2]
				steps = int(c_len)
				# bass tam giác
				if style == "stab" or style == "arp16":
					pat = [0, 12, 7, 12, 0, 12, 7, 12]
				elif style == "lion":
					pat = [0, 0, 0, 0, 0, 0, 12, 12]
				else:
					pat = [0, None, 7, 12, 0, None, fifth, third + 12]
				for i in range(steps):
					iv_ = pat[(int(c_start) + i) % 8]
					if iv_ is None:
						continue
					gate = 0.55 if style == "lion" else 0.85
					length = E8 * (2.0 if (style in ("sync", "double") and i % 4 == 0) else 1.0)
					mix.place("bass", triangle(freq(root + iv_), length, 0.62, gate=gate), at(b, c_start + i))
				# hoà âm xung 2
				if style == "stab":
					for i in range(steps):
						if i % 2 == 1:
							mix.place("harm", pulse(tones(name, 0), E8, 0.5, 0.2, gate=0.55, decay=0.04, sustain=0.4),
								at(b, c_start + i), pan=0.3)
				elif style in ("arp16", "lion"):
					tt = tones(name, 0 if style == "arp16" else 1 if name != "G" else 0)
					order = [0, 1, 2, 1] if style == "arp16" else [0, 1, 2, 3]
					tt4 = tt + [tt[0] * 2.0]
					for i in range(steps * 2):
						f = tt4[order[i % 4]]
						mix.place("harm", pulse(f, E8 * 0.5, 0.125, 0.17, gate=0.7, decay=0.03, sustain=0.5),
							at(b, c_start + i * 0.5), pan=0.3)
				elif style == "sync":
					for off, ln in ((0.0, 3.0), (3.0, 3.0), (6.0, 2.0)):
						if off >= c_len:
							continue
						ln = min(ln, c_len - off)
						mix.place("harm", pulse(tones(name, 0), ln * E8, 0.25, 0.16, gate=0.8, decay=0.15, sustain=0.55),
							at(b, c_start + off), pan=0.3)
			# ---- trống
			last_of_section = k == 7
			if style == "lion":
				# trống lân: tùng · tùng tùng · tùng · tùng (16 nốt), chập chõa phách 2 & 4, mõ phách nghịch
				lion = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0]
				for i, hit in enumerate(lion):
					if hit:
						mix.place("drums", tom(0.55 if i % 4 == 0 else 0.4), at(b, i * 0.5))
				for e in (2.0, 6.0):
					mix.place("drums", cymbal(0.22, 0.45), at(b, e), pan=0.15)
				for e in (1.0, 3.0, 5.0, 7.0):
					mix.place("drums", woodblock(0.22), at(b, e), pan=-0.35)
				mix.place("drums", kick(), at(b, 0.0))
				if last_of_section:
					# pháo nổ đì đùng cuối đoạn múa lân
					for _ in range(26):
						t0 = at(b, g.uniform(0.0, 7.6))
						burst = noise(g.uniform(12000.0, 21000.0), g.uniform(0.015, 0.04), g.uniform(0.25, 0.5),
							0.012, offset=int(g.integers(0, 30000)))
						mix.place("drums", burst, t0, pan=float(g.uniform(-0.7, 0.7)))
			else:
				for e in (0.0, 4.0):
					mix.place("drums", kick(), at(b, e))
				if style in ("stab", "arp16") and k % 2 == 1:
					mix.place("drums", kick() * 0.7, at(b, 3.0))
				for e in (2.0, 6.0):
					mix.place("drums", snare(0.42), at(b, e))
				hats = 16 if style in ("sync", "double") else 8
				for i in range(hats):
					step = 8.0 / hats
					vol = (0.13 if i % 2 == 0 else 0.08) if hats == 8 else (0.11 if i % 4 == 0 else 0.06)
					open_ = style == "arp16" and i == 7
					mix.place("drums", hat(vol * (1.6 if open_ else 1.0), open_), at(b, i * step), pan=0.2)
				if last_of_section:
					# trống dồn cuối đoạn
					for i in range(4):
						mix.place("drums", snare(0.22 + 0.06 * i), at(b, 6.0 + i * 0.5))
			if k == 0:
				mix.place("drums", cymbal(0.3, 1.1), at(b, 0.0), pan=-0.1)
		bar += 8

	buses = mix.buses
	lead = buses["lead"]
	echo = dsp.pingpong(lead, SR, E8 * 3.0, fb=0.3, taps=3, lp_hz=4200.0, hp_hz=250.0, loop=True)
	out = lead + 0.32 * echo + buses["harm"] + buses["bass"] + buses["drums"]
	out = dsp.lp(out, 10500.0, SR, 2, circular=True)
	return dsp.master(out, SR, -18.5, ceiling_db=-1.0, drive=1.1, loop=True)


def main() -> None:
	if len(sys.argv) < 2:
		print(__doc__)
		sys.exit(1)
	path = os.path.join(sys.argv[1], "game", "audio", "music_race.wav")
	x = render()
	dsp.write_wav(path, x, SR, loop=True, seed=SEED)
	print("%s  %.1fs  rms %.1f dB  peak %.1f dB" % (path, x.shape[1] / SR, dsp.rms_db(x), dsp.peak_db(x)))


if __name__ == "__main__":
	main()
