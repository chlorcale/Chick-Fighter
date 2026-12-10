# -*- coding: utf-8 -*-
"""HUD trận đấu kiểu arcade 2D (vẽ hoàn toàn bằng code, không chép tài sản / logo / bố cục của game nào).

Tất cả ảnh vẽ ở tỉ lệ 1× ("pixel thiết kế"); game/battle/battle_hud.gd vẽ chúng phóng NEAREST ×2 (khớp chữ ×2 của
font game) và tự tô phần động (máu, vệt máu vừa mất, Block Gauge) đúng hình học cửa sổ ở đây – hai bên phải giữ
cùng hằng số (xem HP_* trong battle_hud.gd).

Đầu ra game/art/ui/battle_hud/:
  hp_frame.png        khung kim loại vàng thanh máu P1 (P2 lật ngang), lòng tối cho máu + Block Gauge
  portrait_frame.png  khung chân dung vàng 46×46, ruột 40×40 trong suốt (chân dung 40 px phóng ×2)
  emblem.png          huy hiệu giữa màn: mào gà đỏ + thân bát giác vàng, ô tối chứa đồng hồ
  round_tab.png       thẻ "HIỆP n" dưới huy hiệu
  pip_empty.png / pip_win.png   huy chương hiệp thắng dưới thanh máu
  burst_flame_red.png / burst_flame_blue.png / burst_flame_white.png   băng lửa sau chữ "HIỆP n", "HẾT GIỜ!", băng chung
  burst_star_gold.png / burst_star_red.png    nổ hình sao sau "ĐÁ!" và "K.O.!"
  ribbon_gold.png / ribbon_silver.png         dải lụa chiến thắng
Chạy: python tools/art/build_battle_hud.py [--preview <file.png>]
"""
from __future__ import annotations

import math
import os
import random
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game", "art", "ui", "battle_hud")

CLEAR = (0, 0, 0, 0)
K = (40, 18, 10, 255)           # viền tối
# Vàng kim loại (tối → sáng)
GOLD = [(120, 66, 22, 255), (176, 112, 34, 255), (226, 168, 60, 255), (252, 214, 112, 255), (255, 246, 196, 255)]
# Đỏ mào gà
COMB = [(96, 16, 18, 255), (150, 28, 26, 255), (206, 52, 36, 255), (240, 104, 60, 255), (255, 176, 120, 255)]
SILVER = [(70, 76, 96, 255), (118, 126, 148, 255), (170, 178, 196, 255), (214, 220, 232, 255), (250, 252, 255, 255)]

# ------------------------------------------------------------------ hình học thanh máu (giữ khớp battle_hud.gd)
HP_W, HP_H = 222, 30
HP_ROWS = (5, 19)       # hàng cửa sổ máu [5, 19)
GUARD_ROWS = (22, 25)   # hàng cửa sổ Block Gauge [22, 25)
HP_INSET = 5            # từ mép trái hàng tới đầu cửa sổ
HP_LEN = 198            # độ dài cửa sổ máu mỗi hàng
GUARD_LEN = 120


def slant(y: int) -> int:
	"""Độ lệch ngang hàng y (khung nghiêng "/" – hàng trên lệch phải)."""
	return (HP_H - 1 - y) // 2


# ------------------------------------------------------------------ tiện ích

def new(w: int, h: int) -> np.ndarray:
	return np.zeros((h, w, 4), dtype=np.uint8)


def to_img(a: np.ndarray) -> Image.Image:
	return Image.fromarray(a, "RGBA")


def save(a: np.ndarray, name: str) -> None:
	os.makedirs(OUT, exist_ok=True)
	to_img(a).save(os.path.join(OUT, name))


def bevel(out: np.ndarray, material: np.ndarray, pal: list, rim=K, deep: int = 3) -> None:
	"""Tô vật liệu kim loại có gờ: viền tối 1 px, cạnh hướng lên/trái sáng, hướng xuống/phải tối (ánh sáng trên-trái).
	material: mảng bool (h, w). pal: 5 màu tối → sáng."""
	h, w = material.shape
	for y in range(h):
		for x in range(w):
			if not material[y, x]:
				continue
			# khoảng cách tới ô không phải vật liệu theo 4 hướng
			dist = {}
			for name, (dx, dy) in {"u": (0, -1), "d": (0, 1), "l": (-1, 0), "r": (1, 0)}.items():
				k = 1
				while True:
					xx, yy = x + dx * k, y + dy * k
					if xx < 0 or yy < 0 or xx >= w or yy >= h or not material[yy, xx]:
						break
					k += 1
					if k > 8:
						break
				dist[name] = k
			d = min(dist.values())
			if d == 1:
				out[y, x] = rim
				continue
			side = min(dist, key=lambda n: (dist[n], "ulrd".index(n)))
			lit = side in ("u", "l")
			if d == 2:
				c = pal[4] if lit else pal[0]
			elif d == 3 and deep >= 3:
				c = pal[3] if lit else pal[1]
			else:
				c = pal[2]
			out[y, x] = c


