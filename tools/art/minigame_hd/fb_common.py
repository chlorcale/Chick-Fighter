"""Tiện ích dùng chung cho build_fishing.py / build_boat.py (mini-game câu cá lóc + chở ghe, bản HD kiểu Stardew).

Dựa trên Cv / hx / mix / shade / dith / h2 / vnoise của tools/art/build_race_backdrop.py, thêm:
 - CvY: canvas lặp theo trục y (ô nền cuộn dọc) – không lặp x.
 - ramp(): dải màu lệch sắc độ (tối → tím/lạnh, sáng → vàng/ấm).
 - shaded_blob(): khối tròn (tán cây, mây, lá lục bình) tô sáng trên-trái, dither đúng mép bậc.
 - sel_outline(): viền ngoài màu tối pha theo màu khối kề bên (không bao giờ đen tuyền).
"""
from __future__ import annotations

import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from build_race_backdrop import BAYER4, Cv, dith, h2, hx, mix, per, shade, vnoise  # noqa: E402,F401

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ART = os.path.join(ROOT, "game", "art", "minigames")

COOL = (52, 38, 86, 255)     # hướng tối: tím lạnh
WARM = (255, 236, 170, 255)  # hướng sáng: vàng ấm


def C(c):
	return hx(c) if isinstance(c, str) else (tuple(c) + (255,) if len(c) == 3 else tuple(c))


def tone(c, k: float):
	"""k<0: tối + lệch tím; k>0: sáng + lệch vàng."""
	c = C(c)
	if k < 0:
		t = min(1.0, -k * 0.2)
		d = mix(c, COOL, t)
		return tuple(int(v * (1 - t * 0.35)) for v in d[:3]) + (255,)
	return mix(c, WARM, min(1.0, k * 0.2))


def ramp(c, lo: int = -2, hi: int = 2):
	return [tone(c, k) for k in range(lo, hi + 1)]


def alpha(c, a: int):
	c = C(c)
	return (c[0], c[1], c[2], a)


class CvY(Cv):
	"""Canvas lặp dọc (y mod h), không lặp ngang."""

	def __init__(self, w: int, h: int):
		super().__init__(w, h, wrap=False)

	def set(self, x, y, c) -> None:
		super().set(x, math.floor(y) % self.h, c)

	def get(self, x, y) -> tuple:
		return super().get(x, int(y) % self.h)


def vnoise_y(x: float, y: float, cell: int, height: int, seed: int) -> float:
	"""Nhiễu giá trị lặp theo y với chu kỳ height."""
	return vnoise(y, x, cell, height, seed)


def pick(pal, t: float, x: int, y: int):
	"""Chọn bậc trong bảng màu theo t∈[0,1]; mép bậc pha dither 2 mức (chỉ ở rìa bậc)."""
	n = len(pal)
	f = max(0.0, min(0.9999, t)) * n
	i = int(f)
	fr = f - i
	if fr > 0.78 and i + 1 < n and dith(x, y, 0.5):
		return pal[i + 1]
	if fr < 0.22 and i > 0 and dith(x, y, 0.25):
		return pal[i - 1]
	return pal[i]


def shaded_blob(cv, circles, pal, light=(-0.55, -0.8), noise_seed=None, noise_amt=0.25, cell=4, bias=0.0,
		flat_bottom=None):
	"""circles: [(cx, cy, r)]. pal: tối→sáng. Mỗi điểm lấy pháp tuyến của vòng tròn ‘phủ’ sâu nhất."""
	if not circles:
		return
	x0 = int(min(c[0] - c[2] for c in circles)) - 1
	x1 = int(max(c[0] + c[2] for c in circles)) + 2
	y0 = int(min(c[1] - c[2] for c in circles)) - 1
	y1 = int(max(c[1] + c[2] for c in circles)) + 2
	lx, ly = light
	ln = math.hypot(lx, ly)
	lx, ly = lx / ln, ly / ln
	for y in range(y0, y1):
		if flat_bottom is not None and y > flat_bottom:
			continue
		for x in range(x0, x1):
			best = None
			for (cx, cy, r) in circles:
				dx = (x + 0.5 - cx) / r
				dy = (y + 0.5 - cy) / r
				d = dx * dx + dy * dy
				if d <= 1.0:
					depth = 1.0 - d
					if best is None or depth > best[0]:
						best = (depth, dx, dy)
			if best is None:
				continue
			_, dx, dy = best
			nz = math.sqrt(max(0.0, 1.0 - min(1.0, dx * dx + dy * dy)))
			lam = (dx * lx + dy * ly) * 0.75 + nz * 0.45
			t = 0.5 + lam * 0.55 + bias
			if noise_seed is not None:
				t += (vnoise(x, y, cell, 4096, noise_seed) - 0.5) * noise_amt * 2
			cv.set(x, y, pick(pal, t, x, y))


def sel_outline(im: Image.Image, dark=(40, 24, 44), k: float = 0.72, diag: bool = False, min_a: int = 128) -> Image.Image:
	"""Viền ngoài 1 px: màu = pha màu khối kề bên với màu tối (viền ‘màu’, không đen)."""
	src = im.load()
	w, h = im.size
	out = im.copy()
	o = out.load()
	dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
	if diag:
		dirs += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
	for y in range(h):
		for x in range(w):
			if src[x, y][3] >= min_a:
				continue
			nb = None
			for dx, dy in dirs:
				xx, yy = x + dx, y + dy
				if 0 <= xx < w and 0 <= yy < h and src[xx, yy][3] >= min_a:
					nb = src[xx, yy]
					break
			if nb is None:
				continue
			c = tuple(int(nb[i] * (1 - k) + dark[i] * k) for i in range(3))
			o[x, y] = c + (255,)
	return out


def inner_edge(im: Image.Image, col_fn, side=(0, 1)) -> Image.Image:
	"""Tô các điểm đục có hàng xóm (theo hướng side) trong suốt bằng col_fn(màu cũ)."""
	src = im.load()
	w, h = im.size
	out = im.copy()
	o = out.load()
	dx, dy = side
	for y in range(h):
		for x in range(w):
			if src[x, y][3] == 0:
				continue
			xx, yy = x + dx, y + dy
			if not (0 <= xx < w and 0 <= yy < h) or src[xx, yy][3] == 0:
				o[x, y] = col_fn(src[x, y])
	return out


def poly_fill(cv, pts, c) -> None:
	"""Tô đa giác (quét dòng, tâm điểm)."""
	ys = [p[1] for p in pts]
	n = len(pts)
	for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
		yc = y + 0.5
		xs = []
		for i in range(n):
			xa, ya = pts[i]
			xb, yb = pts[(i + 1) % n]
			if (ya <= yc < yb) or (yb <= yc < ya):
				xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
		xs.sort()
		for k in range(0, len(xs) - 1, 2):
			for x in range(int(math.ceil(xs[k] - 0.5)), int(math.ceil(xs[k + 1] - 0.5))):
				cv.set(x, y, c)


def save_png(im: Image.Image, page: str, name: str) -> None:
	d = os.path.join(ART, page)
	os.makedirs(d, exist_ok=True)
	im.save(os.path.join(d, name + ".png"))


def sheet(frames):
	w = sum(f.width for f in frames)
	h = max(f.height for f in frames)
	s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	x = 0
	for f in frames:
		s.alpha_composite(f, (x, h - f.height))
		x += f.width
	return s
