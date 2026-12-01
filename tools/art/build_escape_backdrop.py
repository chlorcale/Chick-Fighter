"""Nền mini-game TẨU THOÁT kiểu Stardew Valley (pixel-art lặp ngang liền mạch), dùng chung tiện ích với
build_race_backdrop.py.

Ghi vào game/art/escape/bg/ (y trong ngoặc = toạ độ thế giới của màn tẩu thoát, khung 427×240):
 chặng 1 – hẻm sau xóm lúc xế chiều
  sky_1.png      64×120   trời (y −20..99)
  far_1.png      480×40   rặng tre, dừa xa hai lớp mờ (y 60..99)          parallax 0.1
  garden_1.png   384×62   ruộng xa + vườn cây trái, mương, bờ đất (y 96..157)   parallax 0.3
  yard_1.png     256×32   sân cỏ trước nhà, lối đất mòn (y 150..181)       parallax 0.55
  fence_1.png    256×26   hàng rào tre đan + dâm bụt (chân rào y 181)      parallax 0.8
  path_1.png     256×26   con hẻm đất: vệt bánh xe, sỏi, lá rụng (y 181..206)
  lawn_1.png     256×40   cỏ ven hẻm, hoa dại (y 206..245)
 chặng 2 – kinh rạch lúc hoàng hôn
  sky_2.png      64×120   (y −20..99)
  far_2.png      480×40   rặng cây bờ xa (y 68..107)                       parallax 0.1
  bank_2.png     384×26   bờ bên kia: cỏ, bờ bùn, cỏ lác chân nước (y 104..129)  parallax 0.4
  water_2.png    256×120  mặt kinh: bóng bờ, gợn sóng, đổ màu hoàng hôn (y 128..247)

Chạy:  python tools/art/build_escape_backdrop.py <project_root>
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_race_backdrop import Cv, dith, h2, hx, mix, palm, per, shade, vnoise  # noqa: E402

SKY_TOP = -20


def build_sky(stops) -> Cv:
	h = 120
	cv = Cv(64, h)
	for r in range(h):
		y = SKY_TOP + r
		k = max(i for i, (sy, _) in enumerate(stops) if sy <= y)
		c0 = hx(stops[k][1])
		nxt = stops[k + 1][0] if k + 1 < len(stops) else 999
		c1 = hx(stops[k + 1][1]) if k + 1 < len(stops) else c0
		t = 0.25 if y == nxt - 2 else (0.5 if y == nxt - 1 else 0.0)
		for x in range(64):
			cv.set(x, r, c1 if dith(x, r, t) else c0)
	return cv


SKY_1 = [(-20, "#4f86c9"), (4, "#5e95d1"), (18, "#73a6d8"), (30, "#8db6dc"), (41, "#a9c5dc"), (51, "#c7d3d6"),
	(60, "#e2dccb"), (68, "#f2dfba"), (77, "#f8d9a6")]
SKY_2 = [(-20, "#2c2a5c"), (4, "#3d3474"), (18, "#583f86"), (30, "#7e4c8a"), (41, "#a95b84"), (51, "#d07274"),
	(60, "#ea8f63"), (69, "#f6ad5f"), (78, "#fccb76")]

FAR_1 = dict(h1="#9cb7a4", h1hi="#b0c8b0", h2="#7b9d82", h2hi="#90b393", h2dk="#678a70", roof="#b48a6e")
FAR_2 = dict(h1="#a57a99", h1hi="#b98c9e", h2="#7b5880", h2hi="#94698a", h2dk="#634870", roof="#a76470")


def bamboo_clump(cv: Cv, x: int, base: int, hgt: int, col, hi) -> None:
	for k in range(-3, 4):
		h = hgt - abs(k) * 2
		top_x = x + k * 2
		cv.line(x + k * 0.5, base, top_x, base - h, col)
		# lá rủ ở ngọn
		cv.set(top_x + (1 if k >= 0 else -1), base - h + 1, col)
		cv.set(top_x + (2 if k >= 0 else -2), base - h + 2, col)
	cv.ellipse(x, base - hgt * 0.55, 5, hgt * 0.35, col)
	cv.set(x - 1, base - hgt + 1, hi)


def build_far(pal) -> Cv:
	W, H = 480, 40
	cv = Cv(W, H)
	R = random.Random(5)
	bot = H - 1
	tops = []
	for x in range(W):
		h = int(round(12 + per(x, W, [(2.6, 3, 0.4), (1.6, 8, 1.0), (1.0, 15, 2.3), (0.6, 31, 0.7)])))
		tops.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["h1"])
	for _ in range(70):
		x = R.randrange(W)
		cv.ellipse(x, tops[x] + 1, R.randint(2, 5), R.randint(1, 3), pal["h1"])
	for _ in range(9):
		x = R.randrange(W)
		bamboo_clump(cv, x, tops[x] + 4, R.randint(12, 18), pal["h1"], pal["h1hi"])
	for _ in range(14):
		x = R.randrange(W)
		palm(cv, x, tops[x] + 3, R.randint(9, 15), pal["h1"], pal["h1"], pal["h1hi"], R.uniform(-1.5, 1.5), 4)
	tops2 = []
	for x in range(W):
		h = int(round(6 + per(x, W, [(1.6, 5, 0.9), (1.0, 12, 2.0), (0.7, 25, 1.1)])))
		tops2.append(bot - h)
		for y in range(bot - h, bot + 1):
			cv.set(x, y, pal["h2"])
	for _ in range(90):
		x = R.randrange(W)
		cv.ellipse(x, tops2[x] + 1, R.randint(2, 5), R.randint(2, 3), pal["h2"])
	base = hx(pal["h2"])[:3]
	for x in range(W):
		for y in range(H):
			if cv.get(x, y)[:3] == base and cv.get(x, y - 1)[:3] != base:
				cv.set(x, y, pal["h2hi"])
				break
	for _ in range(10):
		x = R.randrange(W)
		palm(cv, x, tops2[x] + 2, R.randint(12, 19), pal["h2dk"], pal["h2"], pal["h2hi"], R.uniform(-2.5, 2.5), 5)
	# mái nhà ló sau rặng cây
	for sx in range(30, W - 30, 120):
		x = sx + R.randint(0, 50)
		w = R.randint(12, 18)
		y = tops2[x] + 1
		for i in range(3):
			cv.hline(x + i, y - i, w - 2 * i, shade(hx(pal["roof"]), 10 * i - 8))
	# chân rặng cây tối dần
	for x in range(W):
		cv.set(x, bot, pal["h2dk"])
		if h2(x, 1, 3) > 0.5:
			cv.set(x, bot - 1, pal["h2dk"])
	return cv


G = dict(base="#5f9a3a", alt="#578f35", lt="#7fb54a", dk="#467a2d", deep="#36652a", hl="#a2d063", tip="#c4e27a")
DIRT = dict(base="#b8915f", lt="#d2ae78", dk="#94704a", deep="#755636", peb="#d9c6a2")


def grass_px(x, y, W, seed, light=0.0):
	n = vnoise(x, y * 2, 8, W, seed) + light
	if n > 0.68:
		return G["lt"]
	if n < 0.3:
		return G["dk"]
	return G["base"] if (x + y) % 7 else G["alt"]


def tuft(cv, x, y, R):
	cv.set(x, y, G["dk"])
	cv.set(x - 1, y - 1, G["lt"])
	cv.set(x + 1, y - 1, G["lt"])
	cv.set(x, y - 2, G["tip"])


def build_garden() -> Cv:
	"""Ruộng xa (dải lúa) → bờ mương → vườn cỏ. Phía trên là đồng xa nhỏ dần."""
	W, H = 384, 62
	cv = Cv(W, H)
	R = random.Random(17)
	paddy = [("#7fae4e", "#8dbb58", "#6c9a42"), ("#c9b35a", "#d8c36a", "#b09a48"), ("#6aa547", "#79b552", "#5a913d")]
	# 0..21: ruộng xa, các thửa xen màu (mạ xanh, lúa chín vàng), bờ ruộng sáng
	row_y = [0, 4, 9, 15, 22]
	for band in range(4):
		y0, y1 = row_y[band], row_y[band + 1]
		w = 64 + band * 32
		for x in range(W):
			cell = (x + band * 37) // w
			p = paddy[int(h2(cell, band, 7) * 3) % 3]
			for y in range(y0, y1):
				c = p[0]
				if (x + (y - y0) * 2) % (3 + band) == 0:
					c = p[1]
				elif y == y1 - 1:
					c = p[2]
				cv.set(x, y, c)
			# bờ ruộng dọc
			if (x + band * 37) % w == 0:
				cv.vline(x, y0, y1 - y0, "#c8b07c")
		cv.hline(0, y1 - 1, W, "#b59d68") if band < 3 else None
	# bù nhìn + nón lá + cò trên ruộng xa
	for k in range(5):
		x = R.randrange(W)
		y = R.choice([6, 11, 17])
		if k % 2 == 0:
			cv.set(x, y, "#ffffff")
			cv.set(x, y - 1, "#ffffff")
			cv.set(x + 1, y - 2, "#e8e2d0")
		else:
			cv.hline(x - 1, y - 2, 3, "#e9d49a")
			cv.set(x, y - 3, "#e9d49a")
			cv.set(x, y - 1, "#3d5f8c")
	# 22..27: mương nước + bờ
	for x in range(W):
		edge = 22 + int(round(per(x, W, [(0.7, 6, 0.3), (0.5, 15, 1.1)])))
		cv.set(x, edge - 1, "#93a35a")
		for y in range(edge, 27):
			c = "#7fb0b4" if y < edge + 2 else "#679aa3"
			if h2(x, y, 31) > 0.93:
				c = "#c6e3df"
			cv.set(x, y, c)
		cv.set(x, 27, DIRT["dk"])
	for _ in range(14):
		x = R.randrange(W)
		for k in range(3):
			cv.vline(x + k * 2, 21 - k % 2, 3 + k % 2, "#4f8a3a")
	# 28..61: vườn cỏ, luống rau, lối mòn chéo, hàng cau
	for x in range(W):
		for y in range(28, H):
			cv.set(x, y, grass_px(x, y, W, 41, 0.05 * (y - 28) / 33.0))
		cv.set(x, 28, G["hl"] if h2(x, 2, 5) > 0.3 else G["lt"])
	# luống rau: dải đất có hàng rau xanh
	for bx in range(16, W, 128):
		bx += R.randint(0, 40)
		for r in range(3):
			y = 34 + r * 6
			cv.rect(bx, y, 40, 4, DIRT["base"])
			cv.hline(bx, y + 3, 40, DIRT["dk"])
			cv.hline(bx, y, 40, DIRT["lt"])
			for k in range(bx + 2, bx + 38, 4):
				cv.set(k, y, "#5fb043")
				cv.set(k + 1, y, "#7dcc55")
				cv.set(k, y - 1, "#7dcc55")
	# cột cau mảnh (xa) mọc trong vườn
	for _ in range(6):
		x = R.randrange(W)
		base = R.randint(40, 54)
		hgt = R.randint(26, 34)
		for i in range(hgt):
			cv.set(x, base - i, "#a19779" if i % 4 else "#857c62")
		top = base - hgt
		for s in range(1, 6):
			cv.set(x - s, top + s // 2, "#5e9a3c")
			cv.set(x + s, top + s // 2, "#5e9a3c")
			cv.set(x - s, top + s // 2 + 1, "#477b30")
			cv.set(x + s, top + s // 2 + 1, "#477b30")
		cv.rect(x - 1, top + 1, 3, 2, "#3f6e2a")
	for _ in range(60):
		x = R.randrange(W)
		y = R.randint(31, H - 1)
		tuft(cv, x, y, R)
	for _ in range(20):
		x = R.randrange(W)
		y = R.randint(30, H - 2)
		cv.set(x, y, R.choice(["#f6e05a", "#f39ac0", "#ffffff", "#c9a0ef"]))
	return cv


def build_yard() -> Cv:
	W, H = 256, 32
	cv = Cv(W, H)
	R = random.Random(29)
	for x in range(W):
		top = 2 + int(round(per(x, W, [(0.8, 7, 0.4), (0.6, 13, 1.7)])))
		for y in range(max(0, top), H):
			cv.set(x, y, grass_px(x, y, W, 53))
		cv.set(x, top, G["hl"])
		if h2(x, 0, 9) > 0.6:
			ln = 1 + int(h2(x, 1, 9) * 2)
			cv.vline(x, top - ln, ln, G["lt"])
	# lối đất mòn ra hẻm (vạt đất xéo) + đất trống dưới gốc cây
	for k in range(4):
		x0 = k * 64 + R.randint(0, 30)
		for y in range(8, H):
			w = 6 + (y - 8) // 3
			off = (y - 8) // 2
			for x in range(x0 + off, x0 + off + w):
				c = DIRT["base"] if h2(x, y, 3) > 0.2 else DIRT["dk"]
				if x == x0 + off or x == x0 + off + w - 1:
					c = G["dk"]
				cv.set(x, y, c)
	for _ in range(70):
		tuft(cv, R.randrange(W), R.randint(5, H - 1), R)
	for _ in range(14):
		x, y = R.randrange(W), R.randint(4, H - 2)
		cv.set(x, y, R.choice(["#f6e05a", "#ffffff", "#f39ac0"]))
		cv.set(x, y + 1, G["deep"])
	# bóng đổ của hàng rào phía trước
	for x in range(W):
		for y in range(H - 3, H):
			c = cv.get(x, y)
			if c[3]:
				cv.set(x, y, shade(c, -22))
	return cv


BAMBOO = dict(hi="#e8cf8a", base="#c9a55e", dk="#9c7a3e", deep="#6f5530", node="#87673a")


def build_fence() -> Cv:
	"""Hàng rào tre: cọc tre, hai thanh ngang, nan tre đan chéo; vài khóm dâm bụt leo; chân rào cỏ."""
	W, H = 256, 26
	cv = Cv(W, H)
	R = random.Random(37)
	foot = H - 1
	top_rail, low_rail = 8, 18
	# nan đan chéo (sau)
	for s in range(-H, W + H, 6):
		for t in range(0, 17):
			y = 5 + t
			cv.set(s + t, y, BAMBOO["dk"])
			cv.set(s + 17 - t, y, BAMBOO["base"] if t % 3 else BAMBOO["dk"])
	# thanh ngang
	for y in (top_rail, low_rail):
		cv.hline(0, y - 1, W, BAMBOO["hi"])
		cv.hline(0, y, W, BAMBOO["base"])
		cv.hline(0, y + 1, W, BAMBOO["deep"])
		for x in range(0, W, 23):
			cv.set(x, y, BAMBOO["node"])
	# cọc
	for x in range(4, W, 32):
		h = 22 + (x // 32) % 2 * 2
		cv.rect(x, foot - h, 3, h, BAMBOO["base"])
		cv.vline(x, foot - h, h, BAMBOO["hi"])
		cv.vline(x + 2, foot - h, h, BAMBOO["dk"])
		cv.hline(x, foot - h, 3, BAMBOO["deep"])
		for y in range(foot - h + 5, foot, 7):
			cv.hline(x, y, 3, BAMBOO["node"])
		# dây buộc
		for y in (top_rail, low_rail):
			cv.set(x - 1, y, BAMBOO["deep"])
			cv.set(x + 3, y, BAMBOO["deep"])
	# dâm bụt + dây leo
	leaf = ["#3f7d32", "#55963c", "#2f6428"]
	for k in range(6):
		cx = k * 43 + R.randint(0, 20)
		cy = R.randint(8, 16)
		for _ in range(36):
			x = cx + R.randint(-9, 9)
			y = cy + R.randint(-5, 8)
			if abs(x - cx) / 9 + abs(y - cy - 1) / 8 <= 1.15:
				cv.set(x, y, R.choice(leaf))
				cv.set(x + 1, y, R.choice(leaf))
		for _ in range(3 if k % 2 == 0 else 1):
			fx, fy = cx + R.randint(-6, 6), cy + R.randint(-3, 5)
			cv.rect(fx - 1, fy, 3, 1, "#e8443e")
			cv.rect(fx, fy - 1, 1, 3, "#e8443e")
			cv.set(fx, fy, "#ffd35a")
			cv.set(fx + 1, fy + 1, "#b02c30")
	# cỏ chân rào
	for x in range(W):
		ln = 2 + int(h2(x, 4, 11) * 4)
		for y in range(foot - ln, foot + 1):
			cv.set(x, y, G["base"] if y > foot - ln else G["lt"])
		if h2(x, 5, 11) > 0.7:
			cv.set(x, foot - ln - 1, G["tip"])
	return cv


def build_path() -> Cv:
	W, H = 256, 26
	cv = Cv(W, H)
	R = random.Random(43)
	ruts = (8, 17)
	for x in range(W):
		e0 = 1 + int(round(per(x, W, [(0.8, 9, 0.3), (0.5, 21, 1.4)])))
		e1 = H - 2 + int(round(per(x, W, [(0.7, 8, 2.1), (0.5, 17, 0.6)])))
		for y in range(H):
			if y < e0:
				c = G["dk"] if y == e0 - 1 else G["base"]
			elif y > e1:
				c = G["base"] if y > e1 + 1 else G["dk"]
			else:
				n = vnoise(x, y * 2, 6, W, 61)
				c = DIRT["base"]
				if n > 0.66:
					c = DIRT["lt"]
				elif n < 0.3:
					c = DIRT["dk"]
				if y == e0:
					c = DIRT["deep"]
				elif y == e0 + 1:
					c = DIRT["dk"]
				for ry in ruts:
					if y == ry and h2(x, ry, 2) > 0.15:
						c = DIRT["dk"]
					elif y == ry + 1 and h2(x, ry, 3) > 0.3:
						c = DIRT["lt"]
			cv.set(x, y, c)
		if h2(x, 7, 61) > 0.62:
			cv.vline(x, e0 - 2, 2, G["lt"])
		if h2(x, 8, 61) > 0.6:
			cv.set(x, e1 + 1, G["lt"])
	# cỏ giữa hai vệt bánh xe (lưa thưa)
	for x in range(W):
		if vnoise(x, 0, 16, W, 71) > 0.62 and h2(x, 9, 4) > 0.5:
			cv.set(x, 12, G["dk"])
			cv.set(x, 11, G["lt"])
	# sỏi, lá khô, vết chân gà
	for _ in range(46):
		x, y = R.randrange(W), R.randint(4, H - 4)
		cv.set(x, y, DIRT["peb"])
		cv.set(x + 1, y + 1, DIRT["deep"])
	for _ in range(9):
		x, y = R.randrange(W), R.randint(4, H - 5)
		cv.rect(x, y, 3, 2, "#a7a399")
		cv.hline(x, y, 2, "#cfcbbf")
		cv.hline(x, y + 2, 3, DIRT["deep"])
	for _ in range(14):
		x, y = R.randrange(W), R.randint(3, H - 4)
		c = R.choice(["#d98a3a", "#c7a33c", "#a2582c"])
		cv.hline(x, y, 2, c)
		cv.set(x + 1, y + 1, c)
	for _ in range(5):
		x, y = R.randrange(W), R.randint(5, H - 6)
		for k in range(3):
			px = x + k * 4
			cv.set(px, y + (k % 2), DIRT["deep"])
			cv.set(px - 1, y + (k % 2) - 1, DIRT["deep"])
			cv.set(px + 1, y + (k % 2) - 1, DIRT["deep"])
	return cv


def build_lawn() -> Cv:
	W, H = 256, 40
	cv = Cv(W, H)
	R = random.Random(47)
	for x in range(W):
		for y in range(H):
			cv.set(x, y, grass_px(x, y, W, 83, -0.08 * y / H))
	for _ in range(110):
		tuft(cv, R.randrange(W), R.randint(2, H - 1), R)
	for _ in range(22):
		x, y = R.randrange(W), R.randint(2, H - 2)
		c = R.choice(["#f6e05a", "#ffffff", "#f39ac0", "#c9a0ef", "#f6e05a"])
		cv.set(x, y, c)
		cv.set(x - 1, y, c)
		cv.set(x, y - 1, c)
		cv.set(x, y + 1, G["deep"])
	# bờ đá ong + bụi rau má chỗ giáp hẻm
	for x in range(W):
		if h2(x, 0, 13) > 0.85:
			cv.rect(x, 1, 2, 1, "#6b8f3f")
	return cv


def build_bank() -> Cv:
	"""Bờ bên kia: cỏ (y 104..119) → bờ bùn (120..124) → cỏ lác, lục bình chân nước (125..129)."""
	W, H = 384, 26
	cv = Cv(W, H)
	R = random.Random(59)
	gs = dict(base="#58813f", lt="#719a48", dk="#43683a", hl="#8fae55")
	for x in range(W):
		mud = 16 + int(round(per(x, W, [(0.9, 7, 0.5), (0.6, 19, 1.9)])))
		for y in range(H):
			if y < mud:
				n = vnoise(x, y * 2, 8, W, 91)
				c = gs["lt"] if n > 0.66 else (gs["dk"] if n < 0.3 else gs["base"])
				if y == 0:
					c = gs["hl"]
			elif y < H - 2:
				c = "#8a6a4a" if (y - mud) < 2 else "#6e5240"
				if h2(x, y, 7) > 0.88:
					c = "#a9876a"
			else:
				c = None
			cv.set(x, y, c)
		cv.set(x, mud - 1, gs["dk"])
		# cọc tre cắm bờ / bậc dừa
		if x % 96 == 40:
			for k in range(4):
				cv.vline(x + k * 3, mud - 2, 7 + (k % 2), "#6b5137")
				cv.set(x + k * 3, mud - 2, "#9c7b52")
	for _ in range(40):
		x = R.randrange(W)
		y = R.randint(2, 14)
		cv.set(x, y, gs["dk"])
		cv.set(x - 1, y - 1, gs["hl"])
		cv.set(x + 1, y - 1, gs["hl"])
	# cỏ lác chân nước
	for x in range(W):
		if h2(x, 3, 17) > 0.45:
			ln = 3 + int(h2(x, 4, 17) * 6)
			cv.vline(x, H - ln, ln, "#4c7a35" if h2(x, 6, 2) > 0.4 else "#6a9a44")
			cv.set(x, H - ln, "#9cc062")
	# khóm lục bình
	for _ in range(6):
		x = R.randrange(W)
		for k in range(-4, 5):
			cv.vline(x + k, H - 4 + abs(k) // 2, 3, "#3e7a3c")
		cv.ellipse(x, H - 4, 5, 2, "#58a04a")
		cv.set(x, H - 7, "#c79ce8")
		cv.set(x + 1, H - 7, "#a77fd2")
		cv.set(x, H - 8, "#c79ce8")
	return cv


def build_water() -> Cv:
	W, H = 256, 120
	cv = Cv(W, H)
	R = random.Random(67)
	stops = [(0, "#6a5580"), (8, "#8e6a8c"), (18, "#a87a8c"), (34, "#8f7390"), (60, "#6c6588"), (90, "#565a7c")]
	for y in range(H):
		k = max(i for i, (sy, _) in enumerate(stops) if sy <= y)
		c0 = hx(stops[k][1])
		if k + 1 < len(stops):
			t = (y - stops[k][0]) / (stops[k + 1][0] - stops[k][0])
			c1 = hx(stops[k + 1][1])
		else:
			t, c1 = 0.0, c0
		tt = round(t * 4) / 4.0
		for x in range(W):
			cv.set(x, y, c1 if dith(x, y, tt) else c0)
	# bóng bờ bên kia in xuống nước (tối, mép dưới lởm chởm, gợn ngang)
	for x in range(W):
		ln = 5 + int(round(1.6 + per(x, W, [(1.4, 8, 0.4), (1.0, 19, 1.5)])))
		for y in range(ln):
			if y >= ln - 2 and h2(x, y, 5) > 0.55:
				continue
			cv.set(x, y, "#3c3558" if y < ln - 2 else "#4a3f66")
	# gợn sóng ngắn ở xa, dài ở gần; vệt sáng màu trời + bóng tối bên dưới
	for _ in range(220):
		y = int(4 + (H - 6) * R.random() ** 0.9)
		ln = 2 + y // 12 + R.randint(0, 3)
		x = R.randrange(W)
		cv.hline(x, y, ln, "#b78a9c" if y < 40 else "#8f7c9e")
		cv.hline(x + 1, y + 1, max(1, ln - 1), "#4c4470")
	for _ in range(50):
		y = R.randint(6, H - 2)
		x = R.randrange(W)
		cv.hline(x, y, R.randint(1, 2), "#f4c6a0" if y < 50 else "#c7b4d4")
	return cv


def main() -> None:
	root = sys.argv[1] if len(sys.argv) > 1 else "."
	out = os.path.join(root, "game", "art", "escape", "bg")
	os.makedirs(out, exist_ok=True)
	build_sky(SKY_1).save(os.path.join(out, "sky_1.png"))
	build_sky(SKY_2).save(os.path.join(out, "sky_2.png"))
	build_far(FAR_1).save(os.path.join(out, "far_1.png"))
	build_far(FAR_2).save(os.path.join(out, "far_2.png"))
	build_garden().save(os.path.join(out, "garden_1.png"))
	build_yard().save(os.path.join(out, "yard_1.png"))
	build_fence().save(os.path.join(out, "fence_1.png"))
	build_path().save(os.path.join(out, "path_1.png"))
	build_lawn().save(os.path.join(out, "lawn_1.png"))
	build_bank().save(os.path.join(out, "bank_2.png"))
	build_water().save(os.path.join(out, "water_2.png"))
	print("wrote", out)


if __name__ == "__main__":
	main()
