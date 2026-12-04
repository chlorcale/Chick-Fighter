"""Trang NẰM VÕNG (game/art/minigames/hammock/) vẽ lại kiểu Stardew Valley – hiên nhà nhìn ra ruộng lúa.

Chạy:  python tools/art/minigame_hd/build_hammock.py
Ghi đè: bg.png 384×216, hammock.png 336×48 (3 khung 112×48, gốc = giữa mép TRÊN: hai đầu dây ở (0,0) và (111,0)).

Toạ độ khớp hammock_game.gd: HAMMOCK_ANCHOR (192,98) = giữa mép trên khung võng → đầu dây trái (136,98),
phải (247,98); cột hiên x 128..136 và 252..260 có khoen móc ở y≈97. Bóng võng trên nền ~ (192,178).
Cảnh để trung tính ban ngày (code phủ CanvasModulate đổi màu theo giờ) – chỉ tô bóng cục bộ.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_skgh import (  # noqa: E402
	C, Cv, H, W, bamboo_v, banana, cloud, dirt, dith, foliage, grass_field, h2, hedge, mix, outline, palm,
	plank_wood, ramp, save, selfline, sh, shadow, sheet, sky, tree_line, tuft, vnoise, clay_tiles,
)

PAGE = "hammock"
ANCHOR = (192, 98)
POSTS = [(128, 136), (252, 260)]
EAVE = 28            # mép dưới diềm mái
EDGE = 150           # mép nền hiên
HORIZON = 106

SKY = [(28, "#5ea6da"), (40, "#6fb1de"), (52, "#83bde2"), (64, "#98c9e4"), (76, "#aed4e4"), (88, "#c4dfe0"),
	(98, "#d8e8d6")]
CLOUD = ("#fffdf6", "#f4f1ea", "#d9dde8", "#b9c2d9")
FAR = ["#4e7a66", "#5a886c", "#6a9872", "#7eaa7a", "#98bc86"]
NEAR_TREE = ["#244a30", "#2f6236", "#43803e", "#5e9c46", "#86bc56"]
PALM = dict(trunk="#8a6a48", trunk_d="#5e4632", trunk_l="#b08a5e", leaf_d="#2f6a36", leaf="#4a8e3c",
	leaf_l="#78b64c", nut="#6a6a2a")
PALM_FAR = dict(trunk="#7a8a7a", trunk_d="#687868", trunk_l="#8e9e8a", leaf_d="#4e7a62", leaf="#5e8c6a",
	leaf_l="#78a274", nut="#5a6a5a")
WOOD = ["#3e2228", "#62382c", "#8a5434", "#ae7444", "#cc9a5e"]
WOOD_SHADE = ["#2e1c26", "#46283028"[:7], "#5e3a32", "#7a5038", "#94683e"]
TERRA = ["#6a2c2a", "#8e3e2c", "#ae5434", "#c46a40", "#da8a56"]
ROOF_UNDER = ["#3a2026", "#56302c", "#74402e", "#8e5236", "#a86a40"]
RICE = ["#3e6e34", "#558a3a", "#6ea442", "#8cbc4c", "#b6d462"]
RICE_GOLD = ["#8a7a2a", "#a89234", "#c6ac40", "#dcc456", "#f0dc7a"]
HERO_SHIRT = ramp("#b8303a", 2, 2)
HERO_JEAN = ramp("#5a86c8", 2, 2)
SKIN = ["#9a5638", "#c98456", "#eaae80", "#f8cfa2"]


# ============================================================================ cảnh ngoài hiên

def outside(cv: Cv) -> None:
	sky(cv, 0, HORIZON + 4, [(0, "#5ea6da")] + SKY)
	for x, y, w, h, s in [(20, 34, 60, 16, 1), (262, 30, 80, 20, 2), (176, 52, 40, 11, 3), (346, 64, 30, 9, 4)]:
		cloud(cv, x, y, w, h, s, CLOUD)
	# diều xa
	kx, ky = 318, 56
	cv.poly([(kx, ky - 4), (kx + 3, ky), (kx, ky + 4), (kx - 3, ky)], "#e04a3a")
	cv.poly([(kx, ky - 4), (kx + 3, ky), (kx, ky)], "#f2c040")
	for i in range(14):
		cv.set(kx + i * 0.3, ky + 4 + i, C("#ffffff", 120))
	for i, (x, y) in enumerate([(220, 66), (228, 70), (236, 65)]):
		cv.set(x, y, "#4a4a5a")
		cv.set(x - 1, y - 1, "#4a4a5a")
		cv.set(x + 1, y - 1, "#4a4a5a")
	# rặng cây chân trời + dừa xa
	for x, h, ln, s in [(60, 20, 0.4, 11), (96, 16, -0.3, 12), (182, 19, 0.4, 13), (300, 17, -0.4, 14),
			(214, 13, 0.2, 15), (232, 18, -0.3, 16)]:
		palm(cv, x, HORIZON, h, ln, PALM_FAR, size=7, seed=s)
	tree_line(cv, -8, W + 8, HORIZON + 1, 4, 11, FAR, 5, rmin=4, rmax=7, leafy=0.25)
	# mái nhà xóm xa
	for x, w, col in [(150, 16, "#b0645a"), (238, 20, "#9a8a7a"), (274, 14, "#b0645a")]:
		cv.box(x, HORIZON - 4, x + w, HORIZON + 1, "#d8d0b8")
		cv.poly([(x - 2, HORIZON - 4), (x + w + 2, HORIZON - 4), (x + w - 2, HORIZON - 8), (x + 2, HORIZON - 8)], col)
	# ruộng: dải lúa xanh / lúa chín xen kẽ, bờ ruộng, phối cảnh dần to
	bands = [(HORIZON + 1, 110, RICE), (110, 114, RICE_GOLD), (114, 119, RICE), (119, 125, RICE_GOLD), (125, 133, RICE),
		(133, 142, RICE)]
	for (y0, y1, pal) in bands:
		for y in range(y0, y1):
			for x in range(W):
				n = vnoise(x * 0.7, y * 2.2, 3, 4096, y0)
				c = pal[2]
				if n > 0.62:
					c = pal[3]
				elif n < 0.3:
					c = pal[1]
				if y == y0:
					c = pal[4] if (x * 3 + y) % 5 else pal[3]
				cv.set(x, y, c)
		cv.hl(0, W, y0, "#8a7a4a")     # bờ ruộng
		for x in range(0, W, 2):
			cv.set(x, y0 - 1 if y0 > HORIZON + 1 else y0, "#6a9a44")
	# mương nước giữa ruộng phản chiếu trời
	for y in (127, 128):
		for x in range(W):
			c = "#a6cfe0" if (x // 7 + y) % 3 else "#d8ecf0"
			cv.set(x, y, c)
	cv.hl(0, W, 129, "#5a8a64")
	# cò, trâu, người làm ruộng, chòi
	for x, y in [(70, 117), (78, 118), (204, 123), (340, 121)]:
		cv.set(x, y - 2, "#ffffff")
		cv.set(x + 1, y - 2, "#e8eef0")
		cv.set(x, y - 1, "#d8e0e4")
		cv.set(x - 1, y - 3, "#ffffff")
		cv.set(x, y, "#6a6a5a")
	farmer(cv, 112, 122)
	farmer(cv, 286, 132)
	buffalo_far(cv, 330, 138)
	# sân trước hiên: cỏ + lối đất + bụi chuối/cây ăn trái hai bên
	grass_field(cv, 0, 140, W, EDGE, ["#2e6232", "#47883a", "#5c9e40", "#78b64a", "#a2d062"], 31, blades=0.08,
		flowers=0.01)
	dirt(cv, 150, 140, 236, EDGE, ["#7a5a3e", "#9a7650", "#b89062", "#d0aa78", "#e6c690"], 4, cell=4,
		mask=lambda x, y: abs(x - 192) < 14 + (y - 140) * 2.6 + 3 * vnoise(x, y, 3, 4096, 2))
	banana(cv, 18, 146, 40, dict(stem="#7fa24a", stem_l="#a0c060", stem_d="#56783a", leaf="#4f9a3e",
		leaf_l="#80c45a", leaf_d="#346e30", rib="#cfe490"), 7, leaves=6)
	palm(cv, 362, 146, 70, -0.5, PALM, size=16, seed=21)
	hedge(cv, 300, 384, 148, 10, NEAR_TREE, 4, r=5)
	hedge(cv, 40, 120, 148, 8, NEAR_TREE, 6, r=4)


def farmer(cv: Cv, x, foot) -> None:
	cv.poly([(x - 3, foot - 6), (x, foot - 9), (x + 3, foot - 6)], "#f0dca0")
	cv.box(x - 1, foot - 6, x + 2, foot - 2, "#5a6a9a")
	cv.vl(x - 1, foot - 2, foot, "#3e3e5a")
	cv.vl(x + 1, foot - 2, foot, "#3e3e5a")
	cv.line(x + 2, foot - 5, x + 4, foot - 1, "#7a5a3a")


def buffalo_far(cv: Cv, x, foot) -> None:
	cv.ell(x, foot - 4, 6, 3, "#5a5462")
	cv.ell(x - 1, foot - 5, 4, 1.6, "#6e6676")
	cv.box(x - 8, foot - 5, x - 4, foot - 2, "#5a5462")
	for lx in (-4, -2, 3, 5):
		cv.vl(x + lx, foot - 2, foot, "#4a4452")
	cv.set(x - 8, foot - 6, "#d8d0c0")
	cv.set(x - 5, foot - 6, "#d8d0c0")
	# thằng nhỏ ngồi lưng trâu thổi sáo
	cv.box(x - 1, foot - 10, x + 2, foot - 6, "#e8e0d0")
	cv.box(x - 1, foot - 12, x + 2, foot - 10, "#e2a477")
	cv.hl(x - 2, x + 3, foot - 12, "#3a2a2a")


# ============================================================================ hiên nhà

def roof(cv: Cv) -> None:
	"""Mặt dưới mái hiên: rui mè, ngói thấy mặt dưới, xà ngang, diềm ngói đỏ."""
	r = Cv(W, H)
	for y in range(0, 20):
		for x in range(W):
			gx = x % 7
			c = ROOF_UNDER[2] if (y // 4) % 2 == 0 else ROOF_UNDER[1]
			if gx == 0:
				c = ROOF_UNDER[0]
			elif gx == 1:
				c = mix(c, ROOF_UNDER[3], 0.4)
			r.set(x, y, c)
	for y in (4, 11):                  # mè
		r.hl(0, W, y, WOOD_SHADE[2])
		r.hl(0, W, y + 1, WOOD_SHADE[0])
	for x in range(10, W, 46):         # rui
		r.box(x, 0, x + 4, 20, WOOD_SHADE[3])
		r.vl(x, 0, 20, WOOD_SHADE[4])
		r.vl(x + 3, 0, 20, WOOD_SHADE[1])
	# xà ngang (đà) + diềm ngói
	plank_wood(r, 0, 18, W, 24, WOOD, 7, horizontal=True, plank=6, knots=True)
	r.hl(0, W, 18, WOOD[4])
	r.hl(0, W, 23, WOOD[0])
	for x in range(0, W):
		k = x % 8
		depth = 4 if 1 <= k <= 6 else 3
		for y in range(24, 24 + depth):
			c = TERRA[3] if y == 24 else (TERRA[2] if y < 24 + depth - 1 else TERRA[1])
			if k in (0, 7):
				c = TERRA[0]
			r.set(x, y, c)
	cv.paste(r, 0, 0)
	# lan bóng dưới diềm
	for x in range(W):
		cv.set(x, EAVE, C("#2a2040", 60))
	# chuông gió + giỏ lan treo
	for x0, (fc, fc2) in ((52, ("#d880c8", "#f0b0e0")), (330, ("#f2f2f2", "#f8d0e0"))):
		cv.vl(x0, 24, 36, "#4a4048")
		basket = Cv(W, H)
		basket.box(x0 - 6, 36, x0 + 7, 41, "#a8844a")
		for xx in range(x0 - 6, x0 + 7, 2):
			basket.vl(xx, 36, 41, "#7a5a30")
		foliage(basket, [(x0 - 4, 37, 3.5), (x0 + 4, 36, 3.5), (x0, 34, 3)], NEAR_TREE, x0)
		for i in range(7):
			basket.set(x0 - 7 - (i // 3), 41 + i, "#3e7a3a")
			basket.set(x0 + 8 + (i // 4), 41 + i, "#3e7a3a")
		for dx, dy in [(-2, 32), (1, 30), (4, 33), (-5, 34)]:
			basket.set(x0 + dx, dy, fc)
			basket.set(x0 + dx + 1, dy, fc2)
		cv.paste(outline(basket, (40, 30, 34, 255), 0.6), 0, 0)
	# chuông gió tre
	cx = 192
	cv.vl(cx, 24, 32, "#4a4048")
	cv.hl(cx - 5, cx + 6, 32, "#8a6a3a")
	for k, ln in enumerate([7, 10, 8, 11, 6]):
		x = cx - 4 + k * 2
		cv.vl(x, 33, 33 + ln, "#d8b86a" if k % 2 else "#c4a058")
		cv.set(x, 33 + ln, "#8a6a3a")


def posts(cv: Cv) -> None:
	for (x0, x1) in POSTS:
		p = Cv(W, H)
		plank_wood(p, x0, EAVE - 4, x1, EDGE + 22, WOOD, x0, horizontal=False, plank=x1 - x0, knots=True)
		p.vl(x0, EAVE - 4, EDGE + 22, WOOD[3])
		p.vl(x0 + 1, EAVE - 4, EDGE + 22, WOOD[4])
		p.box(x1 - 2, EAVE - 4, x1, EDGE + 22, WOOD[1])
		# chân tán đá
		p.box(x0 - 2, EDGE + 16, x1 + 2, EDGE + 24, "#a8a49c")
		p.hl(x0 - 2, x1 + 2, EDGE + 16, "#ccc8be")
		p.box(x1, EDGE + 17, x1 + 2, EDGE + 24, "#86828a")
		# khoen móc võng
		cy = ANCHOR[1] - 1
		hx_ = x1 - 1 if x0 < 192 else x0 - 3
		p.ell(hx_ + 2, cy, 2.6, 2.6, "#8a8e9a")
		p.ell(hx_ + 2, cy, 1.2, 1.2, (0, 0, 0, 0))
		cv.paste(outline(p, (40, 24, 32, 255), 0.6), 0, 0)
	# lỗ khoen (vẽ lại tâm) + đoạn dây nối tới đầu võng
	for (hx_, endx) in [(136, 136), (252, 247)]:
		cv.set(hx_, ANCHOR[1] - 1, "#4a4a56")
	for x in range(247, 253):
		cv.set(x, ANCHOR[1] - 1 + (1 if x < 249 else 0), "#e8e0c8")
		cv.set(x, ANCHOR[1] + (1 if x < 249 else 0), "#b8ae98")
	# nón lá treo cột phải, khăn rằn vắt cột trái
	hat = Cv(W, H)
	hx_, hy = 264, 58
	for j in range(9):
		w = j + 2
		for i in range(-w, w + 1):
			c = "#f6e4ae" if i < -w // 3 else ("#e4c886" if i < w // 2 else "#c4a466")
			if j == 8:
				c = "#a8844a"
			hat.set(hx_ + i, hy + j, c)
	for j in range(5):
		hat.set(hx_ - 6 + j, hy + 9 + j // 2, "#d8484a")
		hat.set(hx_ + 6 - j, hy + 9 + j // 2, "#d8484a")
	cv.paste(outline(hat, (60, 40, 30, 255), 0.6), 0, 0)
	for j in range(16):
		for i in range(4):
			c = "#3a3442" if (i + j) % 4 < 2 else "#e8e0d0"
			cv.set(123 + i, 70 + j, c)
	cv.hl(122, 128, 70, "#2a2432")


def railing(cv: Cv) -> None:
	"""Lan can gỗ thấp hai bên (giữa để trống làm lối xuống sân)."""
	r = Cv(W, H)
	for (x0, x1) in [(0, 128), (260, W)]:
		plank_wood(r, x0, 134, x1, 139, WOOD, x0 + 3, horizontal=True, plank=5, knots=False)
		r.hl(x0, x1, 134, WOOD[4])
		r.hl(x0, x1, 138, WOOD[0])
		for x in range(x0 + 4, x1 - 3, 10):
			r.box(x, 139, x + 4, EDGE, WOOD[2])
			r.vl(x, 139, EDGE, WOOD[3])
			r.vl(x + 3, 139, EDGE, WOOD[1])
			r.hl(x, x + 4, 144, WOOD[1])
		r.hl(x0, x1, EDGE - 1, WOOD[1])
	cv.paste(outline(r, (40, 24, 32, 255), 0.55), 0, 0)
	# chậu kiểng trên lan can
	for x, kind in [(30, "bonsai"), (88, "flower"), (296, "flower"), (346, "cactus")]:
		pot(cv, x, 134, kind)


def pot(cv: Cv, x, foot, kind) -> None:
	p = Cv(W, H)
	p.poly([(x - 5, foot - 6), (x + 6, foot - 6), (x + 4, foot), (x - 3, foot)], "#b4583a")
	p.hl(x - 6, x + 7, foot - 6, "#d4784a")
	p.vl(x + 3, foot - 5, foot, "#8a3e2a")
	if kind == "bonsai":
		p.line(x, foot - 6, x - 2, foot - 11, "#6a4a32")
		p.line(x - 2, foot - 11, x + 3, foot - 14, "#6a4a32")
		foliage(p, [(x - 4, foot - 13, 3.5), (x + 4, foot - 15, 3.5), (x, foot - 17, 3)], NEAR_TREE, x)
	elif kind == "cactus":
		p.box(x - 1, foot - 15, x + 3, foot - 6, "#5a9a4a")
		p.vl(x - 1, foot - 15, foot - 6, "#7abc5a")
		p.box(x - 4, foot - 12, x - 1, foot - 10, "#5a9a4a")
		p.vl(x - 4, foot - 14, foot - 10, "#5a9a4a")
		p.set(x + 1, foot - 16, "#f06a8a")
	else:
		foliage(p, [(x - 3, foot - 9, 3.5), (x + 3, foot - 9, 3.5), (x, foot - 11, 3)], NEAR_TREE, x)
		for dx, dy in [(-3, -12), (2, -13), (4, -9), (-1, -10)]:
			p.set(x + dx, foot + dy, "#f05a6a")
			p.set(x + dx + 1, foot + dy, "#f8a0a8")
	cv.paste(outline(p, (40, 30, 34, 255), 0.6), 0, 0)


def floor(cv: Cv) -> None:
	"""Nền gạch tàu phối cảnh: hàng gạch to dần về phía người xem; mép hiên sáng hắt nắng, sâu vào trong tối mát."""
	vp = (192, 38)
	rows = [EDGE, 155, 161, 168, 176, 185, 195, 206, 218]
	step = 15
	for y in range(EDGE, H):
		ri = max(i for i, yb in enumerate(rows) if yb <= y)
		r0, r1 = rows[ri], rows[ri + 1]
		gy = y - r0
		scale = (y - vp[1]) / (EDGE - vp[1])
		for x in range(W):
			u = (x - vp[0]) / scale / step
			k = math.floor(u)
			fu = u - k
			key = h2(k, ri, 8)
			base = TERRA[3] if key < 0.5 else (mix(TERRA[3], TERRA[2], 0.55) if key < 0.85 else mix(TERRA[3], TERRA[4], 0.3))
			# sâu vào trong (gần người xem) tối + lạnh hơn
			depth = (y - EDGE) / (H - EDGE)
			if depth > 0.45:
				base = mix(base, sh(base, -1), min(1.0, (depth - 0.45) * 1.6))
			c = base
			if gy == 0 or fu < 0.06 * (1.0 / scale) * 2.2:
				c = mix(TERRA[0], TERRA[1], 0.5)
			elif gy == 1:
				c = mix(base, TERRA[4], 0.35)
			n = vnoise(x, y, 4, 4096, 3)
			if c == base and n > 0.72:
				c = mix(base, TERRA[4], 0.2)
			if c == base and n < 0.18:
				c = mix(base, TERRA[1], 0.3)
			cv.set(x, y, c)
	# mép hiên (bậc) – gạch thẻ đứng, sáng
	cv.hl(0, W, EDGE, "#e6b48a")
	cv.hl(0, W, EDGE + 1, TERRA[4])


def floor_life(cv: Cv) -> None:
	# bóng võng
	shadow(cv, 192, 178, 44, 5, col="#3a1e2e", a=70)
	# dép dưới võng
	for x, y in ((176, 190), (183, 192)):
		cv.box(x, y, x + 5, y + 3, "#e8e4d4")
		cv.hl(x, x + 5, y, "#4a7ab8")
		cv.set(x + 2, y + 1, "#4a7ab8")
	# quạt nan
	f = Cv(W, H)
	cx, cy = 222, 196
	for a in range(-150, -30, 6):
		ar = math.radians(a)
		for s in range(3, 11):
			f.set(cx + math.cos(ar) * s, cy + math.sin(ar) * s * 0.55, "#e8cc88" if (a // 6) % 2 else "#d4b06a")
	f.line(cx, cy, cx + 6, cy + 4, "#8a5a34")
	cv.paste(outline(f, (60, 40, 30, 255), 0.5), 0, 0)
	# ghế đẩu + ấm trà + chén + bình thủy
	s = Cv(W, H)
	s.box(296, 168, 334, 172, "#a8703d")
	s.hl(296, 334, 168, "#cc9a5e")
	s.hl(296, 334, 171, "#6e4430")
	for x in (299, 329):
		s.box(x, 172, x + 3, 192, "#6e4430")
		s.vl(x, 172, 192, "#8a5a34")
	s.hl(300, 331, 184, "#6e4430")
	# ấm
	s.ell(308, 162, 6, 5, "#e8e2d4")
	s.ell(306, 160, 3, 2, "#ffffff")
	s.box(306, 155, 311, 157, "#e8e2d4")
	s.line(314, 161, 318, 158, "#d8d0c0")
	s.line(302, 160, 300, 164, "#d8d0c0")
	s.set(309, 162, "#3a6aa8")
	s.set(307, 163, "#3a6aa8")
	for x in (320, 326):
		s.box(x, 164, x + 4, 168, "#f0ecdf")
		s.hl(x, x + 4, 164, "#c49a5a")
	# bình thủy
	s.box(285, 160, 292, 186, "#d84a3a")
	s.box(285, 160, 287, 186, "#f07a5a")
	s.box(285, 157, 292, 160, "#e8e0cc")
	s.box(285, 182, 292, 186, "#a8362e")
	cv.paste(outline(s, (44, 24, 34, 255), 0.6), 0, 0)
	shadow(cv, 318, 193, 24, 3, a=70)
	shadow(cv, 290, 187, 6, 1.5, a=70)
	# lồng gà nòi + chó vàng nằm ngủ góc trái
	cage(cv, 56, 200)
	dog(cv, 98, 206)
	# chổi + ky bên cột phải
	for i in range(30):
		cv.set(268 + i * 0.15, 140 + i, "#b08a4a")
	cv.poly([(266, 168), (272, 168), (275, 178), (263, 178)], "#d8b060")
	cv.hl(264, 275, 177, "#a88040")


def cage(cv: Cv, x, foot) -> None:
	c = Cv(W, H)
	body = ramp("#9a3a2a", 2, 2)
	c.ell(x, foot - 9, 7, 5, body[2])
	c.ell(x - 1, foot - 10, 4.5, 2.8, "#c8642a")
	c.box(x + 4, foot - 19, x + 9, foot - 9, "#2a3a3a")
	c.set(x + 8, foot - 20, "#3a6a5a")
	c.ell(x - 6, foot - 15, 3, 3, "#d86a2a")
	c.box(x - 7, foot - 20, x - 4, foot - 17, "#e03030")
	c.set(x - 10, foot - 15, "#e8b040")
	c.set(x - 6, foot - 15, "#1e1420")
	c.vl(x - 1, foot - 5, foot, "#e8a040")
	c.vl(x + 2, foot - 5, foot, "#e8a040")
	rw, rh = 16, 26
	bam = dict(l="#e2c47a", m="#c7a65a", d="#94733c", node="#6e5130")
	for k in range(-7, 8):
		u = k / 7.0
		for y in range(foot - rh, foot + 1):
			t = (y - (foot - rh)) / rh
			r = rw * (0.35 + 0.65 * math.sin(min(1.0, t * 1.4) * math.pi / 2))
			c.set(x + u * r, y, bam["l"] if k < 0 else (bam["m"] if k < 4 else bam["d"]))
	for y in (foot - 1, foot - 10, foot - 19):
		t = (y - (foot - rh)) / rh
		r = rw * (0.35 + 0.65 * math.sin(min(1.0, t * 1.4) * math.pi / 2))
		c.hl(int(x - r), int(x + r) + 1, y, bam["node"])
	c.box(x - 2, foot - rh - 4, x + 3, foot - rh, bam["d"])
	shadow(cv, x + 4, foot + 1, 19, 3.5, col="#3a1e2e", a=80)
	cv.paste(outline(c, (50, 36, 30, 255), 0.6), 0, 0)


def dog(cv: Cv, x, foot) -> None:
	"""Chó vàng nằm cuộn ngủ."""
	d = Cv(W, H)
	fur = ramp("#d49a52", 2, 2)
	d.ell(x, foot - 5, 11, 5, fur[2])
	d.ell(x - 2, foot - 7, 8, 2.6, fur[3])
	d.ell(x - 9, foot - 4, 4.5, 3.6, fur[2])        # đầu gối lên chân
	d.ell(x - 10, foot - 5, 2.5, 1.6, fur[3])
	d.box(x - 14, foot - 4, x - 11, foot - 1, fur[3])
	d.set(x - 14, foot - 3, "#3a2a2a")
	d.hl(x - 10, x - 7, foot - 4, "#5a3a2a")         # mắt nhắm
	d.box(x - 8, foot - 9, x - 5, foot - 6, fur[1])  # tai
	d.line(x + 9, foot - 2, x + 4, foot, fur[1])      # đuôi
	d.hl(x - 6, x + 8, foot - 1, fur[1])
	shadow(cv, x, foot, 13, 2.2, col="#3a1e2e", a=80)
	cv.paste(outline(d, (60, 36, 30, 255), 0.6), 0, 0)
	cv.set(x - 16, foot - 9, "#e8eef8")      # zz nhỏ
	cv.set(x - 17, foot - 11, "#e8eef8")


def build_bg() -> Cv:
	cv = Cv(W, H, "#000000")
	outside(cv)
	railing(cv)
	floor(cv)
	posts(cv)
	roof(cv)
	floor_life(cv)
	return cv


# ============================================================================ võng + người nằm

def lying_hero(im: Cv, ox, oy) -> None:
	"""Người chơi nằm ngửa (nhìn ngang), đầu trái: nón đen úp mặt, áo caro đỏ, tay gối đầu, quần jean, chân gác."""
	s, j = HERO_SHIRT, HERO_JEAN
	# chân (bắt chéo) + bàn chân trần
	im.box(ox + 27, oy + 6, ox + 39, oy + 10, j[2])
	im.hl(ox + 27, ox + 39, oy + 6, j[3])
	im.hl(ox + 27, ox + 39, oy + 9, j[1])
	im.box(ox + 29, oy + 3, ox + 40, oy + 6, j[3])
	im.hl(ox + 29, ox + 40, oy + 3, j[4])
	im.vl(ox + 33, oy + 3, oy + 10, j[1])
	im.box(ox + 40, oy + 1, ox + 43, oy + 6, SKIN[2])
	im.vl(ox + 42, oy + 1, oy + 6, SKIN[1])
	im.box(ox + 39, oy + 7, ox + 42, oy + 10, SKIN[1])
	# thân áo caro
	im.box(ox + 11, oy + 4, ox + 28, oy + 11, s[2])
	for x in range(ox + 12, ox + 28, 3):
		im.vl(x, oy + 4, oy + 11, s[1])
	im.hl(ox + 11, ox + 28, oy + 7, s[1])
	im.hl(ox + 11, ox + 28, oy + 4, s[3])
	for x in range(ox + 13, ox + 28, 6):
		im.set(x, oy + 5, s[4])
	im.box(ox + 25, oy + 9, ox + 28, oy + 11, "#3a2a2a")   # thắt lưng
	# tay gác sau đầu
	im.box(ox + 7, oy + 1, ox + 15, oy + 4, s[2])
	im.hl(ox + 7, ox + 15, oy + 1, s[3])
	im.box(ox + 4, oy + 1, ox + 8, oy + 4, SKIN[2])
	# đầu + tóc + nón úp mặt
	im.ell(ox + 6, oy + 7, 5, 4.6, SKIN[2])
	im.box(ox + 1, oy + 4, ox + 6, oy + 11, "#3a2228")
	im.ell(ox + 8, oy + 3, 4.6, 3.2, "#2e2a38")
	im.hl(ox + 5, ox + 11, oy + 1, "#4a4656")
	im.set(ox + 8, oy + 2, "#e2584a")
	im.hl(ox + 11, ox + 14, oy + 5, "#2e2a38")         # lưỡi trai


def hammock_frame(f: int, tilt: int) -> Cv:
	im = Cv(112, 48)
	sag = 30 + (1 if f == 1 else 0)
	x0, x1 = 20, 92

	def curve(x):
		t = (x - x0) / (x1 - x0)
		return sag - 12 + math.sin(t * math.pi) * 12 + tilt * (1 - 2 * t)

	stripes = ["#2a6ab0", "#3e8ad0", "#f2c84a", "#3e8ad0", "#e8584a", "#3e8ad0"]
	inside = ["#1e4a80", "#2a5a96"]
	# lòng võng phía sau (mép xa, tối)
	for x in range(x0, x1 + 1):
		y = curve(x)
		for yy in range(int(y - 7), int(y + 1)):
			im.set(x, yy, inside[0] if yy < y - 5 else inside[1])
		im.set(x, int(y - 7), mix(stripes[(x // 3) % 6], "#ffffff", 0.2))
	# người nằm: vẽ riêng rồi uốn theo đường võng (từng cột dời theo độ cong)
	hero = Cv(112, 48)
	base_y = int(curve(56)) - 15 + (1 if f == 1 else 0)
	lying_hero(hero, 33, 20)
	for x in range(112):
		dy = int(round((curve(x) - curve(56)) * 0.85)) if x0 <= x <= x1 else 0
		for y in range(48):
			c = hero.p[x, y]
			if c[3]:
				im.set(x, y - 20 + base_y + dy, c)
	# mép võng phía trước: sọc màu, cong, viền đáy tối
	for x in range(x0, x1 + 1):
		y = curve(x)
		t = (x - x0) / (x1 - x0)
		top = y - 2 - 1.5 * math.sin(t * math.pi)
		for yy in range(int(top), int(y + 5)):
			c = C(stripes[(x // 3) % 6])
			if yy >= y + 3:
				c = sh(c, -1)
			elif yy <= top + 1:
				c = sh(c, 1)
			im.set(x, yy, c)
		if x % 4 == 0:      # tua rua
			im.set(x, int(y + 5), "#f2e2b0")
			im.set(x, int(y + 6), "#d8c490")
	# dây treo: chùm dây từ khoen toả xuống mép võng
	for (ex, side) in ((0, 1), (111, -1)):
		fx = x0 if side == 1 else x1
		fy = curve(fx)
		for k in range(4):
			tx = fx + side * k * 2
			ty = curve(tx) - 6 + k
			im.line(ex, 0, tx, ty, "#efe6cc" if k % 2 == 0 else "#cfc4a6")
		im.box(fx - 1 if side == 1 else fx - 2, int(fy) - 8, (fx + 3) if side == 1 else fx + 2, int(fy) + 2,
			"#6a4a2a")     # cán gỗ đầu võng
	im.set(0, 0, "#8a8e9a")
	im.set(111, 0, "#8a8e9a")
	return outline(im, (40, 26, 50, 255), 0.65)


def main() -> None:
	save(build_bg(), PAGE, "bg", (384, 216))
	save(sheet([hammock_frame(f, t) for f, t in enumerate([-2, 0, 2])], 112, 48), PAGE, "hammock", (336, 48))
	print("built hammock")


if __name__ == "__main__":
	main()
