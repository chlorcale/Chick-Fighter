# -*- coding: utf-8 -*-
"""Hai chú công an cho mini-game TẨU THOÁT + cắt cảnh rửa chén (bản vẽ lại, chi tiết kiểu Stardew Valley).

Ghi game/art/escape/police.png – giữ nguyên bố cục cũ (escape_sheets.gd: POLICE_CELL 32×52, chân ở (16, 50)):
  hàng 0 = chú cao gầy (ria mép), hàng 1 = chú thấp mập (má hồng, bụng tròn)
  cột 0–3 = chạy (nghiêng người tới, tay trước chỉ thẳng "Đứng lại!", miệng ngậm còi)
  cột 4 = đứng nhìn thẳng (thổi còi) · 5 = nói · 6 = gãi đầu bối rối · 7 = đứng nghiêng cầm sổ biên bản
Quân phục xanh ô-liu: mũ kê-pi đai đỏ + quân hiệu vàng, cầu vai, ve áo đỏ, túi ngực, thắt lưng da, giày đen.
Bóng đổ ngả xanh/nâu, sáng từ trên-trái, viền màu viền bản đồ (42,30,46) như NPC.

Chạy:  python tools/art/build_escape_police.py [thư_mục_xem_trước]
(build_escape.py cũng gọi police_sheet() ở đây khi sinh lại toàn bộ.)
"""
import math
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game", "art", "escape")
OUTLINE = (42, 30, 46, 255)
CLEAR = (0, 0, 0, 0)
CELL_W, CELL_H, FOOT_Y = 32, 52, 50


def hx(s):
	s = s.lstrip("#")
	return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


P = {
	"C": hx("#5d7a3a"), "L": hx("#7f9e4e"), "c": hx("#3f5527"),            # mũ: chóp, sáng, tối
	"R": hx("#c43c32"), "r": hx("#8f2a26"), "Y": hx("#f4cc4c"), "y": hx("#c08e2c"),  # đai đỏ, quân hiệu vàng
	"V": hx("#2a2430"), "v": hx("#4a4352"),                                  # lưỡi trai
	"S": hx("#e6ad7c"), "s": hx("#bf7f55"), "k": hx("#cf9066"), "h": hx("#f3c79c"),  # da
	"H": hx("#2e2432"), "E": hx("#1d1820"), "e": hx("#ffffff"),             # tóc, mắt
	"M": hx("#3a2a2a"), "B": hx("#ef8a78"), "m": hx("#9c4a3c"),             # ria, má hồng, miệng
	"W": hx("#dfe4ec"), "w": hx("#9aa3b2"),                                  # còi
	"G": hx("#6f9045"), "g": hx("#8fb15a"), "d": hx("#4d6a2e"), "D": hx("#3a5124"),  # áo
	"P": hx("#4a5e2d"), "p": hx("#35461f"), "q": hx("#5d7438"),             # quần
	"T": hx("#5c3a22"), "t": hx("#7a5233"),                                  # thắt lưng
	"K": hx("#25212b"), "k2": hx("#4b4556"),                                 # giày
	"N": hx("#3d63a8"), "n": hx("#f6efd6"), "o": hx("#2c4a82"),             # sổ biên bản
}

# ---------------------------------------------------------------- đầu (lưới ký tự)

HEAD_SIDE = {
	"tall": [
		"....LLLLLL.....",
		"...LCCCCCCL....",
		"..CCCCCCCCCC...",
		"..CCCCCCCCCCc..",
		"..RRRRRRRYYRr..",
		"..cccccccVVVVVv",
		"..HHHSSSSSShS..",
		"..HHSSSSSSESS..",
		"..HSkSSSSSSSSS.",
		"..HSkkSSSSSSSSS",
		"..HSSSSSSSMMM..",
		"...SSSSSSSSWWw.",
		"...sSSSSSSSs...",
		"....sssssss....",
	],
	"chubby": [
		"....LLLLLLL....",
		"...LCCCCCCCL...",
		"..CCCCCCCCCCC..",
		"..CCCCCCCCCCCc.",
		"..RRRRRRRRYYRr.",
		"..ccccccccVVVVV",
		".HHHSSSSSSShSS.",
		".HHSSSSSSSSESS.",
		".HSkSSSSSSSSSSS",
		".HSkkSSSSSBBSSS",
		".HSSSSSSSSSSWWw",
		"..SSSSSSSSSSSS.",
		"..sSSSSSSSSSSs.",
		"...sssssssssss.",
	],
}

