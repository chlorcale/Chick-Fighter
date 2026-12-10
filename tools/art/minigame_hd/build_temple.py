"""Trang mini-game ĐỀN LÀNG (thắp nhang – xin xăm), bản vẽ lại chi tiết kiểu Stardew Valley.

Ghi đè game/art/minigames/temple/: bg.png 384×216 (đục) + urn, candle (2 khung), incense, cup, stick, keeper,
lantern (2 khung). Kích thước / số khung / chân (đáy giữa) giữ y như bản cũ vì temple_game.gd cắt và đặt theo đó:
  nến  (118,112) (266,112) chân · đèn lồng (92,26) (292,26) chân · ông từ (312,186) lật ngang
  lư hương (192,170) chân · nhang bay tới (183|192|201, 128..154) · ống xăm (150,206) · người chơi (192,214)
Nền vẽ ở độ sáng ấm vừa phải (shader của game sẽ tối phòng + thêm quầng đèn, khói, tia nắng).

Chạy:  python tools/art/minigame_hd/build_temple.py
build_khmer.py dùng lại bộ công cụ + đạo cụ trong file này.
"""
from __future__ import annotations

import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_race_backdrop import hx, mix  # noqa: E402

ROOT = HERE.parents[2]
OUT = ROOT / "game" / "art" / "minigames"
W, H = 384, 216

BAY = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0


def R(*hs):
	return [hx(h) for h in hs]


# ---------------------------------------------------------------------------- bảng màu (tối → sáng, lệch sắc)
GOLD = R("3a1a14", "5c2c18", "86461c", "b06a22", "d4962e", "eec048", "fbe27e", "fff6c4")
RED = R("260c18", "441222", "661a24", "8c2224", "b03026", "cc4a2c", "e6703c", "f89a5c")
WOOD = R("140a12", "1e1018", "2a161c", "3a1e20", "4c2824", "623428", "7a442e", "945836")
BRONZE = R("1c1218", "36221e", "553622", "784e2a", "9c6c34", "bc8e48", "dab26a", "f2dca0")
TERRA = R("2a1218", "40191c", "5a2420", "743226", "8c402c", "a24e32", "b8623a", "cc7a46")
STONE = R("221e2a", "36303a", "4c4448", "645a58", "7e726a", "9a8c7e")
SILK = R("4a2a10", "7a4a12", "b07818", "d8a42a", "f0cc4c", "fde88a")
LEAF = R("12241c", "1a3a22", "2a5428", "40702e", "5c8c36", "86ae48")
OUTL = hx("2a1218")
OUT_GOLD = hx("3a1a14")
OUT_WOOD = hx("120810")


