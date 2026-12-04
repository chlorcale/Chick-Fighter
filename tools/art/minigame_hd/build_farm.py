"""Trang GẶT LÚA (game/art/minigames/farm/) vẽ lại kiểu Stardew Valley.

Giữ nguyên kích thước / số khung / chân của mọi ảnh (harvest_game.gd cắt theo frame(name, count, i), đặt theo
giữa-đáy):
  bg.png        384×216  trời chiều, rặng dừa + xóm xa, đồng lúa chín theo phối cảnh (bờ ruộng hội tụ, chòi,
                         đống rơm, cờ đuổi chim, bù nhìn), bờ đê xéo (trâu đứng x≈52 y≈108), khoảnh đã gặt giữa
                         đồng (cò, cô bác gặt đứng ở đó), dải lúa trước, bùn ruộng có gốc rạ + vũng nước + chiếu
                         để đống lúa (PILE 338,188)
  tuft.png      2×22×34  bụi lúa chín đứng (lắc nhẹ)          stubble.png 16×6  gốc rạ sau khi phạt
  bundle.png    22×11    bó lúa                                  sickle.png 14×14 cái liềm (cán dưới-trái)
  farmer_a/b    2×24×44  cô bác cúi gặt (với tay / vung liềm)
  buffalo.png   2×44×28  trâu (vẫy đuôi)    egret.png 10×16 cò đứng    egret_fly.png 2×18×10 cò bay

Chạy:  python tools/art/minigame_hd/build_farm.py
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fsv_common import (  # noqa: E402
	CLOUD_WARM, FAR_GREEN, H, W, C, Cv, Spr, clamp, cloud, dith, far_trees, h2, hx, mix, palm_mid, per,
	person_bend, save, sel_outline, shade, sheet, sky_band, vnoise,
)
from PIL import Image  # noqa: E402

PAGE = "farm"
HORIZON = 64
ROW_BASE = 178            # harvest_game.gd: chân hàng bụi lúa
MUD_TOP = 174             # bùn bắt đầu
PILE = (338, 188)

SKY = [(0, "#4f8fd6"), (9, "#62a0dc"), (19, "#7bb3e0"), (28, "#95c3e3"), (37, "#b0d2e2"), (45, "#c9dfdf"),
	(52, "#e2e6d2"), (58, "#f1e3bd")]

G = dict(deep="#5e4426", dk="#8c6624", base="#b98a2c", mid="#cf9f34", lt="#e6bb45", hl="#f7d86c", tip="#fff0a8",
	stem="#9a8434", stem_dk="#6f5f2a", leaf="#a6a040", leaf_dk="#7d7a34")
GREENP = dict(deep="#3f5a2a", dk="#557a2e", base="#6e9a36", mid="#82ae3e", lt="#9cc44c", hl="#bcd866", tip="#d8ec8a",
	stem="#5e8a34", stem_dk="#466a2c", leaf="#6e9a36", leaf_dk="#4e742c")
DIKE = dict(top_hi="#e2c48a", top="#c9a46c", top_dk="#a88454", rut="#9c7a4c", face="#8a6a44", face_dk="#6e5238",
	grass="#6aa23c", grass_hi="#94c454", grass_dk="#4a7a30")
MUD = dict(wet_dk="#4a3226", wet="#5e4230", base="#74553a", lt="#8a6a48", dry="#9e805a", dry_hi="#b49a70",
	water="#9cc8d8", water_dk="#7aaec4", water_hi="#d8eef2", water_sky="#b8dce6", rim_dk="#3e2a22", rim_lt="#a88a62")
STRAW = dict(hi="#f2dc92", base="#d6b464", dk="#a8843e", deep="#7a5e30")


def dike_top(x: float) -> float:
	return 104.0 - x / 24.0


def dike_bot(x: float) -> float:
	return dike_top(x) + 8.0


VP = (196, 40)           # điểm tụ của bờ ruộng


def persp_x(xb: float, y: float, yb: float = 150.0) -> float:
	return VP[0] + (xb - VP[0]) * (y - VP[1]) / (yb - VP[1])


def patch_bot(x: float) -> int:
	return 150 + int(round(per(x, W, [(1.3, 5, 0.4), (0.8, 11, 1.7)])))


def patch_lr(y: float):
	return persp_x(132, y) + 1.5 * math.sin(y * 0.4), persp_x(358, y) + 1.2 * math.sin(y * 0.33 + 1)


def in_patch(x, y) -> bool:
	if y < dike_bot(x) - 0.5 or y >= patch_bot(x):
		return False
	l, r = patch_lr(y)
	return l <= x <= r


# ---------------------------------------------------------------------------- lúa theo phối cảnh

def depth(y: float) -> float:
	return clamp((y - HORIZON) / (MUD_TOP - HORIZON))


def ramp(pal):
	return [C(pal[k]) for k in ("deep", "dk", "base", "mid", "lt", "hl", "tip")]


def rice_field(cv: Cv, x0, x1, y0, y1, pal, seed, allow=None, wind_seed=5):
	"""Ruộng lúa theo phối cảnh: các hàng khóm hình vỏ sò chồng nhau (xa nhỏ, gần to), đỉnh khóm nắng, chân khóm
	tối; hàng gần có bông lúa trĩu từng hạt; vệt gió sáng/tối theo nhiễu tần số thấp."""
	rp = ramp(pal)
	R = random.Random(seed)
	for yy in range(int(y0), int(y1) + 2):        # nền lót: không chừa lỗ, gần thì tối (khe giữa khóm)
		t = clamp((depth(yy) - 0.45) * 2.5)
		for x in range(x0, x1):
			if allow is None or allow(x, yy):
				cv.set(x, yy, rp[1] if dith(x, yy, 0.35 + 0.5 * t) else rp[2])
	y = float(y0)
	row = 0
	while y < y1:
		p = depth(y)
		yb = int(round(y))
		if p >= 0.5:
			# hàng gần: từng khóm lúa xoè, bông trĩu ra hai bên
			dy = 2.2 + p * 2.6
			sp = 4.0 + p * 6.0
			x = x0 - R.random() * sp
			while x < x1 + 6:
				xi = int(x)
				if allow is None or allow(xi, yb):
					wnd = vnoise(xi * 0.35, yb * 1.2, 32, W, wind_seed)
					shf = 1 if wnd > 0.62 else (-1 if wnd < 0.3 else 0)
					if p > 0.86:
						shf = min(0, shf) - 1        # hàng sát bùn: râm, để bụi lúa gặt (sprite) nổi lên
					stamp_clump(cv, xi, yb, (5.5 + p * 8.5) * R.uniform(0.85, 1.1), rp, shf, R, allow)
				x += sp * R.uniform(0.8, 1.2)
			row += 1
			y += dy
			continue
		sw = 2.2 + p * 7.0
		sa = 0.7 + p * 3.4
		dy = 1.0 + p * 4.0
		phase = R.random() * sw
		tops = {}
		for x in range(x0, x1):
			if allow is not None and not allow(x, yb):
				continue
			ur = (x + phase) / sw
			k = math.floor(ur)
			u = ur - k
			amp = sa * (0.6 + 0.6 * h2(k, row, seed))
			top = yb - amp * math.sin(math.pi * min(1.0, u ** 0.85))
			tops[x] = top
			shf = 0
			if p > 0.3:
				wnd = vnoise(x * 0.35, yb * 1.2, 32, W, wind_seed)
				shf = 1 if wnd > 0.62 else (-1 if wnd < 0.3 else 0)
			for yy in range(int(math.floor(top)), yb + 2):
				d = yy - top
				if p < 0.1:
					i = (5 if row % 3 == 0 else 4) if d < 1.0 else 2
				elif d < 0.9:
					i = 4 if p > 0.3 else 5
				elif d < 1.9:
					i = 3 if p > 0.3 else 4
				elif d < 2.0 + amp * 0.5:
					i = 3
				else:
					i = 2
				if u > 0.72 and d >= 0.9:
					i -= 1                      # sườn phải khóm râm (nắng trái)
				if yy >= yb:
					i = 1 if yy == yb else 0
				cv.set(x, yy, rp[max(0, min(6, i + shf))])
		if p > 0.3:
			k0 = math.floor((x0 + phase) / sw) - 1
			k1 = math.floor((x1 + phase) / sw) + 1
			for k in range(k0, k1 + 1):
				sx = int(k * sw - phase + sw * 0.35)
				if sx not in tops:
					continue
				sy = tops[sx]
				L = 2 + p * 4
				for i in range(int(L) + 1):
					t = i / L
					px_ = sx + i * 0.8
					py_ = sy + t * t * L * 0.8
					if allow is not None and not allow(int(px_), yb):
						break
					cv.set(px_, py_, rp[5 if i < L * 0.5 else 4])
		row += 1
		y += dy


def stamp_clump(cv: Cv, x, yb, hgt, rp, shf, R, allow=None):
	"""Một khóm lúa chín nhỏ (cùng kiểu với tuft.png): thân xoè, bông trĩu từng hạt ra hai bên."""
	def S(i):
		return rp[max(0, min(6, i + shf))]

	n = 3
	tips = []
	for k in range(-n, n + 1):
		tx = x + k * hgt * 0.13
		ty = yb - hgt * (1 - abs(k) * 0.07)
		tips.append((k, tx, ty))
	for k, tx, ty in tips:
		cv.line(x + k * 0.3, yb, tx, ty, S(1) if k < 0 else S(2))
	for k, tx, ty in sorted(tips, key=lambda t: -abs(t[0])):
		if k % 2 and abs(k) != n:
			continue
		d = 1 if k >= 0 else -1
		L = hgt * 0.42
		for i in range(int(L) + 1):
			t = i / max(1, L)
			gx = tx + d * (i * 0.6 + 0.4)
			gy = ty + t * t * L * 0.95
			if allow is not None and not allow(int(gx), yb):
				continue
			cv.set(gx, gy - 1, S(6 if i < 2 else 5))
			cv.set(gx, gy, S(4 if i % 2 else 3))
			cv.set(gx + d, gy, S(2))
	cv.set(x, yb, rp[0])
	cv.set(x - 1, yb, rp[0])
	cv.set(x + 1, yb, rp[1])


# ---------------------------------------------------------------------------- đồ vật nền

def haystack(cv: Cv, cx, foot, w, h):
	hi, base, sh, ol = C("#f3d466"), C("#dcae3f"), C("#b5852c"), C("#7f5b22")
	cv.ellipse(cx + 2, foot + 1, w / 2.0 + 1, 1.3, (60, 50, 40, 110))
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


def field_hut(cv: Cv, x, foot):
	post = C("#7a5634")
	for px in (x + 1, x + 12):
		cv.vline(px, foot - 7, 8, post)
	cv.hline(x, foot - 7, 14, "#9a7448")
	cv.hline(x, foot - 6, 14, "#6d4c2e")
	cv.vline(x + 6, foot - 5, 6, post)
	roof_hi, roof, roof_dk = C("#ecd79a"), C("#c7ab68"), C("#94793f")
	for i in range(7):
		y = foot - 8 - i
		l = x - 2 + i
		r = x + 15 - i
		cv.hline(l, y, r - l + 1, roof_dk if i == 0 else (roof_hi if i % 2 == 0 else roof))
	for i in range(0, 14, 2):
		cv.set(x - 1 + i, foot - 8, roof_dk)
	cv.hline(x + 1, foot + 1, 13, (60, 50, 30, 90))


def bird_flag(cv: Cv, x, foot, cols):
	cv.vline(x, foot - 13, 14, "#d9c38a")
	cv.vline(x + 1, foot - 13, 14, "#a88f55")
	for k, c in enumerate(cols):
		y = foot - 13 + k * 3
		cv.hline(x + 2, y, 3, c)
		cv.hline(x + 3, y + 1, 2 + k, shade(C(c), -30))


def scarecrow(cv: Cv, x, foot):
	cv.vline(x, foot - 14, 15, "#7a5634")
	cv.hline(x - 5, foot - 10, 11, "#8a6640")
	cv.rect(x - 3, foot - 10, 7, 6, "#4f6fa0")       # áo cũ
	cv.vline(x + 3, foot - 10, 6, "#3a5280")
	cv.rect(x - 2, foot - 4, 5, 2, "#d6b464")        # rơm lòi ra
	cv.ellipse(x + 0.5, foot - 13, 2, 2, "#e6d2a0")
	cv.hline(x - 4, foot - 15, 9, "#c09a5c")           # nón
	cv.hline(x - 2, foot - 16, 5, "#ecd18c")
	cv.set(x, foot - 17, "#fff3c8")
	cv.set(x - 5, foot - 9, "#d6b464")
	cv.set(x + 5, foot - 9, "#d6b464")


def shrine(cv: Cv, x, foot):
	cv.rect(x + 2, foot - 2, 3, 3, "#9a9488")
	cv.rect(x, foot - 7, 7, 5, "#ece4cf")
	cv.vline(x + 6, foot - 7, 5, "#b8ae98")
	cv.rect(x + 2, foot - 6, 3, 3, "#6c2a24")
	cv.set(x + 3, foot - 5, "#ffcf5a")
	cv.hline(x - 1, foot - 8, 9, "#8e2e29")
	cv.hline(x, foot - 9, 7, "#c4463a")
	cv.hline(x + 1, foot - 10, 5, "#de6a4e")


def sheaf(cv: Cv, x, y, flip=False):
	"""Bó lúa nằm (nhỏ, trên nền)."""
	d = -1 if flip else 1
	for i in range(9):
		c = STRAW["dk"] if i < 4 else ("#e8c254" if i % 2 else "#cf9f34")
		cv.set(x + i * d, y, c)
		cv.set(x + i * d, y - 1, STRAW["hi"] if i < 4 else "#f7d86c")
	cv.set(x + 3 * d, y, "#7a5a24")
	cv.set(x + 3 * d, y - 1, "#8a6a2c")
	cv.hline(x - 1 if not flip else x - 9, y + 1, 10, (60, 40, 30, 90))


def puddle(cv: Cv, cx, cy, rx, ry, R, refl="far"):
	"""Vũng nước trên bùn: phản chiếu trời (xa sáng, gần đậm), mép trên tối, mép dưới sáng, vệt bóng."""
	for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
		for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
			dx = (x + 0.5 - cx) / rx
			dy = (y + 0.5 - cy) / ry
			d = dx * dx + dy * dy
			if d > 1.0:
				if d < 1.35 and dy > 0.2:
					cv.set(x, y, MUD["rim_lt"])
				elif d < 1.3 and dy < -0.1:
					cv.set(x, y, MUD["rim_dk"])
				continue
			t = (dy + 1) / 2
			c = C(MUD["water_sky"]) if not dith(x, y, clamp(t * 1.3 - 0.1)) else C(MUD["water"])
			if t > 0.8:
				c = C(MUD["water_dk"]) if dith(x, y, (t - 0.8) * 4) else c
			if d > 0.78 and dy < 0:
				c = C(MUD["wet_dk"])
			cv.set(x, y, c)
	for _ in range(max(1, int(rx // 6))):
		lx = cx - rx * 0.5 + R.random() * rx * 0.6
		ly = cy - ry * 0.2 + R.random() * ry * 0.6
		cv.hline(lx, ly, max(2, int(rx * 0.3)), MUD["water_hi"])


def stubble_cluster(cv: Cv, x, y, p, R, wet=False):
	n = 2 + int(p * 3)
	h = 1 + int(p * 4)
	for k in range(n):
		sx = x + k * (1 + int(p > 0.6)) - n // 2
		hh = h + R.randint(-1, 0)
		cv.vline(sx, y - hh, hh + 1, STRAW["dk"])
		cv.set(sx, y - hh, STRAW["hi"] if k % 2 == 0 else STRAW["base"])
		if hh > 2:
			cv.set(sx, y - hh + 1, STRAW["base"])
		if wet:
			cv.set(sx, y + 1, MUD["water_dk"])
			cv.set(sx, y + 2, STRAW["deep"] if k % 2 else MUD["water_dk"])
		else:
			cv.set(sx + 1, y + 1, MUD["wet_dk"])


# ---------------------------------------------------------------------------- nền

def build_bg() -> Image.Image:
	cv = Cv(W, H, wrap=False)
	R = random.Random(7)
	# 1) trời + mây
	sky_band(cv, SKY, 0, HORIZON + 2)
	cloud(cv, 18, 6, [(10, 10, 7), (20, 7, 9), (32, 6, 9), (44, 9, 8), (54, 12, 6), (30, 12, 8)], CLOUD_WARM, 16)
	cloud(cv, 176, 18, [(8, 8, 5), (16, 5, 6), (25, 7, 5), (16, 9, 5)], CLOUD_WARM, 11)
	cloud(cv, 262, 4, [(10, 12, 7), (22, 8, 9), (35, 6, 10), (48, 9, 8), (60, 12, 7), (40, 13, 8)], CLOUD_WARM, 17)
	cloud(cv, 352, 26, [(6, 6, 4), (12, 4, 5), (19, 6, 4)], CLOUD_WARM, 8)
	# 2) rặng cây + xóm xa
	far_trees(cv, HORIZON, 3, FAR_GREEN, h_far=13, h_near=6,
		houses=[(108, 16, "roof_red"), (182, 12, "roof_tin"), (286, 18, "roof_thatch"), (330, 13, "roof_red")])
	for (x, hh, ln, sd) in [(18, 34, 0.6, 1), (78, 28, -0.4, 2), (226, 38, 0.5, 3), (252, 30, -0.7, 4), (372, 33, -0.5, 5)]:
		palm_mid(cv, x, HORIZON + 1, hh, ln, sd, dict(trunk="#8d8a72", trunk_dk="#6e6c5e", trunk_hi="#a8a28a",
			leaf="#5f8f5a", leaf_dk="#4a7552", leaf_hi="#86b070", nut="#7a8a40"))
	# 3) đồng xa (trên bờ đê): lúa chín + một thửa còn xanh, bờ ruộng hội tụ
	far_bot = 112

	def green_plot(x, y):
		return 120 <= VP[0] + (x - VP[0]) * (130 - VP[1]) / max(1, (y - VP[1])) < 230

	rice_field(cv, 0, W, HORIZON + 1, far_bot, G, 21, allow=lambda x, y: not green_plot(x, y))
	rice_field(cv, 0, W, HORIZON + 1, far_bot, GREENP, 22, allow=green_plot)
	# bờ ruộng hội tụ + một bờ ngang
	for xb in (-260, -40, 120, 230, 330, 520):
		for y in range(HORIZON + 1, far_bot):
			x = VP[0] + (xb - VP[0]) * (y - VP[1]) / (130 - VP[1])
			wv = 1 if y < 80 else 2
			for j in range(wv):
				cv.set(x + j, y, DIKE["top_hi"] if j == 0 else DIKE["top_dk"])
			if h2(int(x), y, 5) > 0.7:
				cv.set(x - 1, y, DIKE["grass"])
	for x in range(W):
		y = 77 + int(round(per(x, W, [(0.6, 3, 0.2)])))
		cv.set(x, y, DIKE["top_hi"])
		cv.set(x, y + 1, DIKE["top_dk"])
	# chòi, đống rơm, cờ, bù nhìn, miếu
	field_hut(cv, 132, 75)
	haystack(cv, 300, 79, 11, 7)
	haystack(cv, 314, 81, 9, 6)
	haystack(cv, 32, 74, 9, 6)
	bird_flag(cv, 208, 84, ["#e0483c", "#f2c844"])
	bird_flag(cv, 352, 80, ["#f2f2ea", "#3b7fd0"])
	bird_flag(cv, 96, 82, ["#3b7fd0", "#e0483c"])
	scarecrow(cv, 262, 90)
	shrine(cv, 166, 77)
	for (x, y) in [(70, 72), (78, 74), (244, 74), (348, 71)]:  # cò xa
		cv.set(x, y, "#ffffff")
		cv.set(x, y - 1, "#ffffff")
		cv.set(x + 1, y - 2, "#e8eef0")
	# 4) ruộng gần (dưới bờ đê): khoảnh đã gặt trước, rồi các hàng lúa (đè lên mép khoảnh)
	draw_patch(cv, R)
	rice_field(cv, 0, W, 86, MUD_TOP, G, 31, allow=lambda x, y: y >= dike_bot(x) - 1 and not in_patch(x, y))
	patch_faces(cv)
	# 5) bờ đê xéo (vẽ đè lên lúa phía trên) + bông lúa phía trước che chân bờ
	draw_dike(cv, R)
	rp = ramp(G)
	for x in range(W):
		yb = int(dike_bot(x))
		if in_patch(x, yb + 1):
			continue
		hh = 1 + int(2 * abs(math.sin(x * 0.9)) + h2(x, 2, 8))
		for j in range(hh):
			cv.set(x, yb - j, rp[5] if j == hh - 1 else rp[4 if (x % 3) else 3])
	# 6) bùn trước mặt
	draw_mud(cv, R)
	im = cv.im
	assert im.getextrema()[3][0] == 255, "bg phải đục hoàn toàn"
	return im


def draw_dike(cv: Cv, R):
	for x in range(W):
		t = dike_top(x)
		yt = int(math.floor(t))
		for y in range(yt, yt + 9):
			r = y - yt
			if r == 0:
				c = DIKE["grass_hi"] if h2(x, 0, 41) > 0.35 else DIKE["grass"]
			elif r == 1:
				c = DIKE["grass"] if h2(x, 1, 41) > 0.5 else DIKE["top_hi"]
			elif r < 6:
				c = DIKE["top"]
				n = vnoise(x, y * 3, 8, W, 13)
				if n > 0.66:
					c = DIKE["top_hi"]
				elif n < 0.3:
					c = DIKE["top_dk"]
				if r == 3 and (x // 7) % 3 != 0:
					c = DIKE["rut"]            # vệt mòn lối đi
			elif r == 6:
				c = DIKE["grass_dk"] if h2(x, 6, 2) > 0.4 else DIKE["face"]
			elif r == 7:
				c = DIKE["face"]
			else:
				c = DIKE["face_dk"]
			cv.set(x, y, c)
		# cỏ lún phún mép trên và mép trước
		if h2(x, 9, 4) > 0.55:
			cv.set(x, yt - 1, DIKE["grass"])
			if h2(x, 10, 4) > 0.6:
				cv.set(x, yt - 2, DIKE["grass_hi"])
		if h2(x, 11, 4) > 0.5:
			cv.set(x, yt + 6, DIKE["grass"])
			cv.set(x, yt + 5, DIKE["grass_hi"] if h2(x, 12, 4) > 0.5 else DIKE["top"])
		if h2(x, 15, 3) > 0.94:
			cv.set(x, yt + 2, R.choice(["#f6e05a", "#ffffff", "#f39ac0"]))
		if h2(x, 16, 3) > 0.9:
			cv.set(x, yt + 4, "#ddc89c")
	# vết chân trâu trên lối
	for x in range(64, 220, 9):
		y = int(dike_top(x)) + 3 + (x // 9) % 2
		cv.set(x, y, DIKE["rut"])
		cv.set(x + 1, y, DIKE["face"])


def draw_patch(cv: Cv, R):
	"""Khoảnh đã gặt: bùn ướt, nước đọng soi trời, gốc rạ theo hàng, đống lúa bó."""
	for x in range(W):
		r = (int(dike_bot(x)), patch_bot(x))
		for y in range(r[0], r[1]):
			if not in_patch(x, y):
				continue
			p = depth(y)
			n = vnoise(x * 0.7, y * 2.2, 18, W, 61)
			if n > 0.55:
				c = C(MUD["water_sky"]) if dith(x, y, clamp((n - 0.55) * 3)) else C(MUD["water"])
				if n > 0.8:
					c = C(MUD["water_hi"]) if (x + y) % 7 == 0 else c
			elif n > 0.47:
				c = C(MUD["wet"])
			else:
				c = C(MUD["base"]) if dith(x, y, clamp(0.5 - n)) else C(MUD["lt"])
			cv.set(x, y, c)
		# bóng đê đổ xuống mép trên
		if in_patch(x, r[0] + 1):
			cv.set(x, r[0], MUD["rim_dk"])
			cv.set(x, r[0] + 1, MUD["wet_dk"] if h2(x, 3, 4) > 0.4 else MUD["wet"])
	# gốc rạ theo hàng phối cảnh
	y = 100.0
	while y < 152:
		p = depth(y)
		step = 4 + p * 7
		x = 120 + (int(y) * 7) % 5
		while x < 360:
			if in_patch(x, y) and in_patch(x, y - 2):
				n = vnoise(x * 0.7, y * 2.2, 18, W, 61)
				stubble_cluster(cv, int(x), int(y), p * 0.7, R, wet=n > 0.55)
			x += step * R.uniform(0.8, 1.3)
		y += 2 + p * 3
	# đống bó lúa xếp chờ gánh
	for (x, y, fl) in [(284, 120, False), (290, 118, True), (287, 116, False), (176, 136, False), (196, 141, True)]:
		sheaf(cv, x, y, fl)
	# nón lá + đòn gánh để trên đống lúa
	cv.hline(279, 114, 20, "#9a7448")
	cv.hline(280, 113, 18, "#c49a62")


def patch_faces(cv: Cv):
	"""Vách lúa hai bên khoảnh đã gặt: thân lúa lộ ra; bên trái (khuất nắng) đổ bóng lên bùn."""
	rp = ramp(G)
	for y in range(86, 152):
		l, r = patch_lr(y)
		p = depth(y)
		fw = 1 + int(p * 3)
		for side, ex in ((-1, l), (1, r)):
			xi = int(round(ex))
			if not in_patch(xi + (1 if side < 0 else -1), y):
				continue
			for j in range(fw):
				x = xi + j if side < 0 else xi - j
				if not in_patch(x, y):
					continue
				c = rp[1] if (x + y) % 2 else rp[2]
				if side > 0:
					c = rp[3] if (x + y) % 2 else rp[2]
				if j == fw - 1:
					c = rp[0] if side < 0 else rp[2]
				cv.set(x, y, c)
			if side < 0:
				for j in range(fw, fw + 2 + int(p * 2)):
					x = xi + j
					if in_patch(x, y):
						c = cv.get(x, y)
						cv.set(x, y, mix(c, C("#3a2a3a"), 0.35))


def draw_mud(cv: Cv, R):
	top = MUD_TOP
	for y in range(top, H):
		p = (y - top) / (H - top)
		for x in range(W):
			n = vnoise(x * 0.6, y * 1.6, 20, W, 73)
			n2 = vnoise(x, y * 3, 6, W, 74)
			if n > 0.62:
				c = MUD["dry"] if n2 > 0.4 else MUD["lt"]
				if n > 0.72 and n2 > 0.7:
					c = MUD["dry_hi"]
			elif n > 0.4:
				c = MUD["base"] if n2 > 0.35 else MUD["lt"]
			elif n > 0.26:
				c = MUD["wet"] if n2 > 0.25 else MUD["base"]
			else:
				c = MUD["wet_dk"] if n2 > 0.45 else MUD["wet"]
			cv.set(x, y, c)
	# mép bùn sát lúa (ướt, tối)
	for x in range(W):
		cv.set(x, top, MUD["wet_dk"])
		if h2(x, 1, 9) > 0.4:
			cv.set(x, top + 1, MUD["wet"])
	# chiếu để đống lúa (dưới PILE)
	mat(cv, PILE[0] - 22, PILE[1] - 7, 46, 12)
	# vũng nước
	for (cx, cy, rx, ry) in [(30, 186, 16, 3), (150, 196, 22, 4), (232, 208, 26, 4), (64, 207, 14, 3),
			(300, 199, 12, 3), (372, 186, 10, 2.5), (110, 186, 8, 2), (205, 186, 7, 2)]:
		puddle(cv, cx, cy, rx, ry, R)
	# gốc rạ theo hàng (phối cảnh)
	y = top + 3.0
	while y < H:
		p = (y - top) / (H - top)
		step = 9 + p * 13
		x = R.random() * step
		while x < W:
			xi, yi = int(x), int(y)
			if R.random() < 0.3:
				x += step
				continue
			if not (PILE[0] - 24 <= xi <= PILE[0] + 26 and PILE[1] - 9 <= yi <= PILE[1] + 6):
				wet = cv.get(xi, yi + 1)[:3] in (C(MUD["water"])[:3], C(MUD["water_sky"])[:3], C(MUD["water_dk"])[:3])
				stubble_cluster(cv, xi, yi, 0.35 + p * 0.5, R, wet)
			x += step * R.uniform(0.7, 1.3)
		y += 5 + p * 6
	# vết chân trâu + rơm rơi
	for k in range(9):
		x = 12 + k * 13 + (k % 2) * 3
		y = 196 + (k % 3) * 5
		cv.ellipse(x, y, 1.6, 1.0, MUD["wet_dk"])
		cv.set(x - 1, y - 1, MUD["rim_lt"])
	for _ in range(70):
		x = R.randrange(W)
		y = R.randint(top + 2, H - 2)
		if PILE[0] - 24 <= x <= PILE[0] + 26 and PILE[1] - 9 <= y <= PILE[1] + 6:
			continue
		ln = R.randint(2, 4)
		d = R.choice([-1, 1])
		for i in range(ln):
			cv.set(x + i, y + (i * d) // 2, STRAW["hi"] if i == 0 else STRAW["base"])
	# cỏ dại ở hai góc dưới
	for (x0, x1) in [(0, 22), (360, 384)]:
		for x in range(x0, x1):
			hgt = int(3 + 4 * h2(x, 0, 8))
			for j in range(hgt):
				cv.set(x + (j // 3) * (1 if x % 2 else -1), H - 1 - j, "#5f9a3a" if j < hgt - 1 else "#9ccf5c")
	# chuồn chuồn
	for (x, y) in [(58, 168), (286, 160)]:
		cv.hline(x - 2, y, 5, (210, 230, 240, 200))
		cv.set(x, y, "#c84a2a")
		cv.hline(x, y + 1, 3, "#c84a2a")
	# bình nước + thúng ở góc phải
	jug(cv, 368, 204)


def mat(cv: Cv, x, y, w, h):
	"""Chiếu cói trải dưới đống lúa: đan chéo, mép viền, bóng đổ."""
	for yy in range(y + 1, y + h + 2):
		cv.hline(x + 2, yy, w, (40, 26, 20, 90))
	for yy in range(y, y + h):
		for xx in range(x, x + w):
			k = ((xx - x) // 2 + (yy - y)) % 4
			c = "#d9bf86" if k < 2 else "#c4a66c"
			if (xx - x) % 6 == 0:
				c = "#b8975e"
			if yy == y:
				c = "#e8d4a0"
			if yy == y + h - 1 or xx == x + w - 1:
				c = "#9a7a4a"
			if xx == x:
				c = "#e0c890"
			cv.set(xx, yy, c)
	for xx in range(x - 1, x + w + 1, 3):
		cv.set(xx, y + h, "#a8844e")


def jug(cv: Cv, x, y):
	"""Thúng tre đựng cơm nước + nón lá để bên cạnh, có bóng đổ."""
	cv.ellipse(x + 2, y + 1, 9, 2, (40, 26, 30, 110))
	for yy in range(y - 6, y + 1):
		half = 7 - (y - yy) // 3
		for xx in range(x - half, x + half + 1):
			c = "#c9a060" if (xx + yy * 2) % 4 else "#a88048"
			if xx > x + half - 3:
				c = "#8e6a3a" if (xx + yy) % 2 else "#7e5c34"
			if xx < x - half + 2:
				c = "#dcb878"
			cv.set(xx, yy, c)
	cv.hline(x - 7, y - 7, 15, "#e8c890")
	cv.hline(x - 6, y - 8, 13, "#6a5040")
	cv.hline(x - 4, y - 9, 9, "#f2f0e8")        # khăn phủ
	cv.hline(x - 3, y - 10, 6, "#d8d4e0")
	# nón lá nằm nghiêng
	nx, ny = x - 16, y
	cv.ellipse(nx + 1, ny + 1, 7, 1.5, (40, 26, 30, 100))
	for i in range(5):
		cv.hline(nx - 6 + i, ny - i, 13 - 2 * i, "#fff3c8" if i >= 3 else ("#ecd18c" if i else "#94713f"))
		cv.set(nx + 6 - i, ny - i, "#c09a5c")


# ---------------------------------------------------------------------------- sprite

def build_tuft(f: int) -> Image.Image:
	"""Bụi lúa chín: thân rơm vàng xoè, bông trĩu ra hai bên thành chùm hạt vàng óng; f=1 lắc theo gió."""
	s = Spr(22, 34)
	R = random.Random(5)
	sway = 0.9 * f
	tips = []
	for k in range(-4, 5):
		bx = 11 + k * 0.4
		h = 21 - abs(k) * 1.2 + R.uniform(-0.5, 0.5)
		tip = (11 + k * 1.25 + sway * (0.6 + abs(k) * 0.1), 33 - h)
		tips.append((k, bx, tip))
	# lá dài (phía sau)
	for k, lx, ln in [(-1, 3, 16), (1, 19, 15), (-1, 6, 21), (1, 16, 20)]:
		s.line([(11 + k, 33), (lx + sway, 33 - ln), (lx + sway + k * 2, 33 - ln + 4)], "#8e9238" if k < 0 else "#a8a844")
	for k, bx, tip in tips:
		s.line([(bx, 33), tip], ("#a08834", "#c4a648", "#b49a40")[abs(k) % 3])
	# bông trĩu: ngoài trước, giữa sau cùng (nằm trên)
	order = sorted(tips, key=lambda t: -abs(t[0]))
	for k, bx, tip in order:
		ds = [1 if k > 0 else -1] if k else [-1, 1]
		for d in ds:
			L = 10 - abs(k) * 0.5
			for i in range(int(L) + 1):
				t = i / L
				gx = tip[0] + d * (i * 0.5 + 0.5)
				gy = tip[1] + t * t * 8.5 + i * 0.3
				s.px(gx, gy - 1, "#fff2b0" if i < 3 else "#f9dc72")
				s.px(gx, gy, "#f0c650" if i % 2 else "#e2b440")
				s.px(gx + d, gy, "#d4a336" if i % 2 == 0 else "#c8962e")
				if i % 2 == 0:
					s.px(gx + d, gy + 1, "#9c7428")
		s.px(tip[0], tip[1] - 1, "#fff8d0")
	# gốc khóm
	s.poly([(7, 34), (9, 27), (13, 27), (15, 34)], "#8a7430", "#b09a44", "#5e4a24")
	for (x, y) in [(10, 29), (12, 30), (9, 32), (13, 32)]:
		s.px(x, y, "#c4aa50")
	return s.image(out_col="#5a3a14")


def build_stubble() -> Image.Image:
	s = Spr(16, 6)
	s.rect(1, 4, 15, 6, "#5e4230")
	s.rect(2, 4, 14, 5, "#74553a")
	for k, x in enumerate(range(2, 14, 2)):
		top = 1 + (k * 7) % 3
		s.line([(x, 5), (x, top)], "#a8843e")
		s.px(x, top, "#f2dc92")
		s.px(x + 1, top + 1 if top < 4 else top, "#d6b464")
	return sel_outline(Image.fromarray(s.rgba, "RGBA"), "#4a2e14", k=0.55)


def build_bundle() -> Image.Image:
	s = Spr(22, 11)
	s.poly([(1, 6), (13, 3), (20, 2), (21, 7), (14, 9), (1, 9)], "#d6b464", "#f2dc92", "#a8843e")
	# đầu bông
	s.poly([(13, 2), (20, 1), (21, 8), (14, 8)], "#e6bb45", "#fff0a8", "#b98a2c")
	for (x, y) in [(15, 3), (17, 4), (19, 3), (16, 6), (18, 7), (20, 5)]:
		s.px(x, y, "#f7d86c")
	for (x, y) in [(16, 4), (18, 5), (20, 7)]:
		s.px(x, y, "#cf9f34")
	# gốc rạ đầu kia
	for y in range(6, 10):
		s.px(1, y, "#a8843e" if y % 2 else "#7a5e30")
	s.line([(2, 7), (12, 5)], "#a8843e")
	# lạt buộc
	s.rect(9, 3, 11, 10, "#7a5224")
	s.px(9, 4, "#a8743e")
	return s.image(out_col="#4a2e14")


def build_sickle() -> Image.Image:
	s = Spr(14, 14)
	# cán gỗ (giữ chỗ cán dưới-trái như bản cũ: x 1..3, y 8..14)
	s.rect(1, 8, 3, 13, "#8a5a32", "#c48d52", "#5e3a22")
	s.px(1, 12, "#5e3a22")
	s.rect(1, 7, 3, 8, "#6a6a72")  # khâu sắt
	# lưỡi cong
	for t in range(0, 15):
		a = math.pi * (0.97 - t / 14 * 0.97)
		s.px(6 + math.cos(a) * 5, 8 - math.sin(a) * 6, "#eef4f6" if t < 9 else "#c8d4dc")
		s.px(6 + math.cos(a) * 4, 8 - math.sin(a) * 5, "#8a96a4")
	s.px(11, 8, "#eef4f6")
	s.px(10, 8, "#6a7684")
	return s.image(out_col="#2e2a3a")


def build_farmers():
	a = [person_bend("#3e6fa8", "#2d2d3a", "reach"), person_bend("#3e6fa8", "#2d2d3a", "cut")]
	b = [person_bend("#b8483a", "#3a2d2a", "cut"), person_bend("#b8483a", "#3a2d2a", "reach")]
	return sheet(a), sheet(b)


def build_buffalo(f: int) -> Image.Image:
	"""Trâu nước nhìn ngang, đầu cúi phải, sừng lưỡi liềm vểnh ra sau; bùn khô bám chân, f=1 vẫy đuôi."""
	s = Spr(44, 28)
	body, hi, sh, deep = "#5c5866", "#7e7886", "#433e54", "#34303f"
	# chân xa
	for x0 in (10, 27):
		s.rect(x0, 16, x0 + 3, 26, deep)
		s.rect(x0, 22, x0 + 3, 26, "#5e4a44")
		s.rect(x0, 25, x0 + 3, 26, "#221c28")
	# đuôi
	if f == 0:
		s.line([(5, 9), (3, 15), (3, 20)], sh)
		s.ell(1, 19, 5, 24, deep)
	else:
		s.line([(5, 9), (2, 13), (0, 16)], sh)
		s.ell(0, 15, 3, 20, deep)
	# thân + u vai + cổ + đầu: một khối, đổ bóng một lần
	m = s._mask(lambda d: (d.ellipse([4, 5, 35, 22], fill=255), d.ellipse([20, 3, 37, 18], fill=255),
		d.ellipse([30, 6, 41, 16], fill=255), d.polygon([(35, 10), (43, 11), (43, 18), (36, 18)], fill=255)))
	s.fill(m, body, hi, sh, sh_w=2)
	# bụng tối (pha điểm ở mép), sống lưng bắt nắng
	for y in range(15, 23):
		for x in range(6, 34):
			if m[y, x] and ((y > 18) or ((x + y) % 2 == 0 and y > 16)):
				s.px(x, y, sh if y < 21 else deep)
	s.line([(11, 6), (20, 5), (28, 4)], "#9a94a2")
	s.px(25, 4, "#b0aab4")
	# bùn khô trên mông
	for (x, y) in [(6, 12), (7, 14), (6, 16), (8, 17), (9, 15), (13, 20), (17, 21), (21, 20)]:
		s.px(x, y, "#8a7260")
	# mõm sáng + mắt + mũi
	s.poly([(37, 12), (43, 12), (43, 18), (38, 18)], "#8a8494", "#a29cac", "#6a6474")
	s.px(42, 15, "#2a2230")
	s.px(40, 17, "#5a5464")
	s.px(36, 10, "#f4f0e8")
	s.px(37, 10, "#1e1a24")
	s.line([(33, 17), (36, 18)], "#d8d0c8")      # vệt trắng cổ
	s.px(34, 18, "#d8d0c8")
	# hàm + tai
	s.line([(31, 15), (35, 18)], sh)
	s.poly([(33, 9), (30, 9), (31, 11), (33, 11)], deep)
	s.px(31, 10, "#6a5e70")
	# sừng lưỡi liềm (một sừng gần, chóp sừng xa ló ra)
	s.px(31, 1, "#a89c88")
	s.px(30, 2, "#8a7e6c")
	s.poly([(35, 8), (37, 7), (37, 4), (35, 2), (32, 0), (30, 0), (33, 2), (35, 5)], "#e8dcc4", "#fff4dc", "#b0a088")
	s.px(30, 0, "#7a6a58")
	s.px(31, 0, "#9a8a74")
	# chân gần
	for x0 in (14, 31):
		s.rect(x0, 17, x0 + 4, 26, body, hi, sh)
		s.rect(x0, 21, x0 + 4, 26, "#6e5848")
		s.px(x0, 21, "#8a7260")
		s.rect(x0, 25, x0 + 4, 26, "#221c28")
	return s.image(out_col="#1e1a28")


def build_egret() -> Image.Image:
	s = Spr(10, 16)
	white, hi, sh = "#f8f8f2", "#ffffff", "#c8cce0"
	s.line([(5, 11), (5, 15)], "#3a3a32")
	s.line([(6, 11), (7, 15)], "#2e2e2a")
	s.ell(1, 5, 9, 12, white, hi, sh)
	s.line([(2, 10), (7, 11)], sh)
	s.line([(7, 6), (8, 4), (7, 2)], white)
	s.ell(5, 0, 9, 4, white, hi)
	s.px(8, 1, "#1e1a24")
	s.px(9, 2, "#f0b030")
	s.px(9, 1, "#f0c040")
	s.px(1, 9, sh)
	s.px(0, 10, sh)
	return s.image(out_col="#3a4458")


def build_egret_fly(f: int) -> Image.Image:
	s = Spr(18, 10)
	white, hi, sh = "#f8f8f2", "#ffffff", "#c8cce0"
	s.line([(1, 6), (5, 6)], "#3a3a32")
	s.ell(4, 4, 14, 8, white, hi, sh)
	s.ell(12, 3, 16, 7, white, hi)
	s.px(16, 5, "#f0b030")
	s.px(17, 5, "#f0b030")
	s.px(14, 4, "#1e1a24")
	if f == 0:
		s.poly([(6, 5), (8, 0), (12, 0), (12, 5)], white, hi, sh)
		s.line([(8, 1), (11, 1)], hi)
	else:
		s.poly([(6, 6), (8, 9), (12, 9), (12, 6)], "#e8e8e2", None, sh)
	return s.image(out_col="#3a4458")


def main():
	save(build_bg(), PAGE, "bg")
	save(sheet([build_tuft(0), build_tuft(1)]), PAGE, "tuft")
	save(build_stubble(), PAGE, "stubble")
	save(build_bundle(), PAGE, "bundle")
	save(build_sickle(), PAGE, "sickle")
	fa, fb = build_farmers()
	save(fa, PAGE, "farmer_a")
	save(fb, PAGE, "farmer_b")
	save(sheet([build_buffalo(0), build_buffalo(1)]), PAGE, "buffalo")
	save(build_egret(), PAGE, "egret")
	save(sheet([build_egret_fly(0), build_egret_fly(1)]), PAGE, "egret_fly")
	print("farm: xong")


if __name__ == "__main__":
	main()
