"""Trang CHỞ GHE – bản HD kiểu Stardew Valley (ghi đè game/art/minigames/boat/*.png), nhìn từ trên xuống.

Giữ nguyên kích thước / neo mà boat_game.gd dùng:
  water.png        384×216 đục, lặp DỌC liền mạch (cuộn theo y, chu kỳ 216).
  bank_left.png    192×432 lặp dọc (chu kỳ 432); đất liền x<≈82 (RIVER.x), còn lại trong suốt.
  bank_right.png   192×432 lặp dọc; đặt ở x=192 → đất liền từ x≈110 (=302 thế giới) sang phải.
  player_boat.png  30×62 (đặt giữa), mũi lên trên; bao hàng đặt ở (±6, −14/−4/6) quanh tâm, người chèo (0,22).
  sack.png         11×9 (đặt giữa).
  obs_ghe.png      30×50 ghe ngược chiều, mũi xuống dưới (không lật).
  obs_lucbinh.png  54×26 bè lục bình (có thể lật ngang).
  obs_dua.png      52×16 khúc thân dừa trôi (có thể lật ngang).
  moored.png       34×64 ghe buôn đậu, mũi lên trên; cây bẹo cắm ở (0,−26) so với tâm.
  beo.png          14×16 chùm hàng treo cây bẹo (đặt giữa).

Chạy:  python tools/art/minigame_hd/build_boat.py
"""
from __future__ import annotations

import math
import random

from PIL import Image

from fb_common import (C, Cv, CvY, alpha, dith, h2, hx, mix, per, pick, poly_fill, ramp, save_png, sel_outline,
	shade, shaded_blob, tone, vnoise, vnoise_y)

PAGE = "boat"
W, H = 384, 216
BH = 432           # chu kỳ lặp của bờ
RIVER_L, RIVER_R = 82, 302


# ============================================================================ nước

WATER = [hx("3f6e66"), hx("4b7c70"), hx("578a78"), hx("659882"), hx("78a88c")]


def build_water() -> Image.Image:
	cv = CvY(W, H)
	for y in range(H):
		for x in range(W):
			# dòng chảy: nhiễu kéo dài theo y (cell dọc lớn) + mảng lớn
			n1 = vnoise_y(x * 4.0, y, 24, H, 3)          # x nhân 4 → vệt dọc mảnh
			n2 = vnoise_y(x, y, 36, H, 4)
			n3 = vnoise_y(x * 2.0, y, 8, H, 5)
			t = 0.52 + (n2 - 0.5) * 0.34 + (n1 - 0.5) * 0.14 + (n3 - 0.5) * 0.06
			# sát bờ tối & xanh hơn (bóng cây, nước sâu dưới bờ)
			d = min(x - RIVER_L, RIVER_R - x)
			if d < 14:
				t -= (14 - max(d, 0)) / 14 * 0.35
			cv.set(x, y, pick(WATER, t, x, y))
	R = random.Random(7)
	# gợn sóng hình cung nhỏ + vệt bọt xuôi dòng
	for _ in range(150):
		x = R.randint(RIVER_L + 4, RIVER_R - 8)
		y = R.randrange(H)
		ln = R.randint(3, 7)
		base = cv.get(x, y)
		hi = mix(base, hx("c8e2cc"), 0.45)
		dk = tone(base, -1.4)
		cv.hline(x + 1, y, ln - 2, hi)
		cv.set(x, y + 1, hi)
		cv.set(x + ln - 1, y + 1, hi)
		cv.hline(x + 1, y + 1, ln - 2, dk)
	for _ in range(45):  # lấp lánh
		x = R.randint(RIVER_L + 4, RIVER_R - 4)
		y = R.randrange(H)
		cv.set(x, y, hx("e6f4e0"))
		if R.random() < 0.4:
			cv.set(x + 1, y, hx("b8d8c0"))
	# vài cọng lục bình / lá trôi
	for _ in range(8):
		x = R.randint(RIVER_L + 16, RIVER_R - 16)
		y = R.randrange(H)
		cv.set(x, y, hx("4f9a44"))
		cv.set(x + 1, y, hx("7cbc5a"))
		cv.set(x, y + 1, hx("2f6a3a"))
	return cv.im


# ============================================================================ bờ

GRASS = [hx("356e34"), hx("427f38"), hx("54923e"), hx("68a646"), hx("82ba52"), hx("a0cc60")]
DIRT = [hx("4a3230"), hx("5e4232"), hx("775638"), hx("917044"), hx("ab8a58"), hx("c6a670")]
PATH = [hx("9a7a52"), hx("ae8e60"), hx("c2a272"), hx("d4b886")]


class Side:
	def __init__(self, left: bool):
		self.left = left

	def X(self, x: float) -> float:
		"""Toạ độ ‘bờ trái’ → toạ độ ảnh thật (bờ phải lật gương vị trí, ánh sáng giữ nguyên)."""
		return x if self.left else 191 - x

	def edge(self, y: float) -> float:
		ph = 0.0 if self.left else 2.1
		return 82 + per(y, BH, [(1.5, 3, 0.3 + ph), (1.0, 7, 1.1 + ph), (0.6, 13, 2.0 + ph)])

	def path(self, y: float) -> float:
		ph = 0.0 if self.left else 1.3
		return 66 + per(y, BH, [(2.2, 2, 0.5 + ph), (1.2, 5, 2.2 + ph)])


def darken(cv, x, y, k=-1.6):
	g = getattr(cv, "ground", cv)
	c = g.get(x, y)
	if c[3] >= 250:
		g.set(x, y, tone(c, k))
	else:
		g.set(x, y, (24, 46, 44, 70))  # bóng rơi xuống mặt nước


