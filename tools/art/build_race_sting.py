"""Chai Sting đỏ (nước tăng lực) pixel-art cho màn đua xe: vật phẩm trên đường + biểu tượng bốc ga trên HUD.

Ghi game/art/race/sting_bottle.png: dải 4 khung 10×20 px (không đệm), theo thứ tự
  0 = lớp sau (chai rỗng: thủy tinh/ nhựa trong, nắp, nhãn mờ)     – HUD vẽ trước
  1 = lớp nước (chỉ các điểm nước đỏ)                              – HUD cắt từ đáy lên theo mức đầy
  2 = lớp trước (viền, nhãn, nắp, vệt sáng)                        – HUD vẽ sau cùng
  3 = chai đầy (0 + 1 + 2 ghép sẵn)                                – vật phẩm trên đường
Bảng màu ấm, viền nâu đỏ đậm (không đen tuyền) kiểu Stardew Valley.

Chạy:  python tools/art/build_race_sting.py <project_root>
"""
from __future__ import annotations

import os
import sys

from PIL import Image

W, H = 10, 20

# Mỗi ký tự = một điểm ảnh. Lớp: F = trước, L = nước, B = sau.
GRID = [
	"...oooo...",
	"..okYYko..",
	"..okYYWo..",
	"..oooooo..",
	"...oaao...",
	"..oaaaao..",
	".ohLLLLlo.",
	"ohLLLLLLlo",
	"ogLLLLLLlo",
	"oyyyyyyyyo",
	"orYrYYrYro",
	"orYrYrrYro",
	"oyyyyyyyyo",
	"ohLLLLLLlo",
	"ogLLLLLLlo",
	"ohLLLLLLlo",
	"ohLLLLLLlo",
	"ohLLLLLLlo",
	".olLlLlLo.",
	"..oooooo..",
]

PAL = {
	# lớp trước
	"o": ((74, 18, 24, 255), "F"),     # viền nâu đỏ đậm
	"Y": ((255, 214, 80, 255), "F"),   # vàng kim (nắp, chữ trên nhãn)
	"k": ((190, 120, 36, 255), "F"),   # bóng nắp
	"W": ((255, 247, 214, 255), "F"),  # đốm sáng nắp
	"y": ((236, 170, 48, 255), "F"),   # viền nhãn vàng cam
	"r": ((128, 14, 30, 255), "F"),    # nền nhãn đỏ rượu
	"g": ((255, 236, 228, 255), "F"),  # vệt sáng trên thân chai
	# lớp nước
	"L": ((222, 30, 40, 255), "L"),
	"l": ((150, 14, 30, 255), "L"),
	"h": ((255, 112, 96, 255), "L"),
	# lớp sau: cổ chai không có nước
	"a": ((226, 236, 238, 150), "B"),
}
EMPTY_GLASS = {  # điểm nước khi chai rỗng → nhựa trong mờ
	"L": (214, 226, 230, 90),
	"l": (170, 186, 194, 120),
	"h": (240, 246, 248, 120),
}


def build() -> Image.Image:
	assert len(GRID) == H and all(len(r) == W for r in GRID), [len(r) for r in GRID]
	sheet = Image.new("RGBA", (W * 4, H), (0, 0, 0, 0))
	px = sheet.load()
	for y, row in enumerate(GRID):
		for x, ch in enumerate(row):
			if ch == ".":
				continue
			color, layer = PAL[ch]
			if layer == "F":
				px[2 * W + x, y] = color
			elif layer == "L":
				px[1 * W + x, y] = color
				px[0 * W + x, y] = EMPTY_GLASS[ch]
			else:
				px[0 * W + x, y] = color
			# khung 3 = chai đầy
			if layer in ("F", "L") or ch == "a":
				px[3 * W + x, y] = color
	return sheet


def main() -> None:
	if len(sys.argv) < 2:
		print(__doc__)
		sys.exit(1)
	out_dir = os.path.join(sys.argv[1], "game", "art", "race")
	os.makedirs(out_dir, exist_ok=True)
	path = os.path.join(out_dir, "sting_bottle.png")
	build().save(path)
	print("wrote", path)


if __name__ == "__main__":
	main()
