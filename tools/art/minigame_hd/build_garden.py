"""Trang VƯỜN NHÀ (game/art/minigames/garden/) vẽ lại kiểu Stardew Valley – nắng chiều, nhìn 3/4 từ trên.

Chạy:  python tools/art/minigame_hd/build_garden.py
Ghi đè: bg.png 384×216, soil.png 66×22 (3 khung 22×22: cỏ / cuốc khô / tưới ướt),
        crop_<loại>.png 110×30 (5 khung 22×30, gốc cây ở hàng y=28), hoe.png 12×14, can.png 14×12,
        seed_bag.png 10×12, basket.png 14×10 (cùng kích thước/khung/chân như bản cũ).

Toạ độ khớp garden_game.gd: lưới luống 7×3 ô 22 px từ GRID_ORIGIN (168,94) → (322,160) (ô đất do code vẽ đè),
võng ở hiên (HAMMOCK (72,90) – võng treo giữa hai cột x=36..108), lu nước JAR (342,106), cổng GATE (36,200),
vùng đi lại BOUNDS (12,86)–(372,202). Nhà bên trái tường xanh mái ngói đỏ (khớp NhaKeBen_VuonRau).
Nắng từ trên-trái: bóng đổ xuống-phải.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_skgh import (  # noqa: E402
	C, Cv, H, W, bamboo_clump, bamboo_h, bamboo_v, banana, bricks, clay_tiles, cloud, dirt, dith, foliage,
	grass_field, h2, hedge, lash, mix, outline, palm, plank_wood, ramp, save, selfline, sh, shadow, sheet, sky,
	tree_line, tuft, vnoise,
)

PAGE = "garden"
GX, GY, T = 168, 94, 22
COLS, ROWS = 7, 3
GX1, GY1 = GX + COLS * T, GY + ROWS * T      # 322, 160
JAR = (342, 110)                               # chân lu

LAWN = ["#2f6a34", "#4f9240", "#5fa444", "#74b64b", "#a2d062"]
LAWN_SHADE = ["#2a5236", "#36683e", "#447a42", "#5c9446", "#7cb052"]
SKY = [(0, "#62a8dc"), (10, "#74b4e0"), (20, "#8cc4e4"), (30, "#a6d2e4"), (40, "#c2e0e0")]
CLOUD = ("#fffdf6", "#f4f1ea", "#d9dde8", "#b9c2d9")
TREE = ["#244a30", "#2f6236", "#43803e", "#5e9c46", "#86bc56"]
TREE_FAR = ["#4a7a5c", "#558a62", "#66986a", "#7aaa72", "#94bc80"]
ROOF = ["#6a2a2c", "#8e3a2e", "#b4502f", "#cc6a3e", "#e48c58"]
WALL = ramp("#8dc4a2", 2, 2)
WOOD = ["#4a2a30", "#6e4430", "#946038", "#b67e48", "#d6a468"]
TERRA = ["#6e2e2a", "#98452e", "#b45a38", "#c87046", "#de9060"]
SOIL = ["#3a2228", "#5a3428", "#7a4a30", "#98623c", "#b47e4e"]
SOIL_WET = ["#24161e", "#36221e", "#4a2e24", "#5e3c2c", "#76503a"]
BAMBOO = dict(m="#c7a65a", l="#e2c47a", hi="#f3dea0", d="#94733c", node="#6e5130")
ROPE = dict(rope="#7a4a2a", rope_l="#b77a44")
PALM = dict(trunk="#8a6a48", trunk_d="#5e4632", trunk_l="#b08a5e", leaf_d="#2f6a36", leaf="#4a8e3c",
	leaf_l="#78b64c", nut="#6a6a2a")
BANANA = dict(stem="#7fa24a", stem_l="#a0c060", stem_d="#56783a", leaf="#4f9a3e", leaf_l="#80c45a",
	leaf_d="#346e30", rib="#cfe490")


# ============================================================================ nền

def backdrop(cv: Cv) -> None:
	"""Góc phải trên: trời, rặng cây xa, dừa, bụi tre, hàng rào tre đan có hoa bìm bìm."""
	sky(cv, 0, 60, SKY, x0=160)
	cloud(cv, 236, 6, 48, 13, 5, CLOUD)
	cloud(cv, 330, 16, 34, 10, 6, CLOUD)
	tree_line(cv, 156, W + 8, 54, 14, 24, TREE_FAR, 7, rmin=5, rmax=9)
	for x, h, ln, s in [(196, 46, 0.4, 1), (262, 52, -0.5, 2), (318, 44, 0.5, 3), (366, 50, -0.4, 4)]:
		palm(cv, x, 58, h, ln, PALM, size=12, seed=s)
	bamboo_clump(cv, 374, 64, 40, dict(stalk="#7e9a4a", stalk_l="#9cb860", node="#5a6e36", leaf=TREE), 9, n=7)
	foliage(cv, [(176, 50, 9), (188, 46, 8), (224, 52, 8), (300, 50, 9), (344, 52, 7)], TREE, 11, fill_to=64)
	# đất sau rào
	cv.box(160, 60, W, 66, LAWN_SHADE[2])
	# hàng rào tre đan (phên) y 58..86
	top, bot = 60, 86
	for x in range(164, W):
		for y in range(top + 2, bot):
			k = ((x - y) // 3 + (x + y) // 3) % 2
			c = "#c9aa66" if k else "#a88a4e"
			if (x + y) % 3 == 0:
				c = "#8a6e3e" if k else "#b89858"
			cv.set(x, y, c)
	for y in (top + 4, top + 16, bot - 4):
		bamboo_h(cv, 164, W, y, BAMBOO, h=2, node=19, phase=y)
	for x in range(168, W, 26):
		bamboo_v(cv, x, top - 2, bot + 1, BAMBOO, w=3, node=8, phase=x)
		cv.hl(x, x + 3, top - 2, "#6e5130")
		lash(cv, x, top + 3, 3, ROPE, h=3)
		lash(cv, x, bot - 5, 3, ROPE, h=3)
	cv.hl(164, W, bot, "#6e5130")
	# dây bìm bìm leo rào
	R = random.Random(3)
	for vx in (186, 242, 292, 352):
		x, y = vx, bot - 1
		for i in range(30):
			x += R.choice([-1, 0, 1])
			y -= 1 if R.random() < 0.7 else 0
			cv.set(x, y, "#3e7a38")
			if i % 4 == 0:
				cv.set(x + 1, y, "#5aa048")
				cv.set(x + 1, y - 1, "#6ab456")
			if i % 9 == 4:
				cv.set(x - 1, y, "#b27ae0")
				cv.set(x - 2, y, "#d0a4f0")
				cv.set(x - 1, y - 1, "#9a5ad0")


def house(cv: Cv) -> None:
	"""Nhà bên cạnh: mái ngói đỏ, tường xanh ngọc, cửa sổ chấn song + cánh gỗ, cửa đôi, hiên gạch tàu, võng."""
	# tường
	b = Cv(W, H)
	for y in range(18, 66):
		for x in range(0, 164):
			n = vnoise(x, y, 6, 4096, 2)
			c = WALL[2]
			if n > 0.72:
				c = WALL[3]
			elif n < 0.24:
				c = mix(WALL[2], WALL[1], 0.6)
			b.set(x, y, c)
	# chân tường quét sơn sẫm (len chân tường)
	for x in range(0, 164):
		for y in range(60, 66):
			c = WALL[1] if y > 60 else WALL[3]
			if y == 65:
				c = WALL[0]
			b.set(x, y, c)
	for x in range(2, 164, 9):
		if vnoise(x, 3, 3, 4096, 5) > 0.5:
			b.vl(x, 24, 24 + int(12 * vnoise(x, 9, 3, 4096, 6)), WALL[1])
	# cửa sổ
	wx0, wy0, wx1, wy1 = 16, 28, 48, 50
	b.box(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2, WOOD[1])
	b.box(wx0, wy0, wx1, wy1, "#2e2a3c")
	b.box(wx0, wy0, wx1, wy0 + 4, "#22202e")
	for x in range(wx0 + 3, wx1, 5):
		b.vl(x, wy0, wy1, "#7a7e8a")
		b.set(x, wy0 + 6, "#b0b4be")
	b.hl(wx0 - 3, wx1 + 3, wy1 + 2, WOOD[3])
	b.hl(wx0 - 3, wx1 + 3, wy1 + 3, WOOD[0])
	for sx, d in ((wx0 - 12, 1), (wx1 + 2, -1)):  # cánh cửa sổ mở
		plank_wood(b, sx, wy0 - 1, sx + 10, wy1 + 1, ramp("#3e8aa0", 2, 2), 4 + sx, horizontal=False, plank=3,
			knots=False)
	# chậu hoa trên bậu cửa
	for k, fc in enumerate(["#f05a6a", "#f8d050", "#f07a9a"]):
		px_ = wx0 + 4 + k * 10
		b.box(px_, wy1 - 2, px_ + 6, wy1 + 2, "#b4583a")
		b.hl(px_, px_ + 6, wy1 - 2, "#d4784a")
		foliage(b, [(px_ + 3, wy1 - 5, 3.2)], LAWN, 20 + k)
		b.set(px_ + 2, wy1 - 7, fc)
		b.set(px_ + 4, wy1 - 6, fc)
	# cửa đôi + câu đối đỏ
	dx0, dx1 = 114, 148
	b.box(dx0 - 3, 23, dx1 + 3, 66, WOOD[1])
	b.hl(dx0 - 3, dx1 + 3, 23, WOOD[3])
	door = ramp("#2f7a7e", 2, 2)
	for k, (x0, x1) in enumerate([(dx0, dx0 + 17), (dx0 + 17, dx1)]):
		plank_wood(b, x0, 26, x1, 66, door, 30 + k, horizontal=False, plank=4, knots=False)
		for py0, py1 in [(30, 44), (48, 62)]:
			b.box(x0 + 3, py0, x1 - 3, py1, door[1])
			b.hl(x0 + 3, x1 - 3, py0, door[0])
			b.vl(x1 - 4, py0, py1, door[3])
			b.hl(x0 + 3, x1 - 3, py1 - 1, door[3])
	b.vl(dx0 + 16, 26, 66, door[0])
	b.box(dx0 + 14, 44, dx0 + 16, 47, "#e8c050")
	b.box(dx0 + 18, 44, dx0 + 20, 47, "#e8c050")
	for x0 in (dx0 - 9, dx1 + 4):
		b.box(x0, 27, x0 + 5, 52, "#d23a30")
		b.vl(x0, 27, 52, "#e8584a")
		for y in range(30, 50, 4):
			b.hl(x0 + 1, x0 + 4, y, "#f2c040")
	# đèn treo ở hiên
	b.vl(98, 20, 26, "#3a3040")
	b.box(96, 26, 101, 31, "#f2d070")
	b.box(96, 26, 98, 31, "#fff0b0")
	b.hl(95, 102, 31, "#8a4a2a")
	cv.paste(b, 0, 0)
	# bóng mái hắt lên tường
	for x in range(0, 168):
		for y in range(18, 23):
			cv.set(x, y, C("#2a2444", 90 if y < 21 else 45))
	# mái ngói (nhìn 3/4: thấy mặt mái dốc)
	r = Cv(W, H)
	clay_tiles(r, 0, 0, 172, 17, ROOF, 9, tw=7, th=4)
	r.hl(0, 172, 17, ROOF[0])
	r.hl(0, 172, 16, ROOF[1])
	for x in range(0, 172, 2):
		r.set(x, 17, ROOF[4] if x % 4 == 0 else ROOF[2])   # mép ngói diềm
	r.box(166, 0, 172, 18, ROOF[1])
	r.vl(171, 0, 18, ROOF[0])
	cv.paste(outline(r, (48, 24, 34, 255), 0.6), 0, 0)
	# rêu + lá khô trên mái
	R = random.Random(5)
	for _ in range(18):
		x, y = R.randrange(2, 166), R.randrange(1, 15)
		cv.set(x, y, "#6a8a4a" if R.random() < 0.6 else "#c89a4a")
	# hiên lát gạch tàu vuông 10×7 (nhìn từ trên), mạch sẫm mảnh, mặt gạch loang nhẹ
	for y in range(66, 86):
		ry = (y - 64) // 7
		gy = (y - 64) % 7
		for x in range(0, 166):
			gx = (x + 3) % 10
			key = h2((x + 3) // 10, ry, 3)
			base = TERRA[3] if key < 0.5 else (mix(TERRA[3], TERRA[2], 0.5) if key < 0.85 else mix(TERRA[3], TERRA[4], 0.3))
			c = base
			n = vnoise(x, y, 3, 4096, 12)
			if n > 0.7:
				c = mix(base, TERRA[4], 0.3)
			if gx == 0 or gy == 0:
				c = mix(TERRA[1], TERRA[2], 0.4)   # mạch
			elif gy == 1 or gx == 1:
				c = mix(base, TERRA[4], 0.25)
			cv.set(x, y, c)
	# chiếu cói trải dưới võng
	for y in range(72, 84):
		for x in range(46, 104):
			c = "#d8c08a" if ((x // 2 + y) % 2) else "#c8ac72"
			if (y - 72) % 4 == 0:
				c = "#b8985e"
			if x in (46, 103) or y in (72, 83):
				c = "#a8304a" if (x + y) % 2 else "#8a7a40"
			cv.set(x, y, c)
	# bóng mái đổ xuống phần trong hiên
	for x in range(0, 166):
		for y in range(66, 70):
			cv.set(x, y, C("#2a2444", 60 if y < 68 else 30))
	# mép bậc hiên
	for x in range(0, 168):
		cv.set(x, 86, "#e2c0a2")
		cv.set(x, 87, TERRA[1])
		cv.set(x, 88, TERRA[0])
		cv.set(x, 89, mix(TERRA[0], "#2a2040", 0.4))
	cv.vl(166, 66, 90, TERRA[0])
	cv.vl(167, 66, 90, mix(TERRA[0], "#2a2040", 0.4))
	# cột hiên trước + cột treo võng
	for x, w, top in [(6, 7, 17), (150, 7, 17), (34, 4, 26), (108, 4, 26)]:
		post = Cv(W, H)
		plank_wood(post, x, top, x + w, 86, WOOD, x, horizontal=False, plank=w, knots=True)
		post.vl(x, top, 86, WOOD[3])
		post.vl(x + w - 1, top, 86, WOOD[1])
		if w > 5:
			post.box(x - 1, 82, x + w + 1, 87, "#a8a49c")   # chân đá
			post.hl(x - 1, x + w + 1, 82, "#ccc8be")
		cv.paste(outline(post, (44, 28, 36, 255), 0.6), 0, 0)
		shadow(cv, x + w + 3, 86, 5, 1.5, a=70)
	hammock(cv)
	porch_life(cv)


def hammock(cv: Cv) -> None:
	"""Võng dù sọc treo giữa cột x=36 và x=110, đáy võng ~y70 (chỗ HAMMOCK (72,90) đứng nằm)."""
	h = Cv(W, H)
	l, r = (37, 40), (109, 40)
	cols = ["#2a6ab0", "#3e8ad0", "#f2c84a", "#3e8ad0", "#e8584a", "#3e8ad0"]
	for x in range(l[0], r[0] + 1):
		t = (x - l[0]) / (r[0] - l[0])
		sag = 26 * math.sin(t * math.pi) ** 0.9
		ytop = 46 + sag - 4 * math.sin(t * math.pi)
		ybot = 48 + sag + 4 * math.sin(t * math.pi) ** 0.6
		for y in range(int(ytop), int(ybot) + 1):
			k = (x // 3) % len(cols)
			c = C(cols[k])
			if y >= ybot - 1:
				c = sh(c, -1)
			elif y <= ytop + 1:
				c = sh(c, 1)
			h.set(x, y, c)
	# dây treo
	for (px_, py_), d in ((l, 1), (r, -1)):
		for i in range(9):
			h.set(px_ + d * i, py_ + i * 0.8, "#e8e0c8")
			h.set(px_ + d * i, py_ + 3 + i * 0.4, "#c8c0a8")
		h.box(px_ - 1, py_ - 1, px_ + 2, py_ + 2, "#8a8a96")
	cv.paste(outline(h, (34, 30, 60, 255), 0.6), 0, 0)
	# bóng võng trên nền hiên
	shadow(cv, 76, 82, 30, 2.5, a=70)


def porch_life(cv: Cv) -> None:
	# chậu nha đam, dép, chổi, ghế đẩu
	pot = Cv(W, H)
	pot.box(17, 77, 27, 84, "#b4583a")
	pot.hl(16, 28, 77, "#d4784a")
	pot.box(25, 78, 27, 84, "#8a3e2a")
	for k, (dx, hh) in enumerate([(-3, 7), (0, 10), (3, 8), (-1, 6), (2, 5)]):
		for i in range(hh):
			pot.set(22 + dx + (i * dx) // 7, 76 - i, "#6aa04a" if k % 2 else "#4a8a3e")
	cv.paste(outline(pot, (44, 30, 36, 255), 0.6), 0, 0)
	shadow(cv, 25, 84, 7, 1.5, a=70)
	stool = Cv(W, H)
	stool.box(128, 76, 142, 78, "#d84a3a")
	stool.hl(128, 142, 76, "#f07a5a")
	for x in (129, 139):
		stool.box(x, 78, x + 2, 84, "#b0362e")
	stool.box(131, 72, 135, 76, "#e8e0cc")    # ấm trà
	stool.box(136, 73, 138, 76, "#f2ece0")
	cv.paste(outline(stool, (50, 24, 34, 255), 0.6), 0, 0)
	shadow(cv, 138, 84, 8, 1.5, a=70)
	for x in (58, 63):
		cv.box(x, 80, x + 3, 84, "#e8e4d4")
		cv.hl(x, x + 3, 81, "#4a7ab8")
	for i in range(18):                         # chổi rơm dựng cột
		cv.set(159 + i * 0.12, 64 + i, "#b08a4a")
	cv.poly([(158, 80), (163, 80), (165, 86), (156, 86)], "#d8b060")
	cv.hl(157, 165, 85, "#a88040")


def garden_bed(cv: Cv) -> None:
	"""Luống vườn: viền gạch thẻ xếp nghiêng quanh lưới 7×3, đất tơi bên trong."""
	x0, y0, x1, y1 = GX - 5, GY - 5, GX1 + 5, GY1 + 5
	dirt(cv, x0, y0, x1, y1, SOIL, 41, pebbles=0.0, cell=4)
	# viền gạch
	R = random.Random(2)
	for side in range(4):
		if side in (0, 1):
			y = y0 if side == 0 else y1 - 4
			x = x0
			while x < x1:
				c = C(R.choice(["#b65439", "#c2603f", "#a94a33", "#c86c4a"]))
				cv.box(x, y, min(x + 6, x1), y + 4, c)
				cv.hl(x, min(x + 6, x1), y, sh(c, 1))
				cv.hl(x, min(x + 6, x1), y + 3, sh(c, -1))
				cv.vl(min(x + 6, x1) - 1, y, y + 4, sh(c, -1))
				x += 6
		else:
			x = x0 if side == 2 else x1 - 4
			y = y0 + 4
			while y < y1 - 4:
				c = C(R.choice(["#b65439", "#c2603f", "#a94a33", "#c86c4a"]))
				cv.box(x, y, x + 4, min(y + 5, y1 - 4), c)
				cv.vl(x, y, min(y + 5, y1 - 4), sh(c, 1))
				cv.hl(x, x + 4, min(y + 5, y1 - 4) - 1, sh(c, -1))
				y += 5
	# bóng viền phải-dưới lên cỏ
	for x in range(x0 + 2, x1 + 2):
		cv.set(x, y1, C("#1e3a2a", 90))
		cv.set(x, y1 + 1, C("#1e3a2a", 45))
	for y in range(y0 + 2, y1 + 1):
		cv.set(x1, y, C("#1e3a2a", 90))
	# cọc gỗ góc + bảng tên luống
	for (px_, py_) in [(x0 - 1, y0 - 3), (x1 - 3, y0 - 3)]:
		cv.box(px_, py_, px_ + 4, py_ + 8, WOOD[2])
		cv.vl(px_, py_, py_ + 8, WOOD[3])
		cv.hl(px_, px_ + 4, py_, WOOD[4])


def lu_nuoc(cv: Cv) -> None:
	"""Lu sành da lươn có nắp nhôm + gáo dừa, kê trên bệ gạch; thau nhôm bên cạnh."""
	cx, foot = JAR
	jar = Cv(W, H)
	glaze = ["#3a2026", "#5a2e26", "#7a4428", "#9a5e34", "#c88a54"]
	for y in range(foot - 26, foot):
		t = (y - (foot - 26)) / 26
		r = 8 + 5.5 * math.sin(math.pi * min(1.0, t / 0.9) ** 0.75) if t > 0.06 else 7.5
		if t > 0.88:
			r -= (t - 0.88) * 30
		for x in range(int(cx - r), int(cx + r) + 1):
			u = (x - cx) / max(r, 1)
			c = glaze[2]
			if u < -0.55:
				c = glaze[3]
			if -0.5 < u < -0.3 and 0.15 < t < 0.7:
				c = glaze[4]
			if u > 0.45:
				c = glaze[1]
			if u > 0.8:
				c = glaze[0]
			jar.set(x, y, c)
	for x in range(cx - 12, cx + 13):            # đai men vàng
		if jar.has(x, foot - 14):
			jar.set(x, foot - 14, "#d8a24a")
			jar.set(x, foot - 13, "#a8783a")
	# miệng + nắp nhôm
	jar.ell(cx, foot - 26, 8, 2.6, "#b8bcc6")
	jar.ell(cx - 1, foot - 26.5, 6, 1.6, "#dfe2ea")
	jar.set(cx - 4, foot - 27, "#ffffff")
	o = outline(jar, (40, 22, 30, 255), 0.65)
	cv.box(cx - 14, foot - 2, cx + 15, foot + 2, "#a84c38")   # bệ gạch
	cv.hl(cx - 14, cx + 15, foot - 2, "#c86a48")
	cv.hl(cx - 14, cx + 15, foot + 1, "#7a3428")
	shadow(cv, cx + 5, foot + 3, 16, 3, a=80)
	cv.paste(o, 0, 0)
	# gáo dừa trên nắp
	cv.ell(cx + 4, foot - 28, 3.5, 2, "#6a4426")
	cv.hl(cx + 2, cx + 6, foot - 29, "#8a5c34")
	cv.line(cx + 7, foot - 28, cx + 12, foot - 30, "#a87a48")
	# thau nhôm
	cv.ell(cx + 22, foot + 2, 6, 2.5, "#9aa0ac")
	cv.ell(cx + 22, foot + 1.5, 4.5, 1.6, "#cfd4dc")
	cv.hl(cx + 19, cx + 24, foot + 1, "#7ab0d8")


def yard(cv: Cv) -> None:
	# lối đá từ cổng lên hiên
	R = random.Random(8)
	for i, y in enumerate(range(94, 196, 11)):
		x = 36 + int(3 * math.sin(i * 0.9))
		w, hh = R.randint(7, 9), R.randint(4, 5)
		shadow(cv, x + 1, y + hh // 2 + 1, w / 2 + 0.5, hh / 2, a=60)
		cv.ell(x, y + hh // 2, w / 2, hh / 2, "#b0aaa0")
		cv.ell(x - 0.5, y + hh // 2 - 0.5, w / 2 - 1.2, hh / 2 - 1, "#cbc6ba")
		cv.set(x - 2, y + 1, "#e2ddd2")
	# đu đủ góc phải
	rooster_cage(cv, 356, 150)
	banana(cv, 372, 198, 34, BANANA, 21, leaves=6)
	# đống củi + gà mẹ gà con
	woodpile(cv, 338, 176)
	hen(cv, 94, 138, 1)
	for k, (x, y) in enumerate([(110, 142), (116, 139), (106, 146)]):
		chick(cv, x, y)
	# luống sả + hoa vạn thọ dọc rào trước
	for x in range(64, 156, 10):
		marigold(cv, x, 193, x)
	for x in (176, 190, 204):
		lemongrass(cv, x, 194, x)
	# hoa dại, búi cỏ
	for i, (x, y) in enumerate([(70, 104), (140, 112), (150, 170), (90, 176), (232, 180), (300, 186), (348, 130),
			(262, 174), (196, 182), (124, 126), (22, 120), (16, 168)]):
		tuft(cv, x, y, LAWN, 60 + i, w=5, h=3)


def rooster_cage(cv: Cv, x, foot) -> None:
	"""Lồng gà nòi tre đan hình chuông, gà trống tía bên trong – chi tiết 'Chick Fighter'."""
	c = Cv(W, H)
	rw, rh = 14, 22
	# gà trống phía sau nan
	body = ramp("#9a3a2a", 2, 2)
	c.ell(x, foot - 8, 6, 4.5, body[2])
	c.ell(x - 1, foot - 9, 4, 2.5, "#c8642a")
	c.box(x + 3, foot - 16, x + 7, foot - 8, "#2a3a3a")      # đuôi đen ánh xanh
	c.set(x + 6, foot - 17, "#3a6a5a")
	c.ell(x - 5, foot - 13, 2.6, 2.6, "#d86a2a")             # đầu
	c.box(x - 6, foot - 17, x - 3, foot - 15, "#e03030")      # mào
	c.set(x - 8, foot - 13, "#e8b040")
	c.set(x - 5, foot - 13, "#1e1420")
	c.vl(x - 1, foot - 4, foot, "#e8a040")
	c.vl(x + 2, foot - 4, foot, "#e8a040")
	# nan lồng: cong hình chuông
	for k in range(-6, 7):
		u = k / 6.0
		for y in range(foot - rh, foot + 1):
			t = (y - (foot - rh)) / rh
			r = rw * (0.35 + 0.65 * math.sin(min(1.0, t * 1.4) * math.pi / 2))
			xx = x + u * r
			col = BAMBOO["l"] if k < 0 else (BAMBOO["m"] if k < 3 else BAMBOO["d"])
			c.set(xx, y, col)
	for y in (foot - 1, foot - 9, foot - 17):
		t = (y - (foot - rh)) / rh
		r = rw * (0.35 + 0.65 * math.sin(min(1.0, t * 1.4) * math.pi / 2))
		c.hl(int(x - r), int(x + r) + 1, y, BAMBOO["node"])
	c.box(x - 2, foot - rh - 3, x + 3, foot - rh, BAMBOO["d"])  # quai xách
	c.hl(x - 1, x + 2, foot - rh - 4, BAMBOO["node"])
	cv.paste(outline(c, (50, 36, 30, 255), 0.6), 0, 0)
	shadow(cv, x + 5, foot + 1, 16, 3, a=80)
	# bát nước + vài hạt thóc
	cv.ell(x - 20, foot - 1, 3, 1.5, "#d8d4cc")
	cv.hl(x - 22, x - 18, foot - 2, "#8ab8d8")
	for dx, dy in [(-14, 2), (-12, 4), (-16, 5), (-10, 1)]:
		cv.set(x + dx, foot + dy, "#e8c86a")


def papaya(cv: Cv, x, foot) -> None:
	p = Cv(W, H)
	for i in range(40):
		for k in range(3):
			c = "#b8b090" if k == 0 else ("#8a8470" if k == 2 else "#a09a80")
			if i % 4 == 0:
				c = "#7a7460"
			p.set(x + k - 1 + i * 0.05, foot - i, c)
	top = foot - 40
	for a in range(-170, 10, 22):
		ar = math.radians(a)
		for s in range(16):
			px_ = x + math.cos(ar) * s
			py_ = top + math.sin(ar) * s * 0.7 + s * s * 0.03
			p.set(px_, py_, "#6a9a40")
		cx, cy = x + math.cos(ar) * 16, top + math.sin(ar) * 11 + 7
		foliage(p, [(cx, cy, 3.8), (cx + 2, cy + 1, 3)], ["#2a5a2e", "#3a7a36", "#4e943e", "#6cb04a", "#9ad060"],
			int(a + 300))
	for dx, dy, c in [(-2, 3, "#5a9a3a"), (2, 3, "#7aaa3a"), (0, 5, "#e8a03a"), (-3, 6, "#5a9a3a")]:
		p.ell(x + dx, top + dy, 1.8, 2.4, c)
	cv.paste(outline(p, (30, 40, 34, 255), 0.6), 0, 0)
	shadow(cv, x + 8, foot, 14, 3, a=60)


def woodpile(cv: Cv, x, foot) -> None:
	w = Cv(W, H)
	for r, n in enumerate([5, 4, 3]):
		for k in range(n):
			cx = x + k * 5 + r * 2.5
			cy = foot - 3 - r * 4
			w.ell(cx, cy, 2.6, 2.3, "#8a5a36")
			w.ell(cx - 0.4, cy - 0.3, 1.6, 1.4, "#d8b07a")
			w.set(cx - 0.4, cy - 0.3, "#a87a4a")
	cv.paste(outline(w, (44, 28, 30, 255), 0.6), 0, 0)
	shadow(cv, x + 14, foot + 1, 14, 2, a=70)


def hen(cv: Cv, x, foot, flip) -> None:
	h = Cv(18, 15)
	body = ramp("#c06a3a", 2, 2)
	h.ell(9, 8, 6, 4.5, body[2])
	h.ell(8, 7, 4, 2.5, body[3])
	h.box(13, 3, 16, 8, body[1])
	h.set(15, 2, body[0])
	h.set(16, 3, "#2e3a44")
	h.ell(4, 4, 2.8, 2.8, body[3])
	h.set(3, 1, "#d8303a")
	h.set(4, 1, "#d8303a")
	h.set(4, 2, "#e8404a")
	h.set(1, 5, "#e8b040")
	h.set(4, 4, "#2a1c26")
	h.vl(8, 12, 15, "#e8a040")
	h.vl(11, 12, 15, "#e8a040")
	for xx in range(7, 13):
		h.set(xx, 10, body[1])
	o = outline(h, (50, 30, 40, 255), 0.7)
	shadow(cv, x + 2, foot, 7, 1.8, a=70)
	cv.paste(o, x - 9, foot - 15)


def chick(cv: Cv, x, y) -> None:
	shadow(cv, x + 1, y + 1, 2.5, 1, a=60)
	cv.box(x - 1, y - 3, x + 2, y, "#f6d64a")
	cv.set(x - 1, y - 3, "#fff08a")
	cv.set(x - 2, y - 2, "#e89030")
	cv.set(x - 1, y - 2, "#2a1c26")
	cv.set(x + 2, y - 1, "#c8a030")


def marigold(cv: Cv, x, foot, seed) -> None:
	R = random.Random(seed)
	foliage(cv, [(x, foot - 3, 3.5), (x + 3, foot - 2, 3)], LAWN, seed)
	for _ in range(3):
		fx, fy = x + R.randint(-3, 4), foot - R.randint(3, 7)
		cv.set(fx, fy, "#f2a02a")
		cv.set(fx + 1, fy, "#f8c040")
		cv.set(fx, fy - 1, "#ffd860")
		cv.set(fx + 1, fy + 1, "#d0781e")


def lemongrass(cv: Cv, x, foot, seed) -> None:
	R = random.Random(seed)
	for k in range(9):
		lean = (k - 4) * 0.35 + R.uniform(-0.1, 0.1)
		hh = R.randint(8, 13)
		for i in range(hh):
			cv.set(x + lean * i * 0.6, foot - i, "#a8c45a" if i > hh * 0.6 else ("#6e9a42" if k % 2 else "#88b04e"))
	cv.hl(x - 2, x + 3, foot, "#c8a8a0")


def front_fence(cv: Cv) -> None:
	"""Hàng rào tre chẻ phía trước + cổng (mở x 20..54)."""
	f = Cv(W, H)
	for x in range(0, W, 6):
		if 19 <= x <= 54:
			continue
		hh = 18 + (x // 6) % 2 * 2
		bamboo_v(f, x, H - hh, H, BAMBOO, w=4, node=7, phase=x)
		f.poly([(x, H - hh), (x + 2, H - hh - 3), (x + 4, H - hh)], BAMBOO["l"])
	for y in (202, 209):
		bamboo_h(f, 0, 20, y, BAMBOO, h=2, node=13)
		bamboo_h(f, 55, W, y, BAMBOO, h=2, node=13)
	# trụ cổng gạch
	for px_ in (14, 54):
		bricks(f, px_, 184, px_ + 7, H, px_, bw=6, bh=3, mortar="#d8c8b0")
		f.box(px_ - 1, 181, px_ + 8, 184, "#c8c2b6")
		f.hl(px_ - 1, px_ + 8, 181, "#e8e2d6")
	cv.paste(outline(f, (60, 40, 30, 255), 0.6), 0, 0)
	# cánh cổng tre mở hé sang phải
	g = Cv(W, H)
	for k in range(4):
		x = 62 + k * 3
		g.vl(x, 188 + k, 214, BAMBOO["l"])
		g.vl(x + 1, 188 + k, 214, BAMBOO["d"])
	g.hl(62, 74, 194, BAMBOO["node"])
	g.hl(62, 74, 206, BAMBOO["node"])
	cv.paste(outline(g, (60, 40, 30, 255), 0.6), 0, 0)


def build_bg() -> Cv:
	cv = Cv(W, H, "#000000")
	grass_field(cv, 0, 60, W, H, LAWN, 3, blades=0.05, flowers=0.004)
	backdrop(cv)
	# bóng hàng rào sau đổ xuống cỏ
	for x in range(164, W):
		for y in (87, 88, 89):
			cv.set(x, y, C("#1e3a2a", 80 if y < 89 else 40))
	house(cv)
	garden_bed(cv)
	yard(cv)
	lu_nuoc(cv)
	front_fence(cv)
	return cv


# ============================================================================ ô đất

def soil_tile(f: int) -> Cv:
	im = Cv(T, T)
	if f == 0:
		grass_field(im, 0, 0, T, T, LAWN, 9, blades=0.12, flowers=0.0, cell=5)
		for i, (x, y) in enumerate([(5, 7), (15, 15), (11, 3)]):
			tuft(im, x, y, LAWN, 70 + i, w=4, h=3)
		return im
	pal = SOIL if f == 1 else SOIL_WET
	im.box(0, 0, T, T, pal[2])
	for y in range(T):
		for x in range(T):
			n = vnoise(x, y, 3, 4096, 5 + f)
			if n > 0.68:
				im.set(x, y, mix(pal[2], pal[3], 0.5))
			elif n < 0.28:
				im.set(x, y, mix(pal[2], pal[1], 0.5))
	# 3 luống vồng: gờ sáng phía trên, rãnh tối bên dưới
	for ry in (2, 9, 16):
		for x in range(1, T - 1):
			wob = 1 if (x * 7 + ry) % 9 == 0 else 0
			im.set(x, ry + wob, pal[3])
			im.set(x, ry + 1 + wob, pal[3] if x % 3 else pal[4])
			im.set(x, ry + 2, pal[2])
			im.set(x, ry + 4, pal[1])
			im.set(x, ry + 5, pal[0] if x % 4 else pal[1])
	R = random.Random(20 + f)
	for _ in range(7):        # cục đất
		x, y = R.randrange(2, T - 3), R.randrange(2, T - 3)
		im.set(x, y, pal[4])
		im.set(x + 1, y, pal[3])
		im.set(x, y + 1, pal[1])
		im.set(x + 1, y + 1, pal[0])
	if f == 2:
		for _ in range(9):    # ánh nước
			x, y = R.randrange(2, T - 2), R.randrange(2, T - 2)
			im.set(x, y, "#8a7a8a")
			im.set(x + 1, y, "#b0a6b8")
		for x in range(3, T - 3, 5):
			im.set(x, 11, "#6a5a6e")
	# mép ô: viền tối dưới/phải, sáng trên/trái (ô liền nhau vẫn tách bạch)
	im.hl(0, T, 0, pal[3])
	im.vl(0, 0, T, mix(pal[3], pal[2], 0.5))
	im.hl(0, T, T - 1, pal[0])
	im.vl(T - 1, 0, T, pal[1])
	return im


# ============================================================================ cây trồng (22×30, gốc y=28)

CW, CH = 22, 30
BASE = 28
LEAF = ["#1e4228", "#2c6230", "#428a38", "#64aa44", "#94cc5a", "#c4e480"]


def leaf(im: Cv, x, y, ang, ln, wd, pal=None, rib=True) -> None:
	"""Lá thuôn: nửa trên sáng, nửa dưới tối, gân giữa."""
	pal = pal or LEAF
	for s10 in range(int(ln * 3) + 1):
		t = s10 / (ln * 3)
		px_ = x + math.cos(ang) * t * ln
		py_ = y + math.sin(ang) * t * ln
		w = wd * math.sin(math.pi * min(1.0, t * 1.05)) if t > 0.05 else 0.4
		nx, ny = -math.sin(ang), math.cos(ang)
		if ny > 0:
			nx, ny = -nx, -ny
		for jj in range(-int(w * 2), int(w * 2) + 1):
			j = jj / 2
			c = pal[4] if j > w * 0.35 else (pal[3] if j > -w * 0.2 else pal[2])
			im.set(px_ + nx * j, py_ + ny * j, c)
		if rib and 0.1 < t < 0.85:
			im.set(px_, py_, pal[5] if wd >= 2 else pal[4])


def round_leaf(im: Cv, cx, cy, r, pal=None, lobes=False) -> None:
	pal = pal or LEAF
	im.ell(cx, cy, r, r * 0.85, pal[2])
	im.ell(cx - r * 0.25, cy - r * 0.25, r * 0.65, r * 0.5, pal[3])
	im.set(cx - r * 0.45, cy - r * 0.45, pal[4])
	im.set(cx, cy, pal[1])
	if lobes:
		im.set(cx + r * 0.9, cy - r * 0.2, (0, 0, 0, 0))
		for k in range(int(r)):
			im.set(cx + k * 0.5, cy + k * 0.3, pal[1])


def mound(im: Cv, cx, w=5) -> None:
	im.ell(cx, BASE - 0.5, w, 2, SOIL[2])
	im.hl(cx - w + 2, cx + w - 1, BASE - 2, SOIL[3])


def seeds(im: Cv, cx) -> None:
	mound(im, cx, 5)
	for dx, dy in [(-3, -1), (0, -2), (3, -1), (1, 0)]:
		im.set(cx + dx, BASE + dy, "#f0e2a8")
		im.set(cx + dx, BASE + dy + 1, "#b8a070")


def sprout(im: Cv, cx, h=4) -> None:
	mound(im, cx, 4)
	for i in range(h):
		im.set(cx, BASE - 1 - i, LEAF[3])
	leaf(im, cx, BASE - h, math.radians(-160), 4, 1.3, rib=False)
	leaf(im, cx, BASE - h, math.radians(-20), 4, 1.3, rib=False)


def stake(im: Cv, cx, top=2) -> None:
	for y in range(top, BASE + 1):
		im.set(cx, y, "#d8b06a" if (y - top) % 7 else "#8a6a3a")
		im.set(cx + 1, y, "#a8844a")
	im.hl(cx - 1, cx + 3, top, "#8a6a3a")


def vine(im: Cv, cx, h, seed, pal=None, leaf_r=3.2, every=5) -> list:
	"""Dây leo quấn cọc: trả về danh sách điểm nách lá."""
	pal = pal or LEAF
	pts = []
	for k in range(h):
		x = cx + int(round(math.sin(k * 0.55 + seed) * 2.4))
		im.set(x, BASE - k, pal[2])
		if k % every == every - 1:
			side = 1 if (k // every) % 2 else -1
			pts.append((x + side * 3, BASE - k))
	for (x, y) in pts:
		round_leaf(im, x, y, leaf_r, pal)
	return pts


def flower(im: Cv, x, y, col="#f6d040", mid="#e89020") -> None:
	for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
		im.set(x + dx, y + dy, col)
	im.set(x, y, mid)


def crop_frames(kind: str) -> Cv:
	frames = []
	cx = CW // 2
	for st in range(5):
		im = Cv(CW, CH)
		if st == 0:
			seeds(im, cx)
		elif st == 1:
			sprout(im, cx, 3 if kind not in ("dua_leo", "kho_qua", "bi_do") else 4)
		elif kind == "rau_muong":
			mound(im, cx, 7)
			n = [0, 0, 5, 8, 11][st]
			ln = [0, 0, 6, 8, 9][st]
			for k in range(n):
				a = math.radians(-90 + (k - (n - 1) / 2) * (150 / max(1, n - 1)))
				sx = cx + math.cos(a) * 2
				# cuống rỗng xanh nhạt + lá mũi tên
				ex, ey = cx + math.cos(a) * ln * 0.55, BASE - 1 + math.sin(a) * ln * 0.55
				im.line(cx, BASE - 1, ex, ey, "#8ac060")
				leaf(im, ex, ey, a, ln * 0.75, 1.6 + st * 0.2)
			if st == 4:
				im.set(cx - 3, BASE - 12, LEAF[5])
				im.set(cx + 4, BASE - 10, LEAF[5])
		elif kind == "cai_ngot":
			mound(im, cx, 6)
			n = [0, 0, 5, 7, 8][st]
			ln = [0, 0, 6, 9, 10][st]
			for k in range(n):
				a = math.radians(-90 + (k - (n - 1) / 2) * (120 / max(1, n - 1)))
				ex, ey = cx + math.cos(a) * 3, BASE - 2 + math.sin(a) * 3
				im.line(cx, BASE - 1, ex, ey, "#e4f0c4")     # cuống trắng xanh
				leaf(im, ex, ey, a, ln * 0.8, 2.4 + st * 0.3, pal=["#1e4a2a", "#2c6a32", "#4a9a3e", "#72ba4e", "#a4d868", "#d8f0a0"])
			if st == 4:
				for (dx, dy) in [(-2, -17), (1, -19), (3, -16)]:
					im.vl(cx + dx, BASE + dy + 1, BASE + dy + 4, "#8ac060")
					flower(im, cx + dx, BASE + dy, "#f8e050", "#e8b030")
		elif kind == "ot":
			mound(im, cx, 5)
			h = [0, 0, 9, 14, 16][st]
			im.vl(cx, BASE - h + 3, BASE, "#6a7a2e")
			im.line(cx, BASE - h // 2, cx - 4, BASE - h + 4, "#6a7a2e")
			im.line(cx, BASE - h // 2 + 1, cx + 4, BASE - h + 5, "#6a7a2e")
			circles = [(cx, BASE - h + 4, 3.5 + st * 0.6), (cx - 4, BASE - h + 7, 3 + st * 0.4),
				(cx + 4, BASE - h + 7, 3 + st * 0.4), (cx, BASE - h + 9, 3 + st * 0.3)]
			foliage(im, circles, LEAF[:5], 31 + st, leafy=0.4)
			if st == 3:
				for dx, dy in [(-4, -10), (3, -12), (0, -7)]:
					im.set(cx + dx, BASE + dy, "#ffffff")
					im.set(cx + dx + 1, BASE + dy, "#e8e8d0")
			if st == 4:
				for (dx, dy, c) in [(-6, -9, "#e0302a"), (5, -11, "#e0302a"), (-2, -13, "#f04a30"), (6, -6, "#3e8a2a"),
						(1, -7, "#e0302a"), (-5, -5, "#f07a30")]:
					im.vl(cx + dx, BASE + dy, BASE + dy + 4, c)
					im.set(cx + dx, BASE + dy, sh(c, 2))
					im.set(cx + dx, BASE + dy - 1, "#4a7a2a")
		elif kind == "bi_do":
			mound(im, cx, 7)
			n = [0, 0, 3, 5, 5][st]
			for k in range(n):
				a = math.radians(-160 + k * (140 / max(1, n - 1)))
				ln = 6 + st
				ex, ey = cx + math.cos(a) * ln, BASE - 2 + math.sin(a) * ln * 0.6
				im.line(cx, BASE - 1, ex, ey, "#5a8a3a")
				round_leaf(im, ex, ey - 1, 2.6 + st * 0.5, lobes=True)
			if st >= 3:
				im.line(cx + 2, BASE - 1, cx + 10, BASE - 3, "#5a8a3a")
				for i in range(3):
					im.set(cx + 10 + i % 2, BASE - 4 - i, "#6aa040")
			if st == 3:
				flower(im, cx + 3, BASE - 12, "#f8c830", "#e88a20")
				flower(im, cx - 5, BASE - 9, "#f8c830", "#e88a20")
			if st == 4:
				p = ramp("#e07a2a", 2, 2)
				im.ell(cx + 2, BASE - 4, 6, 4.3, p[2])
				for dx in (-3, 0, 3, 6):
					im.vl(cx + dx, BASE - 7, BASE - 1, p[1])
				im.ell(cx, BASE - 6, 2.5, 1.5, p[3])
				im.set(cx - 1, BASE - 7, p[4])
				im.box(cx + 2, BASE - 10, cx + 4, BASE - 7, "#5a7a2a")
		else:   # dua_leo / kho_qua: leo cọc tre
			stake(im, cx, 1)
			mound(im, cx, 5)
			h = [0, 0, 11, 21, 25][st]
			pts = vine(im, cx, h, 1.3 if kind == "dua_leo" else 2.1, leaf_r=3.4 if kind == "dua_leo" else 2.6,
				every=5 if kind == "dua_leo" else 4)
			if st == 3:
				for (x, y) in pts[1::2]:
					flower(im, x - 2, y - 3, "#f8e048", "#e8a828")
			if st == 4:
				if kind == "dua_leo":
					for (dx, dy) in [(-6, -10), (4, -15), (3, -6)]:
						im.box(cx + dx, BASE + dy, cx + dx + 3, BASE + dy + 7, "#3e7e32")
						im.vl(cx + dx, BASE + dy + 1, BASE + dy + 6, "#7abc50")
						im.vl(cx + dx + 2, BASE + dy + 1, BASE + dy + 7, "#2a5a26")
						im.set(cx + dx + 1, BASE + dy + 7, "#f0e070")
				else:
					for (dx, dy) in [(-7, -11), (4, -16), (3, -7)]:
						im.ell(cx + dx + 1.5, BASE + dy + 3.5, 2, 4, "#74b44a")
						for k in range(0, 7, 2):
							im.set(cx + dx + 1 + (k % 4) // 2, BASE + dy + k + 1, "#b4e080")
						im.vl(cx + dx + 3, BASE + dy + 2, BASE + dy + 6, "#4a8a36")
		frames.append(outline(im, (36, 40, 30, 255), 0.6))
	return sheet(frames, CW, CH)


# ============================================================================ đồ nghề

def tools() -> dict:
	hoe = Cv(12, 14)
	for i in range(12):
		hoe.set(1 + i * 0.62, 13 - i, "#b07a44")
		hoe.set(2 + i * 0.62, 13 - i, "#7a4e2a")
	hoe.poly([(6, 1), (11, 2), (11, 6), (8, 4)], "#9aa0ac")
	hoe.hl(7, 11, 2, "#d8dce4")
	hoe.set(11, 6, "#6a6e7a")
	can = Cv(14, 12)
	g = ramp("#4a9ad0", 2, 2)
	can.box(2, 4, 10, 12, g[2])
	can.box(2, 4, 4, 12, g[3])
	can.box(8, 4, 10, 12, g[1])
	can.hl(2, 10, 4, g[4])
	can.line(10, 7, 13, 3, g[1])
	can.line(10, 8, 13, 4, g[0])
	can.box(12, 2, 14, 4, g[3])
	for x, y in [(3, 4), (4, 2), (5, 1), (6, 1), (7, 1), (8, 2), (9, 4)]:
		can.set(x, y, g[0])
	bag = Cv(10, 12)
	bag.box(1, 3, 9, 12, "#e8d8a8")
	bag.box(1, 3, 3, 12, "#f6ead0")
	bag.vl(8, 3, 12, "#c4ae7a")
	bag.box(1, 2, 9, 4, "#b8964e")
	bag.hl(2, 8, 1, "#8a6a34")
	bag.box(3, 6, 7, 10, "#5aa048")
	bag.set(4, 7, "#9ad060")
	bag.set(5, 8, "#e04a3a")
	bk = Cv(14, 10)
	bk.poly([(0, 3), (14, 3), (12, 10), (2, 10)], "#c8a060")
	for x in range(1, 14, 3):
		bk.line(x, 4, x - (1 if x < 7 else -1) * 0, 9, "#a07a40")
	bk.hl(1, 13, 6, "#a07a40")
	bk.hl(0, 14, 3, "#e8c890")
	for (cx, cy, c) in [(3, 2, "#72b84a"), (6, 1, "#e0302a"), (9, 2, "#8ac85a"), (11, 1, "#4a8f36")]:
		bk.ell(cx, cy, 2, 1.6, c)
	out = {}
	for n, im in (("hoe", hoe), ("can", can), ("seed_bag", bag), ("basket", bk)):
		out[n] = outline(im, (40, 26, 30, 255), 0.7)
		out[n].im = out[n].im.crop((0, 0, im.w, im.h))
	return out


def main() -> None:
	save(build_bg(), PAGE, "bg", (384, 216))
	save(sheet([soil_tile(f) for f in range(3)], T, T), PAGE, "soil", (66, 22))
	for kind in ["rau_muong", "cai_ngot", "dua_leo", "ot", "bi_do", "kho_qua"]:
		save(crop_frames(kind), PAGE, "crop_" + kind, (110, 30))
	sizes = {"hoe": (12, 14), "can": (14, 12), "seed_bag": (10, 12), "basket": (14, 10)}
	for n, im in tools().items():
		save(im, PAGE, n, sizes[n])
	print("built garden")


if __name__ == "__main__":
	main()
