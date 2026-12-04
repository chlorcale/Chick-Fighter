"""Trang CÂU CÁ LÓC – bản HD kiểu Stardew Valley (ghi đè game/art/minigames/fishing/*.png).

Giữ nguyên kích thước / số khung / điểm neo mà fishing_game.gd dùng:
  bg.png        384×216 đục. Mặt kênh từ y=118. Bờ gần bên trái: mặt cỏ y≈146 (người chơi đứng chân (56,156),
                ông hàng xóm chân (30,150)), xô cá miệng ở (16,~169), ghế nhựa 34..52 × 176..190, vách bùn dốc xuống
                nước ở x≈98..126. Phao rơi ở (176,162) – quanh đó để mặt nước trống cho dễ thấy.
  bobber.png    12×12 = 2 khung 6×12 (0 nổi, 1 chìm nửa), neo chân = đáy giữa khung.
  shadow.png    36×10 bóng cá lóc mờ dưới nước (đặt giữa). Đầu cá quay PHẢI để khi lượn sang phải (không lật)
                cá bơi xuôi đầu.
  snakehead.png 36×14 cá lóc bắt lên (đầu trái như bản cũ).
  neighbor.png  giữ nguyên (sprite NPC fisher).

Chạy:  python tools/art/minigame_hd/build_fishing.py
"""
from __future__ import annotations

import math
import random

from PIL import Image

from fb_common import (C, Cv, alpha, dith, h2, hx, mix, pick, poly_fill, ramp, save_png, sel_outline, shade,
	shaded_blob, sheet, tone, vnoise)

W, H = 384, 216
CANAL_Y = 118
PAGE = "fishing"


# ============================================================================ trời + mây

SKY = [(0, "#5893d2"), (14, "#6aa2d8"), (28, "#80b3de"), (42, "#9bc4e2"), (56, "#b6d4e2"), (68, "#cfe0dc"),
	(78, "#e3e6cf"), (88, "#efe6c4")]


def sky(cv: Cv) -> None:
	for y in range(CANAL_Y):
		k = max(i for i, (sy, _) in enumerate(SKY) if sy <= y)
		c0 = hx(SKY[k][1])
		nxt = SKY[k + 1][0] if k + 1 < len(SKY) else 999
		c1 = hx(SKY[k + 1][1]) if k + 1 < len(SKY) else c0
		t = 0.25 if y == nxt - 3 else (0.5 if y == nxt - 2 else (0.75 if y == nxt - 1 else 0.0))
		for x in range(W):
			cv.set(x, y, c1 if dith(x, y, t) else c0)


CLOUD_PAL = [hx("aeb2d2"), hx("c8cce0"), hx("e2e6ee"), hx("f6f6f2"), hx("fffdf4")]


