"""Ảnh so sánh trước/sau (×2, nearest) cho stall / lottery / class, có ghép nhân vật đúng vị trí trong game.

Chạy:  python tools/art/minigame_hd/preview_town.py stall lottery class
Ghi:   D:/GameArt/_plan/minigame_hd/<page>_before_after.png
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ART = os.path.join(ROOT, "game", "art")
ORIG = "D:/GameArt/_plan/minigame_hd/orig"
OUTD = "D:/GameArt/_plan/minigame_hd"


def ld(p):
	return Image.open(p).convert("RGBA")


def foot(dst, im, x, y):
	dst.alpha_composite(im, (int(x - im.width // 2), int(y - im.height)))


def hero(i):
	return ld(os.path.join(ART, "player_sheet_v2.png")).crop((64 * i, 0, 64 * i + 64, 64))


def npc(n):
	return ld(os.path.join(ART, "npc", n + ".png"))


def frame(im, n, i):
	w = im.width // n
	return im.crop((w * i, 0, w * i + w, im.height))


def scene(page, d):
	g = lambda n: ld(os.path.join(d, n + ".png"))
	bg = g("bg")
	if page == "stall":
		foot(bg, npc("ba_lan"), 232, 160)
		bg.alpha_composite(hero(0), (int(44 + 18 - 32), 160 - 58))
		bg.alpha_composite(g("counter"))
		for i, x in enumerate([44, 92, 140, 188]):
			foot(bg, g("dish_%d" % i), x, 149)
		for x, n in zip([290, 318, 346], ["crowd_1", "co_thao", "crowd_3"]):
			foot(bg, npc(n), x, 198)
	elif page == "lottery":
		foot(bg, g("seller"), 206, 174)
		bg.alpha_composite(hero(16), (100 - 32, 196 - 58))
		t = g("ticket")
		for i in range(5):
			y = 194 - (10 if i == 2 else 0) + abs(i - 2) * 4
			foot(bg, t, 80 + i * 56, y)
	elif page == "class":
		fan = g("fan")
		foot(bg, frame(fan, 2, 0), 36, 12)
		foot(bg, npc("lady"), 334, 150)
		kids = g("kids")
		k = 0
		for y, xs in [(176, [44, 96, 148, 244, 296, 348]), (204, [22, 76, 130, 254, 310, 364])]:
			for x in xs:
				foot(bg, frame(kids, 4, (k * 7 + 3) % 4), x, y + 2)
				k += 1
		bg.alpha_composite(hero(8), (194 - 32, 222 - 58))
		bg.alpha_composite(g("desks"))
		c = g("card")
		for p in [(90, 70), (194, 70), (90, 94), (194, 94)]:
			bg.alpha_composite(c, (p[0] - 1, p[1] - 1))
	return bg


def scene_checkmode(d):
	g = lambda n: ld(os.path.join(d, n + ".png"))
	bg = g("bg")
	foot(bg, g("seller"), 206, 174)
	bg.alpha_composite(hero(16), (100 - 32, 196 - 58))
	bg.alpha_composite(g("result_board"), (92, 36))
	dr = ImageDraw.Draw(bg)
	for i in range(6):
		x = 105 + i * 30
		dr.rectangle([x - 1, 61, x + 26, 96], fill=(77, 64, 51, 255))
		dr.rectangle([x, 62, x + 25, 95], fill=(255, 250, 230, 255))
	foot(bg, g("ticket"), 192, 190)
	c = g("coin")
	bg.alpha_composite(c, (105 + 13 + 6 - 6, 62 + 17 + 8 - 6))
	return bg


def props_sheet(d, names, scale=4):
	ims = [ld(os.path.join(d, n + ".png")) for n in names]
	w = sum(i.width * scale + 8 for i in ims)
	h = max(i.height * scale for i in ims)
	out = Image.new("RGBA", (w, h + 4), (70, 62, 74, 255))
	x = 0
	for i in ims:
		out.alpha_composite(i.resize((i.width * scale, i.height * scale), Image.NEAREST), (x, h - i.height * scale))
		x += i.width * scale + 8
	return out


PROPS = {"stall": ["dish_0", "dish_1", "dish_2", "dish_3"],
	"lottery": ["ticket", "coin", "result_board", "seller"],
	"class": ["kids", "kid_hand", "fan", "card", "card_sel"]}


def build(page):
	new = os.path.join(ART, "minigames", page)
	old = os.path.join(ORIG, page)
	rows = [scene(page, old), scene(page, new)]
	if page == "lottery":
		rows += [scene_checkmode(old), scene_checkmode(new)]
	rows = [r.resize((r.width * 2, r.height * 2), Image.NEAREST) for r in rows]
	pa, pb = props_sheet(old, PROPS[page]), props_sheet(new, PROPS[page])
	W = max(r.width for r in rows + [pa, pb])
	H = sum(r.height + 6 for r in rows) + pa.height + pb.height + 12
	out = Image.new("RGBA", (W, H), (40, 36, 44, 255))
	y = 0
	for r in rows:
		out.alpha_composite(r, (0, y))
		y += r.height + 6
	out.alpha_composite(pa, (0, y))
	y += pa.height + 6
	out.alpha_composite(pb, (0, y))
	out.save(os.path.join(OUTD, page + "_before_after.png"))
	# riêng ảnh mới ×3 để xem chi tiết
	n = rows[1]
	return out


if __name__ == "__main__":
	for p in sys.argv[1:] or ["stall", "lottery", "class"]:
		build(p)
		print("preview", p)
