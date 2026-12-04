"""Trang CÀO MUỐI – ruộng muối Bạc Liêu (game/art/minigames/salt/) vẽ lại kiểu Stardew Valley.

Giữ nguyên kích thước / số khung / chân (salt_game.gd):
  bg.png        384×216  trưa nắng gắt: trời, biển xa có tua-bin gió, rặng bần/phi lao, các ô muối xa theo phối cảnh
                         (ô trắng, ô nước chạt soi trời, đống muối, kho muối mái lá, gàu sòng), bờ đê đặt đống muối
                         (y 100..112, đống mọc ở x 120..250 chân y 104), mương nước chạt y≈113..125, ba ô muối trước
                         mặt (tâm x 86/192/298, lòng ô y≈141..186), bờ đất người chơi đứng (y 200)
  crystals.png  96×44    lớp hột muối dày phủ một ô (chân ở PAN_X, 184; mờ dần khi cào)
  heap.png      24×16    đống muối trắng
  mill.png      2×30×44  cối xay gió bơm nước (chân x 46, y 70), khung 1 quay 45°
  rake.png      26×30    cây cào muối (cán đứng, bàn cào ngang ở đáy)
  worker.png    2×24×44  diêm dân đứng cầm cào / cúi đẩy cào

Chạy:  python tools/art/minigame_hd/build_salt.py
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fsv_common import (  # noqa: E402
	CLOUD_COOL, H, W, C, Cv, Spr, clamp, cloud, dith, h2, mix, per, palm_far,
	person_bend, person_stand, save, sel_outline, shade, sheet, sky_band, vnoise,
)
from PIL import Image  # noqa: E402

PAGE = "salt"
PAN_X = [86, 192, 298]
PAN_Y = (140, 188)        # vành ô trước mặt (lòng ô 142..186)
CHANNEL = (113, 126)      # mương nước chạt
DYKE = (99, 113)          # bờ đê đặt đống muối
SEA = (50, 58)
FAR_TOP = 64

SKY = [(0, "#4f9ae0"), (10, "#64aae6"), (20, "#7fbcea"), (29, "#9bcdee"), (37, "#b8dcf0"), (44, "#d2e8f0"),
	(49, "#e8f2ee")]

EARTH = dict(deep="#5a4030", dk="#7a5a40", base="#9a7a56", mid="#ad8c64", lt="#c4a67a", hl="#dcc398",
	crack="#7e6048", salt="#e6e2d6")
SALT = dict(white="#f8fafa", base="#e8eef0", mid="#d4e0e6", sh="#b4c4d4", deep="#97a8c0", glint="#ffffff",
	warm="#fff8e4")
BRINE = dict(deep="#7fa6b8", mid="#9cc0cc", lt="#b8d6de", sky="#cfe6ea", hi="#f0fafa", green="#8fb4a8")


# ---------------------------------------------------------------------------- nền xa

def turbine(cv: Cv, x, base, h, ang):
	"""Tua-bin gió điện Bạc Liêu ngoài biển (rất xa, nhạt)."""
	col, dk = C("#eef4f6"), C("#b8c8d4")
	cv.vline(x, base - h, h + 1, col)
	cv.vline(x + 1, base - h + 2, h - 1, dk)
	hub = (x, base - h)
	for k in range(3):
		a = ang + k * 2 * math.pi / 3
		cv.line(hub[0], hub[1], hub[0] + math.cos(a) * 6, hub[1] + math.sin(a) * 6, col)
	cv.set(hub[0], hub[1], "#c8d4dc")


def casuarina(cv: Cv, x, base, h, col, hi):
	"""Phi lao/bần xa: tán nhọn rủ."""
	for i in range(h):
		w = int((i / h) * 3.2) + 1
		y = base - h + i
		for j in range(-w, w + 1):
			if h2(x + j, y, 4) > 0.2:
				cv.set(x + j, y, hi if j < 0 and i < h * 0.7 else col)


def far_heap(cv: Cv, cx, foot, w, h):
	for y in range(foot - h, foot + 1):
		t = (y - (foot - h)) / max(1, h)
		half = max(0.5, w / 2 * t)
		for x in range(int(cx - half), int(cx + half) + 1):
			c = SALT["white"] if x < cx else SALT["sh"]
			if y == foot:
				c = SALT["deep"]
			cv.set(x, y, c)


def shed(cv: Cv, x, foot, w):
	"""Kho muối mái lá dừa nước, vách tre, cửa tối."""
	hh = 7
	cv.rect(x, foot - hh, w, hh + 1, "#b8955e")
	for xx in range(x, x + w, 3):
		cv.vline(xx, foot - hh, hh + 1, "#9a7a4a")
	cv.vline(x + w - 1, foot - hh, hh + 1, "#7a5a3a")
	cv.rect(x + w // 2 - 2, foot - 5, 5, 6, "#3a2a2a")
	cv.rect(x + 3, foot - 5, 4, 3, "#4a3a32")
	for i in range(8):
		y = foot - hh - 1 - i
		l = x - 3 + i
		r = x + w + 2 - i
		c = "#7a6a40" if i == 0 else ("#d8c48a" if i % 2 else "#bca46a")
		cv.hline(l, y, r - l + 1, c)
	for i in range(0, w + 6, 2):
		cv.set(x - 3 + i, foot - hh - 1, "#5e5030")
	cv.hline(x - 1, foot + 1, w + 4, (60, 50, 40, 110))
	# bao muối xếp trước kho
	for k in range(4):
		bx = x + w + 2 + (k % 2) * 4
		by = foot - (k // 2) * 2
		cv.rect(bx, by - 2, 4, 2, "#f0ece0")
		cv.set(bx + 3, by - 1, "#c4c0b4")


def gau_song(cv: Cv, x, foot):
	"""Gàu sòng treo trên chạc ba cọc tre (tát nước chạt)."""
	top = (x, foot - 20)
	cv.line(x - 7, foot, top[0], top[1], "#8a6a44")
	cv.line(x + 7, foot, top[0], top[1], "#a88454")
	cv.line(x + 1, foot - 2, top[0], top[1], "#7a5a3a")
	cv.set(top[0], top[1] - 1, "#c4a070")
	cv.set(top[0] - 1, top[1] - 2, "#c4a070")
	cv.line(x, foot - 19, x - 4, foot - 8, "#d8c8a0")
	cv.line(x - 9, foot - 6, x + 4, foot - 10, "#a8743e")         # cán gàu
	for i in range(5):
		cv.hline(x - 11 + i // 2, foot - 7 + i, 5 - i // 2, "#8a5a32" if i else "#c48d52")


# ---------------------------------------------------------------------------- ô muối

def crust_px(x, y, seed):
	"""Mặt ô muối đang kết tinh: nước chạt soi trời xen mảng muối trắng có vết nứt đa giác."""
	n = vnoise(x * 0.9, y * 1.8, 14, W, seed)
	cell = vnoise(x * 2.0, y * 3.6, 6, W, seed + 7)
	if n > 0.5:
		c = SALT["base"] if cell > 0.42 else SALT["mid"]
		if abs(cell - 0.5) < 0.035:
			c = SALT["sh"]                     # vết nứt mảng muối
		if n > 0.66 and cell > 0.6:
			c = SALT["white"]
		return c
	if n > 0.44:
		return BRINE["sky"] if (x + y) % 2 else SALT["mid"]
	return BRINE["lt"] if n > 0.3 else BRINE["mid"]


def pan(cv: Cv, x0, y0, x1, y1, seed, R, far=False):
	"""Một ô muối có vành đất: mép trên in bóng, lòng ô kết tinh, mép dưới gờ sáng."""
	for y in range(y0, y1):
		for x in range(x0, x1):
			c = crust_px(x, y, seed)
			if y == y0:
				c = EARTH["deep"]
			elif y == y0 + 1 and not far:
				c = mix(C(c), C(EARTH["deep"]), 0.45)
			cv.set(x, y, c)
	if far:
		return
	# lấp lánh
	for _ in range((x1 - x0) * (y1 - y0) // 160):
		x = R.randint(x0 + 2, x1 - 3)
		y = R.randint(y0 + 3, y1 - 2)
		if crust_px(x, y, seed) in (SALT["base"], SALT["white"]):
			cv.set(x, y, SALT["glint"])
			if R.random() < 0.4:
				cv.set(x - 1, y, SALT["warm"])
				cv.set(x + 1, y, SALT["warm"])
	# vệt nước chạt gợn ánh trời
	for _ in range(6):
		x = R.randint(x0 + 4, x1 - 12)
		y = R.randint(y0 + 6, y1 - 4)
		if crust_px(x, y, seed) not in (SALT["base"], SALT["white"], SALT["mid"], SALT["sh"]):
			cv.hline(x, y, R.randint(3, 7), BRINE["hi"])


def earth_px(x, y, seed):
	"""Đất bờ nện khô: mảng lớn sáng/tối nhẹ, vết nứt chân chim thưa, sỏi hiếm."""
	n = vnoise(x * 0.5, y * 1.2, 24, W, seed)
	c = EARTH["mid"] if n > 0.4 else EARTH["base"]
	if n > 0.7:
		c = EARTH["lt"]
	cr = vnoise(x * 1.6, y * 3.0, 8, W, seed + 3)
	if abs(cr - 0.5) < 0.018:
		c = EARTH["crack"]
	g = h2(x, y, seed)
	if g > 0.992:
		c = EARTH["hl"]
	elif g < 0.006:
		c = EARTH["dk"]
	return c


# ---------------------------------------------------------------------------- nền

def build_bg() -> Image.Image:
	cv = Cv(W, H, wrap=False)
	R = random.Random(21)
	sky_band(cv, SKY, 0, SEA[0] + 1)
	cloud(cv, 30, 14, [(8, 8, 5), (17, 5, 7), (27, 6, 6), (36, 9, 5)], CLOUD_COOL, 12)
	cloud(cv, 150, 6, [(10, 11, 7), (22, 7, 9), (35, 6, 9), (48, 9, 8), (58, 12, 6), (30, 12, 8)], CLOUD_COOL, 16)
	cloud(cv, 300, 22, [(7, 7, 5), (15, 5, 6), (24, 7, 5)], CLOUD_COOL, 10)
	# biển xa + tua-bin gió
	for y in range(SEA[0], SEA[1] + 1):
		t = (y - SEA[0]) / (SEA[1] - SEA[0])
		for x in range(W):
			c = C("#7fb8d2") if dith(x, y, clamp(t * 1.5)) else C("#a6d0e0")
			if t > 0.6:
				c = C("#6aa6c4") if dith(x, y, (t - 0.6) * 2.5) else C("#7fb8d2")
			cv.set(x, y, c)
	for _ in range(30):
		cv.hline(R.randrange(W), R.randint(SEA[0] + 2, SEA[1]), R.randint(1, 3), "#e8f6f8")
	for (x, h, a) in [(206, 16, 0.3), (232, 14, 1.2), (256, 15, 0.7), (279, 13, 1.9), (300, 12, 0.1)]:
		turbine(cv, x, SEA[0] + 4, h, a)
	cv.hline(118, SEA[0] + 3, 6, "#6a5a4a")         # thuyền xa
	cv.set(120, SEA[0] + 2, "#d8d0c0")
	# dải rừng bần / phi lao ven biển
	for x in range(W):
		hh = int(round(3 + per(x, W, [(1.4, 7, 0.4), (1.0, 17, 2.0), (0.6, 37, 1.0)])))
		for y in range(SEA[1] + 1 - hh, FAR_TOP + 1):
			cv.set(x, y, "#5f8a66" if y < SEA[1] + 2 else "#557e5c")
		cv.set(x, SEA[1] + 1 - hh, "#7aa47a")
	for _ in range(22):
		x = R.randrange(W)
		casuarina(cv, x, FAR_TOP - 3, R.randint(7, 13), "#4f7a58", "#6e9a70")
	for (x, h) in [(10, 14), (176, 12), (344, 15), (372, 11)]:
		palm_far(cv, x, FAR_TOP - 2, h, "#6a7a62", "#5a7e5c", "#7aa47a", 0.6, 5)
	draw_far_pans(cv, R)
	draw_dyke(cv, R)
	draw_channel(cv, R)
	draw_near(cv, R)
	im = cv.im
	assert im.getextrema()[3][0] == 255, "bg phải đục hoàn toàn"
	return im


VP = (196.0, -260.0)


def px_at(xb, y, yb=99.0):
	return VP[0] + (xb - VP[0]) * (y - VP[1]) / (yb - VP[1])


def draw_far_pans(cv: Cv, R):
	"""Ô muối xa: lưới ô ngăn bằng bờ ngang + bờ dọc (gần như song song, hội tụ nhẹ); ô trắng / ô nước chạt soi
	trời / ô đất phơi; đống muối nhỏ xếp hàng trên bờ ngang; kho muối; gàu sòng."""
	rows = [(FAR_TOP, 70), (70, 77), (77, 85), (85, 93), (93, DYKE[0])]
	cols = [-40, 30, 98, 166, 232, 300, 366, 430]
	kinds_tbl = {}
	for ri, (ya, yb) in enumerate(rows):
		for y in range(ya, yb):
			for x in range(W):
				ci = 0
				for i in range(len(cols) - 1):
					if px_at(cols[i], y) <= x < px_at(cols[i + 1], y):
						ci = i
				kind = int(h2(ci, ri, 78) * 4)
				kinds_tbl[(ri, ci)] = kind
				t = (y - ya) / max(1, yb - ya - 1)
				if kind in (0, 3):
					c = crust_px(x, y, 90)
				elif kind == 1:
					c = BRINE["sky"] if dith(x, y, clamp(t * 1.3)) else BRINE["lt"]
					if h2(x, y, 3) > 0.97:
						c = BRINE["hi"]
				else:
					c = "#c8b496" if h2(x, y, 5) > 0.3 else "#bca484"       # ô đất phơi chờ nước
				cv.set(x, y, c)
		for x in range(W):
			cv.set(x, ya, EARTH["deep"] if ri else EARTH["dk"])        # bóng bờ trên
			if ri < len(rows) - 1:
				cv.set(x, yb - 1, EARTH["lt"])
	for xb in cols:
		for y in range(FAR_TOP, DYKE[0]):
			x = px_at(xb, y)
			cv.set(x, y, EARTH["lt"])
			cv.set(x + 1, y, EARTH["dk"] if y > 76 else EARTH["base"])
	# đống muối nhỏ trên bờ ngang
	for ri, ((ya, yb), sz) in enumerate(zip(rows[1:], (2, 2, 3, 4))):
		for k in range(10):
			x = 14 + k * 38 + (ya * 7) % 19
			if 140 <= x <= 196 and ya < 84:
				continue
			if h2(k, ri, 5) < 0.35:
				continue
			far_heap(cv, x, ya, sz * 2, sz + 1)
	shed(cv, 146, 83, 30)
	gau_song(cv, 112, 92)
	gau_song(cv, 372, 97)


def draw_dyke(cv: Cv, R):
	y0, y1 = DYKE
	for y in range(y0, y1):
		for x in range(W):
			c = earth_px(x, y, 31)
			if y == y0:
				c = EARTH["hl"]
			elif y == y0 + 1:
				c = EARTH["lt"]
			elif y >= y1 - 3:
				c = EARTH["dk"] if y < y1 - 1 else EARTH["deep"]
			elif y == y0 + 5 and (x // 5) % 4 != 0:
				c = EARTH["mid"]               # vệt lối đi
			cv.set(x, y, c)
	# cỏ lác lơ thơ, muối rơi vãi, thúng, xe cút kít
	for x in range(W):
		if h2(x, 2, 32) > 0.82:
			cv.vline(x, y0 - 2, 2, "#8aa45a")
			cv.set(x, y0 - 3, "#b4c87a")
	for _ in range(40):
		x = R.randrange(W)
		cv.set(x, R.randint(y0 + 2, y1 - 4), SALT["base"])
	baskets(cv, 64, 104)
	barrow(cv, 300, 106)
	sacks(cv, 352, 106)


def baskets(cv: Cv, x, foot):
	for k, (dx, dy) in enumerate([(0, 0), (11, 1), (5, -4)]):
		bx, by = x + dx, foot + dy
		cv.ellipse(bx + 1, by + 1, 6, 1.5, (60, 40, 30, 100))
		for yy in range(by - 5, by + 1):
			half = 5 - (by - yy) // 3
			for xx in range(bx - half, bx + half + 1):
				c = "#c9a060" if (xx + yy * 2) % 4 else "#a88048"
				if xx > bx + half - 2:
					c = "#8e6a3a"
				cv.set(xx, yy, c)
		cv.hline(bx - 5, by - 6, 11, "#e8c890")
		cv.hline(bx - 4, by - 7, 9, SALT["white"])
		cv.hline(bx - 2, by - 8, 5, SALT["base"])


def barrow(cv: Cv, x, foot):
	"""Xe cút kít gỗ chở muối."""
	cv.ellipse(x + 6, foot + 1, 11, 1.5, (60, 40, 30, 100))
	cv.ellipse(x + 13, foot - 3, 3, 3, "#5e4430")
	cv.ellipse(x + 13, foot - 3, 1.4, 1.4, "#8a6a44")
	cv.rect(x, foot - 9, 13, 5, "#a8743e")
	cv.hline(x, foot - 9, 13, "#c48d52")
	cv.hline(x, foot - 5, 13, "#6b4224")
	cv.hline(x + 1, foot - 10, 11, SALT["white"])
	cv.hline(x + 3, foot - 11, 7, SALT["base"])
	cv.line(x, foot - 6, x - 7, foot - 9, "#8a5a32")
	cv.line(x + 2, foot - 5, x + 1, foot, "#6b4224")


def sacks(cv: Cv, x, foot):
	for k, (dx, dy) in enumerate([(0, 0), (8, 0), (16, 0), (4, -4), (12, -4), (8, -8)]):
		bx, by = x + dx, foot + dy
		cv.rect(bx, by - 4, 8, 4, "#ece8dc")
		cv.hline(bx, by - 4, 8, "#fbf8f0")
		cv.vline(bx + 7, by - 4, 4, "#c0bcae")
		cv.hline(bx, by - 1, 8, "#c8c4b6")
		cv.set(bx + 3, by - 3, "#4a6aa8")
		cv.set(bx + 4, by - 3, "#c84a3a")
	cv.hline(x, foot + 1, 25, (60, 40, 30, 100))


def draw_channel(cv: Cv, R):
	"""Mương dẫn nước chạt: bờ trên đổ bóng, nước xanh ngả lục soi trời, gợn sáng."""
	y0, y1 = CHANNEL
	for y in range(y0, y1):
		t = (y - y0) / (y1 - y0 - 1)
		for x in range(W):
			if y == y0:
				c = C(EARTH["deep"])
			elif t < 0.3:
				c = C(BRINE["green"]) if dith(x, y, t / 0.3) else C(BRINE["deep"])
			elif t < 0.75:
				c = C(BRINE["mid"]) if dith(x, y, clamp((t - 0.3) * 2.2 - 0.5)) else C(BRINE["green"])
				c = C(BRINE["mid"])
			else:
				c = C(BRINE["lt"]) if dith(x, y, (t - 0.75) * 4) else C(BRINE["mid"])
			cv.set(x, y, c)
	for _ in range(46):
		y = R.randint(y0 + 2, y1 - 2)
		x = R.randrange(W)
		ln = R.randint(2, 7)
		cv.hline(x, y, ln, BRINE["sky"] if y > y0 + 4 else BRINE["lt"])
		cv.hline(x + 1, y + 1, max(1, ln - 2), BRINE["deep"])
	for _ in range(16):
		cv.set(R.randrange(W), R.randint(y0 + 3, y1 - 2), BRINE["hi"])
	# cống ván gỗ dẫn nước vào từng ô
	for cx in PAN_X:
		gx = cx - 4
		cv.rect(gx, y1 - 1, 9, 3, "#8a5a32")
		cv.hline(gx, y1 - 1, 9, "#c48d52")
		cv.vline(gx, y1 - 4, 6, "#6b4224")
		cv.vline(gx + 8, y1 - 4, 6, "#6b4224")
		cv.set(gx, y1 - 5, "#a8743e")
		cv.set(gx + 8, y1 - 5, "#a8743e")


def draw_near(cv: Cv, R):
	y_ch = CHANNEL[1]
	py0, py1 = PAN_Y
	# bờ giữa mương và ô + bờ dưới + bờ ngăn ô
	for y in range(y_ch, H):
		for x in range(W):
			cv.set(x, y, earth_px(x, y, 41))
	for x in range(W):
		cv.set(x, y_ch, EARTH["hl"])
		cv.set(x, y_ch + 1, EARTH["lt"])
	# ba ô muối
	for i, cx in enumerate(PAN_X):
		x0, x1 = cx - 47, cx + 47
		# vành ô: mặt bờ trên sáng, vách trong tối
		for x in range(x0 - 2, x1 + 2):
			cv.set(x, py0 - 2, EARTH["hl"])
			cv.set(x, py0 - 1, EARTH["lt"])
		pan(cv, x0, py0, x1, py1 - 2, 100 + i * 13, R)
		for y in range(py0, py1 - 1):
			cv.set(x0, y, EARTH["deep"])       # vách trái trong bóng
			cv.set(x0 + 1, y, mix(cv.get(x0 + 1, y), C(EARTH["deep"]), 0.4))
			cv.set(x1 - 1, y, EARTH["lt"])     # vách phải đón nắng
		for x in range(x0, x1):
			cv.set(x, py1 - 2, EARTH["lt"])    # gờ trước ô bắt nắng
			cv.set(x, py1 - 1, EARTH["hl"])
			cv.set(x, py1, EARTH["mid"])
			if h2(x, 1, 7) > 0.6:
				cv.set(x, py1 + 1, EARTH["dk"])
	# bờ ngăn giữa các ô: mặt bờ đất, muối rơi
	for bx in (PAN_X[0] + 47, PAN_X[1] + 47):
		for y in range(py0 - 2, py1):
			for x in range(bx, bx + 11):
				c = earth_px(x, y, 43)
				if x == bx + 10:
					c = EARTH["dk"]
				cv.set(x, y, c)
	# vệt chân, muối rơi trên bờ dưới
	for _ in range(22):
		x = R.randrange(W)
		y = R.randint(py1 + 2, H - 2)
		cv.set(x, y, SALT["base"] if R.random() < 0.7 else SALT["white"])
	for k in range(14):
		x = 30 + k * 24 + (k % 2) * 5
		y = 204 + (k % 3) * 3
		cv.set(x, y, EARTH["dk"])
		cv.set(x + 1, y, EARTH["dk"])
		cv.set(x, y - 1, EARTH["deep"])
	# mép trái/phải ngoài ô: thúng muối, đòn gánh, xô gỗ
	basket_big(cv, 18, 168)
	cv.line(4, 186, 34, 178, "#a8743e")       # đòn gánh dựng nghiêng
	cv.line(5, 187, 35, 179, "#6b4224")
	bucket(cv, 362, 170)
	basket_big(cv, 368, 210)
	basket_big(cv, 18, 212)
	# cỏ lác ở hai góc dưới
	for (x0, x1) in [(0, 10), (372, 384)]:
		for x in range(x0, x1):
			hgt = int(2 + 4 * h2(x, 0, 18))
			for j in range(hgt):
				cv.set(x, H - 1 - j, "#7a9a4a" if j < hgt - 1 else "#b4c87a")


def basket_big(cv: Cv, x, foot):
	cv.ellipse(x + 2, foot + 1, 9, 2, (60, 40, 30, 110))
	for yy in range(foot - 7, foot + 1):
		half = 8 - (foot - yy) // 3
		for xx in range(x - half, x + half + 1):
			c = "#c9a060" if (xx + yy * 2) % 4 else "#a88048"
			if xx > x + half - 3:
				c = "#8e6a3a"
			if xx < x - half + 2:
				c = "#dcb878"
			cv.set(xx, yy, c)
	cv.hline(x - 8, foot - 8, 17, "#e8c890")
	# muối đầy thúng
	for yy in range(3):
		w = 7 - yy * 2
		cv.hline(x - w, foot - 9 - yy, 2 * w + 1, SALT["white"] if yy else SALT["base"])
		cv.set(x + w, foot - 9 - yy, SALT["sh"])


def bucket(cv: Cv, x, foot):
	cv.ellipse(x + 2, foot + 1, 6, 1.5, (60, 40, 30, 110))
	cv.rect(x - 4, foot - 8, 9, 9, "#8a5a32")
	cv.vline(x - 4, foot - 8, 9, "#c48d52")
	cv.vline(x + 4, foot - 8, 9, "#5e3a22")
	cv.hline(x - 4, foot - 6, 9, "#5a5a62")
	cv.hline(x - 4, foot - 2, 9, "#5a5a62")
	cv.hline(x - 3, foot - 8, 7, BRINE["mid"])
	cv.line(x - 4, foot - 9, x, foot - 13, "#6a6a72")
	cv.line(x, foot - 13, x + 4, foot - 9, "#6a6a72")


# ---------------------------------------------------------------------------- sprite

def build_crystals() -> Image.Image:
	"""Lớp muối dày trong ô: mặt muối hạt, các luống muối đã gom thành gờ, bóng xanh tím, lấp lánh."""
	w, h = 96, 44
	s = Spr(w, h)
	R = random.Random(51)
	a = s.rgba
	for y in range(h):
		for x in range(w):
			ex = min(x - 1, w - 2 - x)
			ey = min(y - 1, h - 1 - y)
			e = min(ex, ey)
			if e < 0:
				continue
			# mật độ thưa dần ra mép (lộ nước chạt)
			dens = clamp(e / 4.0) * 0.85 + 0.15
			n = vnoise(x * 1.3, y * 2.2, 6, 384, 52)
			if h2(x, y, 53) > dens + 0.08 and e < 4:
				continue
			c = SALT["base"] if n > 0.45 else SALT["mid"]
			g = h2(x, y, 54)
			if g > 0.8:
				c = SALT["white"]
			elif g < 0.12:
				c = SALT["sh"]
			a[y, x] = C(c)
	# gờ muối gom (luống) chạy ngang
	for ry in (9, 20, 31):
		for x in range(4, w - 4):
			wob = int(round(math.sin(x * 0.21 + ry) * 0.8))
			hh = 2 + int(1.3 * (1 + math.sin(x * 0.37 + ry * 0.5)))
			top = ry + wob - hh
			for y in range(top, ry + wob + 2):
				d = y - top
				if d == 0:
					c = SALT["white"]
				elif d < hh * 0.6:
					c = SALT["white"] if h2(x, y, 55) > 0.4 else SALT["base"]
				elif y <= ry + wob:
					c = SALT["mid"]
				else:
					c = SALT["sh"] if y == ry + wob + 1 else SALT["deep"]
				a[y, x] = C(c)
	# lấp lánh
	for _ in range(26):
		x = R.randint(4, w - 5)
		y = R.randint(3, h - 4)
		a[y, x] = C(SALT["glint"])
		if R.random() < 0.5:
			a[y, x - 1] = C(SALT["warm"])
			a[y, x + 1] = C(SALT["warm"])
			if y > 0:
				a[y - 1, x] = C(SALT["warm"])
	return Image.fromarray(a, "RGBA")


def build_heap() -> Image.Image:
	s = Spr(24, 16)
	m = s._mask(lambda d: d.polygon([(1, 15), (5, 8), (9, 3), (12, 1), (15, 3), (19, 8), (23, 15)], fill=255))
	s.fill(m, SALT["base"])
	a = s.rgba
	for y in range(16):
		for x in range(24):
			if not m[y, x]:
				continue
			rel = (x - 12) / max(1, (y + 1) * 0.75)
			if rel > 0.25:
				c = SALT["mid"] if rel < 0.6 else SALT["sh"]
			elif rel < -0.35:
				c = SALT["white"]
			else:
				c = SALT["base"]
			if h2(x, y, 61) > 0.85:
				c = SALT["white"] if rel < 0.3 else SALT["mid"]
			if h2(x, y, 62) < 0.08:
				c = SALT["sh"]
			if y >= 14:
				c = SALT["sh"] if x < 16 else SALT["deep"]
			a[y, x] = C(c)
	for (x, y) in [(9, 6), (7, 10), (12, 3), (5, 13)]:
		a[y, x] = C(SALT["glint"])
	a[4, 10] = C(SALT["warm"])
	return sel_outline(Image.fromarray(a, "RGBA"), "#4a5a78", k=0.55)


def build_mill(f: int) -> Image.Image:
	"""Cối xay gió bơm nước: giàn chân chữ A bằng gỗ, 4 cánh khung gỗ căng vải, đuôi lái; màu nhạt vì ở xa."""
	s = Spr(30, 44)
	wood, wood_dk, wood_hi = "#8a6a4a", "#6a4e38", "#a88a66"
	cloth, cloth_sh = "#f2ecdc", "#cfc6b4"
	# chân giàn
	s.line([(8, 43), (14, 14)], wood_dk)
	s.line([(21, 43), (16, 14)], wood)
	s.line([(15, 43), (15, 16)], wood_hi)
	for y, (l, r) in [(24, (12, 18)), (33, (10, 20)), (40, (9, 21))]:
		s.line([(l, y), (r, y)], wood_dk)
	s.line([(12, 24), (20, 33)], wood_dk)
	s.line([(18, 24), (10, 33)], wood_dk)
	# đuôi lái
	s.line([(15, 12), (24, 10)], wood_dk)
	s.poly([(22, 7), (27, 6), (27, 12), (22, 11)], cloth_sh)
	# cánh
	c = (15, 12)
	for k in range(4):
		a = k * math.pi / 2 + f * math.pi / 4 - math.pi / 4
		ca, sa = math.cos(a), math.sin(a)
		px_, py_ = -sa, ca
		pts = [(c[0] + ca * 3 + px_ * 0.5, c[1] + sa * 3 + py_ * 0.5), (c[0] + ca * 12 + px_ * 0.5, c[1] + sa * 12 + py_ * 0.5),
			(c[0] + ca * 12 + px_ * 3.5, c[1] + sa * 12 + py_ * 3.5), (c[0] + ca * 4 + px_ * 3.5, c[1] + sa * 4 + py_ * 3.5)]
		s.poly(pts, cloth, None, cloth_sh, side=False)
		s.line([c, (c[0] + ca * 12.5, c[1] + sa * 12.5)], wood_dk)
		for t in (6, 9):
			s.line([(c[0] + ca * t, c[1] + sa * t), (c[0] + ca * t + px_ * 3.5, c[1] + sa * t + py_ * 3.5)], wood)
	s.ell(13, 10, 18, 15, "#5a5050", "#7a7070")
	s.px(15, 12, "#c8b890")
	return s.image(out_col="#3a3040")


def build_rake() -> Image.Image:
	s = Spr(26, 30)
	s.rect(12, 0, 14, 26, "#a8743e", "#d4a060", "#7a5230")
	s.rect(11, 0, 15, 2, "#8a5a32", "#c48d52")          # tay nắm
	s.line([(10, 25), (13, 21)], "#7a5230")              # thanh chống
	s.line([(16, 25), (13, 21)], "#7a5230")
	s.rect(2, 25, 24, 29, "#9a6838", "#d0a066", "#6a4224")
	for x in (5, 13, 21):
		s.px(x, 27, "#4a4a52")
	s.line([(3, 28), (23, 28)], SALT["base"])            # muối bám mép cào
	return s.image(out_col="#3a2418")


def build_workers():
	shirt, pants = "#e8e4d8", "#4a4a5e"
	scarf = ("#2e2a3a", "#ece8e0")
	k = 0.72                 # diêm dân đứng ở ô xa → vẽ nhỏ hơn (chân vẫn ở giữa đáy)
	return sheet([person_stand(shirt, pants, scarf=scarf, tool="rake", k=k),
		person_bend(shirt, pants, "rake", scarf=scarf, legs_mud=False, k=k)])


def main():
	save(build_bg(), PAGE, "bg")
	save(build_crystals(), PAGE, "crystals")
	save(build_heap(), PAGE, "heap")
	save(sheet([build_mill(0), build_mill(1)]), PAGE, "mill")
	save(build_rake(), PAGE, "rake")
	save(build_workers(), PAGE, "worker")
	print("salt: xong")


if __name__ == "__main__":
	main()
