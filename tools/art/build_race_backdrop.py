"""Nền màn đua xe đường quê kiểu Stardew Valley (pixel-art chi tiết, lặp ngang liền mạch).

Ghi vào game/art/race/bg/ (toạ độ y ghi trong ngoặc là toạ độ thế giới của màn đua, khung gốc 384×216):
  sky_day.png / sky_sunset.png     64×82   trời (y −8..73), dải màu có pha điểm (dither) ở chỗ chuyển
  clouds.png                       dải 4 đám mây phồng kiểu Stardew (vùng cắt: CLOUD_RECTS)
  far_day.png / far_sunset.png     480×36  bờ sông bên kia (y 39..74): rặng dừa mờ, nhà sàn, chùa
  river_day.png / river_sunset.png 256×24  mặt sông (y 75..98): bóng bờ, gợn sóng, ánh nước
  fields.png                       768×44  bờ sông gần + ruộng (y 92..135): sậy, lục bình, đăng cá, ruộng
                                           mạ/lúa chín/ruộng nước/gốc rạ/ao sen, bờ ruộng xéo, đống rơm, miếu,
                                           chòi canh, cờ đuổi chim
  mid_ground.png                   320×10  dải cỏ dưới hàng cây (y 127..136)
  verge_back.png                   256×11  lề cỏ + đất phía sau mặt đường (y 131..141)
  road.png                         512×64  đường bê tông ba làn (y 142..205): tấm bê tông, khe co giãn, mảng
                                           vá nhựa, vết nứt, vết dầu, vệt bánh xe, vạch sơn mòn
  verge_front.png                  256×42  lề đất + cỏ phía trước (y 206..247)
  poles.png                        3 ô 30×84 cột điện bê tông chữ H (chân ở giữa-dưới ô): 0 = thường,
                                   1 = có bình biến áp, 2 = loa phường + đèn đường
  hazards.png                      ổ gà (2 kiểu), vũng nước, lúa phơi trên bạt (vùng cắt: HAZARD_RECTS)
  front_tufts.png                  4 ô 28×24 bụi cỏ sát ống kính
  critters.png                     các ô 20×16: trâu (2 khung), người cấy (2 khung), bù nhìn, cò (2 kiểu)

Bảng màu ấm, đổ bóng ngả xanh/tím, viền màu đậm (không đen tuyền) như Stardew Valley.
Chạy:  python tools/art/build_race_backdrop.py <project_root>
"""
from __future__ import annotations

import math
import os
import random
import sys

from PIL import Image

# ---------------------------------------------------------------------------- tiện ích


def hx(s: str, a: int = 255) -> tuple:
	s = s.lstrip("#")
	return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def mix(a, b, t: float) -> tuple:
	return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


def shade(c, d: int) -> tuple:
	return tuple(max(0, min(255, c[i] + d)) for i in range(3)) + (255,)


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dith(x: int, y: int, t: float) -> bool:
	"""True → lấy màu thứ hai (pha điểm có thứ tự 4×4)."""
	return t * 16.0 > BAYER4[y % 4][x % 4] + 0.5


def h2(i: int, j: int, seed: int) -> float:
	v = (i * 374761393 + j * 668265263 + seed * 2246822519) & 0xFFFFFFFF
	v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
	return ((v ^ (v >> 16)) & 0xFFFF) / 65535.0