class Pic:
	"""Ảnh RGBA trên numpy + các mặt nạ (bool) để tô theo dải màu có dither."""

	def __init__(self, w, h):
		self.w, self.h = w, h
		self.a = np.zeros((h, w, 4), np.uint8)
		self.yy, self.xx = np.mgrid[0:h, 0:w]
		self.X = self.xx + 0.5
		self.Y = self.yy + 0.5
		self.bay = BAY[self.yy % 4, self.xx % 4]

	# --- mặt nạ
	def m_rect(self, x0, y0, x1, y1):
		m = np.zeros((self.h, self.w), bool)
		m[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = True
		return m

	def m_poly(self, pts):
		im = Image.new("L", (self.w, self.h), 0)
		ImageDraw.Draw(im).polygon([(int(round(x)), int(round(y))) for x, y in pts], fill=255)
		return np.array(im) > 0

	def m_ell(self, cx, cy, rx, ry):
		return ((self.X - cx) / max(rx, 0.01)) ** 2 + ((self.Y - cy) / max(ry, 0.01)) ** 2 <= 1.0

	def m_line(self, pts, w=1):
		im = Image.new("L", (self.w, self.h), 0)
		ImageDraw.Draw(im).line([(int(round(x)), int(round(y))) for x, y in pts], fill=255, width=w)
		return np.array(im) > 0

	# --- tô
	def fill(self, m, c):
		if len(c) == 4 and c[3] < 255:
			a = c[3] / 255.0
			sub = self.a[m].astype(np.float32)
			sub[:, :3] = sub[:, :3] * (1 - a) + np.array(c[:3], np.float32) * a
			sub[:, 3] = np.maximum(sub[:, 3], c[3])
			self.a[m] = sub.astype(np.uint8)
		else:
			self.a[m] = c

	def ramp(self, m, cols, t, dw=1.0):
		"""Tô mặt nạ m theo dải cols, chỉ số = t∈[0,1] (mảng hoặc số), dither Bayer khi chuyển bậc."""
		n = len(cols)
		t = np.broadcast_to(np.asarray(t, np.float32), (self.h, self.w))
		idx = np.floor(np.clip(t, 0, 1) * (n - 1) + (self.bay - 0.5) * dw + 0.5)
		idx = np.clip(idx, 0, n - 1).astype(int)
		pal = np.array(cols, np.uint8)
		self.a[m] = pal[idx[m]]

	def put(self, x, y, c):
		x, y = int(x), int(y)
		if 0 <= x < self.w and 0 <= y < self.h:
			if len(c) == 4 and c[3] < 255:
				self.fill(self.m_rect(x, y, x + 1, y + 1), c)
			else:
				self.a[y, x] = c

	def rect(self, x0, y0, x1, y1, c):
		self.fill(self.m_rect(x0, y0, x1, y1), c)

	def grid(self, ox, oy, rows, pal):
		for j, row in enumerate(rows):
			for i, ch in enumerate(row):
				if ch in ". ":
					continue
				self.put(ox + i, oy + j, pal[ch])

	def solid(self):
		return self.a[:, :, 3] > 0

	def outline(self, m, c, diag=False):
		"""Viền 1 px ngoài mặt nạ m."""
		g = grow(m, diag) & ~m
		self.a[g] = c
		return g

	def edge_in(self, m, c, side):
		dy, dx = {"bottom": (-1, 0), "top": (1, 0), "right": (0, -1), "left": (0, 1)}[side]
		sh = np.zeros_like(m)
		H_, W_ = m.shape
		ys = slice(max(0, dy), H_ + min(0, dy))
		yd = slice(max(0, -dy), H_ + min(0, -dy))
		xs = slice(max(0, dx), W_ + min(0, dx))
		xd = slice(max(0, -dx), W_ + min(0, -dx))
		sh[yd, xd] = m[ys, xs]
		e = m & ~sh
		self.a[e] = c
		return e

	def image(self):
		return Image.fromarray(self.a, "RGBA")


def grow(m, diag=False):
	p = np.pad(m, 1)
	h, w = m.shape
	g = m.copy()
	sh = [(0, 1), (0, -1), (1, 0), (-1, 0)]
	if diag:
		sh += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
	for dy, dx in sh:
		g |= p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
	return g


def noise(h, w, cx, cy, seed, octaves=1):
	"""Nhiễu giá trị mượt (0..1), ô cx×cy."""
	out = np.zeros((h, w), np.float32)
	amp, tot = 1.0, 0.0
	for o in range(octaves):
		rng = np.random.default_rng(seed + o * 101)
		ccx, ccy = max(1, cx // (2 ** o)), max(1, cy // (2 ** o))
		g = rng.random((h // ccy + 3, w // ccx + 3)).astype(np.float32)
		y = np.arange(h) / ccy
		x = np.arange(w) / ccx
		y0 = np.floor(y).astype(int)
		x0 = np.floor(x).astype(int)
		fy = y - y0
		fx = x - x0
		sy = (fy * fy * (3 - 2 * fy))[:, None]
		sx = (fx * fx * (3 - 2 * fx))[None, :]
		a = g[y0][:, x0]
		b = g[y0][:, x0 + 1]
		c = g[y0 + 1][:, x0]
		d = g[y0 + 1][:, x0 + 1]
		top = a + (b - a) * sx
		bot = c + (d - c) * sx
		out += (top + (bot - top) * sy) * amp
		tot += amp
		amp *= 0.5
	return out / tot


def blur(a, n=1):
	for _ in range(n):
		p = np.pad(a, 1, mode="edge")
		a = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + p[1:-1, 1:-1] * 2) / 6.0
	return a


def emboss(hgt):
	"""Độ dốc theo hướng sáng (trên-trái) của bản đồ cao."""
	p = np.pad(hgt, 1, mode="edge")
	return p[1:-1, 1:-1] - p[:-2, :-2]


def sphere_t(p, cx, cy, rx, ry, lx=-0.55, ly=-0.6, amb=0.18):
	nx = (p.X - cx) / max(rx, 0.01)
	ny = (p.Y - cy) / max(ry, 0.01)
	nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
	lz = math.sqrt(max(0.0, 1 - lx * lx - ly * ly))
	d = nx * lx + ny * ly + nz * lz
	return np.clip(amb + (1 - amb) * d, 0, 1)


def cyl_t(p, x0, x1, hi=0.3, amb=0.12):
	"""Dải sáng ngang của khối trụ đứng: đỉnh sáng ở hi, mép phải tối, mép trái có ánh dội."""
	u = (p.X - x0) / max(1e-3, (x1 - x0))
	d = np.where(u < hi, (hi - u) / hi * 0.55, (u - hi) / (1 - hi))
	return np.clip(amb + (1 - amb) * np.clip(1 - d, 0, 1) ** 1.3, 0, 1)


def carve_height(p, seed, sx=0.9, sy=0.9):
	"""Bản đồ cao kiểu hoa văn chạm (mây cuốn, dây lá)."""
	r = random.Random(seed)
	a1, a2, a3 = r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6)
	u = p.X * sx
	v = p.Y * sy
	h = np.sin(u * 0.85 + 1.8 * np.sin(v * 0.55 + a1)) * np.sin(v * 0.8 + 1.8 * np.sin(u * 0.5 + a2))
	h += 0.5 * np.sin((u + v) * 0.6 + a3)
	return blur((h > 0.25).astype(np.float32), 1)


def scroll_mask(p, seed, cell=10, rowh=8, r=3.4, turns=1.5, thick=1):
	"""Mặt nạ hoa văn mây cuốn (vân xoắn) lặp so le."""
	im = Image.new("L", (p.w, p.h), 0)
	d = ImageDraw.Draw(im)
	rng = random.Random(seed)
	ox = rng.randint(0, cell)
	oy = rng.randint(0, rowh)
	for j, row in enumerate(range(-rowh + oy, p.h + rowh, rowh)):
		off = (cell // 2) * (j % 2) + ox
		for k, cx in enumerate(range(-cell + off, p.w + cell, cell)):
			dirn = 1 if (k + j) % 2 == 0 else -1
			pts = []
			for s_ in range(0, 30):
				th = s_ / 29 * turns * 2 * math.pi
				rr = r * (1 - s_ / 29 * 0.8)
				pts.append((cx + dirn * rr * math.cos(th), row + rr * math.sin(th) * 0.9))
			d.line(pts, fill=255, width=thick)
			d.line([(cx + dirn * r, row), (cx + dirn * cell * 0.5, row + rowh * 0.5), (cx + dirn * cell * 0.5 + dirn * r * 0.4, row + rowh * 0.5 + 1)], fill=255, width=thick)
	return np.array(im) > 0


def carve(p, m, ramp, seed, base=0.55, k=0.9, sx=0.9, sy=0.9, depth=0.25, ground=None, ground_t=0.3, cell=10, rowh=8):
	"""Chạm nổi: vân mây vàng nổi trên nền (ground: dải màu nền – sơn son hoặc vàng tối)."""
	raised = scroll_mask(p, seed, cell, rowh) & m
	hgt = blur(raised.astype(np.float32), 1)
	e = emboss(hgt)
	t = base + e * k * 1.6 + (np.asarray(sy) * 0)
	p.ramp(raised, ramp, t, 0.4)
	gr = m & ~raised
	if ground is None:
		ground, gt = ramp, base - 0.32 + e * 0.6
	else:
		gt = ground_t + e * 0.5
	p.ramp(gr, ground, gt, 0.5)
	# bóng đổ của nét nổi xuống nền (dưới-phải)
	sh = gr & np.roll(np.roll(raised, 1, 0), 1, 1)
	p.fill(sh, ground[max(0, int(len(ground) * (ground_t if ground is not ramp else base - 0.32)) - 1)])


GLYPHS = [
	[".#..###", "###....", ".#.####", "##.#..#", ".#.####", ".#.#.#.", ".#.####", ".#.#.#.", ".#.####"],
	["...#...", ".#####.", "...#...", "#######", ".#...#.", ".#####.", "...#.#.", "#######", "..#..#."],
	[".#..#..", "#..####", ".#.#..#", "#..####", ".#.....", "##.####", ".#..#..", ".#.#.##", ".#.#..#"],
	[".#...#.", "###.###", "..#.#.#", ".#..###", "##..#.#", ".#..###", ".#...#.", ".#...#.", ".#...#."],
	["...#...", "#######", "#..#..#", "...#...", "#######", "..#..#.", ".#...#.", "..###..", "##...##"],
	["#######", "#.....#", "#.###.#", "#..#..#", "#.###.#", "#.#.#.#", "#.###.#", "#.....#", "#######"],
	["..#.#..", "#######", "..#.#..", ".#####.", ".#...#.", ".#####.", ".#...#.", ".#####.", "#.....#"],
	["...#...", "..###..", ".#...#.", "#######", "...#...", ".#####.", "...#...", ".#.#.#.", "#..#..#"],
]


def glyph(p, x, y, gi, col, shadow=None):
	g = GLYPHS[gi % len(GLYPHS)]
	for j, row in enumerate(g):
		for i, ch in enumerate(row):
			if ch == "#":
				if shadow is not None:
					p.put(x + i + 1, y + j + 1, shadow)
				p.put(x + i, y + j, col)
	for j, row in enumerate(g):
		for i, ch in enumerate(row):
			if ch == "#":
				p.put(x + i, y + j, col)


def small_glyph(p, x, y, seed, col):
	"""Chữ nhỏ 4×5 cho câu đối hẹp."""
	r = random.Random(seed)
	rows = []
	for j in range(5):
		if j in (0, 2, 4) and r.random() < 0.7:
			rows.append("####" if r.random() < 0.6 else ".##.")
		else:
			rows.append(r.choice(["#..#", ".#.#", "#.#.", ".##.", "#..."]))
	for j, row in enumerate(rows):
		for i, ch in enumerate(row):
			if ch == "#":
				p.put(x + i, y + j, col)


# ---------------------------------------------------------------------------- ánh sáng cuối
def light_pass(p, lights, vign=(192, 96, 250, 150, 0.55), dark=(26, 14, 34), steps=5):
	rgb = p.a[:, :, :3].astype(np.float32) / 255.0
	cx, cy, rx, ry, s = vign
	d = np.sqrt(((p.X - cx) / rx) ** 2 + ((p.Y - cy) / ry) ** 2)
	v = np.clip((d - 0.45) / 0.75, 0, 1) ** 1.2 * s
	vq = np.floor(v * steps + p.bay) / steps
	dk = np.array(dark, np.float32) / 255.0
	rgb = rgb * (1 - vq[..., None]) + dk * vq[..., None]
	for (lx, ly, r, col, k) in lights:
		dd = np.sqrt((p.X - lx) ** 2 + (p.Y - ly) ** 2) / r
		L = np.clip(1 - dd, 0, 1) ** 2 * k
		Lq = np.floor(L * steps + p.bay * 0.999) / steps
		c = np.array(col[:3], np.float32) / 255.0
		rgb = 1 - (1 - rgb) * (1 - c * Lq[..., None])
	p.a[:, :, :3] = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)


def reflect_floor(p, snap, y0, line_y, amt=0.3, fade=48):
	"""Phản chiếu mờ lên sàn bóng: lấy ảnh đã vẽ (snap) đối xứng qua line_y."""
	src = snap.astype(np.float32)
	# nhoè dọc (mặt men không phẳng tuyệt đối) + hơi ngang
	acc = np.zeros_like(src)
	for d in (-2, -1, 0, 1, 2):
		acc += np.roll(src, d, axis=0)
	src = acc / 5.0
	src = (np.roll(src, 1, axis=1) + src * 2 + np.roll(src, -1, axis=1)) / 4.0
	for y in range(y0, p.h):
		ys = 2 * line_y - y
		if ys < 0:
			continue
		row = src[ys, :, :3] / 255.0
		lum = row.max(axis=1)
		k = amt * max(0.0, 1 - (y - line_y) / fade)
		a = np.clip(k * (0.12 + lum ** 2.2 * 1.6), 0, 0.55)
		aq = np.floor(a * 4 + BAY[y % 4, np.arange(p.w) % 4]) / 4.0
		cur = p.a[y, :, :3].astype(np.float32) / 255.0
		m = p.floor_mask[y]
		out = cur * (1 - aq[:, None]) + row * aq[:, None]
		p.a[y, m, :3] = (out[m] * 255).astype(np.uint8)


def perspective_tiles(p, mask, ramp, grout, hz, C, K, seed, cx=192, light_edge=None, tint=0.0):
	"""Sàn lát gạch phối cảnh. mask: các ô cần tô."""
	dy = np.maximum(p.Y - hz, 1.0)
	v = C / dy
	u = (p.X - cx) * K / dy
	iu = np.floor(u).astype(int)
	iv = np.floor(v).astype(int)
	fu = u - iu
	fv = v - iv
	rnd = ((iu * 73856093) ^ (iv * 19349663) ^ seed) & 0xFFFF
	rnd = rnd / 65535.0
	px_v = C / (dy * dy)        # đơn vị v trên 1 px dọc
	px_u = K / dy               # đơn vị u trên 1 px ngang
	gr = (fv < px_v * 1.0) | (fu < px_u * 1.0)
	hi = ((1 - fv) < px_v * 1.6) | (fu > 1 - px_u * 1.0)
	nz = noise(p.h, p.w, 6, 3, seed + 5, 2)
	t = 0.42 + (rnd - 0.5) * 0.28 + (nz - 0.5) * 0.22 + tint
	t = np.where(hi, t + 0.22, t)
	# glaze: vệt bóng chéo trong mỗi viên
	t = np.where((np.abs(fu - (1 - fv) * 0.9 - 0.05) < 0.05) & (rnd > 0.6), t + 0.1, t)
	p.ramp(mask & ~gr, ramp, t, 0.8)
	p.fill(mask & gr, grout)
	return u, v


def save(img, page, name):
	d = OUT / page
	d.mkdir(parents=True, exist_ok=True)
	img.save(d / f"{name}.png")


def frames(imgs):
	w = sum(i.width for i in imgs)
	h = max(i.height for i in imgs)
	s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	x = 0
	for i in imgs:
		s.alpha_composite(i, (x, h - i.height))
		x += i.width
	return s


# ---------------------------------------------------------------------------- khối dựng chung
def lacquer_pillar(p, x0, x1, y0, y1, ramp=RED, hi=0.3, outl=None):
	m = p.m_rect(x0, y0, x1, y1)
	nz = noise(p.h, p.w, 2, 14, int(x0) * 7 + 3, 2)
	t = cyl_t(p, x0, x1, hi) * 0.92 + (nz - 0.5) * 0.08
	p.ramp(m, ramp, t, 0.7)
	# vệt bóng sơn mài (gợn dài)
	sx = int(x0 + (x1 - x0) * hi)
	for y in range(int(y0), int(y1)):
		if (y * 7 + int(x0)) % 23 < 15:
			p.put(sx, y, ramp[-1])
	if outl is not None:
		p.fill(p.m_rect(x0 - 1, y0, x0, y1), outl)
		p.fill(p.m_rect(x1, y0, x1 + 1, y1), outl)
	return m


def gold_band(p, x0, x1, y0, y1, seed=1):
	m = p.m_rect(x0, y0, x1, y1)
	t = cyl_t(p, x0, x1, 0.3) * 0.75 + 0.18
	p.ramp(m, GOLD, t, 0.5)
	cy = (y0 + y1) // 2
	for x in range(int(x0) + 1, int(x1) - 1, 3):
		p.put(x, cy, GOLD[2])
		p.put(x + 1, cy, GOLD[2] if t[cy, min(x + 1, p.w - 1)] < 0.5 else GOLD[6])
	p.fill(p.m_rect(x0, y0, x1, y0 + 1), GOLD[6])
	p.fill(p.m_rect(x0, y1 - 1, x1, y1), GOLD[2])


def gold_frame(p, x0, y0, x1, y1, bw=2, seed=3):
	"""Khung vàng thếp có gờ: sáng trên-trái, tối dưới-phải."""
	outer = p.m_rect(x0, y0, x1, y1)
	inner = p.m_rect(x0 + bw, y0 + bw, x1 - bw, y1 - bw)
	m = outer & ~inner
	t = 0.6 + ((p.xx + p.yy) % 4 == 0) * 0.18 - ((p.xx + p.yy) % 4 == 2) * 0.12
	p.ramp(m, GOLD, t, 0.3)
	p.fill(p.m_rect(x0, y0, x1, y0 + 1) | p.m_rect(x0, y0, x0 + 1, y1), GOLD[6])
	p.fill(p.m_rect(x0, y1 - 1, x1, y1) | p.m_rect(x1 - 1, y0, x1, y1), GOLD[2])
	p.fill(p.m_rect(x0 + bw, y0 + bw, x1 - bw, y0 + bw + 1), GOLD[1])
	return inner


def window_lattice(p, x0, y0, x1, y1, sky_top, sky_bot, seed, arch=None):
	"""Cửa sổ song gỗ: trời sáng + lá chuối bên ngoài + song chữ công."""
	if arch is None:
		op = p.m_rect(x0, y0, x1, y1)
	else:
		op = arch
	t = np.clip((p.Y - y0) / max(1, (y1 - y0)), 0, 1)
	sky = [sky_top, mix(sky_top, sky_bot, 0.5), sky_bot]
	p.ramp(op, sky, t, 1.0)
	# tán lá ngoài cửa (mờ do ngược sáng)
	nz = noise(p.h, p.w, 6, 6, seed, 3)
	fol = op & (nz + (p.Y - y0) / max(1, y1 - y0) * 0.55 > 0.78)
	p.ramp(fol, [mix(sky_bot, hx("5c7a3a"), 0.55), mix(sky_bot, hx("7a9a4a"), 0.4)], nz, 1.0)
	# song: dọc mỗi 6 px, ngang mỗi 9 px, chéo trang trí ở ô giữa
	bars = np.zeros_like(op)
	bars |= ((p.xx - x0) % 6 == 2) & op
	bars |= ((p.yy - y0) % 9 == 4) & op
	cxm = (x0 + x1) / 2
	cym = (y0 + y1) / 2
	dia = (np.abs(np.abs(p.X - cxm) - np.abs(p.Y - cym) * 0.7) < 0.6) & op & (np.abs(p.Y - cym) < (y1 - y0) * 0.35)
	bars |= dia
	p.fill(bars, WOOD[3])
	lit = bars & ~np.roll(bars, 1, axis=1)
	p.fill(lit & op, WOOD[6])
	# khung
	fr = grow(grow(op)) & ~op
	p.fill(fr, WOOD[4])
	p.edge_in(fr | op, WOOD[6], "top")
	p.outline(fr | op, WOOD[1])
	return op


# ---------------------------------------------------------------------------- nền ĐỀN LÀNG
def ceiling(p, beam_y=10):
	m = p.m_rect(0, 0, W, beam_y)
	nz = noise(p.h, p.w, 4, 2, 11, 2)
	p.ramp(m, WOOD[:4], 0.25 + nz * 0.35, 1)
	for i in range(-15, 16):
		x = 192 + i * 13
		x2 = 192 + i * 13 * 0.9
		p.fill(p.m_line([(x, 0), (x2, beam_y - 1)], 2) & m, WOOD[3])
		p.fill(p.m_line([(x - 1, 0), (x2 - 1, beam_y - 1)], 1) & m, WOOD[4])
	# xà ngang: gỗ ám khói, mép dưới sơn son, chạm vàng ở đầu xà
	mb = p.m_rect(0, beam_y, W, beam_y + 8)
	nz2 = noise(p.h, p.w, 9, 2, 12, 2)
	t = 0.62 - (p.Y - beam_y) / 8 * 0.45 + (nz2 - 0.5) * 0.18
	p.ramp(mb, WOOD, t, 0.8)
	p.fill(p.m_rect(0, beam_y, W, beam_y + 1), WOOD[7])
	p.fill(p.m_rect(0, beam_y + 6, W, beam_y + 7), RED[3])
	p.fill(p.m_rect(0, beam_y + 7, W, beam_y + 8), OUT_WOOD)
	for x in range(8, W, 32):
		if abs(x + 8 - 192) < 60:
			continue
		ell = p.m_ell(x + 8, beam_y + 3.5, 6, 2.6)
		p.ramp(ell, GOLD, sphere_t(p, x + 8, beam_y + 3.5, 6, 2.6), 0.6)
		p.put(x + 8, beam_y + 3, RED[4])
		p.put(x + 7, beam_y + 3, RED[3])


def back_wall(p, y0, y1):
	m = p.m_rect(0, y0, W, y1)
	grain = noise(p.h, p.w, 2, 30, 21, 3)
	plank = ((p.xx % 9) == 0)
	t = 0.36 + (grain - 0.5) * 0.3 + (p.Y - y0) / (y1 - y0) * 0.08
	t = np.where(plank, t - 0.2, t)
	t = np.where((p.xx % 9) == 1, t + 0.1, t)
	p.ramp(m, WOOD, t, 0.45)


def red_panel_wall(p, x0, y0, x1, y1):
	m = p.m_rect(x0, y0, x1, y1)
	nz = noise(p.h, p.w, 5, 7, 31, 2)
	t = 0.26 + (nz - 0.5) * 0.12 + (p.Y - y0) / (y1 - y0) * 0.1
	p.ramp(m, RED, t, 0.9)
	# hoa văn chữ Thọ rải (vàng tối, mờ)
	for yy in range(y0 + 6, y1 - 4, 14):
		for xx in range(x0 + 6 + (yy // 14 % 2) * 7, x1 - 4, 14):
			for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
				p.put(xx + dx, yy + dy, mix(RED[2], GOLD[3], 0.45))
			p.put(xx, yy, mix(RED[2], GOLD[4], 0.6))
	p.edge_in(m, RED[1], "top")


def hoanh_phi(p, x0, y0, x1, y1, beam_y):
	# dây treo
	for x in [x0 + 8, x1 - 9]:
		p.fill(p.m_line([(x, beam_y + 8), (x, y0)], 1), GOLD[3])
	inner = gold_frame(p, x0, y0, x1, y1, 3, seed=41)
	nz = noise(p.h, p.w, 4, 4, 42, 2)
	p.ramp(inner, RED, 0.38 + (nz - 0.5) * 0.12 + (1 - (p.Y - y0) / (y1 - y0)) * 0.1, 0.8)
	n = 4
	gw = 7
	span = (x1 - x0 - 6)
	for i in range(n):
		gx = int(x0 + 3 + span * (i + 0.5) / n - gw / 2)
		glyph(p, gx, y0 + 4, [1, 4, 2, 6][i], GOLD[6], shadow=RED[1])
	# tai hoành phi (hình mây cuốn)
	for sgn, xe in [(-1, x0), (1, x1)]:
		for k in range(3):
			cx = xe + sgn * (2 + k)
			p.fill(p.m_ell(cx, y0 + (y1 - y0) / 2, 2.2, 5 - k * 1.2), GOLD[5 - k])
		p.outline(p.m_ell(xe + sgn * 2, y0 + (y1 - y0) / 2, 3, 5), OUT_GOLD)


def cau_doi(p, x0, y0, x1, y1, seed, ground=RED, ink=GOLD[6]):
	inner = gold_frame(p, x0, y0, x1, y1, 2, seed=seed)
	nz = noise(p.h, p.w, 3, 6, seed, 2)
	p.ramp(inner, ground, 0.2 + nz * 0.18 + (p.Y - y0) / (y1 - y0) * 0.08, 0.8)
	gx = (x0 + x1) // 2 - 2
	y = y0 + 5
	k = 0
	while y + 6 < y1 - 3:
		small_glyph(p, gx, y, seed * 31 + k, ink)
		y += 8
		k += 1
	p.outline(p.m_rect(x0, y0, x1, y1), OUT_GOLD)


def coil_incense(p, cx, top, n=6, seed=1):
	p.fill(p.m_line([(cx, top - 8), (cx, top)], 1), GOLD[2])
	for k in range(n):
		y = top + 2 + k * 3
		rx = 2 + k * 1.3
		ring = p.m_ell(cx, y, rx, 1.5) & ~p.m_ell(cx, y - 0.6, rx - 1, 1.0)
		p.fill(ring, WOOD[5] if k % 2 else WOOD[4])
		p.put(int(cx - rx + 0.5), y, WOOD[6])
	# tua giấy đỏ + đốm lửa
	yb = top + 2 + n * 3
	p.rect(cx - 2, yb, cx + 2, yb + 6, RED[5])
	p.rect(cx - 2, yb, cx - 1, yb + 6, RED[6])
	p.put(cx, yb + 2, GOLD[6])
	p.put(cx, yb + 3, GOLD[5])
	ex = int(cx + 2 + (n - 1) * 1.3)
	p.put(ex, top + 2 + (n - 1) * 3, hx("ff8a3a"))
	p.put(ex, top + 1 + (n - 1) * 3, hx("ffd070"))


def khama(p):
	"""Khám thờ vàng + ngai + bài vị + màn lụa vàng."""
	x0, x1 = 134, 250
	# mái khám
	roof = p.m_poly([(124, 40), (130, 46), (156, 42), (192, 37), (228, 42), (254, 46), (260, 40), (262, 50), (122, 50)])
	carve(p, roof, GOLD, 51, base=0.62, k=0.8)
	p.fill(p.m_rect(126, 48, 258, 50), GOLD[2])
	p.outline(roof, OUT_GOLD)
	# đỉnh mái: hồ lô + lưỡng long chầu nhật (giản lược)
	p.ramp(p.m_ell(192, 34, 4, 4), GOLD, sphere_t(p, 192, 34, 4, 4), 0.5)
	p.ramp(p.m_ell(192, 29, 2.5, 2.5), GOLD, sphere_t(p, 192, 29, 2.5, 2.5), 0.5)
	for sgn in (-1, 1):
		dr = p.m_poly([(192 + sgn * 6, 38), (192 + sgn * 24, 36), (192 + sgn * 30, 32), (192 + sgn * 26, 38)])
		p.ramp(dr, GOLD, 0.6 + emboss(carve_height(p, 52)) * 0.4, 0.5)
		p.outline(dr, OUT_GOLD)
	p.outline(p.m_ell(192, 34, 4, 4) | p.m_ell(192, 29, 2.5, 2.5), OUT_GOLD)
	# thân khám
	body = p.m_rect(x0, 50, x1, 106)
	carve(p, body, GOLD, 53, base=0.55, k=0.9)
	# lòng khám
	inn = p.m_rect(x0 + 10, 60, x1 - 10, 102)
	t = 0.12 + (p.Y - 60) / 42 * 0.32
	p.ramp(inn, RED, t, 1.0)
	p.edge_in(inn, RED[0], "top")
	# ngai thờ
	ngai = p.m_poly([(172, 102), (172, 72), (176, 64), (184, 62), (200, 62), (208, 64), (212, 72), (212, 102)])
	p.ramp(ngai, GOLD, 0.35 + cyl_t(p, 172, 212, 0.35) * 0.35, 0.5)
	inner_ng = p.m_poly([(176, 102), (176, 74), (179, 68), (186, 66), (198, 66), (205, 68), (208, 74), (208, 102)])
	carve(p, inner_ng, GOLD, 54, base=0.6, k=0.8, ground=RED, ground_t=0.12, cell=12, rowh=10)
	p.outline(ngai, OUT_GOLD)
	# bài vị
	bv = p.m_rect(184, 66, 200, 100)
	p.ramp(bv, RED, 0.45 + cyl_t(p, 184, 200) * 0.35, 0.6)
	crown = p.m_poly([(182, 68), (184, 62), (188, 60), (192, 56), (196, 60), (200, 62), (202, 68)])
	p.ramp(crown, GOLD, 0.55 + emboss(carve_height(p, 55)) * 0.5, 0.5)
	p.outline(crown | bv, OUT_GOLD)
	p.fill(p.m_rect(184, 66, 200, 67) | p.m_rect(184, 99, 200, 100), GOLD[4])
	for k in range(4):
		small_glyph(p, 190, 70 + k * 7, 700 + k, GOLD[6])
	# màn lụa vàng hai bên (vén, buộc dải)
	for sgn in (-1, 1):
		xa = x0 + 10 if sgn < 0 else x1 - 10
		pts = [(xa, 60), (xa - sgn * 22, 60), (xa - sgn * 10, 74), (xa - sgn * 4, 82), (xa - sgn * 6, 102), (xa, 102)]
		cm = p.m_poly(pts)
		folds = np.sin((p.X - xa) * 1.3 + (p.Y - 60) * 0.12)
		t = 0.55 + folds * 0.22 - (p.Y - 60) / 42 * 0.15
		p.ramp(cm, SILK, t, 0.7)
		p.outline(cm, SILK[0])
		ty = 80
		p.rect(min(xa, xa - sgn * 6) - 1, ty, max(xa, xa - sgn * 6) + 1, ty + 2, RED[5])
		p.put(xa - sgn * 5, ty + 2, RED[4])
		p.put(xa - sgn * 5, ty + 3, RED[3])
		# chấm thêu
		for (dx, dy) in [(3, 4), (8, 6), (5, 12), (2, 18), (4, 28), (3, 36)]:
			p.put(xa - sgn * dx, 60 + dy, GOLD[6])
	# diềm trên lòng khám: thêu rồng mây
	val = p.m_rect(x0 + 10, 58, x1 - 10, 64)
	p.ramp(val, RED, 0.6 + 0.2 * np.sin(p.X * 0.5), 0.5)
	for x in range(x0 + 12, x1 - 10, 4):
		p.put(x, 61, GOLD[5])
		p.put(x + 1, 62, GOLD[4])
	for x in range(x0 + 10, x1 - 10, 6):
		p.fill(p.m_poly([(x, 64), (x + 6, 64), (x + 3, 67)]), RED[4])
		p.put(x + 3, 66, GOLD[5])
	# cột khám + bậc
	for xx in (x0, x1 - 8):
		m = p.m_rect(xx, 50, xx + 8, 106)
		p.ramp(m, GOLD, cyl_t(p, xx, xx + 8) * 0.8 + 0.1, 0.5)
		for y in range(54, 104, 6):
			p.put(xx + 3, y, GOLD[7])
			p.put(xx + 4, y + 1, GOLD[2])
	p.outline(body & ~inn, OUT_GOLD)
	p.fill(p.m_rect(x0 - 4, 102, x1 + 4, 107), GOLD[3])
	p.fill(p.m_rect(x0 - 4, 102, x1 + 4, 103), GOLD[6])


def altar_table(p, x0=104, x1=280, top=106):
	# mặt bàn
	slab = p.m_rect(x0 - 3, top, x1 + 3, top + 7)
	p.ramp(slab, RED, 0.5 - (p.Y - top) / 7 * 0.15, 0.6)
	p.fill(p.m_rect(x0 - 3, top, x1 + 3, top + 1), RED[6])
	edge = p.m_rect(x0 - 3, top + 4, x1 + 3, top + 7)
	p.ramp(edge, GOLD, 0.55 + ((p.xx % 4) == 0) * 0.25 - ((p.xx % 4) == 2) * 0.2 - (p.Y - top - 4) / 3 * 0.15, 0.3)
	# yếm bàn
	ap = p.m_rect(x0, top + 7, x1, top + 42)
	nz = noise(p.h, p.w, 4, 6, 62, 2)
	p.ramp(ap, RED, 0.35 + (nz - 0.5) * 0.1 - (p.Y - top) / 42 * 0.12, 0.8)
	for (a, b) in [(x0 + 8, 160), (166, 218), (224, x1 - 8)]:
		inner = gold_frame(p, a, top + 12, b, top + 36, 2, seed=63 + a)
		carve(p, inner, GOLD, 64 + a, base=0.62, k=0.9, ground=RED, ground_t=0.28, cell=12, rowh=8)
		cxm, cym = (a + b) / 2, top + 24
		med = p.m_ell(cxm, cym, 7, 7)
		p.ramp(med, RED, 0.3, 0.5)
		ring = med & ~p.m_ell(cxm, cym, 5.5, 5.5)
		p.ramp(ring, GOLD, sphere_t(p, cxm, cym, 7, 7) * 0.8 + 0.15, 0.4)
		glyph(p, int(cxm) - 3, int(cym) - 4, a % 8, GOLD[6], shadow=RED[1])
		p.outline(med, OUT_GOLD)
	p.fill(p.m_rect(x0, top + 38, x1, top + 42), RED[2])
	p.fill(p.m_rect(x0, top + 38, x1, top + 39), GOLD[4])
	# chân quỳ
	for (a, sgn) in [(x0, 1), (x1 - 8, -1)]:
		leg = p.m_poly([(a, top + 7), (a + 8, top + 7), (a + 8, top + 44), (a + 4 + sgn * 4, top + 48), (a + 4 - sgn * 3, top + 48), (a + (0 if sgn > 0 else 8), top + 44)])
		p.ramp(leg, RED, cyl_t(p, a, a + 8) * 0.6 + 0.15, 0.6)
		p.outline(leg, RED[0])
	p.outline(slab | ap, RED[0])
	return top


def candle_dish(p, cx, y):
	m = p.m_ell(cx, y + 1, 6, 1.8)
	p.ramp(m, BRONZE, sphere_t(p, cx, y, 6, 2), 0.5)
	p.outline(m, BRONZE[0])


def fruit(p, cx, cy, r, ramp, out=None, ry=None):
	ry = ry or r
	m = p.m_ell(cx, cy, r, ry)
	p.ramp(m, ramp, sphere_t(p, cx, cy, r, ry), 0.6)
	return m


def fruit_tray(p, cx, base):
	# chân đĩa
	ped = p.m_poly([(cx - 5, base), (cx + 5, base), (cx + 2, base - 5), (cx + 2, base - 8), (cx - 2, base - 8), (cx - 2, base - 5)])
	p.ramp(ped, BRONZE, cyl_t(p, cx - 5, cx + 5) * 0.8 + 0.1, 0.5)
	p.outline(ped, BRONZE[0])
	dish = p.m_ell(cx, base - 9, 15, 2.5)
	p.ramp(dish, BRONZE, sphere_t(p, cx, base - 10, 15, 3), 0.5)
	allm = ped | dish
	BAN = R("5a4a14", "8a7a1c", "c4b22a", "e8d84a", "f8f08a")
	POM = R("2a4a1c", "3e6a24", "5c8a2c", "86aa3a", "b4c85a")
	DRG = R("5a1030", "8a1a40", "c02a52", "e2506a", "f88a9a")
	MAN = R("7a3a10", "b05a14", "e08a24", "f4b444", "fcdc7a")
	ORG = R("6a2a0c", "a8480e", "e07018", "f8a030", "fcd070")
	ms = []
	# nải chuối (trái)
	for k in range(4):
		bx = cx - 13 + k * 2
		bm = p.m_ell(bx, base - 15 - k, 2.2, 5)
		p.ramp(bm, BAN, sphere_t(p, bx, base - 15 - k, 2.2, 5), 0.5)
		ms.append(bm)
	ms.append(fruit(p, cx + 10, base - 15, 4, ORG))
	ms.append(fruit(p, cx + 6, base - 13, 3.5, MAN, ry=3))
	ms.append(fruit(p, cx - 4, base - 14, 4, DRG))
	ms.append(fruit(p, cx + 1, base - 20, 6.5, POM, ry=6))
	ms.append(fruit(p, cx - 8, base - 12, 3, ORG))
	for (dx, dy) in [(-5, -17), (-3, -11), (-6, -13)]:
		p.put(cx + dx, base + dy, LEAF[4])
	p.put(cx + 1, base - 27, LEAF[2])
	p.put(cx + 2, base - 27, LEAF[3])
	p.put(cx + 3, base - 28, LEAF[4])
	m = allm
	for q in ms:
		m = m | q
	p.outline(m, OUTL)


def flower_vase(p, cx, base, flowers="cuc", vase=None):
	vase = vase or R("1e2a52", "2e447a", "4a68a6", "86a2cc", "d4def0", "f4f6fa")
	body = p.m_ell(cx, base - 6, 5.5, 6) | p.m_rect(cx - 2, base - 15, cx + 2, base - 6) | p.m_rect(cx - 3, base - 16, cx + 3, base - 14) | p.m_rect(cx - 3, base - 1, cx + 3, base)
	t = cyl_t(p, cx - 6, cx + 6) * 0.45 + 0.45
	p.ramp(body, vase[2:], t, 0.5)
	# hoạ tiết lam
	for (dx, dy) in [(-3, -7), (-1, -5), (1, -7), (3, -5), (-2, -3), (2, -3), (0, -9)]:
		p.put(cx + dx, base + dy, vase[1])
	p.outline(body, hx("141a30"))
	stems = np.zeros((p.h, p.w), bool)
	tips = [(-10, -34), (-6, -40), (-2, -36), (3, -42), (7, -35), (11, -31), (0, -30), (-8, -26), (8, -25)]
	for dx, dy in tips:
		stems |= p.m_line([(cx, base - 16), (cx + dx * 0.8, base + dy + 3)], 1)
	p.fill(stems, LEAF[3])
	for k, (dx, dy) in enumerate([(-9, -24), (8, -22), (-4, -28), (5, -30)]):
		lm = p.m_ell(cx + dx, base + dy, 3.5, 1.6)
		p.ramp(lm, LEAF, sphere_t(p, cx + dx, base + dy, 3.5, 1.6) * 0.8 + 0.1, 0.6)
	CUC = R("8a4a0c", "c8780e", "eca81c", "fcd64a", "fff2a0")
	LOT = R("7a1e3a", "b03a5a", "dc6a86", "f4a2b4", "ffd8e0")
	for k, (dx, dy) in enumerate(tips):
		if flowers == "sen" and k % 2 == 0:
			fm = p.m_poly([(cx + dx - 2, base + dy + 2), (cx + dx, base + dy - 4), (cx + dx + 2, base + dy + 2), (cx + dx, base + dy + 3)])
			p.ramp(fm, LOT, 0.75 - (p.Y - (base + dy - 4)) / 8 * 0.4, 0.5)
			p.outline(fm, hx("4a1028"))
		else:
			fm = p.m_ell(cx + dx, base + dy, 2.4, 2.2)
			pal = CUC if (k % 3 or flowers == "sen") else R("6a0e14", "a4141c", "d42a2a", "f05a44", "ff9a7a")
			p.ramp(fm, pal, sphere_t(p, cx + dx, base + dy, 2.4, 2.2), 0.6)
			p.outline(fm, hx("3a160c"))


def tea_set(p, x0, base):
	tray = p.m_rect(x0, base - 3, x0 + 24, base)
	p.ramp(tray, WOOD, 0.6 - (p.Y - base + 3) / 3 * 0.3, 0.5)
	p.outline(tray, OUT_WOOD)
	CLAY = R("3a1a14", "5e2a1a", "84401e", "a65a2a", "c47a3e")
	pot = p.m_ell(x0 + 7, base - 7, 5, 4)
	p.ramp(pot, CLAY, sphere_t(p, x0 + 7, base - 7, 5, 4), 0.5)
	lid = p.m_rect(x0 + 6, base - 12, x0 + 9, base - 10)
	p.fill(lid, CLAY[3])
	sp = p.m_line([(x0 + 2, base - 7), (x0, base - 10)], 1)
	p.fill(sp, CLAY[2])
	p.outline(pot | lid | sp, OUT_WOOD)
	for k in range(3):
		cx = x0 + 14 + k * 4
		cm = p.m_rect(cx, base - 6, cx + 3, base - 3)
		p.fill(cm, hx("ece4d8"))
		p.put(cx, base - 6, hx("ffffff"))
		p.put(cx + 2, base - 4, hx("b8aca0"))
		p.outline(cm, hx("4a3a3a"))


def small_urn_altar(p, cx, base):
	"""Bát hương nhỏ trên bàn thờ + vài nén nhang đang cháy."""
	for k, dx in enumerate([-4, -2, 0, 2, 4]):
		top = base - 22 + (k % 2) * 2 - (2 if dx == 0 else 0)
		p.fill(p.m_line([(cx + dx * 0.6, base - 6), (cx + dx, top)], 1), hx("c08a52"))
		p.put(cx + dx, top, hx("ffb04a"))
		p.put(cx + dx, top - 1, hx("ffe8a0"))
		p.put(cx + dx * 0.6, base - 6, RED[5])
	bowl = p.m_ell(cx, base - 4, 8, 4.5) & p.m_rect(0, base - 7, W, base)
	p.ramp(bowl, BRONZE, sphere_t(p, cx, base - 6, 8, 5), 0.5)
	rim = p.m_ell(cx, base - 7, 8, 1.6)
	p.fill(rim, BRONZE[2])
	p.fill(p.m_ell(cx, base - 7, 6.5, 1.0), hx("8a7a6e"))
	p.outline(bowl | rim, BRONZE[0])


def crane_turtle(p, cx, base, sgn=1):
	"""Hạc chầu đứng trên lưng rùa (đồng)."""
	parts = []
	shell = p.m_ell(cx, base - 4, 9, 4.5) & p.m_rect(0, 0, W, base)
	parts.append((shell, sphere_t(p, cx, base - 4, 9, 5)))
	head = p.m_ell(cx + sgn * 10, base - 3, 2.6, 2)
	parts.append((head, sphere_t(p, cx + sgn * 10, base - 3, 2.6, 2)))
	legs = p.m_line([(cx - 2, base - 8), (cx - 2, base - 22)], 2) | p.m_line([(cx + 2, base - 8), (cx + 2, base - 22)], 2)
	parts.append((legs, np.full((p.h, p.w), 0.45, np.float32)))
	body = p.m_ell(cx, base - 27, 7.5, 6)
	parts.append((body, sphere_t(p, cx, base - 27, 7.5, 6)))
	tail = p.m_poly([(cx - sgn * 4, base - 28), (cx - sgn * 10, base - 22), (cx - sgn * 4, base - 22)])
	parts.append((tail, np.full((p.h, p.w), 0.4, np.float32)))
	neck = p.m_line([(cx + sgn * 4, base - 30), (cx + sgn * 6, base - 35), (cx + sgn * 4, base - 40), (cx + sgn * 4, base - 45)], 3)
	parts.append((neck, cyl_t(p, cx - 2, cx + 6) * 0.7 + 0.15))
	hd = p.m_ell(cx + sgn * 4.5, base - 46, 2.2, 2)
	parts.append((hd, sphere_t(p, cx + sgn * 4.5, base - 46, 2.2, 2)))
	beak = p.m_line([(cx + sgn * 6, base - 46), (cx + sgn * 10, base - 51)], 2)
	parts.append((beak, np.full((p.h, p.w), 0.7, np.float32)))
	allm = np.zeros((p.h, p.w), bool)
	for m, t in parts:
		p.ramp(m, BRONZE, t, 0.5)
		allm |= m
	# cánh
	wing = p.m_poly([(cx - sgn * 3, base - 30), (cx + sgn * 3, base - 28), (cx - sgn * 6, base - 21)])
	p.ramp(wing, BRONZE, 0.35 + (p.Y - base + 30) / 10 * -0.2, 0.5)
	allm |= wing
	p.put(cx + sgn * 5, base - 47, hx("2a1a12"))
	p.put(cx + sgn * 4, base - 48, BRONZE[7])
	p.put(cx - 3, base - 29, BRONZE[7])
	p.put(cx - 4, base - 6, BRONZE[6])
	# vân mai rùa
	for (dx, dy) in [(-4, -5), (0, -6), (4, -5), (-2, -3), (2, -3)]:
		p.put(cx + dx, base + dy, BRONZE[2])
	p.outline(allm, BRONZE[0])
	return allm


def drum(p, cx, cy, r):
	# khung giá trống
	fr = p.m_rect(cx - r - 5, cy - 6, cx - r - 2, cy + r + 13) | p.m_rect(cx + r + 4, cy - 6, cx + r + 7, cy + r + 13)
	fr |= p.m_rect(cx - r - 7, cy + r + 9, cx + r + 9, cy + r + 12)
	fr |= p.m_rect(cx - r - 7, cy - 8, cx - r, cy - 5) | p.m_rect(cx + r + 2, cy - 8, cx + r + 9, cy - 5)
	p.ramp(fr, RED, 0.38 + cyl_t(p, cx - r - 7, cx + r + 9) * 0.0 + (p.Y < cy) * 0.15, 0.6)
	p.outline(fr, RED[0])
	# thân trống (nhìn ¾)
	bd = p.m_ell(cx + 5, cy, r * 0.8, r) | p.m_rect(cx, cy - r, cx + 5, cy + r)
	p.ramp(bd, RED, cyl_t(p, cx - r * 0.2, cx + r + 2) * 0.55 + 0.2, 0.6)
	for k in range(-r + 3, r - 1, 4):
		p.put(cx + r * 0.78 + 3 - abs(k) * 0.25, cy + k, GOLD[5])
	# mặt trống
	face = p.m_ell(cx, cy, r * 0.82, r)
	HIDE = R("4a2a1c", "7a4a2c", "a6703e", "c8945a", "e2b87a", "f2d6a0")
	p.ramp(face, HIDE, sphere_t(p, cx - 2, cy - 2, r * 0.9, r * 1.1, amb=0.25) * 0.85, 0.7)
	rimm = face & ~p.m_ell(cx, cy, r * 0.82 - 2, r - 2)
	p.ramp(rimm, RED, 0.45 + (p.X < cx) * 0.2, 0.5)
	for a in range(0, 360, 30):
		ang = math.radians(a)
		p.put(cx + math.cos(ang) * (r * 0.82 - 1), cy + math.sin(ang) * (r - 1), GOLD[6])
	# hoạ tiết mặt trời tâm trống
	sun = p.m_ell(cx, cy, 4, 4.5)
	p.ramp(sun, RED, 0.5, 0.5)
	for a in range(0, 360, 45):
		ang = math.radians(a)
		p.put(cx + math.cos(ang) * 6, cy + math.sin(ang) * 7, RED[3])
	p.put(cx - 1, cy - 1, RED[6])
	p.outline(face | bd, RED[0])
	# dùi trống dựa chân giá
	p.fill(p.m_line([(cx + r + 10, cy + r + 10), (cx + r + 14, cy - 2)], 1), WOOD[6])
	p.fill(p.m_ell(cx + r + 14, cy - 3, 1.5, 1.5), RED[4])


BB_HEADS = [
	["..#..", ".###.", "#####", ".###.", "..#..", "..#..", ".###."],      # giáo
	[".##..", "####.", "#####", "####.", ".##..", "..#..", "..#.."],      # rìu
	[".###.", "#####", "#####", "#####", ".###.", "..#..", "..#.."],      # quạt
	["..#..", "..#..", ".###.", "..#..", ".###.", "#####", ".###."],      # bút
	["..#..", ".###.", ".###.", "..#..", ".###.", "#####", ".###."],      # hồ lô
	["#...#", "##.##", ".###.", "..#..", "..#..", ".###.", "..#.."],      # kích
]


def bat_buu(p, x0, x1, top, base):
	n = 6
	xs = [int(x0 + 4 + (x1 - x0 - 8) * i / (n - 1)) for i in range(n)]
	for i, x in enumerate(xs):
		pole = p.m_rect(x, top, x + 1, base)
		p.fill(pole, RED[3])
		p.fill(p.m_rect(x + 1, top, x + 2, base), RED[1])
		hm = np.zeros((p.h, p.w), bool)
		g = BB_HEADS[i % len(BB_HEADS)]
		for j, row in enumerate(g):
			for k, ch in enumerate(row):
				if ch == "#":
					hm[top - 9 + j, x - 2 + k] = True
		p.ramp(hm, GOLD, 0.75 - (p.xx - x + 2) / 5 * 0.45, 0.4)
		p.outline(hm, OUT_GOLD)
		p.put(x, top - 2, RED[5])
		p.put(x - 1, top - 1, RED[4])
	for y, h in [(top + 8, 4), (base - 5, 5)]:
		rail = p.m_rect(x0, y, x1, y + h)
		p.ramp(rail, RED, 0.6 - (p.Y - y) / h * 0.3, 0.5)
		p.fill(p.m_rect(x0, y, x1, y + 1), RED[6])
		for xe in (x0, x1 - 3):
			p.ramp(p.m_rect(xe, y - 1, xe + 3, y + h + 1), GOLD, 0.6, 0.5)
		p.outline(rail, RED[0])
	for xe in (x0 + 1, x1 - 2):
		p.fill(p.m_rect(xe, top + 8, xe + 2, base), RED[2])


def carved_panel(p, x0, y0, x1, y1, seed):
	inner = gold_frame(p, x0, y0, x1, y1, 2, seed)
	carve(p, inner, WOOD, seed, base=0.7, k=0.8, ground=WOOD, ground_t=0.22, cell=12, rowh=9)
	# viền chỉ vàng trong
	p.outline(inner & ~grow(~inner), GOLD[3])


def front_pillar(p, x0, x1, top, base, couplet_seed, couplet=True, ground=WOOD):
	lacquer_pillar(p, x0, x1, top, base - 10, RED, 0.28)
	p.fill(p.m_rect(x0 - 1, top, x0, base - 10), RED[0])
	p.fill(p.m_rect(x1, top, x1 + 1, base - 10), RED[0])
	gold_band(p, x0 - 1, x1 + 1, top + 18, top + 23, couplet_seed)
	# chân tảng đá
	st = p.m_poly([(x0 - 3, base - 10), (x1 + 3, base - 10), (x1 + 5, base - 4), (x1 + 5, base), (x0 - 5, base), (x0 - 5, base - 4)])
	nz = noise(p.h, p.w, 3, 3, couplet_seed + 9, 2)
	p.ramp(st, STONE, cyl_t(p, x0 - 5, x1 + 5) * 0.7 + (nz - 0.5) * 0.2 + 0.1, 0.7)
	p.fill(p.m_rect(x0 - 3, base - 10, x1 + 3, base - 9), STONE[5])
	p.outline(st, hx("16121c"))
	if couplet:
		cau_doi(p, x0 + 3, top + 32, x1 - 3, base - 30, couplet_seed, ground=R("140a10", "1e1016", "2c161c", "3a1c22"))


def rug(p, pts, seed, field=RED, border=GOLD, hz=-40, C=4608):
	m = p.m_poly(pts)
	dy = np.maximum(p.Y - hz, 1.0)
	v = C / dy
	nz = noise(p.h, p.w, 3, 2, seed, 2)
	t = 0.42 + (nz - 0.5) * 0.15 + (p.Y - pts[0][1]) / 70 * 0.12
	p.ramp(m, field, t, 0.8)
	# hoạ tiết hoa sen/quả trám theo phối cảnh
	fv = (v * 1.4) % 1.0
	band = m & (fv < 0.09)
	p.fill(band, border[4])
	cx = (pts[0][0] + pts[1][0]) / 2
	u = (p.X - cx) * 12 / dy
	dia = m & (np.abs(np.abs(u * 1.6) + np.abs(fv - 0.55) * 2.0 - 0.45) < 0.08)
	p.fill(dia, field[-2])
	# viền vàng hai mép
	inner = p.m_poly([(pts[0][0] + 3, pts[0][1] + 1), (pts[1][0] - 3, pts[1][1] + 1), (pts[2][0] - 5, pts[2][1]), (pts[3][0] + 5, pts[3][1])])
	edge = m & ~inner
	p.ramp(edge, border, 0.55 + 0.25 * ((p.yy % 3) == 0), 0.5)
	p.fill(m & ~grow(inner) & ~edge, field[1])
	p.outline(m, field[0])
	return m


def floor_shadow(p, cx, cy, rx, ry, k=0.35):
	m = p.m_ell(cx, cy, rx, ry)
	d = np.sqrt(((p.X - cx) / rx) ** 2 + ((p.Y - cy) / ry) ** 2)
	a = np.clip(1 - d, 0, 1) ** 0.7 * k
	aq = np.floor(a * 4 + p.bay) / 4
	rgb = p.a[:, :, :3].astype(np.float32)
	dk = np.array([24, 10, 24], np.float32)
	out = rgb * (1 - aq[..., None]) + dk * aq[..., None]
	p.a[m, :3] = out[m].astype(np.uint8)


def window_glow(p, x0, y0, x1, y1, col=(255, 230, 170), k=0.35, r=16):
	d = np.maximum(np.maximum(x0 - p.X, p.X - x1), np.maximum(y0 - p.Y, p.Y - y1))
	a = np.clip(1 - np.maximum(d, 0) / r, 0, 1) ** 2 * k * (d > 0)
	aq = np.floor(a * 4 + p.bay) / 4
	rgb = p.a[:, :, :3].astype(np.float32) / 255
	c = np.array(col, np.float32) / 255
	rgb = 1 - (1 - rgb) * (1 - c * aq[..., None])
	p.a[:, :, :3] = (rgb * 255).astype(np.uint8)


def sun_patch(p, pts, mask, k=0.3, col=(255, 214, 150)):
	m = p.m_poly(pts) & mask
	nz = noise(p.h, p.w, 3, 3, 77, 1)
	a = np.full((p.h, p.w), k, np.float32) * (0.8 + nz * 0.4)
	aq = np.floor(a * 3 + p.bay) / 3
	rgb = p.a[:, :, :3].astype(np.float32) / 255
	c = np.array(col, np.float32) / 255
	out = 1 - (1 - rgb) * (1 - c * aq[..., None])
	p.a[m, :3] = (out[m] * 255).astype(np.uint8)


FLOOR_Y = 150
HZ, FC, FK = -40, 4608, 12


def build_bg_temple():
	p = Pic(W, H)
	ceiling(p, 10)
	back_wall(p, 18, FLOOR_Y)
	red_panel_wall(p, 106, 18, 278, FLOOR_Y)
	# cửa sổ song hai bên + ánh sáng tràn
	for (a, b) in [(50, 86), (298, 334)]:
		window_lattice(p, a, 30, b, 80, hx("fff4d0"), hx("e8e0a8"), a)
		carved_panel(p, a - 4, 92, b + 4, 146, a + 3)
	window_glow(p, 48, 28, 88, 82, k=0.32, r=14)
	window_glow(p, 296, 28, 336, 82, k=0.32, r=14)
	# cột sau
	for (a, b) in [(96, 106), (278, 288)]:
		lacquer_pillar(p, a, b, 18, FLOOR_Y, RED, 0.3, outl=RED[0])
		gold_band(p, a - 1, b + 1, 18, 23, a)
		gold_band(p, a - 1, b + 1, FLOOR_Y - 6, FLOOR_Y, a + 1)
	hoanh_phi(p, 146, 20, 238, 36, 10)
	# cửa võng: hai góc chạm vàng giữa cột sau
	for sgn, xe in [(1, 106), (-1, 278)]:
		cv = p.m_poly([(xe, 18), (xe + sgn * 30, 18), (xe + sgn * 22, 22), (xe + sgn * 12, 30), (xe + sgn * 6, 42), (xe, 52)])
		carve(p, cv, GOLD, 90 + xe, base=0.62, k=0.9, ground=RED, ground_t=0.08, cell=9, rowh=7)
		p.outline(cv, OUT_GOLD)
	coil_incense(p, 120, 22, 5, 1)
	coil_incense(p, 264, 22, 5, 2)
	khama(p)
	altar_table(p, 104, 280, 106)
	# đồ thờ trên bàn
	candle_dish(p, 118, 110)
	candle_dish(p, 266, 110)
	fruit_tray(p, 150, 112)
	small_urn_altar(p, 192, 112)
	flower_vase(p, 224, 112, "cuc")
	tea_set(p, 234, 112)
	p.put(255, 111, hx("ece4d8"))
	# hạc chầu, trống, giá bát bửu
	crane_turtle(p, 90, 160, 1)
	crane_turtle(p, 294, 160, -1)
	bat_buu(p, 296, 340, 100, 152)
	drum(p, 64, 136, 15)
	# sàn gạch tàu men bóng + phản chiếu
	snap = p.a.copy()
	fm = (p.a[:, :, 3] == 0) & (p.yy >= FLOOR_Y)
	p.floor_mask = fm
	perspective_tiles(p, fm, TERRA, TERRA[0], HZ, FC, FK, 7)
	p.fill(p.m_rect(0, FLOOR_Y, W, FLOOR_Y + 1) & fm, TERRA[0])
	reflect_floor(p, snap, FLOOR_Y, FLOOR_Y, 0.34, 46)
	# vệt nắng từ cửa sổ hắt xuống sàn (hướng chéo vào giữa)
	# bóng tối dưới bàn thờ
	floor_shadow(p, 192, 156, 96, 6, 0.5)
	rug(p, [(170, 155), (214, 155), (242, 216), (142, 216)], 9)
	floor_shadow(p, 192, 168, 26, 4, 0.55)
	floor_shadow(p, 312, 185, 12, 3, 0.45)
	floor_shadow(p, 192, 213, 14, 3, 0.35)
	# cột trước (cận cảnh)
	front_pillar(p, 14, 34, 0, 196, 5)
	front_pillar(p, 350, 370, 0, 196, 6)
	# ánh sáng ấm (nến, đèn lồng, bát hương, khám) – nhẹ, shader của game sẽ thêm quầng động
	lights = [
		(118, 92, 46, (255, 170, 90), 0.42), (266, 92, 46, (255, 170, 90), 0.42),
		(192, 82, 70, (255, 190, 110), 0.30),
		(92, 14, 30, (255, 120, 80), 0.32), (292, 14, 30, (255, 120, 80), 0.32),
		(192, 86, 20, (255, 210, 140), 0.35),
	]
	light_pass(p, lights, vign=(192, 100, 230, 150, 0.6), dark=(24, 12, 30))
	p.a[:, :, 3] = 255
	return p.image()


# ---------------------------------------------------------------------------- đạo cụ
def build_urn(style="bronze"):
	p = Pic(56, 46)
	if style == "bronze":
		ramp, outc = BRONZE, hx("1e1014")
	else:  # khmer: sơn son thếp vàng
		ramp, outc = GOLD, OUT_GOLD
	# quai tai hai bên
	for (a, b) in [(3, 10), (46, 53)]:
		ear = p.m_rect(a, 3, b, 17) & ~p.m_rect(a + 2, 5, b - 2, 13)
		p.ramp(ear, ramp, cyl_t(p, a, b) * 0.7 + 0.2, 0.5)
		p.outline(ear, outc)
	# thân
	belly = p.m_ell(28, 29, 25, 13) & p.m_rect(0, 18, 56, 46)
	neck = p.m_rect(6, 16, 50, 22)
	t = sphere_t(p, 28, 26, 26, 15, -0.5, -0.55, 0.12)
	p.ramp(belly, ramp, t, 0.6)
	p.ramp(neck, ramp, cyl_t(p, 6, 50, 0.3) * 0.6 + 0.15, 0.6)
	# dải hoa văn nổi trên bụng
	band = p.m_rect(4, 26, 52, 33) & belly
	rs = scroll_mask(p, 5 if style == "bronze" else 8, 9, 7, 2.6) & band
	hgt = blur(rs.astype(np.float32), 1)
	p.ramp(band, ramp, t * 0.55 + emboss(hgt) * 0.8, 0.5)
	p.ramp(rs, ramp, t * 0.75 + 0.2 + emboss(hgt) * 0.9, 0.4)
	p.fill(p.m_rect(4, 25, 52, 26) & belly, ramp[2])
	p.fill(p.m_rect(4, 33, 52, 34) & belly, ramp[2])
	if style != "bronze":
		# cánh sen dưới bụng
		PINK = R("6a1a34", "a43656", "d0607e", "ec94a8", "fcc6d0")
		for k in range(8):
			cx = 7 + k * 6
			pet = p.m_poly([(cx - 3.5, 45), (cx - 3.5, 39), (cx - 1, 35), (cx, 33), (cx + 1, 35), (cx + 3.5, 39), (cx + 3.5, 45)]) & belly
			p.ramp(pet, PINK, 0.85 - (p.Y - 33) / 10 * 0.55 - (p.X > cx) * 0.15, 0.4)
			p.fill(grow(pet) & ~pet & belly & (p.Y > 34), GOLD[2])
			p.put(cx, 34, PINK[4])
	# vệt bóng kim loại
	for (x, y) in [(13, 21), (14, 22), (12, 23), (15, 36), (16, 37)]:
		p.put(x, y, ramp[-1])
	# miệng + tro + chân nhang cũ
	rim = p.m_ell(28, 18, 23, 4.2)
	p.ramp(rim, ramp, 0.75 - (p.Y - 14) / 8 * 0.4, 0.5)
	ash = p.m_ell(28, 17.6, 20, 3.0)
	ASH = R("4a4048", "6a5e60", "8a7e78", "a89a8e", "c4b8a8")
	p.ramp(ash, ASH, 0.45 + (p.Y - 15) / 6 * 0.35 + noise(46, 56, 2, 2, 3) * 0.2 - 0.1, 0.8)
	rnd = random.Random(4)
	for k in range(11):
		x = rnd.randint(11, 45)
		if abs(x - 19) < 2 or abs(x - 28) < 2 or abs(x - 37) < 2:
			continue
		y = 17 + rnd.randint(-1, 1)
		hgt_ = rnd.randint(1, 3)
		for j in range(hgt_):
			p.put(x, y - j, RED[4] if j == hgt_ - 1 else hx("b07a4a"))
	p.put(24, 18, hx("ff8a3a"))
	p.put(33, 17, hx("ffb050"))
	# chân thú
	feet = np.zeros((46, 56), bool)
	for fx in (9, 25, 41):
		f = p.m_poly([(fx, 39), (fx + 6, 39), (fx + 7, 44), (fx + 8, 46), (fx - 1, 46), (fx, 44)])
		feet |= f
	p.ramp(feet & ~belly, ramp, cyl_t(p, 0, 56) * 0.4 + 0.15 + (p.Y - 39) / 7 * -0.1, 0.5)
	allm = belly | neck | rim | feet
	p.outline(allm, outc)
	p.fill(p.m_rect(6, 22, 50, 23) & belly, ramp[1])
	return p.image()


def build_candle(style="red"):
	if style == "red":
		body = R("6a1018", "a01c20", "d03028", "f05a3a", "ff8a5a")
	else:
		body = R("7a4a10", "b07818", "dca42a", "f4cc52", "fde890")
	imgs = []
	for f in range(2):
		p = Pic(8, 26)
		# chân đế đồng
		base = p.m_rect(1, 24, 7, 26) | p.m_rect(3, 21, 5, 24) | p.m_rect(0, 20, 8, 22)
		p.ramp(base, BRONZE, cyl_t(p, 0, 8) * 0.8 + 0.15, 0.4)
		p.fill(p.m_rect(0, 20, 8, 21), BRONZE[6])
		# thân nến
		bm = p.m_rect(2, 9, 6, 20)
		p.ramp(bm, body, cyl_t(p, 2, 6, 0.3) * 0.8 + 0.15, 0.4)
		p.put(2, 10, body[4])
		p.put(5, 9, body[2])
		if style == "red":
			for (x, y) in [(3, 13), (4, 14), (3, 15), (4, 16), (3, 17)]:   # rồng vàng
				p.put(x, y, GOLD[5] if (x + y) % 2 else GOLD[4])
		p.put(4, 10, body[4])
		p.put(4, 11, body[3])   # sáp chảy
		# bấc + lửa
		p.put(4, 8, hx("2a1a14"))
		if f == 0:
			outer = p.m_poly([(2, 8), (6, 8), (6, 5), (4, 0), (2, 5)])
			core = [(4, 5), (4, 6), (3, 6), (4, 7)]
			white = [(4, 6)]
		else:
			outer = p.m_poly([(2, 8), (6, 8), (6, 5), (5, 1), (3, 4), (2, 6)])
			core = [(4, 5), (4, 6), (3, 6), (4, 7), (5, 4)]
			white = [(4, 5)]
		p.fill(outer, hx("ff9a2a"))
		p.edge_in(outer, hx("e8501a"), "left")
		for (x, y) in core:
			p.put(x, y, hx("ffd84a"))
		for (x, y) in white:
			p.put(x, y, hx("fffbe0"))
		p.put(4, 7, hx("5a8af0"))   # chân lửa xanh
		p.outline(bm | base, hx("2a0c14"))
		imgs.append(p.image())
	return frames(imgs)


def build_incense(style="red"):
	p = Pic(3, 26)
	body = R("5a3018", "7e4a26", "a06a3a", "c08a52") if style == "red" else R("6a4a18", "8e6a26", "b48e3a", "d0aa58")
	handle = R("6a1018", "a01c20", "d03028", "f05a3a") if style == "red" else R("8a5a10", "c88a18", "eab232", "fcd868")
	for y in range(2, 26):
		p.put(1, y, body[2] if y % 3 else body[1])
	for y in range(18, 26):
		p.put(1, y, handle[2] if y % 4 else handle[1])
	p.put(1, 18, handle[3])
	p.put(1, 0, hx("fff0a0"))
	p.put(1, 1, hx("ff6a2a"))
	p.put(0, 1, hx("ff6a2a", 110))
	p.put(2, 1, hx("ff6a2a", 110))
	p.put(1, 2, hx("8a8078"))
	return p.image()


def build_cup(style="bamboo"):
	p = Pic(30, 52)
	BAMBOO = R("4a2a14", "6e4420", "946230", "b88444", "d4a462", "ead090") if style == "bamboo" else R("40101a", "661a22", "8c2226", "b03026", "d0503a", "ec7a54")
	STK = R("8a6a3a", "b89058", "dcbc80", "f2dca8")
	# thẻ xăm cắm xoè
	for k in range(10):
		x = 7 + k * 1.75
		top = 2 + (k * 5) % 7
		lean = (k - 4.5) * 0.35
		ln = p.m_line([(x + lean, top), (x, 24)], 1)
		p.fill(ln, STK[2] if k % 2 else STK[3])
		tip = p.m_line([(x + lean, top), (x + lean * 0.9, top + 3)], 1)
		p.fill(tip, RED[5] if k % 3 else RED[4])
	sticks = p.solid()
	p.outline(sticks, hx("3a2414"))
	# ống
	tube = p.m_rect(4, 20, 26, 51) | p.m_ell(15, 20, 11, 2.2) | p.m_ell(15, 50.5, 11, 1.8)
	p.ramp(tube, BAMBOO, cyl_t(p, 4, 26, 0.28) * 0.85 + 0.08, 0.6)
	# lòng ống tối phía sau
	mouth = p.m_ell(15, 20, 10, 1.6)
	p.fill(mouth & ~sticks, BAMBOO[0])
	# đốt tre / đai sơn
	for y in (25, 45):
		ring = p.m_rect(4, y, 26, y + 2)
		p.ramp(ring, BAMBOO, cyl_t(p, 4, 26, 0.28) * 0.5, 0.5)
		p.fill(p.m_rect(4, y - 1, 26, y) , BAMBOO[-1])
	# thẻ đỏ chữ vàng
	lab = p.m_rect(11, 30, 19, 42)
	p.ramp(lab, RED, 0.55 + cyl_t(p, 11, 19) * 0.25, 0.4)
	p.outline(lab, RED[0])
	small_glyph(p, 13, 31, 11, GOLD[6])
	small_glyph(p, 13, 36, 12, GOLD[6])
	# vân tre
	for (x, y0_, y1_) in [(8, 28, 36), (21, 30, 40), (10, 47, 50)]:
		p.fill(p.m_rect(x, y0_, x + 1, y1_), BAMBOO[2])
	p.outline(tube, hx("2a1610"))
	return p.image()


def build_stick():
	p = Pic(4, 26)
	p.fill(p.m_rect(1, 0, 2, 26), hx("f2dca8"))
	p.fill(p.m_rect(2, 0, 3, 26), hx("d0b07a"))
	p.fill(p.m_rect(1, 0, 3, 5), RED[5])
	p.fill(p.m_rect(2, 0, 3, 5), RED[3])
	for y in (9, 11, 14, 16):
		p.put(1 + (y % 2), y, hx("3a2418"))
	p.put(1, 24, hx("c0a070"))
	p.outline(p.solid(), hx("3a2414"))
	return p.image()


KEEPER_TEMPLE = [
	"........................",
	"........................",
	"........oooooooo........",
	".......oKKjKKjKKo.......",
	"......okjkkjkkjkko......",
	"......oKjKKjKKjKKo......",
	"......ojkkkkkkkkjo......",
	".......oSssssssSo.......",
	".......ossssssssSo......",
	"......osssessessSo......",
	"......oSssssSssSSo......",
	".......osswwwwsSo.......",
	".......oSwwWWwwSo.......",
	"........owwwwwwo........",
	"........oWwwwwWo........",
	".....ooonnwWWwnnooo.....",
	"....omnnnnnWWnnnnnNo....",
	"....omnNmnnngnnnNnNo....",
	"....omnNmnnnnnnnNnNo....",
	"....omnNmnnnngnnNnNo....",
	"....omnNmnnnnnnnNnNo....",
	"....omnNmnnnnngnNnNo....",
	"....omnNmnnnnnnnNnNo....",
	"....omnNmnnnnnnnNnNo....",
	"....omnNmnnnnnnnNnNo....",
	"....oMNNmnnnnnnnNNMo....",
	"....osSNmnnnnnnnNSso....",
	"....oSdomnnnnnnnodSo....",
	".....oomnnnnnnnnNoo.....",
	".....omnnnnnnnnnNNo.....",
	".....omnnnnnnnnnNNo.....",
	".....omnnnnnnnnNNNo.....",
	".....omnnnnnnnnNNNo.....",
	".....oMNNNNNNNNNNMo.....",
	"......otttttTtttTo......",
	"......otttttTtttTo......",
	"......otttttTtttTo......",
	"......ottttTTtttTo......",
	"......ottttTTtttTo......",
	"......otttTTTttTTo......",
	"......oTTTTTTTTTTo......",
	".....obBbbboobBbbbo.....",
	".....obbbbboobbbbbo.....",
	"......ooooo..ooooo......",
]

KEEPER_KHMER = [
	"........................",
	"........................",
	"........................",
	"........................",
	"........oooooooo........",
	".......opPPPPpppo.......",
	"......opPPPPpppppo......",
	"......oppPPpppppSo......",
	"......osssssssssSo......",
	"......ossessssesSo......",
	"......ossssSsssSSo......",
	".......osssddssSo.......",
	".......oSsssssSSo.......",
	"........oSSSSSSo........",
	".........oSsSSo.........",
	"....ossssssyuyyyyyYo....",
	"....osSsssZyuyyyyyYo....",
	"....osSssZyuyyyyyyYo....",
	"....osSsZyyuyyyyyYYo....",
	"....osSZyyuyyyyyyYYo....",
	"....osSZyyyuyyyyyYYo....",
	"....osSZyyyyuyyyyYYo....",
	"....osSoyyyyyuyyYYYo....",
	"....osSoyyyyyyuyYYYo....",
	"....osSoyZyyyyyuYYYo....",
	"....odSoyyZyyyyyYYZo....",
	"....odSoyyyZyyyyYYZo....",
	"....odSyyyyZyyyyYYZo....",
	".....oyyyyyyZyyyYYo.....",
	".....ouyyZyyyyZyYYo.....",
	".....ouyyZyyyyZyYYo.....",
	".....oyyyZyyyyyZYYo.....",
	".....oyyyyZyyyyZYYo.....",
	".....ouyyyZyyyyyZYo.....",
	".....oyyyyZyyyyyZYo.....",
	".....oyyyyyZyyyyZYo.....",
	".....ouyyyyZyyyyYZo.....",
	".....oyyyyyyZyyyYZo.....",
	".....oZYYZYYYYZYYZo.....",
	"......oooooooooooo......",
	".......osSdoosSdo.......",
	".......osbsoosbso.......",
	".......obbboobbbo.......",
	"........ooo..ooo........",
]


def build_keeper(kind="temple"):
	if kind == "temple":
		rows = KEEPER_TEMPLE
		pal = {
			"o": hx("1c1628"), "k": hx("2c2838"), "K": hx("4c4860"), "j": hx("3a364a"),
			"s": hx("e8b48c"), "S": hx("c48862"), "d": hx("9a5e4a"), "e": hx("2a1a1a"),
			"w": hx("f2eee4"), "W": hx("c8c2bc"),
			"n": hx("2c3c74"), "N": hx("1e2a56"), "m": hx("4a5ea0"), "M": hx("151c3e"),
			"g": hx("e8c050"), "t": hx("ece6d8"), "T": hx("bab2aa"), "b": hx("2e2026"), "B": hx("5a4446"),
		}
	else:
		rows = KEEPER_KHMER
		pal = {
			"o": hx("2a1418"), "p": hx("8a5a42"), "P": hx("a87458"),
			"s": hx("bc7c52"), "S": hx("98583a"), "d": hx("74402e"), "e": hx("1e1010"),
			"y": hx("e8862a"), "u": hx("f8b24c"), "Y": hx("c2601c"), "Z": hx("9a4418"), "z": hx("7a3414"),
			"b": hx("4a2a1c"),
		}
	p = Pic(24, 44)
	for j, row in enumerate(rows):
		assert len(row) == 24, (kind, j, len(row))
		for i, ch in enumerate(row):
			if ch in ". ":
				continue
			p.put(i, j, pal[ch])
	return p.image()


def build_lantern_red():
	imgs = []
	SILKR = R("5a0a18", "8c1420", "c0242a", "e04a34", "f8803e", "ffb860")
	for f in range(2):
		p = Pic(16, 26)
		p.fill(p.m_line([(8, 0), (8 + f, 5)], 1), hx("2a1a12"))
		cx = 8 + f
		body = p.m_ell(cx, 13.5, 7, 7)
		# sáng từ trong: tâm sáng, viền tối
		d = np.sqrt(((p.X - cx + 1) / 7) ** 2 + ((p.Y - 12.5) / 7) ** 2)
		p.ramp(body, SILKR, np.clip(1 - d * 0.9, 0, 1) * 0.95 + 0.05, 0.6)
		for dx in (-4, 0, 4):
			rib = p.m_line([(cx + dx * 0.6, 7), (cx + dx, 13), (cx + dx * 0.6, 20)], 1) & body
			p.fill(rib, SILKR[1] if dx else SILKR[2])
		caps = p.m_rect(cx - 3, 5, cx + 4, 8) | p.m_rect(cx - 3, 19, cx + 4, 22)
		p.ramp(caps, GOLD, cyl_t(p, cx - 3, cx + 4) * 0.7 + 0.25, 0.4)
		tas = p.m_rect(cx, 22, cx + 1, 26) | p.m_rect(cx - 1, 24, cx + 2, 26)
		p.fill(tas, RED[4])
		p.put(cx, 22, GOLD[6])
		p.outline(body | caps, hx("3a0a14"))
		imgs.append(p.image())
	return frames(imgs)


def build_all_props(page, style):
	"""style: 'temple' | 'khmer'."""
	save(build_urn("bronze" if style == "temple" else "gold"), page, "urn")
	save(build_candle("red" if style == "temple" else "yellow"), page, "candle")
	save(build_incense("red" if style == "temple" else "yellow"), page, "incense")
	save(build_cup("bamboo" if style == "temple" else "lacquer"), page, "cup")
	save(build_stick(), page, "stick")
	save(build_keeper(style), page, "keeper")


def main():
	page = "temple"
	save(build_bg_temple(), page, "bg")
	build_all_props(page, "temple")
	save(build_lantern_red(), page, "lantern")
	print("temple: xong ->", OUT / page)


if __name__ == "__main__":
	main()
