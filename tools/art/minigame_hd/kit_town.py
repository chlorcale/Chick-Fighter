"""Bộ tiện ích vẽ pixel kiểu Stardew Valley cho các trang mini-game phố (stall / lottery / class).

Dựa trên Cv của build_race_backdrop.py; thêm: dải màu lệch sắc (bóng ngả tím-lam, sáng ngả vàng ấm), viền màu
(không bao giờ đen tuyền), đa giác/tô theo hàm, chữ pixel 3×5, vật liệu (vữa loang, gạch men, gỗ vân, tôn sóng…).
"""
from __future__ import annotations

import colorsys
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from build_race_backdrop import Cv, dith, h2, hx, mix, shade, vnoise  # noqa: E402,F401

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "art", "minigames")
W, H = 384, 216

INK = hx("2e1c2b")        # viền sẫm nhất: nâu tím
INK_SOFT = hx("4a2e36")


def C(c):
	return hx(c) if isinstance(c, str) else c


# ---------------------------------------------------------------------------- màu

def _hue_toward(h, target, amt):
	d = (target - h + 0.5) % 1.0 - 0.5
	return (h + d * amt) % 1.0


def tone(c, k: float):
	"""k<0: tối + ngả tím lam; k>0: sáng + ngả vàng ấm. |k|≈1 là một bậc."""
	c = C(c)
	r, g, b = (v / 255.0 for v in c[:3])
	h, l, s = colorsys.rgb_to_hls(r, g, b)
	if k < 0:
		a = min(1.0, -k)
		h = _hue_toward(h, 0.72, 0.07 * -k)
		l = max(0.0, l - 0.085 * -k)
		s = min(1.0, s * (1.0 + 0.05 * -k)) if l > 0.2 else s * (1.0 - 0.1 * a)
	else:
		h = _hue_toward(h, 0.13, 0.06 * k)
		l = min(1.0, l + 0.075 * k)
		s = s * (1.0 - 0.04 * k)
	r, g, b = colorsys.hls_to_rgb(h, l, s)
	return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)), c[3] if len(c) > 3 else 255)


def ramp(c, lo=-2, hi=2):
	"""Dải màu từ lo..hi bậc (mặc định 5 màu, chỉ số 2 = màu gốc)."""
	return [tone(c, k) for k in range(lo, hi + 1)]


def ink_of(c, t=0.62):
	"""Màu viền theo màu khối: tối và ngả tím, không đen tuyền."""
	return mix(tone(c, -3.2), INK, t)


# ---------------------------------------------------------------------------- lớp vẽ