def vnoise(x: float, y: float, cell: int, width: int, seed: int) -> float:
	"""Nhiễu giá trị 2D, lặp theo x với chu kỳ width (width chia hết cho cell)."""
	gx = max(1, width // cell)
	x0 = math.floor(x / cell)
	y0 = math.floor(y / cell)
	fx = x / cell - x0
	fy = y / cell - y0
	sx = fx * fx * (3 - 2 * fx)
	sy = fy * fy * (3 - 2 * fy)

	def g(i, j):
		return h2(i % gx, j, seed)

	a = g(x0, y0) + (g(x0 + 1, y0) - g(x0, y0)) * sx
	b = g(x0, y0 + 1) + (g(x0 + 1, y0 + 1) - g(x0, y0 + 1)) * sx
	return a + (b - a) * sy


def per(x: float, width: int, terms) -> float:
	"""Tổng các sóng sin có tần số nguyên theo chu kỳ width → lặp liền mạch."""
	return sum(a * math.sin(2 * math.pi * f * x / width + ph) for a, f, ph in terms)


class Cv:
	def __init__(self, w: int, h: int, wrap: bool = True):
		self.w, self.h, self.wrap = w, h, wrap
		self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
		self.p = self.im.load()

	def set(self, x, y, c) -> None:
		if c is None:
			return
		x = int(math.floor(x))
		y = int(math.floor(y))
		if self.wrap:
			x %= self.w
		if x < 0 or x >= self.w or y < 0 or y >= self.h:
			return
		if isinstance(c, str):
			c = hx(c)
		if len(c) == 3:
			c = c + (255,)
		if c[3] >= 255:
			self.p[x, y] = c
			return
		if c[3] <= 0:
			return
		b = self.p[x, y]
		if b[3] == 0:
			self.p[x, y] = c
			return
		a = c[3] / 255.0
		self.p[x, y] = (int(round(b[0] + (c[0] - b[0]) * a)), int(round(b[1] + (c[1] - b[1]) * a)),
			int(round(b[2] + (c[2] - b[2]) * a)), max(b[3], c[3]))

	def get(self, x, y) -> tuple:
		x = int(x)
		y = int(y)
		if self.wrap:
			x %= self.w
		if 0 <= x < self.w and 0 <= y < self.h:
			return self.p[x, y]
		return (0, 0, 0, 0)

	def rect(self, x, y, w, h, c) -> None:
		for yy in range(int(y), int(y + h)):
			for xx in range(int(x), int(x + w)):
				self.set(xx, yy, c)

	def hline(self, x, y, w, c) -> None:
		self.rect(x, y, w, 1, c)

	def vline(self, x, y, h, c) -> None:
		self.rect(x, y, 1, h, c)

	def ellipse(self, cx, cy, rx, ry, c) -> None:
		for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
			for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
				dx = (xx + 0.5 - cx) / max(rx, 0.01)
				dy = (yy + 0.5 - cy) / max(ry, 0.01)
				if dx * dx + dy * dy <= 1.0:
					self.set(xx, yy, c)

	def line(self, x0, y0, x1, y1, c) -> None:
		x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
		dx = abs(x1 - x0)
		dy = -abs(y1 - y0)
		sx = 1 if x0 < x1 else -1
		sy = 1 if y0 < y1 else -1
		err = dx + dy
		while True:
			self.set(x0, y0, c)
			if x0 == x1 and y0 == y1:
				return
			e2 = 2 * err
			if e2 >= dy:
				err += dy
				x0 += sx
			if e2 <= dx:
				err += dx
				y0 += sy

	def grid(self, ox, oy, rows, pal) -> None:
		"""Vẽ lưới ký tự; '.' hoặc ' ' = trong suốt."""
		for j, row in enumerate(rows):
			for i, ch in enumerate(row):
				if ch in ". ":
					continue
				self.set(ox + i, oy + j, pal[ch])

	def save(self, path: str) -> None:
		self.im.save(path)


# ---------------------------------------------------------------------------- trời + mây

HORIZON = 74
SKY_TOP = -8
SKY_DAY = [(-8, "#3d7bcc"), (8, "#4d8cd5"), (20, "#61a0dc"), (31, "#79b2e1"), (41, "#93c3e5"), (50, "#add3e8"),
	(58, "#c6e1e8"), (66, "#dcece2")]
SKY_SUNSET = [(-8, "#2a2858"), (8, "#41357a"), (20, "#62428a"), (31, "#8f508c"), (41, "#bc607f"), (50, "#de7d6c"),
	(58, "#f2a05f"), (66, "#fbc977")]


def build_sky(stops) -> Cv:
	h = HORIZON - SKY_TOP
	cv = Cv(64, h)
	for r in range(h):
		y = SKY_TOP + r
		k = max(i for i, (sy, _) in enumerate(stops) if sy <= y)
		c0 = hx(stops[k][1])
		nxt = stops[k + 1][0] if k + 1 < len(stops) else HORIZON + 10
		c1 = hx(stops[k + 1][1]) if k + 1 < len(stops) else c0
		# chỉ hai hàng cuối mỗi dải pha điểm sang dải sau (ô cờ thưa → ô cờ đều), như trời Stardew
		t = 0.0
		if y == nxt - 2:
			t = 0.25
		elif y == nxt - 1:
			t = 0.5
		for x in range(64):
			cv.set(x, r, c1 if dith(x, r, t) else c0)
	return cv


CLOUD_SHAPES = [
	(56, 20, [(12, 13, 7), (22, 9, 9), (34, 8, 8), (45, 12, 7), (30, 14, 8)]),
	(40, 16, [(10, 10, 6), (19, 7, 7), (29, 9, 6), (20, 11, 6)]),
	(78, 25, [(12, 17, 8), (24, 12, 10), (38, 9, 10), (52, 12, 9), (65, 17, 7), (44, 17, 8), (28, 17, 8)]),
	(30, 12, [(8, 8, 5), (16, 6, 6), (23, 8, 4)]),
]


def build_clouds():
	total = sum(w for w, _, _ in CLOUD_SHAPES) + 2 * len(CLOUD_SHAPES)
	hmax = max(h for _, h, _ in CLOUD_SHAPES)
	cv = Cv(total, hmax, wrap=False)
	hi, base, sh, deep = hx("#ffffff"), hx("#eef3fa"), hx("#cfdcef"), hx("#adc0dd")
	rects = []
	ox = 0
	lx, ly = -0.45, -0.89
	for w, h, circles in CLOUD_SHAPES:
		flat = h - 2
		for y in range(h):
			for x in range(w):
				best = None
				for cx, cy, r in circles:
					dx = (x + 0.5 - cx) / r
					dy = (y + 0.5 - cy) / r
					d = dx * dx + dy * dy
					if d <= 1.0 and (best is None or cy > best[2] or (cy == best[2] and d < best[3])):
						best = (dx, dy, cy, d)
				if best is None or y > flat:
					continue
				dx, dy = best[0], best[1]
				s = dx * lx + dy * ly
				if y >= flat - 1:
					c = deep
				elif s > 0.5:
					c = hi
				elif s > -0.1:
					c = base
				elif s > -0.5:
					c = sh
				else:
					c = deep
				cv.set(ox + x, y, c)
		rects.append((ox, 0, w, h))
		ox += w + 2
	return cv, rects


# ---------------------------------------------------------------------------- bờ sông xa

FAR_DAY = dict(haze1="#97bcac", haze1_hi="#a9cab8", haze2="#76a28d", haze2_hi="#8bb59c", haze2_dk="#62907b",
	wall="#cfc6a9", wall_dk="#aea68c", roof_red="#b47c69", roof_thatch="#bba87b", roof_tin="#93a7b0",
	post="#6b8476", window="#5d7469", gold="#d4b46b", shore="#c8ddd2", shore_dk="#8fb0a3")
FAR_SUNSET = dict(haze1="#a17598", haze1_hi="#b4849b", haze2="#77537e", haze2_hi="#8e6483", haze2_dk="#5f436c",
	wall="#c99c8e", wall_dk="#a67f7c", roof_red="#ad5f66", roof_thatch="#b48272", roof_tin="#83718f",
	post="#55405f", window="#4b3656", gold="#eeaa62", shore="#e7a882", shore_dk="#9c6b83")


def palm(cv: Cv, x: int, base: int, height: int, trunk, crown, crown_hi, lean: float, size: int) -> None:
	tx, ty = x, base
	for i in range(height):
		t = i / max(1, height)
		tx = x + int(round(lean * t * t * height / 5.0))
		ty = base - i
		cv.set(tx, ty, trunk)
	cx, cy = tx, ty - 1
	# tàu lá rủ: mỗi bên 2–3 tàu
	for side in (-1, 1):
		for k, (drop, ln) in enumerate([(0.15, size), (0.55, size - 1), (1.1, size - 2)]):
			for s in range(1, ln + 1):
				px = cx + side * s
				py = cy + int(round(drop * s * s / max(1, ln))) - (1 if k == 0 and s < ln // 2 else 0)
				cv.set(px, py, crown if k else crown_hi)
	cv.set(cx, cy - 1, crown_hi)
	cv.set(cx, cy, crown)
	cv.set(cx - 1, cy - 1, crown)
	cv.set(cx + 1, cy - 1, crown)


def stilt_house(cv: Cv, x: int, bot: int, w: int, pal, roof_key: str, R) -> None:
	wall_h = R.randint(4, 6)
	post_h = R.randint(2, 3)
	wall_bot = bot - post_h
	wall_top = wall_bot - wall_h + 1
	for px in range(x, x + w, 4):
		cv.vline(px, wall_bot + 1, post_h, pal["post"])
	cv.vline(x + w - 1, wall_bot + 1, post_h, pal["post"])
	cv.rect(x, wall_top, w, wall_h, pal["wall"])
	cv.vline(x + w - 1, wall_top, wall_h, pal["wall_dk"])
	cv.hline(x, wall_bot, w, pal["wall_dk"])
	for wx in range(x + 2, x + w - 3, 5):
		cv.rect(wx, wall_top + 1, 2, 2, pal["window"])
	rh = R.randint(3, 5)
	roof = hx(pal[roof_key])
	for i in range(rh):
		y = wall_top - 1 - i
		l = x - 2 + i
		r = x + w + 1 - i
		cv.hline(l, y, r - l + 1, shade(roof, -14) if i == 0 else (shade(roof, 12) if i == rh - 1 else roof))


def pagoda(cv: Cv, x: int, bot: int, pal) -> None:
	gold = hx(pal["gold"])
	wall = hx(pal["wall"])
	roof = hx(pal["roof_red"])
	cv.rect(x + 4, bot - 6, 18, 6, wall)
	cv.rect(x + 7, bot - 4, 3, 4, pal["window"])
	cv.rect(x + 16, bot - 4, 3, 4, pal["window"])
	y = bot - 7
	for w in (26, 18, 10):
		l = x + (26 - w) // 2
		cv.hline(l, y, w, shade(roof, -16))
		cv.hline(l + 1, y - 1, w - 2, roof)
		cv.hline(l + 2, y - 2, w - 4, shade(roof, 14))
		cv.set(l - 1, y - 1, gold)
		cv.set(l + w, y - 1, gold)
		cv.set(l - 1, y - 2, gold)
		cv.set(l + w, y - 2, gold)
		cv.rect(l + 3, y - 4, w - 6, 2, wall)
		y -= 5
	cv.vline(x + 13, y - 5, 7, gold)
	cv.set(x + 12, y, gold)
	cv.set(x + 14, y, gold)


def build_far(pal) -> Cv:
	W, H = 480, 36
	cv = Cv(W, H)
	R = random.Random(11)
	bot = H - 1
	t1 = [(2.5, 3, 0.3), (1.6, 7, 1.1), (1.0, 13, 2.0), (0.6, 29, 0.4)]
	tops1 = []
	for x in range(W):
		h = int(round(10 + per(x, W, t1)))
		tops1.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["haze1"])
	for _ in range(70):
		x = R.randrange(W)
		cv.ellipse(x, tops1[x] + 1, R.randint(2, 4), R.randint(1, 3), pal["haze1"])
	for _ in range(16):
		x = R.randrange(W)
		palm(cv, x, tops1[x] + 3, R.randint(8, 14), pal["haze1"], pal["haze1"], pal["haze1_hi"],
			R.uniform(-1.5, 1.5), 4)
	# tre: bụi tre nhọn
	for _ in range(6):
		x = R.randrange(W)
		for k in range(-3, 4):
			hgt = 9 - abs(k) * 2 + R.randint(0, 2)
			cv.line(x + k * 0.6, tops1[x] + 2, x + k * 1.6, tops1[x] + 2 - hgt, pal["haze1"])
	# lớp trước, đậm hơn
	t2 = [(1.5, 5, 0.7), (1.0, 11, 2.2), (0.7, 23, 1.3)]
	tops2 = []
	for x in range(W):
		h = int(round(5 + per(x, W, t2)))
		tops2.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["haze2"])
	for _ in range(80):
		x = R.randrange(W)
		rx = R.randint(2, 5)
		cv.ellipse(x, tops2[x] + 1, rx, R.randint(2, 3), pal["haze2"])
	# viền sáng phía trên lớp trước (nắng chiếu)
	for x in range(W):
		for y in range(H):
			if cv.get(x, y)[:3] == hx(pal["haze2"])[:3] and cv.get(x, y - 1)[:3] != hx(pal["haze2"])[:3]:
				cv.set(x, y, pal["haze2_hi"])
				break
	for _ in range(12):
		x = R.randrange(W)
		palm(cv, x, tops2[x] + 2, R.randint(11, 18), pal["haze2_dk"], pal["haze2"], pal["haze2_hi"],
			R.uniform(-2.5, 2.5), 5)
	# nhà sàn, chùa
	slots = list(range(10, W - 30, 48))
	R.shuffle(slots)
	for i, sx in enumerate(slots[:8]):
		x = sx + R.randint(0, 16)
		if i == 0:
			pagoda(cv, x, bot - 2, pal)
			continue
		stilt_house(cv, x, bot - 1, R.randint(12, 20), pal, R.choice(["roof_red", "roof_thatch", "roof_tin", "roof_thatch"]), R)
	# mép nước
	for x in range(W):
		cv.set(x, bot, pal["shore"] if (x // 3 + (x * 7) // 11) % 5 else pal["shore_dk"])
		if h2(x, 3, 9) > 0.8:
			cv.set(x, bot - 1, pal["shore_dk"])
	return cv


# ---------------------------------------------------------------------------- mặt sông

RIVER_DAY = dict(deep="#30708a", mid="#3b84a0", near="#4d9cb3", refl="#2b6479", rip_hi="#72bccd", rip_dk="#357b94",
	glint="#e2f8f8")
RIVER_SUNSET = dict(deep="#4f3d67", mid="#734f70", near="#a26876", refl="#3e2f57", rip_hi="#f1a271", rip_dk="#5a4266",
	glint="#ffe2aa")


def build_river(pal) -> Cv:
	W, H = 256, 24
	cv = Cv(W, H)
	R = random.Random(23)
	deep, mid, near = hx(pal["deep"]), hx(pal["mid"]), hx(pal["near"])
	for y in range(H):
		t = y / (H - 1)
		if t < 0.4:
			c0, c1, tt = deep, mid, t / 0.4
		else:
			c0, c1, tt = mid, near, (t - 0.4) / 0.6
		tt = round(tt * 4) / 4.0
		for x in range(W):
			cv.set(x, y, c1 if dith(x, y, tt) else c0)
	# bóng bờ bên kia in xuống nước, mép dưới nham nhở
	for x in range(W):
		ln = 2 + int(round(1.3 + per(x, W, [(1.0, 9, 0.2), (0.8, 23, 1.7)]) + (h2(x, 0, 4) - 0.5) * 1.5))
		for y in range(max(0, ln)):
			if y == ln - 1 and h2(x, y, 5) > 0.6:
				continue
			cv.set(x, y, pal["refl"])
	# gợn sóng: vệt sáng + vệt tối bên dưới, dài dần về phía gần
	for _ in range(105):
		y = int(2 + (H - 3) * R.random() ** 0.75)
		ln = 2 + y // 5 + R.randint(0, 2)
		x = R.randrange(W)
		cv.hline(x, y, ln, pal["rip_hi"])
		if y + 1 < H:
			cv.hline(x + 1, y + 1, max(1, ln - 1), pal["rip_dk"])
	for _ in range(28):
		y = R.randint(5, H - 2)
		x = R.randrange(W)
		cv.hline(x, y, R.randint(1, 2), pal["glint"])
	return cv


# ---------------------------------------------------------------------------- ruộng + bờ sông gần

FIELD_W, FIELD_H = 768, 44
FIELD_TOP = 92          # y thế giới của hàng 0
PADDY_ROW = 9           # hàng bắt đầu ruộng
SLANT = 8

GREEN = dict(base="#5b9a33", alt="#548f30", lt="#83c048", dk="#437b2a", hl="#a9d861")
GREEN2 = dict(base="#6aa83a", alt="#629d36", lt="#93cd52", dk="#4d8a2e", hl="#bfe470")
GOLD = dict(base="#d1a02e", alt="#c4932a", lt="#efc950", dk="#a87a1f", hl="#fbe486")
STUBBLE = dict(base="#bea064", alt="#ae8f55", lt="#dbc287", dk="#8b6f40", hl="#e9d8a6")
FLOOD = dict(far="#93c4cf", near="#76adbf", lt="#c3e5eb", seed="#4f9332", seed_hi="#7fbd47", sky="#a9d5de")
LOTUS = dict(water="#5d9b95", water_dk="#4e8984", leaf="#4f9a45", leaf_hi="#7bc055", leaf_dk="#357a36",
	pink="#ef8fb2", pink_dk="#cd5b89", white="#ffe7ef")
DIKE = dict(hi="#dcb676", base="#b98d58", dk="#8b6440", grass="#64a23a")


def dike_x(xb: int, r: int) -> int:
	p = (r - PADDY_ROW) / (FIELD_H - 1 - PADDY_ROW)
	return xb + int(round(SLANT * (1 - p)))


def dike_w(r: int) -> int:
	p = (r - PADDY_ROW) / (FIELD_H - 1 - PADDY_ROW)
	return 2 + int(round(p * 2.5))


def crop_px(pal, xg: int, r: int, p: float, seed: int, droop: bool):
	sp_y = 2 if p < 0.33 else (3 if p < 0.7 else 4)
	sp_x = 2 if p < 0.28 else (3 if p < 0.66 else 4)
	rr = r - PADDY_ROW
	ph = rr % sp_y
	shift = ((rr // sp_y) % 2) * (sp_x // 2)
	k = (xg + shift) % sp_x
	n = vnoise(xg, r * 2.0, 16, FIELD_W, seed)
	base = hx(pal["alt"]) if n > 0.62 else hx(pal["base"])
	if ph == 0:
		if k == 0:
			return hx(pal["hl"]) if (droop and h2(xg, r, seed) > 0.55) or (p > 0.55 and h2(xg, r, seed) > 0.8) else hx(pal["lt"])
		if droop and k == 1:
			return hx(pal["lt"])
		return base
	if ph == 1 and k == 0:
		return hx(pal["dk"])
	if ph == 1 and droop and k == sp_x - 1:
		return hx(pal["dk"])
	return base


def flood_px(xg: int, r: int, p: float):
	far, near = hx(FLOOD["far"]), hx(FLOOD["near"])
	c = near if dith(xg, r, max(0.0, min(1.0, (p - 0.35) * 3.0))) else far
	if vnoise(xg, r * 3.0, 24, FIELD_W, 77) > 0.74:
		c = hx(FLOOD["sky"])
	sp_y = 2 if p < 0.4 else 3
	sp_x = 3 if p < 0.4 else 4
	rr = r - PADDY_ROW
	if rr % sp_y == 0 and (xg + (rr // sp_y) % 2) % sp_x == 0:
		return hx(FLOOD["seed"])
	if p > 0.5 and rr % sp_y == sp_y - 1 and (xg + ((rr + 1) // sp_y) % 2) % sp_x == 0:
		return hx(FLOOD["seed_hi"])
	if h2(xg, r, 31) > 0.985:
		return hx(FLOOD["lt"])
	return c


def lotus_px(xg: int, r: int, p: float):
	return hx(LOTUS["water_dk"]) if dith(xg, r, 0.25 + 0.5 * p) else hx(LOTUS["water"])


def haystack(cv: Cv, cx: int, foot: int, w: int, h: int) -> None:
	hi, base, sh, ol = hx("#f3d466"), hx("#dcae3f"), hx("#b5852c"), hx("#7f5b22")
	for y in range(foot - h, foot + 1):
		t = (y - (foot - h)) / h
		half = w / 2.0 * math.sqrt(max(0.0, 1 - (1 - t) ** 2)) if t < 1 else w / 2.0
		half = max(1.0, half)
		for x in range(int(cx - half), int(cx + half) + 1):
			rel = (x - cx) / max(half, 1)
			if abs(rel) > 0.86 or y == foot:
				c = ol
			elif rel < -0.25 and t < 0.55:
				c = hi
			elif rel > 0.35 or t > 0.82:
				c = sh
			else:
				c = base
			if c in (base, hi) and h2(x, y, 3) > 0.8:
				c = sh
			cv.set(x, y, c)
	cv.vline(cx, foot - h - 3, 3, "#8a6a3a")
	cv.ellipse(cx + 2, foot + 1, w / 2.0, 1.2, (40, 60, 30, 90))


def shrine(cv: Cv, x: int, foot: int) -> None:
	cv.rect(x + 2, foot - 2, 3, 3, "#9a9488")
	cv.rect(x, foot - 7, 7, 5, "#ece4cf")
	cv.vline(x + 6, foot - 7, 5, "#b8ae98")
	cv.rect(x + 2, foot - 6, 3, 3, "#6c2a24")
	cv.set(x + 3, foot - 5, "#ffcf5a")
	cv.hline(x - 1, foot - 8, 9, "#8e2e29")
	cv.hline(x, foot - 9, 7, "#c4463a")
	cv.hline(x + 1, foot - 10, 5, "#de6a4e")
	cv.set(x - 1, foot - 9, "#c4463a")
	cv.set(x + 7, foot - 9, "#c4463a")


def field_hut(cv: Cv, x: int, foot: int) -> None:
	post = hx("#7a5634")
	for px in (x + 1, x + 12):
		cv.vline(px, foot - 7, 8, post)
	cv.hline(x, foot - 7, 14, "#9a7448")
	cv.hline(x, foot - 6, 14, "#6d4c2e")
	cv.vline(x + 6, foot - 5, 6, post)
	cv.line(x + 2, foot, x + 6, foot - 5, post)
	roof_hi, roof, roof_dk = hx("#e2cd8e"), hx("#c7ab68"), hx("#94793f")
	for i in range(7):
		y = foot - 8 - i
		l = x - 2 + i
		r = x + 15 - i
		cv.hline(l, y, r - l + 1, roof_dk if i == 0 else (roof_hi if (i % 2 == 0) else roof))
	cv.rect(x + 3, foot - 11, 8, 3, roof)
	for i in range(0, 14, 2):
		cv.set(x - 1 + i, foot - 8, roof_dk)


def bird_flag(cv: Cv, x: int, foot: int, R) -> None:
	cv.vline(x, foot - 11, 12, "#d9c38a")
	cv.vline(x + 1, foot - 11, 12, "#a88f55")
	for k, c in enumerate([R.choice(["#e0483c", "#3b7fd0", "#f2f2ea"]), R.choice(["#f2c844", "#e0483c", "#f2f2ea"])]):
		y = foot - 11 + k * 3
		cv.hline(x + 2, y, 3, c)
		cv.hline(x + 3, y + 1, 2 + k, c)


def reeds(cv: Cv, x: int, base: int, R) -> None:
	for k in range(R.randint(5, 9)):
		bx = x + k * 2 - 6 + R.randint(-1, 1)
		hgt = R.randint(4, 8)
		lean = R.choice([-1, 0, 0, 1])
		cv.line(bx, base, bx + lean, base - hgt, R.choice(["#7f9a46", "#6b883a", "#93ad52"]))
		if R.random() < 0.6:
			cv.set(bx + lean, base - hgt - 1, "#efe4c6")
			cv.set(bx + lean + 1, base - hgt - 1, "#d8c8a0")
			cv.set(bx + lean, base - hgt - 2, "#f7f0dc")


def hyacinth(cv: Cv, x: int, y: int, w: int, R) -> None:
	for k in range(w):
		for j in range(-1, 2):
			if h2(x + k, y + j, 8) > 0.25:
				cv.set(x + k, y + j, "#4c9a3c" if j else "#2f6e2e")
		if h2(x + k, y, 9) > 0.55:
			cv.set(x + k, y - 1, "#74bd4c")
	for _ in range(max(1, w // 5)):
		fx = x + R.randint(1, max(1, w - 2))
		cv.set(fx, y - 2, "#b39ae2")
		cv.set(fx + 1, y - 2, "#8e72c8")
		cv.set(fx, y - 3, "#d2c2f2")


def fish_fence(cv: Cv, x: int, top: int, bot: int, n: int) -> None:
	for k in range(n):
		px = x + k * 3
		cv.vline(px, top + (k % 2), bot - top - (k % 2), "#6b4a2c")
		cv.set(px, top + (k % 2), "#a3784a")
	for k in range(n * 3 - 2):
		for y in range(top + 2, bot - 1):
			if (k + y) % 2 == 0:
				cv.set(x + k, y, (214, 204, 176, 110))


def build_fields() -> Cv:
	W, H = FIELD_W, FIELD_H
	cv = Cv(W, H)
	R = random.Random(5)
	# chia ô ruộng (bề rộng ở mép dưới)
	widths = []
	while sum(widths) < W - 140:
		widths.append(R.randint(70, 124))
	widths.append(W - sum(widths))
	kinds = []
	pool = ["G", "G", "G2", "Y", "Y", "W", "S", "G", "L", "Y", "W", "G2"]
	for i in range(len(widths)):
		k = pool[i % len(pool)]
		kinds.append(k)
	R.shuffle(kinds)
	for i in range(1, len(kinds)):
		if kinds[i] == kinds[i - 1]:
			kinds[i] = "G" if kinds[i] != "G" else "Y"
	xs = [sum(widths[:i]) for i in range(len(widths) + 1)]
	plots = []
	for i, w in enumerate(widths):
		plots.append(dict(xb=xs[i], w=w, kind=kinds[i], seed=100 + i,
			hdike=R.randint(16, 24) if R.random() < 0.45 else -1))
	# tô ruộng
	for r in range(PADDY_ROW, H):
		p = (r - PADDY_ROW) / (H - 1 - PADDY_ROW)
		for pl in plots:
			l = dike_x(pl["xb"], r) + dike_w(r)
			rgt = dike_x(pl["xb"] + pl["w"], r)
			for x in range(l, rgt):
				k = pl["kind"]
				if k == "G":
					c = crop_px(GREEN, x, r, p, pl["seed"], False)
				elif k == "G2":
					c = crop_px(GREEN2, x, r, p, pl["seed"], False)
				elif k == "Y":
					c = crop_px(GOLD, x, r, p, pl["seed"], True)
				elif k == "S":
					c = crop_px(STUBBLE, x, r, p, pl["seed"], False)
				elif k == "W":
					c = flood_px(x, r, p)
				else:
					c = lotus_px(x, r, p)
				if pl["hdike"] > 0 and k not in ("W", "L"):
					if r == pl["hdike"]:
						c = hx(DIKE["hi"])
					elif r == pl["hdike"] + 1:
						c = hx(DIKE["dk"])
				cv.set(x, r, c)
			# bờ ruộng xéo
			dx = dike_x(pl["xb"], r)
			dw = dike_w(r)
			for j in range(dw):
				c = DIKE["hi"] if j == 0 else (DIKE["dk"] if j == dw - 1 else DIKE["base"])
				if j == dw - 1 and h2(dx, r, 2) > 0.7:
					c = DIKE["grass"]
				cv.set(dx + j, r, c)
			if h2(dx, r, 6) > 0.6:
				cv.set(dx - 1, r, DIKE["grass"])
	# sen, đống rơm, chòi, miếu, cờ đuổi chim
	for pl in plots:
		k = pl["kind"]
		mid_r = 26
		lx = dike_x(pl["xb"], mid_r) + 4
		rx = dike_x(pl["xb"] + pl["w"], mid_r) - 4
		if k == "L":
			for _ in range(int(pl["w"] / 4)):
				r = R.randint(PADDY_ROW + 2, H - 4)
				p = (r - PADDY_ROW) / (H - 1 - PADDY_ROW)
				l = dike_x(pl["xb"], r) + dike_w(r) + 2
				rr = dike_x(pl["xb"] + pl["w"], r) - 3
				x = R.randint(l, max(l, rr))
				rad = 1.5 + p * 2.5
				cv.ellipse(x, r, rad, max(1.0, rad * 0.45), LOTUS["leaf"])
				cv.hline(x - int(rad * 0.5), r - 1 if rad > 2.5 else r, max(1, int(rad)), LOTUS["leaf_hi"])
				cv.set(x + int(rad * 0.6), r + 1 if rad > 2 else r, LOTUS["leaf_dk"])
				if R.random() < 0.3:
					cv.vline(x, r - 3 - int(p * 2), 3 + int(p * 2), LOTUS["leaf_dk"])
					fy = r - 4 - int(p * 2)
					cv.set(x, fy, LOTUS["pink"])
					cv.set(x - 1, fy, LOTUS["pink_dk"])
					cv.set(x + 1, fy, LOTUS["pink_dk"])
					cv.set(x, fy - 1, LOTUS["white"])
		elif k == "S":
			n = 2 if pl["w"] > 90 else 1
			for j in range(n):
				cx = lx + (j + 1) * (rx - lx) // (n + 1) + R.randint(-6, 6)
				foot = R.randint(22, 32)
				haystack(cv, cx, foot, 10 + (foot - 20) // 2, 6 + (foot - 20) // 3)
		elif k in ("G", "G2") and R.random() < 0.5:
			field_hut(cv, R.randint(lx, max(lx, rx - 16)), R.randint(24, 30))
		if R.random() < 0.55:
			bird_flag(cv, R.randint(lx + 6, max(lx + 6, rx - 6)), R.randint(20, 32), R)
	# miếu nhỏ trên bờ ruộng
	for pl in plots[1::3]:
		r = 21
		shrine(cv, dike_x(pl["xb"], r) - 2, r)
	# bờ sông gần: bóng nước, bùn ướt, bùn, mép cỏ
	for x in range(W):
		wav = int(round(per(x, W, [(0.8, 12, 0.3), (0.6, 29, 1.9)])))
		top = 6 + wav
		cv.set(x, top - 1, (24, 56, 66, 70))
		cv.set(x, top, "#5c4a3b")
		cv.set(x, top + 1, "#7a5f45" if h2(x, 1, 3) > 0.25 else "#8d7052")
		for y in range(top + 2, PADDY_ROW + 1):
			cv.set(x, y, "#4c8a2e" if h2(x, y, 4) > 0.3 else "#5f9d36")
		cv.set(x, PADDY_ROW + 1, "#3e7428" if h2(x, 5, 6) > 0.5 else cv.get(x, PADDY_ROW + 1))
		if h2(x, 7, 1) > 0.55:
			cv.set(x, top + 1, "#6aa83c")
			if h2(x, 8, 1) > 0.5:
				cv.set(x, top, "#5c9a33")
	# sậy, lục bình, đăng cá, bến nhỏ
	for _ in range(16):
		x = R.randrange(W)
		reeds(cv, x, 7 + int(round(per(x, W, [(0.8, 12, 0.3), (0.6, 29, 1.9)]))), R)
	for _ in range(14):
		hyacinth(cv, R.randrange(W), R.randint(2, 4), R.randint(4, 11), R)
	for _ in range(3):
		fish_fence(cv, R.randrange(W), 0, 6, R.randint(5, 9))
	for _ in range(2):
		x = R.randrange(W)
		cv.rect(x, 4, 12, 1, "#a9825a")
		cv.rect(x, 5, 12, 1, "#6f4f31")
		for px in (x + 1, x + 10):
			cv.vline(px, 6, 3, "#5c4029")
	return cv


# ---------------------------------------------------------------------------- dải cỏ

GRASS = dict(base="#4f9632", hl="#78bc43", tip="#9dd35a", dk="#3b7a2a", deep="#2f6526")


def grass_strip(W: int, H: int, top_rows: int, seed: int, dirt_from: int = -1) -> Cv:
	cv = Cv(W, H)
	R = random.Random(seed)
	for x in range(W):
		top = top_rows + int(round(per(x, W, [(0.9, 7, seed * 0.1), (0.6, 17, 1.3)])))
		for y in range(max(0, top), H):
			c = GRASS["base"]
			n = vnoise(x, y * 2, 8, W, seed)
			if n > 0.66:
				c = GRASS["hl"]
			elif n < 0.3:
				c = GRASS["dk"]
			if y == top:
				c = GRASS["hl"]
			cv.set(x, y, c)
		# ngọn cỏ nhô lên
		if h2(x, 0, seed) > 0.55:
			ln = 1 + int(h2(x, 1, seed) * 3)
			cv.vline(x, top - ln, ln, GRASS["hl"] if h2(x, 2, seed) > 0.4 else GRASS["base"])
			cv.set(x, top - ln, GRASS["tip"])
	# khóm cỏ chữ V
	for _ in range(W // 5):
		x = R.randrange(W)
		y = R.randint(top_rows + 2, H - 1)
		cv.set(x, y, GRASS["dk"])
		cv.set(x - 1, y - 1, GRASS["hl"])
		cv.set(x + 1, y - 1, GRASS["hl"])
		cv.set(x, y - 2, GRASS["tip"])
	for _ in range(W // 18):
		x = R.randrange(W)
		y = R.randint(top_rows + 1, H - 2)
		c = R.choice(["#f6e05a", "#f39ac0", "#ffffff", "#f6e05a", "#c9a0ef"])
		cv.set(x, y, c)
		cv.set(x, y + 1, GRASS["deep"])
	return cv


def build_mid_ground() -> Cv:
	return grass_strip(320, 10, 3, 3)


def build_verge_back() -> Cv:
	W, H = 256, 11
	cv = grass_strip(W, H, 3, 7)
	R = random.Random(71)
	for x in range(W):
		top = 7 + int(round(per(x, W, [(0.8, 9, 0.5), (0.5, 21, 2.0)])))
		for y in range(top, H):
			c = "#a98a5f" if h2(x, y, 3) > 0.25 else "#977a52"
			if y == top:
				c = "#80673f"
			cv.set(x, y, c)
		if h2(x, 9, 4) > 0.86:
			cv.set(x, H - 2, "#c8b08a")
			cv.set(x, H - 1, "#7d6446")
	for _ in range(24):
		x = R.randrange(W)
		cv.set(x, R.randint(8, 10), R.choice(["#c8b08a", "#d9c7a4", "#8a7357"]))
	return cv


def build_verge_front() -> Cv:
	W, H = 256, 42
	cv = Cv(W, H)
	R = random.Random(91)
	for x in range(W):
		edge = 3 + int(round(per(x, W, [(1.0, 8, 0.2), (0.8, 19, 1.4)])))
		for y in range(H):
			if y < edge:
				c = "#a88f68" if h2(x, y, 1) > 0.3 else "#93795a"
				if y == 0:
					c = "#6f6152"
				if h2(x, y, 2) > 0.9:
					c = "#cdbb98"
			else:
				d = (y - edge) / (H - edge)
				n = vnoise(x, y * 1.5, 8, W, 13)
				if d < 0.15:
					c = GRASS["hl"] if y == edge else GRASS["base"]
				elif d < 0.55:
					c = GRASS["base"] if n > 0.4 else GRASS["dk"]
				else:
					c = GRASS["dk"] if n > 0.45 else GRASS["deep"]
				if n > 0.75 and d < 0.6:
					c = GRASS["hl"]
			cv.set(x, y, c)
		if h2(x, 0, 21) > 0.5:
			ln = 1 + int(h2(x, 1, 21) * 3)
			cv.vline(x, edge - ln, ln, GRASS["hl"])
			cv.set(x, edge - ln, GRASS["tip"])
	# cỏ ba lá, khóm cỏ, hoa
	for _ in range(60):
		x = R.randrange(W)
		y = R.randint(6, H - 2)
		cv.set(x, y, GRASS["deep"])
		cv.set(x - 1, y - 1, GRASS["hl"])
		cv.set(x + 1, y - 1, GRASS["hl"])
		cv.set(x, y - 2, GRASS["tip"])
	for _ in range(10):
		x = R.randrange(W)
		y = R.randint(8, H - 6)
		cv.ellipse(x, y, 2.5, 1.5, "#5fae3e")
		cv.set(x - 1, y - 1, "#86cf56")
	for _ in range(22):
		x = R.randrange(W)
		y = R.randint(6, H - 4)
		c = R.choice(["#f6e05a", "#ffffff", "#f39ac0", "#f6e05a"])
		cv.set(x, y, c)
		cv.set(x + 1, y, shade(hx(c), -50))
		cv.set(x, y + 1, GRASS["deep"])
	for _ in range(14):
		x = R.randrange(W)
		cv.set(x, R.randint(0, 2), R.choice(["#c8bfae", "#7a6c5c", "#e0d6c2"]))
	return cv


# ---------------------------------------------------------------------------- mặt đường bê tông

ROAD_W, ROAD_H = 512, 64
ROAD_RAMP = ["#8e887e", "#9b958b", "#a8a297", "#b4aea3", "#c0baaf"]
LANE_ROWS = (25, 44)        # 167, 186
EDGE_ROWS = (4, 59)         # 146, 201
TRACK_ROWS = (16, 35, 54)   # tâm làn 158, 177, 196


def road_shift(r: int) -> int:
	return int(round(6 * (1 - r / (ROAD_H - 1))))


def build_road() -> Cv:
	W, H = ROAD_W, ROAD_H
	cv = Cv(W, H)
	R = random.Random(41)
	ramp = [hx(c) for c in ROAD_RAMP]
	slab_tone = [0.0, 0.35, -0.3, 0.2]
	for r in range(H):
		sh = road_shift(r)
		for x in range(W):
			slab = ((x - sh) // 128) % 4
			v = 2.0 + slab_tone[slab]
			v += (vnoise(x, r * 1.6, 16, W, 5) - 0.5) * 1.4
			v += (vnoise(x, r * 2.0, 4, W, 6) - 0.5) * 0.6
			for tr in TRACK_ROWS:
				d = abs(r - tr)
				if d <= 3:
					v -= 0.55 if d <= 1 else 0.25
			lo = int(math.floor(v))
			t = v - lo
			idx = lo + (1 if dith(x, r, t) else 0)
			cv.set(x, r, ramp[max(0, min(4, idx))])
	# hạt đá trong bê tông
	for _ in range(W * H // 28):
		x, y = R.randrange(W), R.randint(2, H - 3)
		cv.set(x, y, "#7f796f" if R.random() < 0.6 else "#cdc7ba")
	# mảng vá nhựa đường
	for _ in range(4):
		px, py = R.randrange(W), R.randint(8, H - 16)
		pw, ph = R.randint(16, 34), R.randint(6, 11)
		for y in range(py, py + ph):
			jl = int(h2(px, y, 1) * 3)
			jr = int(h2(px, y, 2) * 3)
			for x in range(px + jl, px + pw - jr):
				edge = y in (py, py + ph - 1) or x in (px + jl, px + pw - jr - 1)
				c = "#55534f" if edge else ("#6b6a68" if h2(x, y, 3) > 0.3 else "#5f5e5d")
				if not edge and h2(x, y, 4) > 0.93:
					c = "#86847f"
				cv.set(x, y, c)
			cv.set(px + pw - jr, y, "#c4beb1")
		cv.hline(px + 1, py + ph, pw - 2, "#c4beb1")
	# vết dầu nhớt ở tâm làn
	for _ in range(16):
		tr = R.choice(TRACK_ROWS)
		cv.ellipse(R.randrange(W), tr + R.randint(-1, 1), R.uniform(3, 7), R.uniform(1.0, 1.8), (70, 66, 62, 60))
	# khe co giãn giữa các tấm bê tông (xéo theo phối cảnh)
	for j in range(W // 128):
		for r in range(1, H - 1):
			x = j * 128 + road_shift(r)
			cv.set(x, r, "#6e685e")
			cv.set(x + 1, r, "#cbc5b8")
			if h2(x, r, 7) > 0.92:
				cv.set(x - 1, r, "#7f796f")
	# vết nứt có viền sáng
	for _ in range(14):
		x, y = R.randrange(W), R.randint(5, H - 6)
		ln = R.randint(6, 18)
		for s in range(ln):
			cv.set(x, y, "#6a645b")
			cv.set(x, y + 1, "#c7c1b4")
			x += 1
			if R.random() < 0.35:
				y += R.choice([-1, 1])
				y = max(3, min(H - 4, y))
			if R.random() < 0.08:
				bx, by = x, y
				for _ in range(R.randint(2, 5)):
					by += 1
					bx += R.choice([0, 1])
					cv.set(bx, by, "#6a645b")
	# mép đường: viền trên, viền dưới, mẻ cạnh, bụi cát, cỏ mọc khe
	for x in range(W):
		cv.set(x, 0, "#756e63")
		cv.set(x, 1, "#cdc7ba" if h2(x, 0, 9) > 0.15 else "#a8a297")
		cv.set(x, H - 2, "#8f897e")
		cv.set(x, H - 1, "#6c665c")
		for band in ((2, 4), (H - 5, H - 3)):
			for y in range(*band):
				if h2(x, y, 10) > 0.9:
					cv.set(x, y, "#b9a585")
	for _ in range(10):
		x = R.randrange(W)
		top = R.random() < 0.5
		w = R.randint(2, 5)
		for k in range(w):
			d = 1 + (1 if 0 < k < w - 1 else 0)
			for y in range(d):
				cv.set(x + k, y if top else H - 1 - y, "#93795a")
	for _ in range(9):
		x = R.randrange(W)
		y = R.choice([2, 3, H - 4, H - 3])
		cv.set(x, y, GRASS["hl"])
		cv.set(x + 1, y - 1, GRASS["tip"])
		cv.set(x - 1, y, GRASS["base"])
	# lá khô rơi
	for _ in range(12):
		x, y = R.randrange(W), R.randint(2, H - 3)
		c = R.choice(["#c98b3a", "#a9b04a", "#b5703a"])
		cv.set(x, y, c)
		cv.set(x + 1, y, shade(hx(c), -30))
	# vạch sơn mòn: vạch lề liền + vạch chia làn (mỗi 32 px dài 13)
	paint, worn = hx("#efede2"), hx("#d6d3c6")
	for y in EDGE_ROWS:
		for x in range(W):
			n = h2(x, y, 12)
			if n > 0.93:
				continue
			cv.set(x, y, worn if n > 0.82 else paint)
	for y in LANE_ROWS:
		for k in range(W // 32):
			for x in range(k * 32, k * 32 + 13):
				n = h2(x, y, 13)
				if n > 0.94:
					continue
				cv.set(x, y, worn if n > 0.8 else paint)
	return cv


# ---------------------------------------------------------------------------- cột điện

POLE_CELL = (30, 84)


def build_poles() -> Cv:
	CW, CH = POLE_CELL
	cv = Cv(CW * 3, CH, wrap=False)
	for v in range(3):
		pole(cv, v * CW + 15, CH - 1, v)
	return cv


def insulator(cv: Cv, x: int, y: int) -> None:
	cv.grid(x - 1, y, ["aba", "ccc", "aba", ".d."], {"a": "#f3f4ef", "b": "#ffffff", "c": "#b9bfb8", "d": "#6c7076"})


def pole(cv: Cv, fx: int, fy: int, v: int) -> None:
	top = fy - 76
	ol, lit, mid, dk, hole = hx("#55524b"), hx("#d6d2c7"), hx("#b2ada3"), hx("#86827a"), hx("#4a4741")
	for y in range(top, fy + 1):
		t = (y - top) / (fy - top)
		w = 4 if t < 0.45 else 5
		x0 = fx - w // 2
		cv.set(x0 - 1, y, ol)
		cv.set(x0 + w, y, ol)
		for k in range(w):
			cv.set(x0 + k, y, lit if k == 0 else (dk if k == w - 1 else mid))
		rel = y - top
		if 10 < rel < (fy - top) - 8 and rel % 7 in (2, 3, 4):
			for k in range(1, w - 1):
				cv.set(x0 + k, y, hole)
			if rel % 7 == 4:
				cv.hline(x0 + 1, y + 1, w - 2, lit)
	cv.hline(fx - 2, top - 1, 4, ol)
	# xà ngang + thanh chống
	ay = top + 5
	for x in range(fx - 12, fx + 13):
		cv.set(x, ay - 1, "#9ca1a7")
		cv.set(x, ay, "#70757b")
		cv.set(x, ay + 1, "#4c5056")
	cv.line(fx - 3, top + 11, fx - 9, ay + 2, "#5d6268")
	cv.line(fx + 2, top + 11, fx + 8, ay + 2, "#5d6268")
	insulator(cv, fx - 10, ay - 5)
	insulator(cv, fx + 10, ay - 5)
	insulator(cv, fx, top - 5)
	# cuộn cáp viễn thông đen quấn quanh cột
	cy = top + 30
	for k in range(3):
		for a in range(0, 360, 12):
			ex = fx - 6 + 4.2 * math.cos(math.radians(a))
			ey = cy + k * 2 + 2.6 * math.sin(math.radians(a))
			cv.set(ex, ey, "#2a2a30" if a < 180 else "#45454e")
	cv.hline(fx - 3, cy - 6, 6, "#2a2a30")
	cv.hline(fx - 3, cy - 5, 6, "#3e3e46")
	# biển số cột
	cv.rect(fx - 1, fy - 32, 3, 4, "#2f63a8")
	cv.set(fx, fy - 31, "#f3f4ef")
	cv.set(fx, fy - 30, "#f3f4ef")
	# ụ đất chân cột
	cv.hline(fx - 5, fy, 11, "#7a6448")
	cv.hline(fx - 4, fy - 1, 9, "#94795a")
	cv.set(fx - 5, fy - 1, GRASS["base"])
	cv.set(fx + 4, fy - 2, GRASS["hl"])
	if v == 1:
		# bình biến áp + cầu chì
		bx, by = fx + 3, top + 13
		cv.rect(bx, by, 9, 13, "#8d969c")
		cv.vline(bx, by, 13, "#b9c2c7")
		cv.vline(bx + 8, by, 13, "#636b71")
		for y in range(by + 2, by + 12, 2):
			cv.hline(bx + 1, y, 7, "#7a8389")
		cv.hline(bx - 1, by - 1, 11, "#5a6268")
		cv.hline(bx - 1, by + 13, 11, "#5a6268")
		for px in (bx + 2, bx + 6):
			cv.vline(px, by - 4, 3, "#f3f4ef")
			cv.set(px, by - 4, "#b9bfb8")
		cv.hline(fx - 9, top + 9, 4, "#5d6268")
		for px in (fx - 9, fx - 6):
			cv.vline(px, top + 10, 3, "#3a3d42")
		cv.line(fx - 9, top + 12, bx + 2, by - 4, "#2a2a30")
	elif v == 2:
		# loa phường hai phía + đèn đường cong
		ly = top + 15
		for side in (-1, 1):
			for s in range(8):
				hh = 1 + s // 2
				x = fx + side * (3 + s)
				for j in range(-hh, hh + 1):
					c = "#a5aeb3" if j < 0 else ("#6f777c" if j > 0 else "#8a9398")
					cv.set(x, ly + j, c)
			x = fx + side * 11
			cv.vline(x, ly - 4, 9, "#e1e6e8")
			cv.vline(x - side, ly - 3, 7, "#4b5156")
		cv.line(fx + 2, top + 12, fx + 8, top + 9, "#6c7076")
		cv.line(fx + 8, top + 9, fx + 12, top + 10, "#6c7076")
		cv.rect(fx + 11, top + 10, 5, 2, "#55595f")
		cv.hline(fx + 12, top + 12, 3, "#fff1b8")
		cv.set(fx + 11, top + 10, "#7b8086")


# Điểm móc dây so với chân cột (để race_backdrop nối dây): trái, phải, đỉnh, cáp viễn thông.
POLE_WIRES = [(-10, -76), (10, -76), (0, -80), (-2, -52)]


# ---------------------------------------------------------------------------- chướng ngại sát mặt đường


def pothole(cv: Cv, ox: int, oy: int, w: int, h: int, seed: int) -> None:
	R = random.Random(seed)
	cx, cy = ox + w / 2.0, oy + h / 2.0 + 0.5
	rx, ry = w / 2.0 - 3.5, h / 2.0 - 2.2
	ph1, ph2 = R.uniform(0, 6), R.uniform(0, 6)

	def dist(x, y):
		a = math.atan2((y + 0.5 - cy) / ry, (x + 0.5 - cx) / rx)
		rn = 1 + 0.16 * math.sin(3 * a + ph1) + 0.09 * math.sin(5 * a + ph2)
		dx = (x + 0.5 - cx) / (rx * rn)
		dy = (y + 0.5 - cy) / (ry * rn)
		return dx * dx + dy * dy

	# đá vụn quanh miệng
	for y in range(oy, oy + h):
		for x in range(ox, ox + w):
			d = dist(x, y)
			if 1.25 < d < 2.4 and h2(x, y, seed) > 0.8:
				cv.set(x, y, R.choice(["#8a847a", "#cfc9bc", "#757067"]))
	for y in range(oy, oy + h):
		for x in range(ox, ox + w):
			d = dist(x, y)
			if d <= 1.0:
				below = dist(x, y + 1)
				if y + 0.5 < cy - ry * 0.15:
					c = "#433e39" if dist(x, y - 1) > 1.0 else "#58524b"
				else:
					c = "#4d5961" if h2(x, y, 4) > 0.25 else "#5d6c75"
					if below > 1.0:
						c = "#3a3632"
				cv.set(x, y, c)
			elif d <= 1.38:
				if y + 0.5 > cy:
					cv.set(x, y, "#d4cec1")
				else:
					cv.set(x, y, "#7b756b")
	# ánh trời trong vũng nước đọng đáy ổ gà
	cv.hline(int(cx) - 3, int(cy) + 1, 3, "#8aa6b3")
	cv.set(int(cx) + 2, int(cy) + 1, "#b7d0da")
	# vết nứt toả ra
	for _ in range(3):
		a = R.uniform(0, 2 * math.pi)
		x, y = cx + math.cos(a) * (rx + 1.5), cy + math.sin(a) * (ry + 1.2)
		for s in range(R.randint(2, 4)):
			x += math.cos(a) * 1.3
			y += math.sin(a) * 0.6
			if ox <= x < ox + w and oy <= y < oy + h:
				cv.set(x, y, "#6a645b")


def puddle(cv: Cv, ox: int, oy: int, w: int, h: int) -> None:
	cx, cy = ox + w / 2.0, oy + h / 2.0
	rx, ry = w / 2.0 - 2, h / 2.0 - 1.5

	def dist(x, y):
		a = math.atan2((y + 0.5 - cy) / ry, (x + 0.5 - cx) / rx)
		rn = 1 + 0.12 * math.sin(2 * a + 0.7) + 0.08 * math.sin(5 * a + 2.1)
		dx = (x + 0.5 - cx) / (rx * rn)
		dy = (y + 0.5 - cy) / (ry * rn)
		return dx * dx + dy * dy

	for y in range(oy, oy + h):
		for x in range(ox, ox + w):
			d = dist(x, y)
			if d <= 1.0:
				t = (y - (cy - ry)) / (2 * ry)
				c = "#a8d2e5" if t < 0.3 else ("#83b6cf" if t < 0.7 else "#6c9fbb")
				if dist(x, y - 1) > 1.0:
					c = "#d9f0f7"
				elif dist(x, y + 1) > 1.0:
					c = "#56859f"
				cv.set(x, y, c)
			elif d <= 1.45:
				cv.set(x, y, (92, 88, 82, 120))
	# mây phản chiếu
	cv.hline(int(cx) - 6, int(cy), 5, "#e6f5fa")
	cv.hline(int(cx) - 5, int(cy) - 1, 3, "#f5fbfd")
	cv.hline(int(cx) + 4, int(cy) + 2, 4, "#c0e1ee")


def rice_mat(cv: Cv, ox: int, oy: int) -> None:
	R = random.Random(17)
	mx, my, mw, mh = ox + 6, oy + 7, 64, 14
	# bạt xanh
	for y in range(my, my + mh):
		for x in range(mx, mx + mw):
			c = "#3f78b8"
			if y == my:
				c = "#5b93cf"
			elif y == my + mh - 1:
				c = "#24508a"
			elif x == mx:
				c = "#5b93cf"
			elif x == mx + mw - 1:
				c = "#2d5a91"
			cv.set(x, y, c)
	for k in range(3):
		fx = mx + 14 + k * 19
		cv.line(fx, my + 1, fx - 4, my + mh - 2, "#3369a6")
	# lúa cào thành luống
	gx0, gx1 = mx + 3, mx + mw - 3
	gy0, gy1 = my + 2, my + mh - 2
	for y in range(gy0, gy1):
		jl = int(h2(1, y, 3) * 3)
		jr = int(h2(2, y, 3) * 3)
		for x in range(gx0 + jl, gx1 - jr):
			rr = (x + (y - gy0) // 3) % 5
			c = "#d7a937"
			if rr == 0:
				c = "#f3d15c"
			elif rr == 1:
				c = "#e6bd48"
			elif rr == 4:
				c = "#b4862a"
			if h2(x, y, 5) > 0.92:
				c = "#fbe68e"
			cv.set(x, y, c)
	# hạt lúa vương ra ngoài
	for _ in range(26):
		x = R.randint(mx - 3, mx + mw + 2)
		y = R.randint(my - 2, my + mh + 1)
		if not (gx0 <= x < gx1 and gy0 <= y < gy1):
			cv.set(x, y, R.choice(["#e6bd48", "#f3d15c", "#c89a30"]))
	# gạch đè góc bạt
	for bx, by in ((mx - 1, my - 1), (mx + mw - 3, my - 1), (mx - 1, my + mh - 2), (mx + mw - 3, my + mh - 2)):
		cv.grid(bx, by, ["hhh", "bbd", "ddd"], {"h": "#d77a5c", "b": "#b5523b", "d": "#7f3426"})
	# cây cào gỗ: cán + đầu cào gác lên luống
	cv.line(ox + 50, oy + 12, ox + 72, oy + 1, "#7a4e28")
	cv.line(ox + 51, oy + 12, ox + 73, oy + 1, "#b07a44")
	cv.hline(ox + 45, oy + 13, 11, "#6b4423")
	cv.hline(ox + 45, oy + 12, 11, "#9a6a3a")
	for tx in range(ox + 45, ox + 56, 2):
		cv.set(tx, oy + 14, "#5a381c")
	# nón lá úp ở góc
	cv.grid(ox + 3, oy + 1, [
		"....o....",
		"...oyo...",
		"..oyYyo..",
		".oyYYYso.",
		"oossssooo",
	], {"o": "#8a7442", "y": "#f3e6b4", "Y": "#e6d498", "s": "#c4ad74"})


HAZ_LAYOUT = {
	"pothole_a": (0, 0, 30, 12),
	"pothole_b": (32, 0, 24, 11),
	"puddle": (58, 0, 42, 14),
	"rice": (102, 0, 76, 22),
}


def build_hazards() -> Cv:
	cv = Cv(180, 22, wrap=False)
	pothole(cv, *HAZ_LAYOUT["pothole_a"], seed=3)
	pothole(cv, *HAZ_LAYOUT["pothole_b"], seed=8)
	puddle(cv, *HAZ_LAYOUT["puddle"])
	rice_mat(cv, HAZ_LAYOUT["rice"][0], HAZ_LAYOUT["rice"][1])
	return cv


# ---------------------------------------------------------------------------- bụi cỏ tiền cảnh

def build_front_tufts() -> Cv:
	CW, CH = 28, 24
	cv = Cv(CW * 4, CH, wrap=False)
	R = random.Random(55)
	dk, base, lt, tip = hx("#24521f"), hx("#2f6a26"), hx("#3f8a2f"), hx("#5fae3d")
	for v in range(4):
		ox = v * CW
		fx, fy = ox + CW // 2, CH - 1
		n = 13 if v != 3 else 9
		for k in range(n):
			bx = fx + int((k - n / 2) * 1.6) + R.randint(-1, 1)
			hgt = R.randint(9, 20) if v != 1 else R.randint(7, 14)
			bend = R.uniform(-5, 5)
			col = [dk, base, lt][k % 3]
			for s in range(hgt):
				t = s / hgt
				x = bx + bend * t * t
				cv.set(x, fy - s, col)
				if s < hgt * 0.5:
					cv.set(x + 1, fy - s, dk)
			cv.set(bx + bend, fy - hgt, tip)
		if v == 1:
			# dương xỉ: tàu lá xoè có lá chét
			for side in (-1, 1):
				for k in range(3):
					ln = 9 + k * 2
					for s in range(ln):
						x = fx + side * s
						y = fy - 4 - k * 3 - int(4 * math.sin(math.pi * s / ln))
						cv.set(x, y, lt)
						if s % 2 == 0:
							cv.set(x, y + 1, base)
							cv.set(x, y - 1, tip)
		if v == 2:
			for _ in range(5):
				x = fx + R.randint(-9, 9)
				y = fy - R.randint(8, 16)
				c = R.choice(["#f6e05a", "#ffffff", "#f39ac0"])
				cv.grid(x - 1, y - 1, [".c.", "cyc", ".c."], {"c": c, "y": "#e8a23a"})
		if v == 3:
			# cỏ lau bông trắng
			for k in range(4):
				x = fx - 6 + k * 4
				hgt = R.randint(16, 22)
				cv.line(x, fy, x + 2, fy - hgt, base)
				for j in range(6):
					cv.set(x + 2 + (j % 2), fy - hgt - j, "#efe7d2" if j % 2 else "#d9cfb6")
					cv.set(x + 3 + (j % 2), fy - hgt - j + 1, "#c8bc9e")
	return cv


# ---------------------------------------------------------------------------- trâu, người cấy, bù nhìn, cò

CRIT_CELL = (20, 16)
CRIT_PAL = {
	"o": "#2a2430", "B": "#4c4553", "l": "#6d6577", "h": "#e9e3d2", "n": "#8b8394",
	"y": "#f2e2a6", "Y": "#d8c27c", "s": "#e2b48a", "b": "#3f6fb0", "d": "#2c4f86", "p": "#2c2c38",
	"r": "#d0483a", "R": "#9c3229", "w": "#a3753f", "W": "#ffffff", "g": "#cfd6d8", "k": "#e9a73a",
	"m": "#7a5a3a",
}
CRITTERS = [
	# trâu ăn cỏ (đầu cúi) + trâu ngẩng đầu
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "..oooooooooo........",
	 ".oBBllllBBBBo.......",
	 "oBBBBBBBBBBBBo.h....",
	 "oBBBBBBBBBBBBBoohh..",
	 ".oBBBBBBBBBBBoBBBo..",
	 "..oBBoooooBBo.oBBno.",
	 "..oBo....oBo...oo...",
	 "..oBo....oBo........",
	 "..oo.....oo.........",
	 "...................."],
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "...............h..h.",
	 "...............hooh.",
	 "..oooooooooo..oBBBo.",
	 ".oBBllllBBBBooBBBBo.",
	 "oBBBBBBBBBBBBBBBBno.",
	 "oBBBBBBBBBBBBBoooo..",
	 ".oBBBBBBBBBBBo......",
	 "..oBBoooooBBo.......",
	 "..oBo....oBo........",
	 "..oBo....oBo........",
	 "..oo.....oo.........",
	 "...................."],
	# người cấy lúa khom lưng (2 khung)
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 ".....oyo............",
	 "....oyYyo...........",
	 "...ooooooo..........",
	 "......sbbbbd........",
	 ".......bbbbd........",
	 "......s.bbd.........",
	 ".......dp.pd........",
	 ".......p...p........",
	 "....................", ],
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 ".....oyo............",
	 "....oyYyo...........",
	 "...ooooooobbd.......",
	 ".......sbbbbd.......",
	 "......s..bbd........",
	 ".......dp.pd........",
	 ".......p...p........",
	 "...................."],
	# bù nhìn
	["....................",
	 "........oyo.........",
	 ".......oyYyo........",
	 "......ooooooo.......",
	 ".......osso.........",
	 "...mmmmrrrrmmmm.....",
	 "...k..rrRrr...k.....",
	 "......rrRrr.........",
	 "......RrRrR.........",
	 ".......mm...........",
	 "........m...........",
	 "........m...........",
	 "........m...........",
	 "........m...........",
	 "........m...........",
	 "...................."],
	# cò trắng đứng + cò cúi mổ
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "........WWk.........",
	 "........W...........",
	 "........W...........",
	 ".......WWW..........",
	 "......WWWWW.........",
	 ".....gWWWWg.........",
	 "........gW..........",
	 "........p.p.........",
	 "........p.p.........",
	 "...................."],
	["....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 "....................",
	 ".....WWWWW..........",
	 "....gWWWWWWW........",
	 "......gWW..W........",
	 "...........W........",
	 "......p.p..Wk.......",
	 "......p.p...k.......",
	 "...................."],
]


def build_critters() -> Cv:
	CW, CH = CRIT_CELL
	cv = Cv(CW * len(CRITTERS), CH, wrap=False)
	for i, rows in enumerate(CRITTERS):
		cv.grid(i * CW, 0, rows, CRIT_PAL)
	return cv


# ---------------------------------------------------------------------------- xuất


def main() -> None:
	root = sys.argv[1] if len(sys.argv) > 1 else "."
	out = os.path.join(root, "game", "art", "race", "bg")
	os.makedirs(out, exist_ok=True)
	build_sky(SKY_DAY).save(os.path.join(out, "sky_day.png"))
	build_sky(SKY_SUNSET).save(os.path.join(out, "sky_sunset.png"))
	clouds, rects = build_clouds()
	clouds.save(os.path.join(out, "clouds.png"))
	build_far(FAR_DAY).save(os.path.join(out, "far_day.png"))
	build_far(FAR_SUNSET).save(os.path.join(out, "far_sunset.png"))
	build_river(RIVER_DAY).save(os.path.join(out, "river_day.png"))
	build_river(RIVER_SUNSET).save(os.path.join(out, "river_sunset.png"))
	build_fields().save(os.path.join(out, "fields.png"))
	build_mid_ground().save(os.path.join(out, "mid_ground.png"))
	build_verge_back().save(os.path.join(out, "verge_back.png"))
	build_road().save(os.path.join(out, "road.png"))
	build_verge_front().save(os.path.join(out, "verge_front.png"))
	build_poles().save(os.path.join(out, "poles.png"))
	build_hazards().save(os.path.join(out, "hazards.png"))
	build_front_tufts().save(os.path.join(out, "front_tufts.png"))
	build_critters().save(os.path.join(out, "critters.png"))
	print("CLOUD_RECTS", rects)
	print("HAZARD_RECTS", HAZ_LAYOUT)
	print("POLE_WIRES", POLE_WIRES)
	print("wrote", out)


if __name__ == "__main__":
	main()