def rivet(out: np.ndarray, cx: int, cy: int, pal=GOLD) -> None:
	pat = [".kk.", "kLmk", "kmdk", ".kk."]
	cmap = {"k": K, "L": pal[4], "m": pal[2], "d": pal[0]}
	for r, row in enumerate(pat):
		for c, ch in enumerate(row):
			if ch != "." and 0 <= cy + r < out.shape[0] and 0 <= cx + c < out.shape[1]:
				out[cy + r, cx + c] = cmap[ch]


# ------------------------------------------------------------------ khung thanh máu

def build_hp_frame() -> np.ndarray:
	out = new(HP_W, HP_H)
	outer = np.zeros((HP_H, HP_W), bool)
	win_hp = np.zeros_like(outer)
	win_guard = np.zeros_like(outer)
	for y in range(HP_H):
		s = slant(y)
		outer[y, s: s + HP_W - 15] = True
		if HP_ROWS[0] <= y < HP_ROWS[1]:
			win_hp[y, s + HP_INSET: s + HP_INSET + HP_LEN] = True
		if GUARD_ROWS[0] <= y < GUARD_ROWS[1]:
			win_guard[y, s + HP_INSET: s + HP_INSET + GUARD_LEN] = True
	material = outer & ~win_hp & ~win_guard
	bevel(out, material, GOLD)
	# lòng tối: máu (đỏ thẫm) và gauge (xanh đêm), hàng trên cùng là bóng đổ của viền
	for y in range(HP_H):
		for x in range(HP_W):
			if win_hp[y, x]:
				t = (y - HP_ROWS[0]) / (HP_ROWS[1] - HP_ROWS[0] - 1)
				c = (int(22 + 26 * t), int(8 + 6 * t), int(10 + 8 * t), 255)
				if y == HP_ROWS[0]:
					c = (12, 4, 6, 255)
				out[y, x] = c
			elif win_guard[y, x]:
				out[y, x] = (10, 14, 30, 255) if y == GUARD_ROWS[0] else (18, 24, 46, 255)
	# vạch khắc 10% trên lòng máu (chấm tối mờ ở hai hàng dưới cùng)
	for k in range(1, 10):
		for y in (HP_ROWS[1] - 2, HP_ROWS[1] - 1):
			x = slant(y) + HP_INSET + round(HP_LEN * k / 10)
			out[y, x] = (8, 2, 4, 255)
	# đinh tán ở dải vàng phía dưới, bên phải cửa sổ gauge
	for k in range(4):
		x = slant(24) + HP_INSET + GUARD_LEN + 10 + k * 18
		if x + 4 < slant(24) + HP_W - 18:
			rivet(out, x, 21)
	# mũi nhọn trang trí ở đầu trong (hướng huy hiệu)
	return out


# ------------------------------------------------------------------ khung chân dung

def build_portrait_frame() -> np.ndarray:
	n = 46
	out = new(n, n)
	material = np.zeros((n, n), bool)
	material[:, :] = True
	material[3:n - 3, 3:n - 3] = False
	# bo góc ngoài
	for (x, y) in [(0, 0), (1, 0), (0, 1), (n - 1, 0), (n - 2, 0), (n - 1, 1), (0, n - 1), (1, n - 1), (0, n - 2),
			(n - 1, n - 1), (n - 2, n - 1), (n - 1, n - 2)]:
		material[y, x] = False
	bevel(out, material, GOLD)
	return out


# ------------------------------------------------------------------ huy hiệu giữa (đồng hồ)

EMBLEM_W, EMBLEM_H = 64, 60
EMBLEM_PANEL = (14, 20, 50, 47)  # ô tối chứa số đồng hồ (x0, y0, x1, y1) – battle_hud.gd căn số theo ô này


