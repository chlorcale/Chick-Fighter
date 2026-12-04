"""Dựng art cho phần đời sống mở rộng v6 – vẽ hoàn toàn bằng code, cùng phong cách pixel ấm của
tools/art/build_minigames.py (dùng lại các hàm vẽ ở đó):

  game/art/goods/<id>.png              biểu tượng hàng hoá 16×16 (rau, muối, tôm, cá, gói hạt giống)
  game/art/minigames/garden/           vườn nhà bên cạnh: nền, đất (3 khung), cây trồng (5 khung / loại), đồ nghề
  game/art/minigames/hammock/          hiên nhà + cái võng có người nằm (3 khung đong đưa)
  game/art/minigames/salt/             ruộng muối: nền, cối xay gió, người cào xa, lớp hột muối, cây cào, đống muối
  game/art/minigames/veg/              ruộng rau: nền, khóm rau (non/chín/úa/gốc), rổ, cô Tám
  game/art/minigames/shrimp/           ao tôm nhìn từ trên: nền, máy sục khí, tôm, cá rô, vợt
  game/art/minigames/khmer/            chánh điện chùa Khmer: nền, sư cả, đèn; lư, ống xăm, nhang… lấy từ trang temple

Chạy:  python tools/art/build_v6_life.py              (dựng tất cả)
       python tools/art/build_v6_life.py garden goods (chỉ vài phần)
       python tools/art/build_v6_life.py --preview DIR (thêm ảnh ghép xem thử ×2 vào DIR)
"""
from __future__ import annotations

import math
import random
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_minigames as bm  # noqa: E402
from build_minigames import (  # noqa: E402
	hx, mix, new, rect, poly, ell, line, px, paste, outline, vgrad, speckle, blob, cloud, save, frames, npc,
	palm, tree_line, bamboo_clump, nonla, person, OUTL, OUTL_SOFT, SKY_DAY, SKY_WARM, GRASS, WOOD, W, H,
)

ROOT = bm.ROOT
GOODS_OUT = ROOT / "game" / "art" / "goods"

# màu người chơi (player_sheet_v2): áo caro đỏ, quần jean xanh, nón đen
HERO_SHIRT = hx("b8303a")
HERO_SHIRT_D = hx("86202e")
HERO_JEAN = hx("5a86c8")
HERO_JEAN_D = hx("2c4478")
HERO_CAP = hx("2e2a38")
SKIN = hx("f2b47e")
SKIN_D = hx("d08a5c")
HAIR = hx("3a2228")

SOIL = [hx("4a2e1a"), hx("6b4428"), hx("8a5a34"), hx("a8743e")]
SOIL_WET = [hx("2e1c12"), hx("44291a"), hx("5a3822"), hx("6e4a2c")]
LEAF = [hx("1f4a22"), hx("2f6a2c"), hx("4a8f36"), hx("72b84a"), hx("a8dc6a")]


# ============================================================================ biểu tượng hàng hoá 16×16

def _icon_bunch(stem, leaf, leaf_l, tie=hx("d8b060")):
	im = new(16, 16)
	for k, x in enumerate([5, 7, 9, 11]):
		line(im, [(x, 15), (x - 2 + k, 6)], stem)
	for (cx, cy) in [(4, 5), (8, 3), (12, 5), (6, 7), (10, 7)]:
		ell(im, cx - 3, cy - 2, cx + 3, cy + 3, leaf)
		px(im, cx - 1, cy - 1, leaf_l)
	rect(im, 6, 10, 11, 12, tie)
	return outline(im, OUTL)


