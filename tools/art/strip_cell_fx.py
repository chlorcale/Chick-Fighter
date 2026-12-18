"""Xoá lớp "nền hiệu ứng" vẽ trong ô sheet của vài siêu chiêu, để engine vẽ hiệu ứng đó TOÀN MÀN HÌNH (screen_fx).

Art Gà ác cao bồi vẽ nền tím + vệt dọc (Ngưng Đọng Thời Gian) và viền tối đỏ (Mắt Tử Thần) phủ kín ô 160×96 – trong
trận chỉ thấy một hình chữ nhật quanh con gà. Script này xoá đúng các pixel lớp nền đó (màu cố định, bán trong suốt),
giữ con gà, hào quang, vòng đồng hồ, tâm ngắm. Gà chọi (Thiên Cước Hỏa Long) cũng vậy: nền đỏ sậm + khung chớp sáng.
Chạy lại sau mỗi lần build_fighter_sheet.py cho kit ac / choi (idempotent):

	python tools/art/strip_cell_fx.py [project_root]
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image

# kit → [(tag, [màu RGB của lớp nền])]
STRIP = {
	"ac": [
		("SUP_NgungDongThoiGian", [(70, 40, 120), (170, 120, 250)]),
		("SUP_MatTuThan", [(40, 0, 10)]),
	],
	# Gà chọi: nền đỏ sậm (Thiên Cước Hỏa Long) + khung chớp sáng vàng nhạt lúc giáng cước
	"choi": [
		("SUP_ThienCuocHoaLong", [(40, 0, 6), (255, 220, 160)]),
	],
}


def strip(root: str, kit: str, rules) -> int:
	base = os.path.join(root, "game", "art", "fighters")
	meta = json.load(open(os.path.join(base, kit + ".json"), encoding="utf-8"))
	path = os.path.join(base, kit + "_sheet.png")
	sheet = Image.open(path).convert("RGBA")
	px = sheet.load()
	cw, ch = meta["cell"]
	cols = meta["cols"]
	removed = 0
	for tag, colors in rules:
		a, b = meta["tags"][tag]
		colors = set(colors)
		for f in range(a, b + 1):
			i = f - 1
			x0, y0 = (i % cols) * cw, (i // cols) * ch
			for y in range(y0, y0 + ch):
				for x in range(x0, x0 + cw):
					p = px[x, y]
					if 0 < p[3] < 255 and p[:3] in colors:
						px[x, y] = (0, 0, 0, 0)
						removed += 1
	sheet.save(path)
	return removed


def main(argv: list[str]) -> int:
	root = os.path.abspath(argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(__file__), "..", ".."))
	for kit, rules in STRIP.items():
		print(f"{kit}: removed {strip(root, kit, rules)} px")
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv))
