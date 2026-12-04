"""Trang LỚP HỌC (class – quiz_page.gd) – bản vẽ lại chi tiết kiểu Stardew Valley.

Ghi đè game/art/minigames/class/: bg.png (384×216 đục), desks.png (384×216 lớp trước), kids.png (4 khung 22×26),
kid_hand.png (22×34), fan.png (2 khung 48×10), card.png (100×18), card_sel.png (104×22).

Bố cục giữ theo quiz_page.gd: bảng BOARD = (84,18)–(300,118) (chữ câu hỏi in ở y 20–75, 4 thẻ đáp án 100×18 tại
(90,70) (194,70) (90,94) (194,94)), băng rôn x 96–288 y 0–12 (chữ do game in), quạt trần chân (36,12),
giáo viên đứng chân (334,150) trước bàn giáo viên, hai dãy học sinh chân y 178 / 206, bàn học dãy y 176 / 204.

Chạy:  python tools/art/minigame_hd/build_class.py
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_town import (C, H, L, W, contact_shadow, crack, dith, frames, h2, hx, leafy, mix, opaque, peel,  # noqa: E402
	plaster_fn, potted, ramp, stops_fill, text, text_c, text_w, tone, vnoise, wood_fn)

PAGE = "class"
BOARD = (84, 18, 300, 118)
WALL = hx("f0da9c")
DADO = hx("82b49a")
WOOD = hx("a2703e")
SKIN = hx("e8b080")


# ============================================================================ nền

def wall(cv: L):
	cv.fill(0, 0, W, 122, plaster_fn(WALL, 401, stain=hx("b0905a"), stain_amt=0.38, cell=20))
	# phào trần
	r = ramp(hx("e8d8b0"))
	cv.rect(0, 0, W, 3, r[3])
	cv.hline(0, 2, W, r[1])
	for y in range(3, 8):
		for x in range(W):
			if dith(x, y, 1 - (y - 3) / 5):
				cv.blend(x, y, hx("8a6a58"), 0.18)
	# chân tường sơn xanh y 120–150 + nẹp
	cv.fill(0, 122, W, 28, plaster_fn(DADO, 402, stain=hx("4a7a6a"), stain_amt=0.35, cell=14))
	dr = ramp(DADO)
	cv.hline(0, 120, W, tone(WALL, -1.6))
	cv.hline(0, 121, W, dr[3])
	cv.rect(0, 146, W, 4, hx("6a5a4a"))
	cv.hline(0, 146, W, hx("8a7a64"))
	# sơn tróc, vết bẩn, nứt
	for (x, y, w, h, s) in [(70, 128, 10, 6, 1), (232, 132, 14, 7, 2), (300, 126, 8, 5, 3)]:
		peel(cv, x, y, w, h, s, under=hx("d8d0b8"))
	peel(cv, 310, 100, 10, 7, 4, brick=hx("b8705a"))
	peel(cv, 2, 100, 8, 12, 5, under=hx("d0c4a4"))
	crack(cv, 70, 4, 16, 6)
	crack(cv, 362, 100, 10, 7)
	# dấu tay bẩn / vết giày trên chân tường
	for (x, y) in [(150, 138), (162, 140), (276, 136)]:
		cv.ellipse(x, y, 2.5, 1.5, tone(DADO, -1.2))
	# mạng nhện hai góc trên
	for (cx, sx) in [(0, 1), (383, -1)]:
		for a in range(5):
			t = a / 4 * (math.pi / 2)
			for rr in range(1, 16):
				x = cx + sx * math.cos(t) * rr
				y = 3 + math.sin(t) * rr
				if rr % 1 == 0:
					cv.blend(x, y, hx("fffaf0"), 0.55)
		for rr in (5, 9, 13):
			for k in range(rr * 2):
				t = k / (rr * 2) * (math.pi / 2)
				sag = math.sin(t * 2) * 1.2
				cv.blend(cx + sx * (math.cos(t) * rr - sag * 0.6), 3 + math.sin(t) * rr - sag * 0.6, hx("fffaf0"), 0.45)
	cv.set(10, 12, hx("2e2430"))  # con nhện
	cv.set(10, 11, hx("2e2430"))
	cv.vline(10, 4, 7, (255, 250, 240, 120))


def window(cv: L, x0):
	"""Cửa sổ x0..x0+56, y 22..96: khung gỗ sơn xanh, song sắt, cánh chớp mở, nhìn ra sân trường có cây phượng."""
	y0, y1 = 22, 96
	x1 = x0 + 56
	# cảnh ngoài: trời + dãy lớp học xa + cây phượng
	stops_fill(cv, x0 + 3, y0 + 3, x1 - 3, y1 - 3,
		[(y0, "#8fcbe8"), (y0 + 14, "#a6d8ec"), (y0 + 30, "#c4e6ee"), (y0 + 44, "#e4f0e0")], edge=3)
	# mây
	cv.ellipse(x0 + 18, y0 + 12, 7, 2.5, hx("fbfcf6"))
	cv.ellipse(x0 + 24, y0 + 10, 5, 3, hx("ffffff"))
	# dãy lớp học xa (mái ngói đỏ, tường vàng)
	cv.rect(x0 + 3, y0 + 46, 50, 16, hx("ecd49a"))
	cv.poly([(x0 + 1, y0 + 47), (x1 - 1, y0 + 47), (x1 - 5, y0 + 40), (x0 + 5, y0 + 40)], hx("c8604a"))
	cv.hline(x0 + 5, y0 + 40, 46, hx("e08a6a"))
	for k in range(x0 + 6, x1 - 4, 7):
		cv.rect(k, y0 + 50, 4, 7, hx("7aa0b8"))
	# cây phượng đỏ + cây xanh
	leafy(cv, x0 + 14, y0 + 44, 10, hx("4f8a48"), x0 + 1, count=6)
	leafy(cv, x0 + 40, y0 + 40, 12, hx("4a8a46"), x0 + 2, count=7)
	rng = random.Random(x0)
	for _ in range(45):
		x = x0 + 30 + rng.randrange(-12, 14)
		y = y0 + 32 + rng.randrange(-6, 14)
		if cv.get(x, y)[1] > cv.get(x, y)[0]:
			cv.set(x, y, rng.choice([hx("e8402e"), hx("f06a3a"), hx("c82a26")]))
	cv.rect(x0 + 38, y0 + 50, 3, 20, hx("6a4a3a"))
	# sân + bồn cỏ
	cv.rect(x0 + 3, y0 + 62, 50, 9, hx("d8c8a8"))
	cv.rect(x0 + 3, y0 + 62, 50, 2, hx("7ab05a"))
	cv.hline(x0 + 3, y0 + 64, 50, hx("bcae90"))
	# khung gỗ sơn xanh
	fr = ramp(hx("3f8a8a"))
	cv.rect(x0, y0, 56, 3, fr[2])
	cv.hline(x0, y0, 56, fr[4])
	cv.rect(x0, y1 - 3, 56, 3, fr[1])
	cv.hline(x0, y1 - 1, 56, fr[0])
	cv.rect(x0, y0, 3, y1 - y0, fr[3])
	cv.rect(x1 - 3, y0, 3, y1 - y0, fr[1])
	cv.rect(x0 + 3, 58, 50, 2, fr[2])
	cv.hline(x0 + 3, 59, 50, fr[0])
	# song sắt tròn (đổ bóng)
	for x in range(x0 + 9, x1 - 3, 9):
		cv.vline(x, y0 + 3, y1 - y0 - 6, hx("3a4a5a"))
		cv.vline(x + 1, y0 + 3, y1 - y0 - 6, hx("6a8094"))
	# bậu cửa
	sill = ramp(hx("d8c8a0"))
	cv.rect(x0 - 3, y1, 62, 3, sill[3])
	cv.hline(x0 - 3, y1, 62, sill[4])
	cv.hline(x0 - 3, y1 + 2, 62, sill[0])
	cv.darken_box(x0 - 2, y1 + 3, x1 + 3, y1 + 5, 0.25)
	# cánh chớp mở hai bên (lá sách)
	for sx in (x0 - 7, x1 + 1):
		for y in range(y0, y1):
			c = fr[3] if (y - y0) % 3 == 0 else fr[2] if (y - y0) % 3 == 1 else fr[0]
			cv.hline(sx, y, 6, c)
		cv.vline(sx, y0, y1 - y0, fr[1])
		cv.vline(sx + 5, y0, y1 - y0, fr[0])


def banner_and_clock(cv: L):
	# băng rôn vải đỏ x 96–288, y 0–12 (giữ dải đỏ trơn để game in chữ)
	red = ramp(hx("c8302a"))
	for y in range(0, 12):
		for x in range(96, 288):
			c = red[2]
			if y == 0:
				c = red[3]
			elif y >= 10:
				c = red[1]
			# nếp vải chùng nhẹ
			u = (x - 96) % 48
			if 1 < y < 10 and u == 24:
				c = red[1]
			if 1 < y < 10 and u == 25:
				c = red[3]
			cv.set(x, y, c)
	cv.hline(96, 11, 192, red[0])
	# tua vàng 2 đầu + đinh
	for x in (96, 287):
		cv.vline(x, 0, 12, hx("e8b840"))
	for x in (97, 286):
		cv.set(x, 1, hx("d8dce4"))
	for x in range(97, 287, 2):
		cv.set(x, 12, hx("e8b840") if x % 4 == 1 else hx("b8822a"))
	# sao vàng hai đầu băng rôn
	for cx in (103, 280):
		for (dx, dy) in [(0, -3), (-1, -2), (0, -2), (1, -2), (-3, -1), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (3, -1),
				(-1, 0), (0, 0), (1, 0), (-2, 1), (-1, 1), (1, 1), (2, 1), (-2, 2), (2, 2)]:
			cv.set(cx + dx, 6 + dy, hx("f8d840"))
	# đồng hồ tròn x 312–328, y 4–20
	cv.ellipse(320, 12, 8.5, 8.5, hx("5a3a2e"))
	cv.ellipse(320, 12, 7.5, 7.5, hx("8a5a3a"))
	cv.ellipse(320, 12, 6.3, 6.3, hx("f8f4e8"))
	cv.ellipse(319.5, 11.5, 4.5, 4.5, hx("fffcf4"))
	for k in range(12):
		t = k / 12 * math.tau
		cv.set(320 + math.cos(t) * 5.2, 12 + math.sin(t) * 5.2, hx("8a7a70") if k % 3 else hx("3a2a30"))
	cv.line(320, 12, 320, 8, hx("2a2a2a"))
	cv.line(320, 12, 323, 13, hx("2a2a2a"))
	cv.line(320, 12, 317, 16, hx("d0302a"))
	cv.set(316, 8, hx("ffffff"))
	cv.darken_box(323, 20, 328, 22, 0.25)


def tube_lights(cv: L):
	"""Đèn tuýp trên tường (nguồn sáng trắng lạnh): trái (14..58, 15) và phải (332..372, 15)."""
	for (x0, x1) in [(14, 58), (332, 372)]:
		cv.rect(x0, 14, x1 - x0, 4, hx("d8d8d0"))
		cv.hline(x0, 14, x1 - x0, hx("f0f0e8"))
		cv.rect(x0 + 2, 17, x1 - x0 - 4, 2, hx("fbfdf6"))
		cv.hline(x0 + 2, 18, x1 - x0 - 4, hx("e4f0f0"))
		cv.rect(x0 - 1, 15, 2, 4, hx("8a8a92"))
		cv.rect(x1 - 1, 15, 2, 4, hx("8a8a92"))
		cv.darken_box(x0, 19, x1, 21, 0.18)
		# dây điện chạy dọc tường
		cv.vline(x1 + 3, 3, 13, hx("e8e4d8"))
		cv.hline(x1, 15, 4, hx("e8e4d8"))
	# công tắc + ổ điện
	cv.rect(70, 104, 5, 7, hx("f4f0e6"))
	cv.set(72, 106, hx("3a3442"))
	cv.vline(72, 66, 38, hx("e8e4d8"))


def board(cv: L):
	x0, y0, x1, y1 = BOARD
	wood = ramp(WOOD)
	cv.fill(x0 - 5, y0 - 5, x1 - x0 + 10, y1 - y0 + 10, wood_fn(WOOD, 31))
	cv.hline(x0 - 5, y0 - 5, x1 - x0 + 10, wood[4])
	cv.vline(x0 - 5, y0 - 5, y1 - y0 + 10, wood[3])
	cv.hline(x0 - 5, y1 + 4, x1 - x0 + 10, wood[0])
	cv.vline(x1 + 4, y0 - 5, y1 - y0 + 10, wood[0])
	cv.hline(x0 - 1, y0 - 1, x1 - x0 + 2, wood[0])
	cv.vline(x0 - 1, y0 - 1, y1 - y0 + 2, wood[0])
	cv.hline(x0, y1, x1 - x0, wood[3])
	g = ramp(hx("2e5a46"))

	def surf(x, y):
		n = vnoise(x, y, 30, 4096, 33) * 0.7 + vnoise(x, y, 14, 4096, 34) * 0.3
		c = g[2]
		hi = mix(g[2], g[3], 0.2)
		lo = mix(g[2], g[1], 0.22)
		if n > 0.62:
			c = hi if (n > 0.65 or dith(x, y, (n - 0.62) / 0.03)) else g[2]
		elif n < 0.34:
			c = lo if (n < 0.31 or dith(x, y, (0.34 - n) / 0.03)) else g[2]
		# vệt lau phấn (vòng cung)
		for (cx, cy, rr) in [(130, 108, 30), (240, 104, 26), (190, 40, 60)]:
			d = math.hypot(x - cx, (y - cy) * 1.6)
			if abs(d - rr) < 1.2 and h2(x // 2, y, 35) < 0.45:
				c = mix(c, hx("e8f0e0"), 0.13)
		if h2(x, y, 36) < 0.004:
			c = mix(c, hx("f0f4e8"), 0.25)
		return c
	cv.fill(x0, y0, x1 - x0, y1 - y0, surf)
	# bóng khung trên mặt bảng
	cv.darken_box(x0, y0, x1, y0 + 1, 0.3)
	cv.darken_box(x0, y0, x0 + 1, y1, 0.3)
	# máng phấn + phấn + giẻ lau
	cv.rect(x0 - 8, y1 + 4, x1 - x0 + 16, 4, wood[2])
	cv.hline(x0 - 8, y1 + 4, x1 - x0 + 16, wood[4])
	cv.hline(x0 - 8, y1 + 7, x1 - x0 + 16, wood[0])
	cv.darken_box(x0 - 7, y1 + 8, x1 + 8, y1 + 10, 0.3)
	for (x, c) in [(x0 + 20, hx("f8f8f0")), (x0 + 27, hx("f8f8f0")), (x0 + 32, hx("f0a8a8")), (x0 + 37, hx("f8e08a"))]:
		cv.rect(x, y1 + 2, 4, 2, c)
		cv.set(x + 3, y1 + 3, tone(c, -1.2))
	cv.rect(x1 - 30, y1 + 1, 12, 3, hx("6a4a32"))
	cv.rect(x1 - 30, y1 + 1, 12, 1, hx("9a6a42"))
	cv.rect(x1 - 29, y1 + 3, 10, 1, hx("e8e4d8"))
	for k in range(x0 - 6, x1 + 6, 9):  # bụi phấn rơi trên máng
		cv.set(k + int(h2(k, 0, 9) * 5), y1 + 4, hx("e8e8e0"))


def platform_and_desk(cv: L):
	# bục giảng gỗ x 70–384, mặt y 140, mép 141–150
	wood = ramp(hx("8a5a32"))
	cv.fill(70, 140, W - 70, 10, wood_fn(hx("8a5a32"), 41, plank=5))
	cv.hline(70, 140, W - 70, wood[4])
	cv.hline(70, 149, W - 70, wood[0])
	cv.vline(70, 140, 10, wood[3])
	# bàn giáo viên x 300–384, y 112–150
	d = L()
	d.fill(300, 116, 84, 30, wood_fn(WOOD, 42, plank=None))
	wr = ramp(WOOD)
	d.rect(298, 112, 86, 4, wr[3])
	d.hline(298, 112, 86, wr[4])
	d.hline(298, 115, 86, wr[1])
	# ô pa-nô mặt trước
	for px0 in (306, 346):
		d.rect(px0, 120, 32, 22, wr[1])
		d.rect(px0 + 1, 121, 30, 20, wr[2])
		d.hline(px0, 120, 32, wr[0])
		d.vline(px0, 120, 22, wr[0])
		d.hline(px0 + 1, 141, 31, wr[3])
		d.vline(px0 + 31, 121, 21, wr[3])
	d.rect(300, 146, 84, 4, wr[0])
	# đồ trên bàn: chồng sách, hộp phấn, ly bút, bình hoa, sổ điểm
	for i, c in enumerate([hx("d84a3a"), hx("3a6ad8"), hx("f0c040"), hx("5aa04a")]):
		d.rect(306 + (i % 2), 108 - i * 3, 20 - i * 2, 3, c)
		d.hline(306 + (i % 2), 108 - i * 3, 20 - i * 2, tone(c, 1))
		d.vline(306 + (i % 2), 108 - i * 3, 3, hx("f4f0e6"))
	d.rect(330, 107, 8, 5, hx("f4f0e6"))
	d.hline(330, 107, 8, hx("ffffff"))
	d.rect(331, 105, 2, 2, hx("f8f8f0"))
	d.rect(334, 105, 2, 2, hx("f0a8a8"))
	# ly bút
	d.rect(344, 102, 6, 10, hx("4a7ad8"))
	d.vline(344, 102, 10, hx("7aa0f0"))
	d.vline(345, 98, 4, hx("d84a3a"))
	d.vline(347, 97, 5, hx("2e2c36"))
	d.vline(348, 99, 3, hx("3a8a4a"))
	# bình hoa cúc
	d.rect(362, 102, 7, 10, hx("e8e4dc"))
	d.vline(362, 102, 10, hx("ffffff"))
	d.vline(368, 102, 10, hx("b8b4ac"))
	for (fx, fy) in [(361, 96), (365, 94), (369, 97), (364, 99)]:
		d.set(fx, fy + 3, hx("4a8a3a"))
		d.rect(fx - 1, fy, 3, 3, hx("f8d040"))
		d.set(fx, fy + 1, hx("c87a2a"))
	# sổ điểm mở
	d.rect(372, 109, 10, 3, hx("f4f0e6"))
	d.vline(377, 109, 3, hx("c8c0b0"))
	d.outline()
	cv.paste(d)


def left_cabinet(cv: L):
	"""Tủ sách gỗ x 4–56, y 102–150 + quả địa cầu + chậu cây; thùng rác + chổi góc trái."""
	c = L()
	wood = ramp(hx("9a6438"))
	c.fill(6, 108, 48, 42, wood_fn(hx("9a6438"), 51))
	c.rect(4, 106, 52, 3, wood[3])
	c.hline(4, 106, 52, wood[4])
	c.rect(9, 111, 42, 16, hx("4a3430"))
	c.rect(9, 130, 42, 16, hx("4a3430"))
	rng = random.Random(4)
	for sy in (127, 146):
		x = 10
		while x < 50:
			w = rng.randrange(2, 4)
			h = rng.randrange(10, 15)
			col = rng.choice([hx("d84a3a"), hx("3a6ad8"), hx("f0c040"), hx("5aa04a"), hx("e8e0d0"), hx("c87a3a")])
			c.rect(x, sy - h, w, h, col)
			c.vline(x, sy - h, h, tone(col, 0.8))
			c.hline(x, sy - h + 3, w, tone(col, -1.2))
			x += w + (1 if rng.random() < 0.3 else 0)
			if rng.random() < 0.08:
				c.line(x, sy - 1, x + 4, sy - 11, hx("8a5a3a"))
				x += 6
	c.hline(9, 127, 42, wood[1])
	c.hline(9, 128, 42, wood[3])
	# quả địa cầu
	c.rect(19, 102, 2, 4, hx("8a6a3a"))
	c.rect(15, 104, 10, 2, hx("6a4a2a"))
	c.ellipse(20, 97, 5.5, 5.5, hx("4a8ad8"))
	c.set(18, 95, hx("6ab05a"))
	c.rect(19, 96, 3, 2, hx("6ab05a"))
	c.rect(21, 99, 2, 2, hx("8ac06a"))
	c.set(17, 94, hx("a8d0f8"))
	c.line(14, 91, 26, 103, hx("c89a4a"))
	c.outline()
	cv.paste(c)
	potted(cv, 40, 98, hx("c86a3a"), hx("4f9a48"), 51, w=10, h=8)
	contact_shadow(cv, 30, 150, 28, 2, 0.4)
	# thời khoá biểu dán giữa cửa sổ và bảng (x 66–77, y 30–58)
	cv.rect(66, 28, 11, 30, hx("f8f4e6"))
	cv.hline(66, 28, 11, hx("d0302a"))
	cv.hline(66, 29, 11, hx("d0302a"))
	for yy in range(32, 56, 3):
		cv.hline(67, yy, 9, hx("c8c0b0"))
		cv.set(70, yy + 1, hx("3a6ad8"))
		cv.set(73, yy + 1, hx("d84a3a") if yy % 2 else hx("5a9a3a"))
	cv.set(71, 27, hx("d84a3a"))
	cv.darken_box(77, 30, 78, 59, 0.25)
	# thùng rác + chổi (x 58–68)
	cv.rect(58, 136, 10, 12, hx("4a8a6a"))
	cv.hline(58, 136, 10, hx("6ab08a"))
	cv.vline(67, 137, 11, hx("2e6a4a"))
	cv.line(76, 108, 70, 146, hx("b88a4a"))
	cv.poly([(68, 140), (73, 140), (75, 149), (66, 149)], hx("d8b860"))
	cv.line(69, 141, 68, 149, hx("a8843a"))
	contact_shadow(cv, 66, 149, 8, 1.2, 0.4)


def floor(cv: L):
	"""Sàn gạch bông phối cảnh y 150–216 (điểm tụ (192,-120))."""
	vx, vy = 192, -120
	rows = [150]
	h_ = 7
	while rows[-1] < H:
		rows.append(rows[-1] + h_)
		h_ += 1
	ca = hx("dccaa6")
	cb = hx("c08a6a")
	cc = hx("8aa8a0")
	for y in range(150, H):
		k = max(i for i, r in enumerate(rows) if r <= y)
		r0 = rows[k]
		r1 = rows[k + 1]
		v = (y - r0) / (r1 - r0)
		s = (y - vy) / (150 - vy)
		for x in range(W):
			u = (x - vx) / s / 22.0 + 100
			iu = int(u)
			fu = u - iu
			# hoạ tiết gạch bông: ô vàng kem viền đỏ đất, hoa 4 cánh giữa
			c = ca
			dx = abs(fu - 0.5)
			dv = abs(v - 0.5)
			if (dx < 0.1 and dv < 0.22) or (dv < 0.1 and dx < 0.22):
				c = cb if (iu + k) % 2 == 0 else cc
			elif dx < 0.04 or dv < 0.04:
				c = tone(ca, -0.35)
			elif dx > 0.44 or dv > 0.44:
				c = tone(ca, -0.55)
			if fu < 0.03 or v < 0.04:
				c = hx("8a7660")
			# mòn + bẩn
			n = vnoise(x, y, 13, 4096, 55)
			if n > 0.66 and dith(x, y, (n - 0.66) * 4):
				c = tone(c, -0.5)
			if h2(x, y, 56) < 0.02:
				c = tone(c, 0.6)
			cv.set(x, y, c)
	# bóng tường đổ lên sàn ở chân
	for y in range(150, 154):
		for x in range(W):
			if dith(x, y, 1 - (y - 150) / 4):
				cv.blend(x, y, hx("4a3050"), 0.3)
	# giấy vụn, phấn rơi, cặp sách dưới gầm
	for (x, y, c) in [(120, 158, hx("f4f0e6")), (230, 162, hx("f4f0e6")), (300, 196, hx("e8e4dc")), (60, 196, hx("f8d040"))]:
		cv.rect(x, y, 3, 2, c)
		cv.set(x + 2, y + 1, tone(c, -1))


def build_bg():
	cv = L()
	cv.rect(0, 0, W, H, WALL)
	wall(cv)
	window(cv, 8)
	window(cv, 320)
	tube_lights(cv)
	banner_and_clock(cv)
	board(cv)
	floor(cv)
	platform_and_desk(cv)
	left_cabinet(cv)
	# đế quạt trần
	cv.rect(33, 0, 7, 2, hx("d8d8d0"))
	cv.hline(33, 1, 7, hx("a8a8a0"))
	opaque(cv)
	cv.save_to(PAGE, "bg")


# ============================================================================ bàn học (lớp trước)

def build_desks():
	fg = L()
	wr = ramp(hx("b07a44"))
	rng = random.Random(7)
	for row, (y, h) in enumerate([(176, 14), (204, 14)]):
		# chân bàn sắt
		for x in range(40 + row * 20, W, 96):
			fg.rect(x, y + h, 4, H - y - h, hx("4a5a6a"))
			fg.vline(x, y + h, H - y - h, hx("7a8a9a"))
			fg.vline(x + 3, y + h, H - y - h, hx("2e3a48"))
		# mặt bàn (nhìn hơi từ trên): mặt y..y+4 sáng, cạnh trước y+4..y+h tối
		top = wood_fn(hx("c48d52"), 61 + row, plank=None)
		fg.fill(-4, y, W + 8, 4, top)
		fg.hline(-4, y, W + 8, wr[4])
		front = wood_fn(hx("a2703e"), 71 + row, plank=None)
		fg.fill(-4, y + 4, W + 8, h - 4, front)
		fg.hline(-4, y + 4, W + 8, wr[1])
		fg.hline(-4, y + h - 1, W + 8, wr[0])
		# khe nối giữa các bàn
		for x in range(row * 48 + 88, W, 96):
			fg.vline(x, y, h, wr[0])
			fg.vline(x + 1, y, 4, wr[3])
		# vết khắc, mực
		for _ in range(6):
			x = rng.randrange(0, W - 8)
			fg.line(x, y + 1, x + rng.randrange(3, 7), y + 2, wr[1])
		for _ in range(3):
			x = rng.randrange(0, W)
			fg.set(x, y + 2, hx("3a4a8a"))
			fg.set(x + 1, y + 2, hx("3a4a8a"))
		# đồ dùng trên bàn
		x = 14 + row * 22
		while x < W - 20:
			kind = rng.randrange(5)
			if kind in (0, 1):   # vở
				c = rng.choice([hx("f4f0e6"), hx("8ab8e8"), hx("f0a8a0"), hx("a8d890")])
				fg.rect(x, y - 2, 14, 4, c)
				fg.hline(x, y - 2, 14, tone(c, 0.8))
				fg.vline(x + 7, y - 2, 4, tone(c, -1.2))
				fg.hline(x + 1, y + 1, 12, tone(c, -0.8))
				x += 20
			elif kind == 2:      # hộp bút
				c = rng.choice([hx("d84a6a"), hx("3a8ad8"), hx("f0b040")])
				fg.rect(x, y - 3, 10, 4, c)
				fg.hline(x, y - 3, 10, tone(c, 1))
				fg.hline(x, y, 10, tone(c, -1))
				fg.rect(x + 4, y - 2, 2, 2, hx("e8e8ea"))
				x += 16
			elif kind == 3:      # thước + bút chì
				fg.rect(x, y + 1, 16, 2, hx("e8d870"))
				for t in range(x + 1, x + 16, 2):
					fg.set(t, y + 1, hx("8a7a3a"))
				fg.line(x + 2, y - 1, x + 11, y, hx("f0b030"))
				fg.set(x + 11, y, hx("3a2a2a"))
				x += 22
			else:                # chai nước
				c = rng.choice([hx("6ab8e8"), hx("f08ab0"), hx("7ad08a")])
				fg.rect(x, y - 8, 5, 9, c)
				fg.vline(x, y - 8, 9, tone(c, 1.2))
				fg.rect(x + 1, y - 10, 3, 2, hx("e8e8ea"))
				x += 14
			x += rng.randrange(18, 44)
	fg.outline()
	fg.save_to(PAGE, "desks")


# ============================================================================ học sinh

SHIRT = hx("f6f6f0")


def kid_back(k, hand=False):
	w, h = 22, 34 if hand else 26
	im = L(w, h)
	oy = h - 26
	sh = ramp(SHIRT)
	hair_c = [hx("2a1e1c"), hx("241a1a"), hx("4a3024"), hx("2a1e1c")][k % 4]
	hr = ramp(hair_c)
	# thân áo trắng (vai tròn)
	im.rect(4, oy + 15, 14, 11, sh[2])
	im.rect(3, oy + 17, 16, 9, sh[2])
	im.vline(3, oy + 17, 9, sh[3])
	im.rect(15, oy + 16, 4, 10, sh[1])
	im.vline(18, oy + 17, 9, sh[0])
	im.vline(10, oy + 19, 7, sh[1])  # đường may lưng
	im.hline(4, oy + 15, 14, sh[3])
	# cổ áo
	im.rect(7, oy + 14, 8, 2, sh[3])
	im.hline(7, oy + 15, 8, sh[1])
	# đầu (sau gáy), tai
	im.ellipse(11, oy + 8.5, 6.5, 6.8, hr[2])
	im.set(4, oy + 9, SKIN)
	im.set(4, oy + 10, tone(SKIN, -1))
	im.set(17, oy + 9, SKIN)
	im.set(17, oy + 10, tone(SKIN, -1))
	im.rect(8, oy + 14, 6, 1, SKIN)  # gáy
	# bóng tóc
	for y in range(oy + 2, oy + 15):
		for x in range(4, 18):
			c = im.get(x, y)
			if c[:3] == hr[2][:3]:
				if x > 13 or y > oy + 12:
					im.set(x, y, hr[1])
				if x < 9 and y < oy + 7:
					im.set(x, y, hr[3])
	im.set(8, oy + 4, hr[4])
	im.set(9, oy + 3, hr[4])
	im.hline(6, oy + 5, 3, hr[3])
	if k == 1:   # tóc dài buộc nơ hồng
		im.rect(9, oy + 12, 4, 7, hr[2])
		im.vline(12, oy + 12, 7, hr[1])
		im.rect(8, oy + 11, 6, 2, hx("e84a7a"))
		im.set(10, oy + 11, hx("ff8ab0"))
	if k == 2:   # tóc xoăn nâu, chỏm
		im.set(11, oy + 1, hr[2])
		im.set(12, oy + 1, hr[2])
		im.set(12, oy, hr[1])
	if k == 3:   # khăn quàng đỏ
		im.poly([(6, oy + 15), (16, oy + 15), (11, oy + 20)], hx("d8302a"))
		im.hline(6, oy + 15, 10, hx("f0503a"))
		im.set(11, oy + 19, hx("a81e1a"))
	if k == 0:   # tóc húi cua
		for x in range(6, 16, 2):
			im.set(x, oy + 13, tone(SKIN, -0.3))
	if hand:
		# tay phải giơ cao
		im.rect(16, 2, 4, 17, sh[2])
		im.vline(19, 2, 17, sh[1])
		im.vline(16, 2, 17, sh[3])
		im.rect(16, 0, 4, 3, SKIN)
		im.set(16, 0, tone(SKIN, 0.8))
		im.set(19, 2, tone(SKIN, -1))
	im.outline()
	return im


def build_kids():
	frames([kid_back(k) for k in range(4)]).save_to(PAGE, "kids")
	kid_back(0, hand=True).save_to(PAGE, "kid_hand")


def build_fan():
	fs = []
	for f in range(2):
		im = L(48, 10)
		m = ramp(hx("a8aab0"))
		im.rect(23, 0, 2, 5, m[1])
		im.vline(23, 0, 5, m[3])
		im.ellipse(24, 6.5, 4.2, 2.6, m[2])
		im.hline(21, 5, 6, m[4])
		im.hline(21, 8, 6, m[0])
		im.set(24, 9, m[0])
		bl = ramp(hx("d8d4c4"))
		if f == 0:
			im.rect(2, 6, 18, 2, bl[2])
			im.hline(2, 6, 18, bl[4])
			im.rect(28, 5, 18, 2, bl[2])
			im.hline(28, 6, 18, bl[1])
			im.rect(0, 7, 3, 1, bl[1])
		else:
			im.rect(8, 5, 12, 2, bl[1])
			im.hline(8, 5, 12, bl[3])
			im.rect(28, 6, 12, 2, bl[2])
			im.hline(28, 7, 12, bl[0])
			# blade thứ 3 hướng về người xem (ngắn)
			im.rect(22, 8, 4, 2, bl[3])
		im.outline()
		fs.append(im)
	frames(fs).save_to(PAGE, "fan")


def build_cards():
	c = L(100, 18)
	paper = ramp(hx("f6efd8"))
	for y in range(18):
		for x in range(100):
			col = paper[2]
			if h2(x, y, 5) < 0.012:
				col = mix(paper[2], paper[1], 0.5)
			c.set(x, y, col)
	c.hline(0, 0, 100, paper[4])
	c.rect(0, 15, 100, 3, hx("dccca0"))
	c.hline(0, 17, 100, hx("b8a478"))
	c.vline(0, 0, 18, hx("c8b888"))
	c.vline(99, 0, 18, hx("b8a478"))
	# góc gấp
	c.set(99, 0, hx("2e5a46"))
	c.set(98, 0, hx("d8c8a0"))
	c.set(99, 1, hx("d8c8a0"))
	# nam châm đỏ giữa trên
	c.rect(48, 0, 4, 2, hx("d8402e"))
	c.set(48, 0, hx("f88a6a"))
	c.save_to(PAGE, "card")
	s = L(104, 22)
	y_ = ramp(hx("ffd84a"))
	s.rect(0, 0, 104, 22, y_[2])
	s.rect(2, 2, 100, 18, (0, 0, 0, 0))
	# xoá vùng trong
	for yy in range(2, 20):
		for xx in range(2, 102):
			s.p[xx, yy] = (0, 0, 0, 0)
	s.hline(0, 0, 104, y_[4])
	s.vline(0, 0, 22, y_[3])
	s.hline(0, 21, 104, y_[0])
	s.vline(103, 0, 22, y_[1])
	for (x, y) in [(0, 0), (103, 0), (0, 21), (103, 21)]:
		s.p[x, y] = (0, 0, 0, 0)
	s.save_to(PAGE, "card_sel")


if __name__ == "__main__":
	build_bg()
	build_desks()
	build_kids()
	build_fan()
	build_cards()
	print("built class")