HEAD_FRONT = {
	"tall": [
		".....LLLLLL.....",
		"...LLCCCCCCLL...",
		"..CCCCCCCCCCCC..",
		"..CCCCCYYCCCCC..",
		"..RRRRRYYRRRRR..",
		".VVVVVVVVVVVVVV.",
		"...hSSSSSSSSS...",
		"..kSEeSSSSEeSk..",
		"..kSSSSSSSSSSk..",
		"...SSSSssSSSS...",
		"...SSMMMMMMSS...",
		"...sSSS{}SSSs...",
		"....ssSSSSss....",
		"......ssss......",
	],
	"chubby": [
		".....LLLLLL.....",
		"...LLCCCCCCLL...",
		"..CCCCCCCCCCCC..",
		"..CCCCCYYCCCCC..",
		"..RRRRRYYRRRRR..",
		".VVVVVVVVVVVVVV.",
		"..hSSSSSSSSSSS..",
		".kSSEeSSSSEeSSk.",
		".kSSSSSSSSSSSSk.",
		".kSBBSSssSSBBSk.",
		"..SSSSSSSSSSSS..",
		"..sSSSS{}SSSSs..",
		"...sSSSSSSSSs...",
		".....ssssss.....",
	],
}


def put(img, x, y, c):
	x, y = int(round(x)), int(round(y))
	if 0 <= x < img.width and 0 <= y < img.height and c is not None:
		img.putpixel((x, y), c)


def rect(img, x, y, w, h, c):
	for yy in range(int(y), int(y + h)):
		for xx in range(int(x), int(x + w)):
			put(img, xx, yy, c)


def thick(img, a, b, c, w=3):
	"""Đoạn thẳng dày w px (tâm theo đoạn)."""
	(x0, y0), (x1, y1) = a, b
	n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
	r = (w - 1) / 2.0
	for i in range(n + 1):
		t = i / max(n, 1)
		x = x0 + (x1 - x0) * t
		y = y0 + (y1 - y0) * t
		for dy in range(-int(math.ceil(r)), int(math.ceil(r)) + 1):
			for dx in range(-int(math.ceil(r)), int(math.ceil(r)) + 1):
				if dx * dx + dy * dy <= r * r + 0.6:
					put(img, x + dx, y + dy, c)


def grid(img, ox, oy, rows, mouth=None):
	for j, row in enumerate(rows):
		i = 0
		col = 0
		while i < len(row):
			ch = row[i]
			if ch == "{" or ch == "}":
				c = mouth[0] if ch == "{" else mouth[1]
				if c is not None:
					put(img, ox + col, oy + j, c)
			elif ch not in ". ":
				put(img, ox + col, oy + j, P[ch])
			i += 1
			col += 1


def outline(img, color=OUTLINE):
	src = img.load()
	out = img.copy()
	dst = out.load()
	w, h = img.size
	for y in range(h):
		for x in range(w):
			if src[x, y][3] >= 128:
				continue
			for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
				nx, ny = x + dx, y + dy
				if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] >= 128:
					dst[x, y] = color
					break
	return out


def cell_from(img):
	"""Đặt hình sao cho đáy giày ở FOOT_Y, rồi viền."""
	box = img.getbbox()
	cell = Image.new("RGBA", (CELL_W, CELL_H), CLEAR)
	cell.alpha_composite(img, (0, FOOT_Y - box[3]))
	return outline(cell)


# ---------------------------------------------------------------- cơ thể