def build_emblem() -> np.ndarray:
	w, h = EMBLEM_W, EMBLEM_H
	out = new(w, h)
	yy, xx = np.mgrid[0:h, 0:w]
	# thân bát giác
	x0, y0, x1, y1, ch = 8, 13, 56, 55, 7
	body = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
	body &= (xx - x0) + (yy - y0) >= ch
	body &= (x1 - 1 - xx) + (yy - y0) >= ch
	body &= (xx - x0) + (y1 - 1 - yy) >= ch
	body &= (x1 - 1 - xx) + (y1 - 1 - yy) >= ch
	# mũi nhọn dưới
	tip = (yy >= y1 - 2) & (yy < h) & (np.abs(xx - 31.5) <= (h - yy) * 1.4)
	# cánh hai bên
	wing_l = (xx < x0 + 2) & (yy >= 25) & (yy < 43) & ((x0 + 2 - xx) * 1.1 <= (yy - 25) * 0.9 + 2) & (xx >= 0)
	wing_l &= (x0 + 2 - xx) <= (43 - yy)
	wing_r = wing_l[:, ::-1]
	gold = body | tip | wing_l | wing_r
	# ô tối
	px0, py0, px1, py1 = EMBLEM_PANEL
	pch = 3
	panel = (xx >= px0) & (xx < px1) & (yy >= py0) & (yy < py1)
	panel &= (xx - px0) + (yy - py0) >= pch
	panel &= (px1 - 1 - xx) + (yy - py0) >= pch
	panel &= (xx - px0) + (py1 - 1 - yy) >= pch
	panel &= (px1 - 1 - xx) + (py1 - 1 - yy) >= pch
	gold_mat = gold & ~panel
	# mào gà (ba răng cưa) – vật liệu đỏ riêng, đè lên mép trên thân
	comb = np.zeros((h, w), bool)
	for cx, top, half in [(22, 4, 6), (32, 0, 7), (42, 4, 6)]:
		for y in range(top, 17):
			k = (y - top) / max(1, 16 - top)
			span = int(round(half * min(1.0, 0.25 + 1.1 * k)))
			comb[y, cx - span: cx + span + 1] = True
	comb &= ~panel
	comb_only = comb & ~(gold_mat & (yy >= 15))
	bevel(out, gold_mat & ~comb_only, GOLD)
	bevel(out, comb_only, COMB)
	# lòng ô đồng hồ: nâu đỏ thẫm, sáng dần xuống dưới + gờ sáng đáy
	for y in range(h):
		for x in range(w):
			if panel[y, x]:
				t = (y - py0) / (py1 - py0 - 1)
				out[y, x] = (int(30 + 34 * t), int(10 + 10 * t), int(10 + 8 * t), 255)
				if not panel[y - 1, x]:
					out[y, x] = (12, 4, 4, 255)
				elif y + 1 < h and not panel[y + 1, x]:
					out[y, x] = (96, 40, 26, 255)
	# đinh tán ở hai cánh
	rivet(out, 2, 29)
	rivet(out, w - 6, 29)
	# ánh sao nhỏ trên mào giữa
	out[3, 30] = COMB[4]
	out[4, 30] = COMB[4]
	return out


def build_round_tab() -> np.ndarray:
	w, h = 56, 14
	out = new(w, h)
	material = np.zeros((h, w), bool)
	for y in range(h):
		s = (h - 1 - y) // 2
		material[y, max(0, 5 - s): w - max(0, 5 - s)] = True
	face = np.zeros_like(material)
	for y in range(2, h - 2):
		s = (h - 1 - y) // 2
		face[y, max(0, 5 - s) + 3: w - max(0, 5 - s) - 3] = True
	bevel(out, material & ~face, GOLD, deep=2)
	for y in range(h):
		for x in range(w):
			if face[y, x]:
				out[y, x] = COMB[1] if y > h // 2 else COMB[2]
				if y == 2:
					out[y, x] = COMB[0]
	return out


def build_pips() -> tuple[np.ndarray, np.ndarray]:
	n = 12
	yy, xx = np.mgrid[0:n, 0:n]
	r = np.sqrt((xx - 5.5) ** 2 + (yy - 5.5) ** 2)
	disc = r <= 5.8
	empty = new(n, n)
	bevel(empty, disc & (r > 3.2), GOLD, deep=2)
	inner = disc & (r <= 3.2)
	empty[inner] = (26, 12, 10, 255)
	empty[(r <= 3.2) & (yy < 5)] = (14, 6, 6, 255)
	win = new(n, n)
	bevel(win, disc, GOLD)
	# sao bốn cánh đỏ ở giữa (cựa gà)
	star = ((np.abs(xx - 5.5) + np.abs(yy - 5.5) * 2.2) <= 3.2) | ((np.abs(yy - 5.5) + np.abs(xx - 5.5) * 2.2) <= 3.2)
	win[star] = COMB[2]
	win[star & ((xx < 6) & (yy < 6))] = COMB[3]
	win[5:7, 5:7] = COMB[4]
	return empty, win


