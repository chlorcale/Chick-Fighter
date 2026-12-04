"""Trang HÁI RAU (game/art/minigames/veg/) vẽ lại kiểu Stardew Valley.

Giữ nguyên kích thước / số khung / chân (veg_game.gd):
  bg.png      384×216  sáng sớm: trời, rặng cây + xóm, kinh nhỏ có cầu khỉ + lục bình, các liếp rau xa theo phối
                       cảnh (cải, hành, rau muống, xà lách, giàn mướp, bù nhìn), liếp trước mặt phủ rơm (khóm rau
                       x = 48 + 24·i, chân y 182), rãnh nước y≈189..194, bờ cỏ + lối mòn (người chơi y 204, rổ x 18)
  plant.png   4×20×22  0 non · 1 chín · 2 úa · 3 gốc vừa hái (chân ở giữa đáy)
  basket.png  22×16    rổ tre đựng rau
  aunt.png    2×24×44  cô Tám: đứng / cúi hái (đứng ở x 300, chân y 128)

Chạy:  python tools/art/minigame_hd/build_veg.py
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fsv_common import (  # noqa: E402
	CLOUD_WARM, FAR_GREEN, H, W, C, Cv, Spr, clamp, cloud, dith, far_trees, h2, mix, palm_mid, per,
	person_bend, person_stand, save, shade, sheet, sky_band, vnoise,
)
from PIL import Image  # noqa: E402

PAGE = "veg"
HORIZON = 74
CANAL = (74, 89)          # mặt kinh xa
BEDS_TOP = 92
FRONT_TOP = 165           # mặt liếp trước
FRONT_EDGE = 184          # mép trước liếp (bắt đầu vách đất)
DITCH = (189, 195)        # rãnh nước
SLOTS = [48 + 24 * i for i in range(13)]
ROW_Y = 182

SKY = [(0, "#5a98d8"), (11, "#6fa9de"), (22, "#89bce2"), (32, "#a6cfe6"), (42, "#c3dfe6"), (51, "#dde8de"),
	(58, "#efe9cf"), (65, "#f7e4c0")]

SOIL = dict(deep="#3a2420", dk="#5a3826", base="#7a4e30", mid="#8e5f3a", lt="#a8774a", hl="#c29462", wet="#4a2e24")
LEAF = dict(deep="#1e4a2c", dk="#2c6a34", base="#3f8a3a", mid="#5aa63e", lt="#7cc24c", hl="#a6dc66", tip="#cdee8a")
GRASS = dict(deep="#2f6526", dk="#3b7a2a", base="#4f9632", lt="#6cb03e", hl="#90c94e", tip="#b6de6e")
WATER = dict(deep="#356f84", mid="#4a8ea4", lt="#6eb0c2", sky="#a6d4dc", hi="#e2f6f4", refl="#3f6e5a")
STRAW = dict(hi="#f2dc92", base="#d6b464", dk="#a8843e")


def depth(y):
	return clamp((y - BEDS_TOP) / (FRONT_TOP - BEDS_TOP))


# ---------------------------------------------------------------------------- cây trồng trên liếp xa

def rosette(cv: Cv, x, y, r, pal=LEAF, light=0):
	"""Khóm cải nhìn chéo: tán tròn bẹt, mép trên-trái sáng, gân sáng, chân tối."""
	ry = max(1.0, r * 0.7)
	for yy in range(int(y - ry * 2), int(y) + 1):
		for xx in range(int(x - r), int(x + r) + 1):
			dx = (xx + 0.5 - x) / r
			dy = (yy + 0.5 - (y - ry)) / ry
			d = dx * dx + dy * dy
			if d > 1.0:
				continue
			s = -dx * 0.5 - dy * 0.85
			c = pal["mid"] if s > 0.25 else (pal["base"] if s > -0.35 else pal["dk"])
			if s > 0.7:
				c = pal["lt"]
			cv.set(xx, yy, c)
	if r >= 3:
		cv.set(x - 1, y - ry * 1.6, pal["hl"])
		cv.line(x, y - ry * 1.2, x - r * 0.5, y - ry * 1.7, pal["lt"])
	cv.set(x, y, pal["deep"])


def spikes(cv: Cv, x, y, h, R):
	for k in range(3):
		hh = h - (k % 2)
		cv.line(x + k - 1, y, x + k - 1 + (k - 1) * 0.3, y - hh, "#4f9a3c" if k != 1 else "#6cb84a")
		cv.set(x + k - 1 + (k - 1) * 0.3, y - hh, "#b6e07a")


def leafy_strip(cv: Cv, x0, x1, y, h, seed, pal=LEAF):
	"""Dải rau muống: lá mũi tên chồng nhau, mấp mô."""
	for x in range(x0, x1):
		top = y - h * (0.6 + 0.4 * abs(math.sin(x * 0.7 + seed)))
		for yy in range(int(top), y + 1):
			d = yy - top
			c = pal["lt"] if d < 1 else (pal["mid"] if d < h * 0.45 else pal["base"])
			if (x + yy) % 5 == 0 and d > 1:
				c = pal["dk"]
			cv.set(x, yy, c)
		if h2(x, y, seed) > 0.8:
			cv.set(x, top - 1, pal["hl"])


def trellis(cv: Cv, x0, x1, foot, h):
	"""Giàn mướp tre: cọc, xà ngang, dây leo, trái mướp thòng, hoa vàng."""
	pole, pole_dk = C("#b89a62"), C("#7a5e3a")
	for x in range(x0, x1 + 1, 9):
		cv.vline(x, foot - h, h + 1, pole)
		cv.vline(x + 1, foot - h + 1, h, pole_dk)
	for y in (foot - h, foot - h + 3):
		cv.hline(x0 - 1, y, x1 - x0 + 3, pole if y == foot - h else pole_dk)
	R = random.Random(3)
	for x in range(x0 - 2, x1 + 3):
		for yy in range(foot - h - 2, foot - h + 4):
			n = vnoise(x, yy * 2, 4, W, 9)
			if n > 0.42:
				cv.set(x, yy, LEAF["mid"] if n > 0.7 else (LEAF["base"] if n > 0.55 else LEAF["dk"]))
		if h2(x, 1, 4) > 0.55:
			ln = int(2 + 5 * h2(x, 2, 4))
			for j in range(ln):
				cv.set(x, foot - h + 3 + j, LEAF["dk"] if j % 2 else LEAF["base"])
	for x in range(x0 + 2, x1, 7):
		ln = R.randint(3, 6)
		cv.vline(x, foot - h + 4, ln, "#7cae4a")
		cv.vline(x + 1, foot - h + 4, ln - 1, "#5a8a3a")
		cv.set(x, foot - h + 3 + ln, "#9cc860")
	for x in range(x0, x1, 5):
		cv.set(x + 2, foot - h - 1, "#f6d84a")
		cv.set(x + 3, foot - h - 2, "#ffec8a")


def scarecrow(cv: Cv, x, foot):
	cv.vline(x, foot - 16, 17, "#7a5634")
	cv.hline(x - 6, foot - 11, 13, "#8a6640")
	cv.rect(x - 3, foot - 11, 7, 7, "#c05a48")
	cv.vline(x + 3, foot - 11, 7, "#8a3a32")
	cv.rect(x - 2, foot - 4, 5, 2, "#d6b464")
	cv.ellipse(x + 0.5, foot - 14, 2.2, 2.2, "#e6d2a0")
	cv.hline(x - 5, foot - 16, 11, "#c09a5c")
	cv.hline(x - 3, foot - 17, 7, "#ecd18c")
	cv.hline(x - 1, foot - 18, 3, "#fff3c8")
	cv.set(x - 6, foot - 10, "#d6b464")
	cv.set(x + 6, foot - 10, "#d6b464")
	# dây kim tuyến đuổi chim
	for i in range(8):
		cv.set(x + 6 + i, foot - 11 + i // 3, "#e8f0f4" if i % 2 else "#a8c0d0")


# ---------------------------------------------------------------------------- nền

def build_bg() -> Image.Image:
	cv = Cv(W, H, wrap=False)
	R = random.Random(11)
	sky_band(cv, SKY, 0, HORIZON + 1)
	cloud(cv, 40, 10, [(9, 9, 6), (18, 6, 8), (29, 6, 8), (39, 9, 6), (24, 10, 7)], CLOUD_WARM, 14)
	cloud(cv, 238, 20, [(8, 9, 6), (18, 6, 7), (28, 5, 8), (38, 8, 6), (47, 10, 5)], CLOUD_WARM, 13)
	cloud(cv, 330, 6, [(6, 6, 4), (13, 4, 5), (20, 6, 4)], CLOUD_WARM, 8)
	far_trees(cv, HORIZON, 6, FAR_GREEN, h_far=14, h_near=7,
		houses=[(64, 15, "roof_tin"), (152, 18, "roof_red"), (268, 14, "roof_thatch")])
	pal_mid = dict(trunk="#8d8a72", trunk_dk="#6e6c5e", trunk_hi="#a8a28a", leaf="#558a52", leaf_dk="#40704a",
		leaf_hi="#7aaa66", nut="#7a8a40")
	for (x, hh, ln, sd) in [(22, 40, 0.5, 11), (112, 32, -0.6, 12), (204, 36, 0.4, 13), (338, 42, -0.5, 14),
			(362, 30, 0.7, 15)]:
		palm_mid(cv, x, HORIZON + 1, hh, ln, sd, pal_mid)
	draw_canal(cv, R)
	draw_far_beds(cv, R)
	draw_front(cv, R)
	im = cv.im
	assert im.getextrema()[3][0] == 255, "bg phải đục hoàn toàn"
	return im


def draw_canal(cv: Cv, R):
	y0, y1 = CANAL
	bands = [(y0, "#3f6e5a"), (y0 + 4, WATER["deep"]), (y0 + 6, WATER["mid"]), (y0 + 10, WATER["lt"]), (y1 - 2, WATER["sky"])]
	for y in range(y0, y1):
		k = max(i for i, (sy, _) in enumerate(bands) if sy <= y)
		c0 = C(bands[k][1])
		nxt = bands[k + 1][0] if k + 1 < len(bands) else 999
		c1 = C(bands[k + 1][1]) if k + 1 < len(bands) else c0
		t = 0.5 if y == nxt - 1 else 0.0
		for x in range(W):
			cv.set(x, y, c1 if dith(x, y, t) else c0)
	# bóng rặng cây in xuống nước
	for x in range(W):
		ln = 3 + int(round(1.5 + per(x, W, [(1.0, 9, 0.3), (0.8, 23, 1.2)]) + (h2(x, 0, 7) - 0.5) * 2))
		for y in range(y0, y0 + max(1, ln)):
			cv.set(x, y, WATER["refl"] if y < y0 + ln - 1 or h2(x, y, 3) > 0.5 else "#4f7e70")
	# gợn sóng
	for _ in range(34):
		y = R.randint(y0 + 5, y1 - 3)
		x = R.randrange(W)
		ln = 2 + (y - y0) // 3 + R.randint(0, 2)
		cv.hline(x, y, ln, WATER["sky"] if y > y0 + 8 else WATER["lt"])
		cv.hline(x + 1, y + 1, max(1, ln - 1), WATER["mid"] if y > y0 + 8 else WATER["deep"])
	for _ in range(14):
		cv.hline(R.randrange(W), R.randint(y0 + 4, y1 - 2), R.randint(1, 2), WATER["hi"])
	# lục bình trôi
	for (x, y, w) in [(30, 85, 9), (96, 82, 6), (186, 86, 11), (318, 84, 7)]:
		for k in range(w):
			for j in (-1, 0):
				if h2(x + k, y + j, 8) > 0.25:
					cv.set(x + k, y + j, "#4c9a3c" if j else "#3a7a34")
			if h2(x + k, y, 9) > 0.55:
				cv.set(x + k, y - 2, "#74bd4c")
		cv.set(x + w // 2, y - 3, "#b39ae2")
		cv.set(x + w // 2 + 1, y - 3, "#8e72c8")
		cv.set(x + w // 2, y - 4, "#d2c2f2")
	# xuồng ba lá neo
	bx, by = 236, 83
	for i in range(16):
		cv.set(bx + i, by, "#5e3a24")
		cv.set(bx + i, by - 1, "#8a5a34" if 1 < i < 14 else "#5e3a24")
	cv.hline(bx + 2, by - 2, 12, "#a8743e")
	cv.hline(bx + 1, by + 1, 14, (30, 60, 70, 140))
	# cầu ván nhỏ ra kinh (bến giặt) + lu nước
	jx, jy = 128, 89
	for x in range(jx, jx + 22):
		cv.set(x, jy - 3, "#c8a26a" if x % 4 else "#8a6a44")
		cv.set(x, jy - 2, "#8a6a44")
	for x in (jx + 1, jx + 9, jx + 20):
		cv.vline(x, jy - 1, 4, "#5e4430")
		cv.set(x, jy + 3, (40, 70, 80, 160))
	cv.hline(jx, jy - 1, 22, (30, 60, 70, 120))
	# bờ kinh gần: cỏ + mép đất
	for x in range(W):
		e = y1 + int(round(per(x, W, [(0.7, 7, 0.2), (0.5, 17, 1.4)])))
		cv.set(x, e - 1, "#3a5a3a")
		for y in range(e, BEDS_TOP + 1):
			cv.set(x, y, GRASS["base"] if h2(x, y, 4) > 0.3 else GRASS["lt"])
		cv.set(x, e, GRASS["hl"])
		if h2(x, 5, 2) > 0.6:
			cv.vline(x, e - 2, 2, GRASS["lt"])
			cv.set(x, e - 3, GRASS["tip"])


BED_ROWS = []


def draw_far_beds(cv: Cv, R):
	"""Các liếp rau chạy ngang theo phối cảnh: mặt liếp, vách trước, rãnh (có rãnh đọng nước), rau trồng hàng."""
	y = float(BEDS_TOP)
	k = 0
	kinds = ["cai", "hanh", "muong", "xalach", "dua", "cai", "muong", "hanh"]
	while y < FRONT_TOP - 9:
		p = depth(y)
		bed_h = 3.0 + p * 10.0
		face_h = 1 + int(p * 2.5)
		fur_h = 1.4 + p * 3.6
		yt = int(round(y))
		yf = int(round(y + bed_h))
		yr = int(round(y + bed_h + face_h + fur_h))
		BED_ROWS.append((yt, yf, yr))
		# rãnh (phía sau liếp này vẽ trước: chính là phần đầu đoạn)
		for yy in range(yt, yf):
			for x in range(W):
				n = vnoise(x, yy * 3, 8, W, 20 + k)
				c = SOIL["mid"] if n > 0.55 else SOIL["base"]
				if yy == yt:
					c = SOIL["hl"] if h2(x, yy, 2) > 0.3 else SOIL["lt"]
				elif (x * 3 + yy * 7) % 11 == 0:
					c = SOIL["lt"]
				cv.set(x, yy, c)
		for yy in range(yf, yf + face_h):
			for x in range(W):
				cv.set(x, yy, SOIL["dk"] if yy == yf or h2(x, yy, 3) > 0.3 else SOIL["base"])
		wet = k % 2 == 1
		for yy in range(yf + face_h, yr):
			for x in range(W):
				if wet and yy >= yr - max(1, int(fur_h * 0.6)) and vnoise(x, k, 20, W, 70) > 0.35:
					c = C(WATER["sky"]) if yy == yr - 1 else C(WATER["lt"])
					if h2(x, yy, 6) > 0.97:
						c = C(WATER["hi"])
				else:
					c = C(SOIL["wet"]) if h2(x, yy, 5) > 0.35 else C(SOIL["deep"])
				cv.set(x, yy, c)
		# rau trên mặt liếp: hai bên lối đi trồng hai thứ khác nhau
		base_y = yt + max(1, int(bed_h * 0.7))
		wx = walk_x(base_y)
		crops(cv, 0, int(wx), base_y, p, kinds[k % len(kinds)], R, k)
		crops(cv, int(wx), W, base_y, p, kinds[(k + 3) % len(kinds)], R, k + 50)
		k += 1
		y = yr
	draw_walk(cv, R)
	# giàn mướp, bụi chuối, bù nhìn
	trellis(cv, 44, 92, 103, 13)
	banana(cv, 16, 98, 1)
	banana(cv, 372, 97, 2)
	scarecrow(cv, 170, 120)
	# bướm trắng trên rau
	for (x, y) in [(120, 140), (214, 108), (88, 116), (248, 150)]:
		cv.set(x, y, "#ffffff")
		cv.set(x + 2, y, "#ffffff")
		cv.set(x + 1, y + 1, "#3a3a3a")
		cv.set(x, y - 1, "#f0f0e8")
	# lối đi dọc chia liếp (bên phải, chỗ cô Tám đứng)
	# đường ống tưới / cọc tre ở đầu liếp
	for (yt, yf, yr) in BED_ROWS:
		p = depth(yt)
		for x in (356,):
			cv.vline(x, yt - int(1 + p * 4), int(1 + p * 4) + 1, "#b89a62")
			cv.set(x, yt - int(1 + p * 4), "#e2cc94")


VPW = (192.0, 40.0)


def walk_x(y: float) -> float:
	"""Tâm lối đi dọc giữa các liếp (hội tụ về xa); cô Tám đứng trên lối này ở (300, 128)."""
	return VPW[0] + (345 - VPW[0]) * (y - VPW[1]) / (FRONT_TOP - VPW[1])


def draw_walk(cv: Cv, R, y0=None, y1=None):
	for y in range(y0 if y0 is not None else BEDS_TOP, y1 if y1 is not None else BED_ROWS[-1][2]):
		p = depth(y)
		c = walk_x(y)
		hw = 1.5 + p * 6.5
		for x in range(int(c - hw), int(c + hw) + 1):
			e = abs(x + 0.5 - c) / hw
			col = "#b8915f" if h2(x, y, 51) > 0.2 else "#a6804f"
			if e > 0.82:
				col = "#8a6a44" if x > c else "#d2ae78"
			if h2(x, y, 52) > 0.97:
				col = "#d9c6a2"
			cv.set(x, y, col)
		if h2(int(c), y, 53) > 0.85 and p > 0.3:
			cv.set(c - 1, y, "#94704a")


def crops(cv: Cv, x0, x1, base_y, p, kind, R, k):
	if kind in ("cai", "xalach"):
		pal = LEAF if kind == "cai" else dict(deep="#3a6a2c", dk="#5a9a3a", base="#7cba48", mid="#9cd05a",
			lt="#bce47a", hl="#dcf4a0")
		step = 3 + p * 8
		x = x0 + R.random() * step
		while x < x1 - 1:
			rosette(cv, x, base_y, (1.2 if kind == "cai" else 1.0) + p * (4.0 if kind == "cai" else 3.2), pal)
			x += step * R.uniform(0.9, 1.1)
	elif kind == "hanh":
		step = 2 + p * 4
		x = x0 + R.random() * step
		while x < x1 - 1:
			spikes(cv, int(x), base_y, int(2 + p * 7), R)
			x += step * R.uniform(0.8, 1.2)
	elif kind == "dua":           # dưa leo bò trên mặt liếp, hoa vàng
		leafy_strip(cv, x0, x1, base_y, max(1, int(1 + p * 3)), k, LEAF)
		for x in range(x0 + 2, x1 - 1, max(3, int(6 + p * 6))):
			cv.set(x, base_y - int(1 + p * 3), "#f6d84a")
	else:
		leafy_strip(cv, x0, x1, base_y, max(1, int(1.5 + p * 4.5)), k)


def banana(cv: Cv, x, foot, seed):
	"""Bụi chuối: thân giả xanh nhạt có vệt nâu, tàu lá to bản rủ xuống, mép rách."""
	R = random.Random(seed)
	cv.ellipse(x + 2, foot + 1, 9, 1.6, (30, 50, 30, 110))
	for k, (dx, h) in enumerate([(-5, 17), (1, 24), (7, 14)]):
		top = (x + dx + 1, foot - h)
		for ang, ln in [(-2.75, 15), (-0.4, 16), (-2.0, 13), (-1.15, 13)]:
			a = ang + R.uniform(-0.12, 0.12)
			for s_ in range(ln):
				t = s_ / ln
				px_ = top[0] + math.cos(a) * s_
				py_ = top[1] + math.sin(a) * s_ * 0.55 + t * t * 8
				w = 3.5 * math.sin(math.pi * min(1.0, t * 1.1 + 0.08))
				for j in range(-int(w), int(w) + 1):
					if abs(j) == int(w) and (s_ * 3 + j) % 5 == 0:
						continue              # mép lá rách
					c = "#6cb44e" if j < 0 else "#4a8e3e"
					if j == 0:
						c = "#b4dc7c"
					if abs(j) == int(w) and j > 0:
						c = "#3a7036"
					cv.set(px_, py_ + j * 0.8, c)
		cv.rect(x + dx, foot - h, 3, h, "#9cbc64")
		cv.vline(x + dx + 2, foot - h, h, "#6e8e46")
		cv.vline(x + dx, foot - h, h, "#bcd888")
		for yy in range(foot - h + 3, foot, 5):
			cv.set(x + dx + 1, yy, "#8a6a44")
	# buồng chuối + bắp chuối
	cv.ellipse(x + 3, foot - 13, 2.5, 3, "#7a9a3a")
	cv.set(x + 2, foot - 15, "#b4cc66")
	cv.ellipse(x + 4, foot - 9, 1.5, 2, "#8a3a4a")


def draw_front(cv: Cv, R):
	"""Liếp trước mặt: mặt đất tơi phủ rơm, hốc trồng ở từng ô; vách đất; rãnh nước; bờ cỏ + lối mòn."""
	top, edge = FRONT_TOP, FRONT_EDGE
	# rãnh trước liếp trước (sau lưng mặt liếp): đất ướt + vệt nước
	for y in range(BED_ROWS[-1][2], top):
		for x in range(W):
			c = C(SOIL["deep"]) if h2(x, y, 9) > 0.4 else C(SOIL["wet"])
			if y >= top - 2 and vnoise(x, 0, 24, W, 61) > 0.45:
				c = C(WATER["sky"]) if y == top - 1 else C(WATER["lt"])
			cv.set(x, y, c)
	draw_walk(cv, R, BED_ROWS[-1][2], top)
	# mặt liếp
	for y in range(top, edge):
		t = (y - top) / (edge - top)
		for x in range(W):
			n = vnoise(x * 0.8, y * 2, 10, W, 31)
			n2 = h2(x, y, 32)
			c = SOIL["base"] if n > 0.45 else SOIL["mid"]
			if n2 > 0.86:
				c = SOIL["lt"]
			elif n2 < 0.1:
				c = SOIL["dk"]
			if y == top:
				c = SOIL["hl"]
			elif y == top + 1:
				c = SOIL["lt"]
			cv.set(x, y, c)
		# luống cày: vệt tối nhẹ theo hàng
		if (y - top) % 4 == 3:
			for x in range(W):
				if h2(x, y, 33) > 0.35:
					cv.set(x, y, SOIL["dk"] if t > 0.3 else SOIL["base"])
	# rơm phủ luống
	for _ in range(260):
		x = R.randrange(W)
		y = R.randint(top + 1, edge - 1)
		ln = R.randint(2, 4)
		d = R.choice([-1, 0, 1])
		for i in range(ln):
			cv.set(x + i, y + (i * d) // 2, STRAW["hi"] if i == 0 else (STRAW["base"] if i < 2 else STRAW["dk"]))
	# hốc trồng dưới từng khóm (chỗ đất vun)
	for sx in SLOTS:
		cv.ellipse(sx + 0.5, ROW_Y - 0.5, 8, 2.2, SOIL["dk"])
		cv.ellipse(sx + 0.5, ROW_Y - 1.0, 7, 1.6, SOIL["base"])
		cv.hline(sx - 5, ROW_Y - 2, 7, SOIL["lt"])
	# cọc tre + dây ở hai đầu liếp
	for x in (28, 356):
		cv.vline(x, top - 10, 16, "#b89a62")
		cv.vline(x + 1, top - 9, 15, "#7a5e3a")
		cv.set(x, top - 10, "#e2cc94")
	for x in range(29, 356):
		cv.set(x, top - 8 + int(1.5 * math.sin((x - 29) / 327 * math.pi)), (232, 226, 210, 170))
	# vách đất trước liếp
	for y in range(edge, DITCH[0]):
		for x in range(W):
			c = SOIL["dk"] if (y - edge) < 2 else SOIL["deep"]
			if y == edge:
				c = SOIL["mid"] if h2(x, y, 3) > 0.3 else SOIL["base"]
			if h2(x, y, 34) > 0.9:
				c = "#6a4a30"
			cv.set(x, y, c)
		for x in range(W):
			if h2(x, 7, 35) > 0.93:
				cv.vline(x, edge + 1, 2 + int(h2(x, 8, 35) * 3), "#c4b496")   # rễ
	# rãnh nước (soi trời, bóng vách)
	y0, y1 = DITCH
	rows = [WATER["deep"], WATER["mid"], WATER["mid"], WATER["lt"], WATER["lt"], WATER["sky"]]
	for y in range(y0, y1):
		c0 = C(rows[min(len(rows) - 1, y - y0)])
		for x in range(W):
			c = c0
			if y == y0 + 2 and dith(x, y, 0.5):
				c = C(WATER["lt"])
			cv.set(x, y, c)
	for _ in range(26):
		x = R.randrange(W)
		y = R.randint(y0 + 1, y1 - 2)
		cv.hline(x, y, R.randint(2, 6), WATER["hi"] if R.random() < 0.4 else WATER["lt"])
	for (x, w) in [(70, 8), (210, 6), (330, 10)]:          # bèo
		for k in range(w):
			if h2(x + k, 2, 6) > 0.3:
				cv.set(x + k, y0 + 2 + (k % 2), "#6cb03e")
	# bờ cỏ + lối mòn
	for y in range(y1, H):
		for x in range(W):
			n = vnoise(x, y * 2, 8, W, 41)
			c = GRASS["base"]
			if n > 0.66:
				c = GRASS["lt"]
			elif n < 0.3:
				c = GRASS["dk"]
			cv.set(x, y, c)
	for x in range(W):
		cv.set(x, y1, GRASS["hl"])
		if h2(x, 0, 42) > 0.5:
			cv.set(x, y1 - 1, GRASS["lt"])
			if h2(x, 1, 42) > 0.6:
				cv.set(x, y1 - 2, GRASS["tip"])
	# lối mòn đất nơi người chơi đi (y≈198..211)
	for x in range(W):
		a = 199 + int(round(per(x, W, [(0.8, 5, 0.3), (0.5, 13, 1.7)])))
		b = 211 + int(round(per(x, W, [(0.7, 6, 1.1), (0.5, 15, 0.2)])))
		for y in range(a, b):
			c = "#b8915f" if h2(x, y, 43) > 0.25 else "#a6804f"
			if y == a:
				c = "#94704a"
			elif y == b - 1:
				c = "#d2ae78"
			if h2(x, y, 44) > 0.96:
				c = "#d9c6a2"
			cv.set(x, y, c)
	# khóm cỏ chữ V + hoa dại
	for _ in range(90):
		x = R.randrange(W)
		y = R.choice([R.randint(y1 + 2, 198), R.randint(212, H - 1)])
		cv.set(x, y, GRASS["dk"])
		cv.set(x - 1, y - 1, GRASS["lt"])
		cv.set(x + 1, y - 1, GRASS["lt"])
		cv.set(x, y - 2, GRASS["tip"])
	for _ in range(22):
		x = R.randrange(W)
		y = R.choice([R.randint(y1 + 2, 197), R.randint(213, H - 2)])
		c = R.choice(["#f6e05a", "#f39ac0", "#ffffff", "#c9a0ef"])
		cv.set(x, y, c)
		cv.set(x, y + 1, GRASS["deep"])
	# bình tưới thiếc ở góc phải
	wc(cv, 372, 213)


def wc(cv: Cv, x, y):
	cv.ellipse(x + 1, y + 1, 7, 1.5, (30, 50, 30, 110))
	cv.rect(x - 4, y - 7, 9, 7, "#9aa8b0")
	cv.vline(x - 4, y - 7, 7, "#c4d0d6")
	cv.vline(x + 4, y - 7, 7, "#6e7c88")
	cv.hline(x - 4, y - 8, 9, "#6e7c88")
	cv.line(x - 4, y - 5, x - 9, y - 9, "#8a98a2")
	cv.set(x - 10, y - 10, "#c4d0d6")
	cv.line(x - 2, y - 9, x + 2, y - 11, "#6e7c88")
	cv.line(x + 2, y - 11, x + 4, y - 8, "#6e7c88")


# ---------------------------------------------------------------------------- sprite

def mound(s: Spr, w=14):
	"""Ụ đất vun dưới khóm rau (đáy ảnh)."""
	s.ell(10 - w // 2, 18, 10 + w // 2, 23, SOIL["base"], SOIL["lt"], SOIL["dk"])
	s.px(6, 19, STRAW["base"])
	s.px(13, 20, STRAW["hi"])


def plant_frame(f: int) -> Image.Image:
	s = Spr(20, 22)
	R = random.Random(40 + f)
	if f == 0:      # non: vài cây con 2 lá
		mound(s, 12)
		for (x, h, lean) in [(7, 5, -1), (10, 7, 0), (13, 5, 1)]:
			s.line([(x, 20), (x + lean * 0.5, 20 - h)], "#6cb84a")
			s.ell(x + lean - 3, 20 - h - 2, x + lean + 1, 20 - h + 1, LEAF["lt"], LEAF["hl"], LEAF["base"])
			s.ell(x + lean, 20 - h - 3, x + lean + 4, 20 - h, LEAF["mid"], LEAF["hl"], LEAF["base"])
	elif f == 1:    # chín: khóm cải ngọt xanh đậm, bẹ trắng
		mound(s, 16)
		for k in range(-3, 4):
			s.line([(10 + k * 0.4, 20), (10 + k * 1.2, 13)], "#d8ecc0" if k % 2 else "#b8d8a0")
		leaves = [(-7, 6, -1), (6, 6, 1), (-5, 2, -1), (4, 2, 1), (-2, 0, 0), (1, 1, 0)]
		for (dx, top, d) in leaves:
			cx = 10 + dx
			s.ell(cx - 4, top, cx + 4, top + 11, LEAF["base"], LEAF["lt"], LEAF["dk"])
			s.line([(cx + d, top + 2), (10 + dx * 0.4, 17)], "#bfe39a")
		s.ell(7, 0, 14, 8, LEAF["mid"], LEAF["hl"], LEAF["base"])
		s.line([(10, 2), (10, 9)], "#d8f0b0")
		s.px(8, 2, LEAF["tip"])
		s.px(4, 8, LEAF["hl"])
		s.px(15, 9, LEAF["lt"])
	elif f == 2:    # úa: lá vàng rũ, mép nâu
		mound(s, 16)
		for k in range(-3, 4):
			s.line([(10 + k * 0.4, 20), (10 + k * 1.6, 15)], "#b8a858")
		for (dx, top, d) in [(-6, 11, -1), (6, 11, 1), (-3, 9, -1), (3, 8, 1)]:
			cx = 10 + dx
			s.ell(cx - 4, top, cx + 4, top + 7, "#c4ac48", "#e0cc6a", "#8e7a32")
			s.px(cx + d * 3, top + 5, "#7a5a2a")
			s.px(cx + d * 2, top + 6, "#9a6a34")
		s.ell(7, 8, 13, 14, "#a8a04a", "#d0c46a", "#7a7430")
		s.px(9, 9, "#e8dc84")
	else:           # vừa hái: gốc bẹ trắng bị cắt + lá rơi
		mound(s, 14)
		for x in (7, 9, 11, 13):
			s.rect(x, 16, x + 2, 20, "#cfe6b0", "#eef8dc", "#94b878")
			s.px(x, 16, "#f6fbe8")
		s.ell(2, 18, 7, 21, LEAF["base"], LEAF["lt"], LEAF["dk"])
		s.px(15, 20, LEAF["mid"])
		s.px(16, 19, LEAF["lt"])
	return s.image(out_col="#26301e")


def build_basket() -> Image.Image:
	s = Spr(22, 16)
	# rau trong rổ (phía sau)
	s.ell(1, 0, 12, 8, LEAF["base"], LEAF["lt"], LEAF["dk"])
	s.ell(9, 1, 21, 8, LEAF["mid"], LEAF["hl"], LEAF["base"])
	s.ell(5, 2, 15, 7, LEAF["lt"], LEAF["tip"], LEAF["mid"])
	for x in (4, 9, 15):
		s.line([(x, 3), (x + 1, 6)], "#d8ecc0")
	# rổ tre đan
	s.poly([(0, 6), (21, 6), (19, 15), (2, 15)], "#c9a060", "#e2c084", "#8e6a3a")
	for y in range(8, 15, 2):
		for x in range(2, 20):
			if (x + y) % 4 == 0:
				s.px(x, y, "#a88048")
	for x in range(3, 19, 3):
		s.line([(x, 7), (x + 0.3, 14)], "#b08a50")
	s.line([(0, 6), (21, 6)], "#f0d49a")
	s.line([(1, 7), (20, 7)], "#a07a44")
	return s.image()


def build_aunt():
	shirt, pants = "#c8566a", "#2e2a3c"
	return sheet([person_stand(shirt, pants, basket=("#5aa63e", "#a6dc66")),
		person_bend(shirt, pants, "pick", legs_mud=False)])


def main():
	save(build_bg(), PAGE, "bg")
	save(sheet([plant_frame(i) for i in range(4)]), PAGE, "plant")
	save(build_basket(), PAGE, "basket")
	save(build_aunt(), PAGE, "aunt")
	print("veg: xong")


if __name__ == "__main__":
	main()