def shadow_ellipse(cv, cx, cy, rx, ry, k=-1.6) -> None:
	for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
		for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
			d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
			if d <= 1 and (d < 0.6 or dith(x, y, 0.5)):
				darken(cv, x, y, k)


def shadow_rect(cv, x, y, w, h, k=-1.8) -> None:
	for yy in range(int(y), int(y + h)):
		for xx in range(int(x), int(x + w)):
			edge = xx == int(x) or yy == int(y) or xx == int(x + w) - 1 or yy == int(y + h) - 1
			if not edge or dith(xx, yy, 0.5):
				darken(cv, xx, yy, k)


def palm_top(cv, cx, cy, r, seed) -> None:
	"""Tán dừa nhìn từ trên: tàu lá xẻ lông chim, lá chét xuôi về gốc, mép sáng hướng trên-trái."""
	R = random.Random(seed)
	pal = [hx("244e2c"), hx("2f6634"), hx("3f803c"), hx("569a46"), hx("74b452"), hx("9acc66")]
	n = 8
	fronds = []
	for k in range(n):
		ang = k / n * math.tau + R.uniform(-0.25, 0.25)
		fronds.append((ang, r * R.uniform(0.82, 1.05)))
	fronds.sort(key=lambda f: math.cos(f[0]) * 0.55 + math.sin(f[0]) * 0.8, reverse=True)
	for ang, ln in fronds:
		ux, uy = math.cos(ang), math.sin(ang)
		nx, ny = -uy, ux
		facing = -(ux * 0.55 + uy * 0.8)  # >0: tàu chĩa về phía sáng
		for s in range(2, int(ln)):
			t = s / ln
			L = 3.6 * math.sin(min(1.0, t * 1.1) * math.pi) * (1 - 0.3 * t) + 0.6
			for side in (-1, 1):
				lit = side * (nx * -0.55 + ny * -0.8) > 0
				dx = nx * side * 0.85 - ux * 0.5
				dy = ny * side * 0.85 - uy * 0.5
				for q in range(1, int(L) + 1):
					px_ = cx + ux * s + dx * q
					py_ = cy + uy * s + dy * q
					v = 0.5 + facing * 0.15 + (0.2 if lit else -0.12) - t * 0.18 - q / L * 0.12
					if s % 3 == 0 and q > 1:
						v -= 0.22  # khe giữa lá chét
					cv.set(px_, py_, pick(pal, v, int(px_), int(py_)))
			cv.set(cx + ux * s, cy + uy * s, pal[4] if t < 0.6 else pal[3])
	for (dx, dy, c) in [(-1, -1, "#a09440"), (1, -1, "#7a7a30"), (0, 1, "#6e6a28"), (-1, 0, "#8a8438"),
			(1, 1, "#4e5020"), (0, 0, "#7a5a30")]:
		cv.set(cx + dx, cy + dy, hx(c))


def palm_shadow(cv, cx, cy, r) -> None:
	shadow_ellipse(cv, cx + 5, cy + 5, r * 0.9, r * 0.75, -1.5)


def banana_top(cv, cx, cy, seed) -> None:
	R = random.Random(seed)
	pal = [hx("2e6a34"), hx("40843c"), hx("5aa046"), hx("7cbc54"), hx("a4d470")]
	for k in range(6):
		ang = k / 6 * math.tau + R.uniform(-0.3, 0.3)
		ln = R.uniform(8, 11)
		ux, uy = math.cos(ang), math.sin(ang)
		nx, ny = -uy, ux
		for s in range(1, int(ln)):
			t = s / ln
			wdt = 2.6 * math.sin(t * math.pi) + 0.5
			for q in range(-int(wdt), int(wdt) + 1):
				px_ = cx + ux * s + nx * q
				py_ = cy + uy * s + ny * q
				if h2(int(px_), int(py_), seed) > 0.92 and abs(q) > 1:
					continue
				lit = q * (nx * -0.55 + ny * -0.8)
				v = 0.5 + (0.2 if lit > 0 else -0.15) - t * 0.1
				cv.set(px_, py_, pick(pal, v, int(px_), int(py_)))
			cv.set(cx + ux * s, cy + uy * s, pal[4] if t < 0.7 else pal[3])
	cv.set(cx, cy, hx("6a6a3a"))


def bush(cv, cx, cy, r, seed, flowers=None) -> None:
	R = random.Random(seed)
	shadow_ellipse(cv, cx + 3, cy + 3, r * 1.1, r * 0.9, -1.4)
	circles = [(cx + R.uniform(-r * 0.5, r * 0.5), cy + R.uniform(-r * 0.4, r * 0.4), r * R.uniform(0.55, 0.8))
		for _ in range(5)]
	shaded_blob(cv, circles, [hx("1f4a2c"), hx("2c6034"), hx("3c7a3c"), hx("549446"), hx("74b052")],
		noise_seed=seed, noise_amt=0.3, cell=2)
	if flowers:
		for _ in range(int(r * 2)):
			fx = cx + R.uniform(-r * 0.8, r * 0.6)
			fy = cy + R.uniform(-r * 0.8, r * 0.5)
			if cv.get(fx, fy)[1] > 60:
				cv.set(fx, fy, hx(flowers[0]))
				if R.random() < 0.5:
					cv.set(fx + 1, fy, hx(flowers[1]))