def build_goods():
	GOODS_OUT.mkdir(parents=True, exist_ok=True)
	icons = {}
	icons["rau_muong"] = _icon_bunch(hx("6aa83a"), hx("3f7a32"), hx("9ccf5c"))
	# cải ngọt: bó lá to, cuống trắng xanh
	im = new(16, 16)
	for x in [5, 8, 11]:
		rect(im, x - 1, 9, x + 1, 15, hx("d8ecc0"))
	for (cx, cy, r) in [(5, 6, 4), (11, 6, 4), (8, 4, 4)]:
		ell(im, cx - r, cy - r, cx + r, cy + r, hx("3f7a32"))
		ell(im, cx - r + 1, cy - r + 1, cx + r - 2, cy + r - 2, hx("5a9a3a"))
		px(im, cx - 1, cy - 1, hx("9ccf5c"))
	rect(im, 5, 11, 12, 12, hx("d8b060"))
	icons["cai_ngot"] = outline(im, OUTL)
	# dưa leo
	im = new(16, 16)
	poly(im, [(2, 11), (11, 2), (14, 5), (5, 14)], hx("3f7a32"))
	line(im, [(4, 11), (11, 4)], hx("78b547"))
	for k in range(3):
		px(im, 6 + k * 2, 9 - k * 2, hx("d8ecc0"))
	rect(im, 12, 2, 14, 4, hx("f0d050"))
	icons["dua_leo"] = outline(im, OUTL)
	# ớt hiểm: bịch nilon có mấy trái ớt đỏ
	im = new(16, 16)
	poly(im, [(3, 4), (13, 4), (14, 15), (2, 15)], hx("e8f0f0", 200))
	for (x, y) in [(5, 9), (8, 7), (10, 11), (6, 12), (11, 8)]:
		line(im, [(x, y), (x + 2, y + 2)], hx("d8302a"), 2)
		px(im, x, y - 1, hx("3f7a32"))
	rect(im, 6, 2, 10, 4, hx("d8d8d0"))
	icons["ot"] = outline(im, OUTL)
	# bí đỏ
	im = new(16, 16)
	ell(im, 1, 4, 15, 15, hx("d8782a"))
	for x in [5, 8, 11]:
		line(im, [(x, 5), (x, 14)], hx("b05a1a"))
	ell(im, 3, 6, 7, 10, hx("f0a050"))
	rect(im, 7, 1, 9, 5, hx("5a7a2a"))
	icons["bi_do"] = outline(im, OUTL)
	# khổ qua
	im = new(16, 16)
	ell(im, 3, 2, 13, 15, hx("4a8f36"))
	for (x, y) in [(5, 5), (8, 4), (10, 7), (6, 9), (9, 11), (7, 13), (11, 10)]:
		px(im, x, y, hx("9ccf5c"))
		px(im, x + 1, y, hx("2f6a2c"))
	rect(im, 7, 0, 9, 3, hx("5a7a2a"))
	icons["kho_qua"] = outline(im, OUTL)
	# muối hột: thúng tre đầy muối
	im = new(16, 16)
	ell(im, 1, 4, 15, 9, hx("f8f8f4"))
	for (x, y) in [(4, 5), (7, 4), (10, 5), (12, 6), (6, 6)]:
		px(im, x, y, hx("d8e4ec"))
	poly(im, [(1, 7), (15, 7), (13, 15), (3, 15)], hx("b8904a"))
	for y in [9, 12]:
		line(im, [(2, y), (14, y)], hx("8a6a30"))
	for x in [5, 8, 11]:
		line(im, [(x, 8), (x, 15)], hx("d8b06a"))
	icons["muoi"] = outline(im, OUTL)
	# tôm đất
	im = new(16, 16)
	for k in range(6):
		ell(im, 3 + k * 1.6, 5 + abs(k - 2.5) * 1.2, 7 + k * 1.6, 9 + abs(k - 2.5) * 1.2, hx("d86a4a") if k % 2 else hx("e88a5a"))
	poly(im, [(12, 10), (15, 8), (15, 13)], hx("c85a3a"))
	line(im, [(3, 6), (0, 1)], hx("b04a2a"))
	line(im, [(4, 6), (2, 0)], hx("b04a2a"))
	px(im, 4, 7, hx("1a1a1a"))
	icons["tom_dat"] = outline(im, OUTL)
	# cá rô
	im = new(16, 16)
	ell(im, 1, 4, 12, 12, hx("6a6a3a"))
	ell(im, 2, 5, 10, 9, hx("8a8a4a"))
	poly(im, [(11, 8), (15, 4), (15, 12)], hx("5a5a2a"))
	for x in [4, 6, 8]:
		line(im, [(x, 4), (x + 1, 2)], hx("4a4a22"))
	px(im, 3, 7, hx("f0e0a0"))
	px(im, 3, 7, hx("1a1a1a"))
	icons["ca_ro"] = outline(im, OUTL)
	# cá lóc đồng (câu ở bờ kênh – bán ở xe thu mua): thân dài xám đen, bụng sáng, đốm sẫm
	im = new(16, 16)
	ell(im, 0, 6, 13, 11, hx("3a4038"))
	ell(im, 1, 8, 12, 11, hx("8a907a"))
	ell(im, 1, 6, 11, 9, hx("4e5648"))
	poly(im, [(12, 8), (15, 5), (15, 12)], hx("2e342c"))
	for x in [4, 7, 10]:
		px(im, x, 7, hx("23281f"))
	px(im, 2, 7, hx("1a1a1a"))
	icons["ca_loc"] = outline(im, OUTL)
	# gói hạt giống: túi giấy có hình cây
	pics = {"hat_rau_muong": icons["rau_muong"], "hat_cai_ngot": icons["cai_ngot"], "hat_dua_leo": icons["dua_leo"],
		"hat_ot": icons["ot"], "hat_bi_do": icons["bi_do"], "hat_kho_qua": icons["kho_qua"]}
	paper = {"hat_rau_muong": hx("e8d8a8"), "hat_cai_ngot": hx("d8e8b0"), "hat_dua_leo": hx("c8e0c0"),
		"hat_ot": hx("f0c8a8"), "hat_bi_do": hx("f0d8a0"), "hat_kho_qua": hx("d0e8b8")}
	for sid, pic in pics.items():
		im = new(16, 16)
		rect(im, 2, 1, 14, 16, paper[sid])
		rect(im, 2, 1, 14, 3, mix(paper[sid], hx("000000"), 0.25))
		for x in range(3, 14, 2):
			px(im, x, 2, hx("fff8e0"))
		small = pic.resize((9, 9), Image.NEAREST)
		paste(im, small, 4, 5)
		icons[sid] = outline(im, OUTL)
	for k, v in icons.items():
		v.save(GOODS_OUT / f"{k}.png")


# ============================================================================ cây trồng (5 khung: hạt, mầm, non, lớn, chín)

CROP_W, CROP_H = 22, 30


def _sprout(im, cx, base, h, col=LEAF[3], col_d=LEAF[2]):
	line(im, [(cx, base), (cx, base - h)], col_d)
	ell(im, cx - 3, base - h - 2, cx, base - h + 1, col)
	ell(im, cx, base - h - 2, cx + 3, base - h + 1, col)


def _leafy(im, cx, base, r, cols, seed, count=6):
	blob(im, cx, base - r, r, cols, seed, count=count, spread=0.8)


def crop_frames(kind):
	out = []
	base = CROP_H - 2
	cx = CROP_W // 2
	for st in range(5):
		im = new(CROP_W, CROP_H)
		if st == 0:
			# hạt mới gieo: mấy chấm hạt trên mô đất
			ell(im, cx - 4, base - 3, cx + 4, base + 1, SOIL[2])
			for dx in [-2, 1, 3]:
				px(im, cx + dx, base - 2, hx("e8d8a0"))
		elif st == 1:
			_sprout(im, cx - 2, base, 3)
			_sprout(im, cx + 3, base, 4)
		elif kind in ("rau_muong", "cai_ngot"):
			r = [0, 0, 4, 6, 7][st]
			cols = [LEAF[1], LEAF[2], LEAF[3]] if kind == "rau_muong" else [LEAF[1], LEAF[3], LEAF[4]]
			if kind == "rau_muong":
				for k in range(5 + st):
					a = -math.pi / 2 + (k - (4 + st) / 2) * 0.35
					line(im, [(cx, base), (cx + math.cos(a) * r * 1.5, base + math.sin(a) * r * 1.6)], hx("6aa83a"))
				_leafy(im, cx, base - 1, r, cols, 11 + st, 5 + st)
			else:
				rect(im, cx - 2, base - r, cx + 3, base, hx("d8ecc0"))
				_leafy(im, cx, base - 2, r + 1, cols, 21 + st, 6 + st)
			if st == 4:
				px(im, cx - 2, base - r * 2 + 1, hx("e8ffb0"))
				px(im, cx + 3, base - r * 2 + 3, hx("e8ffb0"))
		else:
			# cây leo / cây bụi: dưa leo, khổ qua, bí đỏ (leo cọc), ớt (bụi)
			if kind == "ot":
				h = [0, 0, 8, 13, 15][st]
				line(im, [(cx, base), (cx, base - h)], hx("5a7a2a"))
				_leafy(im, cx, base - h + 6, 5 + st, [LEAF[1], LEAF[2], LEAF[3]], 31 + st, 7)
				if st == 4:
					for (dx, dy) in [(-5, -7), (4, -9), (-2, -12), (5, -4), (0, -6)]:
						line(im, [(cx + dx, base + dy), (cx + dx + 1, base + dy + 3)], hx("d8302a"), 2)
			else:
				# cọc tre
				rect(im, cx - 1, base - 26, cx + 1, base, hx("b8904a"))
				rect(im, cx - 1, base - 26, cx, base, hx("d8b06a"))
				h = [0, 0, 10, 20, 24][st]
				for k in range(h):
					x = cx + int(round(math.sin(k * 0.6) * 3))
					px(im, x, base - k, hx("4a8f36"))
					if k % 4 == 2:
						ell(im, x - 4 + (k % 8 == 2) * 4, base - k - 2, x + (k % 8 == 2) * 4, base - k + 2, LEAF[2])
						px(im, x - 2 + (k % 8 == 2) * 4, base - k - 1, LEAF[3])
				if kind == "bi_do":
					_leafy(im, cx, base - 1, 4 + st, [LEAF[1], LEAF[2], LEAF[3]], 41 + st, 5)
					if st == 3:
						px(im, cx + 4, base - 6, hx("f0d050"))
						px(im, cx + 5, base - 6, hx("f0d050"))
					if st == 4:
						ell(im, cx - 2, base - 9, cx + 9, base, hx("d8782a"))
						line(im, [(cx + 3, base - 8), (cx + 3, base - 1)], hx("b05a1a"))
						px(im, cx, base - 7, hx("f0a050"))
				if st == 3 and kind != "bi_do":
					px(im, cx + 3, base - 14, hx("f0d050"))
					px(im, cx - 3, base - 9, hx("f0d050"))
				if st == 4 and kind == "dua_leo":
					for (dx, dy) in [(-5, -8), (4, -12), (3, -5)]:
						rect(im, cx + dx, base + dy, cx + dx + 2, base + dy + 6, hx("3f7a32"))
						px(im, cx + dx, base + dy + 1, hx("9ccf5c"))
				if st == 4 and kind == "kho_qua":
					for (dx, dy) in [(-6, -9), (4, -13), (3, -5)]:
						ell(im, cx + dx, base + dy, cx + dx + 4, base + dy + 7, hx("6aa83a"))
						px(im, cx + dx + 1, base + dy + 2, hx("b8e080"))
		out.append(outline(im, OUTL_SOFT))
	return frames(out)