def cloud(cv: Cv, cx: int, cy: int, w: int, seed: int) -> None:
	R = random.Random(seed)
	n = max(3, w // 9)
	circles = []
	for i in range(n):
		t = i / (n - 1) - 0.5
		r = (1.0 - abs(t) * 1.25) * w * 0.2 + R.uniform(2, 4)
		circles.append((cx + t * w * 0.9 + R.uniform(-2, 2), cy - r * 0.45 + R.uniform(-1.5, 1.5), r))
	for i in range(n // 2):
		circles.append((cx + R.uniform(-w * 0.3, w * 0.3), cy - R.uniform(0, 3), R.uniform(3, 6)))
	shaded_blob(cv, circles, CLOUD_PAL, light=(-0.3, -1.0), bias=0.05, flat_bottom=cy + 2)
	# chân mây phẳng, tím nhạt
	xs = [x for x in range(int(cx - w * 0.6), int(cx + w * 0.6)) if cv.get(x, cy + 2) == CLOUD_PAL[0] or
		cv.get(x, cy + 2) == CLOUD_PAL[1]]
	for x in xs:
		if h2(x, cy, seed) > 0.4:
			cv.set(x, cy + 2, CLOUD_PAL[0])


# ============================================================================ bờ bên kia

def haze_line(cv: Cv, base: int, rmin: int, rmax: int, col, hi, seed: int, bottom: int) -> None:
	R = random.Random(seed)
	tops = [999.0] * W
	x = -10
	while x < W + 10:
		r = R.uniform(rmin, rmax)
		cx = x + r
		cy = base + R.uniform(-2, 2)
		for xx in range(int(cx - r), int(cx + r) + 1):
			if 0 <= xx < W:
				d = r * r - (xx + 0.5 - cx) ** 2
				if d > 0:
					tops[xx] = min(tops[xx], cy - math.sqrt(d) * 0.8)
		x += r * R.uniform(1.0, 1.6)
	for xx in range(W):
		t = int(round(tops[xx]))
		for y in range(t, bottom):
			cv.set(xx, y, col)
		cv.set(xx, t, hi)
		if h2(xx, t, seed) > 0.5:
			cv.set(xx, t + 1, hi)


def far_palm_silhouette(cv: Cv, x: int, base: int, h: int, lean: float, col) -> None:
	tx = x
	for i in range(h):
		t = i / h
		tx = x + int(round(lean * t * t * h * 0.22))
		cv.set(tx, base - i, col)
	cy = base - h
	for a in range(7):
		ang = -math.pi + a * math.pi / 6 + (0.1 if a % 2 else -0.1)
		for s in range(1, 7):
			px_ = tx + math.cos(ang) * s
			py_ = cy + math.sin(ang) * s * 0.7 + s * s * 0.06
			cv.set(px_, py_, col)


PALM = dict(trunk=hx("9b8466"), trunk_dk=hx("6d5a4c"), ring=hx("5a4a44"), f0=hx("2f5d3e"), f1=hx("3f7848"),
	f2=hx("5a9650"), f3=hx("7fb45c"), nut=hx("6e6a2e"), nut_hi=hx("a09a40"))


def palm(cv: Cv, x: int, base: int, h: int, lean: float, R, scale: float = 1.0) -> None:
	tx = x
	for i in range(h):
		t = i / h
		tx = x + lean * t * t * h * 0.25
		y = base - i
		ix = int(round(tx))
		cv.set(ix, y, PALM["trunk"])
		cv.set(ix + 1, y, PALM["trunk_dk"])
		if i % 3 == 0:
			cv.set(ix + 1, y, PALM["ring"])
		if i < 3:
			cv.set(ix - 1, y, PALM["trunk_dk"])
			cv.set(ix + 2, y, PALM["ring"])
	cx, cy = int(round(tx)) + 1, base - h
	# quả dừa
	for (dx, dy) in [(-1, 2), (1, 2), (0, 3), (2, 1)]:
		cv.set(cx + dx, cy + dy, PALM["nut"])
	cv.set(cx - 1, cy + 2, PALM["nut_hi"])
	# tàu lá: rủ xuống theo trọng lực, lá chét so le
	fronds = []
	for k in range(9):
		ang = math.pi + k * math.pi / 8 + R.uniform(-0.12, 0.12)
		ln = (11 + R.randint(-1, 2)) * scale
		fronds.append((ang, ln))
	fronds.sort(key=lambda f: -abs(math.sin(f[0])))  # tàu ngang vẽ sau (nằm trên)
	for ang, ln in fronds:
		upper = math.sin(ang) < -0.6
		ux, uy = math.cos(ang), math.sin(ang) * 0.75
		pts = []
		for s in range(1, int(ln) + 1):
			pxx = cx + ux * s
			pyy = cy + uy * s + (s * s) * 0.055 * (1.4 if not upper else 0.7)
			pts.append((pxx, pyy))
		for i, (pxx, pyy) in enumerate(pts):
			t = i / max(1, len(pts) - 1)
			spine = PALM["f2"] if upper else PALM["f1"]
			cv.set(pxx, pyy, spine)
			# lá chét rủ xuống
			hang = 1 + int(2.5 * math.sin(t * math.pi))
			for j in range(1, hang + 1):
				col = PALM["f0"] if j == hang else (PALM["f1"] if not upper else PALM["f2"])
				cv.set(pxx + (0.5 if ux > 0 else -0.5) * (j > 1), pyy + j, col)
			if t < 0.7 and i % 2 == 0:
				cv.set(pxx, pyy - 1, PALM["f3"] if upper or t < 0.35 else PALM["f2"])
	cv.set(cx, cy - 1, PALM["f3"])
	cv.set(cx - 1, cy, PALM["f2"])


def banana(cv: Cv, x: int, base: int, R) -> None:
	pal = [hx("3d7a3a"), hx("559a44"), hx("78b852"), hx("a2d268")]
	for i in range(7):
		cv.set(x, base - i, hx("6f8a4a"))
		cv.set(x + 1, base - i, hx("4f6a3a"))
	for k, (ang, ln) in enumerate([(-2.5, 10), (-0.6, 11), (-1.9, 9), (-1.1, 10), (-2.9, 7), (-0.2, 7)]):
		ux, uy = math.cos(ang), math.sin(ang)
		for s in range(ln):
			t = s / ln
			cx_ = x + ux * s
			cy_ = base - 7 + uy * s + s * s * 0.05
			wdt = 2.2 * math.sin(t * math.pi) + 0.4
			for q in range(-int(wdt), int(wdt) + 1):
				nx, ny = -uy, ux
				px_, py_ = cx_ + nx * q, cy_ + ny * q
				c = pal[2] if q < 0 else pal[1]
				if abs(q) == int(wdt):
					c = pal[0] if q > 0 else pal[1]
				if h2(int(px_), int(py_), 77 + k) > 0.93:
					continue  # lá rách
				cv.set(px_, py_, c)
			cv.set(cx_, cy_, pal[3] if t < 0.6 else pal[2])


def bamboo(cv: Cv, x: int, base: int, h: int, R) -> None:
	for k in range(-3, 4):
		hh = h - abs(k) * 3 + R.randint(-2, 2)
		lean = k * 0.18
		for i in range(hh):
			px_ = x + k * 2 + lean * i * i / hh
			c = hx("8aa45a") if i % 6 else hx("5f7a3e")
			cv.set(px_, base - i, c)
		tx = x + k * 2 + lean * hh
		circles = [(tx + R.uniform(-3, 3), base - hh + R.uniform(-2, 4), R.uniform(2.5, 4)) for _ in range(3)]
		shaded_blob(cv, circles, [hx("3f6e44"), hx("4f8650"), hx("6aa05c"), hx("8cbc6c")], noise_seed=31 + k,
			noise_amt=0.3, cell=2)


def far_bank(cv: Cv) -> None:
	R = random.Random(41)
	# hai lớp rặng cây mờ
	haze_line(cv, 92, 5, 9, hx("a3c2b8"), hx("b9d2c4"), 3, 108)
	for (x, h, ln) in [(18, 24, 0.5), (74, 28, -0.6), (150, 22, 0.4), (214, 30, 0.7), (304, 26, -0.4), (356, 22, 0.5)]:
		far_palm_silhouette(cv, x, 96, h, ln, hx("98b8ad"))
	R2 = random.Random(5)
	x = -6
	while x < W + 6:
		r = R2.uniform(6, 11)
		cy = 101 + R2.uniform(-2, 2)
		circles = [(x + R2.uniform(-2, 2) + dx, cy + R2.uniform(-1, 2) - abs(dx) * 0.2, r * R2.uniform(0.6, 0.85))
			for dx in (-r * 0.5, 0, r * 0.5)]
		shaded_blob(cv, circles, [hx("4f7f6c"), hx("5e8f74"), hx("70a07c"), hx("88b488")], noise_seed=int(x) + 99,
			noise_amt=0.35, cell=3)
		x += r * R2.uniform(1.1, 1.5)
	for x in range(W):
		for y in range(104, 108):
			cv.set(x, y, hx("4f7f6c") if (y > 105 or dith(x, y, 0.5)) else cv.get(x, y))
	bamboo(cv, 20, 106, 26, R)
	bamboo(cv, 352, 106, 22, R)
	banana(cv, 212, 106, R)
	banana(cv, 326, 107, R)
	banana(cv, 100, 107, R)
	for (x, h, ln, sc) in [(46, 40, 0.8, 1.0), (128, 34, -0.7, 0.9), (172, 44, 0.5, 1.05), (300, 38, -0.9, 1.0),
			(372, 30, 0.6, 0.85)]:
		palm(cv, x, 108, h, ln, R, sc)
	# dải cỏ + bờ bùn
	gpal = [hx("4c8040"), hx("5d9446"), hx("73a850"), hx("8cbc5c")]
	for x in range(W):
		top = 106 + int(round(h2(x // 2, 0, 12) * 1.6))
		for y in range(top, 114):
			t = 0.55 + (vnoise(x, y, 5, 4096, 13) - 0.5) * 0.7 - (y - 106) * 0.04
			cv.set(x, y, pick(gpal, t, x, y))
		if h2(x, 1, 14) > 0.6:
			cv.set(x, top - 1, gpal[2])
			if h2(x, 2, 14) > 0.7:
				cv.set(x, top - 2, gpal[3])
	mud = [hx("4a3a38"), hx("5e4a40"), hx("75604a"), hx("8c7656")]
	for x in range(W):
		lip = 113 + int(round(h2(x // 3, 5, 15)))
		for y in range(lip, CANAL_Y):
			t = 0.75 - (y - lip) / 6 + (vnoise(x, y, 3, 4096, 16) - 0.5) * 0.4
			cv.set(x, y, pick(mud, t, x, y))
		cv.set(x, lip, gpal[0] if h2(x, 6, 15) > 0.5 else mud[3])
	# rễ cây lòi ra bờ bùn
	for _ in range(26):
		x = R.randrange(W)
		ln = R.randint(2, 4)
		for i in range(ln):
			cv.set(x + (i // 2) * R.choice([-1, 1]), 114 + i, hx("a08a6a") if i == 0 else hx("3e3030"))


def stilt_hut(cv: Cv) -> None:
	x0, x1 = 238, 288
	wall_top, floor = 82, 99
	# cột nhà sàn (phần trên nước)
	for sx in [240, 252, 264, 276, 287, 297]:
		for y in range(floor + 1, CANAL_Y):
			cv.set(sx, y, hx("6a4a34"))
			cv.set(sx + 1, y, hx("47322c"))
		cv.set(sx, floor + 4, hx("8a6444"))
	# giằng chéo
	cv.line(241, 102, 252, 112, hx("5a4030"))
	cv.line(265, 112, 276, 102, hx("5a4030"))
	# sàn + hiên
	cv.rect(232, floor, 70, 2, hx("8a6444"))
	cv.hline(232, floor, 70, hx("b08454"))
	cv.hline(232, floor + 2, 70, hx("4a3430"))
	for px_ in range(233, 302, 5):
		cv.set(px_, floor + 1, hx("6a4a34"))
	# vách phên tre đan
	for y in range(wall_top, floor):
		for x in range(x0, x1):
			cell = ((x // 2) + (y // 2)) % 2
			c = hx("d4b47a") if cell else hx("c09a62")
			if (x + y) % 4 == 0:
				c = hx("e2c690") if cell else hx("aa8452")
			cv.set(x, y, c)
	for y in range(wall_top, wall_top + 4):  # bóng mái hắt xuống vách
		for x in range(x0, x1):
			if y < wall_top + 2 or dith(x, y, 0.5):
				cv.set(x, y, tone(cv.get(x, y), -2.5))
	for px_ in [x0, 262, x1 - 1]:
		cv.vline(px_, wall_top, floor - wall_top, hx("6b4a30"))
	cv.vline(x1, wall_top, floor - wall_top, hx("4a3430"))
	# cửa sổ chống + cửa ra vô
	cv.rect(244, 87, 12, 7, hx("3a2c34"))
	cv.hline(244, 93, 12, hx("6b4a30"))
	cv.rect(245, 88, 3, 5, hx("4a3a40"))
	for i in range(12):  # tấm che chống lên
		cv.set(243 + i, 85 - i // 4, hx("9a7444"))
		cv.set(243 + i, 86 - i // 4, hx("6b4a30"))
	cv.rect(268, 86, 10, 13, hx("33262e"))
	cv.rect(268, 86, 10, 6, hx("c85a48"))  # rèm vải
	for x in range(268, 278, 2):
		cv.vline(x, 86, 6, hx("a8443c"))
	cv.hline(268, 91, 10, hx("8a3434"))
	cv.vline(267, 85, 14, hx("6b4a30"))
	cv.vline(278, 85, 14, hx("6b4a30"))
	# mái lá dừa nước
	ridge, eave = 62, 83
	for y in range(ridge, eave):
		t = (y - ridge) / (eave - ridge)
		l = 245 - t * 15
		r = 281 + t * 16
		for x in range(int(l), int(r) + 1):
			row = (y - ridge) % 3
			base = hx("c09a58") if row == 0 else (hx("a88446") if row == 1 else hx("94743e"))
			if t < 0.15:
				base = tone(base, 1)
			if x < l + 2:
				base = tone(base, -1.5)
			if (x * 7 + y * 3) % 5 == 0 and row != 2:
				base = hx("d6b46a")
			cv.set(x, y, base)
	cv.hline(243, ridge - 1, 40, hx("7a5a34"))
	cv.hline(244, ridge - 2, 38, hx("94743e"))
	for x in range(246, 282, 6):  # bó buộc nóc
		cv.set(x, ridge - 2, hx("5a4030"))
		cv.set(x, ridge - 1, hx("5a4030"))
	for x in range(229, 299):  # mép lá rủ lởm chởm + bóng dưới mái
		if h2(x, 3, 21) > 0.35:
			cv.set(x, eave, hx("8a6a3a"))
		if h2(x, 4, 21) > 0.7:
			cv.set(x, eave + 1, hx("6e5434"))
	# lu nước + chậu cây trên hiên
	cv.ellipse(293, 95, 3.5, 4, hx("7a4a32"))
	cv.rect(291, 91, 5, 1, hx("5a3428"))
	cv.set(291, 93, hx("b8805a"))
	cv.set(291, 94, hx("a06a48"))
	cv.rect(233, 95, 4, 4, hx("b8603a"))
	for (dx, dy) in [(0, -1), (1, -2), (2, -1), (3, -2), (1, -3)]:
		cv.set(233 + dx, 95 + dy, hx("5aa04a"))
	# đèn lồng đỏ treo hiên
	cv.vline(297, 83, 3, hx("4a3430"))
	cv.rect(296, 86, 3, 4, hx("d8463a"))
	cv.set(296, 86, hx("f08a5a"))
	cv.set(297, 87, hx("ffd27a"))
	cv.hline(296, 90, 3, hx("8a2a2e"))
	cv.set(297, 91, hx("e0b040"))
	# dây phơi đồ
	cv.vline(322, 84, 24, hx("7a5a3a"))
	cv.vline(323, 84, 24, hx("5a4030"))
	for x in range(299, 322):
		cv.set(x, 85 + int(round(math.sin((x - 299) / 23 * math.pi) * 2)), hx("e8e0cc"))
	for (x, w_, h_, c) in [(302, 4, 5, "#3a7ac8"), (308, 3, 6, "#e8d070"), (313, 5, 4, "#d84a5a")]:
		y = 86 + int(round(math.sin((x - 299) / 23 * math.pi) * 2))
		cv.rect(x, y, w_, h_, hx(c))
		cv.vline(x + w_ - 1, y, h_, tone(hx(c), -2))
	# thang xuống nước
	for y in range(floor + 2, CANAL_Y + 1, 3):
		cv.hline(300, y, 4, hx("8a6444"))
	cv.vline(300, floor + 2, CANAL_Y - floor - 1, hx("5a4030"))
	cv.vline(303, floor + 2, CANAL_Y - floor - 1, hx("5a4030"))


def egret(cv: Cv, x: int, foot: int) -> None:
	rows = ["....yy", "...ww.", "...wb.", "...w..", "..ww..", ".wwww.", "wwwwls", ".wlss.", "..k.k.", "..k.k."]
	pal = {"w": hx("f6f4ee"), "l": hx("d6d0e0"), "s": hx("aaa4c2"), "y": hx("e8b83a"), "b": hx("3a3040"),
		"k": hx("3a3434")}
	cv.grid(x - 3, foot - len(rows), rows, pal)


# ============================================================================ mặt kênh

WATER = [(118, "#7fb6b0"), (128, "#6ca8a4"), (142, "#5c9998"), (160, "#4f8a8c"), (182, "#457d82"), (204, "#3d7079")]


def water_base(x: int, y: int):
	k = max(i for i, (sy, _) in enumerate(WATER) if sy <= y)
	c0 = hx(WATER[k][1])
	nxt = WATER[k + 1][0] if k + 1 < len(WATER) else 999
	c1 = hx(WATER[k + 1][1]) if k + 1 < len(WATER) else c0
	t = 0.25 if y == nxt - 3 else (0.5 if y == nxt - 2 else (0.75 if y == nxt - 1 else 0.0))
	return c1 if dith(x, y, t) else c0


def water(cv: Cv, scene_mask) -> None:
	src = cv.im.copy().load()
	refl_dark = hx("2c5560")
	for y in range(CANAL_Y, H):
		r = y - CANAL_Y
		sy = CANAL_Y - 1 - r
		for x in range(W):
			c = water_base(x, y)
			if sy >= 40 and scene_mask[x][sy]:
				off = int(round(math.sin(r * 0.9 + x * 0.045) * min(1.6, 0.25 + r * 0.12)))
				s = src[max(0, min(W - 1, x + off)), sy]
				k = 0.7 * max(0.0, 1.0 - r / 64.0)
				if h2(x // 3 + r * 5, y, 11) < 0.1 + r * 0.008:
					k *= 0.35  # gợn sóng cắt ngang bóng
				k = round(k * 4) / 4.0
				if k > 0:
					c = mix(c, mix(s, refl_dark, 0.5), k)
			cv.set(x, y, c)
	# bóng tối sát bờ bên kia + đường nước
	for x in range(W):
		d = 2 + int(round(h2(x // 2, 9, 31) * 2))
		for y in range(CANAL_Y, CANAL_Y + d):
			cv.set(x, y, tone(cv.get(x, y), -1.6))
		if h2(x // 2, 8, 32) > 0.62:
			cv.set(x, CANAL_Y + d, hx("a9d6cc"))
	R = random.Random(23)
	for _ in range(120):
		y = int(CANAL_Y + 4 + (H - CANAL_Y - 5) * R.random() ** 0.7)
		ln = 2 + (y - CANAL_Y) // 12 + R.randint(0, 3)
		x = R.randrange(-4, W)
		if 150 <= x <= 200 and 152 <= y <= 170:
			continue  # chừa chỗ phao
		hi = mix(water_base(x, y), hx("e4f6ee"), 0.22 + 0.25 * (y - CANAL_Y) / (H - CANAL_Y))
		dk = tone(water_base(x, y + 1), -1.2)
		cv.hline(x, y, ln, hi)
		cv.hline(x + 1, y + 1, max(1, ln - 1), dk)
	for _ in range(40):
		y = R.randint(CANAL_Y + 6, H - 2)
		cv.hline(R.randrange(W), y, R.randint(1, 2), hx("f2f6e4"))


def hut_underwater(cv: Cv) -> None:
	# chân cột ngập nước + gợn quanh cột
	for sx in [240, 252, 264, 276, 287, 297]:
		for y in range(CANAL_Y, CANAL_Y + 4):
			c = mix(hx("47322c"), cv.get(sx, y), (y - CANAL_Y) / 4)
			cv.set(sx, y, c)
		cv.hline(sx - 2, CANAL_Y + 2, 2, hx("b8e0d6"))
		cv.hline(sx + 2, CANAL_Y + 2, 2, hx("b8e0d6"))


def sampan(cv: Cv, x: int, y: int) -> None:
	"""Xuồng ba lá buộc dưới chân thang (nhìn ngang), mép nước ở y."""
	L = 34
	for i in range(L):
		t = i / (L - 1)
		lift = int(round((abs(t - 0.5) * 2) ** 3 * 4))
		top = y - 4 - lift
		cv.set(x + i, top, hx("b08454"))
		for yy in range(top + 1, y + 1):
			cv.set(x + i, yy, hx("6a4430") if yy < y - 1 else hx("4a3030"))
		if i % 7 == 3 and 0.1 < t < 0.9:
			cv.set(x + i, top + 1, hx("8a6444"))
	cv.hline(x + 4, y - 4, L - 8, hx("d2a870"))
	cv.hline(x + 6, y - 3, L - 12, hx("3a2c30"))
	for i in range(2, L - 2):  # bóng xuồng trên nước
		cv.set(x + i, y + 1, tone(cv.get(x + i, y + 1), -2))
		if i % 3:
			cv.set(x + i, y + 2, tone(cv.get(x + i, y + 2), -1))
	cv.line(x - 4, y - 8, x + 2, y - 4, hx("d8c8a0"))  # dây buộc


LEAF = [hx("2a5e38"), hx("37763e"), hx("4b9244"), hx("6aaa50"), hx("92c862")]


def lily_pad(cv: Cv, cx: float, cy: float, rx: float, notch: float, seed: int) -> None:
	ry = rx * 0.36
	for x in range(int(cx - rx) - 1, int(cx + rx) + 2):  # bóng dưới lá
		dx = (x + 0.5 - cx) / rx
		if abs(dx) < 1:
			yb = cy + ry * math.sqrt(1 - dx * dx)
			cv.set(x, int(yb) + 1, tone(cv.get(x, int(yb) + 1), -2))
	for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
		for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
			dx = (x + 0.5 - cx) / rx
			dy = (y + 0.5 - cy) / ry
			d = dx * dx + dy * dy
			if d > 1.0:
				continue
			ang = math.atan2(dy, dx)
			if abs(math.atan2(math.sin(ang - notch), math.cos(ang - notch))) < 0.28 and d > 0.05:
				continue
			t = 0.62 - dy * 0.25 - dx * 0.1 + (h2(x, y, seed) - 0.5) * 0.15
			if d > 0.72 and dy > 0:
				t = 0.08
			elif d > 0.8:
				t = 0.3
			c = pick(LEAF, t, x, y)
			# gân lá
			for k in range(6):
				va = notch + math.pi / 3 * (k + 0.5)
				if abs(math.atan2(math.sin(ang - va), math.cos(ang - va))) < 0.09 and 0.12 < d < 0.75:
					c = LEAF[1]
			cv.set(x, y, c)
	cv.set(cx - rx * 0.35, cy - ry * 0.4, LEAF[4])
	cv.set(cx - rx * 0.35 + 1, cy - ry * 0.4, LEAF[4])


def water_lily(cv: Cv, x: int, y: int, col="#e88ab4") -> None:
	base = hx(col)
	rows = [".l.l.", "lMlMl", "MlylM", ".DDD."]
	cv.grid(x - 2, y - 3, rows, {"l": tone(base, 1.5), "M": base, "D": tone(base, -1.5), "y": hx("f6d84a")})


def lotus(cv: Cv, x: int, water_y: int, h: int) -> None:
	for i in range(h):
		cv.set(x + (1 if i > h * 0.6 else 0), water_y - i, hx("5e8a3e"))
	top = water_y - h
	rows = ["..p..", ".pPp.", "pPwPp", "PpPpP", ".DDD."]
	cv.grid(x - 1, top - 4, rows, {"p": hx("f6a6c0"), "P": hx("e26a90"), "w": hx("ffe0ea"), "D": hx("b84870")})


def hyacinth_mat(cv: Cv, cx: int, cy: int, w: int, seed: int) -> None:
	R = random.Random(seed)
	pal = [hx("1f4e30"), hx("2c6a38"), hx("3f8a40"), hx("5ea84c"), hx("8ccc66")]
	for x in range(cx - w // 2 - 1, cx + w // 2 + 2):  # bóng trên nước
		cv.set(x, cy + 3, tone(cv.get(x, cy + 3), -2))
	circles = []
	for i in range(max(3, w // 3)):
		circles.append((cx + R.uniform(-w / 2, w / 2), cy + R.uniform(-2, 1.5), R.uniform(2.0, 3.2)))
	circles.sort(key=lambda c: c[1])
	for c in circles:
		shaded_blob(cv, [c], pal, light=(-0.5, -0.9), noise_seed=seed, noise_amt=0.1)
	for _ in range(max(1, w // 6)):
		fx = cx + R.randint(-w // 3, w // 3)
		fy = cy - 3 - R.randint(0, 1)
		cv.set(fx, fy + 1, hx("4a8a3a"))
		cv.set(fx, fy, hx("8e72c8"))
		cv.set(fx + 1, fy, hx("b39ae2"))
		cv.set(fx, fy - 1, hx("d4c4f4"))
		cv.set(fx + 1, fy - 1, hx("b39ae2"))
		cv.set(fx, fy - 2, hx("b39ae2"))
		cv.set(fx + 1, fy - 1 + 1, hx("f6d84a"))


def dragonfly(cv: Cv, x: int, y: int) -> None:
	cv.hline(x, y, 6, hx("2f7ac0"))
	cv.set(x, y, hx("1e4a7a"))
	cv.set(x + 5, y, hx("74c0f0"))
	for dx in (2, 3):
		cv.set(x + dx, y - 1, (226, 240, 250, 200))
		cv.set(x + dx, y + 1, (226, 240, 250, 170))
	cv.set(x + 1, y - 2, (226, 240, 250, 150))
	cv.set(x + 4, y - 2, (226, 240, 250, 150))


# ============================================================================ bờ gần (trái, phía trước)

def top_y(x: float) -> float:
	return 146 + (max(0.0, x - 58) / 40) ** 1.7 * 14


def grass_edge(y: float) -> float:
	"""Mép phải mặt cỏ (chỗ bắt đầu vách bùn) theo y."""
	return 98 - (y - 160) * 0.3 + math.sin(y * 0.35) * 1.2


def water_edge(y: float) -> float:
	return 98 + (y - 160) * 0.5 + math.sin(y * 0.21) * 1.5 + (h2(int(y) // 3, 0, 61) - 0.5) * 2


GRASS = [hx("356e34"), hx("427f38"), hx("54943e"), hx("6aa846"), hx("84bc50"), hx("a2d060")]
DIRT = [hx("3e2c2c"), hx("54392e"), hx("6c4a34"), hx("84603e"), hx("9c7a4c"), hx("b8955e")]


def near_bank() -> Cv:
	cv = Cv(W, H, wrap=False)
	R = random.Random(9)
	# mặt cỏ
	for y in range(140, H):
		for x in range(0, 112):
			if y < top_y(x):
				continue
			ge = grass_edge(y) if y >= 160 else 140
			if y >= 160 and x >= ge:
				continue
			if y < 160 and x > 98:
				continue
			t = 0.55 + (vnoise(x, y, 9, 4096, 71) - 0.5) * 0.55 + (vnoise(x, y, 3, 4096, 72) - 0.5) * 0.3
			t -= max(0.0, (y - 150) / 66) * 0.05
			if y >= 160 and x > ge - 4:
				t -= 0.18  # tối dần sát mép dốc
			dy = y - top_y(x)
			if dy < 1:
				t = 0.97
			elif dy < 2.5:
				t = max(t, 0.8)
			cv.set(x, y, pick(GRASS, t, x, y))
	# chỗ đứng câu cỏ mòn lộ đất
	for y in range(149, 163):
		for x in range(40, 82):
			d = ((x - 60) / 19) ** 2 + ((y - 156) / 5.5) ** 2
			d += (vnoise(x, y, 3, 4096, 75) - 0.5) * 0.9
			if not cv.get(x, y)[3] or d >= 1:
				continue
			if d < 0.5 or (d < 0.75 and dith(x, y, 0.5)) or (d < 1 and dith(x, y, 0.25)):
				t = 0.7 + (vnoise(x, y, 4, 4096, 74) - 0.5) * 0.5
				c = pick(DIRT[3:], t, x, y)
				cv.set(x, y, mix(c, cv.get(x, y), 0.35))
	for (x, y) in [(50, 153), (66, 158), (71, 152), (57, 160)]:  # sỏi nhỏ
		cv.set(x, y, hx("c8b894"))
		cv.set(x + 1, y, hx("8e7a60"))
	# vách bùn
	for y in range(150, H):
		ge = grass_edge(y) if y >= 160 else 98
		we = water_edge(y)
		x_start = int(min(ge, 98) if y >= 160 else 98 - (160 - y) * 0.0)
		for x in range(int(ge) - 1 if y >= 160 else 96, int(we) + 1):
			if y < top_y(min(x, 98)) + 0 and y < 160:
				continue
			if y < 160 and x < 96:
				continue
			if cv.get(x, y)[3] and x < ge:
				continue
			frac = (x - ge) / max(1.0, we - ge)
			strata = vnoise(x * 0.3, y, 3, 4096, 81)
			t = 0.78 - frac * 0.45 + (strata - 0.5) * 0.45 - (y - 160) * 0.002
			if we - x < 2.5:
				t = 0.05  # bùn ướt sát nước
			elif we - x < 4.5:
				t = min(t, 0.22)
			cv.set(x, y, pick(DIRT, t, x, y))
		_ = x_start
	# rễ cây thòng trên vách
	for _ in range(16):
		y = R.randint(161, 208)
		x = grass_edge(y)
		ln = R.randint(4, 9)
		dx_ = R.uniform(0.2, 0.7)
		for i in range(ln):
			px_ = x + i * dx_ + math.sin(i * 0.9) * 0.6
			py_ = y + i
			if px_ < water_edge(py_) - 2:
				cv.set(px_, py_, hx("c4a070") if i < 2 else hx("3a2824"))
	# đá cuội
	for _ in range(9):
		y = R.randint(166, 212)
		x = R.uniform(grass_edge(y) + 2, water_edge(y) - 3)
		cv.set(x, y, hx("8e8a82"))
		cv.set(x + 1, y, hx("6a6670"))
		cv.set(x, y - 1, hx("c8c2b0"))
	# cỏ rủ qua mép dốc
	for y in range(156, H, 2):
		x = grass_edge(y) if y >= 160 else 97
		for k in range(R.randint(1, 3)):
			cv.line(x - 1, y, x + 1 + k, y + 2 + k, GRASS[3] if k == 0 else GRASS[1])
	# khóm cỏ trên mặt cỏ
	for _ in range(110):
		x = R.randint(0, 96)
		y = R.randint(int(top_y(x)) + 3, H - 1)
		if y >= 160 and x > grass_edge(y) - 3:
			continue
		if 44 < x < 78 and 149 < y < 162:
			continue
		cv.set(x, y, GRASS[1])
		cv.set(x - 1, y - 1, GRASS[3])
		cv.set(x + 1, y - 1, GRASS[3])
		cv.set(x, y - 2, GRASS[5] if R.random() < 0.5 else GRASS[4])
	# hoa dại
	for _ in range(26):
		x = R.randint(2, 92)
		y = R.randint(int(top_y(x)) + 4, H - 2)
		if y >= 160 and x > grass_edge(y) - 3:
			continue
		col = R.choice([hx("f6f2e4"), hx("f6d84a"), hx("f2a0c0"), hx("b8a0e8")])
		cv.set(x, y, col)
		cv.set(x, y + 1, GRASS[0])
		if R.random() < 0.5:
			cv.set(x + 1, y, tone(col, -1))
	# viền cỏ mặt trên (gờ sáng, ngọn cỏ dựng lên nền nước)
	for x in range(0, 99):
		ty = int(top_y(x))
		if h2(x, 0, 91) > 0.45:
			cv.set(x, ty - 1, GRASS[4])
			if h2(x, 1, 91) > 0.6:
				cv.set(x, ty - 2, GRASS[5])
	return cv


def reeds(cv: Cv, x: int, base: int, n: int, hmax: int, seed: int, cattail: bool = True) -> None:
	R = random.Random(seed)
	cols = [hx("4a7a36"), hx("5e9440"), hx("7cae4c"), hx("9cc860")]
	for k in range(n):
		bx = x + R.randint(-4, 4)
		hgt = R.randint(hmax // 2, hmax)
		lean = R.uniform(-0.35, 0.35)
		for i in range(hgt):
			t = i / hgt
			px_ = bx + lean * i + math.sin(t * 2) * lean * 2
			cv.set(px_, base - i, cols[1] if i % 5 else cols[0])
			if t > 0.3 and k % 2 == 0:
				cv.set(px_ + 1, base - i, cols[2])
		tip_x = bx + lean * hgt
		if cattail and R.random() < 0.55:
			for j in range(4):
				cv.set(tip_x, base - hgt + j - 2, hx("7a4a2a"))
				cv.set(tip_x + 1, base - hgt + j - 2, hx("5a3424"))
			cv.set(tip_x, base - hgt - 2, hx("a8703d"))
			cv.set(tip_x, base - hgt - 3, cols[2])
		else:
			cv.set(tip_x, base - hgt - 1, cols[3])
	# lá dài cong
	for k in range(n // 2):
		bx = x + R.randint(-3, 3)
		L = R.randint(min(6, hmax - 1), hmax)
		d = R.choice([-1, 1])
		for i in range(L):
			cv.set(bx + d * (i * i) / (L * 1.6), base - i * 0.8, cols[2] if i < L * 0.6 else cols[3])


def props() -> Cv:
	cv = Cv(W, H, wrap=False)
	# xô thiếc đựng cá: miệng ~ (16,169)
	steel = [hx("4f5c78"), hx("6a7d96"), hx("8ea4b6"), hx("b4c6cc"), hx("dfe8e4")]
	for y in range(170, 186):
		t = (y - 170) / 15
		l = 7 + t * 2
		r = 25 - t * 2
		for x in range(int(l), int(r) + 1):
			u = (x - l) / (r - l)
			k = 0.75 - abs(u - 0.32) * 1.3
			c = pick(steel, k, x, y)
			if y in (174, 181):
				c = tone(c, -1.2)
			if y in (175, 182):
				c = tone(c, 1.0)
			cv.set(x, y, c)
	cv.ellipse(16, 170, 9, 2.4, steel[3])
	cv.ellipse(16, 170.4, 7.6, 1.6, hx("2c4652"))
	cv.hline(11, 170, 6, hx("3f6a74"))
	cv.set(18, 169, hx("8ab8b4"))
	cv.set(19, 169, hx("c8e4dc"))
	# đuôi cá thò lên
	cv.set(21, 168, hx("4a5a3a"))
	cv.set(22, 167, hx("4a5a3a"))
	cv.set(22, 168, hx("6e7a4a"))
	cv.set(23, 166, hx("3a4430"))
	# quai xô
	for i in range(19):
		a = math.pi * i / 18
		cv.set(16 - math.cos(a) * 9, 170 - math.sin(a) * 6, hx("5a6070"))
	# ghế nhựa đỏ
	red = [hx("8a2232"), hx("b2303a"), hx("d84a3e"), hx("f07658"), hx("ff9e7a")]
	cv.rect(34, 176, 18, 3, red[2])
	cv.hline(34, 176, 18, red[3])
	cv.hline(35, 176, 6, red[4])
	cv.hline(34, 179, 18, red[1])
	for lx in (35, 49):
		cv.rect(lx, 180, 2, 10, red[2])
		cv.vline(lx + 1, 180, 10, red[1])
	cv.rect(38, 180, 10, 6, red[1])
	cv.rect(40, 181, 6, 3, red[0])  # lỗ khoét giữa yếm ghế
	cv.hline(38, 180, 10, red[0])
	# bình trà + chén trên ghế
	cv.rect(41, 171, 5, 5, hx("4a8a7a"))
	cv.vline(41, 171, 5, hx("6ab4a0"))
	cv.hline(41, 170, 5, hx("3a6a60"))
	cv.set(46, 172, hx("3a6a60"))
	cv.set(47, 172, hx("3a6a60"))
	cv.rect(37, 174, 2, 2, hx("eee8d8"))
	# lon mồi giun
	cv.rect(58, 180, 6, 7, hx("b8b4a8"))
	cv.rect(58, 182, 6, 3, hx("d89c3c"))
	cv.vline(63, 180, 7, hx("7e7a74"))
	cv.hline(58, 180, 6, hx("e6e2d4"))
	cv.set(59, 179, hx("e08a8a"))
	cv.set(60, 178, hx("c86a72"))
	cv.set(61, 179, hx("e08a8a"))
	# nón lá nằm trên cỏ
	for i in range(18):
		t = i / 17
		hgt = int(round(5 * (1 - abs(t - 0.45) / 0.55)))
		for j in range(max(0, hgt)):
			c = hx("f1d98a") if j < hgt - 1 or t < 0.45 else hx("c8a45a")
			if (i % 3 == 0):
				c = tone(c, -1)
			cv.set(22 + i, 203 - j, c)
	cv.hline(21, 204, 20, hx("a8844a"))
	cv.hline(23, 203, 15, hx("e6c878"))
	return cv


def contact_shadows(cv: Cv) -> None:
	for (cx, cy, rx, ry) in [(16, 186, 10, 2.2), (43, 190, 10, 1.8), (61, 187, 4, 1.2), (31, 205, 11, 1.6),
			]:
		for y in range(int(cy - ry), int(cy + ry) + 1):
			for x in range(int(cx - rx), int(cx + rx) + 1):
				d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
				if d <= 1 and (d < 0.55 or dith(x, y, 0.5)):
					cv.set(x, y, tone(cv.get(x, y), -1.6))


def build_bg() -> Image.Image:
	cv = Cv(W, H, wrap=False)
	sky(cv)
	sky_img = cv.im.copy()
	for (x, y, w, s) in [(58, 24, 58, 1), (246, 18, 84, 2), (352, 46, 34, 3), (160, 62, 28, 4), (16, 64, 20, 5)]:
		cloud(cv, x, y, w, s)
	far_bank(cv)
	egret(cv, 196, 116)
	stilt_hut(cv)
	# mặt nạ ‘không phải trời’ cho bóng phản chiếu
	a = cv.im.load()
	b = sky_img.load()
	clouds_only = set()
	mask = [[False] * H for _ in range(W)]
	for x in range(W):
		for y in range(40, CANAL_Y):
			mask[x][y] = a[x, y] != b[x, y] and y >= 78
	del clouds_only
	water(cv, mask)
	hut_underwater(cv)
	sampan(cv, 300, 121)
	reeds(cv, 18, 118, 6, 9, 3, cattail=False)
	reeds(cv, 88, 118, 5, 8, 4, cattail=False)
	reeds(cv, 150, 118, 5, 7, 5, cattail=False)
	reeds(cv, 360, 118, 6, 9, 6, cattail=False)
	# lá súng, sen, lục bình
	for (x, y, r, n, s) in [(134, 137, 9, 0.6, 1), (148, 142, 6, 2.2, 2), (206, 131, 6, 1.0, 3), (298, 136, 10, 2.6, 4),
			(318, 142, 6, 0.3, 5), (346, 170, 12, 1.9, 6), (232, 196, 11, 0.9, 7), (258, 188, 6, 2.8, 8),
			(368, 150, 7, 1.4, 9), (196, 210, 8, 2.0, 10)]:
		lily_pad(cv, x, y, r, n, s)
	water_lily(cv, 300, 135, "#f2a6c6")
	water_lily(cv, 350, 169, "#f4f0f6")
	water_lily(cv, 232, 195, "#e88ab4")
	lotus(cv, 152, 140, 9)
	lotus(cv, 141, 137, 5)
	hyacinth_mat(cv, 250, 150, 14, 11)
	hyacinth_mat(cv, 366, 204, 26, 12)
	hyacinth_mat(cv, 60, 124, 12, 13)
	dragonfly(cv, 214, 124)
	# bóng tối của bờ gần đổ xuống nước (AO dọc mép nước)
	for y in range(156, H):
		we = water_edge(y)
		for x in range(int(we) + 1, int(we) + 6):
			k = -1.8 if x < we + 3 else -0.9
			if x < we + 3 or dith(x, y, 0.5):
				cv.set(x, y, tone(cv.get(x, y), k))
		if y % 3 == 0 and h2(y, 3, 41) > 0.3:
			cv.hline(int(we) + 3, y, 2, hx("b8e0d6"))
	bank = near_bank()
	bank_im = sel_outline(bank.im, dark=(30, 34, 36), k=0.62)
	cv.im.alpha_composite(bank_im)
	cv.p = cv.im.load()
	contact_shadows(cv)
	rd = Cv(W, H, wrap=False)
	reeds(rd, 104, 182, 6, 16, 21)
	reeds(rd, 116, 200, 7, 20, 22)
	reeds(rd, 128, 216, 8, 22, 23)
	reeds(rd, 100, 170, 3, 10, 24, cattail=False)
	cv.im.alpha_composite(sel_outline(rd.im, dark=(26, 44, 34), k=0.45))
	pr = props()
	cv.im.alpha_composite(sel_outline(pr.im, dark=(42, 24, 40), k=0.7))
	cv.p = cv.im.load()
	return cv.im


# ============================================================================ sprite

def bobber() -> Image.Image:
	pal = {"t": hx("ff7a3a"), "T": hx("d94a2a"), "w": hx("fbf8ee"), "g": hx("cfc8bc"), "o": hx("4a1a26"),
		"R": hx("ff8e6a"), "r": hx("ec4a36"), "d": hx("a8283a"), "s": (200, 70, 70, 90), "f": (226, 246, 240, 210)}
	f0 = ["..tT..", "..wg..", "..wg..", ".owgo.", "oRrrdo", "oRrrdo", "owwwgo", "orrrdo", "orrddo", ".oddo.",
		"..oo..", "..ss.."]
	f1 = ["..tT..", "..wg..", "..wg..", ".owgo.", "oRrrdo", "oRrrdo", "ffwwgf", "......", "......", "......",
		"......", "......"]
	out = []
	for rows in (f0, f1):
		c = Cv(6, 12, wrap=False)
		c.grid(0, 0, rows, pal)
		out.append(c.im)
	return sheet(out)


def shadow() -> Image.Image:
	"""Bóng cá lóc dưới nước, đầu quay phải."""
	cv = Cv(36, 10, wrap=False)
	core = (22, 40, 56, 150)
	soft = (22, 40, 56, 95)
	for x in range(36):
		# chiều dày thân theo x (đuôi ở trái)
		if x < 6:
			hh = 1.0 + (6 - x) * 0.55
		elif x < 31:
			hh = 1.6 + (x - 6) / 25 * 1.9
		else:
			hh = 3.5 - (x - 31) * 0.55
		for y in range(10):
			d = abs(y + 0.5 - 5.2) / max(0.6, hh)
			if d <= 1.0:
				cv.set(x, y, core if d < 0.7 and 2 < x < 34 else soft)
	for x in range(10, 26):  # vây lưng mờ
		if dith(x, 0, 0.5):
			cv.set(x, 1, soft)
	for x in (22, 23):
		cv.set(x, 8, soft)
		cv.set(x, 9, soft)
	return cv.im


def snakehead() -> Image.Image:
	cv = Cv(36, 14, wrap=False)
	yc = 6.8
	back, mid, flank, belly = hx("34402c"), hx("56623a"), hx("848652"), hx("dcd6b2")
	blot = hx("262c22")
	fin, fin_hi = hx("4a4232"), hx("7a6a4a")

	def hh(x):
		if x < 9:
			return 2.6 + x * 0.24
		if x < 29:
			return 4.7 - (x - 9) / 20 * 2.4
		return 2.3 + (x - 29) * 0.55

	for x in range(1, 35):
		h_ = hh(x)
		for y in range(14):
			v = (y + 0.5 - yc) / h_
			if abs(v) > 1.0:
				continue
			if x >= 30:  # đuôi tròn
				c = fin_hi if abs(v) < 0.45 and x < 33 else fin
				if y % 3 == 0 and abs(v) < 0.8:
					c = tone(fin, -1)
			elif v < -0.55:
				c = back
			elif v < -0.1:
				c = mid
			elif v < 0.45:
				c = flank
			else:
				c = belly
			# vằn chữ V sẫm trên hông
			if 10 <= x < 29 and -0.7 < v < 0.5:
				ph = (x - 10 + abs(v) * 3) % 5
				if ph < 1.3:
					c = mix(c, blot, 0.7)
			cv.set(x, y, c)
	for x in range(11, 30):  # vây lưng dài
		top = int(math.floor(yc - hh(x))) - 1
		cv.set(x, top, fin if x % 3 else fin_hi)
		if 13 < x < 28 and x % 2 == 0:
			cv.set(x, top - 1, fin)
	for x in range(17, 30):  # vây hậu môn
		bot = int(math.floor(yc + hh(x))) + 1
		cv.set(x, bot, fin if x % 3 else fin_hi)
	# vây ngực
	cv.set(10, 8, fin_hi)
	cv.set(11, 9, fin)
	cv.set(12, 9, fin_hi)
	# đầu: miệng rộng, mắt, ánh ướt
	cv.line(1, 7, 5, 8, hx("2a2420"))
	cv.set(4, 5, hx("f0d040"))
	cv.set(5, 5, hx("1e1a1c"))
	cv.set(4, 4, hx("fff8d0"))
	for x in range(6, 26, 3):
		cv.set(x, int(yc - hh(x) + 1), hx("b8c690"))
	cv.set(2, 6, hx("9a9a6a"))
	return sel_outline(cv.im, dark=(26, 30, 24), k=0.75)


def main() -> None:
	save_png(build_bg(), PAGE, "bg")
	save_png(bobber(), PAGE, "bobber")
	save_png(shadow(), PAGE, "shadow")
	save_png(snakehead(), PAGE, "snakehead")
	print("fishing: bg, bobber, shadow, snakehead (neighbor unchanged)")


if __name__ == "__main__":
	main()
