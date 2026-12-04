"""Tiện ích chung cho build_farm.py / build_veg.py / build_salt.py (bản vẽ lại kiểu Stardew Valley).

Dùng lại Cv, hx, mix, shade, dith, h2, vnoise, per của tools/art/build_race_backdrop.py; thêm:
  sky_band / cloud / far_trees / palm_mid   – nền xa
  Spr (vẽ sprite theo mảng: mỗi mảng tự đổ sáng trên-trái, tối dưới-phải) + sel_outline (viền màu đậm, không đen)
  sheet()                                    – ghép khung ngang, chân ở đáy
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
from build_race_backdrop import Cv, dith, h2, hx, mix, per, shade, vnoise  # noqa: E402,F401

ROOT = HERE.parents[2]
OUT = ROOT / "game" / "art" / "minigames"
W, H = 384, 216

OUTLINE = hx("#2a1e2e")


def C(c):
	if isinstance(c, str):
		return hx(c)
	if len(c) == 3:
		return tuple(c) + (255,)
	return tuple(c)


def lerp(a, b, t):
	return a + (b - a) * t


def clamp(v, a=0.0, b=1.0):
	return a if v < a else (b if v > b else v)


def save(im: Image.Image, page: str, name: str) -> Path:
	d = OUT / page
	d.mkdir(parents=True, exist_ok=True)
	p = d / f"{name}.png"
	im.save(p)
	return p


def sheet(frames):
	w = sum(f.width for f in frames)
	h = max(f.height for f in frames)
	s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	x = 0
	for f in frames:
		s.alpha_composite(f, (x, h - f.height))
		x += f.width
	return s


# ---------------------------------------------------------------------------- trời, mây, rặng cây

def sky_band(cv: Cv, stops, y0: int, y1: int, x0: int = 0, x1: int = W) -> None:
	"""Dải trời theo các mốc (y, màu); chỉ 2 hàng cuối mỗi dải pha điểm sang dải sau (kiểu Stardew)."""
	for y in range(y0, y1):
		k = max([i for i, (sy, _) in enumerate(stops) if sy <= y] or [0])
		c0 = C(stops[k][1])
		nxt = stops[k + 1][0] if k + 1 < len(stops) else 9999
		c1 = C(stops[k + 1][1]) if k + 1 < len(stops) else c0
		t = 0.25 if y == nxt - 2 else (0.5 if y == nxt - 1 else 0.0)
		for x in range(x0, x1):
			cv.set(x, y, c1 if dith(x, y, t) else c0)


CLOUD_WARM = dict(hi="#fffdf6", base="#f7f2ea", sh="#ddd6e6", deep="#bdb8d8")
CLOUD_COOL = dict(hi="#ffffff", base="#eef3fa", sh="#cfdcef", deep="#adc0dd")


def cloud(cv: Cv, ox: int, oy: int, circles, pal=CLOUD_WARM, flat_h: int | None = None) -> None:
	"""Mây phồng: các hình tròn (cx, cy, r) tương đối (ox, oy); đáy phẳng, sáng trên-trái."""
	hi, base, sh, deep = C(pal["hi"]), C(pal["base"]), C(pal["sh"]), C(pal["deep"])
	w = int(max(cx + r for cx, cy, r in circles)) + 1
	h = flat_h if flat_h is not None else int(max(cy for _, cy, _ in circles)) + 2
	lx, ly = -0.45, -0.89
	for y in range(-2, h + 1):
		for x in range(-2, w + 2):
			best = None
			for cx, cy, r in circles:
				dx = (x + 0.5 - cx) / r
				dy = (y + 0.5 - cy) / r
				d = dx * dx + dy * dy
				if d <= 1.0 and (best is None or cy > best[2] or (cy == best[2] and d < best[3])):
					best = (dx, dy, cy, d)
			if best is None or y > h:
				continue
			s = best[0] * lx + best[1] * ly
			if y >= h - 1:
				c = deep
			elif s > 0.5:
				c = hi
			elif s > -0.1:
				c = base
			elif s > -0.5:
				c = sh
			else:
				c = deep
			cv.set(ox + x, oy + y, c)


def palm_far(cv: Cv, x, base, height, trunk, crown, crown_hi, lean, size):
	tx, ty = x, base
	for i in range(height):
		t = i / max(1, height)
		tx = x + int(round(lean * t * t * height / 5.0))
		ty = base - i
		cv.set(tx, ty, trunk)
	cx, cy = tx, ty - 1
	for side in (-1, 1):
		for k, (drop, ln) in enumerate([(0.15, size), (0.55, size - 1), (1.1, size - 2)]):
			for s in range(1, ln + 1):
				cv.set(cx + side * s, cy + int(round(drop * s * s / max(1, ln))) - (1 if k == 0 and s < ln // 2 else 0),
					crown if k else crown_hi)
	cv.set(cx, cy - 1, crown_hi)
	cv.set(cx, cy, crown)
	cv.set(cx - 1, cy - 1, crown)
	cv.set(cx + 1, cy - 1, crown)


def bamboo_far(cv: Cv, x, base, hgt, col, hi):
	for k in range(-3, 4):
		h = hgt - abs(k) * 2
		top_x = x + k * 2
		cv.line(x + k * 0.5, base, top_x, base - h, col)
		cv.set(top_x + (1 if k >= 0 else -1), base - h + 1, col)
		cv.set(top_x + (2 if k >= 0 else -2), base - h + 2, col)
	cv.ellipse(x, base - hgt * 0.55, 5, hgt * 0.35, col)
	cv.set(x - 1, base - hgt + 1, hi)


FAR_GREEN = dict(h1="#9fbba6", h1hi="#b3cab2", h2="#7d9f84", h2hi="#93b596", h2dk="#698c72",
	wall="#d9d0b6", wall_dk="#b3aa92", roof_red="#b8806a", roof_tin="#97a9b4", roof_thatch="#c0ab7e", window="#5f7468")


def far_trees(cv: Cv, bot: int, seed: int, pal=FAR_GREEN, h_far=12, h_near=6, houses=(), skip=()) -> list:
	"""Hai lớp rặng cây xa (dừa, tre, tán tròn) chạm đáy tại y=bot. houses = [(x, w, roof_key)] nhà ló ra.
	Trả về mảng đỉnh lớp trước theo x."""
	R = random.Random(seed)
	tops = []
	for x in range(W):
		h = int(round(h_far + per(x, W, [(2.6, 3, 0.4 + seed), (1.6, 8, 1.0), (1.0, 15, 2.3), (0.6, 31, 0.7)])))
		tops.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["h1"])
	for _ in range(60):
		x = R.randrange(W)
		cv.ellipse(x, tops[x] + 1, R.randint(2, 5), R.randint(1, 3), pal["h1"])
	for _ in range(6):
		x = R.randrange(W)
		bamboo_far(cv, x, tops[x] + 4, R.randint(12, 18), pal["h1"], pal["h1hi"])
	for _ in range(12):
		x = R.randrange(W)
		if any(a <= x <= b for a, b in skip):
			continue
		palm_far(cv, x, tops[x] + 3, R.randint(9, 15), pal["h1"], pal["h1"], pal["h1hi"], R.uniform(-1.5, 1.5), 4)
	tops2 = []
	for x in range(W):
		h = int(round(h_near + per(x, W, [(1.6, 5, 0.9 + seed), (1.0, 12, 2.0), (0.7, 25, 1.1)])))
		tops2.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["h2"])
	for _ in range(80):
		x = R.randrange(W)
		cv.ellipse(x, tops2[x] + 1, R.randint(2, 5), R.randint(2, 3), pal["h2"])
	base = C(pal["h2"])[:3]
	for x in range(W):
		for y in range(max(0, bot - 40), bot + 1):
			if cv.get(x, y)[:3] == base and cv.get(x, y - 1)[:3] != base:
				cv.set(x, y, pal["h2hi"])
				break
	for (hxp, hw, rk) in houses:
		y = bot - 1
		wall_h = 5
		cv.rect(hxp, y - wall_h + 1, hw, wall_h, pal["wall"])
		cv.vline(hxp + hw - 1, y - wall_h + 1, wall_h, pal["wall_dk"])
		for wx in range(hxp + 2, hxp + hw - 3, 5):
			cv.rect(wx, y - 3, 2, 2, pal["window"])
		roof = C(pal[rk])
		for i in range(4):
			yy = y - wall_h - i
			cv.hline(hxp - 2 + i, yy, hw + 4 - 2 * i, shade(roof, -14) if i == 0 else (shade(roof, 12) if i == 3 else roof))
	for _ in range(9):
		x = R.randrange(W)
		if any(a <= x <= b for a, b in skip):
			continue
		palm_far(cv, x, tops2[x] + 2, R.randint(12, 19), pal["h2dk"], pal["h2"], pal["h2hi"], R.uniform(-2.5, 2.5), 5)
	for x in range(W):
		cv.set(x, bot, pal["h2dk"])
		if h2(x, 1, seed) > 0.5:
			cv.set(x, bot - 1, pal["h2dk"])
	return tops2


def palm_mid(cv: Cv, x, base, height, lean, seed, pal=None):
	"""Cây dừa tầm trung (cao 20–40 px): thân cong có khấc sáng/tối, tán lá rủ có lá chét, chùm trái."""
	pal = pal or dict(trunk="#8a7a62", trunk_dk="#6a5c4e", trunk_hi="#a8977a", leaf="#4f8a4a", leaf_dk="#3a6a44",
		leaf_hi="#79b25a", nut="#7a8a32")
	R = random.Random(seed)
	pts = []
	for i in range(int(height) + 1):
		t = i / height
		pts.append((x + lean * t * t * height * 0.35, base - i))
	for i, (tx, ty) in enumerate(pts):
		wdt = 3 if i < height * 0.5 else 2
		for k in range(wdt):
			c = pal["trunk_hi"] if k == 0 else (pal["trunk_dk"] if k == wdt - 1 else pal["trunk"])
			if i % 4 == 0:
				c = pal["trunk_dk"]
			cv.set(tx - wdt // 2 + k, ty, c)
	top = pts[-1]
	for k in range(3):
		cv.ellipse(top[0] - 2 + k * 2, top[1] + 2, 1.3, 1.3, pal["nut"])
	fronds = []
	for k in range(9):
		ang = -math.pi / 2 + (k - 4) * 0.42 + R.uniform(-0.1, 0.1)
		fronds.append((abs(k - 4), ang))
	fronds.sort(key=lambda f: -f[0])
	for dist, ang in fronds:
		length = (11 + R.uniform(0, 4)) * (height / 34.0 + 0.4)
		droop = 0.9 if dist > 1 else 0.35
		prev = top
		for s in range(1, int(length) + 1):
			t = s / length
			fx = top[0] + math.cos(ang) * s * 1.05
			fy = top[1] + math.sin(ang) * s * 0.7 + droop * t * t * length * 0.9
			col = pal["leaf_hi"] if dist <= 1 and t < 0.6 else pal["leaf"]
			cv.line(prev[0], prev[1], fx, fy, col)
			if s % 2 == 0 and s > 2:
				leaf = 1 + int(2.5 * (1 - t))
				for j in range(1, leaf + 1):
					cv.set(fx, fy + j, pal["leaf_dk"] if j == leaf else pal["leaf"])
			prev = (fx, fy)


# ---------------------------------------------------------------------------- sprite theo mảng

class Spr:
	"""Vẽ sprite bằng các mảng tô. Mỗi mảng: mặt nạ + 3 màu (sáng, gốc, tối) → tô sáng mép trên-trái, tối mép
	dưới-phải. Cuối cùng sel_outline() viền ngoài bằng màu đậm ngả tím của màu kề bên."""

	def __init__(self, w, h):
		self.w, self.h = w, h
		self.rgba = np.zeros((h, w, 4), np.uint8)

	def _mask(self, draw_fn):
		m = Image.new("L", (self.w, self.h), 0)
		draw_fn(ImageDraw.Draw(m))
		return np.array(m) > 0

	def fill(self, mask, base, hi=None, sh=None, hi_w=1, sh_w=1, side=True):
		"""side=True: sáng cả mép trái, tối cả mép phải (ngoài mép trên/dưới)."""
		col = np.zeros((self.h, self.w, 4), np.uint8)
		col[mask] = C(base)

		def nb_missing(e, dy, dx):
			sh_ = np.ones_like(e)
			h, w = e.shape
			ys0, ys1 = max(0, -dy), h - max(0, dy)
			xs0, xs1 = max(0, -dx), w - max(0, dx)
			sh_[ys0:ys1, xs0:xs1] = ~e[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
			return sh_

		if sh is not None:
			e = mask.copy()
			for _ in range(sh_w):
				edge = nb_missing(e, 1, 0)
				if side:
					edge |= nb_missing(e, 0, 1)
				edge &= e
				col[edge] = C(sh)
				e &= ~edge
		if hi is not None:
			e = mask.copy()
			for _ in range(hi_w):
				edge = nb_missing(e, -1, 0)
				if side:
					edge |= nb_missing(e, 0, -1)
				edge &= e
				col[edge] = C(hi)
				e &= ~edge
		self.rgba[mask] = col[mask]

	def poly(self, pts, base, hi=None, sh=None, **kw):
		m = self._mask(lambda d: d.polygon([(round(x), round(y)) for x, y in pts], fill=255))
		self.fill(m, base, hi, sh, **kw)
		return m

	def ell(self, x0, y0, x1, y1, base, hi=None, sh=None, **kw):
		m = self._mask(lambda d: d.ellipse([x0, y0, x1 - 1, y1 - 1], fill=255))
		self.fill(m, base, hi, sh, **kw)
		return m

	def rect(self, x0, y0, x1, y1, base, hi=None, sh=None, **kw):
		m = np.zeros((self.h, self.w), bool)
		m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
		self.fill(m, base, hi, sh, **kw)
		return m

	def line(self, pts, col, width=1):
		m = self._mask(lambda d: d.line([(round(x), round(y)) for x, y in pts], fill=255, width=width))
		self.rgba[m] = C(col)
		return m

	def px(self, x, y, col):
		x, y = int(x), int(y)
		if 0 <= x < self.w and 0 <= y < self.h:
			self.rgba[y, x] = C(col)

	def clear(self, x, y):
		if 0 <= x < self.w and 0 <= y < self.h:
			self.rgba[y, x] = (0, 0, 0, 0)

	def grid(self, ox, oy, rows, pal):
		for j, row in enumerate(rows):
			for i, ch in enumerate(row):
				if ch in ". ":
					continue
				self.px(ox + i, oy + j, pal[ch])

	def image(self, outline=True, out_col=OUTLINE, diag=False, skip_bottom=False):
		im = Image.fromarray(self.rgba.copy(), "RGBA")
		if outline:
			im = sel_outline(im, out_col, diag=diag, skip_bottom=skip_bottom)
		return im


class ScaledSpr(Spr):
	"""Spr vẽ theo toạ độ của người cỡ chuẩn nhưng thu nhỏ quanh chân (giữa-đáy) – dùng cho người ở xa."""

	def __init__(self, w, h, k):
		super().__init__(w, h)
		self.k = k

	def T(self, x, y):
		return (self.w / 2 + (x - self.w / 2) * self.k, self.h - (self.h - y) * self.k)

	def poly(self, pts, base, hi=None, sh=None, **kw):
		return super().poly([self.T(x, y) for x, y in pts], base, hi, sh, **kw)

	def ell(self, x0, y0, x1, y1, base, hi=None, sh=None, **kw):
		a, b = self.T(x0, y0)
		c, d = self.T(x1, y1)
		return super().ell(round(a), round(b), max(round(a) + 1, round(c)), max(round(b) + 1, round(d)), base, hi, sh, **kw)

	def rect(self, x0, y0, x1, y1, base, hi=None, sh=None, **kw):
		a, b = self.T(x0, y0)
		c, d = self.T(x1, y1)
		return super().rect(int(round(a)), int(round(b)), max(int(round(a)) + 1, int(round(c))),
			max(int(round(b)) + 1, int(round(d))), base, hi, sh, **kw)

	def line(self, pts, col, width=1):
		return super().line([self.T(x, y) for x, y in pts], col, max(1, int(round(width * self.k))))

	def px(self, x, y, col):
		a, b = self.T(x, y)
		super().px(round(a), round(b), col)


def sel_outline(im: Image.Image, out_col=OUTLINE, diag=False, k=0.62, skip_bottom=False) -> Image.Image:
	"""Viền ngoài 1 px: màu = trộn màu điểm kề với màu viền đậm (k phần viền) → viền có màu, không đen."""
	a = np.array(im).astype(np.int32)
	alpha = a[:, :, 3] > 0
	h, w = alpha.shape
	out = a.copy()
	oc = np.array(C(out_col)[:3])
	acc = np.zeros((h, w, 3), np.int32)
	cnt = np.zeros((h, w), np.int32)
	shifts = [(0, 1), (0, -1), (1, 0), (-1, 0)]
	if diag:
		shifts += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
	for dy, dx in shifts:
		src = np.zeros_like(alpha)
		cs = np.zeros((h, w, 3), np.int32)
		ys0, ys1 = max(0, -dy), h - max(0, dy)
		xs0, xs1 = max(0, -dx), w - max(0, dx)
		src[ys0:ys1, xs0:xs1] = alpha[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
		cs[ys0:ys1, xs0:xs1] = a[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx, :3]
		acc += cs * src[:, :, None]
		cnt += src
	edge = (~alpha) & (cnt > 0)
	if skip_bottom:
		edge[-1, :] = False
	avg = acc[edge] / cnt[edge][:, None]
	out[edge, :3] = (avg * (1 - k) + oc * k).astype(np.int32)
	out[edge, 3] = 255
	return Image.fromarray(out.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------------------- người (nón lá) 24×44, chân ở đáy

SKIN = dict(hi="#f0bd8a", base="#d4925c", sh="#a5623e", dk="#86492f")
NONLA = dict(hi="#fff3c8", base="#ecd18c", sh="#c09a5c", rim="#94713f")


def tone(base: str):
	"""(sáng, gốc, tối) có xoay sắc: sáng ngả vàng ấm, tối ngả tím lạnh."""
	b = C(base)
	hi = tuple(min(255, int(b[i] * 1.0 + (40, 30, 8)[i])) for i in range(3)) + (255,)
	sh = tuple(max(0, int(b[i] * 0.7 + (6, 0, 22)[i])) for i in range(3)) + (255,)
	return hi, b, sh


def nonla_front(s: Spr, cx, top, w=22, h=10):
	"""Nón lá nhìn trước: nón chóp, nửa trái nắng, nửa phải râm, có gân nón và vành."""
	ap = (cx, top)
	l = (cx - w / 2, top + h)
	r = (cx + w / 2, top + h)
	s.poly([l, ap, r], NONLA["base"])
	s.poly([l, ap, (cx, top + h)], NONLA["hi"])
	s.poly([(cx + 1, top + 2), r, (cx + 1, top + h)], NONLA["base"])
	for k in range(1, 4):
		y = top + k * h / 4
		half = (y - top) / h * w / 2
		s.line([(cx - half + 1, y), (cx + half - 1, y)], NONLA["sh"] if k % 2 else NONLA["base"])
	s.line([(cx + 1, top + 1), (cx + w / 2 - 1, top + h - 1)], NONLA["sh"])
	s.line([l, r], NONLA["rim"])
	s.px(cx, top, NONLA["hi"])


def nonla_side(s: Spr, cx, top, w=15, tilt=0.0):
	"""Nón lá nhìn ngang (nghiêng theo đầu cúi): tam giác bẹt, nửa nắng/râm, vành đậm."""
	hgt = w * 0.42
	apx = cx + tilt * hgt
	brim_r = top + hgt + tilt * 2.0
	s.poly([(cx - w / 2, top + hgt), (apx, top), (cx + w / 2, brim_r)], NONLA["base"])
	s.poly([(cx - w / 2, top + hgt), (apx, top), (apx - 0.5, top + hgt)], NONLA["hi"])
	s.line([(apx + 1, top + 2), (cx + w / 2 - 2, brim_r - 1)], NONLA["sh"])
	s.line([(cx - w / 2 + 2, top + hgt - 2), (apx - 1, top + 2)], NONLA["base"])
	s.line([(cx - w / 2, top + hgt), (cx + w / 2, brim_r)], NONLA["rim"])
	s.px(apx, top, NONLA["hi"])


def person_stand(shirt, pants, scarf=None, tool=None, hair="#2e1f26", sleeves=True, basket=None, k=1.0) -> Image.Image:
	"""Người đứng nhìn chéo trước, đội nón lá (cỡ NPC 19×42 trong ô 24×44; k<1 thu nhỏ cho người ở xa)."""
	s = Spr(24, 44) if k == 1.0 else ScaledSpr(24, 44, k)
	sh_hi, sh_b, sh_d = tone(shirt)
	p_hi, p_b, p_d = tone(pants)
	# chân + bàn chân
	s.rect(8, 40, 11, 42, SKIN["sh"])
	s.rect(13, 40, 16, 42, SKIN["base"])
	s.rect(7, 42, 11, 43, "#4a3428")
	s.rect(13, 42, 17, 43, "#5a4030")
	# quần ống rộng
	s.poly([(7, 31), (17, 31), (17, 40), (13, 40), (12, 35), (11, 40), (7, 40)], p_b, p_hi, p_d)
	s.line([(12, 34), (12, 39)], p_d)
	# áo bà ba
	s.poly([(7, 21), (17, 21), (18, 24), (18, 33), (6, 33), (6, 24)], sh_b, sh_hi, sh_d)
	s.line([(12, 23), (12, 32)], sh_d)
	for y in (25, 28, 31):
		s.px(11, y, "#f4ecd8")
	s.rect(14, 29, 17, 31, sh_d)  # túi áo
	# tay
	s.poly([(5, 22), (7, 22), (7, 31), (4, 31)], sh_b, sh_hi, sh_d)
	s.poly([(17, 22), (19, 22), (20, 31), (17, 31)], sh_d)
	s.rect(4, 31, 7, 33, SKIN["base"])
	s.rect(17, 31, 20, 33, SKIN["sh"])
	if scarf:
		for x in range(8, 17):
			for y in (20, 21):
				s.px(x, y, scarf[0] if (x + y) % 2 else scarf[1])
		s.px(15, 22, scarf[0])
		s.px(16, 23, scarf[1])
	# đầu
	s.rect(11, 19, 14, 21, SKIN["sh"])
	s.ell(7, 10, 18, 21, SKIN["base"], SKIN["hi"], SKIN["sh"])
	s.rect(7, 10, 18, 14, hair)
	s.rect(7, 14, 8, 18, hair)
	s.rect(16, 14, 18, 17, hair)
	s.px(10, 16, "#2a1a20")
	s.px(14, 16, "#2a1a20")
	s.px(9, 18, "#e8806a")
	s.px(15, 18, "#d8705e")
	s.rect(11, 19, 13, 20, "#9a4a3a")
	s.rect(8, 13, 17, 14, SKIN["dk"])  # bóng vành nón
	nonla_front(s, 12, 1, 22, 11)
	if tool == "rake":
		s.line([(19, 22), (19, 43)], "#a8743e")
		s.line([(20, 22), (20, 43)], "#7a5230")
		s.px(19, 31, SKIN["base"])
		s.px(20, 31, SKIN["sh"])
	if basket:
		s.ell(1, 30, 9, 37, "#c9a060", "#e2c084", "#8e6a3a")
		s.line([(2, 33), (8, 33)], "#8e6a3a")
		s.ell(2, 28, 8, 32, basket[0], basket[1])
	return s.image()


def person_bend(shirt, pants, pose="reach", hair="#2e1f26", scarf=None, legs_mud=True, extra=None, k=1.0) -> Image.Image:
	"""Người cúi khom nhìn ngang, mặt quay phải, đội nón lá. pose: reach (với tay xuống), cut (vung liềm lên),
	pick (hái rau, tay cầm bó rau), rake (đẩy cào muối)."""
	s = Spr(24, 44)
	sh_hi, sh_b, sh_d = tone(shirt)
	p_hi, p_b, p_d = tone(pants)
	mud = "#5e4230"
	# chân sau (xa) + chân trước
	s.poly([(5, 30), (8, 30), (8, 41), (5, 41)], p_d)
	s.rect(5, 36, 8, 41, SKIN["sh"])
	s.poly([(8, 29), (12, 29), (12, 41), (9, 41)], p_b, p_hi, p_d)
	s.rect(9, 36, 12, 41, SKIN["base"], SKIN["hi"], SKIN["sh"])
	if legs_mud:
		s.rect(5, 39, 8, 42, mud)
		s.rect(9, 39, 13, 42, "#6e4e36")
		s.px(9, 39, "#8a6a4a")
	else:
		s.rect(4, 41, 8, 43, "#4a3428")
		s.rect(9, 41, 13, 43, "#5a4030")
	s.line([(8, 35), (11, 35)], p_d)  # gấu quần xắn
	# mông + lưng khom
	s.ell(3, 22, 13, 33, p_b, p_hi, p_d)
	s.poly([(4, 24), (9, 20), (16, 20), (20, 23), (19, 28), (12, 30), (5, 30)], sh_b, sh_hi, sh_d)
	s.line([(6, 29), (12, 29)], sh_d)
	if scarf:
		for x in range(15, 20):
			s.px(x, 22, scarf[0] if x % 2 else scarf[1])
			s.px(x, 23, scarf[1] if x % 2 else scarf[0])
	# đầu cúi
	s.ell(15, 22, 22, 30, SKIN["base"], SKIN["hi"], SKIN["sh"])
	s.rect(15, 22, 18, 27, hair)
	s.px(20, 27, "#2a1a20")
	s.px(21, 29, SKIN["sh"])
	# tay
	if pose == "reach":
		s.line([(16, 25), (18, 31)], sh_b, 2)
		s.line([(18, 32), (20, 37)], SKIN["base"], 2)
		s.ell(18, 36, 22, 40, SKIN["base"], SKIN["hi"], SKIN["sh"])
		for k in range(3):
			s.line([(19 + k, 35), (18 + k * 2, 41)], "#d8b048" if k % 2 else "#a8862e")
	elif pose == "cut":
		s.line([(15, 25), (15, 30)], sh_d, 2)
		s.line([(15, 30), (19, 33)], SKIN["sh"], 2)
		s.line([(17, 25), (20, 29)], sh_b, 2)
		s.line([(20, 29), (22, 26)], SKIN["base"], 2)
		# liềm
		s.line([(22, 25), (23, 22), (22, 19)], "#e4ecf0")
		s.px(21, 19, "#9aa6b0")
		# nắm lúa vừa cắt
		for k in range(4):
			s.line([(18 + k * 0.6, 34), (17 + k, 38 + k % 2)], "#c79a3a" if k % 2 else "#e8c254")
	elif pose == "pick":
		s.line([(16, 25), (18, 31)], sh_b, 2)
		s.line([(18, 32), (19, 37)], SKIN["base"], 2)
		s.ell(16, 35, 23, 41, "#4f9a3c", "#7cc456", "#2f6a2c")
		s.px(19, 36, "#a8dc6a")
	elif pose == "rake":
		s.line([(17, 31), (23, 41)], "#a8743e", 2)
		s.rect(18, 41, 24, 43, "#8a5a32", "#c48d52")
		s.line([(16, 25), (18, 31)], sh_b, 2)
		s.ell(17, 30, 21, 34, SKIN["base"], SKIN["hi"], SKIN["sh"])
	if extra:
		extra(s)
	# nón lá (nghiêng về trước theo đầu)
	nonla_side(s, 17, 14, 15, tilt=0.5)
	return s.image()