# ============================================================================ trang vườn nhà bên cạnh

def build_garden():
	page = "garden"
	bg = new(W, H)
	# đất sân sau (cỏ)
	vgrad(bg, 0, 0, W, H, [hx("6fa848"), hx("78b04c"), hx("6aa344")])
	speckle(bg, 0, 80, W, H, [GRASS[2], GRASS[3], GRASS[4]], 900, 3)
	speckle(bg, 0, 80, W, H, [hx("f0e070"), hx("ffffff"), hx("e88aa0")], 40, 4)
	# trời + hàng dừa phía sau mái (góc phải trên)
	vgrad(bg, 160, 0, W, 50, SKY_WARM)
	cloud(bg, 250, 14, 40, 5)
	cloud(bg, 345, 22, 30, 6)
	tree_line(bg, 48, hx("4a7a3a"), hx("3a6a30"), 7, height=14, x0=160, x1=W)
	for i, x in enumerate([200, 262, 330, 372]):
		palm(bg, x, 52, 30 + (i % 2) * 8, (-1) ** i * 0.6, hx("4a8f36"), hx("2f6a2c"), hx("8a6a40"), hx("5a4428"), 50 + i)
	# hàng rào tre phía xa sau vườn
	for x in range(160, W, 6):
		rect(bg, x, 58, x + 2, 84, hx("c8a060"))
		px(bg, x, 58, hx("e8c890"))
	for y in (64, 76):
		rect(bg, 160, y, W, y + 2, hx("a07a40"))
	# nhà bên cạnh (bên trái): vách ván, mái ngói, hiên gạch tàu
	rect(bg, 0, 0, 160, 66, hx("a8703d"))
	for x in range(0, 160, 8):
		rect(bg, x, 14, x + 1, 66, hx("8a5a32"))
	# mái ngói
	poly(bg, [(0, 0), (170, 0), (164, 16), (0, 16)], hx("b84a2a"))
	for x in range(0, 168, 6):
		line(bg, [(x, 0), (x - 2, 16)], hx("8a3420"))
	rect(bg, 0, 15, 166, 18, hx("6a2a1a"))
	# cửa sổ + cửa
	rect(bg, 18, 26, 48, 46, hx("4a2c18"))
	rect(bg, 20, 28, 46, 44, hx("6ab0d0"))
	for x in [27, 37]:
		rect(bg, x, 28, x + 2, 44, hx("4a2c18"))
	rect(bg, 116, 22, 146, 66, hx("4a2c18"))
	rect(bg, 118, 24, 130, 66, hx("8a5a32"))
	rect(bg, 132, 24, 144, 66, hx("7a4a2a"))
	px(bg, 129, 46, hx("f0c040"))
	px(bg, 133, 46, hx("f0c040"))
	# hiên: nền gạch tàu + cột
	rect(bg, 0, 66, 166, 84, hx("b85a3a"))
	for x in range(0, 166, 10):
		rect(bg, x, 66, x + 1, 84, hx("8a4028"))
	rect(bg, 0, 74, 166, 75, hx("8a4028"))
	rect(bg, 0, 83, 166, 86, hx("6a2e1c"))
	for x in [8, 150]:
		rect(bg, x, 16, x + 6, 84, hx("6b4224"))
		rect(bg, x + 1, 16, x + 3, 84, hx("8a5a32"))
	# võng dù treo ngang hiên (giữa hai cột phụ)
	for x in [36, 108]:
		rect(bg, x, 30, x + 3, 84, hx("6b4224"))
	poly(bg, [(39, 52), (106, 52), (100, 64), (72, 70), (45, 64)], hx("2a7ab8"))
	for k in range(4):
		line(bg, [(44 + k * 16, 58), (56 + k * 16, 66)], hx("e8d040"))
	line(bg, [(39, 52), (45, 64)], hx("1a4a78"))
	line(bg, [(106, 52), (100, 64)], hx("1a4a78"))
	line(bg, [(39, 40), (45, 58)], hx("e8e0c8"))
	line(bg, [(106, 40), (100, 58)], hx("e8e0c8"))
	# lu nước mưa (bên phải)
	jar = new(30, 30)
	ell(jar, 2, 4, 28, 30, hx("6a3a22"))
	ell(jar, 4, 6, 18, 26, hx("8a4a2a"))
	ell(jar, 3, 2, 27, 8, hx("4a2a18"))
	ell(jar, 6, 3, 24, 7, hx("3a6a8a"))
	px(jar, 10, 4, hx("a8d8f0"))
	rect(jar, 4, 14, 26, 15, hx("c88a4a"))
	jar = outline(jar, OUTL)
	paste(bg, jar, 327, 82)
	# gáo dừa trên nắp
	ell(bg, 336, 80, 344, 85, hx("6a4a2a"))
	# luống vườn: khung bờ đất quanh lưới 6×4
	gx, gy, t = 168, 94, 22
	rect(bg, gx - 4, gy - 4, gx + 6 * t + 4, gy + 4 * t + 4, hx("7a5a32"))
	rect(bg, gx - 3, gy - 3, gx + 6 * t + 3, gy + 4 * t + 3, hx("5a3a20"))
	# hàng rào tre trước + cổng (bên trái dưới)
	for x in range(0, W, 7):
		if 20 <= x <= 54:
			continue
		rect(bg, x, 198, x + 3, H, hx("c8a060"))
		rect(bg, x, 198, x + 1, H, hx("e8c890"))
	rect(bg, 0, 202, 20, 204, hx("a07a40"))
	rect(bg, 56, 202, W, 204, hx("a07a40"))
	rect(bg, 18, 188, 22, H, hx("6b4224"))
	rect(bg, 52, 188, 56, H, hx("6b4224"))
	rect(bg, 18, 186, 56, 189, hx("8a5a32"))
	# lối đi đất từ cổng tới hiên
	for y in range(86, 198, 4):
		ell(bg, 30 + (y % 8), y, 46 + (y % 8), y + 4, hx("c8a46a"))
	# bụi chuối góc phải dưới
	blob(bg, 362, 190, 12, [GRASS[0], GRASS[1], GRASS[2]], 77, count=6)
	save(bg, page, "bg")
	# đất: 0 cỏ (chưa cuốc), 1 cuốc khô, 2 tưới ướt
	tiles = []
	for f in range(3):
		im = new(22, 22)
		if f == 0:
			rect(im, 0, 0, 22, 22, hx("6aa344"))
			speckle(im, 0, 0, 22, 22, [GRASS[2], GRASS[3], hx("4a8a38")], 40, 9)
			rect(im, 0, 21, 22, 22, hx("5a9038"))
		else:
			cols = SOIL if f == 1 else SOIL_WET
			rect(im, 1, 1, 21, 21, cols[2])
			for y in (4, 10, 16):
				rect(im, 2, y, 20, y + 2, cols[1])
				rect(im, 2, y + 2, 20, y + 3, cols[3])
			speckle(im, 1, 1, 21, 21, [cols[0], cols[3]], 18, 12 + f)
			rect(im, 0, 0, 22, 1, cols[0])
			rect(im, 0, 21, 22, 22, cols[0])
			rect(im, 0, 0, 1, 22, cols[0])
			rect(im, 21, 0, 22, 22, cols[0])
		tiles.append(im)
	save(frames(tiles), page, "soil")
	for kind in ["rau_muong", "cai_ngot", "dua_leo", "ot", "bi_do", "kho_qua"]:
		save(crop_frames(kind), page, "crop_" + kind)
	# đồ nghề cầm tay (10–12 px)
	hoe = new(12, 14)
	line(hoe, [(2, 13), (9, 2)], hx("a8703d"), 2)
	poly(hoe, [(7, 1), (12, 3), (11, 6), (8, 4)], hx("a8a8b0"))
	save(outline(hoe, OUTL), page, "hoe")
	can = new(14, 12)
	rect(can, 2, 4, 10, 12, hx("5a9ac8"))
	rect(can, 2, 4, 4, 12, hx("8ac0e0"))
	line(can, [(10, 7), (13, 3)], hx("3a7aa8"), 2)
	line(can, [(3, 4), (6, 1), (9, 4)], hx("3a6a8a"))
	save(outline(can, OUTL), page, "can")
	bag = new(10, 12)
	rect(bag, 1, 3, 9, 12, hx("e8d8a8"))
	rect(bag, 1, 3, 9, 5, hx("b8a070"))
	px(bag, 4, 7, hx("4a8f36"))
	px(bag, 5, 8, hx("4a8f36"))
	save(outline(bag, OUTL), page, "seed_bag")
	bk = new(14, 10)
	ell(bk, 0, 0, 14, 4, hx("72b84a"))
	poly(bk, [(0, 2), (14, 2), (12, 10), (2, 10)], hx("c8a060"))
	for x in [3, 7, 11]:
		line(bk, [(x, 3), (x, 10)], hx("a07a40"))
	save(outline(bk, OUTL), page, "basket")