# ------------------------------------------------------------------ băng lửa (sau chữ "HIỆP n")

def flame_palette(kind: str) -> dict:
	if kind == "red":
		return {"tips": [(150, 30, 22, 255), (214, 64, 30, 255), (246, 128, 40, 255), (255, 196, 80, 255), (255, 244, 196, 255)],
			"edge": (54, 10, 8, 255), "plate": [(34, 10, 8, 255), (52, 14, 10, 255), (70, 20, 14, 255)],
			"trim": GOLD, "spark": (255, 226, 140, 255)}
	if kind == "blue":
		return {"tips": [(30, 50, 120, 255), (44, 96, 186, 255), (84, 160, 230, 255), (160, 216, 250, 255), (236, 250, 255, 255)],
			"edge": (10, 16, 44, 255), "plate": [(10, 14, 34, 255), (16, 22, 50, 255), (24, 32, 66, 255)],
			"trim": SILVER, "spark": (200, 236, 255, 255)}
	return {"tips": [(120, 120, 120, 255), (160, 160, 160, 255), (200, 200, 200, 255), (232, 232, 232, 255), (255, 255, 255, 255)],
		"edge": (30, 26, 24, 255), "plate": [(30, 24, 20, 255), (44, 34, 28, 255), (58, 46, 36, 255)],
		"trim": GOLD, "spark": (255, 250, 230, 255)}