class L(Cv):
	"""Canvas không cuộn, có thêm hàm tô."""

	def __init__(self, w=W, h=H):
		super().__init__(w, h, wrap=False)

	def fill(self, x, y, w, h, fn):
		for yy in range(int(y), int(y + h)):
			for xx in range(int(x), int(x + w)):
				self.set(xx, yy, fn(xx, yy))

	def mask_poly(self, pts):
		m = Image.new("L", (self.w, self.h), 0)
		ImageDraw.Draw(m).polygon([(int(round(a)), int(round(b))) for a, b in pts], fill=255)
		return m

	def poly(self, pts, c):
		m = self.mask_poly(pts)
		self.fill_mask(m, c)

	def fill_mask(self, m, c):
		mp = m.load()
		bb = m.getbbox()
		if not bb:
			return
		fn = c if callable(c) else None
		for y in range(bb[1], bb[3]):
			for x in range(bb[0], bb[2]):
				if mp[x, y]:
					self.set(x, y, fn(x, y) if fn else c)

	def ell(self, x0, y0, x1, y1, c):
		"""Elip trong hộp [x0,x1)×[y0,y1) (giống PIL)."""
		m = Image.new("L", (self.w, self.h), 0)
		ImageDraw.Draw(m).ellipse([int(x0), int(y0), int(x1) - 1, int(y1) - 1], fill=255)
		self.fill_mask(m, c)

	def box(self, x0, y0, x1, y1, c):
		"""Hình chữ nhật [x0,x1)×[y0,y1)."""
		if callable(c):
			self.fill(x0, y0, x1 - x0, y1 - y0, c)
		else:
			self.rect(x0, y0, x1 - x0, y1 - y0, c)

	def px(self, x, y, c):
		self.set(x, y, c)

	def blend(self, x, y, c, a):
		b = self.get(x, y)
		if b[3] == 0:
			return
		c = C(c)
		self.p[int(x), int(y)] = (int(b[0] + (c[0] - b[0]) * a), int(b[1] + (c[1] - b[1]) * a),
			int(b[2] + (c[2] - b[2]) * a), b[3])

	def darken_box(self, x0, y0, x1, y1, a, col=hx("3a2850"), fn=None):
		"""Đổ bóng nhẹ (nhân màu về phía tím sẫm)."""
		for y in range(int(y0), int(y1)):
			for x in range(int(x0), int(x1)):
				if 0 <= x < self.w and 0 <= y < self.h:
					aa = a if fn is None else fn(x, y)
					if aa > 0:
						self.blend(x, y, col, aa)

	def paste(self, other, ox=0, oy=0):
		im = other.im if isinstance(other, Cv) else other
		self.im.alpha_composite(im, (int(ox), int(oy)))
		self.p = self.im.load()

	def outline(self, col=None, diag=False, only_bottom_dark=False):
		"""Viền 1 px ra ngoài phần đục: màu viền lấy từ khối kề (tối + ngả tím)."""
		src = self.im.copy()
		sp = src.load()
		w, h = self.w, self.h
		offs = [(0, 1), (0, -1), (1, 0), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
		for y in range(h):
			for x in range(w):
				if sp[x, y][3] > 0:
					continue
				nb = None
				for dx, dy in offs:
					xx, yy = x + dx, y + dy
					if 0 <= xx < w and 0 <= yy < h and sp[xx, yy][3] > 128:
						nb = sp[xx, yy]
						break
				if nb is not None:
					self.p[x, y] = C(col) if col is not None else ink_of(nb)
		return self

	def inner_edge(self, side, fn_or_col, width=1):
		"""Tô viền trong theo một cạnh (bottom/top/left/right)."""
		src = self.im.copy()
		sp = src.load()
		dx, dy = {"bottom": (0, 1), "top": (0, -1), "right": (1, 0), "left": (-1, 0)}[side]
		for y in range(self.h):
			for x in range(self.w):
				if sp[x, y][3] < 200:
					continue
				for k in range(1, width + 1):
					xx, yy = x + dx * k, y + dy * k
					if not (0 <= xx < self.w and 0 <= yy < self.h) or sp[xx, yy][3] < 200:
						c = fn_or_col(sp[x, y]) if callable(fn_or_col) else fn_or_col
						self.p[x, y] = c
						break

	def copy(self):
		n = L(self.w, self.h)
		n.im = self.im.copy()
		n.p = n.im.load()
		return n

	def save_to(self, page, name):
		d = os.path.join(OUT, page)
		os.makedirs(d, exist_ok=True)
		self.im.save(os.path.join(d, name + ".png"))


def opaque(cv: L, bg=hx("000000")):
	"""Đảm bảo đục hoàn toàn (cho bg.png)."""
	base = Image.new("RGBA", (cv.w, cv.h), C(bg))
	base.alpha_composite(cv.im)
	cv.im = base
	cv.p = cv.im.load()
	return cv


# ---------------------------------------------------------------------------- chữ pixel 3×5

FONT = {
	"A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"],
	"C": ["011", "100", "100", "100", "011"], "D": ["110", "101", "101", "101", "110"],
	"E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
	"G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"],
	"I": ["111", "010", "010", "010", "111"], "J": ["001", "001", "001", "101", "010"],
	"K": ["101", "110", "100", "110", "101"], "L": ["100", "100", "100", "100", "111"],
	"M": ["10001", "11011", "10101", "10001", "10001"], "N": ["1001", "1101", "1011", "1001", "1001"],
	"O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
	"Q": ["010", "101", "101", "110", "011"], "R": ["110", "101", "110", "101", "101"],
	"S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"],
	"U": ["101", "101", "101", "101", "111"], "V": ["101", "101", "101", "101", "010"],
	"W": ["10001", "10001", "10101", "10101", "01010"], "X": ["101", "101", "010", "101", "101"],
	"Y": ["101", "101", "010", "010", "010"], "Z": ["111", "001", "010", "100", "111"],
	"0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
	"2": ["110", "001", "010", "100", "111"], "3": ["110", "001", "010", "001", "110"],
	"4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "110", "001", "110"],
	"6": ["011", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
	"8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "110"],
	".": ["0", "0", "0", "0", "1"], ",": ["0", "0", "0", "1", "1"], "-": ["000", "000", "111", "000", "000"],
	":": ["0", "1", "0", "1", "0"], "!": ["1", "1", "1", "0", "1"], "/": ["001", "001", "010", "100", "100"],
	"+": ["000", "010", "111", "010", "000"], "'": ["1", "1", "0", "0", "0"], "&": ["010", "101", "010", "101", "011"],
	"?": ["110", "001", "010", "000", "010"], "%": ["101", "001", "010", "100", "101"],
}


