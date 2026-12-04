"""Trang KÉO VỢT AO TÔM (game/art/minigames/shrimp/) – vẽ lại chi tiết kiểu Stardew Valley.

Cảnh nhìn từ trên xuống (giữ bố cục shrimp_game.gd):
  POND = Rect2(30, 44, 324, 138) → mặt nước x 30..354, y 44..182 (tôm/cá/vợt kẹp trong POND ± 6)
  máy quạt nước: sprite đặt chân ở (318, 70) → chiếm x 300..336, y 46..70
  người chơi đứng ở (192, 212) trên bờ đất phía dưới (y 182..216)

Ghi đè (cùng kích thước / số khung với bản cũ ở tools/art/build_v6_life.py::build_shrimp):
  bg.png       384×216 đục
  aerator.png  72×24   2 khung 36×24 (chân = giữa-dưới)
  shrimp.png   22×7    2 khung 11×7, đầu quay PHẢI (code lật khi bơi sang trái)
  fish.png     30×9    2 khung 15×9 cá rô, đầu quay PHẢI
  net.png      60×30   2 khung 30×30: 0 = vợt trên mặt nước, 1 = chụp xuống (nước bắn)

Chạy:  python tools/art/minigame_hd/build_shrimp.py
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pond_common import (  # noqa: E402
	C, Cv, before_after, comp, dith, disc, h2, mix, new, outline, per, save, sheet, tone, vnoise,
)

PAGE = "shrimp"
W, H = 384, 216
PX0, PY0, PX1, PY1 = 30, 44, 354, 182          # mặt nước
DX0, DY0, DX1 = 21, 33, 363                     # mép ngoài bờ ao (trên / trái / phải)

G = dict(hl="#a9d66a", lt="#8cc352", base="#73ad44", alt="#6ca640", dk="#5a9339", deep="#477b32", sh="#3f6b3a")
DIRT = dict(hl="#dcc08e", lt="#c9a777", base="#b38f63", dk="#93714e", deep="#73563d", wet="#6e5a44")
WATER = dict(edge="#7d9f73", shal="#6a9a74", mid="#578d6d", deep="#4a8066", deeper="#41755f", hi="#93c4a0",
	glint="#c8e8d0", dk="#3a6656")
LEAF = dict(hi="#a8d86c", lt="#7fbd52", base="#5c9e42", dk="#3f7d38", deep="#2c5c31")
WOOD = dict(hi="#c89660", lt="#a8784a", base="#8a5e3c", dk="#6a462e", deep="#4c3224")
THATCH = dict(hi="#e6c27a", lt="#d2a961", base="#b98f4f", dk="#8f6a3c", deep="#634630")


def shadow(cv: Cv, x: int, y: int, amt: float = 0.35, col="#2c4636") -> None:
	c = cv.get(x, y)
	if c[3]:
		cv.set(x, y, mix(c, col, amt))


# ---------------------------------------------------------------------------- mặt đất

def grass(bg: Cv) -> None:
	R = random.Random(3)
	for y in range(H):
		for x in range(W):
			n = vnoise(x, y * 1.4, 9, W, 71) * 0.75 + vnoise(x, y, 3, W, 72) * 0.25
			if n > 0.66:
				c = G["lt"]
			elif n < 0.33:
				c = G["dk"]
			else:
				c = G["base"] if (x * 3 + y * 5) % 11 else G["alt"]
			bg.set(x, y, c)
	for _ in range(420):
		x, y = R.randrange(W), R.randrange(H)
		bg.set(x, y, G["deep"])
		bg.set(x - 1, y - 1, G["hl"])
		bg.set(x + 1, y - 1, G["lt"])
		bg.set(x, y - 2, G["hl"])
	for _ in range(60):
		x, y = R.randrange(W), R.randrange(H)
		c = R.choice(["#f6e05a", "#ffffff", "#f39ac0", "#c9a0ef", "#f6e05a", "#ffffff"])
		bg.set(x, y, c)
		bg.set(x - 1, y, c)
		bg.set(x + 1, y, c)
		bg.set(x, y - 1, c)
		bg.set(x, y, "#f8d040" if c == "#ffffff" else c)
		bg.set(x, y + 1, G["deep"])


def dirt_px(x: int, y: int, seed: int = 5) -> tuple:
	n = vnoise(x, y * 1.6, 6, W, seed)
	if n > 0.7:
		c = DIRT["lt"]
	elif n < 0.3:
		c = DIRT["dk"]
	else:
		c = DIRT["base"]
	if h2(x, y, seed) > 0.975:
		c = DIRT["hl"]
	elif h2(x, y, seed + 1) > 0.98:
		c = DIRT["deep"]
	return C(c)


def round_in(x: int, y: int, x0: int, y0: int, x1: int, y1: int, r: int) -> bool:
	if not (x0 <= x < x1 and y0 <= y < y1):
		return False
	cx = min(max(x, x0 + r), x1 - 1 - r)
	cy = min(max(y, y0 + r), y1 - 1 - r)
	return (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 0.5


def dikes(bg: Cv) -> None:
	# mặt bờ ao + lối đất phía dưới
	for y in range(H):
		for x in range(W):
			inside_dike = round_in(x, y, DX0 + int(per(y, 216, [(0.8, 3, 0.2)])), DY0 + int(per(x, 384, [(0.8, 5, 1.0)])),
				DX1 + int(per(y, 216, [(0.8, 4, 2.0)])), H + 10, 9)
			if not inside_dike:
				continue
			c = dirt_px(x, y)
			bg.set(x, y, c)
	# cỏ lấn mép bờ (ngoài) + dốc bờ ngoài tối hơn bên phải/dưới
	for y in range(H):
		for x in range(W):
			c = bg.get(x, y)
			inside = round_in(x, y, DX0, DY0, DX1, H + 10, 9)
			if inside:
				# mép ngoài: gần cỏ thì có búi cỏ
				near = not round_in(x, y, DX0 + 2, DY0 + 2, DX1 - 2, H + 10, 7)
				if near and h2(x, y, 31) > 0.55:
					bg.set(x, y, G["dk"] if h2(x, y, 32) > 0.5 else G["base"])
	# lối đất người đứng: vệt mòn sáng + dấu chân
	R = random.Random(13)
	for y in range(194, H):
		for x in range(W):
			if abs(x - 192 - per(y, 216, [(6, 1, 0.3)])) < 30 + (y - 194) * 0.8 and h2(x, y, 9) > 0.35:
				bg.set(x, y, mix(bg.get(x, y), DIRT["hl"], 0.35))
	for k in range(9):
		fx = 140 + k * 13 + R.randint(-2, 2)
		fy = 198 + (k % 2) * 6 + R.randint(-1, 1)
		for dy in range(3):
			bg.set(fx, fy + dy, DIRT["dk"])
			bg.set(fx + 1, fy + dy, DIRT["dk"] if dy else DIRT["deep"])
		bg.set(fx, fy + 4, DIRT["dk"])
	# sỏi
	for _ in range(40):
		x, y = R.randrange(DX0, DX1), R.choice([R.randint(34, 42), R.randint(184, 214)])
		bg.set(x, y, "#e4d8c0")
		bg.set(x + 1, y + 1, DIRT["deep"])
	# vệt bánh xe đạp trên bờ trên
	for x in range(60, 300):
		y = 37 + int(round(per(x, 384, [(0.7, 3, 0.4)])))
		if h2(x, 0, 6) > 0.25:
			bg.set(x, y, DIRT["dk"])


def inner_wall(bg: Cv) -> None:
	"""Vách đất bên trong (thấy ở cạnh trên & trái/phải), mép nước ướt."""
	for x in range(PX0 - 3, PX1 + 3):
		for k in range(5):
			y = PY0 - 5 + k
			c = [DIRT["dk"], DIRT["deep"], "#6a5038", "#5c4634", DIRT["wet"]][k]
			if h2(x, y, 4) > 0.82:
				c = tone(c, 1)
			bg.set(x, y, c)
		bg.set(x, PY0 - 6, DIRT["lt"])
	for y in range(PY0 - 4, PY1 + 2):
		for k in range(3):
			bg.set(PX0 - 3 + k, y, [DIRT["dk"], DIRT["deep"], DIRT["wet"]][k])
			bg.set(PX1 + 2 - k, y, [DIRT["deep"], "#5c4634", DIRT["wet"]][k])
		bg.set(PX0 - 4, y, DIRT["lt"])
	# mép dưới: bờ trước, chỉ thấy viền ướt
	for x in range(PX0 - 3, PX1 + 3):
		bg.set(x, PY1, DIRT["wet"])
		bg.set(x, PY1 + 1, DIRT["deep"])
		bg.set(x, PY1 + 2, DIRT["dk"])
		bg.set(x, PY1 + 3, DIRT["lt"] if h2(x, 2, 2) > 0.3 else DIRT["hl"])


# ---------------------------------------------------------------------------- mặt nước

def water(bg: Cv) -> None:
	cols = [WATER["edge"], WATER["shal"], WATER["mid"], WATER["deep"], WATER["deeper"]]
	steps = [0, 2, 7, 18, 34]
	for y in range(PY0, PY1):
		for x in range(PX0, PX1):
			d = min(x - PX0, PX1 - 1 - x, (y - PY0) * 1.2, (PY1 - 1 - y) * 1.6)
			d += (vnoise(x, y * 1.3, 14, W, 81) - 0.5) * 16
			k = 0
			for i, s in enumerate(steps):
				if d >= s:
					k = i
			c = cols[k]
			if k + 1 < len(cols):
				t = (d - steps[k]) / (steps[k + 1] - steps[k])
				if t > 0.7 and dith(x, y, (t - 0.7) / 0.3 * 0.75):
					c = cols[k + 1]
			bg.set(x, y, c)
	# bóng vách bờ trên đổ xuống nước (AO)
	for x in range(PX0, PX1):
		for y in range(PY0, PY0 + 6):
			t = 0.42 * (1 - (y - PY0) / 6)
			if y - PY0 < 3 or dith(x, y, 0.5):
				bg.set(x, y, mix(bg.get(x, y), "#22403a", t))
	for y in range(PY0, PY1):
		for k in range(3):
			bg.set(PX0 + k, y, mix(bg.get(PX0 + k, y), "#22403a", 0.3 - k * 0.1))
	# gợn sóng kiểu Stardew: vệt sáng ngắn + vệt tối bên dưới
	R = random.Random(91)
	for _ in range(70):
		x = R.randrange(PX0 + 4, PX1 - 10)
		y = R.randrange(PY0 + 6, PY1 - 3)
		ln = R.randint(3, 8)
		for i in range(ln):
			if i in (0, ln - 1) and ln > 4:
				bg.set(x + i, y, mix(bg.get(x + i, y), WATER["hi"], 0.35))
			else:
				bg.set(x + i, y, mix(bg.get(x + i, y), WATER["hi"], 0.6))
		bg.hline(x + 1, y + 1, max(1, ln - 2), mix(bg.get(x, y + 1), WATER["dk"], 0.4))
	# lấp lánh
	for _ in range(30):
		x, y = R.randrange(PX0 + 6, PX1 - 6), R.randrange(PY0 + 8, PY1 - 4)
		bg.set(x, y, WATER["glint"])
	# bèo tấm sát bờ
	for _ in range(260):
		side = R.random()
		if side < 0.35:
			x, y = R.randrange(PX0, PX1), PY1 - 1 - int(R.random() ** 2 * 10)
		elif side < 0.6:
			x, y = PX0 + int(R.random() ** 2 * 12), R.randrange(PY0, PY1)
		elif side < 0.8:
			x, y = PX1 - 1 - int(R.random() ** 2 * 10), R.randrange(PY0, PY1)
		else:
			x, y = R.randrange(PX0, PX1), PY0 + 3 + int(R.random() ** 2 * 6)
		bg.set(x, y, R.choice(["#9ccc5c", "#7fb84c", "#b8dc70"]))


def foam_trail(bg: Cv) -> None:
	"""Vệt bọt trắng máy quạt nước đẩy dòng nước vòng quanh ao (ngược chiều kim đồng hồ)."""
	R = random.Random(101)
	cx, cy = 318, 64
	# vùng nước sục sáng quanh máy
	for y in range(cy - 16, cy + 22):
		for x in range(cx - 30, cx + 30):
			if not (PX0 <= x < PX1 and PY0 <= y < PY1):
				continue
			dd = ((x - cx) / 30) ** 2 + ((y - cy) / 18) ** 2
			if dd < 1:
				t = 0.3 * (1 - dd)
				if dith(x, y, min(1.0, (1 - dd) * 1.5)):
					bg.set(x, y, mix(bg.get(x, y), "#a8d4bc", t + 0.1))
	# các vệt bọt cong về bên trái
	for k in range(26):
		a0 = R.uniform(-0.2, 0.9)
		rad = R.uniform(18, 70)
		ln = R.randint(4, 14)
		for s in range(ln):
			a = a0 + s * 0.035
			x = cx - 6 - math.cos(a) * rad * 1.3
			y = cy + 6 + math.sin(a) * rad * 0.55
			if PX0 + 2 <= x < PX1 - 2 and PY0 + 4 <= y < PY1 - 2:
				fade = 1 - (rad - 18) / 60
				bg.set(x, y, mix(bg.get(x, y), "#e8f6ee", 0.3 + 0.5 * fade))
	for _ in range(40):
		a = R.uniform(0, math.pi)
		x = cx + math.cos(a) * R.uniform(18, 26) * -1
		y = cy + 4 + math.sin(a) * R.uniform(4, 12)
		if PY0 + 3 <= y < PY1:
			bg.set(x, y, "#f4fcf6")


def pond_plants(bg: Cv) -> None:
	R = random.Random(111)
	# khóm lục bình (nhìn từ trên: lá tròn bóng xếp chồng + chùm hoa tím)
	for (x, y, n) in [(38, 54, 5), (36, 118, 4), (46, 172, 5), (344, 150, 4), (300, 175, 3)]:
		pts = [(x + R.randint(-6, 6), y + R.randint(-4, 4)) for _ in range(n)]
		for px_, py_ in pts:
			disc(bg, px_ + 1, py_ + 2, 3.5, 2.6, lambda xx, yy, dx, dy: mix(bg.get(xx, yy), "#1e3a30", 0.4))
		for px_, py_ in pts:
			disc(bg, px_, py_, 3.2, 2.6, lambda xx, yy, dx, dy: (
				LEAF["hi"] if dx + dy < -0.8 else (LEAF["dk"] if dx + dy > 0.6 else LEAF["lt"])))
			bg.set(px_, py_, LEAF["base"])
		fx, fy = pts[0]
		for (dx, dy, c) in [(0, -1, "#d2c2f2"), (1, -1, "#b39ae2"), (0, 0, "#b39ae2"), (1, 0, "#8e72c8"),
			(-1, 0, "#d2c2f2"), (0, 1, "#8e72c8"), (0, -2, "#e8dcf8")]:
			bg.set(fx + dx, fy + dy - 2, c)
		bg.set(fx, fy - 2, "#f0d860")
	# lá súng + hoa
	for (x, y, r, flower) in [(72, 172, 6, True), (60, 162, 4, False), (292, 52, 5, False), (250, 174, 4, True),
		(140, 50, 4, False)]:
		disc(bg, x + 1, y + 2, r, r * 0.75, lambda xx, yy, dx, dy: mix(bg.get(xx, yy), "#1e3a30", 0.35))

		def pad(xx, yy, dx, dy, x=x, y=y):
			if 0 <= dx < 0.9 and abs(dy) < 0.22:
				return None
			if dx + dy < -0.7:
				return "#8fcf68"
			if dx + dy > 0.7:
				return "#3e8a40"
			return "#5fae4c"
		disc(bg, x, y, r, r * 0.75, pad)
		bg.line(x, y, x - r + 2, y - 1, "#3e8a40")
		if flower:
			for (dx, dy, c) in [(0, -1, "#fde6ee"), (-1, 0, "#f8c8d8"), (1, 0, "#f0a0b8"), (0, 1, "#e890a8"),
				(0, 0, "#f8e070")]:
				bg.set(x - 2 + dx, y - 1 + dy, c)
	# cọc tre cắm góc ao (cột lưới) – nhìn từ trên: đầu cọc tròn + bóng
	for (x, y) in [(PX0 + 3, PY0 + 4), (PX1 - 4, PY1 - 4), (PX0 + 3, PY1 - 4), (176, PY0 + 3)]:
		bg.set(x + 1, y + 1, "#2a4638")
		bg.set(x + 2, y + 2, "#2a4638")
		bg.set(x, y, "#d8c47a")
		bg.set(x + 1, y, "#a89048")
		bg.set(x, y + 1, "#a89048")
		bg.set(x + 1, y + 1, "#7a6a32")


# ---------------------------------------------------------------------------- đồ vật trên bờ

def hut(bg: Cv) -> None:
	"""Chòi canh góc trái trên: mái lá nhìn 3/4 từ trên, vách phên tre, cửa nhìn ra ao."""
	cv = new(W, H)
	x0, x1 = 3, 41
	# vách trước (phên tre đan) y 24..34
	for y in range(23, 34):
		for x in range(x0 + 2, x1 - 2):
			wv = ((x // 2) + (y // 2)) % 2
			c = "#cdb27a" if wv else "#b0935c"
			if y == 33:
				c = "#7a5e3a"
			cv.set(x, y, c)
	for y in range(23, 34):
		cv.set(x0 + 2, y, WOOD["lt"])
		cv.set(x1 - 3, y, WOOD["dk"])
	# cửa tối + người canh ao chỉ thấy cái võng
	for y in range(25, 34):
		for x in range(17, 27):
			cv.set(x, y, "#3a2a26" if y < 31 else "#4a3428")
	cv.line(18, 28, 26, 30, "#c84a5a")
	cv.line(18, 29, 26, 31, "#a03a4a")
	# mái lá: dốc trước (thấy nhiều) + nóc
	for y in range(2, 25):
		for x in range(x0, x1):
			ry = (y - 2) % 5
			c = THATCH["base"]
			if y <= 4:
				c = THATCH["dk"] if y == 4 else THATCH["base"]
			elif ry == 0:
				c = THATCH["hi"]
			elif ry == 4:
				c = THATCH["dk"] if h2(x, y, 3) > 0.3 else THATCH["deep"]
			elif (x + ry) % 3 == 0:
				c = THATCH["lt"]
			if x in (x0, x1 - 1):
				c = tone(c, -1.2 if x == x1 - 1 else 0.6)
			cv.set(x, y, c)
	for x in range(x0, x1):
		cv.set(x, 2, THATCH["hi"])
		cv.set(x, 3, "#9a7044")
		if x % 6 == 0:
			cv.set(x, 3, "#5a3e2a")
		if h2(x, 1, 7) > 0.4:
			cv.set(x, 25, THATCH["deep"])
	outline(cv, amt=-3.5, mix_t=0.5)
	# bóng chòi đổ xuống phải-dưới
	for y in range(5, 38):
		for x in range(x1, x1 + 5):
			if dith(x, y, 0.75):
				shadow(bg, x, y, 0.4)
	for x in range(x0 + 3, x1 + 4):
		for y in range(34, 37):
			shadow(bg, x, y, 0.3)
	comp(bg, cv)
	# đôi dép trước cửa
	for (fx, c) in [(20, "#3a7ac0"), (24, "#3a7ac0")]:
		bg.rect(fx, 36, 2, 4, c)
		bg.set(fx, 36, "#6aa0e0")
		bg.set(fx + 1, 39, "#2a5a90")


def canal(bg: Cv) -> None:
	"""Mương nước phía trên + cống gỗ dẫn vào ao + bụi dừa nước bờ bên kia."""
	y0, y1 = 9, 21
	for x in range(46, W):
		top = y0 + int(round(per(x, 384, [(0.8, 5, 0.3)])))
		bot = y1 + int(round(per(x, 384, [(0.8, 7, 1.3)])))
		for y in range(top - 2, bot + 2):
			if y < top or y >= bot:
				bg.set(x, y, DIRT["wet"] if y in (top - 1, bot) else DIRT["dk"])
				continue
			t = (y - top) / max(1, bot - top)
			c = "#5e8e86" if t < 0.3 else ("#548580" if t < 0.75 else "#4b7a76")
			if y == top:
				c = "#3e665e"
			bg.set(x, y, c)
		if h2(x, 3, 11) > 0.86:
			yy = top + 3 + int(h2(x, 4, 11) * (bot - top - 5))
			bg.hline(x, yy, 3, "#8cbcb4")
			bg.hline(x + 1, yy + 1, 2, "#3e6a66")
	# đầu mương bo tròn bên trái
	disc(bg, 47, 15, 3, 6, lambda xx, yy, dx, dy: DIRT["dk"] if dx < -0.6 else None)
	# dừa nước bờ trên (lá dài xẻ thuỳ)
	R = random.Random(121)
	for cx in range(58, W, 22):
		cx += R.randint(-4, 4)
		for k in range(6):
			a = math.pi * (0.15 + 0.7 * k / 5) + R.uniform(-0.1, 0.1)
			ln = R.randint(8, 13)
			for s in range(ln):
				x = cx + math.cos(a) * s * 1.2
				y = 7 - math.sin(a) * s * 0.45 + s * s * 0.02
				bg.set(x, y, LEAF["dk"] if s % 2 else LEAF["base"])
				if s > 2 and s % 2 == 0:
					bg.set(x, y + 1, LEAF["lt"])
		bg.set(cx, 7, LEAF["deep"])
	# cống: 2 trụ gỗ + ván phai, nước chảy qua mặt bờ vào ao
	for y in range(21, PY0 - 5):
		for x in range(182, 194):
			t = (y - 21) / (PY0 - 26)
			c = "#5e8e86" if x % 3 else "#6e9e94"
			if h2(x, y, 3) > 0.8:
				c = "#a8d0c4"
			bg.set(x, y, c)
		bg.set(181, y, DIRT["deep"])
		bg.set(194, y, DIRT["deep"])
	gate = new(W, H)
	for (px_, w) in [(178, 4), (194, 4)]:
		for y in range(19, 33):
			for x in range(px_, px_ + w):
				gate.set(x, y, WOOD["lt"] if x == px_ else (WOOD["dk"] if x == px_ + w - 1 else WOOD["base"]))
		gate.hline(px_, 19, w, WOOD["hi"])
	for y in (24, 26, 28):
		for x in range(182, 194):
			gate.set(x, y, WOOD["lt"] if y != 28 else WOOD["base"])
			gate.set(x, y + 1, WOOD["dk"])
	gate.hline(176, 22, 24, "#d8c08a")
	outline(gate, amt=-3.5, mix_t=0.5)
	comp(bg, gate)
	# nước tràn trắng trên vách vào ao
	for x in range(182, 194):
		for y in range(PY0 - 5, PY0 + 4):
			if h2(x, y, 41) > 0.35:
				bg.set(x, y, "#e4f4ee" if h2(x, y, 42) > 0.5 else "#a8d4c4")


def palm_top(bg: Cv, cx: int, cy: int, r: int, seed: int) -> None:
	"""Tán dừa nhìn từ trên: các tàu lá toả tròn + bóng đổ xuống phải-dưới."""
	R = random.Random(seed)
	n = 9
	angs = [2 * math.pi * k / n + R.uniform(-0.15, 0.15) for k in range(n)]
	for a in angs:
		for s in range(r + 2):
			x = cx + 5 + math.cos(a) * s
			y = cy + 4 + math.sin(a) * s * 0.85
			for w in (-1, 0, 1):
				if s > 2 and dith(int(x), int(y) + w, 0.5):
					shadow(bg, x - math.sin(a) * w, y + math.cos(a) * w, 0.38)
	cv = new(W, H)
	for k, a in enumerate(angs):
		ln = r + R.randint(-2, 1)
		for s in range(1, ln):
			x = cx + math.cos(a) * s
			y = cy + math.sin(a) * s * 0.85
			lit = math.cos(a) * -0.6 + math.sin(a) * -0.8 > 0
			cv.set(x, y, "#c8e08a" if s < 3 else (LEAF["hi"] if lit else LEAF["base"]))
			wid = 1 + (1 if 3 < s < ln - 2 else 0)
			for w in range(1, wid + 1):
				for sgn in (-1, 1):
					if (s + w) % 2 == 0 or s < ln - 3:
						px_ = x - math.sin(a) * w * sgn
						py_ = y + math.cos(a) * w * sgn * 0.85
						cv.set(px_, py_, LEAF["lt"] if (lit and sgn < 0) else (LEAF["base"] if sgn < 0 else LEAF["dk"]))
	for dx, dy, c in [(0, 0, "#8a6a3a"), (1, 0, "#6a4a2a"), (0, 1, "#6a4a2a"), (-1, 0, "#a8803e"), (1, 1, "#5e8a2e")]:
		cv.set(cx + dx, cy + dy, c)
	for dx, dy in [(2, 1), (-2, 2), (1, -2)]:
		disc(cv, cx + dx, cy + dy, 1.2, 1.2, lambda xx, yy, ddx, ddy: "#7a9a3a" if ddx + ddy < 0 else "#56762a")
	outline(cv, amt=-3.0, mix_t=0.45)
	comp(bg, cv)


def banana_top(bg: Cv, cx: int, cy: int, seed: int) -> None:
	R = random.Random(seed)
	cv = new(W, H)
	for k in range(7):
		a = 2 * math.pi * k / 7 + R.uniform(-0.2, 0.2)
		ln = R.randint(10, 15)
		for s in range(2, ln):
			wid = math.sin(s / ln * math.pi) * 3.2
			x = cx + math.cos(a) * s
			y = cy + math.sin(a) * s * 0.85
			for w in range(-int(wid), int(wid) + 1):
				if abs(w) > 1 and h2(s, k * 10 + w, 5) > 0.85:
					continue
				c = LEAF["hi"] if w < -1 else (LEAF["lt"] if w <= 0 else (LEAF["base"] if w < 2 else LEAF["dk"]))
				if w == 0:
					c = "#d4e898"
				cv.set(x - math.sin(a) * w, y + math.cos(a) * w * 0.85, c)
	disc(cv, cx, cy, 2, 2, "#8aa65a")
	# bóng
	for y in range(cy - 18, cy + 20):
		for x in range(cx - 18, cx + 22):
			if cv.get(x - 3, y - 3)[3] and dith(x, y, 0.75):
				shadow(bg, x, y, 0.38)
	outline(cv, amt=-3.0, mix_t=0.45)
	comp(bg, cv)


def power_pole(bg: Cv) -> None:
	# cột điện nhỏ (trụ tre/gỗ) bên phải + dây ra máy quạt nước
	px_, py_ = 372, 54
	for k in range(1, 22):
		if dith(px_ + k, py_ + k // 2, 0.75):
			shadow(bg, px_ + 1 + k, py_ + 1 + k // 2, 0.4)
	cv = new(W, H)
	disc(cv, px_, py_, 2.2, 2.2, lambda xx, yy, dx, dy: "#d8d0c0" if dx + dy < -0.3 else "#9a9488")
	cv.set(px_, py_, "#b8b0a2")
	# hộp công tắc
	cv.rect(px_ - 6, py_ + 4, 5, 4, "#e0e0d8")
	cv.hline(px_ - 6, py_ + 4, 5, "#ffffff")
	cv.set(px_ - 4, py_ + 6, "#d84a3a")
	outline(cv, amt=-3.0, mix_t=0.45)
	comp(bg, cv)
	# dây điện: cột → mép bờ → nổi trên mặt nước tới máy (có phao xốp)
	pts = [(px_ - 2, py_ + 2), (360, 58), (352, 60), (336, 62)]
	for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
		n = int(max(abs(x1 - x0), abs(y1 - y0)))
		for i in range(n + 1):
			t = i / max(1, n)
			x = x0 + (x1 - x0) * t
			y = y0 + (y1 - y0) * t + math.sin(t * math.pi) * 1.5
			bg.set(x, y + 1, mix(bg.get(x, y + 1), "#1e3a30", 0.4))
			bg.set(x, y, "#2e2e3a")
	for fx in (344,):
		bg.rect(fx, 59, 3, 3, "#f4f4ec")
		bg.set(fx + 2, 61, "#b8b8b0")


def feed_bags(bg: Cv) -> None:
	cv = new(W, H)
	for (bx, by) in [(366, 96), (374, 104), (364, 108)]:
		for y in range(by, by + 9):
			for x in range(bx, bx + 12):
				c = "#e8e2d0" if (x + y) % 2 else "#dcd4c0"
				if y == by:
					c = "#f8f4ea"
				if x == bx + 11 or y == by + 8:
					c = "#aaa294"
				cv.set(x, y, c)
		cv.rect(bx + 3, by + 3, 6, 3, "#3a7ac0")
		cv.hline(bx + 4, by + 4, 4, "#e0b040")
		cv.set(bx, by, "#c8c0b0")
		cv.set(bx + 11, by, "#c8c0b0")
	outline(cv, amt=-3.0, mix_t=0.45)
	for y in range(96, 122):
		for x in range(362, 384):
			if cv.get(x - 2, y - 2)[3] and not cv.get(x, y)[3]:
				shadow(bg, x, y, 0.38)
	comp(bg, cv)


def bank_props(bg: Cv) -> None:
	cv = new(W, H)
	# giỏ tre đựng tôm (nhìn từ trên: miệng tròn)
	def basket(xx, yy, dx, dy):
		r = dx * dx + dy * dy
		if r > 0.62:
			return "#e0b870" if dx + dy < 0 else "#8e6a3a"
		if r > 0.32:
			return "#b08a4a" if ((xx + yy) // 2) % 2 else "#c89a56"
		return "#3a3024" if dx + dy > -0.4 else "#5a4a34"
	disc(cv, 232, 198, 7, 6, basket)
	cv.set(231, 197, "#c8b898")
	cv.set(233, 199, "#b8a888")
	# xô nhựa xanh + nước
	def bucket(xx, yy, dx, dy):
		r = dx * dx + dy * dy
		if r > 0.6:
			return "#5ab0e0" if dx + dy < 0 else "#2a6aa0"
		return "#4a8a7a" if dx + dy > -0.3 else "#7ab8a8"
	disc(cv, 152, 199, 6, 5, bucket)
	cv.line(146, 198, 158, 197, "#3a3a46")
	# dép lào
	for (fx, fy) in [(118, 204), (123, 206)]:
		cv.rect(fx, fy, 3, 6, "#e8e0d0")
		cv.set(fx + 1, fy + 1, "#d84a3a")
		cv.set(fx + 1, fy + 2, "#d84a3a")
		cv.set(fx, fy, "#ffffff")
	# cuộn dây thừng
	disc(cv, 270, 204, 5, 4, lambda xx, yy, dx, dy: "#d8c08a" if (int((dx * dx + dy * dy) * 6) % 2) else "#a8905a")
	cv.set(270, 204, "#6a5a3a")
	# lu nước + gáo bên trái
	def jar(xx, yy, dx, dy):
		r = dx * dx + dy * dy
		if r < 0.35:
			return "#3e5a5e" if dx + dy > -0.2 else "#5e7e80"
		if r < 0.5:
			return "#7a3e2e"
		return "#c97a4a" if dx + dy < 0 else "#8e4a32"
	disc(cv, 12, 196, 8, 7, jar)
	disc(cv, 23, 204, 3, 2, "#e0b870")
	cv.line(25, 204, 30, 207, "#a87a40")
	outline(cv, amt=-3.5, mix_t=0.45)
	for y in range(186, H):
		for x in range(W):
			if cv.get(x - 2, y - 2)[3] and not cv.get(x, y)[3]:
				shadow(bg, x, y, 0.34, "#4a3428")
	comp(bg, cv)


def bamboo_hedge(bg: Cv) -> None:
	"""Khóm tre nhìn từ trên ở mép trái (x 0..18)."""
	R = random.Random(141)
	for k in range(10):
		cx, cy = R.randint(0, 14), R.randint(64, 160)
		for y in range(cy - 4, cy + 7):
			for x in range(cx - 3, cx + 9):
				if dith(x, y, 0.5):
					shadow(bg, x + 3, y + 3, 0.3)
	cv = new(W, H)
	for k in range(22):
		cx, cy = R.randint(-2, 14), R.randint(62, 162)
		r = R.randint(4, 7)
		disc(cv, cx, cy, r, r * 0.8, lambda xx, yy, dx, dy: (
			"#9ccc68" if dx + dy < -0.7 else ("#4a8640" if dx + dy > 0.5 else ("#6aa84c" if h2(xx, yy, 3) > 0.3 else "#82bc58"))))
	for k in range(70):
		x, y = R.randint(0, 18), R.randint(60, 164)
		if cv.get(x, y)[3]:
			d = R.choice([-2, 2])
			cv.line(x, y, x + d, y + 1, R.choice(["#c8e08a", "#a8d070", "#3e7a38", "#5a9a44"]))
	outline(cv, amt=-2.5, mix_t=0.3)
	comp(bg, cv)


def critters_bg(bg: Cv) -> None:
	"""Ếch ngồi trên lá súng, cỏ lấn mép lối đất."""
	frog = [".g.g.", "ggggg", "gGGGg", ".ggg.", "g...g"]
	for j, row in enumerate(frog):
		for i, ch in enumerate(row):
			if ch != ".":
				bg.set(290 + i, 49 + j, "#5a8a3a" if ch == "g" else "#8ac05a")
	bg.set(291, 49, "#f0e070")
	bg.set(293, 49, "#f0e070")
	R = random.Random(151)
	for _ in range(70):
		x = R.randrange(W)
		y = R.choice([R.randint(211, 215), R.randint(186, 215)])
		if 40 < x < 340 and y < 211:
			continue
		bg.set(x, y, G["deep"])
		bg.set(x - 1, y - 1, G["lt"])
		bg.set(x + 1, y - 1, G["base"])
		bg.set(x, y - 2, G["hl"])


def build_bg() -> Cv:
	bg = new(W, H)
	grass(bg)
	dikes(bg)
	inner_wall(bg)
	water(bg)
	foam_trail(bg)
	pond_plants(bg)
	canal(bg)
	hut(bg)
	palm_top(bg, 120, 26, 13, 7)
	palm_top(bg, 262, 26, 12, 8)
	palm_top(bg, 372, 186, 13, 9)
	bamboo_hedge(bg)
	banana_top(bg, 376, 146, 5)
	power_pole(bg)
	feed_bags(bg)
	bank_props(bg)
	critters_bg(bg)
	bg.im.putalpha(255)
	return bg


# ---------------------------------------------------------------------------- mảnh rời

def build_aerator(f: int) -> Cv:
	im = new(36, 24)
	# bọt trắng dưới hai guồng (không viền)
	R = random.Random(200 + f)
	for y in range(8, 24):
		for x in range(36):
			for (cx, cy, rx, ry) in [(7, 16, 8, 7), (29, 16, 8, 7), (18, 19, 15, 5)]:
				dd = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
				n = h2(x + f * 3, y + f * 5, 17)
				if dd < 0.45 or (dd < 1.0 and n > dd * 0.9):
					a = 235 if dd < 0.4 else (190 if dd < 0.75 else 130)
					c = (236, 248, 244, a) if n > 0.3 else (196, 226, 218, a)
					cur = im.get(x, y)
					if cur[3] < a:
						im.p[x, y] = c
					break
	# phao (2 can nhựa xanh)
	solid = new(36, 24)
	for (fx) in (11, 21):
		for y in range(9, 21):
			for x in range(fx, fx + 4):
				c = "#3a78c0" if x == fx + 1 else ("#5a9ad8" if x == fx else "#2a5a98")
				if y in (9, 20):
					c = "#24508a"
				solid.set(x, y, c)
		solid.hline(fx, 14, 4, "#e8e8e0")
	# khung sắt ngang (trục)
	for x in range(2, 34):
		solid.set(x, 13, "#9aa2a8")
		solid.set(x, 14, "#6a7278")
	# guồng cánh quạt: 3 cánh mỗi bên, đổi chỗ theo khung
	for wx in (3, 25):
		for k in range(3):
			by = 10 + ((k * 4 + f * 2) % 8)
			for x in range(wx, wx + 8):
				solid.set(x, by, "#f0c040" if x < wx + 6 else "#c89020")
				solid.set(x, by + 1, "#b07818")
		solid.vline(wx, 10, 9, "#8a9298")
		solid.vline(wx + 7, 10, 9, "#5a6268")
	# mô tơ + hộp số
	for y in range(3, 12):
		for x in range(13, 23):
			c = "#2e6ab8"
			if y == 3 or x == 13:
				c = "#5a94d8"
			elif x == 22 or y == 11:
				c = "#1e4a8a"
			elif (x - 13) % 2 == 0 and 4 < y < 10:
				c = "#2a5ea4"
			solid.set(x, y, c)
	solid.rect(15, 1, 6, 3, "#b8c0c8")
	solid.hline(15, 1, 6, "#e0e6ea")
	solid.set(20, 3, "#7a8288")
	solid.rect(16, 5, 4, 2, "#e8e4d0")      # tem nhãn
	solid.set(17, 5, "#d84a3a")
	solid.hline(23, 6, 6, "#2e2e3a")        # dây điện ra
	outline(solid, col="#1e2a3a")
	comp(im, solid)
	return im


SHRIMP_ROWS = {
	0: [
		"...........",
		"...........",
		"t.....hhhe.",
		"thhhhhbbbbr",
		"tddddddbbe.",
		"...........",
		"...........",
	],
	1: [
		"...........",
		"...........",
		"......hhhe.",
		"tthhhhbbbbr",
		".ddddddbbe.",
		"...........",
		"...........",
	],
}
SHRIMP_PAL = dict(t="#b8946a", h="#ecdcb8", b="#c9ae84", d="#9a7e5c", e="#1e1e26", r="#f2e6c8")


def build_shrimp(f: int) -> Cv:
	"""Tôm đất nhìn từ trên, đầu quay phải: thân mảnh hơi trong, đuôi xoè, 2 mắt, chuỷ, râu dài."""
	im = new(11, 7)
	for y, row in enumerate(SHRIMP_ROWS[f]):
		for x, ch in enumerate(row):
			if ch != ".":
				im.set(x, y, SHRIMP_PAL[ch])
	im.set(0, 2 if f == 0 else 3, "#d0784a")
	im.set(0, 4 if f == 0 else 3, "#d0784a")
	outline(im, col=(46, 66, 54, 190))
	# râu + chân bơi (không viền)
	for (x, y) in [(10, 1), (9, 0), (10, 5), (9, 6)]:
		im.p[x, y] = (236, 226, 200, 170)
	for x in (3, 5):
		im.p[x, 5] = (200, 176, 140, 150 if (x + f) % 2 else 90)
	return im


def build_perch(f: int) -> Cv:
	im = new(15, 9)
	back, side, belly, fin = C("#4e5a32"), C("#7a7c46"), C("#a6a062"), C("#8e8452")
	# thân nhìn từ trên: hình thoi dài, đầu bên phải
	for x in range(3, 13):
		t = (x - 3) / 9
		half = 2.6 * math.sin(min(1.0, (t * 0.9 + 0.1)) * math.pi) + 0.4
		cy = 4 + (0.8 * math.sin(t * math.pi) * (1 if f else -1) if x < 7 else 0)
		for y in range(int(round(cy - half)), int(round(cy + half)) + 1):
			d = abs(y - cy) / max(0.6, half)
			c = back if d < 0.35 else (side if d < 0.75 else belly)
			im.set(x, y, c)
	# vạch lưng sẫm + đốm
	for x in range(5, 12):
		im.set(x, 4, tone(back, -1))
	im.set(7, 3, "#3e4828")
	im.set(9, 5, "#3e4828")
	# đầu + 2 mắt (nhìn từ trên thấy cả hai)
	im.set(12, 3, "#e8d070")
	im.set(12, 5, "#e8d070")
	im.set(13, 4, side)
	im.set(13, 3, back)
	im.set(13, 5, back)
	im.set(12, 3, "#2a2a20")
	im.set(12, 5, "#2a2a20")
	im.set(14, 4, tone(side, 0.8))
	# vây ngực
	im.set(10, 1, fin)
	im.set(10, 7, fin)
	im.set(9, 1, tone(fin, 0.6))
	im.set(9, 7, tone(fin, -0.6))
	# đuôi vẫy
	if f == 0:
		for (x, y) in [(2, 3), (2, 4), (2, 5), (1, 2), (1, 3), (1, 5), (1, 6), (0, 2), (0, 6)]:
			im.set(x, y, fin)
	else:
		for (x, y) in [(2, 4), (2, 5), (1, 5), (1, 6), (1, 7), (0, 6), (0, 7), (1, 4), (0, 4)]:
			im.set(x, y, fin)
	outline(im, col="#283c2c")
	return im


def build_net(f: int) -> Cv:
	im = new(30, 30)
	cx = cy = 15
	r = 13 if f == 0 else 11
	# bóng vợt / nước dưới lưới tối nhẹ
	for y in range(30):
		for x in range(30):
			dd = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
			if dd < r - 1:
				im.p[x, y] = (40, 70, 60, 40 if f == 0 else 60)
	# mắt lưới
	for y in range(30):
		for x in range(30):
			dd = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
			if dd < r - 1.2 and ((x - y) % 4 == 0 or (x + y) % 4 == 0):
				im.p[x, y] = (236, 232, 214, 120 if f == 0 else 80)
	# vành mây tre (2 tông + chỗ buộc)
	for y in range(30):
		for x in range(30):
			dd = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
			if r - 1.2 <= dd <= r + 0.6:
				ang = math.atan2(y + 0.5 - cy, x + 0.5 - cx)
				lit = math.cos(ang + 2.3) > 0
				c = C("#e8cc84") if lit else C("#a87a3c")
				if dd > r:
					c = C("#6a4a2a")
				if f == 1:
					c = mix(c, "#5e9a86", 0.4)
				im.p[x, y] = c
	for (ax, ay) in [(cx, cy + r), (cx - 1, cy + r)]:
		im.set(ax, ay, "#5a3a22")
	# chỗ buộc cán (phía dưới)
	im.set(cx, cy + r - 1, "#d8c08a")
	im.set(cx - 1, cy + r - 1, "#d8c08a")
	if f == 1:
		# nước bắn tung toé
		for k in range(10):
			a = k * math.pi / 5 + 0.3
			for rr, al in [(13.5, 230), (14.5, 170)]:
				x = cx + math.cos(a) * rr
				y = cy + math.sin(a) * rr
				if 0 <= x < 30 and 0 <= y < 30:
					im.p[int(x), int(y)] = (248, 255, 252, al)
		for (x, y) in [(4, 3), (25, 2), (27, 24), (2, 25), (15, 0), (29, 14), (0, 13)]:
			im.p[x, y] = (230, 248, 244, 200)
		# vòng gợn trong
		for k in range(24):
			a = k * math.pi / 12
			x, y = cx + math.cos(a) * 8, cy + math.sin(a) * 8
			im.p[int(x), int(y)] = (210, 240, 232, 140)
	return im


def main() -> None:
	bg = build_bg()
	save(bg, PAGE, "bg")
	save(sheet([build_aerator(0), build_aerator(1)]), PAGE, "aerator")
	save(sheet([build_shrimp(0), build_shrimp(1)]), PAGE, "shrimp")
	save(sheet([build_perch(0), build_perch(1)]), PAGE, "fish")
	save(sheet([build_net(0), build_net(1)]), PAGE, "net")
	orig = r"D:\GameArt\_plan\minigame_hd\orig\shrimp"
	if os.path.isdir(orig):
		before_after(PAGE, orig, r"D:\GameArt\_plan\minigame_hd\shrimp_before_after.png",
			["aerator", "shrimp", "fish", "net"])
	print("shrimp: xong")


if __name__ == "__main__":
	main()
