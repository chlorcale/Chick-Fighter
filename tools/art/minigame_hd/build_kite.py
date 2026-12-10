"""Trang THẢ DIỀU TRÊN BỜ ĐÊ (game/art/minigames/kite/) vẽ lại kiểu Stardew Valley – hoàng hôn.

Chạy:  python tools/art/minigame_hd/build_kite.py
Ghi đè: bg.png 384×216, kite.png 60×26 (2 khung 30×26), bird.png 28×8 (2 khung 14×8).
Giữ nguyên friend.png (sprite NPC Tèo dùng chung).

Toạ độ khớp kite_game.gd: vùng trời bay diều SKY=Rect2(24,12,352,140) để thoáng (cây cao chỉ ở mép x<24 / x>360),
mặt đường đê y≈167..181 (HERO_POS (64,178), FRIEND_POS (30,180)), tay cầm dây HAND (70,152).
Mặt trời ở (300,124) – nguồn sáng chính từ phải: viền sáng ấm bên phải vật, bóng đổ dài sang trái.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_skgh import (  # noqa: E402
	C, Cv, H, W, cloud, dirt, dith, foliage, grass_field, mix, outline, palm, ramp, save, selfline, sh, shadow,
	sheet, sky, tree_line, tuft, vnoise, h2,
)

PAGE = "kite"
SUN = (300, 124)
HORIZON = 151

SKY = [(0, "#3e3c7e"), (10, "#48428a"), (22, "#544996"), (34, "#65519e"), (46, "#7a5aa6"), (58, "#9364a9"),
	(70, "#ad6ea8"), (82, "#c67aa4"), (94, "#db899e"), (105, "#ea9b96"), (115, "#f4ae8e"), (125, "#f9c389"),
	(135, "#fcd58e"), (143, "#fde4a4")]
CLOUD = ("#ffd8b4", "#f1a8a2", "#c487a6", "#8a6a9e")
FAR = ["#4a3a66", "#574470", "#664e7c", "#7a5a88", "#b0708e"]
FAR2 = ["#3a2e56", "#46365e", "#523e6a", "#6a4c76", "#9c6482"]
PALM_SIL = dict(trunk="#4a3a5e", trunk_d="#3e3052", trunk_l="#6e4e6e", leaf_d="#3c3058", leaf="#463862",
	leaf_l="#5a4670", nut="#3a2e50")
DIKE_TOP = ["#6a4a4e", "#8e6252", "#b07e5c", "#cc9a68", "#e8b878"]
GRASS_SUN = ["#2e3e3a", "#3e5640", "#567446", "#7c9448", "#c4b25a"]
GRASS_SHADE = ["#283440", "#33463e", "#435a44", "#5e7448", "#8e9050"]


def dike_top(x: float) -> float:
	return 167.5 - 4.0 * x / W


# ============================================================================ nền

def sun_and_sky(cv: Cv) -> None:
	sky(cv, 0, HORIZON + 2, SKY)
	sx, sy = SUN
	for y in range(sy - 22, sy + 22):
		for x in range(sx - 22, sx + 22):
			d = math.hypot(x + 0.5 - sx, y + 0.5 - sy)
			if d < 11:
				cv.set(x, y, "#fffbe8")
			elif d < 14.5:
				cv.set(x, y, "#fff1c8")
			elif d < 16.5:
				cv.set(x, y, "#fff1c8" if dith(x, y, 0.5) else "#fde3a8")
			elif d < 19:
				if dith(x, y, 0.25):
					cv.set(x, y, "#fde3a8")
	# dải mây tầng mỏng cắt ngang mặt trời
	for y, x0, x1, col in [(119, 272, 330, "#e6a0a0"), (120, 276, 324, "#e6a0a0"), (128, 262, 346, "#d88f9c"),
			(129, 258, 338, "#d88f9c"), (113, 300, 342, "#efb4a4")]:
		for x in range(x0, x1):
			if (x == x0 or x == x1 - 1) and y % 2:
				continue
			cv.set(x, y, col)
		cv.set(x1 - 2, y - 1 if y % 2 == 0 else y, "#ffd8b4")
	for (x, y, w, h, s) in [(14, 20, 92, 19, 3), (150, 50, 58, 12, 5), (278, 24, 82, 17, 7), (84, 84, 46, 9, 9),
			(214, 96, 54, 8, 11), (344, 72, 34, 8, 13), (8, 108, 40, 7, 15)]:
		cloud(cv, x, y, w, h, s, CLOUD, light=(0.62, 0.48), flat_rows=2, bottom="#ffc99e", vert=0.7)


def hamlet(cv: Cv) -> None:
	"""Rặng cây + xóm nhà xa (bóng tím) có đèn cửa sổ vàng; dừa nhô cao ở hai mép."""
	for x, h, ln, s, size in [(6, 50, 0.4, 1, 13), (30, 40, -0.3, 2, 12), (354, 44, 0.3, 3, 12), (376, 56, -0.5, 4, 14),
			(118, 24, 0.3, 5, 9), (166, 20, -0.4, 6, 8), (238, 26, 0.4, 7, 9), (268, 18, -0.3, 8, 8)]:
		palm(cv, x, HORIZON, h, ln, PALM_SIL, size=size, seed=s)
	tree_line(cv, -8, W + 8, HORIZON, 6, 15, FAR, 21, rmin=4, rmax=8, light=(0.83, -0.55), leafy=0.2)
	# nhà sàn / mái ngói xa
	R = random.Random(4)
	for x, w in [(52, 18), (96, 14), (142, 20), (206, 16), (332, 18)]:
		bot = HORIZON - 1
		top = bot - 6
		cv.box(x, top, x + w, bot, "#5e4672")
		cv.box(x + w - 2, top, x + w, bot, "#6e5280")
		cv.poly([(x - 2, top), (x + w + 2, top), (x + w - 2, top - 5), (x + 2, top - 5)], "#4e3a64")
		cv.hl(x + 3, x + w - 2, top - 5, "#8a5c7c")
		for wx in range(x + 3, x + w - 3, 6):
			cv.box(wx, top + 2, wx + 2, top + 4, "#ffd27a")
			cv.set(wx, top + 2, "#fff0b0")
	# tháp chùa xa
	px_ = 186
	cv.box(px_ - 3, HORIZON - 16, px_ + 4, HORIZON - 1, "#58426e")
	for k in range(3):
		y = HORIZON - 16 - k * 5
		cv.poly([(px_ - 7 + k * 2, y), (px_ + 8 - k * 2, y), (px_ + 5 - k * 2, y - 3), (px_ - 4 + k * 2, y - 3)], "#4a3862")
		cv.set(px_ + 7 - k * 2, y - 1, "#c07a7e")
	cv.vl(px_, HORIZON - 34, HORIZON - 31, "#4a3862")
	tree_line(cv, -8, W + 8, HORIZON + 1, 1, 5, FAR2, 33, rmin=3, rmax=5, light=(0.83, -0.55), leafy=0.2)


def paddies(cv: Cv) -> None:
	"""Ruộng nước lúa mạ phản chiếu trời chiều, bờ ruộng toả theo phối cảnh."""
	y0, y1 = HORIZON + 1, 172
	vp = (210, 118)
	refl = ["#f4cc96", "#f2c090", "#f2b490", "#e69e98", "#d48c9e", "#bc80a2"]
	green = ["#3c5a4a", "#4e6e4a", "#6a8a4c", "#8ea24e", "#c8b45c"]
	for y in range(y0, y1):
		t = (y - y0) / (y1 - y0)
		rc = refl[min(len(refl) - 1, int(t * len(refl)))]
		band = 0 if y < 156 else (1 if y < 162 else 2)
		for x in range(W):
			ang = math.atan2(y - vp[1], x - vp[0])
			cell = int((ang - 0.15) * 7.0)
			plot = h2(cell, band, 7)
			if plot < 0.5:
				c = rc     # ruộng nước – phản chiếu trời, mạ cấy thưa
				if band > 0 and y % 2 == 1 and (x + y * 2) % (4 + band) == 0:
					c = green[1]
			else:
				n = vnoise(x, y * 2, 3, 4096, cell + band * 31)
				c = green[2] if n > 0.45 else green[1]
				if n > 0.7:
					c = green[3]
				if y == 152 + band * 5 or (x * 7 + y * 3) % 19 == 0:
					c = green[4] if n > 0.4 else green[3]
			cv.set(x, y, c)
	# bờ ruộng mảnh
	for yb in (156, 162):
		cv.hl(0, W, yb, "#7e6a5e")
		for x in range(W):
			if (x * 5 + yb) % 7 < 4:
				cv.set(x, yb - 1, "#6a8a4c")
	# chòi canh ruộng, bù nhìn, cò trắng, người gánh lúa về
	hut(cv, 128, 159)
	scarecrow(cv, 262, 163)
	for x, y in [(90, 158), (96, 160), (176, 165), (318, 157), (330, 160)]:
		egret(cv, x, y)
	farmer(cv, 236, 156)


def hut(cv: Cv, x, foot) -> None:
	h = Cv(18, 14)
	h.poly([(0, 6), (9, 0), (18, 6), (16, 7), (2, 7)], "#8a5e6a")
	h.poly([(9, 0), (18, 6), (16, 7), (9, 2)], "#c88a76")
	for k in (3, 14):
		h.vl(k, 7, 14, "#4e3a52")
	h.box(3, 9, 15, 10, "#6a4e5e")
	cv.paste(outline(h, (52, 36, 62, 255), 0.6), x - 9, foot - 14)


def scarecrow(cv: Cv, x, foot) -> None:
	cv.vl(x, foot - 11, foot, "#4e3a52")
	cv.hl(x - 4, x + 5, foot - 8, "#4e3a52")
	cv.box(x - 2, foot - 8, x + 3, foot - 3, "#8a4a5a")
	cv.box(x - 1, foot - 12, x + 2, foot - 9, "#d8b48a")
	cv.hl(x - 3, x + 4, foot - 12, "#c89a5a")
	cv.set(x - 3, foot - 7, "#e05a50")
	cv.set(x + 4, foot - 7, "#e05a50")


def egret(cv: Cv, x, y) -> None:
	cv.set(x, y - 2, "#fff6ea")
	cv.set(x + 1, y - 2, "#ffe0c0")
	cv.set(x, y - 1, "#f4dcd4")
	cv.set(x + 1, y - 1, "#ffd8b8")
	cv.set(x - 1, y - 3, "#fff6ea")
	cv.set(x - 2, y - 3, "#e8a040")
	cv.set(x, y, "#6a5068")


def farmer(cv: Cv, x, foot) -> None:
	f = Cv(14, 12)
	f.poly([(3, 3), (6, 0), (9, 3)], "#e8c890")
	f.hl(3, 10, 3, "#b89068")
	f.box(5, 4, 8, 8, "#5a4a7a")
	f.vl(5, 8, 12, "#3c3050")
	f.vl(7, 8, 12, "#3c3050")
	f.line(0, 5, 13, 4, "#6a4a3a")       # đòn gánh
	f.box(0, 6, 2, 9, "#c8a058")
	f.box(12, 5, 14, 8, "#c8a058")
	cv.paste(outline(f, (52, 36, 62, 255), 0.5), x - 7, foot - 12)


def dike(cv: Cv) -> None:
	"""Bờ đê: mép cỏ sau, mặt đường đất (vệt bánh xe, sỏi, dải cỏ giữa), mái cỏ trước xuống kênh."""
	top = [dike_top(x) for x in range(W)]
	# mép cỏ phía sau (đứng ngược nắng → viền sáng)
	for x in range(W):
		t = int(top[x])
		hgt = 2 + int(3 * vnoise(x, 0, 4, 4096, 3))
		for k in range(hgt):
			cv.set(x, t - k, GRASS_SUN[2] if k < hgt - 1 else GRASS_SUN[4 if x % 3 else 3])
		cv.set(x, t + 1, GRASS_SUN[1])
	# mặt đường đất
	def on_path(x, y):
		return top[x] + 2 <= y < top[x] + 15
	dirt(cv, 0, 160, W, 188, DIKE_TOP, 13, pebbles=0.01, cell=5, mask=on_path)
	for x in range(W):
		t = top[x]
		# vệt bánh xe sáng (mặt đất nện bóng)
		for yy in (t + 5, t + 11):
			if (x // 5) % 5 != 0:
				cv.set(x, yy, DIKE_TOP[3])
				cv.set(x, yy + 1, DIKE_TOP[1])
		# dải cỏ giữa đường
		if vnoise(x, 1, 6, 4096, 5) > 0.35:
			cv.set(x, t + 8, GRASS_SUN[2])
			if x % 2 == 0:
				cv.set(x, t + 7, GRASS_SUN[3])
	# mái đê trước (khuất nắng, lạnh hơn)
	def on_slope(x, y):
		return top[x] + 15 <= y < 196 - 2 * math.sin(x * 0.05)
	grass_field(cv, 0, 175, W, 198, GRASS_SHADE, 17, blades=0.06, flowers=0.006,
		flower_cols=("#f4d27a", "#f6e6e0", "#e88aa8"), mask=on_slope)
	for x in range(W):
		cv.set(x, top[x] + 15, GRASS_SUN[3] if x % 4 else GRASS_SUN[2])
		cv.set(x, top[x] + 16, GRASS_SHADE[1])
	for i, x in enumerate(range(5, W, 23)):
		tuft(cv, x, int(top[x]) + 15, GRASS_SUN, 40 + i, w=5, h=3)


def canal(cv: Cv) -> None:
	"""Kênh dưới chân đê: phản chiếu trời chiều, bóng đê, vệt nắng lấp lánh, lục bình + sậy."""
	y0 = 190
	R = random.Random(9)
	for y in range(y0, H):
		for x in range(W):
			bank = 196 - 2 * math.sin(x * 0.05)
			if y < bank:
				continue
			d = y - bank
			if d < 4:
				c = "#3a3452"                # bóng đê in nước
			elif d < 9:
				c = "#5a4470" if not dith(x, y, (d - 4) / 5) else "#7a5a86"
			else:
				t = min(1.0, (d - 9) / 14)
				c = mix("#8a6494", "#c88aa0", t)
				c = "#9e6e98" if t < 0.35 else ("#b47a9c" if t < 0.7 else "#c88aa0")
			cv.set(x, y, c)
		# mép nước
	for x in range(W):
		bank = int(196 - 2 * math.sin(x * 0.05))
		cv.set(x, bank, "#2e2a44")
	# gợn sóng sáng + cột phản chiếu mặt trời
	for _ in range(90):
		x, y = R.randrange(0, W), R.randrange(203, H)
		ln = R.randint(2, 7)
		cv.hl(x, x + ln, y, "#e2a6aa")
	for y in range(201, H):
		w = 3 + (y - 201) // 2
		for k in range(R.randint(1, 2)):
			x = SUN[0] - w + R.randrange(0, 2 * w)
			ln = R.randint(2, 5)
			cv.hl(x, x + ln, y, "#ffe2a4" if y % 2 else "#fff4cc")
	# lục bình trôi sát bờ + sậy
	for i, (x, y) in enumerate([(20, 201), (36, 203), (150, 200), (166, 202), (246, 204), (366, 200)]):
		hyacinth(cv, x, y, 100 + i)
	for x in (6, 112, 214, 344, 376):
		reeds(cv, x, 199, x)


def hyacinth(cv: Cv, x, y, seed) -> None:
	R = random.Random(seed)
	pal = ["#2a4a3e", "#3e6a46", "#5a8a4c", "#8ab45c"]
	circles = [(x + R.uniform(-5, 5), y - R.uniform(0, 2), R.uniform(2, 3.2)) for _ in range(4)]
	foliage(cv, circles, [pal[0], pal[1], pal[2], pal[3], "#c8c870"], seed, light=(0.8, -0.6), leafy=0.2)
	cv.hl(x - 6, x + 7, y + 2, "#3a3452")
	if R.random() < 0.7:
		cv.set(x + 1, y - 4, "#c8a0e8")
		cv.set(x + 2, y - 4, "#e0c4f4")
		cv.set(x + 1, y - 5, "#b088d8")


def reeds(cv: Cv, x, y, seed) -> None:
	R = random.Random(seed)
	for k in range(5):
		h = R.randint(8, 15)
		lean = R.uniform(-0.25, 0.25)
		for i in range(h):
			cv.set(x + k * 2 + lean * i, y - i, "#3e5640" if i < h - 3 else "#7c9448")
		if R.random() < 0.6:
			cv.set(x + k * 2 + lean * h, y - h, "#c4a070")
			cv.set(x + k * 2 + lean * h, y - h - 1, "#e0b880")


def bicycle(cv: Cv, x, foot) -> None:
	"""Xe đạp cũ có giỏ, dựng chân chống (nhìn ngang, đầu xe bên phải)."""
	b = Cv(28, 18)
	tyre, rim = "#2e2840", "#8a8296"
	for cx in (6, 21):
		for yy in range(5, 18):
			for xx in range(cx - 6, cx + 7):
				d = math.hypot(xx + 0.5 - cx, yy + 0.5 - 12)
				if 4.0 <= d <= 5.6:
					b.set(xx, yy, tyre)
				elif 3.2 <= d < 4.0:
					b.set(xx, yy, rim)
		for a in range(0, 180, 45):
			b.line(cx - math.cos(math.radians(a)) * 3, 12 - math.sin(math.radians(a)) * 3,
				cx + math.cos(math.radians(a)) * 3, 12 + math.sin(math.radians(a)) * 3, C("#b0a8bc", 150))
		b.set(cx, 12, "#c0b8c8")
	# khung
	frame_c, frame_l = "#2a6a8a", "#5aa6c0"
	b.line(6, 12, 12, 6, frame_c)
	b.line(12, 6, 20, 6, frame_c)
	b.line(12, 6, 14, 12, frame_c)
	b.line(6, 12, 14, 12, frame_c)
	b.line(14, 12, 20, 6, frame_c)
	b.line(20, 5, 21, 12, frame_c)
	b.hl(13, 19, 5, frame_l)
	b.hl(10, 14, 4, "#3a2c34")          # yên
	b.line(19, 3, 22, 3, "#3a3a46")      # ghi đông
	b.box(21, 2, 27, 6, "#c89a5a")       # giỏ mây
	b.hl(21, 27, 2, "#e8c080")
	b.vl(14, 12, 16, "#3a3a46")          # chân chống
	o = outline(b, (40, 30, 56, 255), 0.55)
	shadow(cv, x - 4, foot, 15, 1.5, a=70)
	cv.paste(o, x - 14, foot - 17)


def buffalo(cv: Cv, x, foot) -> None:
	"""Trâu đứng gặm cỏ trên mái đê (quay trái), ngược nắng – viền nắng ấm trên lưng + mông phải."""
	b = Cv(36, 20)
	body = ["#2a2234", "#3a3046", "#4a3e56", "#5e4e66", "#e8a67c"]
	b.ell(20, 9, 11, 5.5, body[2])           # thân
	b.ell(19, 7.5, 9, 3, body[3])
	b.box(29, 6, 32, 12, body[2])            # mông
	for lx in (11, 15, 25, 29):              # chân
		b.box(lx, 13, lx + 2, 19, body[1] if lx in (15, 29) else body[2])
		b.set(lx, 19, body[0])
		b.set(lx + 1, 19, body[0])
	b.box(8, 8, 12, 13, body[2])             # cổ cúi
	b.ell(6, 14, 3.5, 3, body[2])            # đầu cúi sát cỏ
	b.box(2, 15, 6, 18, body[3])             # mõm
	b.set(5, 13, "#1a1424")
	# sừng lưỡi liềm vểnh ra sau
	for i in range(8):
		a_ = i / 7 * math.pi * 0.8
		b.set(7 + math.cos(a_ + 2.4) * -4 + 1, 11 - math.sin(a_) * 3, "#d8c8b0" if i > 4 else "#a8988c")
	b.box(9, 11, 11, 12, body[1])            # tai
	b.line(33, 7, 34, 14, body[1])           # đuôi
	b.set(34, 15, body[0])
	# viền nắng
	for xx in range(36):
		for yy in range(20):
			if b.has(xx, yy) and not b.has(xx, yy - 1) and xx > 9:
				b.set(xx, yy, body[4] if xx > 16 else body[3])
	for yy in range(3, 18):
		for xx in range(35, 8, -1):
			if b.has(xx, yy):
				b.set(xx, yy, body[4] if yy < 12 else body[3])
				break
	o = outline(b, (30, 22, 40, 255), 0.6)
	shadow(cv, x - 4, foot, 18, 2, a=80)
	cv.paste(o, x - 18, foot - 20)


def dike_life(cv: Cv) -> None:
	t = dike_top
	bicycle(cv, 318, int(t(318)) + 10)
	# đôi dép + cuộn dây diều dự phòng cạnh chỗ người chơi đứng
	y = int(t(90)) + 12
	for k in (0, 4):
		cv.box(88 + k, y, 91 + k, y + 2, "#d8c8b8")
		cv.hl(88 + k, 91 + k, y, "#4a7ab8")
	cv.box(102, y - 3, 107, y + 1, "#c89a5a")
	cv.hl(102, 107, y - 3, "#e8c080")
	cv.box(103, y - 2, 106, y, "#f0eadc")
	buffalo(cv, 214, 192)
	# cột mốc km nhỏ
	mx = 168
	my = int(t(mx)) + 2
	cv.box(mx, my - 9, mx + 5, my + 1, "#e8e0d4")
	cv.box(mx, my - 9, mx + 5, my - 6, "#d84a3a")
	cv.vl(mx + 4, my - 6, my + 1, "#b8a8b0")
	cv.set(mx + 4, my - 9, "#ffb898")


def build_bg() -> Cv:
	cv = Cv(W, H, "#000000")
	sun_and_sky(cv)
	hamlet(cv)
	paddies(cv)
	canal(cv)
	dike(cv)
	dike_life(cv)
	return cv


# ============================================================================ prop

def kite_frame(f: int) -> Cv:
	"""Diều thoi giấy: nan tre, nửa trên đỏ/vàng, hoa văn mặt trời, mép giấy phập phồng theo khung."""
	im = Cv(30, 26)
	red = ramp("#e0402e", 2, 2)
	yel = ramp("#f2c23e", 2, 2)
	top, rt, bot, lf = (15, 0), (29, 10), (15, 25), (1, 10)
	ctr = (15, 11 + f)
	im.poly([top, ctr, lf], red[3])          # tam giác trên trái: đỏ sáng (bắt nắng)
	im.poly([top, rt, ctr], yel[2])           # trên phải: vàng
	im.poly([lf, ctr, bot], red[1])           # dưới trái: đỏ tối
	im.poly([ctr, rt, bot], red[2])
	# dải sọc trang trí
	for i in range(6, 22):
		x = 15 - (i - 6) * 0.0
	for y in range(14 + f, 25):
		w = int((25 - y) * 14 / 14)
		for x in range(15 - w // 2, 15 + w // 2 + 1):
			if (y + f) % 4 == 0 and im.has(x, y):
				im.set(x, y, yel[1])
	# mặt trời giữa diều
	im.ell(15, 10 + f, 4.6, 4.6, red[0])
	im.ell(15, 10 + f, 3.6, 3.6, yel[2])
	im.ell(15, 10 + f, 2.2, 2.2, yel[4])
	im.set(14, 9 + f, "#ffffff")
	# nan tre
	for y in range(0, 26):
		if not (5 + f <= y <= 15 + f):
			im.set(15, y, "#f2dca0")
	for x in range(1, 30):
		if not (10 <= x <= 20):
			im.set(x, 10, "#e8cc88")
	# mép giấy phập phồng (khung sau có mép phải rung)
	if f:
		im.set(28, 11, red[0])
		im.set(27, 12, red[0])
	o = outline(im, (70, 22, 34, 255), 0.7)
	return o


def bird_frame(f: int) -> Cv:
	im = Cv(14, 8)
	body, wing, rim = "#3a2a4a", "#4a3658", "#d08a8a"
	if f == 0:
		pts = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 4), (5, 5), (6, 5), (7, 5), (8, 4), (9, 4), (10, 3), (11, 2), (12, 2),
			(13, 1)]
		for x, y in pts:
			im.set(x, y, wing)
			if x in (1, 2, 3, 10, 11, 12):
				im.set(x, y + 1, wing)
		im.box(5, 5, 9, 7, body)
		im.set(9, 4, rim)
		im.set(10, 3, rim)
	else:
		pts = [(0, 6), (1, 6), (2, 5), (3, 5), (4, 4), (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 5), (11, 5), (12, 6),
			(13, 6)]
		for x, y in pts:
			im.set(x, y, wing)
			if 2 <= x <= 11:
				im.set(x, y - 1, wing)
		im.box(5, 3, 9, 6, body)
		im.set(8, 3, rim)
		im.set(9, 3, rim)
	im.set(4, 4 if f else 5, "#e8a050")   # mỏ
	return im


def main() -> None:
	save(build_bg(), PAGE, "bg", (384, 216))
	save(sheet([kite_frame(0), kite_frame(1)], 30, 26), PAGE, "kite", (60, 26))
	save(sheet([bird_frame(0), bird_frame(1)], 14, 8), PAGE, "bird", (28, 8))
	print("built kite")


if __name__ == "__main__":
	main()
