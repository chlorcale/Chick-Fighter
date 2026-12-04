"""Trang QUÁN CƠM BÀ LAN (stall) – bản vẽ lại chi tiết kiểu Stardew Valley.

Ghi đè game/art/minigames/stall/: bg.png (384×216, đục), counter.png (384×216 lớp trước che chân người sau quầy),
dish_0..3.png (cùng cỡ cũ: 26×16, 26×16, 26×18, 16×20; gốc = giữa đáy, đặt trên mặt quầy y=149).

Bố cục giữ nguyên bản cũ (sales_game.gd): mái che sọc y 0–30 (x 0–262), cột quán x 250–256, kệ nồi y 78–84
(nồi tại x 10–44 / 50–80 / 88–124 → hơi nước ở (27,50) (65,54) (106,52)), nồi canh lớn + lò than x 58–122
(hơi nước (90,84)), mặt quầy inox y 146–152, khách xếp hàng ngoài đường x 290–374 chân y 198.

Chạy:  python tools/art/minigame_hd/build_stall.py
"""
from __future__ import annotations

import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_town import (C, H, L, ROOT, W, bulb, cable, contact_shadow, corrugated_fn, crack, dith, h2, hx, ink_of,  # noqa: E402
	leafy, mix, opaque, peel, plaster_fn, potted, ramp, stool, stops_fill, text, text_c, text_w, tiles_fn, tone, vnoise,
	wood_fn)

PAGE = "stall"
COUNTER_Y = 150
STALL_R = 256          # mép phải quán (cột)

# ---------------------------------------------------------------------------- bảng màu
CREAM = hx("eedcb2")
AWN_RED = hx("d64a36")
AWN_WHT = hx("f7eedb")
STEEL = hx("b9c2c8")
ALU = hx("c9ced2")
WOOD = hx("9a6a3e")
WOOD_DK = hx("6e4628")
TILE_W = hx("e4e8e2")
TILE_B = hx("5b88b4")
ASPH = hx("7d7a80")
SIDE = hx("c9bba3")


# ============================================================================ phố phía sau (bên phải)