BUILD = {
	# đỉnh đầu, chiều cao thân, rộng thân (nghiêng), rộng thân (trước), đùi, cẳng, nửa bụng
	"tall": dict(head_top=4, torso_h=13, side_w=8, front_w=12, thigh=8, shin=8, belly=0),
	"chubby": dict(head_top=10, torso_h=12, side_w=11, front_w=16, thigh=6, shin=6, belly=2),
}


def leg(img, hip, thigh_a, bend, L1, L2, col, shade, near):
	a = math.radians(thigh_a)
	knee = (hip[0] + L1 * math.sin(a), hip[1] + L1 * math.cos(a))
	b = math.radians(thigh_a - bend)
	foot = (knee[0] + L2 * math.sin(b), knee[1] + L2 * math.cos(b))
	thick(img, hip, knee, col, 3)
	thick(img, knee, foot, col, 3)
	# nếp gấp bóng phía sau cẳng
	put(img, knee[0] - 1, knee[1] + 1, shade)
	# giày mũi chĩa phải
	fx, fy = int(round(foot[0])), int(round(foot[1]))
	rect(img, fx - 2, fy + 1, 5, 2, P["K"])
	put(img, fx + 3, fy + 2, P["K"])
	if near:
		put(img, fx - 1, fy + 1, P["k2"])
		put(img, fx, fy + 1, P["k2"])
	return foot


def torso_side(img, x0, top, w, h, belly, lean):
	"""Thân áo nhìn ngang (quay phải), nghiêng tới theo lean px."""
	for r in range(h):
		shift = int(round(lean * (1 - r / max(h - 1, 1))))
		bulge = 0
		if belly:
			t = (r - h * 0.35) / (h * 0.65)
			bulge = int(round(belly * max(0.0, 1 - abs(t - 0.5) * 2)))
		for k in range(w + bulge):
			x = x0 + shift + k
			c = P["G"]
			if k == 0:
				c = P["D"]
			elif k == 1:
				c = P["d"]
			elif k >= w + bulge - 2:
				c = P["g"]
			put(img, x, top + r, c)
	# cầu vai (vàng nhạt) + ve áo đỏ ở cổ phía trước + túi ngực
	sh = int(round(lean))
	rect(img, x0 + sh + 1, top, w - 3, 1, P["L"])
	put(img, x0 + sh + 2, top, P["y"])
	rect(img, x0 + sh + w - 3, top, 2, 2, P["R"])
	put(img, x0 + sh + w - 2, top + 2, P["r"])
	px = x0 + int(round(lean * 0.6)) + w - 5
	rect(img, px, top + 4, 3, 1, P["D"])
	rect(img, px, top + 5, 3, 2, P["d"])
	put(img, px + 1, top + 5, P["Y"])
	# thắt lưng da + khoá
	rect(img, x0, top + h - 2, w + belly, 2, P["T"])
	rect(img, x0, top + h - 2, w + belly, 1, P["t"])
	put(img, x0 + w + belly - 2, top + h - 2, P["Y"])
	put(img, x0 + w + belly - 2, top + h - 1, P["y"])


def arm(img, shoulder, hand, sleeve, shade):
	thick(img, shoulder, hand, sleeve, 3)
	hx_, hy = int(round(hand[0])), int(round(hand[1]))
	rect(img, hx_ - 1, hy - 1, 3, 3, P["S"])
	put(img, hx_ + 1, hy + 1, P["s"])
	return hand


RUN_LEGS = [(38, 15), (8, 70), (-34, 35), (4, 8)]