def build_flame(kind: str, seed: int = 7) -> np.ndarray:
	W, H = 320, 96
	cy = H // 2
	P = 19  # nửa bề dày tấm nền tối
	lean = 0.42
	pal = flame_palette(kind)
	rnd = random.Random(seed)
	out = new(W, H)
	# độ cao lưỡi lửa trên/dưới theo cột (tính theo trục đã nghiêng)
	top = np.zeros(W)
	bot = np.zeros(W)
	x = 0
	while x < W:
		hw = rnd.randint(5, 10)
		hgt = rnd.uniform(9, 26)
		for k in range(-hw, hw + 1):
			xi = x + k
			if 0 <= xi < W:
				# lưỡi lửa nghiêng về phải: nửa trái thoải, nửa phải dốc
				f = 1.0 - (abs(k) / hw) ** (1.6 if k < 0 else 0.9)
				top[xi] = max(top[xi], hgt * max(0.0, f))
		x += rnd.randint(6, 11)
	x = 0
	while x < W:
		hw = rnd.randint(4, 8)
		hgt = rnd.uniform(3, 11)
		for k in range(-hw, hw + 1):
			xi = x + k
			if 0 <= xi < W:
				f = 1.0 - (abs(k) / hw) ** 1.2
				bot[xi] = max(bot[xi], hgt * max(0.0, f))
		x += rnd.randint(6, 10)
	end_l, end_r = 50, W - 50
	# vệt lửa ngang ở hai đầu: mỗi nhóm 2–3 hàng một độ dài
	streak = {}
	for side in (0, 1):
		dy = -P
		while dy < P:
			g = rnd.randint(2, 3)
			ln = rnd.uniform(6, 34) * (1.0 - (abs(dy) / P) ** 2 * 0.6)
			for k in range(g):
				streak[(side, dy + k)] = ln
			dy += g
	inside = np.zeros((H, W), bool)
	heat = np.zeros((H, W))
	plate = np.zeros((H, W), bool)
	for y in range(H):
		shift = (cy - y) * lean
		dy = y - cy
		chev = abs(dy + 0.5) * 0.9
		for x in range(W):
			u = x - shift  # toạ độ dọc băng (đã khử nghiêng)
			dv = abs(dy + 0.5) - P
			dh = max((end_l + chev) - u, u - (end_r - chev))
			if dv < 0 and dh < 0:
				plate[y, x] = True
				inside[y, x] = True
				continue
			ui = int(round(u))
			if dh < 0 and 0 <= ui < W:
				lim = (top[ui] if dy < 0 else bot[ui]) * float(np.clip(-dh / 26.0, 0.0, 1.0))
				if dv < lim:
					inside[y, x] = True
					heat[y, x] = 1.0 - dv / max(lim, 1.0)
			elif dv < 0:
				ln = streak[(0 if u < W / 2 else 1, dy)]
				if dh < ln:
					inside[y, x] = True
					heat[y, x] = 1.0 - dh / ln
	for y in range(H):
		for x in range(W):
			if not inside[y, x]:
				continue
			edge = False
			for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
				xx, yy = x + dx, y + dy
				if xx < 0 or yy < 0 or xx >= W or yy >= H or not inside[yy, xx]:
					edge = True
			if plate[y, x]:
				dy = y - cy
				band = 0 if abs(dy) > P - 4 else (1 if abs(dy) > P // 2 else 2)
				c = pal["plate"][band]
				# viền vàng/bạc tấm nền
				if abs(dy) >= P - 2:
					c = pal["trim"][3] if dy < 0 else pal["trim"][1]
				elif abs(dy) == P - 3:
					c = K
				out[y, x] = c
				continue
			if edge:
				out[y, x] = pal["edge"]
				continue
			hv = heat[y, x]
			idx = 0 if hv < 0.3 else (1 if hv < 0.55 else (2 if hv < 0.8 else 3))
			if idx == 3 and hv > 0.9 and rnd.random() < 0.35:
				idx = 4
			out[y, x] = pal["tips"][idx]
	# viền tối quanh tấm nền nơi lửa không phủ (giữ cạnh sắc)
	for y in range(H):
		for x in range(W):
			if plate[y, x]:
				for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
					xx, yy = x + dx, y + dy
					if 0 <= xx < W and 0 <= yy < H and not inside[yy, xx]:
						out[y, x] = K
	# tia lửa lẻ
	for _ in range(46):
		x = rnd.randint(30, W - 30)
		y = rnd.choice([rnd.randint(2, cy - P - 6), rnd.randint(cy + P + 4, H - 3)])
		if not inside[y, x]:
			out[y, x] = pal["spark"]
			if rnd.random() < 0.4 and y + 1 < H and not inside[y + 1, x]:
				out[y + 1, x] = pal["tips"][2]
	return out


# ------------------------------------------------------------------ nổ hình sao (ĐÁ! / K.O.)

def build_star(kind: str, seed: int = 11) -> np.ndarray:
	W, H = 220, 140
	cx, cy = W / 2 - 0.5, H / 2 - 0.5
	rx, ry = W / 2 - 2, H / 2 - 2
	rnd = random.Random(seed)
	n = 26
	tips = []
	for i in range(n):
		long = i % 2 == 0
		tips.append(rnd.uniform(0.9, 1.0) if long else rnd.uniform(0.55, 0.72))
	valley = 0.42
	out = new(W, H)
	inside = np.zeros((H, W), bool)
	ratio = np.zeros((H, W))
	for y in range(H):
		for x in range(W):
			dx, dy = (x - cx) / rx, (y - cy) / ry
			rho = math.hypot(dx, dy)
			th = (math.atan2(dy, dx) + math.pi) / (2 * math.pi) * n
			i = int(th) % n
			f = th - int(th)
			# răng cưa: lên tới đỉnh ở giữa mỗi múi
			lim = valley + (tips[i] - valley) * (1.0 - abs(f - 0.5) * 2.0)
			if rho < lim:
				inside[y, x] = True
				ratio[y, x] = rho / lim
	if kind == "gold":
		pal = [(255, 252, 228, 255), (255, 232, 130, 255), (252, 186, 62, 255), (232, 112, 36, 255), (170, 46, 24, 255)]
		edge = (70, 18, 10, 255)
		cuts = [0.38, 0.6, 0.78, 0.92]
	else:
		pal = [(36, 6, 8, 255), (92, 14, 18, 255), (196, 34, 28, 255), (246, 104, 40, 255), (255, 206, 110, 255)]
		edge = (40, 6, 6, 255)
		cuts = [0.5, 0.6, 0.76, 0.9]
	for y in range(H):
		for x in range(W):
			if not inside[y, x]:
				continue
			e = False
			for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
				xx, yy = x + ddx, y + ddy
				if xx < 0 or yy < 0 or xx >= W or yy >= H or not inside[yy, xx]:
					e = True
			if e:
				out[y, x] = edge
				continue
			r = ratio[y, x]
			idx = 0 if r < cuts[0] else (1 if r < cuts[1] else (2 if r < cuts[2] else (3 if r < cuts[3] else 4)))
			out[y, x] = pal[idx]
	if kind == "red":
		# vòng mảnh sáng giữa lõi tối và tia lửa
		for y in range(H):
			for x in range(W):
				if inside[y, x] and 0.47 <= ratio[y, x] < 0.5:
					out[y, x] = (255, 150, 90, 255)
	return out


# ------------------------------------------------------------------ dải lụa chiến thắng

def build_ribbon(kind: str) -> np.ndarray:
	W, H = 320, 64
	out = new(W, H)
	if kind == "gold":
		face = [(110, 18, 20, 255), (150, 28, 26, 255), (186, 40, 32, 255)]
		trim = GOLD
		tail = [(74, 12, 14, 255), (108, 20, 20, 255)]
	else:
		face = [(34, 40, 64, 255), (50, 58, 88, 255), (66, 76, 110, 255)]
		trim = SILVER
		tail = [(22, 26, 44, 255), (36, 42, 66, 255)]
	bx0, bx1 = 40, W - 40
	top0, bh = 12, 36

	def arch(x: float) -> int:
		t = (x - W / 2) / (bx1 - bx0) * 2
		return int(round(5 * (1 - t * t)))

	# đuôi (phía sau, thấp hơn), khía chữ V ở đầu ngoài
	for side in (0, 1):
		for x in range(0, 58):
			xx = x if side == 0 else W - 1 - x
			lift = arch(bx0 if side == 0 else bx1)
			y0 = top0 + 12 - lift
			for y in range(y0, y0 + bh - 6):
				notch = ((bh - 6) / 2 - abs(y + 0.5 - (y0 + (bh - 6) / 2))) * 0.9
				if x < notch:
					continue
				edge = x - notch < 1 or y == y0 or y == y0 + bh - 7
				out[y, xx] = K if edge else (tail[1] if y < y0 + (bh - 6) // 2 else tail[0])
	# nếp gấp tam giác tối nối đuôi với băng chính
	for side in (0, 1):
		for k in range(10):
			for y in range(top0 + bh - 2, top0 + bh + 8 - k):
				xx = bx0 + k if side == 0 else bx1 - 1 - k
				yy = y - arch(xx)
				if 0 <= yy < H:
					out[yy, xx] = K if k == 9 or y == top0 + bh + 7 - k else tail[0]
	# băng chính cong vồng lên
	for x in range(bx0, bx1):
		a = arch(x)
		for k in range(bh):
			y = top0 + k - a
			if k == 0 or k == bh - 1 or x in (bx0, bx1 - 1):
				c = K
			elif k in (1, bh - 2):
				c = trim[4] if k == 1 else trim[1]
			elif k in (2, bh - 3):
				c = trim[3] if k == 2 else trim[0]
			elif k in (3, bh - 4):
				c = K
			else:
				c = face[2] if k < bh * 0.4 else (face[1] if k < bh * 0.7 else face[0])
			out[y, x] = c
	# đường chỉ chấm ở mép trong
	for x in range(bx0 + 4, bx1 - 4, 3):
		a = arch(x)
		out[top0 + 5 - a, x] = trim[2]
		out[top0 + bh - 6 - a, x] = trim[2]
	return out


def main() -> None:
	assets = {
		"hp_frame.png": build_hp_frame(),
		"portrait_frame.png": build_portrait_frame(),
		"emblem.png": build_emblem(),
		"round_tab.png": build_round_tab(),
		"burst_flame_red.png": build_flame("red", 7),
		"burst_flame_blue.png": build_flame("blue", 21),
		"burst_flame_white.png": build_flame("white", 33),
		"burst_star_gold.png": build_star("gold", 11),
		"burst_star_red.png": build_star("red", 5),
		"ribbon_gold.png": build_ribbon("gold"),
		"ribbon_silver.png": build_ribbon("silver"),
	}
	empty, win = build_pips()
	assets["pip_empty.png"] = empty
	assets["pip_win.png"] = win
	for name, a in assets.items():
		save(a, name)
		print("wrote", name, a.shape[1], "x", a.shape[0])
	if "--preview" in sys.argv:
		path = sys.argv[sys.argv.index("--preview") + 1]
		sheet = Image.new("RGBA", (700, 1500), (90, 120, 90, 255))
		y = 4
		x = 4
		for name, a in assets.items():
			im = to_img(a)
			im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
			if x + im.width > 700:
				x = 4
				y += row_h + 4
			if x == 4:
				row_h = 0
			sheet.alpha_composite(im, (x, y))
			x += im.width + 4
			row_h = max(row_h, im.height)
		sheet.save(path)
		print("preview", path)


if __name__ == "__main__":
	main()