# ============================================================================ trang võng

def lying_hero(sag):
	"""Người chơi nằm ngửa trên võng (nhìn ngang), đầu bên trái; sag: độ võng (px)."""
	im = new(44, 18)
	b = 12
	# chân (quần jean) – bên phải, gác chéo
	rect(im, 26, b - 5 + sag // 2, 38, b - 1 + sag // 2, HERO_JEAN)
	rect(im, 26, b - 2 + sag // 2, 38, b - 1 + sag // 2, HERO_JEAN_D)
	rect(im, 38, b - 6 + sag // 2, 42, b - 2 + sag // 2, SKIN)
	rect(im, 41, b - 8 + sag // 2, 43, b - 4 + sag // 2, hx("3a2a20"))
	# thân (áo caro đỏ)
	rect(im, 10, b - 7 + sag, 27, b - 1 + sag, HERO_SHIRT)
	for x in range(11, 27, 3):
		rect(im, x, b - 7 + sag, x + 1, b - 1 + sag, HERO_SHIRT_D)
	rect(im, 10, b - 4 + sag, 27, b - 3 + sag, HERO_SHIRT_D)
	# tay gác sau đầu
	rect(im, 6, b - 11 + sag, 14, b - 8 + sag, HERO_SHIRT)
	rect(im, 4, b - 10 + sag, 7, b - 7 + sag, SKIN)
	# đầu + nón úp lên mặt
	ell(im, 1, b - 10 + sag, 11, b + sag, SKIN)
	rect(im, 1, b - 10 + sag, 6, b - 3 + sag, HAIR)
	ell(im, 3, b - 13 + sag, 12, b - 6 + sag, HERO_CAP)
	px(im, 8, b - 10 + sag, hx("e2584a"))
	return im


def build_hammock():
	page = "hammock"
	bg = new(W, H)
	vgrad(bg, 0, 0, W, 120, SKY_WARM)
	cloud(bg, 70, 26, 50, 11)
	cloud(bg, 300, 18, 64, 12)
	cloud(bg, 210, 40, 30, 13)
	# ruộng xa, rặng cây, dừa
	tree_line(bg, 104, hx("5a8a4a"), hx("4a7a3a"), 21, height=16)
	vgrad(bg, 0, 108, W, 150, [hx("9ccf5c"), hx("8ac050"), hx("78b047")])
	for y in range(112, 150, 6):
		line(bg, [(0, y), (W, y + 2)], hx("6aa040"))
	for i, x in enumerate([24, 70, 330, 366]):
		palm(bg, x, 120, 44 + (i % 2) * 10, (-1) ** i * 0.7, hx("4a8f36"), hx("2f6a2c"), hx("8a6a40"), hx("5a4428"), 60 + i, 1.2)
	# mái hiên phía trên
	poly(bg, [(0, 0), (W, 0), (W, 20), (0, 26)], hx("b84a2a"))
	for x in range(0, W + 8, 7):
		line(bg, [(x, 0), (x - 3, 24)], hx("8a3420"))
	rect(bg, 0, 22, W, 28, hx("6a2a1a"))
	# hai cột hiên + móc võng
	for x in [128, 252]:
		rect(bg, x, 26, x + 8, 170, hx("6b4224"))
		rect(bg, x + 1, 26, x + 3, 170, hx("8a5a32"))
		rect(bg, x + 6, 26, x + 8, 170, hx("4a2c18"))
		ell(bg, x + 2, 94, x + 7, 99, hx("a8a8b0"))
	# nền hiên gạch tàu
	vgrad(bg, 0, 150, W, H, [hx("b85a3a"), hx("a84e32"), hx("98442a")])
	for y in range(150, H, 9):
		rect(bg, 0, y, W, y + 1, hx("7a3622"))
		off = 0 if (y // 9) % 2 else 9
		for x in range(off, W, 18):
			rect(bg, x, y, x + 1, y + 9, hx("7a3622"))
	# lan can gỗ thấp
	rect(bg, 0, 138, 128, 141, hx("8a5a32"))
	rect(bg, 260, 138, W, 141, hx("8a5a32"))
	for x in list(range(4, 126, 12)) + list(range(264, W, 12)):
		rect(bg, x, 141, x + 3, 152, hx("6b4224"))
	# ấm trà + ly trên ghế đẩu
	rect(bg, 300, 170, 330, 174, hx("8a5a32"))
	rect(bg, 302, 174, 305, 190, hx("6b4224"))
	rect(bg, 325, 174, 328, 190, hx("6b4224"))
	ell(bg, 306, 160, 318, 171, hx("e8e0c8"))
	rect(bg, 316, 163, 321, 165, hx("e8e0c8"))
	rect(bg, 321, 165, 325, 171, hx("d8d0b8"))
	# đổ bóng mềm dưới võng
	ell(bg, 150, 172, 234, 182, hx("7a3622", 120))
	save(bg, page, "bg")
	# võng + người nằm (3 khung lắc)
	fr = []
	for f, tilt in enumerate([-2, 0, 2]):
		im = new(112, 48)
		sag = 30 + (1 if f == 1 else 0)
		left = (0, 0)
		right = (111, 0)
		# dây
		line(im, [left, (22, sag - 12 + tilt)], hx("e8e0c8"))
		line(im, [right, (90, sag - 12 - tilt)], hx("e8e0c8"))
		# vải võng (cong)
		pts_top = []
		pts_bot = []
		for k in range(0, 69):
			x = 22 + k
			t = k / 68.0
			y = sag - 12 + (math.sin(t * math.pi) * 12) + tilt * (1 - 2 * t)
			pts_top.append((x, y - 4))
			pts_bot.append((x, y + 4))
		poly(im, pts_top + pts_bot[::-1], hx("2a7ab8"))
		for k in range(0, 69, 9):
			x = 22 + k
			t = k / 68.0
			y = sag - 12 + (math.sin(t * math.pi) * 12) + tilt * (1 - 2 * t)
			line(im, [(x, y - 3), (x + 4, y + 3)], hx("e8d040"))
		hero_im = lying_hero(1)
		paste(im, hero_im, 34, sag - 22 + (1 if f == 1 else 0))
		# mép vải trước (che bớt người)
		for k in range(0, 69):
			x = 22 + k
			t = k / 68.0
			y = sag - 12 + (math.sin(t * math.pi) * 12) + tilt * (1 - 2 * t)
			px(im, x, y + 2, hx("1a5a98"))
			px(im, x, y + 3, hx("1a5a98"))
			px(im, x, y + 4, hx("1a4a78"))
		fr.append(outline(im, OUTL_SOFT))
	save(frames(fr), page, "hammock")


# ============================================================================ trang ruộng muối

PAN_X = [86, 192, 298]


def build_salt():
	page = "salt"
	bg = new(W, H)
	vgrad(bg, 0, 0, W, 64, [hx("6ec0ec"), hx("8fd3f0"), hx("bfe6f2"), hx("f2f0dc")])
	cloud(bg, 120, 16, 50, 31)
	cloud(bg, 290, 24, 40, 32)
	# biển xa + rặng bần
	rect(bg, 0, 54, W, 62, hx("4a9ac8"))
	for x in range(0, W, 9):
		px(bg, x + (x // 9) % 3, 57, hx("d8f0f8"))
	tree_line(bg, 66, hx("4a7a4a"), hx("3a6a3a"), 33, height=8)
	# ruộng muối xa (ô trắng ánh xanh) + bờ đất
	for row, (y0, y1) in enumerate([(70, 84), (86, 100)]):
		for i in range(6):
			x0 = i * 66 - (row * 20)
			rect(bg, x0 + 2, y0, x0 + 62, y1, hx("e4eef2") if (i + row) % 2 else hx("c8dce8"))
			speckle(bg, max(0, x0 + 2), y0, min(W, x0 + 62), y1, [hx("ffffff"), hx("b8d0e0")], 30, 40 + i + row * 7)
		rect(bg, 0, y1, W, y1 + 2, hx("8a6a40"))
	# chòi muối mái lá
	poly(bg, [(330, 60), (372, 60), (380, 74), (322, 74)], hx("c8a060"))
	rect(bg, 330, 74, 372, 98, hx("a8703d"))
	rect(bg, 344, 82, 358, 98, hx("4a2c18"))
	# bờ đê nơi dựng đống muối
	rect(bg, 0, 100, W, 112, hx("a8845a"))
	rect(bg, 0, 100, W, 102, hx("c8a87a"))
	speckle(bg, 0, 102, W, 112, [hx("8a6a40"), hx("c8a87a")], 120, 41)
	# ba ô muối trước mặt: nước muối sóng sánh
	rect(bg, 0, 112, W, H, hx("8a6a40"))
	for cx in PAN_X:
		x0, x1 = cx - 48, cx + 48
		vgrad(bg, x0, 146, x1, 190, [hx("a8c8d8"), hx("b8d4e0"), hx("c8dce6")])
		rect(bg, x0, 146, x1, 147, hx("e8f4f8"))
		for k in range(8):
			line(bg, [(x0 + 6 + k * 11, 160 + (k % 3) * 8), (x0 + 12 + k * 11, 160 + (k % 3) * 8)], hx("e0eef4"))
	# bờ đất giữa các ô + bờ dưới
	for x in [138, 244]:
		rect(bg, x, 140, x + 8, 196, hx("a8845a"))
	rect(bg, 0, 190, W, H, hx("a8845a"))
	rect(bg, 0, 190, W, 192, hx("c8a87a"))
	speckle(bg, 0, 192, W, H, [hx("8a6a40"), hx("c8a87a")], 140, 42)
	rect(bg, 0, 112, W, 146, hx("9a7a4e"))
	speckle(bg, 0, 112, W, 146, [hx("8a6a40"), hx("b8946a")], 160, 43)
	save(bg, page, "bg")
	# lớp hột muối trên một ô (che mờ dần khi cào)
	cr = new(96, 44)
	rng = random.Random(51)
	for _ in range(260):
		x = rng.randrange(2, 94)
		y = rng.randrange(2, 42)
		c = rng.choice([hx("ffffff"), hx("f4f8fa"), hx("dce8f0")])
		rect(cr, x, y, x + rng.choice([1, 2]), y + rng.choice([1, 2]), c)
	for _ in range(14):
		x = rng.randrange(6, 86)
		y = rng.randrange(6, 36)
		ell(cr, x, y, x + 8, y + 4, hx("ffffff"))
		px(cr, x + 2, y + 1, hx("dce8f0"))
	save(cr, page, "crystals")
	# cối xay gió bơm nước (2 khung cánh quạt)
	mill = []
	for f in range(2):
		im = new(30, 44)
		rect(im, 13, 14, 17, 44, hx("8a6a40"))
		line(im, [(10, 44), (15, 16)], hx("6b4224"))
		line(im, [(20, 44), (15, 16)], hx("6b4224"))
		c = (15, 12)
		for k in range(4):
			a = k * math.pi / 2 + f * math.pi / 4
			end = (c[0] + math.cos(a) * 12, c[1] + math.sin(a) * 12)
			line(im, [c, end], hx("e8e0c8"), 2)
		ell(im, 13, 10, 18, 15, hx("4a4a4a"))
		mill.append(outline(im, OUTL))
	save(frames(mill), page, "mill")
	# người cào muối xa (2 khung)
	wk = []
	for f in range(2):
		p = person(hx("e8e0c8"), hx("4a4a5a"), hat="nonla", pose="bend" if f else "stand")
		wk.append(p)
	save(frames(wk), page, "worker")
	# cây cào muối (cán dài, bàn cào ngang)
	rk = new(26, 30)
	line(rk, [(13, 0), (13, 26)], hx("a8703d"), 2)
	rect(rk, 2, 25, 24, 29, hx("8a5a32"))
	rect(rk, 2, 25, 24, 26, hx("c48d52"))
	save(outline(rk, OUTL), page, "rake")
	# đống muối
	hp = new(24, 16)
	poly(hp, [(1, 15), (8, 4), (12, 1), (16, 4), (23, 15)], hx("f4f8fa"))
	poly(hp, [(12, 1), (16, 4), (23, 15), (14, 15)], hx("d8e4ec"))
	for (x, y) in [(8, 9), (11, 6), (14, 11), (6, 13), (18, 12)]:
		px(hp, x, y, hx("ffffff"))
	save(outline(hp, OUTL_SOFT), page, "heap")


# ============================================================================ trang ruộng rau

def build_veg():
	page = "veg"
	bg = new(W, H)
	vgrad(bg, 0, 0, W, 80, SKY_DAY)
	cloud(bg, 90, 18, 50, 61)
	cloud(bg, 280, 26, 44, 62)
	tree_line(bg, 78, hx("4a7a3a"), hx("3a6a30"), 63, height=16)
	for i, x in enumerate([40, 120, 250, 350]):
		palm(bg, x, 84, 30 + (i % 2) * 6, (-1) ** i * 0.5, hx("4a8f36"), hx("2f6a2c"), hx("8a6a40"), hx("5a4428"), 64 + i)
	# kênh nhỏ xa
	rect(bg, 0, 84, W, 92, hx("5aa0c0"))
	for x in range(0, W, 13):
		px(bg, x, 87, hx("c8e8f0"))
	# các liếp rau xa (phối cảnh)
	y = 92
	for row in range(5):
		h = 6 + row * 3
		rect(bg, 0, y, W, y + 2, hx("6b4428"))
		rect(bg, 0, y + 2, W, y + h, hx("8a5a34"))
		rng = random.Random(70 + row)
		x = rng.randint(0, 6)
		while x < W:
			r = 2 + row
			ell(bg, x - r, y + 2 - r, x + r, y + 2 + r // 2, LEAF[2] if (x // 7) % 2 else LEAF[3])
			x += r * 2 + rng.randint(0, 2)
		y += h + 2
	# liếp trước mặt + rãnh nước + bờ đứng
	rect(bg, 0, 168, W, 188, hx("7a4a28"))
	rect(bg, 0, 168, W, 170, hx("9a6a3a"))
	speckle(bg, 0, 170, W, 188, [SOIL[1], SOIL[3]], 200, 71)
	rect(bg, 0, 188, W, 194, hx("5a9ac0"))
	rect(bg, 0, 188, W, 189, hx("a8d8f0"))
	rect(bg, 0, 194, W, H, hx("8ac050"))
	speckle(bg, 0, 194, W, H, [GRASS[2], GRASS[3]], 200, 72)
	save(bg, page, "bg")
	# khóm rau: 0 non, 1 chín, 2 úa, 3 gốc vừa hái
	pl = []
	for f in range(4):
		im = new(20, 22)
		if f == 0:
			_sprout(im, 7, 21, 5)
			_sprout(im, 12, 21, 6)
			_sprout(im, 10, 21, 3)
		elif f == 1:
			for k in range(7):
				a = -math.pi / 2 + (k - 3) * 0.32
				line(im, [(10, 21), (10 + math.cos(a) * 10, 21 + math.sin(a) * 14)], hx("6aa83a"))
			blob(im, 10, 10, 7, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], 81, count=7, spread=0.9)
		elif f == 2:
			for k in range(5):
				a = -math.pi / 2 + (k - 2) * 0.45
				line(im, [(10, 21), (10 + math.cos(a) * 9, 21 + math.sin(a) * 9)], hx("a89a3a"))
			blob(im, 10, 15, 6, [hx("8a7a2a"), hx("b8a440"), hx("d8c860")], 82, count=5, spread=0.9)
		else:
			for x in [8, 10, 12]:
				rect(im, x, 18, x + 1, 21, hx("6aa83a"))
		pl.append(outline(im, OUTL_SOFT))
	save(frames(pl), page, "plant")
	bk = new(22, 16)
	ell(bk, 1, 0, 21, 7, hx("4a8f36"))
	ell(bk, 4, 1, 18, 5, hx("72b84a"))
	poly(bk, [(0, 4), (22, 4), (19, 16), (3, 16)], hx("c8a060"))
	for x in [4, 8, 12, 16]:
		line(bk, [(x, 5), (x, 16)], hx("a07a40"))
	line(bk, [(1, 9), (21, 9)], hx("a07a40"))
	save(outline(bk, OUTL), page, "basket")
	save(frames([person(hx("d8604a"), hx("2a2a3a"), hat="nonla", pose="stand"),
		person(hx("d8604a"), hx("2a2a3a"), hat="nonla", pose="bend")]), page, "aunt")


# ============================================================================ trang ao tôm (nhìn từ trên xuống)

POND = (30, 44, 354, 182)


def build_shrimp():
	page = "shrimp"
	bg = new(W, H)
	# bờ đất + cỏ
	rect(bg, 0, 0, W, H, hx("8ac050"))
	speckle(bg, 0, 0, W, H, [GRASS[2], GRASS[3], GRASS[4]], 1400, 91)
	x0, y0, x1, y1 = POND
	rect(bg, x0 - 10, y0 - 10, x1 + 10, y1 + 10, hx("a8845a"))
	speckle(bg, x0 - 10, y0 - 10, x1 + 10, y1 + 10, [hx("8a6a40"), hx("c8a87a")], 300, 92)
	# nước ao: xanh rêu, đậm dần vô giữa (dither)
	import numpy as np
	a = np.array(bg)
	yy, xx = np.mgrid[y0:y1, x0:x1]
	cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
	d = np.sqrt(((xx - cx) / ((x1 - x0) / 2)) ** 2 + ((yy - cy) / ((y1 - y0) / 2)) ** 2)
	cols = [hx("6a9a6a"), hx("5a8a62"), hx("4a7a5a"), hx("3e6c52")]
	lvl = np.clip((1.0 - d) * 4 + bm.BAYER[yy % 4, xx % 4] * 0.9, 0, 3.99).astype(int)
	for i, c in enumerate(cols):
		m = lvl == i
		a[y0:y1, x0:x1][m] = c
	bg = Image.fromarray(a, "RGBA")
	rect(bg, x0, y0, x1, y0 + 2, hx("2e4e3a"))
	# lục bình, lá sen ven bờ
	for (x, y) in [(40, 60), (48, 170), (330, 172), (344, 120), (36, 120)]:
		blob(bg, x, y, 6, [hx("2f6a2c"), hx("4a8f36"), hx("72b84a")], x + y, count=4)
	for (x, y) in [(70, 176), (300, 50)]:
		ell(bg, x - 7, y - 5, x + 7, y + 5, hx("4a8f36"))
		line(bg, [(x, y), (x + 6, y - 3)], hx("2f6a2c"))
	# chòi canh góc trái trên (mái lá) + cầu tre ra ao
	rect(bg, 2, 4, 36, 34, hx("c8a060"))
	for x in range(4, 36, 4):
		line(bg, [(x, 4), (x - 2, 34)], hx("a07a40"))
	rect(bg, 36, 20, 70, 26, hx("a8703d"))
	for x in range(38, 70, 5):
		rect(bg, x, 20, x + 1, 26, hx("6b4224"))
	# bờ dưới nơi người chơi đứng
	rect(bg, 0, y1 + 10, W, H, hx("b8946a"))
	speckle(bg, 0, y1 + 10, W, H, [hx("8a6a40"), hx("d8b88a")], 160, 93)
	save(bg, page, "bg")
	# máy sục khí (2 khung quạt nước)
	ae = []
	for f in range(2):
		im = new(36, 24)
		ell(im, 0, 8, 36, 24, hx("e8f4f4", 200))
		for k in range(6):
			ang = k * math.pi / 3 + f * math.pi / 6
			ex = 18 + math.cos(ang) * 14
			ey = 16 + math.sin(ang) * 6
			line(im, [(18, 16), (ex, ey)], hx("ffffff"), 2)
		rect(im, 12, 4, 24, 12, hx("3a6ab8"))
		rect(im, 12, 4, 24, 6, hx("6a9ad8"))
		rect(im, 4, 10, 32, 12, hx("8a8a8a"))
		ae.append(outline(im, OUTL))
	save(frames(ae), page, "aerator")
	# tôm (2 khung búng đuôi) – 10×6
	sh = []
	for f in range(2):
		im = new(11, 7)
		for k in range(5):
			ell(im, k * 1.6, 1 + (k % 2) * 0.5, 3 + k * 1.6, 5, hx("b8a07a") if k % 2 else hx("c8b08a"))
		poly(im, [(8, 3), (10, 1 + f), (10, 5 - f)], hx("a08a6a"))
		line(im, [(0, 2), (-1, 0)], hx("a08a6a"))
		px(im, 1, 2, hx("1a1a1a"))
		sh.append(outline(im, hx("3e5a46")))
	save(frames(sh), page, "shrimp")
	fi = []
	for f in range(2):
		im = new(15, 9)
		ell(im, 0, 1, 11, 8, hx("6a6a3a"))
		ell(im, 1, 2, 9, 5, hx("8a8a4a"))
		poly(im, [(10, 4), (14, 1 + f), (14, 7 - f)], hx("5a5a2a"))
		px(im, 2, 3, hx("1a1a1a"))
		fi.append(outline(im, hx("2e4a36")))
	save(frames(fi), page, "fish")
	# vợt: 0 mở trên mặt nước, 1 chụp xuống (nước bắn)
	nt = []
	for f in range(2):
		im = new(30, 30)
		r = 13 if f == 0 else 11
		ell(im, 15 - r, 15 - r, 15 + r, 15 + r, hx("e8e0c8"))
		ell(im, 15 - r + 2, 15 - r + 2, 15 + r - 2, 15 + r - 2, (0, 0, 0, 0))
		for k in range(-r + 3, r - 2, 4):
			line(im, [(15 + k, 15 - r + 3), (15 + k, 15 + r - 3)], hx("e8e0c8", 140))
			line(im, [(15 - r + 3, 15 + k), (15 + r - 3, 15 + k)], hx("e8e0c8", 140))
		if f == 1:
			for k in range(8):
				ang = k * math.pi / 4
				px(im, 15 + math.cos(ang) * 14, 15 + math.sin(ang) * 14, hx("ffffff"))
		nt.append(im)
	save(frames(nt), page, "net")


# ============================================================================ trang chùa Khmer

def build_khmer():
	page = "khmer"
	bg = new(W, H)
	# vách chánh điện: vàng nghệ + đỏ, cột vẽ hoa văn
	vgrad(bg, 0, 0, W, 160, [hx("7a3a14"), hx("8a4618"), hx("9a521c")])
	for x in range(0, W, 48):
		rect(bg, x + 4, 10, x + 44, 150, hx("a85e22"))
		poly(bg, [(x + 4, 40), (x + 24, 10), (x + 44, 40)], hx("c87a2a"))
		poly(bg, [(x + 10, 40), (x + 24, 20), (x + 38, 40)], hx("e8a838"))
		for y in range(54, 146, 18):
			ell(bg, x + 16, y, x + 32, y + 12, hx("c87a2a"))
			ell(bg, x + 20, y + 3, x + 28, y + 9, hx("f0c850"))
	# hai cột vàng có hoa văn
	for x in [26, 342]:
		rect(bg, x, 0, x + 16, 172, hx("d8a030"))
		rect(bg, x + 3, 0, x + 6, 172, hx("f0d060"))
		rect(bg, x + 12, 0, x + 16, 172, hx("a87420"))
		for y in range(10, 170, 16):
			poly(bg, [(x, y), (x + 8, y + 6), (x + 16, y)], hx("b8302a"))
	# bệ thờ + tượng Phật (dáng ngồi, vàng) – giữa phía sau lư hương
	rect(bg, 120, 116, 264, 136, hx("b8302a"))
	rect(bg, 120, 116, 264, 118, hx("f0c040"))
	rect(bg, 130, 104, 254, 116, hx("d8a030"))
	# vòng hào quang
	ell(bg, 152, 18, 232, 98, hx("f0c040"))
	ell(bg, 156, 22, 228, 94, hx("c84a2a"))
	ell(bg, 160, 26, 224, 90, hx("e8a838"))
	buddha = new(W, H)
	ell(buddha, 162, 84, 222, 108, hx("e0b040"))     # chân xếp bằng
	poly(buddha, [(172, 88), (176, 56), (208, 56), (212, 88)], hx("e8b848"))  # thân
	poly(buddha, [(178, 58), (192, 72), (206, 58)], hx("d8a030"))  # vạt y
	ell(buddha, 180, 34, 204, 58, hx("f0c850"))      # đầu
	poly(buddha, [(186, 34), (192, 20), (198, 34)], hx("e8b848"))  # nhục kế
	rect(buddha, 186, 44, 190, 45, hx("a87420"))
	rect(buddha, 194, 44, 198, 45, hx("a87420"))
	ell(buddha, 184, 84, 200, 94, hx("f0c850"))      # tay kết ấn
	bg.alpha_composite(outline(buddha, OUTL))
	# hoa sen, nến hai bên bệ
	for x in [134, 238]:
		rect(bg, x, 96, x + 8, 104, hx("c8a030"))
		ell(bg, x - 2, 88, x + 10, 98, hx("f090a8"))
		ell(bg, x + 1, 90, x + 7, 96, hx("ffc0d0"))
	# cờ phướn ngũ sắc treo
	for i, x in enumerate(range(60, 330, 30)):
		col = [hx("2a6ab8"), hx("f0c040"), hx("d8302a"), hx("f8f8f0"), hx("e87a2a")][i % 5]
		poly(bg, [(x, 2), (x + 10, 2), (x + 10, 14), (x + 5, 18), (x, 14)], col)
	line(bg, [(40, 2), (344, 2)], hx("6b4224"))
	# sàn gạch bông
	vgrad(bg, 0, 160, W, H, [hx("c8a070"), hx("b89060"), hx("a88050")])
	for y in range(160, H, 12):
		rect(bg, 0, y, W, y + 1, hx("8a6a40"))
		off = 0 if (y // 12) % 2 else 12
		for x in range(off, W, 24):
			rect(bg, x, y, x + 1, y + 12, hx("8a6a40"))
			ell(bg, x + 9, y + 4, x + 15, y + 8, hx("d8b080"))
	# ánh nến ấm quanh tượng
	import numpy as np
	ga = np.zeros((H, W, 4), dtype=np.uint8)
	yy, xx = np.mgrid[0:H, 0:W]
	d = np.sqrt(((xx - 192) / 140.0) ** 2 + ((yy - 80) / 100.0) ** 2)
	strength = np.clip(1.0 - d, 0.0, 1.0) ** 1.5
	steps = np.floor(strength * 4 + bm.BAYER[yy % 4, xx % 4] * 0.9) / 4.0
	ga[:, :, 0] = 255
	ga[:, :, 1] = 200
	ga[:, :, 2] = 120
	ga[:, :, 3] = (steps * 40).astype(np.uint8)
	bg.alpha_composite(Image.fromarray(ga, "RGBA"))
	save(bg, page, "bg")
	# sư cả: y vàng nghệ, đầu cạo
	k = new(24, 44)
	poly(k, [(5, 18), (19, 18), (21, 42), (3, 42)], hx("e8902a"))
	poly(k, [(5, 18), (12, 18), (19, 42), (12, 42)], hx("d87a1a"))
	line(k, [(6, 20), (17, 36)], hx("c86a12"))
	rect(k, 3, 20, 6, 32, SKIN_D)
	rect(k, 7, 8, 17, 19, hx("c8885a"))
	rect(k, 7, 7, 17, 9, hx("a8704a"))
	px(k, 10, 13, hx("2a1a12"))
	px(k, 14, 13, hx("2a1a12"))
	rect(k, 4, 42, 20, 44, hx("3a2a20"))
	save(outline(k, OUTL_SOFT), page, "keeper")
	# đèn: đèn ngôi sao giấy (2 khung lắc)
	ln = []
	for f in range(2):
		im = new(18, 26)
		line(im, [(9, 0), (9 + f, 6)], hx("2a1a12"))
		cx, cy = 9 + f, 15
		pts = []
		for i in range(10):
			ang = -math.pi / 2 + i * math.pi / 5
			r = 8 if i % 2 == 0 else 4
			pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
		poly(im, pts, hx("f0c040"))
		ell(im, cx - 2, cy - 2, cx + 3, cy + 3, hx("fff0a0"))
		line(im, [(cx, cy + 7), (cx, cy + 10)], hx("d8302a"))
		ln.append(outline(im, OUTL))
	save(frames(ln), page, "lantern")
	# lư hương, nến, nhang, ống xăm, thẻ xăm: dùng chung kiểu đền làng
	src = bm.OUT / "temple"
	for name in ["urn", "candle", "incense", "cup", "stick"]:
		p = src / f"{name}.png"
		if not p.exists():
			bm.build_temple()
		shutil.copyfile(src / f"{name}.png", bm.OUT / page / f"{name}.png")


# ============================================================================ main

PARTS = {
	"goods": build_goods,
	"garden": build_garden,
	"hammock": build_hammock,
	"salt": build_salt,
	"veg": build_veg,
	"shrimp": build_shrimp,
	"khmer": build_khmer,
}


if __name__ == "__main__":
	args = list(sys.argv[1:])
	prev = None
	if "--preview" in args:
		i = args.index("--preview")
		prev = Path(args[i + 1])
		del args[i:i + 2]
	names = args or list(PARTS.keys())
	for n in names:
		PARTS[n]()
		print("built", n)
	if prev:
		bm.preview(prev, [n for n in names if n != "goods"])
