"""Ảnh so sánh trước/sau cho các trang site, kite, garden, hammock (chỉ để kiểm tra, không dùng trong game).

Chạy:  python tools/art/minigame_hd/preview_skgh.py site kite garden hammock
Ghi:   D:/GameArt/_plan/minigame_hd/<trang>_before_after.png
  hàng 1: nền cũ | nền mới (×2)    hàng 2: cảnh ghép thử (mới, có sprite đặt theo toạ độ trong code) | ghép thử cũ
  hàng 3+: từng prop cũ (trên) / mới (dưới), ×4
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / "game" / "art" / "minigames"
ORIG = Path("D:/GameArt/_plan/minigame_hd/orig")
DST = Path("D:/GameArt/_plan/minigame_hd")
HERO = Image.open(ROOT / "game" / "art" / "player_sheet_v2.png").convert("RGBA")
HERO_FOOT = (32, 58)


def load(d: Path, name: str) -> Image.Image:
	return Image.open(d / f"{name}.png").convert("RGBA")


def frame(im: Image.Image, n: int, i: int) -> Image.Image:
	w = im.width // n
	return im.crop((w * i, 0, w * i + w, im.height))


def foot(dst: Image.Image, im: Image.Image, x: float, y: float) -> None:
	dst.alpha_composite(im, (int(x - im.width // 2), int(y - im.height)))


def hero(dst: Image.Image, i: int, x: float, y: float) -> None:
	dst.alpha_composite(HERO.crop((64 * i, 0, 64 * i + 64, 64)), (int(x - HERO_FOOT[0]), int(y - HERO_FOOT[1])))


def mock(page: str, d: Path) -> Image.Image:
	bg = load(d, "bg")
	if page == "site":
		dr = ImageDraw.Draw(bg)
		for bay, n in [(95, 2), (195, 5), (295, 0)]:
			x0 = bay - 45
			for k in range(n):
				y = 96 - 12 - 5 * (k + 1)
				dr.rectangle([x0 - 1, y - 1, x0 + 90, y + 4], fill=(217, 194, 158))
				x = x0 - (0 if k % 2 == 0 else 5)
				m = 0
				while x < x0 + 90:
					a, b = max(x, x0), min(x + 9, x0 + 90)
					dr.rectangle([a, y, b - 1, y + 3], fill=(181, 82, 59) if (m + k) % 3 else (199, 102, 71))
					dr.rectangle([a, y, b - 1, y], fill=(224, 140, 107))
					x += 10
					m += 1
		foot(bg, frame(load(d, "mixer"), 2, 0), 350, 196)
		foot(bg, load(d, "wheelbarrow"), 270, 200)
		foot(bg, frame(load(d, "worker"), 2, 1), 195, 96)
		foot(bg, frame(load(d, "worker"), 2, 0), 95, 96)
		hero(bg, 8, 195, 204)
		foot(bg, load(d, "pile"), 34, 206)
		br = load(d, "brick")
		bg.alpha_composite(br, (240, 120))
		bg.alpha_composite(load(d, "broken"), (100, 204))
	elif page == "kite":
		foot(bg, load(d, "friend"), 30, 180)
		hero(bg, 8, 64, 178)
		k = frame(load(d, "kite"), 2, 0)
		bg.alpha_composite(k, (170 - k.width // 2, 80 - k.height // 2))
		dr = ImageDraw.Draw(bg)
		dr.line([(70, 152), (170, 84)], fill=(250, 250, 240), width=1)
		b = frame(load(d, "bird"), 2, 0)
		for i in range(3):
			bg.alpha_composite(b, (250 + i * 14, 40 + (i % 2) * 7))
	elif page == "garden":
		soil = load(d, "soil")
		kinds = ["rau_muong", "cai_ngot", "dua_leo", "ot", "bi_do", "kho_qua"]
		for i in range(21):
			c, r = i % 7, i // 7
			tl = (168 + c * 22, 94 + r * 22)
			f = 0 if r == 0 and c > 3 else (2 if (i % 3 == 0) else 1)
			bg.alpha_composite(frame(soil, 3, f), tl)
			if f:
				cr = frame(load(d, "crop_" + kinds[i % 6]), 5, (i * 2) % 5)
				foot(bg, cr, tl[0] + 11, tl[1] + 19)
		hero(bg, 4, 120, 150)
	elif page == "hammock":
		hm = frame(load(d, "hammock"), 3, 1)
		bg.alpha_composite(hm, (192 - hm.width // 2, 98))
	return bg


def x2(im: Image.Image, s: int = 2) -> Image.Image:
	return im.resize((im.width * s, im.height * s), Image.NEAREST)


def props_pairs(old_d: Path, new_d: Path, names, maxw: int = 1548) -> Image.Image:
	"""Mỗi prop: cũ (trên) / mới (dưới), ×4 (×3 nếu rộng), xếp thành dòng."""
	cells = []
	for n in names:
		o, nw = load(old_d, n), load(new_d, n)
		s = 4 if nw.width * 4 <= maxw else 3
		o, nw = x2(o, s), x2(nw, s)
		cell = Image.new("RGBA", (max(o.width, nw.width), o.height + nw.height + 6), (78, 92, 96, 255))
		cell.alpha_composite(o, (0, 0))
		cell.alpha_composite(nw, (0, o.height + 6))
		cells.append(cell)
	rows, row, w = [], [], 0
	for c in cells:
		if row and w + c.width > maxw:
			rows.append(row)
			row, w = [], 0
		row.append(c)
		w += c.width + 10
	if row:
		rows.append(row)
	hh = sum(max(c.height for c in r) + 10 for r in rows)
	out = Image.new("RGBA", (maxw, hh), (30, 30, 36, 255))
	y = 0
	for r in rows:
		x = 0
		for c in r:
			out.alpha_composite(c, (x, y))
			x += c.width + 10
		y += max(c.height for c in r) + 10
	return out


def build(page: str) -> Path:
	new_d = ART / page
	old_d = ORIG / page
	names = sorted(p.stem for p in new_d.glob("*.png") if p.stem != "bg")
	top = [x2(load(old_d, "bg")), x2(load(new_d, "bg"))]
	mid = [x2(mock(page, new_d)), x2(mock(page, old_d))]
	pp = props_pairs(old_d, new_d, names)
	W = 768 * 2 + 12
	H = 432 * 2 + 24 + pp.height
	out = Image.new("RGBA", (W, H), (30, 30, 36, 255))
	out.alpha_composite(top[0], (0, 0))
	out.alpha_composite(top[1], (780, 0))
	out.alpha_composite(mid[0], (0, 444))
	out.alpha_composite(mid[1], (780, 444))
	out.alpha_composite(pp, (0, 888))
	p = DST / f"{page}_before_after.png"
	out.save(p)
	return p


if __name__ == "__main__":
	for pg in sys.argv[1:] or ["site", "kite", "garden", "hammock"]:
		print(build(pg))
