"""Trang mini-game CHÙA KHMER (thắp hương – xin xăm), bản vẽ lại chi tiết kiểu Stardew Valley.

Ghi đè game/art/minigames/khmer/: bg.png 384×216 + urn, candle, incense, cup, stick (cùng khổ với trang temple),
keeper 24×44 (sư cả), lantern 36×26 (2 khung 18×26, đèn ngôi sao giấy).
Toạ độ đặt sprite giống trang temple (TempleGame, page_name = "khmer").

Chạy:  python tools/art/minigame_hd/build_khmer.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_temple import (  # noqa: E402
	BRONZE, FC, FK, FLOOR_Y, GOLD, HZ, LEAF, OUT_GOLD, OUT_WOOD, RED, STONE, WOOD, W, H, Pic, R, blur, build_all_props,
	candle_dish, carve, cyl_t, drum, emboss, flower_vase, floor_shadow, frames, fruit, gold_band, gold_frame, grow,
	hx, light_pass, mix, noise, perspective_tiles, reflect_floor, save, scroll_mask, small_glyph, small_urn_altar,
	sphere_t, window_glow, OUT,
)

OCHRE = R("3a1a12", "5a2a14", "7a3c16", "9a5420", "b46c2a", "cc8a3a", "e0a84e", "f0c66a")
SAFFRON = R("5a1e0c", "8a3410", "b84e14", "e0701c", "f4922e", "fcb850", "ffd88a")
MAROON = R("1e0814", "30101c", "461626", "5e1c2c", "782632")
LOTUS = R("6a1a34", "a43656", "d0607e", "ec94a8", "fcc6d0", "fff0f2")
FLAG = [hx("2a62b4"), hx("f0c040"), hx("d02a2a"), hx("f0ece0"), hx("ec8028")]
SILVER = R("2a2a3a", "4a4a5e", "707488", "9aa0b0", "c6ccd6", "eef0f4")


def k_ceiling(p):
	m = p.m_rect(0, 0, W, 10)
	p.ramp(m, MAROON, 0.4 + noise(p.h, p.w, 6, 3, 3, 2) * 0.3, 0.6)
	for x in range(6, W, 16):
		for (dx, dy) in [(0, -2), (-2, 0), (2, 0), (0, 2)]:
			p.put(x + dx, 5 + dy, GOLD[3])
		p.put(x, 5, GOLD[5])
	# xà sơn đỏ viền vàng, hoạ tiết răng cưa (kbach)
	mb = p.m_rect(0, 10, W, 18)
	p.ramp(mb, RED, 0.55 - (p.Y - 10) / 8 * 0.3, 0.5)
	p.fill(p.m_rect(0, 10, W, 11), GOLD[5])
	p.fill(p.m_rect(0, 17, W, 18), GOLD[3])
	for x in range(0, W, 6):
		p.fill(p.m_poly([(x, 11), (x + 6, 11), (x + 3, 15)]), GOLD[4])
		p.put(x + 3, 13, RED[2])
	p.fill(p.m_rect(0, 18, W, 19), OUT_WOOD)


def k_wall(p):
	m = p.m_rect(0, 19, W, FLOOR_Y)
	nz = noise(p.h, p.w, 8, 8, 41, 3)
	t = 0.36 + (nz - 0.5) * 0.16 - (p.Y - 19) / (FLOOR_Y - 19) * 0.08
	p.ramp(m, OCHRE, t, 0.5)
	# hoa văn lá bồ đề vàng mờ trên vách
	for yy in range(30, FLOOR_Y - 6, 16):
		for xx in range(8 + (yy // 16 % 2) * 8, W, 16):
			pts = [(xx, yy - 4), (xx + 3, yy), (xx, yy + 4), (xx - 3, yy)]
			p.fill(p.m_poly(pts), OCHRE[5])
			p.put(xx, yy + 4, OCHRE[3])
			p.put(xx, yy - 1, OCHRE[6])
	# chân tường sơn đỏ + chỉ vàng
	dado = p.m_rect(0, 132, W, FLOOR_Y)
	p.ramp(dado, RED, 0.35 - (p.Y - 132) / 18 * 0.12, 0.5)
	p.fill(p.m_rect(0, 132, W, 134), GOLD[4])
	p.fill(p.m_rect(0, 132, W, 133), GOLD[6])
	for x in range(4, W, 10):
		lot = p.m_poly([(x, 146), (x + 3, 138), (x + 6, 146)])
		p.fill(lot, RED[5])
		p.put(x + 3, 140, GOLD[5])


def mural(p, x0, y0, x1, y1, seed):
	inner = gold_frame(p, x0, y0, x1, y1, 2, seed)
	t = (p.Y - y0) / (y1 - y0)
	SKY = R("3a6a9a", "5a8ab4", "86aac4", "b4c8c8")
	p.ramp(inner, SKY, 0.9 - t * 1.2, 0.8)
	hill = inner & (p.Y > y0 + (y1 - y0) * 0.55 + np.sin(p.X * 0.21 + seed) * 2.5)
	p.ramp(hill, LEAF, 0.55 + np.sin(p.X * 0.6 + seed) * 0.15 - (p.Y - y0) / (y1 - y0) * 0.3, 0.6)
	# cây thốt nốt + bảo tháp + người
	xs = [x0 + 6 + seed % 5, (x0 + x1) // 2 + 6, x1 - 8]
	for i, x in enumerate(xs):
		if i == 1:
			stp = p.m_poly([(x - 4, y1 - 4), (x + 4, y1 - 4), (x + 2, y1 - 9), (x, y1 - 15), (x - 2, y1 - 9)])
			p.ramp(stp & inner, GOLD, 0.65 - (p.X - x) / 8, 0.5)
			continue
		p.fill(p.m_rect(x, y1 - 12, x + 1, y1 - 3) & inner, WOOD[4])
		for a in range(0, 360, 45):
			ang = math.radians(a)
			p.fill(p.m_line([(x, y1 - 12), (x + math.cos(ang) * 3, y1 - 12 + math.sin(ang) * 2)], 1) & inner, LEAF[3])
	fx = x0 + (x1 - x0) // 3
	p.fill(p.m_rect(fx, y1 - 8, fx + 2, y1 - 3) & inner, SAFFRON[3])
	p.put(fx, y1 - 9, hx("c08060"))
	p.put(fx + 1, y1 - 9, hx("c08060"))
	p.outline(p.m_rect(x0, y0, x1, y1), OUT_GOLD)


def k_window(p, x0, x1, top, bot, seed):
	cx = (x0 + x1) / 2
	hw = (x1 - x0) / 2
	spring = top + 14
	pts = [(x0, bot), (x0, spring)]
	for k in range(1, 12):
		s = k / 12
		pts.append((cx - hw * math.cos(s * math.pi / 2) ** 0.8, spring - (spring - top) * math.sin(s * math.pi / 2) ** 1.4))
	pts.append((cx, top))
	for k in range(11, 0, -1):
		s = k / 12
		pts.append((cx + hw * math.cos(s * math.pi / 2) ** 0.8, spring - (spring - top) * math.sin(s * math.pi / 2) ** 1.4))
	pts += [(x1, spring), (x1, bot)]
	op = p.m_poly(pts)
	t = np.clip((p.Y - top) / (bot - top), 0, 1)
	SKYW = [hx("fff6d8"), hx("f6ecc0"), hx("e4e2b0")]
	p.ramp(op, SKYW, t, 1.0)
	nz = noise(p.h, p.w, 5, 5, seed, 3)
	fol = op & (nz + t * 0.6 > 0.85)
	p.ramp(fol, [mix(SKYW[2], hx("6a8a3a"), 0.5), mix(SKYW[2], hx("8aa850"), 0.35)], nz, 1.0)
	# song sắt dọc sơn vàng
	bars = op & (((p.xx - int(x0)) % 5) == 2)
	p.fill(bars, OCHRE[3])
	p.fill(bars & (p.yy % 2 == 0), OCHRE[5])
	# khung vàng + chóp lửa (kbach) trên đỉnh
	fr = grow(grow(grow(op))) & ~op
	p.ramp(fr, GOLD, 0.55 + ((p.xx + p.yy) % 3 == 0) * 0.2, 0.3)
	p.outline(fr | op, OUT_GOLD)
	fl = p.m_poly([(cx - 4, top - 2), (cx, top - 12), (cx + 4, top - 2)])
	p.ramp(fl, GOLD, 0.75 - (p.Y - top + 12) / 12 * 0.4, 0.5)
	p.outline(fl, OUT_GOLD)
	# cánh cửa mở (đỏ, ô vàng)
	for sgn, xe in [(-1, x0 - 3), (1, x1 + 3)]:
		a, b = (xe - 7, xe) if sgn < 0 else (xe, xe + 7)
		sh = p.m_rect(a, spring, b, bot + 2)
		p.ramp(sh, RED, 0.35 + cyl_t(p, a, b) * 0.25, 0.5)
		for y in range(int(spring) + 3, int(bot) - 2, 10):
			pan = p.m_rect(a + 1, y, b - 1, y + 7)
			p.fill(pan & ~grow(~pan), RED[2])
			p.put((a + b) // 2, y + 3, GOLD[5])
		p.outline(sh, RED[0])
	return op


def naga(p, cx, cy, sgn):
	"""Rắn thần Naga 5 đầu xoè (đuôi vòm), mặt hướng ra ngoài (sgn)."""
	allm = np.zeros((p.h, p.w), bool)
	body = p.m_line([(cx - sgn * 4, cy + 14), (cx, cy + 6), (cx + sgn * 2, cy)], 4)
	p.ramp(body, GOLD, cyl_t(p, cx - 4, cx + 4) * 0.6 + 0.25, 0.5)
	allm |= body
	for k in range(5):
		ang = math.radians(-150 + k * 30) if sgn > 0 else math.radians(-30 - k * 30)
		hx_ = cx + sgn * 2 + math.cos(ang) * 6
		hy_ = cy - 2 + math.sin(ang) * 6
		hm = p.m_ell(hx_, hy_, 2.2, 2.0)
		p.ramp(hm, GOLD, sphere_t(p, hx_, hy_, 2.2, 2.0), 0.5)
		allm |= hm
		p.put(hx_ + sgn * 1, hy_, hx("5a1010"))
	hood = p.m_ell(cx + sgn * 2, cy - 1, 5, 4)
	p.ramp(hood & ~allm, GOLD, 0.45, 0.5)
	allm |= hood
	for k in range(3):
		p.put(cx + sgn * 2 + (k - 1) * 2, cy, RED[4])
	p.outline(allm, OUT_GOLD)


def arch_niche(p):
	"""Vòm tháp (khung lửa vàng) sau tượng Phật, nền đỏ thẫm, hào quang nhiều sắc."""
	cx = 192
	def side(y, w0):
		s = np.clip((y - 14) / 50.0, 0, 1)
		return w0 * s ** 0.55
	outer = (p.Y >= 12) & (p.Y < 112) & (np.abs(p.X - cx) <= side(p.Y, 60))
	inner = (p.Y >= 20) & (p.Y < 112) & (np.abs(p.X - cx) <= side(p.Y - 6, 53))
	frame = outer & ~inner
	carve(p, frame, GOLD, 301, base=0.62, k=0.8, ground=GOLD, ground_t=0.3, cell=7, rowh=6)
	# răng lửa dọc mép ngoài
	for k in range(0, 28):
		s = k / 27
		y = 14 + s * 80
		w = 60 * np.clip((y - 14) / 50.0, 0, 1) ** 0.55
		for sgn in (-1, 1):
			x = cx + sgn * w
			fl = p.m_poly([(x, y - 2), (x + sgn * 4, y - 4), (x, y + 2)])
			p.ramp(fl, GOLD, 0.7, 0.4)
	p.outline(outer | grow(outer), OUT_GOLD)
	# lòng vòm
	t = 0.15 + (p.Y - 20) / 92 * 0.25
	p.ramp(inner, MAROON + [RED[3]], t, 0.35)
	p.outline(inner & ~grow(~inner), GOLD[2])
	# hào quang thân (mandorla) – vành lửa vàng
	man = p.m_ell(cx, 70, 34, 42) & inner
	mi = p.m_ell(cx, 70, 31, 39)
	p.ramp(man & ~mi, GOLD, 0.6 + np.sin(np.arctan2(p.Y - 70, p.X - cx) * 24) * 0.25, 0.4)
	p.ramp(mi & inner, [MAROON[2], MAROON[3], MAROON[4], RED[2]], 0.1 + (1 - np.sqrt(((p.X - cx) / 31) ** 2 + ((p.Y - 70) / 39) ** 2)) * 0.7, 0.4)
	# hào quang đầu: tia nhiều màu
	hcx, hcy = cx, 42
	r = np.sqrt((p.X - hcx) ** 2 + (p.Y - hcy) ** 2)
	ang = np.arctan2(p.Y - hcy, p.X - hcx)
	disc = r < 12
	ray = (r >= 13.5) & (r < 23)
	seg = np.floor((ang + math.pi) / (2 * math.pi) * 36).astype(int)
	cols = np.array([GOLD[6], SAFFRON[4], GOLD[5], hx("5a8ae0"), GOLD[6], RED[5]], np.uint8)
	rr = ray & ((seg % 2) == 0)
	p.a[rr] = cols[(seg[rr] // 2) % len(cols)]
	p.a[ray & ((seg % 2) == 1)] = MAROON[3]
	ring = (r >= 12) & (r < 13.5)
	p.ramp(ring, GOLD, 0.5 + np.cos(ang + 2.3) * 0.3, 0.4)
	p.ramp(disc, [MAROON[2], MAROON[3], MAROON[4], RED[3], RED[4]], np.clip(r / 12, 0, 1) ** 1.5, 0.6)
	for k in range(18):
		a = k / 18 * 2 * math.pi
		p.put(hcx + math.cos(a) * 24.5, hcy + math.sin(a) * 24.5, [hx("ff5a5a"), hx("ffe070"), hx("6ad0ff")][k % 3])
	naga(p, cx - 58, 62, -1)
	naga(p, cx + 58, 62, 1)
	return outer


def buddha(p):
	cx = 192
	GB = R("3a2010", "5e3414", "8a5418", "b07824", "d09a30", "e8bc48", "f6d870", "fff0b0")
	allm = np.zeros((p.h, p.w), bool)

	def part(m, t, sep=True):
		nonlocal allm
		p.ramp(m, GB, t, 0.22)
		if sep:
			ed = grow(m) & ~m & allm
			p.fill(ed, GB[2])
		allm = allm | m

	# tai dài (vẽ trước, đầu đè lên)
	for sgn in (-1, 1):
		e = p.m_ell(cx + sgn * 8.5, 45, 2.2, 7)
		part(e, sphere_t(p, cx + sgn * 8.5 - 1, 43, 2.5, 7) * 0.6 + 0.25, sep=False)
	# chân xếp bằng
	lap = p.m_ell(cx, 92, 31, 8.5)
	part(lap, sphere_t(p, cx - 6, 86, 34, 13, amb=0.12) * 0.95)
	for k in range(-3, 4):
		p.fill(p.m_line([(cx + k * 8 - 1, 86), (cx + k * 8 + 3, 99)], 1) & lap, GB[3])
	# bàn chân ngửa trên đùi
	sole = p.m_ell(cx + 9, 89, 6, 2.2)
	part(sole, sphere_t(p, cx + 8, 88, 6, 2.5) * 0.8 + 0.15)
	# thân + vai
	torso = p.m_poly([(cx - 15, 57), (cx + 15, 57), (cx + 13, 70), (cx + 11, 85), (cx - 11, 85), (cx - 13, 70)])
	torso |= p.m_ell(cx - 14, 61, 5, 5) | p.m_ell(cx + 14, 61, 5, 5)
	part(torso, sphere_t(p, cx - 4, 64, 22, 26, amb=0.12) * 0.95)
	# mép y chéo ngực + vạt sanghati vai trái (phải người xem)
	p.fill(p.m_line([(cx - 12, 72), (cx + 1, 64), (cx + 14, 57)], 1) & torso, GB[3])
	flap = p.m_rect(cx + 6, 58, cx + 12, 84) & torso
	p.ramp(flap, GB, 0.45 + cyl_t(p, cx + 6, cx + 12) * 0.25, 0.4)
	p.fill(p.m_rect(cx + 6, 58, cx + 7, 84) & torso, GB[2])
	for y in range(61, 84, 4):
		p.put(cx + 9, y, GB[3])
		p.put(cx + 10, y + 1, GB[5])
	# núm vú / cơ ngực trần (bên trái người xem)
	p.put(cx - 7, 67, GB[3])
	p.fill(p.m_line([(cx - 11, 69), (cx - 4, 69)], 1) & torso, GB[4])
	# tay phải: xúc địa ấn
	ua = p.m_line([(cx - 16, 59), (cx - 21, 73)], 7)
	part(ua, cyl_t(p, cx - 25, cx - 13, 0.3) * 0.85 + 0.05)
	fa = p.m_line([(cx - 21, 73), (cx - 18, 89)], 5)
	part(fa, cyl_t(p, cx - 24, cx - 15, 0.3) * 0.85 + 0.08)
	hd = p.m_line([(cx - 19, 89), (cx - 20, 98)], 4)
	part(hd, cyl_t(p, cx - 22, cx - 17, 0.3) * 0.8 + 0.15)
	for x in (cx - 21, cx - 19):
		p.put(x, 97, GB[3])
	# tay trái: ngửa trong lòng
	ua2 = p.m_line([(cx + 16, 59), (cx + 21, 73)], 7)
	part(ua2, cyl_t(p, cx + 13, cx + 25, 0.25) * 0.7 + 0.05)
	fa2 = p.m_line([(cx + 20, 74), (cx + 7, 86)], 5)
	part(fa2, sphere_t(p, cx + 12, 78, 10, 8) * 0.8 + 0.1)
	palm = p.m_ell(cx + 2, 87, 6, 2.2)
	part(palm, sphere_t(p, cx + 1, 86, 6, 2.5) * 0.8 + 0.15)
	# cổ
	neck = p.m_ell(cx, 54, 4.5, 4)
	part(neck, cyl_t(p, cx - 5, cx + 5) * 0.75 + 0.05)
	p.fill(p.m_rect(cx - 3, 55, cx + 3, 56), GB[3])
	# đầu
	head = p.m_ell(cx, 41.5, 8.5, 10)
	part(head, sphere_t(p, cx - 3, 39, 11, 13, amb=0.3) * 0.9 + 0.1)
	# tóc xoắn: mũ tóc tối hơn + chấm sáng
	ush = p.m_ell(cx, 30.5, 5, 3.6)
	hair = (head & (p.Y < 37 + np.abs(p.X - cx) * 0.15)) | ush
	p.ramp(hair, GB[1:6], sphere_t(p, cx - 2, 31, 9, 8) * 0.8, 0.5)
	dots = hair & ((p.xx + p.yy) % 2 == 0) & (p.yy % 2 == 1)
	p.fill(dots & (sphere_t(p, cx - 2, 31, 9, 8) > 0.45), GB[6])
	p.fill(head & (np.abs(p.Y - 37.5 - np.abs(p.X - cx) * 0.15) < 0.6), GB[2])
	allm |= ush
	# ngọn lửa (rasmi)
	flame = p.m_poly([(cx - 2.5, 28), (cx - 1, 22), (cx, 15), (cx + 1, 22), (cx + 2.5, 28)])
	p.ramp(flame, GB, 0.95 - (p.Y - 15) / 13 * 0.45 - (p.X > cx) * 0.15, 0.4)
	allm |= flame
	# nét mặt: mày cong, mắt nhắm xuống, mũi, môi
	for sgn in (-1, 1):
		p.fill(p.m_line([(cx + sgn * 1.5, 40), (cx + sgn * 3.5, 39), (cx + sgn * 6, 40)], 1), GB[3])
		p.fill(p.m_line([(cx + sgn * 2, 43), (cx + sgn * 5, 43)], 1), GB[1])
		p.put(cx + sgn * 5, 44, GB[2])
	p.fill(p.m_rect(cx, 42, cx + 1, 47), GB[4])
	p.put(cx - 1, 46, GB[3])
	p.put(cx + 1, 47, GB[3])
	p.fill(p.m_rect(cx - 2, 49, cx + 2, 50), GB[2])
	p.put(cx, 50, GB[4])
	p.put(cx - 4, 41, GB[7])
	p.put(cx - 5, 46, GB[6])
	p.outline(allm, hx("2e140c"))
	return allm


def lotus_throne(p, cx, top, w):
	allm = np.zeros((p.h, p.w), bool)
	n = 9
	for row, (y, h_, rr) in enumerate([(top + 5, 6, 1.0), (top + 1, 6, 0.86)]):
		for k in range(n - row):
			x = cx - w * rr + (k + 0.5 + row * 0.5) * (2 * w * rr) / (n)
			pet = p.m_poly([(x - 4.5, y + h_), (x - 4, y + 2), (x, y - 3), (x + 4, y + 2), (x + 4.5, y + h_)])
			pet &= ~allm
			p.ramp(pet, LOTUS, 0.75 - (p.Y - y + 3) / (h_ + 3) * 0.5 + (x < cx) * 0.08, 0.5)
			p.fill(p.m_line([(x, y - 1), (x, y + h_ - 1)], 1) & pet, LOTUS[2])
			p.put(x, y - 2, LOTUS[5])
			allm |= pet
	base = p.m_rect(cx - w - 4, top + 11, cx + w + 4, top + 16)
	p.ramp(base, GOLD, 0.6 - (p.Y - top - 11) / 5 * 0.3, 0.4)
	p.fill(p.m_rect(cx - w - 4, top + 11, cx + w + 4, top + 12), GOLD[6])
	for x in range(int(cx - w - 2), int(cx + w + 3), 4):
		p.put(x, top + 13, RED[4])
	allm |= base
	p.outline(allm, hx("3a1020"))


def parasol(p, cx, top, bot):
	p.fill(p.m_rect(cx, top, cx + 1, bot), GOLD[4])
	p.fill(p.m_rect(cx + 1, top, cx + 2, bot), GOLD[2])
	tiers = 5
	for k in range(tiers):
		y = top + 4 + k * 8
		w = 4 + k * 2.2
		m = p.m_poly([(cx - w, y + 4), (cx + 1, y), (cx + w + 1, y + 4), (cx + w + 1, y + 6), (cx - w, y + 6)])
		p.ramp(m, [hx("8a7a72"), hx("c8bcb0"), hx("ece4d8"), hx("fffaf0")], 0.75 - (p.X - cx + w) / (2 * w + 1) * 0.6, 0.5)
		fr = p.m_rect(cx - w, y + 5, cx + w + 1, y + 7)
		p.ramp(fr, GOLD, 0.65, 0.4)
		for x in range(int(cx - w), int(cx + w + 1), 2):
			p.put(x, y + 7, GOLD[3])
		p.outline(m | fr, OUT_GOLD)
	p.fill(p.m_poly([(cx - 1, top + 4), (cx + 1, top - 3), (cx + 2, top + 4)]), GOLD[6])


def silver_bowl_offering(p, cx, base, kind="banana"):
	bowl = p.m_ell(cx, base - 4, 7, 4) & p.m_rect(0, base - 6, W, base)
	foot = p.m_rect(cx - 3, base - 2, cx + 3, base)
	p.ramp(bowl | foot, SILVER, sphere_t(p, cx - 1, base - 6, 8, 5), 0.5)
	for x in range(cx - 5, cx + 6, 2):
		p.put(x, base - 4, SILVER[1])
	m = bowl | foot
	BAN = R("5a4a14", "8a7a1c", "c4b22a", "e8d84a", "f8f08a")
	if kind == "banana":
		for k in range(5):
			bx = cx - 5 + k * 2.5
			bm = p.m_ell(bx, base - 10 - abs(k - 2), 1.8, 4.5)
			p.ramp(bm, BAN, sphere_t(p, bx, base - 11, 1.8, 4.5), 0.5)
			m |= bm
	else:
		COCO = R("2a3a14", "3e5a1c", "5a7a26", "7e9a34", "a8bc52")
		cm = fruit(p, cx, base - 11, 6, COCO, ry=5.5)
		m |= cm
		p.put(cx - 1, base - 16, hx("e8e0c0"))
		p.put(cx, base - 17, hx("e8e0c0"))
	p.outline(m, OUT_WOOD)


def k_table(p, x0=104, x1=280, top=106):
	slab = p.m_rect(x0 - 3, top, x1 + 3, top + 7)
	p.ramp(slab, RED, 0.5 - (p.Y - top) / 7 * 0.2, 0.5)
	p.fill(p.m_rect(x0 - 3, top, x1 + 3, top + 1), RED[6])
	p.fill(p.m_rect(x0 - 3, top + 5, x1 + 3, top + 7), GOLD[4])
	p.outline(slab, RED[0])
	# khăn vàng nghệ phủ bàn, mép rủ sóng
	cl = p.m_poly([(x0 - 2, top + 6), (x1 + 2, top + 6), (x1 + 3, top + 40), (x0 - 3, top + 40)])
	folds = np.sin((p.X - x0) * 0.55) * 0.18 + np.sin((p.X - x0) * 0.17 + 1) * 0.1
	p.ramp(cl, SAFFRON, 0.55 + folds - (p.Y - top) / 40 * 0.15, 0.6)
	# viền thêu vàng + tua
	bd = cl & (p.Y >= top + 34)
	p.ramp(bd, GOLD, 0.55 + ((p.xx % 4) == 0) * 0.25, 0.4)
	for x in range(x0 - 2, x1 + 3, 2):
		p.put(x, top + 40, GOLD[4] if x % 4 else GOLD[2])
		p.put(x, top + 41, GOLD[3] if x % 4 == 0 else GOLD[2])
	# tấm nhung đỏ giữa có bánh xe Pháp
	vel = p.m_rect(166, top + 10, 218, top + 33)
	p.ramp(vel, RED, 0.35 + (1 - (p.Y - top - 10) / 23) * 0.15, 0.6)
	gold_frame(p, 166, top + 10, 218, top + 33, 1, 7)
	wcx, wcy = 192, top + 21
	wh = p.m_ell(wcx, wcy, 9, 9) & ~p.m_ell(wcx, wcy, 7, 7)
	p.ramp(wh, GOLD, sphere_t(p, wcx, wcy, 9, 9) * 0.7 + 0.25, 0.4)
	for k in range(8):
		a = k * math.pi / 4
		p.fill(p.m_line([(wcx, wcy), (wcx + math.cos(a) * 7, wcy + math.sin(a) * 7)], 1), GOLD[5])
	p.fill(p.m_ell(wcx, wcy, 2, 2), GOLD[6])
	p.outline(p.m_ell(wcx, wcy, 9, 9), OUT_GOLD)
	# hoa văn thêu hai bên
	for (a, b) in [(x0 + 6, 160), (224, x1 - 6)]:
		m = p.m_rect(a, top + 14, b, top + 30)
		dia = m & ((np.abs(((p.xx - a) % 8) - 4) + np.abs(((p.yy - top) % 8) - 4)) == 4)
		p.fill(dia, GOLD[4])
		for yy in range(top + 18, top + 30, 8):
			for xx in range(a + 4, b - 2, 8):
				p.fill(p.m_poly([(xx - 2, yy + 2), (xx, yy - 2), (xx + 2, yy + 2)]), LOTUS[3])
				p.put(xx, yy, LOTUS[4])
				p.put(xx, yy + 2, GOLD[5])
	# chân bàn
	for a in (x0, x1 - 6):
		leg = p.m_rect(a, top + 41, a + 6, top + 48)
		p.ramp(leg, RED, cyl_t(p, a, a + 6) * 0.5 + 0.1, 0.5)
		p.outline(leg, RED[0])
	p.outline(cl, hx("4a1808"))


def low_platform(p, x0, x1, top, base):
	"""Sập gỗ thấp của sư: nệm, quạt lá buông (talapat), chồng kinh lá buông."""
	sl = p.m_rect(x0, top, x1, top + 6)
	p.ramp(sl, WOOD, 0.6 - (p.Y - top) / 6 * 0.3, 0.5)
	p.fill(p.m_rect(x0, top, x1, top + 1), WOOD[7])
	fr = p.m_rect(x0 + 2, top + 6, x1 - 2, base - 2)
	p.ramp(fr, RED, 0.3, 0.5)
	for x in range(x0 + 6, x1 - 4, 10):
		pan = p.m_rect(x, top + 9, x + 6, base - 5)
		p.ramp(pan, GOLD, 0.45 + emboss(blur(pan.astype(np.float32))) * 0.6, 0.4)
	legs = p.m_rect(x0, top + 6, x0 + 3, base) | p.m_rect(x1 - 3, top + 6, x1, base)
	p.ramp(legs, WOOD, 0.5, 0.5)
	p.outline(sl | fr | legs, OUT_WOOD)
	# nệm
	cu = p.m_rect(x0 + 4, top - 4, x0 + 22, top)
	p.ramp(cu, SAFFRON, 0.6 - (p.Y - top + 4) / 4 * 0.3, 0.5)
	p.outline(cu, hx("4a1808"))
	# kinh lá buông
	for k in range(3):
		y = top - 2 - k * 2
		bk = p.m_rect(x1 - 20, y, x1 - 6, y + 2)
		p.fill(bk, [hx("d8c08a"), hx("c4a870"), hx("e8d4a0")][k])
		p.put(x1 - 21, y, RED[4])
		p.put(x1 - 21, y + 1, RED[3])
		p.outline(bk, OUT_WOOD)
	# quạt talapat
	fan = p.m_ell(x0 + 30, top - 22, 7, 9)
	p.ramp(fan, [hx("8a6a3a"), hx("b8925a"), hx("dcc08a"), hx("f0dcae")], sphere_t(p, x0 + 30, top - 22, 7, 9) * 0.8 + 0.1, 0.5)
	for a in range(-60, 61, 30):
		ang = math.radians(a - 90)
		p.fill(p.m_line([(x0 + 30, top - 16), (x0 + 30 + math.cos(ang) * 7, top - 16 + math.sin(ang) * 9)], 1) & fan, hx("a07a48"))
	stick = p.m_line([(x0 + 30, top - 14), (x0 + 30, top)], 1)
	p.fill(stick, WOOD[6])
	p.outline(fan | stick, OUT_WOOD)


def flags(p, x0, x1, y0, sag, seed=0):
	n = int((x1 - x0) / 7)
	pts = []
	for k in range(n + 1):
		s = k / n
		pts.append((x0 + (x1 - x0) * s, y0 + sag * 4 * s * (1 - s)))
	p.fill(p.m_line(pts, 1), hx("5a3a24"))
	for k in range(n):
		x, y = pts[k]
		x2, y2 = pts[k + 1]
		mx, my = (x + x2) / 2, (y + y2) / 2
		col = FLAG[(k + seed) % 5]
		tri = p.m_poly([(x + 1, y + 1), (x2 - 1, y2 + 1), (mx, my + 7)])
		p.fill(tri, col)
		p.edge_in(tri, mix(col, hx("1e1028"), 0.35), "right")
		p.put(x + 2, y + 2, mix(col, hx("ffffff"), 0.4))


def k_floor_pattern(p, mask):
	dy = np.maximum(p.Y - HZ, 1.0)
	v = FC / dy
	u = (p.X - 192) * FK / dy
	fu = u - np.floor(u)
	fv = v - np.floor(v)
	d = np.sqrt((fu - 0.5) ** 2 + (fv - 0.5) ** 2)
	ring = mask & (d > 0.2) & (d < 0.28)
	p.fill(ring, mix(hx("c88a52"), hx("8a3a2a"), 0.5))
	ctr = mask & (d < 0.1)
	p.fill(ctr, hx("6a8a8a"))
	corner = mask & (np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < 0.08) & ((np.abs(fu - 0.5) > 0.38) & (np.abs(fv - 0.5) > 0.38))
	p.fill(corner, hx("3a5a5e"))


def mat(p, pts, seed):
	m = p.m_poly(pts)
	dy = np.maximum(p.Y - HZ, 1.0)
	u = (p.X - 192) * FK / dy
	v = FC / dy
	STRAW = R("6a4a24", "8c6a34", "b08c4a", "ccaa62", "e0c47e")
	weave = ((np.floor(u * 6) + np.floor(v * 6)) % 2) * 0.12
	p.ramp(m, STRAW, 0.5 + weave + (noise(p.h, p.w, 3, 2, seed, 1) - 0.5) * 0.15, 0.6)
	fv = (v * 1.1) % 1.0
	for (lo, hi_, col) in [(0.08, 0.16, hx("b02a2a")), (0.2, 0.24, hx("2a6a4a")), (0.6, 0.66, hx("b02a2a")), (0.7, 0.74, hx("e0a030"))]:
		p.fill(m & (fv > lo) & (fv < hi_), col)
	inner = p.m_poly([(pts[0][0] + 3, pts[0][1]), (pts[1][0] - 3, pts[1][1]), (pts[2][0] - 5, pts[2][1]), (pts[3][0] + 5, pts[3][1])])
	p.fill(m & ~inner, hx("8a2a1c"))
	p.outline(m, hx("3a1a10"))


def k_column(p, x0, x1, top, base, seed):
	lac = p.m_rect(x0, top, x1, base - 12)
	p.ramp(lac, RED, cyl_t(p, x0, x1, 0.28) * 0.9, 0.6)
	p.fill(p.m_rect(x0 - 1, top, x0, base - 12) | p.m_rect(x1, top, x1 + 1, base - 12), RED[0])
	# dải vàng hình nụ sen dọc thân cột
	cx = (x0 + x1) / 2
	for y in range(top + 30, base - 22, 12):
		bud = p.m_poly([(cx - 4, y + 8), (cx - 3, y + 3), (cx, y), (cx + 3, y + 3), (cx + 4, y + 8)])
		p.ramp(bud, GOLD, cyl_t(p, cx - 4, cx + 4) * 0.7 + 0.2, 0.4)
		p.outline(bud, OUT_GOLD)
	# đầu cột hoa sen
	cap = p.m_poly([(x0 - 4, top + 26), (x1 + 4, top + 26), (x1 + 6, top + 18), (x1 + 3, top + 14), (x0 - 3, top + 14), (x0 - 6, top + 18)])
	p.ramp(cap, GOLD, cyl_t(p, x0 - 6, x1 + 6) * 0.75 + 0.15, 0.5)
	for x in range(x0 - 4, x1 + 5, 4):
		p.fill(p.m_line([(x, top + 25), (x + 1, top + 17)], 1) & cap, GOLD[3])
	p.outline(cap, OUT_GOLD)
	gold_band(p, x0 - 1, x1 + 1, top + 26, top + 30, seed)
	# chân cột: cánh sen úp + bệ đá
	ped = p.m_poly([(x0 - 2, base - 14), (x1 + 2, base - 14), (x1 + 6, base - 6), (x0 - 6, base - 6)])
	p.ramp(ped, GOLD, cyl_t(p, x0 - 6, x1 + 6) * 0.7 + 0.15, 0.5)
	for x in range(x0 - 3, x1 + 4, 5):
		p.fill(p.m_line([(x + 1, base - 13), (x, base - 7)], 1) & ped, GOLD[3])
	st = p.m_rect(x0 - 7, base - 6, x1 + 7, base)
	p.ramp(st, STONE, cyl_t(p, x0 - 7, x1 + 7) * 0.7 + 0.15, 0.6)
	p.outline(ped | st, OUT_GOLD)


def build_bg_khmer():
	p = Pic(W, H)
	k_ceiling(p)
	k_wall(p)
	for (a, b, sd) in [(40, 100, 3), (284, 344, 4)]:
		mural(p, a, 24, b, 44, sd)
		k_window(p, a + 14, b - 14, 54, 112, sd * 11)
		mural(p, a + 2, 116, b - 2, 130, sd + 7)
	window_glow(p, 50, 50, 92, 114, col=(255, 236, 180), k=0.28, r=12)
	window_glow(p, 294, 50, 336, 114, col=(255, 236, 180), k=0.28, r=12)
	arch_niche(p)
	parasol(p, 112, 24, 106)
	parasol(p, 272, 24, 106)
	buddha(p)
	lotus_throne(p, 192, 96, 34)
	k_table(p, 104, 280, 106)
	candle_dish(p, 118, 110)
	candle_dish(p, 266, 110)
	flower_vase(p, 140, 112, "sen", vase=GOLD[1:])
	flower_vase(p, 244, 112, "sen", vase=GOLD[1:])
	silver_bowl_offering(p, 158, 112, "banana")
	silver_bowl_offering(p, 226, 112, "coconut")
	small_urn_altar(p, 192, 113)
	drum(p, 64, 140, 14)
	low_platform(p, 292, 344, 136, 156)
	snap = p.a.copy()
	fm = (p.a[:, :, 3] == 0) & (p.yy >= FLOOR_Y)
	p.floor_mask = fm
	TILE = R("3a2018", "5a3424", "7e5236", "9e6e46", "b88a5a", "cca472", "dcbc8a")
	perspective_tiles(p, fm, TILE, hx("3a2018"), HZ, FC, FK, 17, tint=0.05)
	k_floor_pattern(p, fm)
	p.fill(p.m_rect(0, FLOOR_Y, W, FLOOR_Y + 1) & fm, hx("2a1410"))
	reflect_floor(p, snap, FLOOR_Y, FLOOR_Y, 0.36, 46)
	floor_shadow(p, 192, 156, 96, 6, 0.5)
	mat(p, [(166, 156), (218, 156), (248, 216), (136, 216)], 5)
	floor_shadow(p, 192, 168, 26, 4, 0.55)
	floor_shadow(p, 312, 185, 12, 3, 0.45)
	floor_shadow(p, 192, 213, 14, 3, 0.35)
	k_column(p, 14, 34, 0, 196, 1)
	k_column(p, 350, 370, 0, 196, 2)
	flags(p, 30, 128, 20, 10, 0)
	flags(p, 256, 354, 20, 10, 2)
	lights = [
		(118, 92, 46, (255, 180, 90), 0.42), (266, 92, 46, (255, 180, 90), 0.42),
		(192, 100, 90, (255, 190, 110), 0.14),
		(92, 15, 28, (255, 210, 110), 0.3), (292, 15, 28, (255, 210, 110), 0.3),
	]
	light_pass(p, lights, vign=(192, 100, 230, 150, 0.55), dark=(28, 14, 30))
	p.a[:, :, 3] = 255
	return p.image()


def build_star_lantern():
	imgs = []
	for f in range(2):
		p = Pic(18, 26)
		p.fill(p.m_line([(9, 0), (9 + f, 6)], 1), hx("2a1a12"))
		cx, cy = 9 + f, 14
		pts = []
		for i in range(10):
			ang = -math.pi / 2 + i * math.pi / 5
			r = 8 if i % 2 == 0 else 3.6
			pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
		star = p.m_poly(pts)
		d = np.sqrt((p.X - cx) ** 2 + (p.Y - cy) ** 2) / 8
		PAPER = R("b05a14", "e08a1c", "f4b230", "fcd860", "fff0a0", "fffce8")
		p.ramp(star, PAPER, np.clip(1 - d, 0, 1) ** 0.8 * 0.95 + 0.05, 0.6)
		for i in range(0, 10, 2):
			ang = -math.pi / 2 + i * math.pi / 5
			p.fill(p.m_line([(cx, cy), (cx + math.cos(ang) * 7, cy + math.sin(ang) * 7)], 1) & star, hx("f0a030"))
		p.put(cx, cy, hx("fffce8"))
		# tua giấy đỏ/xanh hai đuôi
		for k, (dx, col) in enumerate([(-3, hx("d8302a")), (3, hx("2a62b4"))]):
			tl = p.m_line([(cx + dx, cy + 5), (cx + dx + (1 - f) * (1 if dx > 0 else -1), 25)], 1)
			p.fill(tl, col)
		p.outline(star, hx("6a1a10"))
		imgs.append(p.image())
	return frames(imgs)


def main():
	page = "khmer"
	save(build_bg_khmer(), page, "bg")
	build_all_props(page, "khmer")
	save(build_star_lantern(), page, "lantern")
	print("khmer: xong ->", OUT / page)


if __name__ == "__main__":
	main()