def text_w(s: str, sp=1) -> int:
	w = 0
	for ch in s:
		if ch == " ":
			w += 2 + sp
		else:
			w += len(FONT.get(ch.upper(), FONT["?"])[0]) + sp
	return max(0, w - sp)


def text(cv: Cv, x, y, s: str, c, sp=1, shadow=None, scale=1):
	"""Viết chữ 3×5 (hoa). shadow: màu bóng lệch (1,1)."""
	cx = int(x)
	for ch in s:
		if ch == " ":
			cx += (2 + sp) * scale
			continue
		g = FONT.get(ch.upper(), FONT["?"])
		for j, row in enumerate(g):
			for i, b in enumerate(row):
				if b == "1":
					for sy in range(scale):
						for sx in range(scale):
							if shadow is not None:
								cv.set(cx + i * scale + sx + 1, y + j * scale + sy + 1, shadow)
		for j, row in enumerate(g):
			for i, b in enumerate(row):
				if b == "1":
					for sy in range(scale):
						for sx in range(scale):
							cv.set(cx + i * scale + sx, y + j * scale + sy, c)
		cx += (len(g[0]) + sp) * scale
	return cx


def text_c(cv, cx, y, s, c, sp=1, shadow=None, scale=1):
	return text(cv, cx - text_w(s, sp) * scale // 2, y, s, c, sp, shadow, scale)


# ---------------------------------------------------------------------------- vật liệu

def plaster_fn(base, seed, stain=hx("8a7a5a"), stain_amt=0.35, cell=22, grain=0.5, wet_bottom=None):
	"""Vữa sơn: loang ố tần số thấp (lượng tử 3 bậc + dither ở mép), lấm tấm hạt."""
	r = ramp(base)

	def fn(x, y):
		n = vnoise(x, y, cell, 4096, seed) * 0.65 + vnoise(x, y, cell // 3 + 1, 4096, seed + 7) * 0.35
		if wet_bottom is not None:
			n += max(0.0, (y - wet_bottom[0]) / max(1, wet_bottom[1])) * 0.5
		c = r[2]
		if n > 0.62:
			c = mix(r[2], tone(stain, 0), stain_amt * 0.55) if dith(x, y, min(1, (n - 0.62) * 9)) else r[2]
			if n > 0.74:
				c = mix(r[2], tone(stain, -0.5), stain_amt)
		elif n < 0.3:
			c = r[3] if dith(x, y, min(1, (0.3 - n) * 8)) else r[2]
		g = h2(x, y, seed + 99)
		if g < 0.035 * grain:
			c = tone(c, -0.6)
		elif g > 1 - 0.03 * grain:
			c = tone(c, 0.5)
		return c
	return fn


def peel(cv: L, x, y, w, h, seed, under=hx("b4a597"), brick=None, rim_hi=None):
	"""Mảng sơn bong: hình loang, mép sáng trên, bóng dưới, lộ vữa xám/gạch."""
	rng = random.Random(seed)
	pts = []
	n = 9
	for i in range(n):
		a = i / n * math.tau
		rr = 0.65 + rng.random() * 0.4
		pts.append((x + w / 2 + math.cos(a) * w / 2 * rr, y + h / 2 + math.sin(a) * h / 2 * rr))
	m = cv.mask_poly(pts)
	mp = m.load()
	inside = set()
	bb = m.getbbox()
	if not bb:
		return
	for yy in range(bb[1], bb[3]):
		for xx in range(bb[0], bb[2]):
			if mp[xx, yy]:
				inside.add((xx, yy))
	for (xx, yy) in inside:
		c = under
		if brick is not None:
			if (yy % 4 == 0) or ((xx + (yy // 4) * 4) % 9 == 0):
				c = tone(brick, -1.2)
			else:
				c = brick if h2(xx, yy, seed) > 0.25 else tone(brick, -0.4)
		elif h2(xx, yy, seed) < 0.15:
			c = tone(under, -0.5)
		cv.set(xx, yy, c)
	for (xx, yy) in inside:
		if (xx, yy - 1) not in inside:
			cv.set(xx, yy - 1, rim_hi or tone(cv.get(xx, yy - 1), 0.9))
		if (xx, yy + 1) not in inside:
			cv.set(xx, yy, tone(cv.get(xx, yy), -1.0))
		if (xx - 1, yy) not in inside:
			cv.set(xx, yy, tone(cv.get(xx, yy), -0.7))


def crack(cv: L, x, y, length, seed, col=None, down=True):
	rng = random.Random(seed)
	for i in range(length):
		c = col or tone(cv.get(x, y), -1.6)
		cv.set(x, y, c)
		if rng.random() < 0.15 and i > 2:
			cv.set(x + rng.choice((-1, 1)), y + 1, tone(cv.get(x, y + 1), -0.9))
		y += 1 if down else 0
		x += rng.choice((-1, 0, 0, 1))


def wood_fn(base, seed, horizontal=True, plank=None, knot=0.004):
	"""Vân gỗ: sọc dài lệch theo nhiễu + mắt gỗ."""
	r = ramp(base)

	def fn(x, y):
		u, v = (x, y) if horizontal else (y, x)
		pl = (v // plank) if plank else 0
		wv = v + vnoise(u, pl * 31, 18, 4096, seed + pl) * 3.0
		s = math.sin(wv * 1.7 + vnoise(u * 0.3, pl, 9, 4096, seed + 3) * 4)
		c = r[2]
		if s > 0.82:
			c = r[1]
		elif s < -0.9:
			c = r[3] if h2(u, v, seed) > 0.4 else r[2]
		if plank and v % plank == 0:
			c = r[0]
		elif plank and v % plank == 1:
			c = r[3]
		if h2(u // 3, v // 2, seed + 5) < knot:
			c = r[0]
		return c
	return fn


def tiles_fn(c1, c2, tw, th, x0=0, y0=0, grout=None, motif=None, hi=True):
	"""Gạch men vuông: mạch vữa, mép sáng trên-trái, bóng phải-dưới, hoạ tiết tuỳ chọn."""
	g = grout or tone(c1, -1.8)

	def fn(x, y):
		lx = (x - x0) % tw
		ly = (y - y0) % th
		ix = (x - x0) // tw
		iy = (y - y0) // th
		base = c1 if (ix + iy) % 2 == 0 or c2 is None else c2
		if lx == 0 or ly == 0:
			return g
		if hi and (ly == 1 or lx == 1):
			return tone(base, 0.8)
		if hi and (lx == tw - 1 or ly == th - 1):
			return tone(base, -0.6)
		if motif:
			m = motif(lx, ly, ix, iy)
			if m is not None:
				return m
		return base
	return fn


def corrugated_fn(base, period=4, seed=1, rust=0.0, horizontal=False):
	r = ramp(base)

	def fn(x, y):
		u = y if horizontal else x
		p = u % period
		c = [r[3], r[2], r[1], r[2]][p * 4 // period] if period >= 4 else r[2]
		if rust > 0:
			n = vnoise(x, y, 7, 4096, seed)
			if n > 1 - rust:
				c = mix(c, hx("9a5532"), 0.55 if dith(x, y, (n - (1 - rust)) * 6) else 0.3)
		return c
	return fn


def bayer_band(cv: L, x0, y0, x1, y1, c_top, c_bot, edge=4):
	"""Vùng 2 màu: đổi màu ở giữa với dải dither cao `edge` px (chỉ ở mép)."""
	mid = (y0 + y1) / 2
	for y in range(int(y0), int(y1)):
		t = (y - (mid - edge / 2)) / max(1, edge)
		t = max(0.0, min(1.0, t))
		for x in range(int(x0), int(x1)):
			cv.set(x, y, c_bot if dith(x, y, t) else c_top)


def stops_fill(cv: L, x0, y0, x1, y1, stops, edge=3):
	"""Dải màu dọc theo các mốc [(y, màu)], dither chỉ trong edge px quanh mốc."""
	for y in range(int(y0), int(y1)):
		k = max([i for i, (sy, _) in enumerate(stops) if sy <= y] or [0])
		c0 = C(stops[k][1])
		if k + 1 < len(stops):
			ny = stops[k + 1][0]
			t = (y - (ny - edge)) / max(1, edge)
			c1 = C(stops[k + 1][1])
		else:
			t, c1 = 0, c0
		t = max(0.0, min(1.0, t))
		for x in range(int(x0), int(x1)):
			cv.set(x, y, c1 if dith(x, y, t) else c0)


def leafy(cv: L, cx, cy, r, base, seed, count=8, spread=1.0, squash=0.8):
	"""Tán lá: nhiều cụm tròn, 4 bậc sáng (sáng lệch trên-trái), lấm tấm lá rời ở mép."""
	rng = random.Random(seed)
	rr = ramp(base)
	circ = []
	for _ in range(count):
		ox = rng.uniform(-r, r) * spread
		oy = rng.uniform(-r * 0.55, r * 0.45) * spread
		circ.append((cx + ox, cy + oy, rng.uniform(r * 0.42, r * 0.75)))
	layers = [(rr[0], 0, 0), (rr[1], 0.9, 0.9), (rr[2], 2.0, 2.0), (rr[3], 3.4, 3.2), (rr[4], 4.6, 4.4)]
	for col, shrink, sh in layers:
		for (x, y, q) in circ:
			q2 = q - shrink
			if q2 <= 0.6:
				continue
			cv.ellipse(x - sh * 0.45, y - sh * 0.7, q2, q2 * squash, col)
	# lá rời ở mép
	for _ in range(count * 6):
		a = rng.uniform(0, math.tau)
		x, y, q = rng.choice(circ)
		ex = x + math.cos(a) * (q + 0.5)
		ey = y + math.sin(a) * (q * squash + 0.5)
		cv.set(ex, ey, rr[rng.choice((0, 1, 1, 2))])


def contact_shadow(cv: L, cx, cy, rx, ry, a=0.45, col=hx("38254a")):
	for y in range(int(cy - ry), int(cy + ry + 1)):
		for x in range(int(cx - rx), int(cx + rx + 1)):
			dx = (x + 0.5 - cx) / rx
			dy = (y + 0.5 - cy) / max(ry, 0.5)
			d = dx * dx + dy * dy
			if d <= 1.0:
				k = a * (1.0 if d < 0.55 else 0.6)
				if d >= 0.55 and not dith(x, y, 0.6):
					continue
				cv.blend(x, y, col, k)


def cable(cv: L, x0, y0, x1, y1, sag, c, seed=0):
	"""Dây điện võng (parabol)."""
	n = int(abs(x1 - x0) + abs(y1 - y0)) + 2
	last = None
	for i in range(n + 1):
		t = i / n
		x = x0 + (x1 - x0) * t
		y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
		p = (int(round(x)), int(round(y)))
		if p != last:
			cv.set(p[0], p[1], c)
			last = p


def bulb(cv: L, x, y, cord_top=0, glass=hx("fff2b8"), cord=hx("3a2a30")):
	"""Bóng đèn tròn treo (đèn sợi đốt): dây, đui, bóng sáng."""
	for yy in range(int(cord_top), int(y)):
		cv.set(x, yy, cord)
	cv.rect(x - 1, y, 3, 2, hx("6a5a52"))
	cv.set(x - 1, y, hx("8a7a6a"))
	cv.rect(x - 2, y + 2, 5, 4, glass)
	cv.rect(x - 1, y + 6, 3, 1, glass)
	cv.set(x - 1, y + 3, hx("ffffff"))
	cv.set(x + 2, y + 4, hx("f2c46a"))
	cv.set(x + 1, y + 6, hx("f2c46a"))


def stool(cv: L, x, y, col, w=12, h=10):
	"""Ghế nhựa đẩu (mặt trên tại y, chân chạm đất tại y+h)."""
	r = ramp(col)
	cv.rect(x, y, w, 2, r[3])
	cv.hline(x, y, w, r[4])
	cv.rect(x, y + 2, w, 1, r[1])
	for lx in (x + 1, x + w - 3):
		cv.rect(lx, y + 3, 2, h - 3, r[2])
		cv.vline(lx + 1, y + 3, h - 3, r[1])
	cv.rect(x + 3, y + 3, w - 6, 3, r[2])
	cv.hline(x + 3, y + 5, w - 6, r[1])
	for k in range(x + 4, x + w - 4, 2):
		cv.set(k, y + 3, r[0])


def potted(cv: L, x, y, pot, leaf, seed, w=12, h=9, flowers=None):
	"""Chậu cây: miệng chậu tại y (đáy y+h), bụi lá phía trên."""
	r = ramp(pot)
	cv.poly([(x, y), (x + w, y), (x + w - 2, y + h), (x + 2, y + h)], r[2])
	cv.rect(x - 1, y, w + 2, 2, r[3])
	cv.hline(x - 1, y, w + 2, r[4])
	for yy in range(y + 2, y + h):
		cv.set(x + w - 3 - (yy - y) * 2 // h, yy, r[1])
		cv.set(x + w - 2 - (yy - y) * 2 // h, yy, r[0])
	leafy(cv, x + w / 2, y - 4, w * 0.48, leaf, seed, count=6)
	if flowers:
		rng = random.Random(seed + 1)
		for _ in range(5):
			fx = x + rng.randrange(1, w)
			fy = y - rng.randrange(3, 10)
			cv.set(fx, fy, flowers)
			cv.set(fx + 1, fy, tone(flowers, -1))


def save_png(cv, page, name):
	cv.save_to(page, name)


def frames(imgs):
	w = sum(i.w for i in imgs)
	h = max(i.h for i in imgs)
	s = L(w, h)
	x = 0
	for i in imgs:
		s.paste(i, x, h - i.h)
		x += i.w
	return s