def police_run(kind, frame):
	b = BUILD[kind]
	img = Image.new("RGBA", (CELL_W, CELL_H + 12), CLEAR)
	cx = 13
	bob = -1 if frame in (0, 2) else 0
	head_top = b["head_top"] + bob + 2
	head_rows = HEAD_SIDE[kind]
	torso_top = head_top + len(head_rows) - 1
	hip = (cx + 1, torso_top + b["torso_h"])
	lean = 2.0
	# chân xa (tối) trước, rồi tay sau
	fa, fb = RUN_LEGS[(frame + 2) % 4]
	leg(img, hip, fa, fb, b["thigh"], b["shin"], P["p"], P["p"], False)
	sh = (cx + 2 + lean, torso_top + 2)
	back_swing = [(-6, 6), (-2, 8), (5, 6), (1, 8)][frame]
	arm(img, sh, (sh[0] + back_swing[0], sh[1] + back_swing[1]), P["D"], P["D"])
	na, nb = RUN_LEGS[frame]
	leg(img, hip, na, nb, b["thigh"], b["shin"], P["P"], P["p"], True)
	torso_side(img, cx - b["side_w"] // 2 + 1, torso_top, b["side_w"], b["torso_h"], b["belly"], lean)
	grid(img, cx - 6 + int(lean), head_top, head_rows)
	# tay trước chỉ thẳng tới (nhấp nhô theo bước)
	reach = (sh[0] + 10, sh[1] + 1 + (1 if frame % 2 else 0))
	arm(img, (sh[0] + 1, sh[1]), reach, P["d"], P["D"])
	put(img, reach[0] + 2, reach[1], P["S"])   # ngón trỏ
	return cell_from(img)


def police_notebook(kind):
	b = BUILD[kind]
	img = Image.new("RGBA", (CELL_W, CELL_H + 12), CLEAR)
	cx = 14
	head_rows = HEAD_SIDE[kind]
	head_top = b["head_top"] + 2
	torso_top = head_top + len(head_rows) - 1
	hip = (cx, torso_top + b["torso_h"])
	leg(img, (hip[0] - 1, hip[1]), -3, 0, b["thigh"], b["shin"], P["p"], P["p"], False)
	leg(img, (hip[0] + 1, hip[1]), 3, 0, b["thigh"], b["shin"], P["P"], P["p"], True)
	torso_side(img, cx - b["side_w"] // 2, torso_top, b["side_w"], b["torso_h"], b["belly"], 0)
	grid(img, cx - 7, head_top, [row.replace("W", "S").replace("w", ".") for row in head_rows])
	# sổ biên bản xanh trước ngực + bút
	bx, by = cx + b["side_w"] // 2 - 1, torso_top + 3
	rect(img, bx, by, 7, 8, P["N"])
	rect(img, bx + 1, by + 1, 5, 6, P["n"])
	for k in range(3):
		rect(img, bx + 2, by + 2 + k * 2, 3, 1, P["w"])
	put(img, bx, by, P["o"])
	arm(img, (cx + 1, torso_top + 2), (bx + 1, by + 7), P["d"], P["D"])
	put(img, bx + 7, by + 2, P["E"])
	put(img, bx + 7, by + 3, P["E"])
	put(img, bx + 7, by + 4, P["Y"])
	return cell_from(img)


def police_front(kind, mode):
	"""mode: whistle / talk / scratch."""
	b = BUILD[kind]
	img = Image.new("RGBA", (CELL_W, CELL_H + 12), CLEAR)
	cx = 16
	head_rows = HEAD_FRONT[kind]
	head_top = b["head_top"] + 2
	torso_top = head_top + len(head_rows) - 1
	fw = b["front_w"]
	x0 = cx - fw // 2
	th = b["torso_h"]
	# chân + giày
	leg_len = b["thigh"] + b["shin"]
	lw = fw // 2 - 1
	for side, x in ((0, x0 + 1), (1, cx + 1)):
		rect(img, x, torso_top + th, lw, leg_len, P["P"])
		rect(img, x + (lw - 1 if side == 0 else 0), torso_top + th + 2, 1, leg_len - 2, P["p"])
		rect(img, x - (1 if side == 0 else 0), torso_top + th + leg_len, lw + 1, 2, P["K"])
		put(img, x + 1, torso_top + th + leg_len, P["k2"])
	rect(img, x0 + 1, torso_top + th, fw - 2, 2, P["P"])
	# thân áo
	for r in range(th):
		bulge = 0
		if b["belly"] and th * 0.4 < r < th - 2:
			bulge = 1
		for k in range(-bulge, fw + bulge):
			c = P["G"]
			if k <= 0:
				c = P["g"]
			elif k >= fw - 2:
				c = P["d"]
			put(img, x0 + k, torso_top + r, c)
	# cổ áo chữ V + ve đỏ + cầu vai + túi + nút
	put(img, cx - 1, torso_top, P["S"])
	put(img, cx, torso_top, P["S"])
	put(img, cx, torso_top + 1, P["s"])
	rect(img, cx - 3, torso_top, 2, 2, P["R"])
	rect(img, cx + 1, torso_top, 2, 2, P["R"])
	rect(img, x0, torso_top, 3, 1, P["L"])
	rect(img, x0 + fw - 3, torso_top, 3, 1, P["L"])
	for px in (x0 + 2, x0 + fw - 5):
		rect(img, px, torso_top + 3, 3, 1, P["D"])
		rect(img, px, torso_top + 4, 3, 2, P["d"])
		put(img, px + 1, torso_top + 3, P["Y"])
	for k in range(3, th - 2, 3):
		put(img, cx, torso_top + k, P["Y"])
	rect(img, x0 - (1 if b["belly"] else 0), torso_top + th - 2, fw + (2 if b["belly"] else 0), 2, P["T"])
	rect(img, cx - 1, torso_top + th - 2, 3, 2, P["Y"])
	put(img, cx, torso_top + th - 1, P["y"])
	# tay
	arm_h = th - 1
	rect(img, x0 - 3, torso_top + 1, 3, arm_h, P["d"])
	rect(img, x0 - 3, torso_top + 1, 1, arm_h, P["g"])
	rect(img, x0 - 3, torso_top + 1 + arm_h, 3, 2, P["S"])
	if mode == "scratch":
		thick(img, (x0 + fw + 1, torso_top + 1), (x0 + fw + 1, head_top + 6), P["d"], 3)
		rect(img, x0 + fw - 1, head_top + 3, 3, 3, P["S"])
		put(img, x0 + fw - 4, head_top + 1, P["W"])  # giọt mồ hôi
		put(img, x0 + fw - 4, head_top + 2, P["w"])
	else:
		rect(img, x0 + fw, torso_top + 1, 3, arm_h, P["d"])
		rect(img, x0 + fw + 2, torso_top + 1, 1, arm_h, P["D"])
		rect(img, x0 + fw, torso_top + 1 + arm_h, 3, 2, P["S"])
	# đầu (miệng theo kiểu)
	mouth = {"whistle": (P["W"], P["w"]), "talk": (P["m"], P["m"]), "scratch": (P["s"], P["s"])}[mode]
	grid(img, cx - 8, head_top, head_rows, mouth)
	if mode == "whistle":
		# dây còi vàng xuống túi
		for k in range(4):
			put(img, cx + 1 + k // 2, torso_top + k, P["Y"])
	return cell_from(img)


def police_sheet():
	rows = []
	for kind in ("tall", "chubby"):
		frames = [police_run(kind, k) for k in range(4)]
		frames += [police_front(kind, "whistle"), police_front(kind, "talk"), police_front(kind, "scratch"),
			police_notebook(kind)]
		row = Image.new("RGBA", (CELL_W * len(frames), CELL_H), CLEAR)
		for i, f in enumerate(frames):
			row.alpha_composite(f, (i * CELL_W, 0))
		rows.append(row)
	out = Image.new("RGBA", (rows[0].width, CELL_H * 2), CLEAR)
	out.alpha_composite(rows[0], (0, 0))
	out.alpha_composite(rows[1], (0, CELL_H))
	return out


def main():
	sheet = police_sheet()
	os.makedirs(OUT, exist_ok=True)
	sheet.save(os.path.join(OUT, "police.png"))
	if len(sys.argv) > 1:
		bg = Image.new("RGBA", sheet.size, (120, 160, 110, 255))
		bg.alpha_composite(sheet)
		bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(sys.argv[1])
	print("OK police.png", sheet.size)


if __name__ == "__main__":
	main()
