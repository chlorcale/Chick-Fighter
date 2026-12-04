"""Trang PHỤ HỒ – TUNG GẠCH (game/art/minigames/site/) vẽ lại kiểu Stardew Valley.

Chạy:  python tools/art/minigame_hd/build_site.py
Ghi đè: bg.png 384×216, worker.png 48×44 (2 khung 24×44), mixer.png 92×40 (2 khung 46×40), pile.png 44×30,
        wheelbarrow.png 34×20, brick.png 12×7, broken.png 14×6  (cùng kích thước/khung/chân như bản cũ).

Toạ độ khớp brick_game.gd: PLANK_Y=96 (chân thợ trên ván giàn), BAYS x=95/195/295, các hàng gạch xây do code vẽ
từ y=78 trở lên trong ô x=bay−45..bay+45 (ô tầng lầu để trống thấy trời), HERO_Y=204, PILE (34,206),
máy trộn (350,196), xe rùa (270,200).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_skgh import (  # noqa: E402
	C, Cv, H, W, bamboo_h, bamboo_line, bamboo_v, banana, bricks, cloud, concrete, dirt, dith, foliage, hedge, grass_field,
	lash, mix, outline, palm, plank_wood, ramp, save, selfline, sh, shadow, sky, tree_line, tuft, vnoise, clay_tiles,
)

PAGE = "site"
PLANK = 96          # mặt ván giàn (chân thợ)
SLAB_TOP = 90       # mặt sàn lầu
BEAM = (40, 46)     # dầm mái (đổ dở)
GROUND = 186        # chân tường / mặt sân
COLS = [40, 140, 240, 340]   # cột bê tông rộng 10
POLES = [33, 70, 120, 170, 220, 270, 320, 352]

SKY = [(0, "#5a9fd8"), (12, "#6aabdc"), (26, "#7fb9e1"), (42, "#96c7e4"), (58, "#accfe2"), (74, "#c2dcdf"),
	(90, "#d6e6d8"), (106, "#e8edcf"), (120, "#f3eac4")]
CLOUD = ("#fffdf6", "#f4f1ea", "#d9dde8", "#b9c2d9")
FAR_TREE = ["#5e7c7e", "#6b8c86", "#7c9d8e", "#91b298", "#a8c4a2"]
MID_TREE = ["#2f5236", "#3d6a3a", "#4f8540", "#6aa24a", "#8cc05a"]
GRASS = ["#2e5a2c", "#3f7834", "#56933c", "#74b04a", "#9ccf62"]
CONC = ["#686274", "#8b8794", "#b2aea5", "#cbc6b6", "#e2dcc9"]
CONC_FRESH = ["#5f6070", "#7f8290", "#a3a6a4", "#bdbfb6", "#d6d6c8"]
WOOD = ["#4a2a30", "#74472f", "#a06a3c", "#c48e56", "#e0b77c"]
FORM = ["#4c3434", "#7a5136", "#a77a4a", "#c9a067", "#e4c58e"]
DIRT = ["#6a4636", "#8e6446", "#ad8256", "#c69e6a", "#dfbd88"]
SAND = ["#a2704a", "#c89858", "#deb470", "#efcd8e", "#fbe6b2"]
BAMBOO = dict(m="#c7a65a", l="#e2c47a", hi="#f3dea0", d="#94733c", node="#6e5130")
BAMBOO_OLD = dict(m="#b49a62", l="#cdb47a", hi="#e2cf9c", d="#86704a", node="#5f4b36")
ROPE = dict(rope="#7a4a2a", rope_l="#b77a44")
BRICK = ["#b65439", "#c2603f", "#a94a33", "#c86c4a", "#b85a44", "#bd5e3c"]
MORTAR = "#d3bf9e"
SKIN = ["#8a4c3a", "#c07a52", "#e2a477", "#f4c49a"]


# ============================================================================ nền

def far_scene(cv: Cv) -> None:
	sky(cv, 0, 160, SKY)
	for x, y, w, h, s in [(268, 6, 70, 18, 3), (12, 16, 46, 14, 5), (150, 2, 40, 12, 9), (205, 20, 30, 10, 11)]:
		cloud(cv, x, y, w, h, s, CLOUD)
	# dây điện + cột điện bê tông xa (thấy qua ô tầng lầu)
	for x in (6, 378):
		cv.box(x, 44, x + 2, 140, "#a9a8a6")
		cv.vl(x + 1, 44, 140, "#8c8a92")
		cv.box(x - 3, 47, x + 5, 48, "#8c8a92")
	for k, (y0, sag) in enumerate([(48, 10), (52, 12), (56, 9)]):
		for x in range(0, W):
			t = x / (W - 1)
			y = y0 + sag * 4 * t * (1 - t)
			cv.set(x, y, C("#4a4656", 220) if k != 1 else C("#5a5466", 200))
	# chim sẻ đậu dây
	for x in (178, 184, 262):
		t = x / (W - 1)
		y = int(48 + 10 * 4 * t * (1 - t))
		cv.set(x, y - 1, "#5a4a52")
		cv.set(x + 1, y - 1, "#5a4a52")
		cv.set(x, y - 2, "#6a5a5e")
	# dừa xa sau lưng nhà (ngọn nhô vào ô lầu)
	fpal = dict(trunk="#8d8a84", trunk_d="#76747a", trunk_l="#a4a196", leaf_d="#58776e", leaf="#6a8c7c",
		leaf_l="#85a68c", nut="#6c7464")
	for x, h, ln, s in [(20, 92, 0.4, 1), (118, 88, -0.4, 2), (226, 94, 0.3, 3), (318, 86, -0.5, 4), (372, 90, -0.3, 5)]:
		palm(cv, x, 140, h, ln, fpal, size=12, seed=s)
	tree_line(cv, -10, W + 10, 140, 56, 70, FAR_TREE, 41, rmin=7, rmax=12, leafy=0.25)
	# nhà phố xa hai bên
	house_far(cv, -6, 140, 44, 30, "#e6d3b0", "#b0563c", 1)
	house_far(cv, 350, 140, 40, 24, "#d7dccd", "#7d8f9c", 2, tin=True)


def house_far(cv: Cv, x, bot, w, h, wall, roof, seed, tin=False) -> None:
	wl = ramp(wall, 2, 1)
	rf = ramp(roof, 2, 2)
	top = bot - h
	cv.box(x, top, x + w, bot, wl[2])
	cv.box(x + w - 3, top, x + w, bot, wl[1])
	for wx in range(x + 5, x + w - 6, 11):
		cv.box(wx, top + 6, wx + 6, top + 13, "#55606e")
		cv.box(wx, top + 6, wx + 6, top + 7, "#3c4252")
		cv.hl(wx - 1, wx + 7, top + 13, wl[3])
	if tin:
		cv.poly([(x - 3, top + 1), (x + w + 3, top + 1), (x + w, top - 8), (x, top - 8)], rf[2])
		for xx in range(x - 2, x + w + 3, 3):
			cv.vl(xx, top - 7, top + 1, rf[1])
		cv.hl(x - 3, x + w + 3, top, rf[0])
	else:
		clay_tiles(cv, x - 3, top - 9, x + w + 4, top + 1, rf, seed, tw=5, th=3)
		cv.hl(x - 3, x + w + 4, top + 1, rf[0])


def building(cv: Cv) -> None:
	b = Cv(W, H)
	# --- tường gạch tầng trệt
	bricks(b, 44, PLANK + 6, 346, GROUND - 2, 3, pal=BRICK, mortar=MORTAR, row_off=1)
	# mảng tô vữa dở dang (bay trái, phía dưới) – vệt bay xoa vòng cung
	R = random.Random(7)
	for y in range(150, GROUND - 2):
		edge = 72 + int(10 * math.sin(y * 0.31)) + R.randint(-1, 1)
		for x in range(50, edge):
			n = vnoise(x, y, 3, 4096, 4)
			c = "#bdb6a8" if n > 0.45 else "#ada79c"
			if (x - 50 + (y % 7) * 3) % 17 == 0:
				c = "#d0c9b8"
			b.set(x, y, c)
		b.set(edge, y, "#8f8a86")
	# ô cửa sổ bay trái + bay phải, cửa đi bay giữa (tối, thấy bên trong)
	for (x0, y0, x1, y1) in [(84, 114, 112, 140), (278, 114, 306, 140)]:
		opening(b, x0, y0, x1, y1, window=True)
	opening(b, 179, 118, 211, GROUND - 2, window=False)
	# lanh tô bê tông trên ô cửa
	for (x0, x1, y) in [(80, 116, 110), (175, 215, 114), (274, 310, 110)]:
		concrete(b, x0, y, x1, y + 4, CONC, 21 + x0, stains=False)
		b.hl(x0, x1, y, CONC[3])
		b.hl(x0, x1, y + 4, CONC[1])
	# --- dầm mái đổ dở: cốp pha ván gỗ còn ốp
	plank_wood(b, 36, BEAM[0], 354, BEAM[1] + 1, FORM, 5, horizontal=True, plank=3, knots=False)
	for x in range(42, 352, 22):
		b.set(x, BEAM[0] + 1, "#5a5560")
		b.set(x, BEAM[0] + 4, "#5a5560")
	b.hl(36, 354, BEAM[1] + 1, FORM[0])
	# vữa bê tông tràn trên mép cốp pha
	for x in range(36, 354):
		if vnoise(x, 0, 5, 4096, 8) > 0.55:
			b.set(x, BEAM[0] - 1, CONC_FRESH[3])
			b.set(x, BEAM[0], CONC_FRESH[2])
	# --- cột
	for i, x in enumerate(COLS):
		concrete(b, x, BEAM[0] - 2, x + 10, GROUND, CONC, 30 + i)
		b.vl(x, BEAM[0] - 2, GROUND, CONC[3])
		b.vl(x + 1, BEAM[0] - 2, GROUND, CONC[4])
		b.box(x + 8, BEAM[0] - 2, x + 10, GROUND, CONC[1])
		# mạch cốp pha ngang trên cột
		for y in range(BEAM[1] + 6, GROUND, 18):
			b.hl(x + 1, x + 9, y, CONC[1])
			b.hl(x + 1, x + 9, y + 1, CONC[3])
		# sắt chờ trên đầu cột (rỉ, uốn cong)
		for k in range(3):
			sx = x + 2 + k * 3
			hgt = 7 + (k + i) % 3
			for j in range(hgt):
				bx = sx + (1 if j > hgt - 3 and k != 1 else 0)
				b.set(bx, BEAM[0] - 3 - j, "#8a5236" if j % 2 else "#a8693f")
			b.set(sx, BEAM[0] - 3 - hgt, "#c88654")
	# --- sàn lầu (mép sàn)
	concrete(b, 34, SLAB_TOP, 356, PLANK + 1, CONC, 51)
	b.hl(34, 356, SLAB_TOP, CONC[4])
	b.hl(34, 356, SLAB_TOP + 1, CONC[3])
	b.hl(34, 356, PLANK, CONC[1])
	for x in range(36, 356, 3):
		if vnoise(x, 2, 6, 4096, 3) > 0.6:
			b.vl(x, SLAB_TOP + 2, PLANK + 1 + (x % 4), CONC[1])   # vệt nước chảy
	# hàng gạch có sẵn trên lầu (nền cho các hàng code xây chồng lên từ y=78)
	for bay in range(3):
		bx = 50 + bay * 100
		bricks(b, bx - 1, SLAB_TOP - 6, bx + 91, SLAB_TOP, 60 + bay, pal=BRICK, mortar="#d9c29e")
	sb = outline(b, (52, 36, 50, 255), 0.65)
	cv.paste(sb, 0, 0)
	# bóng giàn ván đổ lên tường + bóng sàn lầu
	for x in range(44, 346):
		for y in (PLANK + 6, PLANK + 7):
			cv.set(x, y, C("#3a2440", 70 if y == PLANK + 6 else 40))
	for x in COLS:
		for y in range(PLANK + 6, GROUND):
			cv.set(x + 10, y, C("#3a2440", 60))
			if (y + x) % 2 == 0:
				cv.set(x + 11, y, C("#3a2440", 40))


def opening(b: Cv, x0, y0, x1, y1, window: bool) -> None:
	"""Ô cửa chưa lắp: trong tối có chiều sâu (mép vách dày, ánh sáng hắt từ sau)."""
	inside = ["#2c2032", "#3a2a3c", "#4a3644", "#5c4650"]
	b.box(x0, y0, x1, y1, inside[1])
	b.box(x0, y0, x1, y0 + 3, inside[0])
	b.box(x0, y0, x0 + 3, y1, inside[2])          # má cửa (sáng từ trái)
	b.vl(x0 + 3, y0 + 3, y1, inside[3])
	b.box(x1 - 2, y0, x1, y1, inside[0])
	if window:
		# ô cửa sổ thấy trời + cây phía sau nhà (xuyên qua)
		for y in range(y0 + 4, y1 - 2):
			for x in range(x0 + 6, x1 - 4):
				b.set(x, y, "#9fc6d2" if y < y0 + 12 else ("#6f9b80" if (x + y) % 3 else "#5c8a70"))
		b.box(x0 + 6, y0 + 4, x1 - 4, y0 + 5, "#7aa3b4")
		b.hl(x0, x1, y1 - 1, "#8a7466")
		b.hl(x0, x1, y1 - 2, "#6e5a52")
	else:
		# cửa đi: bên trong thấy thang tre dựng + bao xi măng
		b.box(x0 + 8, y0 + 10, x1 - 4, y1, inside[2])
		for y in range(y0 + 10, y1, 2):
			b.hl(x0 + 8, x1 - 4, y, inside[1])
		lx = x0 + 12
		for k in (0, 7):
			for y in range(y0 + 6, y1):
				b.set(lx + k + (y - y0) // 14, y, "#8a7448" if k == 0 else "#7a6640")
		for y in range(y0 + 12, y1, 7):
			b.hl(lx + (y - y0) // 14, lx + 8 + (y - y0) // 14, y, "#9a845a")
		b.box(x1 - 14, y1 - 8, x1 - 4, y1, "#8e8a86")
		b.box(x1 - 14, y1 - 8, x1 - 4, y1 - 7, "#a8a49e")
		b.box(x1 - 11, y1 - 5, x1 - 7, y1 - 3, "#4a6a9a")


def scaffold(cv: Cv) -> None:
	s = Cv(W, H)
	tops = [28, 31, 27, 30, 28, 32, 29, 30]
	for i, x in enumerate(POLES):
		pal = BAMBOO if i % 3 else BAMBOO_OLD
		bamboo_v(s, x, tops[i], GROUND + 2, pal, w=3, node=11, phase=i * 3)
		# đầu tre cắt: lỗ rỗng
		s.hl(x, x + 3, tops[i], "#5c4128")
		s.set(x + 1, tops[i], "#3c2a24")
	# thanh ngang trên cùng (trên mức gạch xây tối đa) + dưới ván + tầng giữa
	for y, x0, x1 in [(34, 30, 358), (PLANK + 6, 30, 358), (144, 30, 358)]:
		bamboo_h(s, x0, x1, y, BAMBOO, h=2, node=13, phase=y)
	# giằng chéo tầng trệt
	for i in range(0, len(POLES) - 1, 2):
		a, b = POLES[i], POLES[i + 1]
		bamboo_line(s, a + 3, GROUND - 2, b, 146, BAMBOO_OLD)
	for i in range(1, len(POLES) - 1, 2):
		a, b = POLES[i], POLES[i + 1]
		bamboo_line(s, a + 3, 142, b, PLANK + 9, BAMBOO_OLD)
	# ván đứng của thợ: 3 tấm ván chồng mí
	plank_y0 = PLANK
	for k, (x0, x1) in enumerate([(28, 152), (146, 262), (256, 362)]):
		plank_wood(s, x0, plank_y0 + (k % 2), x1, plank_y0 + 5 + (k % 2), WOOD, 11 + k, horizontal=True, plank=5)
		s.hl(x0, x1, plank_y0 + (k % 2), WOOD[4])
		s.box(x0, plank_y0 + (k % 2), x0 + 1, plank_y0 + 5 + (k % 2), WOOD[1])
		for nx in (x0 + 3, x1 - 4):
			s.set(nx, plank_y0 + 2 + (k % 2), "#5a5866")
	s.hl(28, 362, PLANK + 6, WOOD[0])
	# dây buộc ở mọi giao điểm
	for x in POLES:
		for y in (34, PLANK + 5, 144):
			lash(s, x, y - 1, 3, ROPE, h=3)
	# nón lá treo trên cột trái, khăn vắt thanh ngang
	so = outline(s, (56, 36, 34, 255), 0.6)
	cv.paste(so, 0, 0)
	hat(cv, 33 + 1, 50)
	towel(cv, 356, 36)


def hat(cv: Cv, x, y) -> None:
	"""Nón lá treo: chóp nón + quai."""
	pal = ["#8a6a3a", "#b89656", "#dcc07c", "#f0dca0"]
	for j in range(7):
		w = j + 1
		for i in range(-w, w + 1):
			c = pal[3] if i < -w // 2 else (pal[2] if i < w // 2 else pal[1])
			if j == 6:
				c = pal[0]
			cv.set(x + i + 1, y + j, c)
	for j in range(4):
		cv.set(x - 3 + j, y + 7 + j // 2, "#d8484a")
		cv.set(x + 5 - j, y + 7 + j // 2, "#d8484a")


def towel(cv: Cv, x, y) -> None:
	for j in range(9):
		for i in range(5):
			c = "#f2ece0" if i < 3 else "#cfc6c4"
			if j in (6, 7):
				c = "#4c7ab8"
			cv.set(x + i - 2, y + j, c)
	cv.hl(x - 3, x + 4, y + 9, "#b8b0b4")


def ground(cv: Cv) -> None:
	# chân móng
	concrete(cv, 34, GROUND - 3, 356, GROUND + 1, CONC, 77, stains=False)
	cv.hl(34, 356, GROUND - 3, CONC[3])
	# sân đất nện
	dirt(cv, 0, GROUND + 1, W, H, DIRT, 12, pebbles=0.012)
	cv.hl(0, W, GROUND + 1, DIRT[1])
	R = random.Random(5)
	# vệt bánh xe rùa + dấu dép
	for k in range(2):
		y0 = 200 + k * 5
		for x in range(140, 300):
			yy = y0 + int(2 * math.sin(x * 0.04 + k))
			if (x // 3) % 4:
				cv.set(x, yy, DIRT[1])
			cv.set(x, yy + 1, DIRT[3] if x % 5 == 0 else DIRT[2])
	for x, y in [(110, 208), (122, 210), (238, 212), (316, 207)]:
		for j in range(3):
			cv.set(x, y + j, DIRT[1])
			cv.set(x + 1, y + j, DIRT[1])
	# vữa rơi vãi + mảnh gạch vụn
	for _ in range(16):
		x, y = R.randrange(60, 330), R.randrange(GROUND + 4, H - 2)
		cv.set(x, y, "#c5c0b4")
		cv.set(x + 1, y, "#a9a49c")
	for _ in range(22):
		x, y = R.randrange(4, 380), R.randrange(GROUND + 3, H - 1)
		c = R.choice(BRICK)
		cv.set(x, y, sh(c, 1))
		cv.set(x + 1, y, c)
		cv.set(x, y + 1, sh(c, -1))
	# búi cỏ dọc chân móng + mép sân
	for i, x in enumerate(list(range(6, 30, 9)) + [37, 101, 166, 230, 333, 358, 368, 378]):
		tuft(cv, x, GROUND + 1 + (i % 2), GRASS, 90 + i, w=5, h=4)
	for i, x in enumerate([4, 70, 150, 236, 300, 380]):
		tuft(cv, x, H - 2, GRASS, 120 + i, w=6, h=5)


def side_yards(cv: Cv) -> None:
	# bụi chuối bên trái (nhà hàng xóm), hàng rào lưới B40 bên phải
	bpal = dict(stem="#7fa24a", stem_l="#9cbd5c", stem_d="#5a7a3a", leaf="#4f9a3e", leaf_l="#7cc25a",
		leaf_d="#356f30", rib="#c7de8a")
	# tường rào thấp tô vôi vàng hai bên + bụi cây sát chân
	for x0, x1 in [(0, 36), (354, W)]:
		cv.box(x0, 152, x1, GROUND + 1, "#a9c2a4")
		cv.hl(x0, x1, 152, "#cfe0c4")
		cv.hl(x0, x1, 153, "#86a08a")
		for x in range(x0, x1):
			if vnoise(x, 160, 4, 4096, 2) > 0.62:
				for y in range(156, 156 + int(8 * vnoise(x, 0, 3, 4096, 9))):
					cv.set(x, y, "#8fa890")     # vệt rêu ố
	banana(cv, 18, 168, 34, bpal, 3, leaves=5)
	hedge(cv, -4, 36, GROUND + 1, 18, MID_TREE, 5, r=6)
	banana(cv, 372, 170, 28, bpal, 8, leaves=4, flip=-1)
	hedge(cv, 354, W + 4, GROUND + 1, 14, MID_TREE, 9, r=5)


def materials(cv: Cv) -> None:
	# --- đống cát (x 182..252), có cây xẻng cắm
	sand = Cv(W, H)
	cx, base = 216, GROUND + 9
	for y in range(GROUND - 22, base + 1):
		for x in range(176, 258):
			dx = (x - cx) / 38.0
			top = base - 27 * max(0.0, 1 - dx * dx) ** 0.8 - 2 * math.sin(x * 0.2)
			if y < top:
				continue
			slope = (x - cx) / 38.0
			n = vnoise(x, y, 3, 4096, 6) - 0.5
			v = -slope * 0.9 + n * 0.5 - (y - top) * 0.02
			c = SAND[4] if v > 0.55 else SAND[3] if v > 0.1 else SAND[2] if v > -0.35 else SAND[1]
			if y >= base - 1:
				c = SAND[1]
			sand.set(x, y, c)
	R = random.Random(14)
	for _ in range(70):
		x, y = R.randrange(180, 254), R.randrange(GROUND - 20, base)
		if sand.has(x, y):
			sand.set(x, y, R.choice([SAND[0], SAND[1], SAND[4]]))
	so = outline(sand, (84, 52, 44, 255), 0.55)
	shadow(cv, cx + 4, base, 42, 4, a=70)
	cv.paste(so, 0, 0)
	# xẻng cắm nghiêng
	for i in range(20):
		cv.set(236 + i * 0.35, GROUND - 32 + i, "#8a5a34" if i % 5 else "#6a4226")
		cv.set(237 + i * 0.35, GROUND - 32 + i, "#b07a44")
	cv.box(241, GROUND - 13, 246, GROUND - 7, "#7c828e")
	cv.box(241, GROUND - 13, 242, GROUND - 7, "#a8aeb8")
	cv.hl(234, 240, GROUND - 33, "#6a4226")
	# --- đống đá dăm (sau xe rùa)
	for y in range(GROUND - 6, GROUND + 9):
		for x in range(246, 296):
			dx = (x - 270) / 25.0
			top = GROUND + 9 - 15 * max(0.0, 1 - dx * dx)
			if y < top:
				continue
			k = (h := vnoise(x, y, 2, 4096, 19))
			c = "#cfcbc4" if k > 0.66 else ("#a9a6a6" if k > 0.38 else "#7e7a84")
			if (x + y) % 5 == 0 and k > 0.5:
				c = "#e6e2da"
			cv.set(x, y, c)
	# --- chồng bao xi măng (x 292..328)
	bags = Cv(W, H)
	for r, (bx, n) in enumerate([(290, 3), (295, 2), (301, 1)]):
		for k in range(n):
			x0 = bx + k * 13
			y0 = GROUND - 7 - r * 6
			bags.box(x0, y0, x0 + 13, y0 + 7, "#e2dccd")
			bags.hl(x0, x0 + 13, y0, "#f4f0e4")
			bags.hl(x0, x0 + 13, y0 + 6, "#b4aea6")
			bags.vl(x0 + 12, y0, y0 + 7, "#c6c0b6")
			bags.box(x0 + 3, y0 + 2, x0 + 10, y0 + 5, "#3d6cb0")
			bags.hl(x0 + 4, x0 + 9, y0 + 3, "#e04a3a")
	bo = outline(bags, (60, 48, 64, 255), 0.6)
	shadow(cv, 310, GROUND + 1, 22, 3, a=70)
	cv.paste(bo, 0, 0)
	# --- phuy nước xanh + gáo + ống nước
	drum = Cv(W, H)
	dx0, dy0 = 60, GROUND - 18
	for y in range(dy0, GROUND + 2):
		for x in range(dx0, dx0 + 14):
			t = (x - dx0) / 13
			c = "#5fa0d8" if t < 0.25 else ("#3c7ec4" if t < 0.7 else "#2c5e9e")
			if (y - dy0) in (4, 12):
				c = sh(c, -1)
			drum.set(x, y, c)
	drum.hl(dx0, dx0 + 14, dy0, "#2a4a7a")
	drum.hl(dx0 + 2, dx0 + 12, dy0, "#6aa6c8")
	do = outline(drum, (40, 40, 70, 255), 0.6)
	shadow(cv, dx0 + 7, GROUND + 2, 10, 2, a=70)
	cv.paste(do, 0, 0)
	cv.box(dx0 + 9, dy0 - 3, dx0 + 13, dy0, "#c89a5a")   # gáo dừa
	for i in range(30):
		x = dx0 + 14 + i
		cv.set(x, GROUND + 6 + int(2 * math.sin(i * 0.4)), "#3a8a5a" if i % 6 else "#2a6a46")
	# --- bình trà đá + ca nhựa trên thùng gỗ (góc nghỉ trưa)
	crate = Cv(W, H)
	plank_wood(crate, 146, GROUND - 6, 164, GROUND + 3, WOOD, 31, horizontal=True, plank=3, knots=False)
	crate.box(148, GROUND - 16, 155, GROUND - 6, "#d8483a")
	crate.box(148, GROUND - 16, 150, GROUND - 6, "#ee6a52")
	crate.box(148, GROUND - 17, 155, GROUND - 16, "#e8e0cc")
	crate.box(157, GROUND - 10, 162, GROUND - 6, "#e8c040")
	crate.box(157, GROUND - 10, 158, GROUND - 6, "#f8e080")
	co = outline(crate, (56, 36, 40, 255), 0.6)
	shadow(cv, 155, GROUND + 3, 11, 2, a=70)
	cv.paste(co, 0, 0)
	hen(cv, 172, GROUND + 5)
	# đôi dép tổ ong
	for x in (126, 131):
		cv.box(x, GROUND + 4, x + 3, GROUND + 9, "#e8e4d4")
		cv.hl(x, x + 3, GROUND + 5, "#5a8ac8")
	# xô vữa + bay trên ván giàn (đầu trái, ngoài đường thợ đi)
	pail = Cv(W, H)
	pail.box(42, PLANK - 8, 52, PLANK, "#3a3a44")
	pail.box(43, PLANK - 8, 51, PLANK - 6, "#a8a49c")
	pail.box(42, PLANK - 6, 44, PLANK, "#5a5a68")
	po = outline(pail, (36, 30, 44, 255), 0.5)
	cv.paste(po, 0, 0)
	cv.line(53, PLANK - 3, 58, PLANK - 1, "#9aa0aa")
	cv.set(52, PLANK - 4, "#7a4a2a")
	# bảng giấy phép xây dựng trên cột phải
	sign = Cv(W, H)
	sign.box(331, 118, 350, 132, "#2f5ea8")
	sign.hl(331, 350, 118, "#5a86c8")
	for y in (121, 124, 127):
		sign.hl(333, 348 - (y % 3) * 2, y, "#e8eef8")
	sign.hl(333, 340, 130, "#f2d04a")
	cv.paste(outline(sign, (30, 30, 60, 255), 0.6), 0, 0)


def hen(cv: Cv, x, foot) -> None:
	"""Gà mái mổ thóc (nhìn ngang, quay trái)."""
	h = Cv(16, 14)
	body = ramp("#b8643a", 2, 2)
	h.ell(9, 7, 5, 4, body[2])
	h.ell(8, 6, 3, 2, body[3])
	h.box(12, 3, 15, 7, body[1])          # đuôi
	h.set(14, 2, body[0])
	h.set(15, 3, "#3a3046")
	h.ell(4, 6, 2.5, 2.5, body[3])        # đầu cúi
	h.set(3, 4, "#d8303a")
	h.set(4, 4, "#d8303a")
	h.set(1, 7, "#e8b040")
	h.set(4, 6, "#2a1c26")
	h.vl(8, 11, 13, "#e8a040")
	h.vl(10, 11, 13, "#e8a040")
	for xx in range(7, 13):
		h.set(xx, 9, body[1])
	o = outline(h, (50, 30, 40, 255), 0.7)
	shadow(cv, x + 9, foot, 6, 1.5, a=70)
	cv.paste(o, x, foot - 14)


def build_bg() -> Cv:
	cv = Cv(W, H, "#000000")
	far_scene(cv)
	side_yards(cv)
	building(cv)
	scaffold(cv)
	ground(cv)
	materials(cv)
	# bóng tiếp đất chân cột tre + cột bê tông
	for x in POLES:
		shadow(cv, x + 3, GROUND + 3, 4, 1.5, a=70)
	return cv


# ============================================================================ prop

def worker_frame(arms_up: bool) -> Cv:
	"""Thợ hồ chibi (khớp tỉ lệ người chơi): mũ bảo hộ vàng, khăn cổ, áo xanh, quần xắn, dép."""
	im = Cv(24, 44)
	skin = ["#9a5638", "#c98456", "#eaae80", "#f8cfa2"]
	shirt = ramp("#3f73b4", 2, 2)
	pants = ramp("#6c6258", 2, 1)
	helm = ramp("#eeb83a", 2, 2)
	# chân
	for lx in (8, 13):
		im.box(lx, 34, lx + 4, 38, pants[2])
		im.box(lx + 3, 34, lx + 4, 38, pants[1])
		im.hl(lx, lx + 4, 38, pants[3])        # ống xắn
		im.box(lx, 39, lx + 4, 42, skin[2])
		im.vl(lx + 3, 39, 42, skin[1])
		im.box(lx - 1, 42, lx + 4, 44, "#3c3446")
		im.hl(lx - 1, lx + 4, 42, "#5c5466")
	# thân áo
	im.box(6, 24, 18, 35, shirt[2])
	im.box(6, 24, 8, 35, shirt[3])
	im.box(16, 24, 18, 35, shirt[1])
	im.hl(6, 18, 34, shirt[0])
	im.vl(12, 27, 34, shirt[1])
	for y in (28, 31):
		im.set(11, y, shirt[4])
	im.box(6, 33, 18, 34, "#4a3a32")     # thắt lưng
	# khăn rằn quấn cổ
	for x in range(7, 17):
		im.set(x, 24, "#f2ece0" if x % 3 else "#3a3442")
		im.set(x, 25, "#d8d0cc" if x % 3 else "#3a3442")
	im.box(14, 25, 16, 29, "#f2ece0")
	im.set(15, 28, "#3a3442")
	# tay
	if arms_up:
		for (x0, d) in ((3, -1), (18, 1)):
			im.box(x0, 12, x0 + 3, 27, shirt[2] if d < 0 else shirt[1])
			im.vl(x0 if d < 0 else x0 + 2, 12, 27, shirt[3] if d < 0 else shirt[0])
			im.hl(x0, x0 + 3, 16, shirt[0])           # tay áo xắn
			im.box(x0, 7, x0 + 3, 12, skin[2])
			im.vl(x0 + (2 if d < 0 else 0), 7, 12, skin[1])
			im.box(x0 - (1 if d < 0 else 0), 5, x0 + 3 + (1 if d > 0 else 0), 8, skin[3])  # bàn tay xoè
			im.set(x0 + 1, 4, skin[2])
	else:
		for (x0, d) in ((4, -1), (18, 1)):
			im.box(x0, 25, x0 + 2, 32, shirt[3] if d < 0 else shirt[1])
			im.box(x0, 30, x0 + 2, 31, shirt[0])
			im.box(x0, 31, x0 + 2, 35, skin[2])
			im.set(x0 + (0 if d < 0 else 1), 34, skin[1])
	# đầu
	im.box(6, 13, 18, 24, skin[2])
	im.box(6, 13, 8, 24, skin[3])
	im.box(16, 15, 18, 24, skin[1])
	im.hl(7, 17, 23, skin[1])
	im.box(5, 14, 7, 20, "#2c1e24")       # tóc mai
	im.box(17, 14, 19, 20, "#2c1e24")
	im.box(4, 17, 6, 20, skin[2])          # tai
	im.box(18, 17, 20, 20, skin[1])
	for ex in (9, 14):
		im.box(ex, 17, ex + 1, 20, "#2a1c26")
		im.set(ex, 17, "#5a4a5a")
	im.set(8, 20, "#e8907a")
	im.set(16, 20, "#e8907a")
	im.hl(11, 14, 21, "#9a4a3a")
	# mũ bảo hộ
	for y in range(6, 14):
		w = [3, 5, 6, 6, 7, 7, 7, 7][y - 6]
		for x in range(12 - w, 12 + w):
			c = helm[2]
			if x < 12 - w + 2:
				c = helm[3]
			if x >= 12 + w - 2:
				c = helm[1]
			if y == 7 and 9 <= x <= 11:
				c = helm[4]
			im.set(x, y, c)
	im.vl(11, 6, 13, helm[1])
	im.box(3, 13, 21, 15, helm[2])
	im.hl(3, 21, 14, helm[0])
	im.hl(3, 8, 13, helm[3])
	return outline(im, (44, 30, 50, 255), 0.75)


def mixer_frame(f: int) -> Cv:
	im = Cv(46, 40)
	orange = ramp("#e2702e", 2, 2)
	metal = ramp("#7c7e8a", 2, 2)
	# khung + trục
	im.box(5, 30, 41, 33, metal[2])
	im.hl(5, 41, 30, metal[3])
	im.hl(5, 41, 32, metal[0])
	im.box(20, 24, 24, 31, metal[1])
	# hộp động cơ (phải)
	im.box(34, 16, 44, 31, "#3c7a56")
	im.box(34, 16, 44, 18, "#5aa074")
	im.box(42, 16, 44, 31, "#2a5a40")
	for y in range(20, 30, 3):
		im.hl(36, 41, y, "#2a5a40")
	# thùng trộn nghiêng
	pts = [(8, 9), (28, 3), (38, 13), (35, 27), (13, 28)]
	im.poly(pts, orange[2])
	im.poly([(8, 9), (28, 3), (31, 6), (12, 13)], orange[3])
	im.poly([(13, 28), (35, 27), (38, 13), (36, 23)], orange[1])
	for x, y in [(29, 4), (30, 5), (27, 4)]:
		im.set(x, y, orange[4])
	# đai gân thùng – xoay theo khung
	for k in range(3):
		t = (k + f * 0.5) / 3.0
		x0 = 12 + t * 22
		for j in range(18):
			x = x0 + j * 0.2
			y = 8 + (1 - t) * -2 + j
			if im.has(x, y + 3):
				im.set(x, y + 3, orange[0] if j % 4 else orange[1])
	# miệng thùng: tối + vữa xám
	im.ell(9, 10, 5, 6, "#3a2a34")
	im.ell(9, 11, 3, 4, "#8e8a84")
	im.set(8, 10, "#b8b4aa")
	im.set(9 + (1 if f else -1), 12, "#6a666a")
	# vô lăng quay tay
	im.ell(27, 22, 3, 3, metal[1])
	im.set(27, 22, metal[4])
	im.set(27 + (2 if f else -2), 22 + (0 if f else 1), metal[3])
	# bánh xe
	for wx in (9, 37):
		im.ell(wx, 35, 4.5, 4.5, "#2e2a38")
		im.ell(wx, 35, 2, 2, metal[2])
		im.set(wx - 1, 34, metal[4])
		im.set(wx + (1 if f else -1), 33 + (f * 2), "#4a4656")
	# vữa dính
	for x, y in [(18, 27), (24, 28), (14, 26)]:
		im.set(x, y, "#aaa69c")
	return outline(im, (46, 30, 40, 255), 0.7)


def wheelbarrow() -> Cv:
	im = Cv(34, 20)
	green = ramp("#3e8a5c", 2, 2)
	# tay cầm + chân
	im.line(18, 8, 33, 4, "#8a5a34")
	im.line(18, 9, 33, 5, "#6a4226")
	im.set(33, 4, "#3c3446")
	im.line(24, 11, 26, 19, "#5a5a66")
	# lòng thùng
	im.poly([(5, 5), (27, 5), (23, 13), (9, 13)], green[2])
	im.poly([(5, 5), (27, 5), (26, 7), (6, 7)], green[3])
	im.poly([(9, 13), (23, 13), (24, 11), (8, 11)], green[1])
	im.hl(5, 27, 5, green[4])
	# cát chở trên thùng
	for x in range(7, 26):
		top = 5 - int(3 * math.sin((x - 7) / 18 * math.pi))
		for y in range(top, 6):
			im.set(x, y, SAND[3] if (x - 7) < 9 else SAND[2])
		im.set(x, top, SAND[4])
	# bánh trước (trái)
	im.ell(6, 15, 4.5, 4.5, "#2e2a38")
	im.ell(6, 15, 2, 2, "#9a9aa6")
	im.set(5, 14, "#d0d0da")
	im.line(9, 12, 6, 15, "#5a5a66")
	return outline(im, (40, 30, 44, 255), 0.7)


def brick_pile() -> Cv:
	im = Cv(44, 30)
	R = random.Random(4)
	# kệ gỗ dưới
	plank_wood(im, 1, 27, 43, 30, WOOD, 3, horizontal=True, plank=3, knots=False)
	rows = [(2, 40), (4, 38), (6, 36), (9, 33), (12, 30)]
	for r, (x0, x1) in enumerate(rows):
		y0 = 22 - r * 5
		x = x0 + (r % 2) * 2
		while x + 6 <= x1:
			c = C(R.choice(BRICK))
			lt, dk = sh(c, 1), sh(c, -1)
			im.box(x, y0, x + 7, y0 + 5, c)
			im.hl(x, x + 7, y0, lt)
			im.hl(x, x + 7, y0 + 4, dk)
			im.vl(x + 6, y0, y0 + 5, dk)
			if R.random() < 0.3:
				im.set(x + R.randint(1, 5), y0 + 2, sh(c, 2))
			x += 7
	return outline(im, (52, 30, 34, 255), 0.7)


def flying_brick() -> Cv:
	im = Cv(12, 7)
	a, b = C("#b65439"), C("#c86c4a")
	im.box(0, 2, 10, 6, a)
	im.hl(0, 10, 2, sh(a, 1))
	im.hl(0, 10, 5, sh(a, -1))
	im.box(2, 0, 12, 4, b)
	im.hl(2, 12, 0, sh(b, 2))
	im.vl(11, 0, 4, sh(b, -1))
	im.set(5, 2, sh(b, -1))
	im.set(8, 1, sh(b, 1))
	selfline(im, (60, 28, 30, 255), 0.45)
	return im


def broken_bits() -> Cv:
	im = Cv(14, 6)
	parts = [(0, 3, 4, 6, "#b65439"), (4, 2, 7, 5, "#c86c4a"), (8, 3, 11, 6, "#a94a33"), (11, 1, 14, 4, "#c2603f")]
	for x0, y0, x1, y1, c in parts:
		im.box(x0, y0, x1, y1, c)
		im.hl(x0, x1, y0, sh(c, 1))
		im.set(x1 - 1, y1 - 1, sh(c, -1))
	im.set(7, 5, "#d6c3a3")
	im.set(3, 2, "#d6c3a3")
	selfline(im, (60, 28, 30, 255), 0.4)
	return im


def main() -> None:
	save(build_bg(), PAGE, "bg", (384, 216))
	from kit_skgh import sheet
	save(sheet([worker_frame(False), worker_frame(True)], 24, 44), PAGE, "worker", (48, 44))
	save(sheet([mixer_frame(0), mixer_frame(1)], 46, 40), PAGE, "mixer", (92, 40))
	save(wheelbarrow(), PAGE, "wheelbarrow", (34, 20))
	save(brick_pile(), PAGE, "pile", (44, 30))
	save(flying_brick(), PAGE, "brick", (12, 7))
	save(broken_bits(), PAGE, "broken", (14, 6))
	print("built site")


if __name__ == "__main__":
	main()
