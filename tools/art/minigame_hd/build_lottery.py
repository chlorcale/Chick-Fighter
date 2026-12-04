"""Trang VÉ SỐ (lottery) – bản vẽ lại chi tiết kiểu Stardew Valley.

Ghi đè game/art/minigames/lottery/: bg.png (384×216 đục), ticket.png (66×38), result_board.png (200×70), coin.png (12×12).
seller.png giữ nguyên (sprite NPC có sẵn).

Bố cục giữ theo lottery_game.gd: người bán đứng chân (206,174), người chơi (100,196); chế độ dò số: bảng kết quả
vẽ tại (92,36) → che x 92–292, y 36–106, 6 ô cào tại (105+30i, 62) cỡ 26×34 (toạ độ trong bảng: x 13..189, y 26..60),
tiêu đề bảng in lên dải đỏ (3,3) 194×13; vé mua 5 tờ ở hàng y≈146–202 (x 47–337).
Vé: số in ở (25,11) trong vé → giữ trống vùng x 24–62, y 10–22.

Chạy:  python tools/art/minigame_hd/build_lottery.py
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_town import (C, H, L, W, bulb, cable, contact_shadow, corrugated_fn, crack, dith, h2, hx, leafy, mix,  # noqa: E402
	opaque, peel, plaster_fn, potted, ramp, stool, stops_fill, text, text_c, text_w, tone, vnoise, wood_fn)

PAGE = "lottery"
WALL = hx("ecd6a8")
WALL2 = hx("d9e2c8")
SIDE = hx("d2b48e")


# ============================================================================ nền

def upper_floor(cv: L):
	"""y 0–18: chân tầng lầu, ban công lan can sắt + chậu cây, gờ bê tông nhỏ giọt ố."""
	cv.fill(0, 0, W, 18, plaster_fn(hx("e8c890"), 201, stain=hx("9a8060"), cell=14))
	# ô cửa sổ tầng trên (chỉ thấy phần đáy)
	for x in (20, 150, 290):
		cv.rect(x, 0, 60, 6, hx("4a4656"))
		for gx in range(x + 2, x + 60, 5):
			cv.vline(gx, 0, 6, hx("2f2c38"))
		cv.rect(x - 2, 6, 64, 2, hx("c8b090"))
	# lan can + chậu
	for x in range(0, W):
		if x % 6 == 0:
			cv.vline(x, 8, 7, hx("3c3a48"))
	cv.hline(0, 8, W, hx("5a5866"))
	cv.hline(0, 7, W, hx("8a8896"))
	rng = random.Random(3)
	for x in range(8, W - 10, 31):
		pc = rng.choice([hx("b85a3a"), hx("c8704a"), hx("8a6a9a")])
		potted(cv, x, 9, pc, rng.choice([hx("4f9a48"), hx("6aa848"), hx("3f8a5a")]), x, w=9, h=5,
			flowers=rng.choice([hx("f05a7a"), hx("f8d84a"), hx("f0f0f0"), None]))
	# gờ bê tông
	slab = ramp(hx("c8bca8"))
	cv.rect(0, 14, W, 5, slab[2])
	cv.hline(0, 14, W, slab[4])
	cv.hline(0, 18, W, slab[0])
	for x in range(3, W, 13):  # vệt ố chảy
		ln = 2 + int(h2(x, 1, 5) * 5)
		for k in range(ln):
			cv.blend(x, 19 + k, hx("6a5a50"), 0.35 - k * 0.04)


def facade(cv: L):
	# tường trệt y 19–122
	cv.fill(0, 19, W, 103, plaster_fn(WALL, 211, stain=hx("a08458"), stain_amt=0.4, cell=18, wet_bottom=(100, 22)))
	# bóng dưới gờ
	for y in range(19, 26):
		for x in range(W):
			if dith(x, y, 1 - (y - 19) / 7):
				cv.blend(x, y, hx("5a3a58"), 0.22)
	# ---- ô 1: quán cà phê x 4–126
	cafe(cv)
	# ---- ô 2: cửa cuốn đóng x 136–246
	cv.rect(134, 32, 114, 4, hx("6a6a72"))
	cv.fill(136, 36, 110, 84, corrugated_fn(hx("8aa8a0"), 3, seed=5, rust=0.07, horizontal=True))
	cv.hline(136, 36, 110, hx("4a5a58"))
	cv.rect(136, 116, 110, 4, hx("5a6a68"))
	cv.rect(186, 112, 10, 3, hx("4a4a52"))  # tay nắm
	# giấy quảng cáo dán bậy + số điện thoại xịt sơn
	for (x, y, w, h, c) in [(144, 60, 12, 15, hx("f4ecd8")), (160, 66, 10, 12, hx("f8e080")), (226, 58, 12, 14, hx("e8f0f4"))]:
		cv.rect(x, y, w, h, c)
		cv.hline(x, y, w, tone(c, 0.6))
		for k in range(y + 3, y + h - 2, 2):
			cv.hline(x + 2, k, w - 4 - (k % 3), tone(c, -2.2))
		cv.set(x + w - 1, y + h - 1, tone(c, -1))
	text(cv, 184, 80, "KHOAN CAT", hx("3a3a4a"))
	text(cv, 184, 86, "0903 888", hx("3a3a4a"))
	# ---- ô 3: nhà thuốc x 256–378
	pharmacy(cv)
	# trụ cột + hộp điện, ống dây
	for x0 in (0, 126, 246, 378):
		w = 10 if 0 < x0 < 378 else 4 if x0 == 0 else 6
		r = ramp(hx("e2c896"))
		for y in range(19, 122):
			for x in range(x0, x0 + w):
				t = (x - x0) / max(1, w - 1)
				c = r[3] if t < 0.2 else r[2] if t < 0.75 else r[1]
				if h2(x, y // 2, 71) < 0.05:
					c = tone(c, -0.8)
				cv.set(x, y, c)
	# hộp đồng hồ điện trên cột x 126–136 + dây rối
	cv.rect(124, 44, 14, 16, hx("d8d4c8"))
	cv.hline(124, 44, 14, hx("f0ece4"))
	cv.rect(126, 47, 10, 6, hx("3a4a52"))
	text(cv, 127, 48, "88", hx("9ae0a0"))
	cv.vline(137, 45, 15, hx("9a9488"))
	for k in range(4):
		cable(cv, 128 + k * 2, 60, 128 + k * 3 - 2, 120, 2 + k, [hx("2e2c36"), hx("4a4250"), hx("3a3442"), hx("2e2c36")][k])
	cable(cv, 0, 24, 131, 46, 8, hx("3a3442"))
	cable(cv, 131, 46, 384, 28, 14, hx("2e2c36"))
	cable(cv, 131, 47, 384, 34, 20, hx("4a4250"))
	# bậc thềm gạch y 118–124
	st = ramp(hx("b8a48a"))
	cv.rect(0, 118, W, 6, st[2])
	cv.hline(0, 118, W, st[4])
	cv.hline(0, 119, W, st[3])
	cv.hline(0, 123, W, st[0])
	for x in range(0, W, 16):
		cv.vline(x, 119, 4, st[1])


def cafe(cv: L):
	x0, x1 = 4, 126
	# biển hiệu
	r = ramp(hx("2f6a5a"))
	cv.rect(x0 + 6, 22, x1 - x0 - 12, 11, r[2])
	cv.hline(x0 + 6, 22, x1 - x0 - 12, r[4])
	cv.hline(x0 + 6, 32, x1 - x0 - 12, r[0])
	text_c(cv, (x0 + x1) // 2 - 6, 25, "CA PHE  GIAI KHAT", hx("fbe9b0"), shadow=r[0])
	# hình ly cà phê trên biển
	cv.rect(x1 - 16, 24, 5, 6, hx("f4ecd8"))
	cv.set(x1 - 11, 26, hx("f4ecd8"))
	cv.hline(x1 - 16, 24, 5, hx("8a5a3a"))
	# cửa cuốn kéo lên
	cv.fill(x0, 34, x1 - x0, 5, corrugated_fn(hx("9a9ea6"), 2, horizontal=True))
	# trong quán (tối hơn, ấm)
	stops_fill(cv, x0, 39, x1, 118, [(39, "#5a4a52"), (50, "#6a5858"), (84, "#7a6660"), (100, "#8a7466")], edge=3)
	# tường trong ốp gạch dưới
	for y in range(92, 118):
		for x in range(x0, x1):
			if (x % 6 == 0) or (y % 6 == 0):
				cv.blend(x, y, hx("4a3c44"), 0.35)
	# kệ ly + menu nhỏ + tủ mát phát sáng
	cv.rect(12, 54, 40, 2, hx("8a6a4a"))
	for k in range(14, 50, 4):
		cv.rect(k, 50, 3, 4, hx("e8e0d0"))
		cv.set(k, 50, hx("ffffff"))
	cv.rect(58, 44, 22, 16, hx("2a3a30"))
	cv.rect(57, 43, 24, 1, hx("8a6a4a"))
	for i in range(4):
		cv.hline(60, 47 + i * 3, 12 + (i * 5) % 7, hx("e8e4d0"))
	# tủ mát
	fr = ramp(hx("d8dce4"))
	cv.rect(92, 44, 28, 72, fr[2])
	cv.vline(92, 44, 72, fr[4])
	cv.vline(119, 44, 72, fr[0])
	cv.rect(95, 50, 22, 54, hx("cfeaf0"))
	for sy in (60, 72, 84, 96):
		cv.hline(95, sy, 22, hx("8aa0a8"))
		for k in range(96, 116, 3):
			c = [hx("e84a3a"), hx("f0c040"), hx("4aa04a"), hx("3a7ad8"), hx("f08a3a")][(k + sy) % 5]
			cv.rect(k, sy - 7, 2, 7, c)
			cv.set(k, sy - 7, tone(c, 1.2))
	cv.rect(95, 45, 22, 4, hx("c8302a"))
	text_c(cv, 106, 45, "LANH", hx("fff0d0"))
	for k in range(52, 104, 9):  # phản chiếu kính
		cv.blend(98 + (k % 5), k, hx("ffffff"), 0.6)
	cv.rect(116, 70, 2, 14, fr[0])
	# bàn ghế trong quán
	for (x, c) in [(20, hx("d84a3a")), (48, hx("3a6ad8")), (66, hx("d84a3a"))]:
		stool(cv, x, 106, c, w=10, h=8)
	cv.rect(30, 98, 16, 3, hx("6a4a32"))
	cv.hline(30, 98, 16, hx("9a6a42"))
	cv.vline(37, 101, 13, hx("4a3424"))
	cv.rect(34, 95, 3, 3, hx("f4ecd8"))
	cv.rect(40, 95, 3, 3, hx("c8783a"))
	# bóng đèn treo trong quán (nguồn sáng ấm)
	bulb(cv, 64, 66, 39)


def pharmacy(cv: L):
	x0, x1 = 256, 378
	r = ramp(hx("2e8a52"))
	cv.rect(x0 + 6, 22, x1 - x0 - 12, 11, r[2])
	cv.hline(x0 + 6, 22, x1 - x0 - 12, r[4])
	cv.hline(x0 + 6, 32, x1 - x0 - 12, r[0])
	text_c(cv, (x0 + x1) // 2 + 6, 25, "NHA THUOC", hx("ffffff"), shadow=r[0])
	for (dx, dy, w, h) in [(-1, -3, 3, 7), (-3, -1, 7, 3)]:
		cv.rect(x0 + 18 + dx, 27 + dy, w, h, hx("ffffff"))
	# cửa kính + kệ thuốc sáng
	stops_fill(cv, x0, 34, x1, 118, [(34, "#d8e8e4"), (60, "#e4eee8"), (100, "#d4ddd6")], edge=3)
	for sy in (50, 64, 78):
		cv.rect(x0 + 6, sy, x1 - x0 - 12, 2, hx("b8c4c4"))
		cv.hline(x0 + 6, sy + 2, x1 - x0 - 12, hx("8a9696"))
		rng = random.Random(sy)
		x = x0 + 8
		while x < x1 - 10:
			w = rng.randrange(3, 7)
			h = rng.randrange(5, 10)
			c = rng.choice([hx("f4f0e8"), hx("e84a3a"), hx("3a8ad8"), hx("f0c040"), hx("7ac05a"), hx("f08ab0")])
			cv.rect(x, sy - h, w, h, c)
			cv.hline(x, sy - h, w, tone(c, 0.8))
			cv.vline(x + w - 1, sy - h, h, tone(c, -0.8))
			x += w + 1
	# quầy kính
	cv.rect(x0 + 20, 90, 80, 28, hx("b8d4d4"))
	cv.hline(x0 + 20, 90, 80, hx("f0fafa"))
	cv.rect(x0 + 20, 112, 80, 6, hx("8aa0a0"))
	for k in range(x0 + 26, x0 + 96, 16):
		cv.rect(k, 98, 10, 6, hx("f4f0e8"))
		cv.hline(k, 100, 10, hx("e84a3a"))
	# khung cửa nhôm
	for k in (x0 + 4, x0 + 60, x1 - 6):
		cv.rect(k, 34, 2, 84, hx("a8acb4"))
		cv.vline(k, 34, 84, hx("e0e4e8"))
	for k in range(x0 + 10, x1 - 6, 22):
		for t in range(30):
			cv.blend(k + t // 2, 40 + t, hx("ffffff"), 0.35)
	# hộp đèn chữ thập xanh (nguồn sáng)
	cv.rect(x0 + 6, 38, 1, 4, hx("6a6a72"))
	cv.rect(x0 + 6, 42, 13, 13, hx("e8f4ee"))
	cv.rect(x0 + 11, 44, 3, 9, hx("2ad06a"))
	cv.rect(x0 + 8, 47, 9, 3, hx("2ad06a"))
	cv.set(x0 + 12, 45, hx("b0ffc8"))


def sidewalk(cv: L):
	"""Vỉa hè gạch đỏ cam (gạch tàu) y 124–216, hàng gạch to dần cho chiều sâu, rêu, nứt, lá rụng."""
	y = 124
	h_ = 8
	i = 0
	while y < H:
		tw = int(h_ * 2.2)
		off = (i % 2) * tw // 2
		for yy in range(y, min(H, y + h_)):
			for x in range(W):
				lx = (x + off) % tw
				ly = yy - y
				k = (x + off) // tw
				base = SIDE if (k + i) % 4 else tone(SIDE, -0.35)
				if h2(k, i, 9) < 0.12:
					base = tone(SIDE, 0.35)
				n = vnoise(x, yy, 11, 4096, 44)
				c = base
				if n > 0.68 and dith(x, yy, (n - 0.68) * 6):
					c = tone(base, -0.55)
				if ly == 0 or lx == 0:
					c = hx("8e7a68")
					if h2(x, yy, 3) < 0.12:
						c = hx("6a8a4a")  # rêu kẽ gạch
				elif ly == 1 or lx == 1:
					c = tone(base, 0.65)
				elif ly == h_ - 1:
					c = tone(base, -0.6)
				if h2(x, yy, 45) < 0.025:
					c = tone(c, -0.9)
				cv.set(x, yy, c)
		y += h_
		h_ = min(h_ + 1, 15)
		i += 1
	# bóng chân tường
	for y in range(124, 129):
		for x in range(W):
			if dith(x, y, 1 - (y - 124) / 5):
				cv.blend(x, y, hx("5a3a50"), 0.3)
	crack(cv, 168, 140, 10, 1)
	crack(cv, 300, 180, 8, 2)
	rng = random.Random(8)
	for _ in range(50):
		x, y = rng.randrange(0, W), rng.randrange(126, 214)
		c = rng.choice([hx("c9a24a"), hx("a8b04a"), hx("8aa040"), hx("d8b860"), hx("b8783a")])
		cv.set(x, y, c)
		if rng.random() < 0.5:
			cv.set(x + 1, y + (rng.random() < 0.5), tone(c, -0.8))
	# vé số cũ rơi
	for (x, y) in [(150, 186), (318, 168)]:
		cv.rect(x, y, 6, 3, hx("f4ecd8"))
		cv.hline(x, y, 6, hx("d84a3a"))


def tree(cv: L):
	"""Cây me bên phải: thân x 352–364, gốc phá gạch y≈130; tán phủ trên cùng hai góc."""
	bark = ramp(hx("7a5a44"))
	for y in range(10, 132):
		w = 12 + (y > 122) * 3 + (y > 127) * 3
		x0 = 352 - (y > 122) - (y > 127) * 2 + int(math.sin(y * 0.06) * 1.2)
		for x in range(x0, x0 + w):
			t = (x - x0) / w
			c = bark[3] if t < 0.2 else bark[2] if t < 0.6 else bark[1] if t < 0.85 else bark[0]
			if h2(x, y // 3, 81) < 0.13:
				c = tone(c, -0.8)
			if (y + x * 3) % 13 == 0 and 0.2 < t < 0.8:
				c = bark[0]
			cv.set(x, y, c)
	for y in range(102, 114):
		for x in range(350, 366):
			if cv.get(x, y)[3] and abs(cv.get(x, y)[0] - cv.get(x, y)[2]) > 20:
				t = (x - 350) / 16
				cv.set(x, y, hx("f0ece0") if t < 0.6 else hx("cfc8c0"))
	# rễ trồi + gạch vỡ
	for (x0, x1) in [(346, 340), (366, 374)]:
		cv.line(358, 129, x0, 133, bark[1])
		cv.line(358, 130, x1, 134, bark[1])
	contact_shadow(cv, 358, 133, 16, 3, 0.45)
	for (x, y, r) in [(372, 8, 18), (350, 2, 14), (330, 10, 10), (384, 26, 10), (14, 2, 14), (36, 4, 10), (0, 18, 9)]:
		leafy(cv, x, y, r, hx("5e9a48"), int(x * 3 + y), count=9, squash=0.75)
	rng = random.Random(12)
	for _ in range(260):
		x = rng.randrange(0, W)
		y = rng.randrange(0, 36)
		c = cv.get(x, y)
		if c[1] > 120 and c[0] < 140 and c[2] < 120:
			cv.set(x, y, rng.choice([hx("8cc860"), hx("4a843a"), hx("a8d870")]))


def stand(cv: L):
	"""Bảng vé số dựng (x 230–330, y 46–170): khung gỗ, nền xốp, vé kẹp hàng; chân gỗ."""
	s = L()
	wood = ramp(hx("9a6a3e"))
	s.fill(230, 46, 100, 90, wood_fn(hx("9a6a3e"), 21))
	s.rect(230, 46, 100, 2, wood[4])
	s.rect(230, 134, 100, 2, wood[0])
	s.rect(233, 49, 94, 84, hx("f4ecd8"))
	# đầu bảng
	r = ramp(hx("c83a2e"))
	s.rect(233, 49, 94, 9, r[2])
	s.hline(233, 49, 94, r[4])
	s.hline(233, 57, 94, r[0])
	text_c(s, 280, 51, "VE SO KIEN THIET", hx("fff0c0"), shadow=r[0])
	# vé: các đài khác màu, 4 hàng × 5
	cols = ["f08a7a", "8ab8e8", "f4d060", "9ad08a", "d8a0e0", "f0b070"]
	for row in range(4):
		for c in range(5):
			x = 236 + c * 18
			y = 60 + row * 18
			base = hx(cols[(row * 5 + c * 2) % len(cols)])
			for k in range(2):  # xấp vé xếp lệch
				s.rect(x + 1 - k, y + 2 - k, 15, 15, tone(base, -0.6 + k * 0.6))
			s.rect(x, y + 1, 15, 15, base)
			s.rect(x, y + 1, 15, 3, tone(base, -1.4))
			s.rect(x + 2, y + 6, 11, 4, hx("fffaf0"))
			for t in range(x + 3, x + 12, 2):
				s.set(t, y + 7, hx("a8302a"))
				s.set(t, y + 8, hx("a8302a"))
			s.hline(x + 2, y + 12, 7, tone(base, -1.6))
			# kẹp gỗ
			s.rect(x + 6, y - 1, 3, 4, hx("d8b880"))
			s.vline(x + 8, y - 1, 4, hx("a8844a"))
	# chân
	for lx in (240, 316):
		s.rect(lx, 136, 4, 34, wood[1])
		s.vline(lx, 136, 34, wood[3])
	s.rect(238, 150, 84, 2, wood[0])
	s.outline()
	cv.paste(s)
	contact_shadow(cv, 242, 170, 6, 1.5, 0.5)
	contact_shadow(cv, 318, 170, 6, 1.5, 0.5)


def bicycle(cv: L, x, y):
	"""Xe đạp cũ dựng (chân bánh tại y), giỏ trước, yên da."""
	fr = hx("2e6a9a")
	b2 = L()
	for cx in (x + 8, x + 38):
		for a in range(64):
			t = a / 64 * math.tau
			b2.set(cx + math.cos(t) * 7.5, y - 8 + math.sin(t) * 7.5, hx("2e2b33"))
			b2.set(cx + math.cos(t) * 6.5, y - 8 + math.sin(t) * 6.5, hx("8a8a92"))
		for a in range(8):
			t = a / 8 * math.tau
			b2.line(cx, y - 8, cx + math.cos(t) * 6, y - 8 + math.sin(t) * 6, hx("b8bcc4"))
		b2.set(cx, y - 8, hx("e8e8ea"))
	ft = [(x + 8, y - 8), (x + 22, y - 8), (x + 34, y - 22), (x + 18, y - 22)]
	for (a, bb) in [(0, 1), (1, 2), (2, 3), (3, 0), (1, 3)]:
		b2.line(ft[a][0], ft[a][1], ft[bb][0], ft[bb][1], fr)
		b2.line(ft[a][0], ft[a][1] - 1, ft[bb][0], ft[bb][1] - 1, tone(fr, 0.8))
	b2.line(x + 34, y - 22, x + 38, y - 8, fr)
	b2.line(x + 33, y - 26, x + 36, y - 22, hx("8a8a92"))
	b2.hline(x + 30, y - 27, 7, hx("3a3442"))
	b2.rect(x + 14, y - 26, 8, 2, hx("5a3428"))
	b2.vline(x + 18, y - 24, 2, hx("8a8a92"))
	# giỏ
	b2.rect(x + 36, y - 32, 10, 7, hx("c8a060"))
	for k in range(x + 37, x + 46, 2):
		b2.vline(k, y - 31, 5, hx("9a7444"))
	b2.hline(x + 36, y - 32, 10, hx("e8c890"))
	b2.rect(x + 38, y - 35, 6, 3, hx("f0a8a0"))  # túi vé
	b2.set(x + 22, y - 8, hx("4a4450"))
	b2.rect(x + 20, y - 7, 5, 2, hx("8a8a92"))
	b2.outline()
	cv.paste(b2)
	contact_shadow(cv, x + 23, y, 22, 2, 0.45)


def build_bg():
	cv = L()
	cv.rect(0, 0, W, H, WALL)
	upper_floor(cv)
	facade(cv)
	sidewalk(cv)
	tree(cv)
	bicycle(cv, 146, 128)
	stand(cv)
	# ghế nhựa + bàn cà phê vỉa hè (x 40–70, y 150–172)
	contact_shadow(cv, 55, 172, 18, 2.5, 0.45)
	t = L()
	tb = ramp(hx("3a6ad8"))
	t.rect(40, 150, 30, 4, tb[3])
	t.hline(40, 150, 30, tb[4])
	t.hline(40, 153, 30, tb[1])
	for lx in (42, 65):
		t.rect(lx, 154, 3, 18, tb[2])
		t.vline(lx + 2, 154, 18, tb[1])
	t.rect(45, 156, 20, 2, tb[1])
	# ly cà phê sữa đá + ly trà
	t.rect(46, 143, 5, 7, hx("c89a6a"))
	t.rect(46, 143, 5, 2, hx("f0e8d8"))
	t.vline(46, 144, 6, hx("e0c09a"))
	t.line(49, 140, 50, 143, hx("e84a3a"))
	t.rect(58, 144, 5, 6, hx("d8a04a"))
	t.hline(58, 144, 5, hx("f4e8c8"))
	t.outline()
	cv.paste(t)
	stool(cv, 14, 160, hx("d83a2e"), w=13, h=11)
	contact_shadow(cv, 20, 171, 8, 1.5, 0.45)
	# chậu kiểng + thùng rác
	potted(cv, 4, 112, hx("c86a3a"), hx("4f9a48"), 71, w=12, h=9, flowers=hx("f05a8a"))
	contact_shadow(cv, 10, 122, 8, 1.5, 0.45)
	potted(cv, 222, 110, hx("e8e0d0"), hx("3f8a5a"), 72, w=10, h=10)
	contact_shadow(cv, 227, 121, 7, 1.5, 0.45)
	opaque(cv)
	cv.save_to(PAGE, "bg")


# ============================================================================ vé, bảng kết quả, đồng xu

def build_ticket():
	t = L(66, 38)
	paper = hx("fdf6e2")
	# nền giấy + hoa văn chìm (guilloche nhạt)
	for y in range(38):
		for x in range(66):
			c = paper
			v = math.sin(x * 0.45 + math.sin(y * 0.5) * 1.6)
			if v > 0.93 and not (23 <= x <= 63 and 9 <= y <= 23):
				c = hx("f6e4c4")
			t.set(x, y, c)
	r = ramp(hx("d8402e"))
	t.rect(0, 0, 66, 8, r[2])
	t.hline(0, 0, 66, r[4])
	t.hline(0, 7, 66, r[0])
	text(t, 3, 2, "XSKT", hx("fff0c0"))
	text(t, 63 - text_w("MIEN NAM"), 2, "MIEN NAM", hx("ffe0a0"))
	# huy hiệu vàng bên trái (x 4–22, y 11–27)
	g = ramp(hx("f0c040"))
	t.ellipse(13, 19, 8.5, 8.5, g[0])
	t.ellipse(13, 19, 7.5, 7.5, g[2])
	t.ellipse(12.5, 18.5, 5.5, 5.5, g[3])
	# hoa sen cách điệu
	for (x, y) in [(13, 15), (12, 16), (14, 16), (11, 17), (15, 17), (13, 17), (13, 18), (12, 18), (14, 18),
			(10, 19), (16, 19), (11, 20), (12, 20), (13, 20), (14, 20), (15, 20)]:
		t.set(x, y, hx("d84a3a") if y < 19 else hx("b8302a"))
	t.hline(10, 22, 7, g[0])
	t.set(9, 15, g[4])
	t.set(10, 14, g[4])
	# khung số (để trống cho chữ game in)
	t.rect(23, 10, 41, 1, hx("e8d0a0"))
	t.rect(23, 23, 41, 1, hx("e8d0a0"))
	# dòng nhỏ: ngày xổ + giá
	text(t, 25, 25, "10.000", hx("8a3a2a"))
	t.hline(54, 27, 9, hx("c8a878"))
	# dải chân vàng + mã vạch + răng cưa
	b = ramp(hx("f2d6a0"))
	t.rect(0, 30, 66, 8, b[2])
	t.hline(0, 30, 66, b[0])
	for x in range(4, 30):
		if h2(x, 0, 7) > 0.4:
			t.vline(x, 32, 4, hx("3a2a2a"))
	text(t, 36, 32, "15-12", hx("8a5a3a"))
	for x in range(1, 66, 3):
		t.set(x, 37, b[0])
	for y in range(9, 30, 3):
		t.set(65, y, hx("e8d8b8"))
	t.outline()
	return t


def build_result_board():
	r = L(200, 70)
	frame = ramp(hx("2a4a7a"))
	r.rect(0, 0, 200, 70, frame[2])
	r.hline(0, 0, 200, frame[4])
	r.vline(0, 0, 70, frame[3])
	r.hline(0, 69, 200, frame[0])
	r.vline(199, 0, 70, frame[0])
	r.rect(1, 1, 198, 1, frame[3])
	for (x, y) in [(1, 1), (197, 1), (1, 67), (197, 67)]:  # đinh tán góc
		r.rect(x, y, 2, 2, hx("d8dce4"))
		r.set(x, y, hx("ffffff"))
	# giấy kem
	for y in range(3, 67):
		for x in range(3, 197):
			n = vnoise(x, y, 9, 4096, 61)
			c = hx("fdf6e2")
			if n > 0.72 and dith(x, y, (n - 0.72) * 3):
				c = hx("f8eed6")
			if h2(x, y, 62) < 0.015:
				c = hx("eee0c0")
			r.set(x, y, c)
	# dải tiêu đề đỏ (chữ do game in) + dải vàng
	red = ramp(hx("d8402e"))
	r.rect(3, 3, 194, 13, red[2])
	r.hline(3, 3, 194, red[3])
	r.hline(3, 15, 194, red[1])
	gd = ramp(hx("f0c040"))
	r.rect(3, 16, 194, 2, gd[2])
	r.hline(3, 17, 194, gd[0])
	# vạch kẻ trang trí quanh vùng ô (ô cào vẽ đè tại x 13..189, y 26..60)
	r.rect(9, 21, 182, 1, hx("e2c88a"))
	r.vline(9, 21, 41, hx("e2c88a"))
	r.vline(190, 21, 41, hx("e2c88a"))
	# chữ nhỏ dưới
	text(r, 12, 62, "DAI XO SO KIEN THIET", hx("b86a50"))
	text(r, 188 - text_w("GIAI 6 SO"), 62, "GIAI 6 SO", hx("b86a50"))
	for x in (5, 194):  # hoa văn bên
		for y in range(24, 62, 4):
			r.set(x, y, gd[1])
			r.set(x + 1, y + 1, red[2])
	r.outline()
	return r


def build_coin():
	c = L(12, 12)
	g = ramp(hx("e8b438"))
	c.ellipse(6, 6, 6, 6, g[0])
	c.ellipse(6, 6, 5.2, 5.2, g[1])
	c.ellipse(5.6, 5.6, 4.6, 4.6, g[3])
	c.ellipse(6, 6, 3.4, 3.4, g[2])
	c.ellipse(5.7, 5.7, 2.2, 2.2, g[3])
	c.set(6, 6, g[1])
	c.set(5, 5, g[4])
	c.set(3, 3, hx("fff6c8"))
	c.set(4, 2, hx("fff6c8"))
	c.set(8, 9, g[0])
	c.set(9, 8, g[0])
	# vành răng
	for a in range(16):
		t = a / 16 * math.tau
		if a % 2 == 0:
			c.set(6 + math.cos(t) * 5.4, 6 + math.sin(t) * 5.4, g[2])
	return c


if __name__ == "__main__":
	build_bg()
	build_ticket().save_to(PAGE, "ticket")
	build_result_board().save_to(PAGE, "result_board")
	build_coin().save_to(PAGE, "coin")
	print("built lottery")