def roof_thatch(cv, x, y, w, h) -> None:
	shadow_rect(cv, x + 4, y + 4, w, h, -2.0)
	rx = x + w / 2
	for yy in range(y, y + h):
		for xx in range(x, x + w):
			left = xx < rx
			u = abs(xx + 0.5 - rx) / (w / 2)
			row = (yy - y) % 3
			base = [hx("c8a462"), hx("b48e50"), hx("a07c44")][row]
			if not left:
				base = tone(base, -1.0)
			else:
				base = tone(base, 0.5)
			if h2(xx, yy // 2, 41) > 0.72:
				base = tone(base, 1.3 if left else 0.4)
			elif h2(xx, yy // 2, 42) > 0.8:
				base = tone(base, -0.8)
			if u > 0.88:
				base = tone(base, -0.8)
			cv.set(xx, yy, base)
	# nóc + bó buộc
	cv.rect(rx - 1, y, 2, h, hx("7a5a34"))
	cv.vline(rx - 1, y, h, hx("94743e"))
	for yy in range(y + 2, y + h, 6):
		cv.hline(rx - 2, yy, 4, hx("5a4030"))
	# mép lá lởm chởm
	for yy in range(y, y + h):
		for xx in (x - 1, x + w):
			if h2(xx, yy, 5) > 0.5:
				cv.set(xx, yy, hx("8a6a3a"))
	for xx in range(x, x + w):
		for yy in (y - 1, y + h):
			if h2(xx, yy, 6) > 0.55:
				cv.set(xx, yy, hx("8a6a3a"))


def roof_tin(cv, x, y, w, h, seed) -> None:
	shadow_rect(cv, x + 4, y + 4, w, h, -2.0)
	rx = x + w / 2
	for yy in range(y, y + h):
		for xx in range(x, x + w):
			left = xx < rx
			base = hx("9aaab4") if left else hx("6e7c8c")
			if (yy - y) % 3 == 0:
				base = tone(base, -1.0)
			elif (yy - y) % 3 == 1 and left:
				base = tone(base, 0.8)
			n = vnoise(xx, yy, 4, 4096, seed)
			if n > 0.8:
				base = mix(base, hx("a8643a"), 0.4 if n < 0.86 else 0.65)  # gỉ sét
			cv.set(xx, yy, base)
	cv.rect(rx - 1, y, 2, h, hx("5a6470"))
	cv.vline(rx - 1, y, h, hx("b8c4c8"))
	cv.hline(x, y, w, hx("c6d0d2"))


def deck(cv, x0, x1, y, h) -> None:
	"""Cầu ván từ nhà ra sông (x0→x1), ván ngang."""
	lo, hi = min(x0, x1), max(x0, x1)
	shadow_rect(cv, lo + 2, y + 3, hi - lo, h, -2.0)
	for yy in range(y, y + h):
		for xx in range(int(lo), int(hi)):
			c = hx("a8784a") if (yy - y) % 3 != 2 else hx("6a4630")
			if (yy - y) % 3 == 0:
				c = hx("c4955c")
			if (xx * 3 + (yy - y) // 3 * 7) % 11 == 0:
				c = hx("6a4630")
			cv.set(xx, yy, c)
	for (px_, py_) in [(hi - 1, y - 1), (hi - 1, y + h), (lo + (hi - lo) // 2, y + h)]:
		cv.rect(px_ - 1, py_, 2, 2, hx("4a3028"))


def jar(cv, cx, cy, r=3) -> None:
	shadow_ellipse(cv, cx + 2, cy + 2, r + 0.5, r, -1.8)
	cv.ellipse(cx, cy, r + 0.5, r + 0.5, hx("6a3a2c"))
	cv.ellipse(cx - 0.5, cy - 0.5, r, r, hx("8a4e34"))
	cv.ellipse(cx, cy, r - 1.4, r - 1.4, hx("2e2430"))
	cv.set(cx - r + 1, cy - 1, hx("c48a5a"))
	cv.set(cx - 1, cy - r + 1, hx("b07450"))


def haystack(cv, cx, cy, r) -> None:
	shadow_ellipse(cv, cx + 3, cy + 3, r, r * 0.9, -1.8)
	pal = [hx("9c7a30"), hx("b8922e"), hx("d4ac44"), hx("ecc860"), hx("f8e08a")]
	shaded_blob(cv, [(cx, cy, r)], pal, noise_seed=17, noise_amt=0.25, cell=2)
	for i in range(int(r * 6)):  # sợi rơm xoắn
		a = i * 0.7
		rr = r * i / (r * 6)
		cv.set(cx + math.cos(a) * rr, cy + math.sin(a) * rr, pal[1] if i % 2 else pal[4])


def chicken(cv, x, y, col) -> None:
	cv.set(x, y, hx(col))
	cv.set(x + 1, y, hx(col))
	cv.set(x, y + 1, tone(hx(col), -1.5))
	cv.set(x + 1, y + 1, tone(hx(col), -1))
	cv.set(x + 2, y, hx("d8402e"))
	cv.set(x - 1, y + 1, tone(hx(col), -2))


def veg_plot(cv, x, y, w, h) -> None:
	shadow_rect(cv, x + 1, y + 1, w, h, -1.0)
	for yy in range(y, y + h):
		for xx in range(x, x + w):
			c = hx("5a3c2c") if (xx - x) % 4 < 2 else hx("6e4a34")
			cv.set(xx, yy, c)
	for xx in range(x, x + w, 4):
		for yy in range(y + 1, y + h - 1, 3):
			cv.set(xx, yy, hx("6aac4a"))
			cv.set(xx + 1, yy, hx("8cc85a"))
			cv.set(xx, yy + 1, hx("3f7a36"))
	cv.rect(x - 1, y - 1, w + 2, 1, hx("8a6a44"))
	cv.rect(x - 1, y + h, w + 2, 1, hx("6a4a34"))


def shrine(cv, cx, cy) -> None:
	"""Miếu nhỏ: mái ngói đỏ hai mái, nóc vàng, lư hương phía trước."""
	shadow_rect(cv, cx - 5 + 3, cy - 5 + 3, 11, 10, -2)
	for y in range(cy - 5, cy + 5):
		for x in range(cx - 5, cx + 6):
			top = y < cy
			c = hx("d0644a") if top else hx("9a3a34")
			if (x - cx) % 2 == 0:
				c = tone(c, -0.8)
			cv.set(x, y, c)
	cv.hline(cx - 5, cy, 11, hx("e8b850"))
	cv.set(cx - 5, cy, hx("f6d870"))
	cv.set(cx + 5, cy, hx("f6d870"))
	cv.rect(cx - 1, cy + 6, 3, 2, hx("8a8478"))
	cv.set(cx, cy + 6, hx("d8c070"))
	cv.set(cx, cy + 5, hx("f0e0b0"))


def build_bank(left: bool) -> Image.Image:
	S = Side(left)
	cv = CvY(192, BH)
	seed = 11 if left else 29
	R = random.Random(seed)
	X = S.X

	def land(x, y):
		return (x < S.edge(y)) if left else (x > 191 - S.edge(y))

	def u_of(x, y):
		"""Khoảng cách vào trong đất tính từ mép nước."""
		return (S.edge(y) - x) if left else (x - (191 - S.edge(y)))

	# đất: cỏ / lối mòn / bờ bùn
	for y in range(BH):
		for x in range(192):
			u = u_of(x, y)
			if u <= -6:
				continue
			if u < 0:
				# bóng bờ đổ xuống nước (trong suốt dần)
				a = int(70 * (1 + u / 6))
				if -2.4 < u <= -1.0 and h2(x, y // 2, seed) > 0.45:
					cv.set(x, y, (214, 236, 220, 170))  # bọt sát bờ
				elif a > 0 and (u > -3 or dith(x, y, 0.5)):
					cv.set(x, y, (24, 46, 44, a))
				continue
			if u < 7.5 + (h2(x // 2, y // 3, seed + 1) - 0.5) * 2:
				t = 0.08 + u / 7.5 * 0.65 + (vnoise_y(x, y, 3, BH, seed + 2) - 0.5) * 0.4
				if u < 1.5:
					t = 0.05
				cv.set(x, y, pick(DIRT, t, x, y))
				continue
			lx = X(x) if not left else x  # toạ độ ‘bờ trái’
			pd = abs(lx - S.path(y))
			if pd < 3.2 + (vnoise_y(x, y, 3, BH, seed + 3) - 0.5) * 1.6:
				t = 0.55 + (vnoise_y(x, y, 6, BH, seed + 4) - 0.5) * 0.6 - (0.25 if pd > 2.4 else 0)
				cv.set(x, y, pick(PATH, t, x, y))
				continue
			t = 0.52 + (vnoise_y(x, y, 12, BH, seed + 5) - 0.5) * 0.38 + (vnoise_y(x, y, 4, BH, seed + 6) - 0.5) * 0.22
			if u < 10:
				t -= 0.12
			if pd < 5:
				t -= 0.1
			cv.set(x, y, pick(GRASS, t, x, y))
	# gờ cỏ rủ qua bờ bùn + rễ
	for y in range(0, BH, 2):
		u0 = 7.5
		x = S.edge(y) - u0 if left else 191 - S.edge(y) + u0
		d = 1 if left else -1
		for k in range(R.randint(1, 3)):
			cv.line(x, y, x + d * (1 + k), y + R.randint(0, 2), GRASS[3] if k == 0 else GRASS[1])
	for _ in range(30):
		y = R.randrange(BH)
		x = S.edge(y) - 6 if left else 191 - S.edge(y) + 6
		d = 1 if left else -1
		for i in range(R.randint(3, 5)):
			cv.set(x + d * i, y + int(math.sin(i) * 0.8), hx("3a2824") if i > 0 else hx("b89668"))
	for _ in range(24):  # đá cuội bờ bùn
		y = R.randrange(BH)
		x = S.edge(y) - R.uniform(2, 6) if left else 191 - S.edge(y) + R.uniform(2, 6)
		cv.set(x, y, hx("8e8a82"))
		cv.set(x, y - 1, hx("c8c2b0"))
		cv.set(x + 1, y, hx("625e66"))
	# khóm cỏ, hoa dại, sỏi lối mòn
	for _ in range(420):
		x = R.randrange(192)
		y = R.randrange(BH)
		if not land(x, y) or u_of(x, y) < 10:
			continue
		lx = x if left else 191 - x
		if abs(lx - S.path(y)) < 4:
			if R.random() < 0.3:
				cv.set(x, y, PATH[3])
				cv.set(x + 1, y, PATH[0])
			continue
		r = R.random()
		if r < 0.1:
			col = R.choice([hx("f6f2e4"), hx("f6d84a"), hx("f2a0c0"), hx("b8a0e8")])
			cv.set(x, y, col)
			cv.set(x, y + 1, GRASS[0])
		else:
			cv.set(x, y, GRASS[1])
			cv.set(x - 1, y - 1, GRASS[3])
			cv.set(x + 1, y - 1, GRASS[4])
	# vật thể (toạ độ ‘bờ trái’, lật x cho bờ phải)
	if left:
		houses = [("thatch", 6, 28, 46, 40), ("tin", 4, 246, 48, 42)]
		palms = [(62, 118, 17), (24, 152, 18), (56, 208, 16), (18, 336, 19), (64, 384, 16), (38, 424, 15)]
		bananas = [(12, 104), (40, 228), (8, 196)]
		bushes = [(58, 90, 7, ("#f05a9a", "#ff9ac8")), (52, 304, 8, ("#f05a9a", "#ff9ac8")), (14, 300, 6, None),
			(44, 176, 6, None), (8, 238, 6, ("#f6f0e0", "#f8e070"))]
		hay = [(22, 186, 7)]
		jars = [(14, 76), (20, 79), (48, 80)]
		plots = [(8, 372, 24, 30)]
		chickens = [(30, 98, "f4eee0"), (36, 103, "b8743a"), (24, 236, "f4eee0"), (46, 352, "b8743a")]
		shrines = []
	else:
		houses = [("tin", 6, 128, 46, 40), ("thatch", 8, 330, 44, 40)]
		palms = [(62, 40, 17), (22, 72, 18), (60, 198, 16), (28, 238, 17), (64, 292, 16), (20, 410, 18)]
		bananas = [(10, 186), (44, 268), (12, 30)]
		bushes = [(56, 120, 7, ("#e8463a", "#ffb070")), (54, 320, 8, ("#f05a9a", "#ff9ac8")), (44, 6, 6, None),
			(12, 110, 6, None), (36, 192, 6, ("#f6f0e0", "#f8e070"))]
		hay = [(26, 104, 7)]
		jars = [(12, 176), (18, 180), (50, 378)]
		plots = []
		chickens = [(36, 110, "f4eee0"), (44, 252, "b8743a"), (30, 300, "f4eee0")]
		shrines = [(30, 22)]
	ob = CvY(192, BH)
	ob.ground = cv
	tp = CvY(192, BH)
	tp.ground = cv
	for (x, y, w_, h_) in plots:
		veg_plot(ob, int(X(x + (0 if left else w_ - 1))), y, w_, h_)
	for (x, y) in jars:
		jar(ob, X(x), y)
	for (x, y, r) in hay:
		haystack(ob, X(x), y, r)
	for (x, y) in shrines:
		shrine(ob, X(x), y)
	for (kind, x, y, w_, h_) in houses:
		x0 = int(X(x + w_ - 1)) if not left else x
		dy = y + h_ // 2 - 4
		# cầu ván ra sông
		house_edge = x0 + w_ if left else x0
		water_x = S.edge(dy) + 3 if left else 191 - S.edge(dy) - 3
		deck(ob, house_edge, water_x, dy, 8)
		if kind == "thatch":
			roof_thatch(ob, x0, y, w_, h_)
		else:
			roof_tin(ob, x0, y, w_, h_, seed + y)
	for (x, y) in bananas:
		shadow_ellipse(ob, X(x) + 4, y + 4, 8, 7, -1.3)
		banana_top(ob, X(x), y, int(x * 7 + y))
	for (x, y, r, fl) in bushes:
		bush(ob, X(x), y, r, int(x + y * 3), fl)
	for (x, y, c) in chickens:
		chicken(ob, X(x), y, c)
	for (x, y, r) in palms:
		palm_shadow(tp, X(x), y, r)
	for (x, y, r) in palms:
		palm_top(tp, X(x), y, r, int(x * 13 + y))
	cv.im.alpha_composite(wrap_outline(ob.im, (40, 26, 30), 0.7))
	cv.im.alpha_composite(wrap_outline(tp.im, (20, 40, 28), 0.6))
	cv.p = cv.im.load()
	# khóm sậy sát mép nước
	for _ in range(14):
		y = R.randrange(BH)
		ex = S.edge(y) if left else 191 - S.edge(y)
		d = 1 if left else -1
		for k in range(R.randint(5, 8)):
			ang = R.uniform(-1.2, 1.2)
			ln = R.randint(3, 6)
			for s in range(ln):
				cv.set(ex - d * 2 + d * math.cos(ang) * s * 0.7, y + math.sin(ang) * s,
					hx("8ac05a") if s > ln - 2 else hx("5a9440"))
	return sel_outline_y(cv.im)


def wrap_outline(im: Image.Image, dark=(28, 36, 32), k=0.55, min_a=250) -> Image.Image:
	"""sel_outline cho ảnh lặp dọc (xét cả mép trên/dưới nối nhau)."""
	tall = Image.new("RGBA", (im.width, im.height * 3))
	for n in range(3):
		tall.alpha_composite(im, (0, n * im.height))
	tall = sel_outline(tall, dark=dark, k=k, min_a=min_a)
	return tall.crop((0, im.height, im.width, im.height * 2))


def sel_outline_y(im: Image.Image) -> Image.Image:
	"""Viền màu cho phần đất đục (bỏ qua vùng bóng/bọt bán trong suốt), lặp theo y."""
	return wrap_outline(im, (28, 36, 32), 0.55, 250)


# ============================================================================ ghe

WOOD = [hx("3e2620"), hx("5a3828"), hx("774a30"), hx("94603a"), hx("b07c4a"), hx("cc9c62")]


def hull(cv, w, h, profile, bow_top=True, rim_col=None):
	"""Vỏ ghe nhìn từ trên. profile(t)→nửa bề ngang (t=0 mũi). Trả về hàm in_floor(x,y)."""
	cx = (w - 1) / 2
	rim = rim_col or [hx("2f6a5a"), hx("3f8a6e"), hx("5aa884")]

	def hw(y):
		t = (y + 0.5) / h if bow_top else 1 - (y + 0.5) / h
		return profile(t)

	inside = {}
	for y in range(h):
		hh = hw(y)
		for x in range(w):
			d = hh - abs(x + 0.5 - w / 2)
			if d < 0:
				continue
			edge_y = min(y, h - 1 - y)
			if d < 1.0:
				c = WOOD[1] if x < cx else WOOD[0]  # mạn ngoài
			elif d < 2.2 or edge_y < 2:
				c = rim[2] if x < cx else rim[0]  # mép mạn sơn
				if d < 1.6:
					c = rim[1] if x < cx else rim[0]
			else:
				c = WOOD[2]
				inside[(x, y)] = d
			cv.set(x, y, c)
	# ván lòng ghe theo chiều dọc + bóng mạn
	for (x, y), d in inside.items():
		c = WOOD[3]
		if int(round(x - w / 2)) % 4 == 0:
			c = WOOD[2]
		if d < 3.2 and x > cx:
			c = tone(c, -1.2)  # bóng mạn phải đổ vào lòng
		elif d < 3.2:
			c = WOOD[3]
		cv.set(x, y, c)
	return inside


def thwart(cv, inside, y) -> None:
	for (x, yy) in list(inside):
		if yy == y:
			cv.set(x, yy, WOOD[4])
		elif yy == y + 1:
			cv.set(x, yy, WOOD[1])


def eye(cv, x, y, flip=False) -> None:
	rows = ["rwwr", "wkkw", "rwwr"] if not flip else ["rwwr", "wkkw", "rwwr"]
	cv.grid(x, y, rows, {"r": hx("c83a32"), "w": hx("f6f0e0"), "k": hx("1e1a24")})


def build_player_boat() -> Image.Image:
	w, h = 30, 62
	cv = Cv(w, h, wrap=False)

	def prof(t):
		if t < 0.34:
			return max(1.0, 14 * (t / 0.34) ** 0.85)
		if t < 0.78:
			return 14
		return 14 - (t - 0.78) / 0.22 * 6

	ins = hull(cv, w, h, prof, True, [hx("6a2a2e"), hx("a83a34"), hx("d8584a")])
	# sàn mũi + mắt ghe
	for (x, y) in list(ins):
		if y < 11:
			c = WOOD[4] if (y % 2 == 0) else WOOD[3]
			cv.set(x, y, c)
	cv.hline(8, 11, 14, WOOD[1])
	eye(cv, 6, 7)
	eye(cv, 20, 7)
	cv.set(14, 2, hx("e8c050"))
	cv.set(15, 2, hx("c89a3a"))
	thwart(cv, ins, 44)
	# sàn lái (người chèo đứng)
	for (x, y) in list(ins):
		if y > 50:
			cv.set(x, y, WOOD[4] if (x % 3) else WOOD[3])
	cv.hline(8, 50, 14, WOOD[1])
	cv.rect(13, 59, 4, 3, hx("4a2a1c"))  # bánh lái
	cv.hline(13, 59, 4, hx("7a4a2c"))
	return sel_outline(cv.im, dark=(40, 20, 24), k=0.75)


def build_sack() -> Image.Image:
	cv = Cv(11, 9, wrap=False)
	pal = [hx("8a6e48"), hx("ac8e5e"), hx("ceb27c"), hx("e4cc96"), hx("f4e4b8")]
	for y in range(1, 8):
		for x in range(0, 9):
			if (x in (0, 8)) and y in (1, 7):
				continue
			t = 0.62 - (y - 4) * 0.08 - (x - 4) * 0.04
			if y == 7 or x == 8:
				t = 0.15
			if (x + y * 2) % 4 == 0:
				t -= 0.1  # sợi bố
			cv.set(x, y, pick(pal, t, x, y))
	# cổ bao buộc dây (bên phải)
	cv.rect(9, 3, 1, 3, pal[1])
	cv.set(10, 2, pal[2])
	cv.set(10, 3, pal[3])
	cv.set(10, 5, pal[2])
	cv.set(10, 6, pal[1])
	cv.vline(9, 3, 3, hx("b04030"))
	# chữ in trên bao
	cv.hline(2, 3, 4, hx("4a6aa8"))
	cv.hline(3, 5, 3, hx("b04030"))
	cv.set(1, 2, pal[4])
	cv.set(2, 1, pal[4])
	return sel_outline(cv.im, dark=(44, 28, 24), k=0.75)


def non_la(cv, cx, cy, r) -> None:
	for y in range(int(cy - r) - 1, int(cy + r) + 2):
		for x in range(int(cx - r) - 1, int(cx + r) + 2):
			dx = x + 0.5 - cx
			dy = y + 0.5 - cy
			d = math.hypot(dx, dy) / r
			if d > 1:
				continue
			lam = (dx * -0.55 + dy * -0.8) / r
			c = hx("f6e2a0") if lam > 0.15 else (hx("e6c47a") if lam > -0.3 else hx("c09a5a"))
			if abs(d - 0.5) < 0.12 or abs(d - 0.85) < 0.1:
				c = tone(c, -1)
			if d < 0.2:
				c = hx("fff2c0")
			cv.set(x, y, c)


def fruit(cv, x, y, kind) -> None:
	if kind == "mango":
		cv.grid(x, y, [".yy.", "yYyo", ".oo."], {"y": hx("f0c030"), "Y": hx("fff08a"), "o": hx("d08a2a")})
	elif kind == "melon":
		cv.grid(x, y, [".gGg.", "gGgGg", "gGgGg", ".ggg."], {"g": hx("2f6a34"), "G": hx("6aae4a")})
	elif kind == "pomelo":
		cv.grid(x, y, [".lL.", "lLll", "lldl", ".dd."], {"l": hx("9ccc4a"), "L": hx("d8f08a"), "d": hx("6a9a3a")})
	elif kind == "pumpkin":
		cv.grid(x, y, [".oOo.", "oOoOo", "oooOo", ".ddd."], {"o": hx("e8803a"), "O": hx("ffb060"), "d": hx("b0502a")})
	elif kind == "banana":
		cv.grid(x, y, ["yyy..", ".yYyy", "..ddd"], {"y": hx("f0d040"), "Y": hx("fff090"), "d": hx("b89a2a")})
	elif kind == "coco":
		cv.grid(x, y, [".gg.", "gGgg", ".gd."], {"g": hx("6a9a3a"), "G": hx("a8cc5a"), "d": hx("3f6a2a")})


def build_obs_ghe() -> Image.Image:
	w, h = 30, 50
	cv = Cv(w, h, wrap=False)

	def prof(t):  # t=0 mũi (dưới)
		if t < 0.36:
			return max(1.0, 14 * (t / 0.36) ** 0.85)
		if t < 0.8:
			return 14
		return 14 - (t - 0.8) / 0.2 * 5

	ins = hull(cv, w, h, prof, False, [hx("2a4a6a"), hx("3a6a9a"), hx("5a92c0")])
	for (x, y) in list(ins):
		if y > 40:
			cv.set(x, y, WOOD[4] if y % 2 else WOOD[3])
	eye(cv, 6, 41)
	eye(cv, 20, 41)
	thwart(cv, ins, 9)
	# hàng trái cây chất giữa ghe
	R = random.Random(4)
	spots = [(7, 12), (12, 11), (17, 12), (8, 16), (13, 16), (18, 16), (9, 20), (14, 21), (19, 20), (11, 25),
		(16, 25), (7, 24)]
	kinds = ["melon", "mango", "pomelo", "mango", "melon", "pomelo", "pumpkin", "mango", "melon", "mango",
		"pomelo", "mango"]
	for (x, y), k in zip(spots, kinds):
		fruit(cv, x, y, k)
	# người chèo đội nón lá (lái phía trên vì mũi xuống)
	non_la(cv, 15, 36, 5.5)
	cv.rect(19, 30, 2, 2, hx("e8a477"))  # tay
	cv.line(20, 31, 27, 24, hx("8a6038"))  # mái chèo
	cv.rect(26, 21, 2, 4, hx("a8784a"))
	return sel_outline(cv.im, dark=(30, 22, 36), k=0.75)


def build_moored() -> Image.Image:
	w, h = 34, 64
	cv = Cv(w, h, wrap=False)

	def prof(t):
		if t < 0.3:
			return max(1.0, 16 * (t / 0.3) ** 0.85)
		if t < 0.8:
			return 16
		return 16 - (t - 0.8) / 0.2 * 6

	ins = hull(cv, w, h, prof, True, [hx("4a5a2a"), hx("6a8a3a"), hx("8cb050")])
	for (x, y) in list(ins):
		if y < 10:
			cv.set(x, y, WOOD[4] if y % 2 == 0 else WOOD[3])
	eye(cv, 7, 6)
	eye(cv, 23, 6)
	# mui ghe: bạt xanh căng trên vòng tre
	for y in range(17, 41):
		for x in range(5, 29):
			u = (x - 5) / 23
			lam = math.cos((u - 0.3) * math.pi)
			c = hx("5a8ac8") if lam > 0.85 else (hx("3f6eaa") if lam > 0.3 else hx("2f5288"))
			if (y - 17) % 6 == 0:
				c = hx("c8a870") if lam > 0.3 else hx("9a7a4a")  # vòng tre
			elif (y - 17) % 6 == 1:
				c = tone(c, -1.2)
			cv.set(x, y, c)
	for x in range(5, 29):  # bóng mui đổ xuống lòng ghe
		cv.set(x + 2, 41, tone(cv.get(x + 2, 41), -2))
		cv.set(x + 2, 42, tone(cv.get(x + 2, 42), -1))
	cv.vline(5, 17, 24, hx("244070"))
	cv.vline(28, 17, 24, hx("1e3460"))
	# hàng hoá sau lái
	items = [((8, 44), "pumpkin"), ((13, 45), "coco"), ((18, 44), "pumpkin"), ((22, 45), "banana"), ((9, 49), "banana"),
		((15, 49), "melon"), ((21, 49), "coco"), ((12, 53), "pomelo"), ((18, 53), "mango")]
	for (p, k) in items:
		fruit(cv, p[0], p[1], k)
	# lỗ cắm cây bẹo
	cv.rect(16, 12, 2, 2, hx("3a2620"))
	cv.set(16, 12, hx("8a6038"))
	cv.rect(13, 59, 8, 2, WOOD[4])
	return sel_outline(cv.im, dark=(30, 22, 30), k=0.75)


def build_beo() -> Image.Image:
	cv = Cv(14, 16, wrap=False)
	# trái thơm (dứa) + chuối + bí treo trên cây bẹo
	cv.grid(1, 0, [".g.g.", "..gg.", ".gGg."], {"g": hx("3f8a3a"), "G": hx("78c060")})
	for y in range(3, 11):
		for x in range(1, 6):
			if (x in (1, 5)) and y in (3, 10):
				continue
			c = hx("e8a832") if (x + y) % 2 else hx("c47a24")
			if x == 1 or (x == 2 and y < 6):
				c = hx("ffd060") if (x + y) % 2 else hx("e8a832")
			if x == 5:
				c = hx("a85a1e")
			cv.set(x, y, c)
	fruit(cv, 7, 2, "banana")
	fruit(cv, 7, 5, "banana")
	cv.grid(6, 9, [".oOo.", "oOooo", "ooOod", ".ddd."], {"o": hx("e8803a"), "O": hx("ffb060"), "d": hx("b0502a")})
	cv.set(8, 8, hx("5a8a3a"))
	cv.vline(6, 0, 2, hx("8a6038"))  # dây buộc
	cv.hline(3, 1, 6, hx("8a6038"))
	return sel_outline(cv.im, dark=(40, 24, 24), k=0.75)


def build_obs_lucbinh() -> Image.Image:
	w, h = 54, 26
	cv = Cv(w, h, wrap=False)
	R = random.Random(12)
	pal = [hx("1c4a2a"), hx("28663a"), hx("3a843e"), hx("54a248"), hx("7cc05a"), hx("b4e286")]
	rosettes = []
	for k in range(12):
		rosettes.append((5.5 + k * 3.9 + R.uniform(-1, 1), R.uniform(7, h - 7)))
	for _ in range(5):
		rosettes.append((R.uniform(8, w - 8), R.uniform(6, h - 6)))
	rosettes.sort(key=lambda p: p[1])
	# khối rễ/cuống tối phía dưới
	for (rx, ry) in rosettes:
		cv.ellipse(rx + 0.5, ry + 1, 4.6, 4.0, hx("1a3a26"))
	for (rx, ry) in rosettes:
		n = R.randint(5, 6)
		circles = []
		for k in range(n):
			a = k / n * math.tau + R.uniform(-0.3, 0.3)
			circles.append((rx + math.cos(a) * 2.4, ry + math.sin(a) * 2.0, R.uniform(1.8, 2.5)))
		for c in sorted(circles, key=lambda c: c[1]):
			shaded_blob(cv, [c], pal, light=(-0.55, -0.85), bias=-0.04)
		cv.set(rx, ry, pal[1])
		cv.set(rx + 1, ry, pal[0])
	for (fx, fy) in [(14, 7), (31, 13), (45, 8), (22, 19), (40, 20)]:  # chùm hoa tím
		cv.grid(fx - 1, fy - 2, [".l.", "lLl", "pyp", ".p."],
			{"l": hx("c8b0f0"), "L": hx("eee4fc"), "p": hx("8466c0"), "y": hx("f6d84a")})
	return sel_outline(cv.im, dark=(18, 36, 30), k=0.6)


def build_obs_dua() -> Image.Image:
	w, h = 52, 16
	cv = Cv(w, h, wrap=False)
	bark = [hx("4a3630"), hx("5e4636"), hx("7a5c40"), hx("94744e"), hx("b0905e")]
	cy, r = 8.0, 5.0
	for x in range(5, 48):
		for y in range(h):
			v = (y + 0.5 - cy) / r
			if abs(v) > 1:
				continue
			t = 0.62 - v * 0.42
			# sẹo vòng thân dừa (vạch chéo so le)
			if (x + int(v * 2)) % 5 == 0:
				t -= 0.25
			if (x + int((v + 1) * 3)) % 9 == 4:
				t += 0.12
			cv.set(x, y, pick(bark, t, x, y))
	# đầu cắt: vòng gỗ
	for y in range(h):
		for x in range(0, 10):
			dx = (x + 0.5 - 5.0) / 3.2
			dy = (y + 0.5 - cy) / r
			d = math.hypot(dx, dy)
			if d > 1:
				continue
			c = hx("d8b884") if d < 0.35 else (hx("c49c64") if d < 0.7 else hx("e6c896"))
			if abs(d - 0.55) < 0.1:
				c = hx("a87c4a")
			cv.set(x, y, c)
	# đầu kia: xơ + tàu lá dừa còn dính
	for y in range(4, 13):
		if h2(48, y, 3) > 0.3:
			cv.set(48, y, bark[1])
	for k, (dy, ln) in enumerate([(-4, 6), (-1, 5), (3, 6)]):
		for s in range(ln):
			cv.set(47 + s * 0.8, cy + dy + s * (0.3 if dy > 0 else -0.3), hx("6aa04a") if s % 2 else hx("3f7a3a"))
	# bọt nước + rêu bám đáy
	for x in range(6, 47):
		if h2(x, 0, 7) > 0.55:
			cv.set(x, 13, (220, 240, 228, 200))
		if h2(x, 1, 7) > 0.75:
			cv.set(x, 12, hx("4e7a3a"))
	return sel_outline(cv.im, dark=(36, 24, 26), k=0.75, min_a=250)


def main() -> None:
	save_png(build_water(), PAGE, "water")
	save_png(build_bank(True), PAGE, "bank_left")
	save_png(build_bank(False), PAGE, "bank_right")
	save_png(build_player_boat(), PAGE, "player_boat")
	save_png(build_sack(), PAGE, "sack")
	save_png(build_obs_ghe(), PAGE, "obs_ghe")
	save_png(build_obs_lucbinh(), PAGE, "obs_lucbinh")
	save_png(build_obs_dua(), PAGE, "obs_dua")
	save_png(build_moored(), PAGE, "moored")
	save_png(build_beo(), PAGE, "beo")
	print("boat: water, bank_left, bank_right, player_boat, sack, obs_ghe, obs_lucbinh, obs_dua, moored, beo")


if __name__ == "__main__":
	main()