def shophouses(cv: L):
	"""Dãy nhà phố bên kia đường (x 256–384, y 0–94): nhạt hơn, ít tương phản để lùi xa."""
	# nhà A: xanh ngọc, tạp hoá
	fa = plaster_fn(hx("a9cfc4"), 11, stain=hx("7f9a8a"), stain_amt=0.3, cell=16)
	cv.fill(256, 0, 66, 94, fa)
	# nhà B: vàng đất, sửa xe
	fb = plaster_fn(hx("e3c88f"), 12, stain=hx("a88d62"), stain_amt=0.35, cell=16)
	cv.fill(322, 0, 62, 94, fb)
	cv.vline(321, 0, 94, tone(hx("a9cfc4"), -1.6))
	# gờ tầng + ban công tầng trên
	for x0, x1, base in [(256, 322, hx("a9cfc4")), (322, 384, hx("e3c88f"))]:
		r = ramp(base)
		cv.rect(x0, 40, x1 - x0, 3, r[3])
		cv.hline(x0, 40, x1 - x0, r[4])
		cv.hline(x0, 43, x1 - x0, r[0])
		cv.hline(x0, 44, x1 - x0, r[1])
	# cửa sổ tầng trên (song sắt + cửa chớp)
	for (x, y, w, h, shutter) in [(266, 10, 22, 24, hx("4f8a7a")), (296, 10, 18, 24, hx("4f8a7a")), (330, 8, 26, 26, hx("8a5a3a"))]:
		cv.rect(x - 1, y - 1, w + 2, h + 2, tone(shutter, -1.4))
		cv.rect(x, y, w, h, hx("4a4652"))
		cv.rect(x, y, w, 3, hx("5c5866"))
		# cửa chớp mở
		for k in range(0, h, 2):
			cv.hline(x - 5, y + k, 4, tone(shutter, 0.4))
			cv.hline(x - 5, y + k + 1, 4, tone(shutter, -0.6))
			cv.hline(x + w + 1, y + k, 4, tone(shutter, 0.4))
			cv.hline(x + w + 1, y + k + 1, 4, tone(shutter, -0.6))
		for gx in range(x + 2, x + w, 4):
			cv.vline(gx, y, h, hx("2f2c38"))
		cv.hline(x, y + h // 2, w, hx("2f2c38"))
		# chậu hoa bậu cửa
		cv.rect(x - 2, y + h, w + 4, 2, hx("c8c0b0"))
		for k in range(x, x + w - 3, 6):
			cv.rect(k, y + h - 3, 4, 3, hx("b0583a"))
			cv.set(k + 1, y + h - 5, hx("5f9a48"))
			cv.set(k + 2, y + h - 6, hx("7ab858"))
			cv.set(k + 3, y + h - 5, hx("e86a8a"))
	# quần áo phơi trên ban công nhà B
	cable(cv, 324, 4, 382, 5, 3, hx("6a6470"))
	for (x, c) in [(332, hx("e8e2d0")), (342, hx("d8706a")), (356, hx("6a8ac8"))]:
		cv.rect(x, 6, 6, 7, c)
		cv.vline(x + 5, 6, 7, tone(c, -1))
		cv.hline(x, 12, 6, tone(c, -1))
	# biển hiệu
	r = ramp(hx("c8443a"))
	cv.rect(258, 46, 60, 12, r[2])
	cv.hline(258, 46, 60, r[4])
	cv.hline(258, 57, 60, r[0])
	text_c(cv, 288, 49, "TAP HOA", hx("fff2c8"), shadow=r[0])
	r = ramp(hx("3a6ab0"))
	cv.rect(324, 46, 58, 12, r[2])
	cv.hline(324, 46, 58, r[4])
	cv.hline(324, 57, 58, r[0])
	text_c(cv, 353, 49, "SUA XE", hx("f4f0e0"), shadow=r[0])
	# tầng trệt: cửa cuốn kéo lên, trong tối
	for x0, x1 in [(260, 318), (326, 380)]:
		cv.fill(x0, 62, x1 - x0, 4, corrugated_fn(hx("a8aab0"), 2, horizontal=True))
		stops_fill(cv, x0, 66, x1, 94, [(66, "#3e3846"), (78, "#4b4452"), (88, "#58505c")], edge=3)
	# hàng tạp hoá: kệ, bịch bánh treo
	for k in range(262, 316, 5):
		c = [hx("e8b84a"), hx("d85a4a"), hx("5aa0d8"), hx("f0e0c0"), hx("7ac05a")][(k // 5) % 5]
		cv.rect(k, 67, 4, 5, c)
		cv.set(k, 67, tone(c, 1))
		cv.vline(k + 2, 66, 1, hx("2a2430"))
	for sy in (78, 86):
		cv.hline(262, sy, 54, hx("7a6a5a"))
		for k in range(263, 314, 3):
			c = [hx("d0a060"), hx("c06050"), hx("e8e0c8"), hx("6a9ac0")][(k * 7 + sy) % 4]
			cv.rect(k, sy - 4, 2, 4, c)
	# sửa xe: chồng lốp, bình hơi
	for k in range(4):
		y = 90 - k * 4
		cv.rect(329, y - 3, 16, 4, hx("2e2b33"))
		cv.hline(330, y - 3, 14, hx("4c4752"))
		cv.set(329, y - 3, hx("3a3640"))
		cv.set(344, y - 3, hx("3a3640"))
		for t in range(331, 343, 2):
			cv.set(t, y - 1, hx("1e1c24"))
	cv.rect(348, 80, 3, 12, hx("8a8a92"))
	cv.rect(346, 78, 7, 3, hx("5a5862"))
	cv.rect(364, 74, 8, 18, hx("c8463a"))
	cv.vline(364, 74, 18, hx("e06a5a"))
	cv.rect(366, 71, 4, 3, hx("8a8a90"))
	# vỉa hè xa
	cv.rect(256, 94, 128, 3, hx("b9ae9a"))
	cv.hline(256, 94, 128, hx("d4cab6"))
	cv.hline(256, 96, 128, hx("8e8478"))


def street(cv: L):
	# lòng đường nhựa y 97–118
	def asph(x, y):
		n = vnoise(x, y, 10, 4096, 21)
		c = ASPH if n < 0.62 else tone(ASPH, -0.4)
		if n < 0.28 and dith(x, y, 0.5):
			c = tone(ASPH, 0.35)
		g = h2(x, y, 22)
		if g < 0.06:
			c = tone(c, 0.7)
		elif g > 0.96:
			c = tone(c, -0.8)
		return c
	cv.fill(256, 97, 128, 21, asph)
	for x in range(258, 384, 20):
		cv.rect(x, 107, 10, 1, hx("e8e2c8"))
	# vết bánh xe, vũng dầu
	cv.ellipse(300, 113, 7, 1.5, tone(ASPH, -0.9))
	cv.ellipse(350, 101, 5, 1, tone(ASPH, -0.7))
	# bó vỉa đá
	cv.rect(256, 118, 128, 4, hx("b4b0aa"))
	cv.hline(256, 118, 128, hx("d8d4cc"))
	cv.hline(256, 121, 128, hx("7e7880"))
	for x in range(262, 384, 14):
		cv.vline(x, 118, 3, hx("8e8890"))

	# vỉa hè gần: gạch xi măng vuông (lớn dần xuống dưới cho có chiều sâu)
	rows = []
	y = 122
	hgt = 7
	while y < H:
		rows.append((y, hgt))
		y += hgt
		hgt = min(hgt + 1, 14)
	for i, (y0, hh) in enumerate(rows):
		tw = int(hh * 2.0)
		off = (i % 2) * tw // 2
		for y in range(y0, min(H, y0 + hh)):
			for x in range(250, W):
				lx = (x - 256 + off) % tw
				ly = y - y0
				base = SIDE if ((x - 256 + off) // tw + i) % 3 else tone(SIDE, -0.35)
				n = vnoise(x, y, 9, 4096, 33)
				c = base
				if n > 0.7 and dith(x, y, (n - 0.7) * 6):
					c = tone(base, -0.5)
				if ly == 0 or lx == 0:
					c = tone(SIDE, -1.6)
				elif ly == 1 or lx == 1:
					c = tone(base, 0.6)
				if h2(x, y, 34) < 0.03:
					c = tone(c, -0.8)
				cv.set(x, y, c)
	# nứt + lá me rụng + nắp cống
	crack(cv, 300, 150, 9, 3)
	crack(cv, 352, 182, 7, 4)
	cv.rect(322, 128, 16, 6, hx("5e5a62"))
	for k in range(323, 337, 2):
		cv.vline(k, 129, 4, hx("3c3842"))
	cv.hline(322, 128, 16, hx("8a8690"))
	rng = random.Random(5)
	for _ in range(40):
		x = rng.randrange(258, 384)
		y = rng.randrange(124, 214)
		c = rng.choice([hx("c9a24a"), hx("a8b04a"), hx("8aa040"), hx("d8b860")])
		cv.set(x, y, c)
		if rng.random() < 0.5:
			cv.set(x + 1, y, tone(c, -0.8))


def tamarind(cv: L):
	"""Cây me: thân bên phải (x 362–372), gốc trên vỉa hè y≈126, tán lá nhỏ li ti phủ góc trên."""
	bark = ramp(hx("7a5a44"))
	for y in range(0, 128):
		wx = 362 + int(math.sin(y * 0.05) * 1.2)
		w = 10 + (3 if y > 118 else 0) + (y > 123) * 2
		x0 = wx - (y > 118) * 1 - (y > 123)
		for x in range(x0, x0 + w):
			t = (x - x0) / w
			c = bark[3] if t < 0.22 else bark[2] if t < 0.6 else bark[1] if t < 0.85 else bark[0]
			if h2(x, y // 3, 41) < 0.12:
				c = tone(c, -0.8)
			if (y + x * 3) % 11 == 0 and 0.2 < t < 0.8:
				c = bark[0]
			cv.set(x, y, c)
	contact_shadow(cv, 368, 127, 12, 2.5, 0.45)
	# vòng sơn trắng chống mối
	for y in range(100, 112):
		for x in range(361, 374):
			if cv.get(x, y)[0] < 200 and cv.get(x, y)[3]:
				t = (x - 361) / 13
				cv.set(x, y, hx("f0ece0") if t < 0.6 else hx("cfc8c0"))
	cv.hline(361, 112, 13, hx("a8a0a0"))
	# cành
	for (x0, y0, x1, y1) in [(366, 30, 346, 14), (368, 26, 384, 10), (365, 40, 336, 30)]:
		for k in range(3):
			cv.line(x0, y0 + k, x1, y1 + k, bark[1 + (k == 0)])
	# tán: nhiều cụm nhỏ (lá me li ti)
	for i, (x, y, r) in enumerate([(372, 6, 16), (344, 4, 14), (330, 14, 9), (356, 18, 11), (384, 22, 10), (318, 2, 8)]):
		leafy(cv, x, y, r, hx("5e9a48"), 300 + i, count=9, squash=0.75)
	# lá rời li ti + trái me
	rng = random.Random(9)
	for _ in range(260):
		x = rng.randrange(306, 384)
		y = rng.randrange(0, 34)
		if cv.get(x, y)[1] > 120 and cv.get(x, y)[0] < 140:
			cv.set(x, y, rng.choice([hx("8cc860"), hx("4a843a"), hx("a8d870")]))
	for (x, y) in [(338, 22), (352, 26), (376, 28), (326, 20)]:
		cv.vline(x, y, 5, hx("8a5e3a"))
		cv.vline(x + 1, y + 1, 3, hx("a87a4a"))


# ============================================================================ quán

def awning(cv: L):
	"""Mái bạt sọc đỏ-kem x 0–262, y 0–22 + diềm lượn sóng tới y≈30, cột ống sắt x 250–256."""
	aw = L()
	rr = ramp(AWN_RED)
	rw = ramp(AWN_WHT)
	for y in range(0, 23):
		for x in range(0, 262):
			stripe = (x // 10) % 2
			r = rw if stripe else rr
			lx = x % 10
			c = r[2]
			if y < 4:
				c = r[1]
			if y > 17:
				c = r[1] if dith(x, y, (y - 17) / 5) else r[2]
			# nếp gấp bạt: mép sọc tối nhẹ
			if lx == 9:
				c = r[1]
			if lx == 0:
				c = r[3]
			# sóng chùng của bạt
			# nếp võng của bạt giữa hai thanh căng (mỗi 52 px)
			u = (x % 52) / 52.0
			if y > 5 and dith(x, y, max(0.0, 0.5 - abs(u - 0.5)) * 0.5 * (y - 5) / 12) and lx not in (0, 9):
				c = tone(c, -0.45)
			if 4 <= y <= 5 and x % 52 in (0, 1):
				c = hx("6a4a42")
			cv_set = c
			aw.set(x, y, cv_set)
	# khung sắt mép trên
	aw.rect(0, 0, 262, 2, hx("6a4a42"))
	aw.hline(0, 0, 262, hx("8a6a5a"))
	# diềm lượn: mỗi sọc một vạt tròn
	for x in range(0, 262, 10):
		stripe = (x // 10) % 2
		r = rw if stripe else rr
		aw.ell(x, 17, x + 10, 30, r[2])
		aw.ell(x + 1, 25, x + 9, 30, r[1])
		aw.set(x + 2, 26, r[3])
	# đường may viền
	for x in range(0, 262):
		if x % 2 == 0:
			aw.set(x, 20, tone(AWN_WHT, -1.5) if (x // 10) % 2 == 0 else tone(AWN_RED, -1.2))
	# chữ trên diềm (trên sọc kem? không đủ chỗ) → biển tên treo giữa mái
	aw.outline()
	cv.paste(aw)


def wall(cv: L):
	# tường vữa kem trên, gạch men trắng ốp chân (y 86–146)
	cv.fill(0, 22, 250, 64, plaster_fn(CREAM, 51, stain=hx("a88a5a"), stain_amt=0.4, cell=20, wet_bottom=(70, 20)))
	# ống điện + đường dây dọc tường
	cv.hline(0, 33, 250, hx("e6e2d8"))
	cv.hline(0, 34, 250, hx("b8aea4"))
	for x in range(10, 250, 30):
		cv.rect(x, 32, 2, 4, hx("9a948a"))
	# vết loang, bong sơn, nứt
	peel(cv, 94, 35, 17, 10, 7, brick=hx("b8705a"))
	peel(cv, 186, 77, 12, 6, 8, under=hx("b4a898"))
	peel(cv, 4, 62, 9, 6, 9)
	crack(cv, 142, 36, 14, 2)
	crack(cv, 30, 38, 8, 3)

	tf = tiles_fn(TILE_W, tone(TILE_W, -0.2), 8, 8, 0, 86, grout=hx("aab0ae"))

	def tile(x, y):
		if 93 <= y < 98:     # dải gạch viền xanh
			c = TILE_B if (x // 4) % 2 == 0 else tone(TILE_B, 0.6)
			if y == 93:
				return tone(TILE_B, -1.3)
			if y == 97:
				return tone(TILE_B, -1.0)
			return c
		c = tf(x, y)
		ix, iy = x // 8, (y - 86) // 8
		hsh = h2(ix, iy, 77)
		if hsh < 0.06 and x % 8 and (y - 86) % 8:      # gạch hoa xanh điểm xuyết
			lx, ly = x % 8, (y - 86) % 8
			if (lx in (3, 4) and 2 <= ly <= 5) or (ly in (3, 4) and 2 <= lx <= 5):
				c = TILE_B if (lx + ly) % 2 else tone(TILE_B, 0.7)
		if 0.06 <= hsh < 0.09 and (x - ix * 8) == (y - 86 - iy * 8) + 1:   # gạch nứt chéo
			c = hx("9aa0a0")
		if y > 132 and dith(x, y, (y - 132) / 22 * 0.7):       # bẩn chân tường
			c = mix(c, hx("a89a86"), 0.4)
		# dầu mỡ ám gần lò
		d = math.hypot((x - 90) / 50, (y - 120) / 34)
		if d < 1 and dith(x, y, (1 - d) * 0.9):
			c = mix(c, hx("b8a07a"), 0.35)
		return c
	cv.fill(0, 86, 250, 64, tile)
	cv.hline(0, 86, 250, hx("8a8478"))
	# bóng đổ dưới mái bạt (cục bộ)
	for y in range(22, 40):
		a = 0.42 * (1 - (y - 22) / 18)
		for x in range(0, 250):
			if dith(x, y, min(1.0, a * 2.4)):
				cv.blend(x, y, hx("5a3a58"), 0.28)
	# cột sắt
	pole = ramp(hx("8c8a94"))
	for y in range(0, 151):
		for x in range(250, 256):
			c = [pole[1], pole[3], pole[4], pole[2], pole[1], pole[0]][x - 250]
			n = vnoise(x, y, 6, 4096, 61)
			if n > 0.7 and x > 251:
				c = mix(c, hx("a05a36"), 0.5)
			cv.set(x, y, c)
	contact_shadow(cv, 253, 150, 6, 1.5, 0.5)


def shelf_and_pots(cv: L):
	s = L()
	# kệ gỗ x 6–130, y 78–84 + ke sắt
	s.fill(6, 78, 124, 4, wood_fn(WOOD, 3))
	s.hline(6, 78, 124, tone(WOOD, 1.2))
	s.rect(6, 82, 124, 2, tone(WOOD, -1.4))
	for bx in (14, 66, 120):
		s.line(bx, 84, bx + 5, 89, hx("54505c"))
		s.vline(bx, 84, 6, hx("54505c"))
	# 3 nồi: nhôm (cơm), men xanh hoa (kho), nồi inox (canh)
	pots = [(10, 34, 24, ALU, "alu"), (50, 30, 20, hx("4f9a8a"), "enamel"), (88, 36, 22, STEEL, "steel")]
	for (x, w, h, col, kind) in pots:
		r = ramp(col)
		top = 78 - h
		for yy in range(top + 3, 78):
			for xx in range(x, x + w):
				t = (xx - x) / (w - 1)
				# đổ bóng hình trụ: sáng trái-giữa, tối mép phải
				if t < 0.08:
					c = r[1]
				elif t < 0.28:
					c = r[3]
				elif t < 0.36:
					c = r[4] if kind != "enamel" else r[3]
				elif t < 0.75:
					c = r[2]
				elif t < 0.9:
					c = r[1]
				else:
					c = r[0]
				s.set(xx, yy, c)
		# vành miệng
		s.rect(x - 1, top + 2, w + 2, 2, r[3])
		s.hline(x - 1, top + 2, w + 2, r[4])
		# đáy cháy ám khói
		s.hline(x, 76, w, r[0])
		s.hline(x, 77, w, tone(col, -2.4))
		# quai
		for hx_ in (x - 3, x + w + 1):
			s.rect(hx_, top + 7, 2, 3, hx("3e3a46"))
		# nắp vòm
		s.ell(x + 2, top - 3, x + w - 2, top + 4, r[2])
		s.ell(x + 4, top - 2, x + w // 2, top + 2, r[3])
		s.set(x + 6, top - 1, r[4])
		s.set(x + 7, top - 1, r[4])
		s.rect(x + w // 2 - 2, top - 6, 4, 3, hx("3e3440"))
		s.hline(x + w // 2 - 2, top - 6, 4, hx("6a5a66"))
		if kind == "enamel":
			# hoa văn men: hoa đỏ + viền trắng
			s.hline(x, top + 6, w, hx("f2eee4"))
			s.hline(x, 74, w, hx("f2eee4"))
			for fx, fy in [(x + 7, top + 11), (x + 17, top + 13)]:
				for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
					s.set(fx + dx, fy + dy, hx("e0503e"))
				s.set(fx, fy, hx("f8d84a"))
				s.set(fx + 2, fy + 1, hx("6ab05a"))
				s.set(fx + 3, fy + 2, hx("6ab05a"))
			# vết tróc men
			s.set(x + 24, top + 8, hx("2e2c36"))
			s.set(x + 25, top + 8, hx("2e2c36"))
		if kind == "alu":
			# vết móp + nhãn ghi
			s.set(x + 20, top + 14, r[0])
			s.set(x + 21, top + 15, r[1])
			text(s, x + 13, top + 10, "COM", tone(ALU, -2.0))
	# chai nước mắm + hũ ớt trên kệ (giữa nồi)
	s.rect(45, 64, 3, 14, hx("b8742e"))
	s.rect(45, 61, 3, 3, hx("d8402e"))
	s.vline(45, 64, 14, hx("e0a050"))
	s.rect(125, 70, 5, 8, hx("e8e4dc"))
	s.rect(126, 72, 3, 5, hx("d8402e"))
	s.hline(125, 70, 5, hx("c8c0b0"))
	s.outline()
	cv.paste(s)
	# bóng của nồi lên tường
	for (x, w, h, *_r) in pots:
		cv.darken_box(x + w + 2, 78 - h + 4, x + w + 5, 78, 0.22)


def stove(cv: L):
	"""Nồi canh lớn x 58–122 (y 84–112) trên lò than gạch x 60–120 (y 112–150) – lửa ở (90,123)."""
	s = L()
	brick = ramp(hx("a85a42"))
	for y in range(112, 151):
		for x in range(60, 120):
			row = (y - 112) // 5
			off = (row % 2) * 6
			c = brick[2] if h2((x + off) // 12, row, 71) > 0.35 else brick[1]
			if (y - 112) % 5 == 0 or (x + off) % 12 == 0:
				c = hx("8a7a74")
			# ám khói đen phía trên
			if y < 117 and dith(x, y, (117 - y) / 6):
				c = tone(c, -1.6)
			s.set(x, y, c)
	s.vline(60, 112, 39, brick[3])
	s.vline(119, 112, 39, brick[0])
	# miệng lò: than hồng + lửa
	s.rect(66, 117, 48, 13, hx("2c1a22"))
	for y in range(119, 130):
		for x in range(67, 113):
			n = vnoise(x, y, 3, 4096, 81)
			if y > 125:
				c = hx("e86a2a") if n > 0.45 else hx("b83a26") if n > 0.25 else hx("5a2026")
				if n > 0.7:
					c = hx("ffc45a")
			else:
				fl = math.sin(x * 0.9) * 1.5 + n * 3
				c = None
				if y > 125 - fl:
					c = hx("ffb040") if n > 0.5 else hx("f07a2a")
				if y > 127 - fl * 0.6 and n > 0.6:
					c = hx("fff0a8")
			if c is not None:
				s.set(x, y, c)
	s.hline(66, 117, 48, brick[0])
	s.hline(66, 130, 48, brick[3])
	# vỉ sắt đỡ nồi
	s.rect(56, 111, 68, 2, hx("3a3440"))
	s.hline(56, 111, 68, hx("6a6470"))
	# nồi nhôm lớn
	r = ramp(ALU)
	for y in range(92, 111):
		for x in range(58, 122):
			t = (x - 58) / 63
			c = r[1] if t < 0.06 else r[3] if t < 0.22 else r[4] if t < 0.3 else r[2] if t < 0.7 else r[1] if t < 0.88 else r[0]
			if y > 106:
				c = tone(c, -1.3) if dith(x, y, (y - 106) / 4) else c
			s.set(x, y, c)
	s.rect(57, 89, 66, 3, r[3])
	s.hline(57, 89, 66, r[4])
	s.hline(57, 91, 66, r[1])
	# nắp hé (để hơi bốc ở giữa)
	s.poly([(60, 89), (110, 89), (114, 85), (64, 84)], r[2])
	s.line(64, 84, 114, 85, r[4])
	s.line(60, 88, 110, 88, r[1])
	s.rect(85, 82, 6, 2, hx("3e3440"))
	# quai nồi
	s.rect(54, 95, 4, 3, hx("3e3a46"))
	s.rect(122, 95, 4, 3, hx("3e3a46"))
	# vá múc gác miệng nồi
	s.line(114, 86, 128, 72, hx("8a8a92"))
	s.line(115, 86, 129, 72, hx("c8ccd2"))
	s.outline()
	cv.paste(s)
	# quạt mo + kẹp gắp than tựa bên lò
	cv.poly([(122, 128), (130, 124), (133, 132), (125, 136)], hx("d8b46a"))
	cv.line(122, 128, 125, 136, hx("a8844a"))
	cv.line(125, 132, 121, 146, hx("7a5a3a"))


def wall_decor(cv: L):
	# bảng thực đơn phấn x 146–204, y 34–72
	b = L()
	b.fill(142, 33, 66, 41, wood_fn(WOOD_DK, 8, plank=None))
	board = ramp(hx("2f4e3e"))

	def bfn(x, y):
		n = vnoise(x, y, 7, 4096, 91)
		c = board[2] if n < 0.6 else board[3] if dith(x, y, (n - 0.6) * 5) else board[2]
		return c
	b.fill(145, 36, 60, 35, bfn)
	b.hline(145, 36, 60, board[0])
	# vết phấn lau mờ
	for k in range(6):
		b.line(150 + k * 9, 69, 156 + k * 9, 66, mix(hx("f2f0e4"), board[2], 0.82))
	chalk = hx("f2f0e4")
	chalk2 = hx("e8d48a")
	text_c(b, 175, 38, "THUC DON", chalk2)
	b.hline(160, 44, 30, mix(chalk, board[2], 0.55))
	for i, (name, price) in enumerate([("COM TAM", "25K"), ("COM CHAY", "20K"), ("CANH CHUA", "15K"), ("TRA DA", "2K")]):
		y = 46 + i * 6
		text(b, 147, y, name, chalk if i % 2 == 0 else mix(chalk, board[2], 0.12))
		text(b, 203 - text_w(price), y, price, hx("f8b8a0"))
	b.outline()
	cv.paste(b)
	# dây treo bảng
	cv.line(158, 33, 175, 27, hx("4a3a32"))
	cv.line(192, 33, 175, 27, hx("4a3a32"))
	cv.rect(174, 26, 2, 2, hx("8a8a90"))
	cv.darken_box(209, 36, 211, 76, 0.25)
	cv.darken_box(144, 75, 210, 77, 0.25)

	# lịch bloc x 210–232, y 38–62
	k = L()
	k.rect(212, 38, 20, 24, hx("f6f2e6"))
	k.rect(212, 38, 20, 6, hx("d0302a"))
	k.hline(212, 38, 20, hx("e8584a"))
	text_c(k, 222, 39, "2026", hx("f8e0a0"))
	text_c(k, 222, 47, "15", hx("c82a26"), scale=2)
	k.hline(214, 59, 16, hx("c8c0b0"))
	k.rect(212, 61, 20, 2, hx("d8d0c0"))
	# hình tết (cành mai) ở phần đế
	k.outline()
	cv.paste(k)
	cv.darken_box(233, 40, 235, 64, 0.22)

	# bàn thờ ông Địa – Thần Tài trên tường x 206–246, y 70–92 (đèn đỏ nhỏ = nguồn sáng)
	a = L()
	red = ramp(hx("b8302a"))
	a.rect(206, 86, 40, 6, red[2])
	a.hline(206, 86, 40, red[4])
	a.hline(206, 91, 40, red[0])
	a.rect(210, 70, 32, 16, red[1])
	a.rect(212, 72, 28, 14, hx("4a1e22"))
	a.poly([(206, 70), (246, 70), (240, 66), (212, 66)], red[2])
	a.hline(212, 66, 28, red[4])
	# tượng vàng
	for (x, c) in [(218, hx("e8b840")), (232, hx("e8b840"))]:
		a.rect(x - 2, 78, 5, 8, c)
		a.ellipse(x + 0.5, 77, 2.5, 2.5, tone(c, 0.8))
		a.set(x + 2, 80, tone(c, -1.2))
		a.set(x + 2, 82, tone(c, -1.2))
	# lư hương + nhang + đĩa trái cây
	a.rect(223, 82, 6, 4, hx("c8a050"))
	for i, x in enumerate((224, 226, 228)):
		a.vline(x, 76 - i % 2, 6 + i % 2, hx("c84a3a"))
		a.set(x, 75 - i % 2, hx("ffb04a"))
	a.rect(208, 84, 6, 2, hx("f0c03a"))
	a.set(209, 83, hx("e8602a"))
	a.set(211, 83, hx("7ab048"))
	a.rect(238, 84, 6, 2, hx("f0d84a"))
	# bóng đèn đỏ
	a.rect(225, 72, 3, 3, hx("ff6a4a"))
	a.set(226, 72, hx("ffd0a0"))
	# câu đối vàng hai bên
	a.rect(206, 72, 3, 13, hx("f0c040"))
	a.rect(243, 72, 3, 13, hx("f0c040"))
	for yy in range(74, 84, 3):
		a.set(207, yy, hx("b8302a"))
		a.set(244, yy, hx("b8302a"))
	a.outline()
	cv.paste(a)
	cv.darken_box(206, 93, 248, 95, 0.25)

	# quạt treo tường nhỏ x 132–144, y 38–52
	f = L()
	f.ellipse(134, 46, 7.5, 7.5, hx("d8dade"))
	f.ellipse(134, 46, 6.5, 6.5, hx("7aa8c8"))
	for a_ in range(3):
		ang = a_ * math.tau / 3 + 0.4
		for rr in range(1, 6):
			f.set(134 + math.cos(ang) * rr, 46 + math.sin(ang) * rr, hx("cfe8f6"))
			f.set(134 + math.cos(ang + 0.35) * rr, 46 + math.sin(ang + 0.35) * rr, hx("a8d0e8"))
	for k in range(-6, 7, 3):
		f.vline(134 + k, 46 - int((49 - k * k) ** 0.5), 1, hx("f0f2f4"))
	f.ellipse(134, 46, 1.5, 1.5, hx("4a4852"))
	f.rect(132, 53, 5, 3, hx("c8c8c0"))
	f.hline(132, 53, 5, hx("e8e8e2"))
	f.outline()
	cv.paste(f)
	# dây điện từ quạt
	cv.line(134, 56, 140, 86, hx("4a4450"))

	# đồng hồ treo tường trên nồi cơm
	cv.ellipse(27, 41, 5.5, 5.5, hx("6a4a3a"))
	cv.ellipse(27, 41, 4.5, 4.5, hx("f6f2e6"))
	cv.ellipse(26.5, 40.5, 3, 3, hx("fffcf4"))
	cv.line(27, 41, 27, 38, hx("3a2a30"))
	cv.line(27, 41, 29, 42, hx("c8302a"))
	for (dx, dy) in ((0, -4), (4, 0), (0, 4), (-4, 0)):
		cv.set(27 + dx, 41 + dy, hx("8a7a70"))
	cv.darken_box(28, 47, 32, 48, 0.25)
	# thanh treo dưới kệ: vá, xẻng, vợt (y 85–104)
	cv.hline(6, 86, 46, hx("7a7480"))
	cv.hline(6, 87, 46, hx("4a4450"))
	for i, x in enumerate(range(10, 50, 7)):
		kind = i % 3
		cv.vline(x, 88, 10, hx("8a8a94"))
		cv.vline(x + 1, 88, 10, hx("d0d4da"))
		if kind == 0:
			cv.ellipse(x + 1, 100, 3, 2.5, hx("c8ccd2"))
			cv.ellipse(x + 0.5, 99.5, 1.6, 1.2, hx("eef2f4"))
		elif kind == 1:
			cv.rect(x - 1, 98, 5, 5, hx("b8bcc4"))
			cv.hline(x - 1, 98, 5, hx("e8ecf0"))
			cv.vline(x + 3, 98, 5, hx("8a8e98"))
		else:
			cv.ellipse(x + 1, 100, 3.5, 3.5, hx("8a8e98"))
			cv.ellipse(x + 1, 100, 2.5, 2.5, hx("c8c0a8"))
			for k in range(-2, 3, 2):
				cv.set(x + 1 + k, 100, hx("8a8e98"))
		cv.darken_box(x + 2, 89, x + 3, 98, 0.25)
	# rổ tre treo
	r = ramp(hx("c8a060"))
	cv.ellipse(74, 43, 10, 6, r[1])
	cv.ellipse(74, 42, 9, 5, r[2])
	for x in range(65, 84):
		for y in range(36, 50):
			if cv.get(x, y) == r[2] and (x + y) % 3 == 0:
				cv.set(x, y, r[3])
	cv.line(74, 34, 74, 37, hx("5a4a3a"))

	# hai bóng đèn treo từ mái (nguồn sáng ấm)
	for x in (118, 241):
		bulb(cv, x, 34, 22)


def back_floor_props(cv: L):
	"""Đồ dưới chân tường sau quầy (y 110–146): thùng đá trà đá, rổ rau, chồng chén."""
	p = L()
	# thùng đá đỏ x 180–206, y 122–146
	r = ramp(hx("c8382e"))
	p.rect(180, 126, 26, 20, r[2])
	p.rect(180, 122, 26, 5, r[3])
	p.hline(180, 122, 26, r[4])
	p.hline(180, 127, 26, r[0])
	p.rect(180, 140, 26, 6, r[1])
	p.rect(189, 131, 8, 3, hx("f2eee4"))
	p.vline(205, 126, 20, r[0])
	# can nhựa trà xanh
	p.rect(208, 116, 10, 30, hx("6ab0a0"))
	p.vline(208, 116, 30, hx("8ad0c0"))
	p.rect(210, 112, 6, 4, hx("e8e4dc"))
	p.rect(216, 122, 3, 4, hx("4a8a7a"))
	# rổ rau x 146–176, y 128–146
	b = ramp(hx("4a8acb"))
	p.rect(148, 132, 28, 14, b[2])
	for x in range(148, 176, 3):
		p.vline(x, 133, 12, b[1])
	p.hline(148, 132, 28, b[4])
	leafy(p, 155, 129, 6, hx("5aa848"), 41, count=5)
	leafy(p, 167, 128, 6, hx("74b84a"), 42, count=5)
	p.set(160, 126, hx("e84a3a"))
	p.set(161, 126, hx("c82a2a"))
	p.set(170, 125, hx("e84a3a"))
	# chồng chén + ống đũa x 126–144
	for i in range(5):
		y = 140 - i * 3
		p.rect(127, y, 14, 3, hx("f2f0ea"))
		p.hline(127, y + 2, 14, hx("c8c8c4"))
		p.hline(128, y, 12, hx("5b88b4"))
	p.rect(132, 120, 6, 8, hx("b88a4a"))
	for k in range(132, 138, 2):
		p.vline(k, 115, 6, hx("e8c890"))
	p.outline()
	cv.paste(p)
	contact_shadow(cv, 193, 146, 15, 1.5, 0.5)
	contact_shadow(cv, 162, 146, 16, 1.5, 0.5)


def right_side_props(cv: L):
	# xe máy đậu (dùng lại sprite có sẵn) trên vỉa hè
	try:
		bike = Image.open(os.path.join(ROOT, "game", "art", "bike_parked.png")).convert("RGBA")
		contact_shadow(cv, 304, 126, 30, 2.5, 0.5)
		cv.paste(bike, 270, 85)
	except OSError:
		pass
	# chậu kiểng
	potted(cv, 258, 112, hx("c86a3a"), hx("4f9a48"), 61, w=12, h=10, flowers=hx("f05a8a"))
	contact_shadow(cv, 264, 122, 8, 1.5, 0.5)
	potted(cv, 344, 114, hx("3a6aa8"), hx("5aa04a"), 62, w=12, h=9, flowers=hx("f8d84a"))
	contact_shadow(cv, 350, 123, 8, 1.5, 0.5)
	# ghế nhựa + bàn thấp
	for (x, y, c) in [(328, 170, hx("d83a2e")), (360, 177, hx("3a6ad8"))]:
		contact_shadow(cv, x + 6, y + 10, 8, 1.6, 0.45)
		stool(cv, x, y, c, w=13, h=10)
	# dây điện chéo phố
	cable(cv, 252, 6, 384, 30, 10, hx("3c3442"))
	cable(cv, 252, 10, 384, 38, 12, hx("4a4250"))
	cable(cv, 256, 50, 384, 42, 6, hx("3c3442"))


def build_bg():
	cv = L()
	cv.rect(0, 0, W, H, hx("e8d8b8"))
	shophouses(cv)
	street(cv)
	tamarind(cv)
	right_side_props(cv)
	wall(cv)
	shelf_and_pots(cv)
	wall_decor(cv)
	back_floor_props(cv)
	stove(cv)
	awning(cv)
	opaque(cv)
	cv.save_to(PAGE, "bg")
	return cv


# ============================================================================ quầy (lớp trước)

def build_counter():
	ct = L()
	y0 = COUNTER_Y
	# thân quầy gỗ ván đứng
	wood = ramp(hx("a06a3a"))

	def body(x, y):
		lx = x % 16
		n = vnoise(x * 0.4, y, 12, 4096, 13 + x // 16)
		c = wood[2] if n < 0.55 else wood[1] if n < 0.7 else wood[2]
		if (y * 3 + int(n * 20)) % 9 == 0:
			c = wood[1]
		if lx == 0:
			c = wood[0]
		elif lx == 1:
			c = wood[3]
		elif lx == 15:
			c = tone(wood[1], -0.3)
		return c
	ct.fill(0, y0 + 2, 256, H - y0 - 2, body)
	# đầu quầy (dày) + cạnh phải
	ct.rect(246, y0 + 2, 12, H - y0 - 2, wood[1])
	ct.vline(246, y0 + 2, H - y0, wood[3])
	ct.vline(257, y0 + 2, H - y0, wood[0])
	# mặt quầy inox y 146–152
	st = ramp(hx("d6dade"))
	ct.rect(0, y0 - 4, 258, 10, st[2])
	ct.hline(0, y0 - 4, 258, st[4])
	ct.hline(0, y0 - 3, 258, st[3])
	ct.rect(0, y0 + 3, 258, 3, st[1])
	ct.hline(0, y0 + 5, 258, st[0])
	for x in range(6, 258, 23):  # phản chiếu chéo
		ct.set(x, y0 - 2, st[4])
		ct.set(x + 1, y0 - 2, st[4])
		ct.set(x + 3, y0 - 1, st[3])
	# bóng của mặt quầy đổ xuống thân
	ct.darken_box(0, y0 + 6, 256, y0 + 8, 0.35)

	# tủ kính trưng món x 10–246, y 164–194
	gx0, gy0, gx1, gy1 = 10, y0 + 14, 246, y0 + 44
	ct.rect(gx0 - 2, gy0 - 2, gx1 - gx0 + 4, gy1 - gy0 + 4, hx("d8dcde"))
	ct.hline(gx0 - 2, gy0 - 2, gx1 - gx0 + 4, hx("f4f6f6"))
	ct.hline(gx0 - 2, gy1 + 1, gx1 - gx0 + 4, hx("8a8e98"))
	inside = ramp(hx("e6e0d0"))
	ct.rect(gx0, gy0, gx1 - gx0, gy1 - gy0, inside[1])
	ct.rect(gx0, gy0, gx1 - gx0, 3, hx("fff6d8"))  # đèn tuýp trong tủ
	ct.hline(gx0, gy0 + 3, gx1 - gx0, hx("f2e4b8"))
	ct.rect(gx0, gy1 - 5, gx1 - gx0, 5, inside[0])
	# khay inox món
	trays = [
		("thit_kho", hx("8a4a2a")), ("ca_chien", hx("d89a4a")), ("rau", hx("5a9a3a")), ("dau_hu", hx("f0d89a")),
		("trung", hx("f0c040")), ("suon", hx("b86a3a")), ("dua", hx("c8d860")), ("cha", hx("e8b860")),
	]
	tw = (gx1 - gx0 - 4) // len(trays)
	rng = random.Random(17)
	for i, (name, col) in enumerate(trays):
		x = gx0 + 2 + i * tw
		ty = gy0 + 9
		ct.rect(x, ty + 4, tw - 2, 14, hx("b8bec6"))
		ct.hline(x, ty + 4, tw - 2, hx("e8eef2"))
		ct.hline(x, ty + 17, tw - 2, hx("7e8490"))
		fr = ramp(col)
		for _ in range(tw * 3):
			fx = x + 1 + rng.randrange(tw - 4)
			fy = ty + rng.randrange(0, 7)
			c = rng.choice([fr[1], fr[2], fr[2], fr[3]])
			ct.rect(fx, fy, 2, 2, c)
			if rng.random() < 0.2:
				ct.set(fx, fy, fr[4])
		if name == "thit_kho":
			for k in range(3):
				ct.ellipse(x + 5 + k * 7, ty + 2, 2.5, 2.2, hx("e8c87a"))
				ct.set(x + 4 + k * 7, ty + 1, hx("fff0c0"))
		if name == "trung":
			for k in range(3):
				ct.ellipse(x + 5 + k * 7, ty + 2, 3, 2.4, hx("fbf6e8"))
				ct.ellipse(x + 5 + k * 7, ty + 2, 1.2, 1.2, hx("f0a020"))
		if name == "ca_chien":
			for k in range(2):
				ct.poly([(x + 2 + k * 12, ty + 3), (x + 12 + k * 12, ty), (x + 13 + k * 12, ty + 4), (x + 3 + k * 12, ty + 6)], fr[2])
				ct.line(x + 4 + k * 12, ty + 3, x + 11 + k * 12, ty + 1, fr[4])
		ct.hline(x, ty + 7, tw - 2, hx("98a0aa"))
		# muỗng gác
		ct.line(x + tw - 8, ty - 2, x + tw - 4, ty + 6, hx("e8eef2"))
	# kính: phản chiếu chéo + mép sáng
	for x in range(gx0 + 6, gx1, 38):
		for k in range(gy1 - gy0):
			xx = x + k // 2
			if xx < gx1 - 1:
				ct.blend(xx, gy0 + k, hx("ffffff"), 0.5)
				ct.blend(xx + 2, gy0 + k, hx("ffffff"), 0.25)
	ct.vline(gx0, gy0, gy1 - gy0, hx("f4f8fa"))
	for x in (88, 168):  # nẹp nhôm chia ô
		ct.rect(x, gy0, 2, gy1 - gy0, hx("c8ccd2"))
		ct.vline(x + 1, gy0, gy1 - gy0, hx("8a8e98"))
	# biển hiệu đỏ ở chân quầy x 14–120, y 200–210 (+ chữ)
	r = ramp(hx("d03a2c"))
	ct.rect(12, y0 + 49, 110, 12, r[2])
	ct.hline(12, y0 + 49, 110, r[4])
	ct.hline(12, y0 + 60, 110, r[0])
	text_c(ct, 67, y0 + 52, "COM TAM BA LAN", hx("fff0c0"), shadow=r[0])
	for (bx, by) in [(14, y0 + 51), (119, y0 + 51), (14, y0 + 58), (119, y0 + 58)]:
		ct.set(bx, by, hx("e8e0d0"))
	# số điện thoại + giấy dán
	text(ct, 134, y0 + 53, "DT 0909 15 15", hx("f2e4c0"), shadow=wood[0])
	ct.rect(214, y0 + 49, 18, 13, hx("f4ecd8"))
	ct.rect(214, y0 + 49, 18, 3, hx("4a8ad8"))
	ct.hline(216, y0 + 55, 14, hx("8a8278"))
	ct.hline(216, y0 + 58, 10, hx("8a8278"))
	ct.set(222, y0 + 48, hx("d8d0c0"))
	# chân quầy: nẹp dưới + bóng sàn
	ct.rect(0, H - 3, 258, 3, wood[0])
	ct.outline()
	# mép trái tràn khung: bỏ viền tại x<0 tự nhiên; chặn viền phía trên mặt quầy để dĩa nằm sát
	ct.save_to(PAGE, "counter")
	return ct


# ============================================================================ món ăn

def dish_com_tam():
	d = L(26, 16)
	# đĩa
	d.ell(0, 7, 26, 16, hx("a8aab8"))
	d.ell(0, 6, 26, 15, hx("f8f8f4"))
	d.ell(2, 7, 24, 14, hx("e4e4de"))
	for x in range(0, 26):  # vành xanh hoa
		for y in range(6, 15):
			if d.get(x, y) == hx("f8f8f4") and (x % 3 == 0):
				d.set(x, y, hx("6a94c0"))
	# dưa leo + cà chua bên trái
	d.rect(2, 9, 4, 2, hx("8ac060"))
	d.hline(2, 9, 4, hx("c8e8a0"))
	d.rect(3, 11, 3, 2, hx("e0503e"))
	# cơm tấm (khối nhô)
	d.ell(5, 3, 16, 12, hx("f4efe2"))
	d.ell(6, 3, 13, 9, hx("fffcf2"))
	for (x, y) in [(8, 5), (11, 6), (9, 8), (13, 8), (7, 9), (12, 4)]:
		d.set(x, y, hx("e2d8c2"))
	# mỡ hành
	d.set(9, 4, hx("6ab84a"))
	d.set(10, 5, hx("8ad05a"))
	d.set(12, 6, hx("6ab84a"))
	# sườn nướng
	d.poly([(13, 6), (23, 4), (24, 8), (15, 11)], hx("a8502a"))
	d.line(14, 7, 22, 5, hx("d88a4a"))
	d.line(15, 9, 23, 7, hx("7a3420"))
	for x in (17, 20):
		d.line(x, 5, x - 1, 9, hx("5a2418"))
	d.set(22, 5, hx("f0b070"))
	# trứng ốp
	d.ell(15, 9, 22, 14, hx("fffaf0"))
	d.ell(17, 10, 20, 13, hx("f8b028"))
	d.set(17, 10, hx("ffe08a"))
	d.outline()
	return d


def dish_com_chay():
	d = L(26, 16)
	d.ell(0, 7, 26, 16, hx("a8aab8"))
	d.ell(0, 6, 26, 15, hx("f8f8f4"))
	d.ell(2, 7, 24, 14, hx("e4e4de"))
	for x in range(0, 26):
		for y in range(6, 15):
			if d.get(x, y) == hx("f8f8f4") and (x % 3 == 0):
				d.set(x, y, hx("6a94c0"))
	gold = ramp(hx("e0a84a"))
	for k, (x, y, w, h) in enumerate([(3, 5, 7, 6), (9, 3, 8, 6), (15, 5, 8, 6), (7, 8, 7, 4), (14, 8, 7, 4)]):
		d.rect(x, y, w, h, gold[2])
		d.hline(x, y, w, gold[4])
		d.vline(x, y, h, gold[3])
		d.hline(x, y + h - 1, w, gold[0])
		d.vline(x + w - 1, y + 1, h - 1, gold[1])
		for i in range(w * h // 5):
			d.set(x + 1 + (i * 7 + k) % max(1, w - 2), y + 1 + (i * 3) % max(1, h - 2), gold[3] if i % 2 else gold[1])
	# chà bông + hành lá
	for (x, y) in [(5, 6), (11, 4), (13, 5), (18, 6), (20, 7), (9, 9), (16, 9)]:
		d.set(x, y, hx("d8803a"))
	for (x, y) in [(6, 7), (12, 5), (19, 8), (10, 10)]:
		d.set(x, y, hx("4aa03a"))
	d.outline()
	return d


def dish_canh_chua():
	d = L(26, 18)
	por = ramp(hx("f2f0e8"))
	d.poly([(1, 6), (25, 6), (21, 15), (5, 15)], por[2])
	for y in range(6, 15):
		for x in range(1, 26):
			if d.get(x, y)[3]:
				t = (x - 1) / 24
				if t > 0.75:
					d.set(x, y, por[1])
				if t < 0.18:
					d.set(x, y, por[3])
	d.hline(4, 10, 18, hx("5b88b4"))  # sọc xanh men
	d.hline(5, 12, 16, hx("8ab0d8"))
	d.rect(6, 15, 14, 2, por[1])
	d.hline(6, 16, 14, por[0])
	# nước canh
	d.ell(1, 3, 25, 9, hx("e2783a"))
	d.ell(3, 4, 21, 8, hx("ee8e48"))
	d.hline(5, 4, 8, hx("f8b070"))
	# cà, thơm, đậu bắp, bạc hà, ngò
	for (x, y, c) in [(6, 5, hx("e8402e")), (15, 5, hx("f8d84a")), (16, 6, hx("f0c040")), (19, 6, hx("6ab84a")),
			(10, 6, hx("5aa03a")), (11, 5, hx("8ad05a")), (13, 7, hx("e8402e")), (21, 5, hx("b8e0a0"))]:
		d.set(x, y, c)
	d.set(8, 4, hx("a8d880"))
	d.set(17, 4, hx("fff0b0"))
	d.outline()
	return d


def dish_tra_da():
	d = L(16, 20)
	tea = ramp(hx("c88a3a"))
	d.poly([(2, 3), (14, 3), (12, 19), (4, 19)], tea[2])
	for y in range(3, 20):
		for x in range(2, 15):
			if d.get(x, y)[3]:
				t = (x - 2) / 12
				if t < 0.2:
					d.set(x, y, tea[3])
				elif t > 0.75:
					d.set(x, y, tea[1])
	# đá viên
	for (x, y) in [(4, 5), (8, 7), (5, 10), (9, 12)]:
		d.rect(x, y, 3, 3, hx("f4ece0"))
		d.set(x, y, hx("ffffff"))
		d.set(x + 2, y + 2, tone(hx("f4ece0"), -1))
	d.hline(2, 3, 13, hx("f8f0e0"))
	d.hline(3, 4, 11, hx("e8d0a0"))
	# ly nhựa trong: mép sáng
	d.vline(3, 5, 13, hx("f0d8a8"))
	d.hline(4, 18, 8, tea[0])
	# ống hút đỏ
	d.line(11, 0, 9, 9, hx("e84a3a"))
	d.set(11, 0, hx("ff8a7a"))
	d.outline()
	return d


def build_dishes():
	for i, fn in enumerate([dish_com_tam, dish_com_chay, dish_canh_chua, dish_tra_da]):
		fn().save_to(PAGE, "dish_%d" % i)


if __name__ == "__main__":
	build_bg()
	build_counter()
	build_dishes()
	print("built stall")
