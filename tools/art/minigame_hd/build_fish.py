"""Trang KÉO VÓ CÁ TRA (game/art/minigames/fish/) – vẽ lại chi tiết kiểu Stardew Valley.

Cảnh nhìn ngang, cắt qua mặt ao (giữ nguyên bố cục mà fish_game.gd dùng):
  WATER_Y = 104   mặt nước;  sàn chòi: mặt ván cao tới y 76 (chân người đứng y 76)
  cầu ván x 142..244 + lan can; chòi x 244..384; trụ cần vó tre x 196..200 (trục quay ở (198, 26))
  bờ đất bên trái x 0..~58 (cá lội từ x 64 trở ra); đáy bùn ~y 200 (cá không xuống quá y 194)

Ghi đè (cùng kích thước / số khung với bản cũ ở tools/art/build_minigames.py::build_fish):
  bg.png         384×216 đục
  surface_0/1    384×6   lăn tăn mặt nước (đặt ở y 101), trong suốt chỗ bờ đất x < 59
  catfish.png    56×11   2 khung 28×11, đầu quay TRÁI, dùng centered
  pellet.png     3×3
  basket.png     20×14

Chạy:  python tools/art/minigame_hd/build_fish.py
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pond_common import (  # noqa: E402
	C, Cv, alpha, band, before_after, cloud, comp, dith, disc, fill_poly, h2, mix, new, outline, per, save, sheet,
	tone, vnoise,
)

PAGE = "fish"
W, H = 384, 216
WATER_Y = 104
DECK_TOP = 72        # hàng ván trên cùng (mặt sàn 72..75, chân người y 76)
BEAM_Y = 76          # mặt trước dầm sàn 76..81
HUT_X = 244
ROOF_EAVE = 37

# ---------------------------------------------------------------------------- bảng màu

SKY = [(0, "#4e8ccf"), (9, "#5c99d5"), (19, "#6fa8db"), (29, "#87b9df"), (39, "#a2c9e2"), (48, "#bdd8e1"),
	(56, "#d6e1d6"), (63, "#e9e2c4"), (70, "#f2dfb4")]
WATER = [(104, "#77bcbb"), (107, "#62adb3"), (114, "#539fab"), (128, "#4690a2"), (143, "#3d8198"), (158, "#36728c"),
	(173, "#2e5f7c"), (188, "#2a516e"), (202, "#264561")]
WOOD = dict(hi="#c48d58", lt="#a8744a", base="#8a5c3a", dk="#6a442c", deep="#4c2f22")
THATCH = dict(hi="#e6c27a", lt="#d2a961", base="#b98f4f", dk="#8f6a3c", deep="#634630")
LEAF = dict(hi="#a8d86c", lt="#7fbd52", base="#5c9e42", dk="#3f7d38", deep="#2c5c31")
MUD = dict(hi="#7a7656", base="#5d5a45", dk="#45453a", deep="#33362f")


def water_at(y: int, x: int = 0) -> tuple:
	k = max(i for i, (sy, _) in enumerate(WATER) if sy <= max(y, WATER_Y))
	return C(WATER[k][1])


def under(c, y: int, extra: float = 0.0) -> tuple:
	"""Màu vật nằm dưới nước: pha màu nước theo độ sâu."""
	if y < WATER_Y:
		return C(c)
	d = min(1.0, (y - WATER_Y) / 96.0)
	return mix(c, water_at(y), min(0.9, 0.28 + 0.45 * d + extra))


def mud_top(x: int) -> int:
	return int(round(201 + per(x, 384, [(1.6, 3, 0.4), (0.9, 7, 1.7), (0.5, 13, 2.2)])))


def bank_edge(y: int) -> float:
	"""Mép phải của bờ đất bên trái tại hàng y."""
	pts = [(86, 44), (88, 48), (91, 53), (96, 57), (104, 58), (118, 57), (140, 54), (170, 51), (200, 48), (216, 46)]
	for (y0, x0), (y1, x1) in zip(pts, pts[1:]):
		if y0 <= y <= y1:
			return x0 + (x1 - x0) * (y - y0) / max(1, (y1 - y0))
	return pts[0][1] if y < pts[0][0] else pts[-1][1]


# ---------------------------------------------------------------------------- trời, mây, bờ xa

def sky(bg: Cv) -> None:
	band(bg, 0, W, SKY, rows=3)
	# mây
	cloud(bg, 0, 0, [(22, 15, 7), (32, 11, 9), (44, 12, 8), (54, 16, 6), (14, 18, 5), (62, 19, 4)], 21)
	cloud(bg, 0, 0, [(128, 30, 5), (137, 27, 7), (147, 29, 5), (154, 31, 4)], 33)
	cloud(bg, 0, 0, [(196, 9, 5), (205, 6, 7), (216, 8, 6), (226, 11, 5), (234, 12, 4)], 14)
	cloud(bg, 0, 0, [(86, 44, 3), (92, 42, 4), (99, 44, 3)], 46,
		pal=("#f6f3ea", "#e7ebee", "#cdd8e6", "#b6c3da"))
	# chim
	for bx, by in [(100, 22), (109, 18), (116, 24)]:
		for dx, dy in [(-2, -1), (-1, 0), (1, 0), (2, -1)]:
			bg.set(bx + dx, by + dy, "#41506a")
		bg.set(bx, by + 1, "#41506a")


def palm(cv: Cv, x: int, base: int, height: int, lean: float, pal, R, fronds: int = 7, size: int = 9) -> None:
	trunk, trunk_dk, crown, crown_hi, crown_dk = (C(pal[k]) for k in ("trunk", "trunk_dk", "crown", "hi", "dk"))
	tx = x
	for i in range(height):
		t = i / max(1, height)
		tx = x + lean * t * t * height / 4.0
		cv.set(tx, base - i, trunk if i % 4 else trunk_dk)
		if height > 26:
			cv.set(tx + 1, base - i, trunk_dk)
	cx, cy = tx, base - height
	for k in range(fronds):
		ang = math.pi * (0.1 + 0.8 * k / (fronds - 1)) + R.uniform(-0.12, 0.12)
		dirx = -math.cos(ang)
		ln = size + R.randint(-2, 2)
		for s in range(1, ln + 1):
			fx = cx + dirx * s
			fy = cy - math.sin(ang) * s * 0.55 + (s * s) / (ln * 1.1)
			cv.set(fx, fy, crown_hi if (s < ln * 0.5 and k % 2 == 0) else crown)
			if s > 2 and s % 2 == 0:
				cv.set(fx, fy + 1, crown_dk)
				if s > ln * 0.5:
					cv.set(fx, fy + 2, crown_dk)
	for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1)]:
		cv.set(cx + dx, cy + dy, crown_dk)
	cv.set(cx - 1, cy + 1, "#7a5a3a")
	cv.set(cx + 1, cy + 1, "#6a4a30")


def far_bank(bg: Cv) -> None:
	R = random.Random(11)
	# lớp xa nhất: rặng cây mờ xanh lam
	far = new(W, H)
	for x in range(W):
		top = 70 + per(x, W, [(2.2, 9, 0.3), (1.4, 23, 1.1), (0.8, 41, 2.0)])
		for y in range(int(top), 90):
			n = vnoise(x, y * 1.5, 6, W, 5)
			c = "#a9c7b6" if (y - top) < 1.2 and n > 0.4 else ("#9bbdab" if n > 0.38 else "#93b5a4")
			far.set(x, y, c)
	for x, hgt, ln in [(34, 26, 0.5), (58, 32, -0.6), (124, 22, 0.4), (170, 28, -0.4), (204, 30, 0.6), (236, 24, 0)]:
		palm(far, x, 74, hgt, ln, dict(trunk="#93b3a3", trunk_dk="#89aa9a", crown="#8eb09f", hi="#a3c2b1",
			dk="#86a797"), R, 6, 7)
	# nhà sàn xa
	for hx0, w in [(92, 18), (148, 14)]:
		far.rect(hx0, 74, w, 6, "#b9c9b8")
		far.rect(hx0, 74, w, 1, "#c7d3c1")
		for k in range(5):
			far.hline(hx0 - 2 + k, 73 - k, w + 4 - 2 * k, "#b79c8e" if k else "#a88e83")
		for px_ in range(hx0, hx0 + w, 4):
			far.vline(px_, 80, 4, "#8eac9c")
		far.rect(hx0 + 4, 76, 2, 2, "#7f9a8c")
	comp(bg, far)
	# lớp gần hơn: bụi cây, tre, dừa xanh đậm có khối
	mid = new(W, H)
	blobs = []
	x = -4
	while x < W + 4:
		r = R.randint(5, 9)
		blobs.append((x, 82 - R.randint(0, 5), r))
		x += R.randint(6, 11)
	for bx, by, r in blobs:
		disc(mid, bx, by, r, r * 0.8, lambda xx, yy, dx, dy: (
			"#88b072" if dx * -0.6 + dy * -0.8 > 0.55 else ("#5e8a5e" if dx * -0.6 + dy * -0.8 < -0.35 else
				("#729c66" if vnoise(xx, yy, 4, W, 3) > 0.45 else "#6a955f"))))
	for x in range(W):
		for y in range(84, 90):
			mid.set(x, y, "#5e8a5e" if (x + y) % 5 else "#557f57")
	for x, hgt, ln in [(14, 40, 0.8), (76, 46, -0.9), (112, 36, 0.5), (160, 42, -0.5), (186, 34, 0.9), (222, 38, -0.3)]:
		palm(mid, x, 86, hgt, ln, dict(trunk="#8a7a5e", trunk_dk="#6e604a", crown="#4f8a4e", hi="#74ab5f",
			dk="#3e6e44"), R, 8, 11)
	# bụi tre
	for k in range(-4, 5):
		h = 30 - abs(k) * 3
		top_x = 134 + k * 2 + int(k * 0.8)
		mid.line(134 + k, 86, top_x, 86 - h, "#5f8a4c" if k % 2 else "#6f9a52")
		for j in range(4, h, 5):
			mid.set(134 + k + (top_x - 134 - k) * j / h, 86 - j, "#94b866")
	for k in range(14):
		ang = R.uniform(0, math.pi)
		ox, oy = 134 + math.cos(ang) * R.randint(3, 10), 58 + R.randint(0, 14)
		mid.line(ox, oy, ox + R.choice([-3, 3]), oy + 1, "#4e7e44")
	comp(bg, mid)


def meadow(bg: Cv) -> None:
	R = random.Random(21)
	g = dict(hl="#a3cf68", lt="#8cbf5a", base="#79ad4c", alt="#73a648", dk="#5f923f", deep="#4d7c37")
	for y in range(88, 99):
		for x in range(W):
			n = vnoise(x, (y - 88) * 3, 9, W, 41)
			if y == 88:
				c = g["dk"]
			elif n > 0.67:
				c = g["lt"]
			elif n < 0.3:
				c = g["dk"]
			else:
				c = g["base"] if (x * 3 + y) % 7 else g["alt"]
			bg.set(x, y, c)
	# lối mòn
	for x in range(W):
		py = 93 + int(round(per(x, W, [(1.2, 2, 0.3), (0.6, 5, 1.0)])))
		if 60 < x < 240:
			bg.set(x, py, "#b49a68")
			if h2(x, 1, 3) > 0.4:
				bg.set(x, py + 1, "#9c8458")
	for _ in range(80):
		x, y = R.randrange(W), R.randint(90, 97)
		bg.set(x, y, g["deep"])
		bg.set(x, y - 1, g["hl"])
	for _ in range(16):
		x, y = R.randrange(60, 240), R.randint(90, 97)
		bg.set(x, y, R.choice(["#f6e05a", "#ffffff", "#f3a0c4"]))
	# trâu + cò nhỏ xíu ngoài đồng
	b = [".kkk.......", "kkkkkkkkk..", "kkkkkkkkkkk", ".kkkkkkkk.k", ".k.k..k.k..", ".k.k..k.k.."]
	for j, row in enumerate(b):
		for i, ch in enumerate(row):
			if ch == "k":
				bg.set(168 + i, 87 + j, "#4d4a52" if j > 0 else "#615d66")
	bg.set(170, 86, "#d8d2c0")
	bg.set(168, 86, "#d8d2c0")
	for ex, ey in [(186, 92), (98, 94)]:
		bg.set(ex, ey, "#f8f6ee")
		bg.set(ex + 1, ey, "#f8f6ee")
		bg.set(ex + 1, ey - 1, "#f8f6ee")
		bg.set(ex + 2, ey - 2, "#f8f6ee")
		bg.set(ex + 3, ey - 2, "#e0a040")
		bg.set(ex, ey + 1, "#c8c4b8")
		bg.set(ex, ey + 2, "#6a6460")
	# mép bùn chạm nước
	for x in range(W):
		lip = 99 + int(round(per(x, W, [(0.7, 6, 0.4), (0.5, 17, 2.0)])))
		bg.set(x, lip - 1, g["deep"])
		for y in range(lip, WATER_Y):
			c = "#8a6a48" if y == lip else ("#6f523a" if y < WATER_Y - 2 else "#57412f")
			if h2(x, y, 4) > 0.86:
				c = "#a2805a"
			bg.set(x, y, c)
		if h2(x, 9, 6) > 0.8:
			bg.set(x, WATER_Y - 1, "#9cc4c0")


def reeds(bg: Cv, x: int, base: int, R, n: int = 7) -> None:
	for k in range(n):
		bx = x + k * 2 - n + R.randint(-1, 1)
		hgt = R.randint(6, 13)
		lean = R.choice([-1, 0, 0, 1])
		col = R.choice(["#7f9a46", "#6b883a", "#93ad52", "#5e7c36"])
		bg.line(bx, base, bx + lean, base - hgt, col)
		if R.random() < 0.5:
			bg.set(bx + lean, base - hgt - 1, "#8a5a3a")
			bg.set(bx + lean, base - hgt - 2, "#8a5a3a")
			bg.set(bx + lean, base - hgt, "#6a4430")


# ---------------------------------------------------------------------------- dưới nước

def underwater(bg: Cv) -> None:
	band(bg, 0, W, WATER, rows=3)
	R = random.Random(31)
	# hàng sáng ngay dưới mặt nước (mặt nước nhìn từ dưới lên)
	for x in range(W):
		bg.set(x, WATER_Y, "#8ccbc6")
		if h2(x, 0, 2) > 0.35:
			bg.set(x, WATER_Y + 1, "#80c4c1")
	# dốc đáy xa phía sau (mờ)
	for x in range(W):
		top = 182 + per(x, W, [(3.0, 2, 0.5), (1.6, 5, 1.2), (0.8, 11, 0.2)])
		for y in range(int(top), H):
			c = mix(water_at(y), "#3b4c48", 0.22 + 0.1 * (y - top) / 30)
			if int(top) == y:
				c = mix(water_at(y), "#5d7a6c", 0.25)
			bg.set(x, y, c)
	# rong xa (bóng mờ)
	for _ in range(34):
		x = R.randrange(60, W)
		base = 196
		hgt = R.randint(10, 26)
		ph = R.uniform(0, 6)
		for k in range(hgt):
			sx = x + math.sin(k * 0.35 + ph) * 1.6
			bg.set(sx, base - k, mix(water_at(base - k), "#2c5a52", 0.35))
	# hạt lơ lửng
	for _ in range(150):
		x, y = R.randrange(60, W), R.randint(WATER_Y + 3, 196)
		bg.set(x, y, mix(water_at(y), "#d8f0e8", 0.35 if y < 150 else 0.22))
	# bọt khí nổi lên
	for bx in [92, 176, 268, 330]:
		y = R.randint(150, 185)
		for k in range(5):
			yy = y - k * R.randint(7, 11)
			if yy < WATER_Y + 4:
				break
			xx = bx + R.choice([-1, 0, 1])
			if k % 2:
				bg.set(xx, yy, mix(water_at(yy), "#e8fbf6", 0.6))
			else:
				for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
					bg.set(xx + dx, yy + dy, mix(water_at(yy), "#d8f2ee", 0.55))
				bg.set(xx - 1, yy - 1, "#f4fffb")


def mud_bottom(bg: Cv) -> None:
	R = random.Random(41)
	for x in range(W):
		top = mud_top(x)
		for y in range(top, H):
			n = vnoise(x, y * 2.2, 7, W, 17)
			d = y - top
			if d == 0:
				c = MUD["hi"]
			elif d == 1:
				c = MUD["base"] if n > 0.4 else MUD["hi"]
			elif n > 0.66:
				c = MUD["hi"]
			elif n < 0.32:
				c = MUD["dk"]
			else:
				c = MUD["base"]
			if d > 9:
				c = tone(c, -1)
			if h2(x, y, 5) > 0.93:
				c = "#8a8264"
			bg.set(x, y, under(c, y, -0.3))
		# viền tối ngay trên mặt bùn (bóng nước đục đọng)
		bg.set(x, top - 1, mix(water_at(top - 1), MUD["deep"], 0.35))
	# đá cuội
	for _ in range(16):
		x = R.randrange(64, W - 4)
		w, h = R.randint(3, 7), R.randint(2, 4)
		y = mud_top(x) - h // 2 + 1
		disc(bg, x, y, w / 2, h / 2, lambda xx, yy, dx, dy: under(
			"#a9b2a6" if dx + dy < -0.7 else ("#59635e" if dx + dy > 0.6 else "#808a80"), yy, -0.15))
	# ốc + vỏ hến
	for _ in range(10):
		x = R.randrange(64, W - 3)
		y = mud_top(x)
		bg.set(x, y - 1, under("#d8c49a", y))
		bg.set(x + 1, y - 1, under("#b89a6a", y))
		bg.set(x + 1, y - 2, under("#e6d6b0", y))
	# cành cây chìm
	pts = [(150, 207), (162, 204), (176, 205), (188, 202)]
	for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
		bg.line(x0, y0, x1, y1, under("#6a4a34", y0, -0.1))
		bg.line(x0, y0 + 1, x1, y1 + 1, under("#4a3428", y0, -0.1))
	bg.line(176, 205, 180, 199, under("#6a4a34", 200, -0.1))
	# lu sành chìm nửa (dưới gầm chòi)
	def pot(xx, yy, dx, dy):
		if dy < -0.75:
			return under("#3a2a24", yy, -0.1)
		c = "#b56a46" if dx < -0.3 else ("#7a4232" if dx > 0.45 else "#9a573c")
		if abs(dy + 0.35) < 0.1:
			c = "#c8845a"
		return under(c, yy, -0.15)
	disc(bg, 306, 205, 8, 7, pot)
	for x in range(296, 318):
		for y in range(mud_top(x), mud_top(x) + 2):
			bg.set(x, y + 4, under(MUD["base"], y))


def weeds(cv: Cv, R, xs, base_fn, cols, hrange=(8, 24), tint: float = -0.25) -> None:
	"""Khóm rong: mỗi lá là một dải cong 1 px, có lá con hai bên, ngọn sáng."""
	for x in xs:
		n = R.randint(3, 5)
		for k in range(n):
			bx = x + k * 2 - n + R.randint(-1, 1)
			base = base_fn(bx) + 1
			hgt = R.randint(*hrange)
			ph = R.uniform(0, 6)
			col = cols[k % 2]
			for j in range(hgt):
				sx = bx + math.sin(j * 0.28 + ph) * (0.6 + j * 0.07)
				c = col if j < hgt - 3 else cols[2]
				if j < 2:
					c = tone(col, -1)
				cv.set(sx, base - j, under(c, base - j, tint))
				if j % 3 == 1 and 2 < j < hgt - 1:
					side = 1 if (j // 3 + k) % 2 else -1
					cv.set(sx + side, base - j - 1, under(cols[2] if j > hgt * 0.5 else col, base - j, tint))


# ---------------------------------------------------------------------------- chòi, cọc, sàn

STILTS_HUT = [236, 262, 292, 322, 352, 378]
STILTS_BRIDGE = [150, 182, 210]


def stilt(cv: Cv, x: int, w: int, top: int) -> None:
	bot = mud_top(x + w // 2) + 3
	for y in range(top, bot):
		for i in range(w):
			if i == 0:
				c = WOOD["lt"]
			elif i == w - 1:
				c = WOOD["deep"]
			else:
				c = WOOD["base"] if h2(x + i, y // 3, 7) > 0.25 else WOOD["dk"]
			if WATER_Y - 6 <= y < WATER_Y:
				c = tone(c, -1.5)                         # vệt ướt
			if WATER_Y - 2 <= y < WATER_Y + 7 and h2(x + i, y, 3) > 0.45:
				c = "#4f7a3c" if h2(x + i, y, 9) > 0.5 else "#6a9a48"   # rêu
			if y >= WATER_Y:
				c = under(c, y, -0.22)
			cv.set(x + i, y, c)
	# lớp hà / bùn bám chân cọc
	for y in range(bot - 7, bot):
		for i in range(w):
			if h2(x + i, y, 13) > 0.5:
				cv.set(x + i, y, under("#6a6a50", y, -0.22))


def hut_underside(bg: Cv) -> None:
	# bóng sàn chòi đổ xuống mặt nước (AO) – đậm sát mặt nước, nhạt dần theo độ sâu
	for x in range(142, W):
		hut = x >= 232
		depth = 52 if hut else 16
		edge = min(1.0, (x - (232 if hut else 142)) / 10.0)
		for y in range(WATER_Y, WATER_Y + depth):
			t = (1.0 - (y - WATER_Y) / depth) * (0.38 if hut else 0.16) * edge
			if t <= 0.02:
				continue
			q = round(t * 8) / 8.0
			c = bg.get(x, y)
			bg.set(x, y, mix(c, "#1c3650", q))
	# bóng dưới sàn phần trên mặt nước
	for x in range(142, W):
		for y in range(82, WATER_Y):
			c = bg.get(x, y)
			t = 0.5 if y < 86 else (0.32 if y < 92 else 0.18)
			if x >= 232:
				t += 0.1
			bg.set(x, y, mix(c, "#2a2c44", t))


def deck(cv: Cv) -> None:
	x0, x1 = 142, W
	# mặt ván nhìn hơi từ trên (72..75)
	plank = 0
	x = x0
	while x < x1:
		w = 7 + int(h2(plank, 0, 3) * 4)
		base = [WOOD["lt"], WOOD["base"], "#9a6842"][plank % 3]
		for xx in range(x, min(x1, x + w)):
			for y in range(DECK_TOP, BEAM_Y):
				c = base
				if y == DECK_TOP:
					c = tone(base, 1.5)
				elif h2(xx, y, 11) > 0.84:
					c = tone(base, -1)
				if xx == x:
					c = WOOD["deep"]
				cv.set(xx, y, c)
		cv.set(x + w // 2, DECK_TOP + 2, "#5a3a28")
		x += w
		plank += 1
	# dầm mặt trước 76..81
	for xx in range(x0, x1):
		for y in range(BEAM_Y, BEAM_Y + 6):
			if y == BEAM_Y:
				c = WOOD["deep"]
			elif y == BEAM_Y + 1:
				c = WOOD["hi"]
			elif y == BEAM_Y + 5:
				c = WOOD["deep"]
			else:
				g = vnoise(xx * 0.4, y * 3, 3, W, 8)
				c = WOOD["lt"] if g > 0.62 else (WOOD["dk"] if g < 0.3 else WOOD["base"])
			cv.set(xx, y, c)
		if xx in [s + 1 for s in STILTS_HUT + STILTS_BRIDGE]:
			cv.set(xx, BEAM_Y + 3, "#3a2a24")
			cv.set(xx + 1, BEAM_Y + 3, "#d8c0a0")


def bracing(cv: Cv) -> None:
	pairs = [(236, 262), (292, 322), (352, 378)]
	for a, b in pairs:
		for (sx, sy, ex, ey) in [(a + 2, 83, b + 1, 99), (b + 1, 83, a + 2, 99)]:
			cv.line(sx, sy, ex, ey, WOOD["dk"])
			cv.line(sx, sy + 1, ex, ey + 1, WOOD["deep"])
	for a, b in [(150, 182), (182, 210), (210, 236), (262, 292), (322, 352)]:
		cv.hline(a + 2, 90, b - a, WOOD["dk"])
		cv.hline(a + 2, 91, b - a, WOOD["deep"])
	# dây buộc
	for s in STILTS_HUT + STILTS_BRIDGE:
		for y in (89, 90, 91):
			cv.set(s, y, "#c8b080")
			cv.set(s + 2, y, "#a89060")


def railing(cv: Cv) -> None:
	for x in range(146, 238, 12):
		for y in range(60, DECK_TOP):
			cv.set(x, y, WOOD["lt"])
			cv.set(x + 1, y, WOOD["dk"])
	for x in range(144, 240):
		cv.set(x, 58, WOOD["hi"])
		cv.set(x, 59, WOOD["lt"])
		cv.set(x, 60, WOOD["dk"])
		if x % 24 < 23:
			cv.set(x, 66, WOOD["base"] if x % 9 else WOOD["dk"])
	# thanh chéo giữa các trụ
	for x in range(146, 226, 24):
		cv.line(x + 2, 61, x + 12, 71, WOOD["dk"])


def bamboo_post(cv: Cv) -> None:
	b = dict(hi="#e8d48a", lt="#cdb86a", base="#b09c50", dk="#86763a", node="#6e6030")
	for y in range(20, DECK_TOP):
		for i, c in enumerate([b["hi"], b["lt"], b["base"], b["base"], b["dk"]]):
			cv.set(195 + i, y, c)
		if (y - 20) % 9 == 0:
			for i in range(5):
				cv.set(195 + i, y, b["node"])
			cv.set(194, y, b["dk"])
			cv.set(200, y, b["dk"])
	for i in range(5):
		cv.set(195 + i, 19, "#f2e4b0" if 0 < i < 4 else b["dk"])
	# chân chống chữ A
	for (sx, ex) in [(184, 197), (212, 198)]:
		cv.line(sx, DECK_TOP - 1, ex, 34, b["base"])
		cv.line(sx + 1, DECK_TOP - 1, ex + 1, 34, b["dk"])
	# dây buộc
	for y in range(33, 37):
		cv.hline(194, y, 7, "#d8c08a" if y % 2 else "#a8905a")
	for y in range(44, 47):
		cv.hline(194, y, 7, "#d8c08a" if y % 2 else "#a8905a")


def hut_wall(cv: Cv) -> None:
	x = HUT_X
	k = 0
	while x < W:
		w = 6 + int(h2(k, 2, 5) * 3)
		base = ["#9a6a42", "#a6744a", "#8e6240", "#9e6e46"][k % 4]
		for xx in range(x, min(W, x + w)):
			for y in range(ROOF_EAVE, DECK_TOP):
				g = vnoise(xx * 3, y * 0.35, 3, W, 61 + k)
				c = base
				if g > 0.7:
					c = tone(base, 1)
				elif g < 0.25:
					c = tone(base, -1)
				if xx == x:
					c = "#4e3226"
				elif xx == x + 1:
					c = tone(base, 1.2)
				elif xx == x + w - 1:
					c = tone(base, -1.4)
				cv.set(xx, y, c)
		for ny in (42, 66):
			cv.set(x + w // 2, ny, "#e0c8a0")
			cv.set(x + w // 2, ny + 1, "#5a3a2a")
		# mắt gỗ
		if h2(k, 4, 1) > 0.6:
			ky = 46 + int(h2(k, 5, 1) * 16)
			cv.set(x + 3, ky, "#5e3c2a")
			cv.set(x + 3, ky + 1, tone(base, -2))
		x += w
		k += 1
	# ván chân tường ngang
	for xx in range(HUT_X, W):
		cv.set(xx, 67, "#5a3a28")
		for y in range(68, DECK_TOP):
			cv.set(xx, y, "#7e5234" if y < 70 else "#6a442c")
	# bóng mái hắt xuống tường (AO, pha điểm)
	for xx in range(HUT_X, W):
		for y in range(ROOF_EAVE, ROOF_EAVE + 6):
			t = 1.0 - (y - ROOF_EAVE) / 6.0
			c = cv.get(xx, y)
			cv.set(xx, y, mix(c, "#2a1e30", 0.55 * t) if dith(xx, y, 0.75) or t > 0.6 else c)
	# cạnh tường trái tối
	for y in range(ROOF_EAVE, DECK_TOP):
		cv.set(HUT_X, y, "#3e2822")
		cv.set(HUT_X + 1, y, "#6a442e")


def window(cv: Cv) -> None:
	x0, y0, x1, y1 = 258, 44, 288, 62
	for y in range(y0, y1):
		for x in range(x0, x1):
			t = (y - y0) / (y1 - y0)
			c = "#2e1e22" if t < 0.6 else ("#3a2622" if t < 0.85 else "#4a3026")
			if t >= 0.55 and dith(x, y, (t - 0.55) * 3):
				c = "#3a2622"
			cv.set(x, y, c)
	# bóng đồ trong nhà: ấm nước + chén trên bàn
	cv.rect(264, 58, 10, 1, "#5a3a2c")
	cv.rect(266, 55, 4, 3, "#4e4a52")
	cv.set(270, 56, "#4e4a52")
	cv.set(267, 54, "#6a6670")
	cv.rect(276, 56, 2, 2, "#8a7e70")
	# khung + chấn song
	for x in range(x0 - 1, x1 + 1):
		cv.set(x, y0 - 1, WOOD["hi"])
		cv.set(x, y0 - 2, WOOD["dk"])
		cv.set(x, y1, WOOD["lt"])
		cv.set(x, y1 + 1, WOOD["hi"])
		cv.set(x, y1 + 2, WOOD["deep"])
	for y in range(y0 - 1, y1 + 1):
		cv.set(x0 - 1, y, WOOD["lt"])
		cv.set(x1, y, WOOD["dk"])
	for bx in range(x0 + 4, x1 - 1, 5):
		for y in range(y0, y1):
			cv.set(bx, y, WOOD["lt"])
			cv.set(bx + 1, y, WOOD["dk"])
	# cánh cửa sổ mở chống lên (phía trên, chống bằng cây)
	for y in range(36, 43):
		w = 32
		for x in range(x0 - 2, x0 - 2 + w + 2):
			c = WOOD["base"] if (x - x0) % 6 else WOOD["dk"]
			if y == 36:
				c = WOOD["hi"]
			if y == 42:
				c = WOOD["deep"]
			cv.set(x, y, c)
	cv.line(284, 43, 286, 50, "#c8a870")
	# chậu cây trên bậu
	cv.rect(278, 59, 6, 3, "#b8603e")
	cv.hline(278, 59, 6, "#d8805a")
	for (dx, dy, c) in [(0, -1, LEAF["lt"]), (1, -2, LEAF["hi"]), (2, -3, LEAF["lt"]), (3, -2, LEAF["base"]),
		(4, -1, LEAF["dk"]), (2, -1, LEAF["base"]), (5, -2, LEAF["lt"]), (1, -4, LEAF["hi"])]:
		cv.set(279 + dx, 59 + dy, c)
	cv.set(281, 54, "#f06a6a")


def door(cv: Cv) -> None:
	x0, x1, y0 = 318, 340, 40
	for y in range(y0, DECK_TOP):
		for x in range(x0, x1):
			t = (y - y0) / (DECK_TOP - y0)
			c = "#2a1a1e" if t < 0.55 else ("#36221f" if t < 0.82 else "#4a2e24")
			if 0.5 <= t < 0.6 and dith(x, y, 0.5):
				c = "#36221f"
			cv.set(x, y, c)
	# cánh cửa mở vào trong (dải sáng bên trái)
	for y in range(y0 + 1, DECK_TOP):
		cv.set(x0, y, WOOD["lt"])
		cv.set(x0 + 1, y, WOOD["base"])
		cv.set(x0 + 2, y, WOOD["dk"])
		cv.set(x0 + 3, y, WOOD["dk"] if y % 9 else WOOD["deep"])
	# trong nhà: võng + đèn dầu nhỏ
	cv.line(324, 50, 338, 56, "#6a4e5a")
	cv.line(324, 51, 338, 57, "#584250")
	for x in range(326, 337):
		cv.set(x, 53 + (x - 326) // 3 + (1 if 329 < x < 334 else 0), "#8a5a6a")
	cv.vline(333, 41, 3, "#8a7a6a")
	cv.rect(332, 44, 3, 3, "#f8c860")
	cv.set(333, 45, "#fff0b0")
	cv.set(332, 47, "#8a6a40")
	cv.set(334, 47, "#8a6a40")
	# khung cửa
	for y in range(y0 - 2, DECK_TOP):
		cv.set(x0 - 1, y, WOOD["hi"])
		cv.set(x0 - 2, y, WOOD["deep"])
		cv.set(x1, y, WOOD["dk"])
		cv.set(x1 + 1, y, WOOD["deep"])
	for x in range(x0 - 2, x1 + 2):
		cv.set(x, y0 - 1, WOOD["hi"])
		cv.set(x, y0 - 2, WOOD["deep"])
	# câu đối / lịch treo cạnh cửa
	cv.rect(343, 44, 5, 8, "#d84a3a")
	cv.rect(344, 45, 3, 6, "#f0d070")
	cv.hline(343, 44, 5, "#f07a5a")
	cv.set(345, 43, "#6a4a3a")


def hut_props(cv: Cv) -> None:
	# nia tre tròn dựng nghiêng vách
	def nia(xx, yy, dx, dy):
		r = dx * dx + dy * dy
		if r > 0.78:
			return "#8e6a3a" if dx > 0 else "#d8b46e"
		wv = ((xx + yy) // 2 + (xx - yy) // 2) % 2
		c = "#c8a05a" if wv else "#b08a4a"
		if dx + dy > 0.6:
			c = tone(c, -1)
		return c
	disc(cv, 352, 61, 6, 10, nia)
	cv.vline(352, 52, 18, "#a07a42")
	# nón lá treo vách
	for k in range(5):
		cv.hline(250 - k, 41 + k, 2 * k + 1, "#e8d49a" if k < 2 else ("#d4bc80" if k < 4 else "#b49a62"))
	cv.hline(245, 46, 11, "#8a7046")
	cv.set(250, 40, "#6a4a30")
	# xô nhựa đỏ + gáo
	for y in range(63, DECK_TOP):
		w = 5 if y > 64 else 6
		for x in range(364 - w, 364 + w):
			c = "#d24a36" if x < 362 else ("#b03a30" if x < 366 else "#8e2e2e")
			if y in (63, 64):
				c = "#f0705a" if y == 63 else "#9a2a28"
			cv.set(x, y, c)
	cv.hline(359, 66, 10, "#e85a42")
	cv.line(360, 61, 368, 61, "#3a3a46")
	cv.set(359, 62, "#3a3a46")
	cv.set(369, 62, "#3a3a46")
	# bao cám chất góc
	for (bx, by, w, h) in [(370, 62, 13, 10), (372, 54, 11, 8)]:
		for y in range(by, by + h):
			for x in range(bx, bx + w):
				c = "#e8e2d0" if (x + y) % 2 else "#d8d0bc"
				if x == bx + w - 1 or y == by + h - 1:
					c = "#a8a094"
				if y == by:
					c = "#f6f2e6"
				cv.set(x, y, c)
		cv.rect(bx + 3, by + 3, w - 6, 3, "#3a7ac0")
		cv.hline(bx + 4, by + 4, w - 8, "#e0b040")
		cv.set(bx, by, "#b8b0a0")
		cv.set(bx + w - 1, by, "#b8b0a0")
	# lưới phơi trên lan can + giỏ cá
	for x in range(150, 186):
		sag = int(round(math.sin((x - 150) / 36 * math.pi) * 5))
		for y in range(60, 62 + sag):
			if (x + y) % 3 == 0 or y == 61 + sag:
				cv.set(x, y, "#d8d4c4" if y < 61 + sag else "#b8b4a4")
	for x in range(150, 186, 6):
		cv.set(x, 62 + int(round(math.sin((x - 150) / 36 * math.pi) * 5)), "#e8803a")


def roof(cv: Cv) -> None:
	R = random.Random(71)
	top = 3
	left_bot, left_top = 226, 262
	rows = list(range(top + 2, ROOF_EAVE, 6))

	def slope_x(y):
		return left_bot + (left_top - left_bot) * (ROOF_EAVE - y) / (ROOF_EAVE - top)

	for y in range(top, ROOF_EAVE + 1):
		for x in range(int(slope_x(y)), W):
			# hàng lá: vị trí trong hàng
			ry = (y - top - 2) % 6
			strand = h2(x, (y - top - 2) // 6, 5)
			ln = 4 + int(strand * 3)
			fringe = ry >= ln
			c = THATCH["base"]
			if ry == 0:
				c = THATCH["hi"]
			elif ry == 1:
				c = THATCH["lt"]
			elif fringe:
				c = THATCH["deep"] if ry == 5 else THATCH["dk"]
			elif (x + ry * 2) % 4 == 0:
				c = THATCH["dk"]
			elif (x * 7 + y) % 11 == 0:
				c = THATCH["lt"]
			cv.set(x, y, c)
	# mép hàng lá lởm chởm
	for ry in rows:
		for x in range(int(slope_x(ry)), W):
			if h2(x, ry, 9) > 0.55:
				cv.set(x, ry + 4, THATCH["base"])
				cv.set(x, ry + 5, THATCH["dk"])
	# nóc
	for x in range(left_top - 2, W):
		for y in range(1, top + 2):
			c = "#7a5636" if y == top + 1 else ("#9a7044" if y == top else "#b88a52")
			cv.set(x, y, c)
		if (x - left_top) % 14 < 2:
			cv.set(x, top, "#5a3e2a")
			cv.set(x, top + 1, "#5a3e2a")
	# diềm gỗ mép nghiêng bên trái
	for y in range(top, ROOF_EAVE + 1):
		sx = int(slope_x(y))
		cv.set(sx, y, WOOD["dk"])
		cv.set(sx + 1, y, WOOD["lt"])
		cv.set(sx + 2, y, tone(THATCH["base"], -1))
	# mép mái dưới
	for x in range(left_bot - 2, W):
		for y in range(ROOF_EAVE - 1, ROOF_EAVE + 2):
			fr = h2(x, 0, 21) > 0.5
			c = THATCH["dk"] if y == ROOF_EAVE - 1 else (THATCH["deep"] if (y == ROOF_EAVE or fr) else None)
			if c:
				cv.set(x, y, c)
	# chùm lá rủ ở mép
	for x in range(left_bot, W, 3):
		if h2(x, 2, 4) > 0.45:
			cv.set(x, ROOF_EAVE + 2, THATCH["deep"])
	# tấm tôn vá + cục đá đè
	for y in range(15, 23):
		for x in range(318, 336):
			if y >= 15 + (x - 318) // 9:
				cv.set(x, y, "#9aa6b0" if (x - 318) % 3 else "#7a8692")
	cv.hline(318, 15, 18, "#c8d0d8")
	disc(cv, 327, 14, 3, 2, lambda xx, yy, dx, dy: "#a8a8a0" if dy < 0 else "#76767a")


def left_bank(bg: Cv) -> None:
	R = random.Random(81)
	bank = new(W, H)
	soil_top = 89

	def soil(x, y):
		d = y - soil_top
		n = vnoise(x * 1.3, y, 5, W, 33)
		strata = per(x, 384, [(1.2, 5, 0.3)]) * 0.6
		yy = y + strata
		if yy < 102:
			c = "#5e4232" if n > 0.4 else "#4e3628"
			if n > 0.75:
				c = "#6e4e38"
		elif yy < 138:
			c = "#86634a" if n > 0.42 else "#76563f"
			if n > 0.76:
				c = "#9a7656"
		elif yy < 174:
			c = "#7a6450" if n > 0.4 else "#6a5646"
			if n > 0.78:
				c = "#8a7660"
		else:
			c = "#5e5650" if n > 0.4 else "#4e4844"
		if int(yy) % 13 == 0 and n > 0.55 and h2(x // 3, int(yy), 2) > 0.4:
			c = tone(c, -0.8)
		if y >= WATER_Y:
			c = tone(c, -0.8)
		return c

	for y in range(soil_top - 3, H):
		edge = bank_edge(y)
		for x in range(0, int(edge) + 1):
			c = soil(x, y)
			if x >= int(edge) - 1 and y > soil_top + 4:
				c = tone(c, -1.6)
			bank.set(x, y, c)
	# cỏ trên mặt bờ
	for x in range(0, int(bank_edge(soil_top)) + 2):
		gtop = soil_top - 3 + int(round(per(x, 384, [(0.8, 19, 0.2)])))
		for y in range(gtop, soil_top + 2):
			n = vnoise(x, y * 2, 4, W, 7)
			c = LEAF["lt"] if n > 0.6 else (LEAF["base"] if n > 0.3 else LEAF["dk"])
			if y == gtop:
				c = LEAF["hi"]
			if y == soil_top + 1:
				c = LEAF["deep"]
			bank.set(x, y, c)
	# rễ cây
	for _ in range(9):
		x, y = R.randint(2, 40), R.randint(soil_top + 3, 130)
		for k in range(R.randint(5, 10)):
			nx, ny = x + R.choice([-1, 0, 1]), y + 1
			if nx > bank_edge(ny) - 2:
				break
			bank.set(nx, ny, "#4a3022" if k % 3 else "#c8a478")
			x, y = nx, ny
	# đá trong vách
	for _ in range(13):
		y = R.randint(soil_top + 6, H - 6)
		x = R.randint(2, int(bank_edge(y)) - 6)
		w, h = R.randint(3, 6), R.randint(2, 4)
		disc(bank, x, y, w / 2, h / 2, lambda xx, yy, dx, dy: (
			"#c2bcae" if dx + dy < -0.6 else ("#6e685e" if dx + dy > 0.5 else "#9a9488")))
	# vỏ ốc hoá thạch + hang cua sát mặt nước
	for (sx, sy) in [(18, 150), (34, 182), (8, 120)]:
		bank.set(sx, sy, "#e6d8b8")
		bank.set(sx + 1, sy, "#c8b48a")
		bank.set(sx, sy + 1, "#c8b48a")
	disc(bank, 50, 112, 3, 2, "#2e2220")
	disc(bank, 50, 111, 2, 1, "#3e2c26")
	# cua nhỏ đang bò trên vách
	crab = [".r.r.", "rrrrr", "r.r.r"]
	for j, row in enumerate(crab):
		for i, ch in enumerate(row):
			if ch == "r":
				bank.set(52 + i, 98 + j, "#c84a32" if j == 1 else "#9a3428")
	bank.set(53, 97, "#2a1a1a")
	bank.set(55, 97, "#2a1a1a")
	outline(bank, col="#3a2a2c")
	comp(bg, bank)
	# dốc bùn chân bờ nối với đáy ao
	tal = new(W, H)
	for x in range(36, 84):
		top = 186 + (x - 44) * 0.55 + per(x, 384, [(1.2, 23, 0.5)])
		top = max(top, 186 if x < 44 else top)
		for y in range(int(top), H):
			if (y < mud_top(x) - 1 and x > 70) or x < bank_edge(y) - 3:
				continue
			n = vnoise(x, y * 2, 5, W, 29)
			c = MUD["hi"] if y == int(top) else (MUD["base"] if n > 0.4 else MUD["dk"])
			tal.set(x, y, under(c, y, -0.3))
	comp(bg, tal)
	# rễ cây thòng xuống nước ở chỗ khoét
	for rx in (59, 61, 63):
		for j in range(R.randint(7, 13)):
			yy = WATER_Y - 2 + j
			bg.set(rx + int(math.sin(j * 0.6 + rx) * 0.9), yy, under("#5a4030", yy, -0.25) if j % 4 else under("#c8a478", yy, -0.3))
	# mép vách ướt sáng dưới mặt nước
	for y in range(WATER_Y, H):
		e = int(bank_edge(y))
		if h2(e, y, 3) > 0.5:
			bg.set(e - 1, y, "#8a7a64")
	# cỏ rủ mép bờ
	for x in range(36, 60):
		if x > bank_edge(soil_top) + 3:
			break
		if h2(x, 1, 8) > 0.35:
			ln = 2 + int(h2(x, 2, 8) * 6)
			yy = soil_top - 1
			for k in range(ln):
				bg.set(x + (k // 3), yy + k, LEAF["base"] if k < ln - 1 else LEAF["lt"])


def banana(cv: Cv, x: int, base: int) -> None:
	# thân giả
	for y in range(base - 40, base):
		for i, c in enumerate(["#b6c882", "#8aa65a", "#6e8a46", "#566e3a"]):
			cv.set(x + i, y, c)
		if y % 7 == 0:
			cv.set(x + 1, y, "#c8a870")
	# lá: (góc, chiều dài, rủ)
	leaves = [(-2.4, 22, 0.9), (-1.9, 20, 0.5), (-1.25, 16, 0.2), (-0.65, 21, 0.55), (-0.2, 19, 0.95), (-2.9, 15, 1.3)]
	cx, cy = x + 2, base - 40
	for k, (ang, ln, droop) in enumerate(leaves):
		dx, dy = math.cos(ang), math.sin(ang)
		pts = []
		for s in range(ln):
			t = s / ln
			px_ = cx + dx * s
			py_ = cy + dy * s + droop * s * s / ln
			pts.append((px_, py_))
		for s, (px_, py_) in enumerate(pts):
			t = s / ln
			wid = int(round(math.sin(min(1.0, t * 1.15) * math.pi) * 3.2))
			for j in range(-wid, wid + 1):
				tear = wid > 1 and h2(s, k * 7 + (1 if j > 0 else 0), 4) > 0.82 and abs(j) > 0
				if tear:
					continue
				c = LEAF["hi"] if j < -1 else (LEAF["lt"] if j < 0 else (LEAF["base"] if j < 2 else LEAF["dk"]))
				if j == 0:
					c = "#d4e898"
				if k == 5:
					c = "#c0a058" if (s + j) % 3 else "#9a7a44"   # lá khô rũ
				cv.set(px_, py_ + j, c)
	# buồng chuối + bắp chuối
	for j in range(6):
		for i in range(-2, 3):
			if abs(i) + (j % 2) < 3:
				cv.set(cx + 6 + i, cy + 6 + j, "#9cc04a" if (i + j) % 2 else "#7a9e3a")
	cv.vline(cx + 6, cy + 2, 4, "#6a8a3a")
	disc(cv, cx + 6, cy + 15, 2, 3, lambda xx, yy, dx, dy: "#b04a6a" if dx < 0.2 else "#7a2e4a")


def left_bank_props(bg: Cv) -> None:
	R = random.Random(91)
	props = new(W, H)
	banana(props, 8, 88)
	# lu nước
	disc(props, 34, 82, 7, 7, lambda xx, yy, dx, dy: (
		"#c97a4a" if dx < -0.35 and dy < 0.2 else ("#7e3e2e" if dx > 0.45 or dy > 0.6 else "#a8583a")))
	props.hline(29, 75, 11, "#5a2a22")
	props.hline(28, 76, 13, "#c86e44")
	props.hline(29, 77, 11, "#8a4630")
	props.set(31, 79, "#e8a070")
	props.set(30, 80, "#e8a070")
	props.vline(42, 76, 6, "#c8a060")
	disc(props, 42, 75, 2, 1, "#e0b870")       # gáo dừa
	# cây cọc + dây phơi đồ
	props.vline(46, 60, 29, "#8a6a44")
	props.vline(47, 60, 29, "#5e4430")
	for x in range(11, 46):
		y = 63 + int(round(math.sin((x - 11) / 35 * math.pi) * 3))
		props.set(x, y, "#d8d0b8")
	for (sx, w, h, col, hi) in [(16, 6, 8, "#3a7ac0", "#5a9ad8"), (25, 7, 6, "#e8e0c8", "#ffffff"), (35, 5, 9, "#d24a5a", "#f07080")]:
		y0 = 63 + int(round(math.sin((sx + w / 2 - 11) / 35 * math.pi) * 3)) + 1
		for y in range(y0, y0 + h):
			for x in range(sx, sx + w):
				c = col
				if x == sx:
					c = hi
				if x == sx + w - 1 or y == y0 + h - 1:
					c = tone(col, -1.5)
				props.set(x, y, c)
		props.set(sx + 1, y0 - 1, "#e8b040")
		props.set(sx + w - 2, y0 - 1, "#e8b040")
	outline(props, amt=-3.5, mix_t=0.4)
	comp(bg, props)
	# hoa dại + cỏ lau trên mặt bờ
	for _ in range(16):
		x = R.randint(1, 50)
		y = R.randint(86, 89)
		bg.set(x, y, LEAF["deep"])
		bg.set(x, y - 1, LEAF["hi"])
		bg.set(x - 1, y - 2, LEAF["lt"])
	for x, c in [(4, "#f6e05a"), (22, "#ffffff"), (27, "#f6e05a"), (45, "#f3a0c4"), (14, "#c9a0ef")]:
		bg.set(x, 85, c)
		bg.set(x + 1, 86, c)
		bg.set(x, 87, c)
		bg.set(x + 1, 88, LEAF["deep"])


def hyacinth(bg: Cv, x: int, R) -> None:
	# rễ tím rủ dưới nước
	for k in range(-3, 4, 3):
		ln = R.randint(4, 8)
		for j in range(ln):
			yy = WATER_Y + 2 + j
			if j == ln - 1 and k:
				continue
			bg.set(x + k + int(math.sin(j * 0.5 + k) * 0.8), yy, mix(bg.get(x + k, yy), "#3e3550", 0.45 - j * 0.03))
	# lá phồng
	for k in range(-5, 6):
		h = 4 - abs(k) // 2 + (1 if k % 3 == 0 else 0)
		for j in range(h):
			yy = WATER_Y - 1 - j
			c = LEAF["base"] if j < h - 1 else LEAF["hi"]
			if k > 2:
				c = LEAF["dk"] if j < h - 1 else LEAF["lt"]
			bg.set(x + k, yy, c)
	for k in range(-6, 7):
		bg.set(x + k, WATER_Y - 1, LEAF["deep"] if abs(k) > 4 else LEAF["dk"])
	# hoa
	bg.vline(x, WATER_Y - 9, 5, LEAF["dk"])
	for (dx, dy, c) in [(0, -10, "#d2c2f2"), (-1, -9, "#b39ae2"), (1, -9, "#b39ae2"), (0, -8, "#8e72c8"),
		(-1, -7, "#b39ae2"), (1, -11, "#d2c2f2"), (0, -9, "#f0d860")]:
		bg.set(x + dx, WATER_Y + dy, c)


def lotus(bg: Cv, x: int, R) -> None:
	# cuống từ đáy lên
	base = mud_top(x)
	for y in range(WATER_Y + 1, base):
		sx = x + int(round(math.sin(y * 0.08) * 2))
		bg.set(sx, y, under("#5a8a4a", y, -0.15))
	# lá sen nổi (nhìn ngang)
	for k in range(-7, 8):
		bg.set(x + k, WATER_Y - 1, "#4f9a45" if k < 3 else "#3e7a38")
		if abs(k) < 6:
			bg.set(x + k, WATER_Y - 2, "#7bc055" if k < 0 else "#5aa048")
	bg.set(x - 7, WATER_Y - 2, "#3e7a38")
	# nụ sen hồng
	bg.vline(x + 3, WATER_Y - 9, 7, "#5a8a4a")
	for (dx, dy, c) in [(0, -12, "#f8c8d8"), (-1, -11, "#f0a0b8"), (1, -11, "#e080a0"), (0, -11, "#f8b8cc"),
		(-1, -10, "#e890a8"), (0, -10, "#f0a0b8"), (1, -10, "#c86088"), (0, -13, "#fde0ea")]:
		bg.set(x + 3 + dx, WATER_Y + dy, c)


# ---------------------------------------------------------------------------- ráp nền

def build_bg() -> Cv:
	bg = new(W, H)
	sky(bg)
	far_bank(bg)
	meadow(bg)
	R = random.Random(5)
	for x in [70, 104, 152, 196, 226]:
		reeds(bg, x, 101, R, R.randint(5, 8))
	underwater(bg)
	mud_bottom(bg)
	wl = new(W, H)
	weeds(wl, random.Random(17), [70, 96, 140, 176, 228, 250, 284, 318, 342, 372], mud_top,
		["#4e9a5a", "#3a7d4c", "#78b860"], (8, 22))
	comp(bg, wl)
	lotus(bg, 166, R)
	lotus(bg, 252, R)
	hut_underside(bg)

	# cọc + giằng
	st = new(W, H)
	for s in STILTS_HUT:
		stilt(st, s, 4 if s != 378 else 5, 82)
	for s in STILTS_BRIDGE:
		stilt(st, s, 3, 82)
	bracing(st)
	comp(bg, st)

	# chòi: tường, cửa, đồ, sàn, lan can, trụ cần vó, mái
	hut = new(W, H)
	hut_wall(hut)
	window(hut)
	door(hut)
	hut_props(hut)
	railing(hut)
	deck(hut)
	outline(hut, amt=-3.5, mix_t=0.5)
	comp(bg, hut)
	post = new(W, H)
	bamboo_post(post)
	outline(post, amt=-3.5, mix_t=0.5)
	comp(bg, post)
	rf = new(W, H)
	roof(rf)
	outline(rf, amt=-3.5, mix_t=0.5)
	comp(bg, rf)

	left_bank(bg)
	left_bank_props(bg)
	R2 = random.Random(9)
	for x in [72, 128, 222]:
		hyacinth(bg, x, R2)
	# rong + đá trước (sát đáy)
	fr = new(W, H)
	weeds(fr, random.Random(23), [62, 120, 200, 266, 300, 360], mud_top, ["#5aa860", "#3e8a50", "#8ccc6c"], (5, 13))
	comp(bg, fr)
	# đảm bảo nền đục hoàn toàn
	bg.im.putalpha(255)
	return bg


# ---------------------------------------------------------------------------- mảnh rời

def build_surface(f: int) -> Cv:
	s = new(W, 6)
	for x in range(59, W):
		ph = f * math.pi
		y = 2 + int(round(math.sin(x * 0.16 + ph) * 0.7 + math.sin(x * 0.043 + ph * 0.5) * 0.5))
		y = max(1, min(3, y))
		# vệt sáng gợn
		if (x + f * 5) % 11 < 7:
			s.set(x, y, (214, 242, 240, 205))
			if (x + f * 5) % 11 in (2, 3, 4):
				s.set(x, y - 1, (244, 255, 250, 170))
		else:
			s.set(x, y + 1, (170, 222, 226, 150))
		# dải mặt nước nhìn từ dưới
		if (x * 3 + f * 7) % 17 < 6:
			s.set(x, 4, (150, 214, 218, 120))
		if (x + f * 9) % 29 == 0:
			s.set(x, 5, (230, 250, 250, 160))
	# gợn sát chân bờ
	for x in range(59, 64):
		s.set(x, 3, (226, 248, 246, 200))
	return s


def build_catfish(f: int) -> Cv:
	im = new(28, 11)
	back, flank, band_, belly, belly_dk = C("#56697e"), C("#8a9fae"), C("#b8c8d0"), C("#eaf0f0"), C("#c4ccd2")
	fin, fin_dk = C("#6f8494"), C("#4e6072")
	# thân: từ mõm x 1 → cuống đuôi x 22
	for x in range(1, 23):
		t = (x - 1) / 21.0
		top = 5 - 3.2 * math.sin(min(1.0, t * 1.6) * math.pi / 2) + 2.2 * max(0.0, t - 0.6) / 0.4
		bot = 5 + 2.6 * math.sin(min(1.0, t * 1.8) * math.pi / 2) - 2.0 * max(0.0, t - 0.55) / 0.45
		ytop, ybot = int(round(top)), int(round(bot))
		for y in range(ytop, ybot + 1):
			v = (y - top) / max(0.5, bot - top)
			if v < 0.3:
				c = back
			elif v < 0.5:
				c = flank
			elif v < 0.62:
				c = band_
			elif v < 0.9:
				c = belly
			else:
				c = belly_dk
			if y == ytop and 4 < x < 18:
				c = tone(back, -0.6)
			im.set(x, y, c)
	# đầu sẫm hơn + mõm
	for y in range(3, 7):
		im.set(1, y, tone(back, -0.5) if y < 5 else belly_dk)
		im.set(2, y, back if y < 5 else flank)
	# vây lưng
	for (x, y) in [(9, 2), (10, 1), (10, 2), (11, 0), (11, 1), (11, 2), (12, 1), (12, 2), (13, 2)]:
		im.set(x, y, fin if y else fin_dk)
	# vây hậu môn dài
	for x in range(13, 20):
		im.set(x, 8, fin)
		if 14 < x < 19:
			im.set(x, 9, fin_dk)
	# vây ngực
	im.set(6, 7, fin)
	im.set(7, 8, fin_dk)
	im.set(6, 8, fin_dk)
	# đuôi chẻ
	sp = 1 if f == 0 else 0
	for k in range(5):
		im.set(22 + k, 4 - k // 2 - (sp if k > 2 else 0), fin)
		im.set(22 + k, 5 - k // 2 - (sp if k > 2 else 0), fin_dk if k > 1 else fin)
		im.set(22 + k, 6 + k // 2 + (sp if k > 2 else 0), fin_dk)
	im.set(22, 5, fin)
	im.set(23, 5, fin_dk)
	# mắt, ria
	im.set(4, 4, C("#f4f4ec"))
	im.set(3, 4, C("#1e2630"))
	im.set(4, 3, tone(back, -1))
	im.set(0, 6, C("#4e6072"))
	im.set(1, 7, C("#4e6072"))
	im.set(0, 8, C("#4e6072"))
	# vệt sáng lưng
	for x in range(5, 15, 3):
		im.set(x, 3, C("#7a90a2"))
	outline(im, col="#25323e")
	return im


def build_pellet() -> Cv:
	p = new(3, 3)
	for y in range(3):
		for x in range(3):
			p.set(x, y, "#c8954c")
	p.set(0, 0, "#f6d48a")
	p.set(1, 0, "#e8b868")
	p.set(0, 1, "#e8b868")
	p.set(2, 2, "#8a5e34")
	p.set(2, 1, "#a87640")
	p.set(1, 2, "#a87640")
	return p


def build_basket() -> Cv:
	b = new(20, 14)
	for y in range(2, 13):
		t = (y - 2) / 10
		x0 = 2 + int(round(t * 3))
		x1 = 18 - int(round(t * 3))
		for x in range(x0, x1):
			wv = ((x + (y // 2) * 2) // 2) % 2
			c = "#c89a56" if wv else "#a87a40"
			if x == x0:
				c = "#e0b870"
			if x >= x1 - 2:
				c = tone(c, -1.2)
			if y == 12:
				c = "#7a5630"
			b.set(x, y, c)
	for x in range(1, 19):
		b.set(x, 1, "#e8c47a")
		b.set(x, 2, "#b88a48")
	b.set(0, 1, "#c89a56")
	b.set(19, 1, "#8a6436")
	# con cá ló đầu
	for (x, y, c) in [(8, 0, "#8a9fae"), (9, 0, "#b8c8d0"), (10, 0, "#8a9fae"), (12, 0, "#6f8494")]:
		b.set(x, y, c)
	outline(b, col=None, amt=-3.5)
	return b


def main() -> None:
	bg = build_bg()
	save(bg, PAGE, "bg")
	for f in range(2):
		save(build_surface(f), PAGE, f"surface_{f}")
	save(sheet([build_catfish(0), build_catfish(1)]), PAGE, "catfish")
	save(build_pellet(), PAGE, "pellet")
	save(build_basket(), PAGE, "basket")
	orig = r"D:\GameArt\_plan\minigame_hd\orig\fish"
	if os.path.isdir(orig):
		before_after(PAGE, orig, r"D:\GameArt\_plan\minigame_hd\fish_before_after.png",
			["catfish", "surface_0", "surface_1", "pellet", "basket"])
	print("fish: xong")


if __name__ == "__main__":
	main()
