# -*- coding: utf-8 -*-
"""Đóng gói NHÀ BÊN CẠNH + VƯỜN RAU (vẽ tay: D:/GameArt/NhaKeBen_VuonRau.aseprite) và CÂY TRỒNG THEO GIAI ĐOẠN
(D:/GameArt/CayTrong_GiaiDoan.aseprite) cho game/home/neighbor_scene.gd.

Quy trình (chạy lại được, KHÔNG BAO GIỜ ghi đè file .aseprite):
  1. Aseprite CLI + tools/art/export_neighbor_house.lua xuất từng layer (frame 1) ra thư mục tạm.
  2. NHÀ (912×592):
     - 00_Ground + 02_Decor_Duo (kể cả lớp bóng 70 % đã nhân độ mờ) → neighbor/ground.png. Rau vẽ sẵn trên luống
       (layer luong_N_… trừ luong_N_dat_xoi) bị BỎ: rau thật do game vẽ theo FarmState.
     - Mỗi layer 03_Object → obj_<tên>.png cắt sát + gốc y-sort = đáy điểm ảnh đục (ngạch cửa, bậc thềm → sát nền).
     - Mỗi layer 04_Above → above_<tên>.png (vẽ trên người chơi; làm trong khi người chơi đứng dưới).
     - 05_Collision (ẩn) → collision.png (alpha > 0 = đặc). Mở thêm OPENINGS: hiên ↔ vườn (art vẽ lối đất thông, layer
       va chạm có vạch chặn dọc mép hiên x 576–585).
     - 07_Interact (ẩn): vung_dat_trong_rau_32px → 3 luống × 7 ô 32×32 (PLOTS, thứ tự hàng trên→dưới, trái→phải);
       võng, sọt bán rau, chỗ lấy nước (lu hiên + giếng/lu tưới), lối ra (cửa chính + cổng vườn) → ZONES.
     - 06_Guide: đo chiều cao bóng người mẫu (57 px như nhà chính → người chơi phóng ×4/3).
  3. CÂY TRỒNG (ô 32×48, neo đáy ô đất 32×32): crops/crops.png = mỗi hàng một loại cây × 5 giai đoạn (0 hạt … 4 chín).
     5 loại vẽ tay (rau muống, cải ngọt, cà chua, ớt, hành lá); 3 loại cũ chưa có art mới (dưa leo, bí đỏ, khổ qua) lấy
     dải 22×30 cũ (game/art/minigames/garden/crop_<id>.png, build_v6_life.py) đặt giữa-đáy ô.
     crops/soil.png = 5 biến thể × [khô, ướt]; crops/weeds.png = cỏ dại (cắt từ layer co_hoa_dai_vuon) rải lên luống
     chưa cuốc; crops/icon_<cây>.png = biểu tượng thu hoạch vẽ tay.
     Hàng hoá mới (cà chua, hành lá + gói hạt) → game/art/goods/<id>.png (gói hạt cùng kiểu build_v6_life.py).
  4. Sinh game/home/neighbor_house_data.gd (const – ĐỪNG SỬA TAY).

Chạy:  python tools/art/build_neighbor_house.py                (ghi game/art/home/neighbor/ + neighbor_house_data.gd)
       python tools/art/build_neighbor_house.py --preview DIR  (ghi thêm ảnh ghép + va chạm + luống vào DIR)
Tuỳ chọn môi trường: ASEPRITE, NEIGHBOR_ASE, CROPS_ASE.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "game", "art", "home", "neighbor")
CROPS_OUT = os.path.join(OUT, "crops")
GOODS_OUT = os.path.join(ROOT, "game", "art", "goods")
OLD_CROPS = os.path.join(ROOT, "game", "art", "minigames", "garden")
DATA = os.path.join(ROOT, "game", "home", "neighbor_house_data.gd")
LUA = os.path.join(ROOT, "tools", "art", "export_neighbor_house.lua")
ASEPRITE = os.environ.get("ASEPRITE", r"D:\aseprite\build\bin\aseprite.exe")
SOURCE = os.environ.get("NEIGHBOR_ASE", r"D:\GameArt\NhaKeBen_VuonRau.aseprite")
CROPS_SRC = os.environ.get("CROPS_ASE", r"D:\GameArt\CayTrong_GiaiDoan.aseprite")
RES = "res://game/art/home/neighbor/"

FLOOR = -100000
# Rau vẽ sẵn trên luống (không phải lớp đất) – game tự vẽ cây thật theo FarmState.
PREDRAWN_CROP = re.compile(r"^luong_\d_(?!dat_xoi)")
# Vật sát nền (luôn dưới người).
SORT_Y = {"nguong_cua_chinh": FLOOR, "bac_tam_cap_cua_chinh": FLOOR, "nguong_cua_hong": FLOOR}
# Lối thông hiên ↔ vườn (Rect x, y, w, h – toạ độ ảnh): giữa đầu dưới rào trái-trên (đáy y 150) và đầu trên rào
# trái-dưới (đỉnh y 362).
OPENINGS: list[tuple[int, int, int, int]] = [(574, 152, 14, 198)]
EXTRA_BLOCKS: list[tuple[int, int, int, int]] = []

# Cây trồng: thứ tự hàng trong CayTrong_GiaiDoan.aseprite (layer "N_<id>_giai_doan_0_4").
HAND_CROPS = ["rau_muong", "cai_ngot", "ca_chua", "ot", "hanh_la"]
OLD_CROP_IDS = ["dua_leo", "bi_do", "kho_qua"]
CELL_W, CELL_H = 32, 48
SHEET_COLS = 8          # 0 đất khô, 1 đất ướt, 2..6 giai đoạn 0..4, 7 sản phẩm
OUTL = (42, 26, 18, 255)
SEED_PAPER = {"hat_ca_chua": (240, 200, 176), "hat_hanh_la": (216, 232, 192)}


def run_export(src: str, tmp: str, aux: str) -> None:
	os.makedirs(os.path.join(tmp, "aux"), exist_ok=True)
	cmd = [ASEPRITE, "-b", src, "--script-param", "out=" + tmp, "--script-param", "aux=" + aux, "--script", LUA]
	subprocess.run(cmd, check=True)


def load_manifest(tmp: str):
	layers = []
	with open(os.path.join(tmp, "manifest.tsv"), encoding="utf-8") as f:
		for line in f.read().splitlines():
			if not line.strip():
				continue
			p = line.split("\t")
			im = Image.open(os.path.join(tmp, "L%04d.png" % int(p[0]))).convert("RGBA")
			op = int(p[6])
			if op < 255:
				a = np.array(im)
				a[:, :, 3] = (a[:, :, 3].astype(np.int32) * op // 255).astype(np.uint8)
				im = Image.fromarray(a)
			layers.append({"group": p[1], "name": p[3], "im": im, "x": int(p[4]), "y": int(p[5])})
	aux = {}
	with open(os.path.join(tmp, "aux.tsv"), encoding="utf-8") as f:
		for line in f.read().splitlines():
			if not line.strip():
				continue
			p = line.split("\t")
			if int(p[3]) < 0:
				continue
			aux[p[2]] = (Image.open(os.path.join(tmp, "aux", "A%02d.png" % int(p[0]))).convert("RGBA"), int(p[3]), int(p[4]))
	with open(os.path.join(tmp, "size.txt")) as f:
		w, h, _n = map(int, f.read().split())
	return layers, aux, (w, h)


def full(im: Image.Image, x: int, y: int, size) -> Image.Image:
	c = Image.new("RGBA", size, (0, 0, 0, 0))
	c.paste(im, (x, y), im)
	return c


def components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
	lab, _n = ndimage.label(mask)
	out = []
	for s in ndimage.find_objects(lab):
		out.append((s[1].start, s[0].start, s[1].stop - s[1].start, s[0].stop - s[0].start))
	return out


def outline(im: Image.Image, col=OUTL) -> Image.Image:
	a = np.array(im)
	alpha = a[:, :, 3] > 0
	pad = np.pad(alpha, 1)
	h, w = alpha.shape
	grow = np.zeros_like(alpha)
	for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
		grow |= pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
	a[grow & ~alpha] = col
	return Image.fromarray(a)


def square(im: Image.Image) -> Image.Image:
	"""Đặt ảnh vào khung vuông (giữa-đáy) – biểu tượng hàng hoá vẽ vào ô vuông ở sạp chợ."""
	n = max(im.size)
	c = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	c.paste(im, ((n - im.width) // 2, n - im.height), im)
	return c


def seed_packet(pic: Image.Image, paper) -> Image.Image:
	"""Gói hạt giống 16×16 cùng kiểu build_v6_life.py: túi giấy, mép răng cưa, hình sản phẩm thu nhỏ 9×9."""
	a = np.zeros((16, 16, 4), dtype=np.uint8)
	a[1:16, 2:15] = tuple(paper) + (255,)
	dark = tuple(int(c * 0.75) for c in paper) + (255,)
	a[1:4, 2:15] = dark
	for x in range(3, 14, 2):
		a[2, x] = (255, 248, 224, 255)
	im = Image.fromarray(a, "RGBA")
	small = square(pic.crop(pic.getbbox())).resize((9, 9), Image.NEAREST)
	im.alpha_composite(small, (4, 5))
	return outline(im)


# =================================================================== nhà

def build_house(tmp: str, written: set, preview: str | None):
	layers, aux, size = load_manifest(tmp)
	W, H = size

	def save(im: Image.Image, name: str):
		im.save(os.path.join(OUT, name))
		written.add(name)

	def zone(layer: str):
		im, x, y = aux[layer]
		m = np.array(full(im, x, y, size))[:, :, 3] > 0
		return sorted(components(m), key=lambda r: (r[0], r[1]))

	soil_rows = sorted(zone("vung_dat_trong_rau_32px"), key=lambda r: r[1])
	plots = []
	for (x, y, w, h) in soil_rows:
		assert h == 32 and w % 32 == 0, ("luống không chia hết 32", x, y, w, h)
		for k in range(w // 32):
			plots.append((x + k * 32, y, 32, 32))
	plot_mask = np.zeros((H, W), dtype=bool)
	for (x, y, w, h) in plots:
		plot_mask[y:y + h, x:x + w] = True

	ground = Image.new("RGBA", size, (0, 0, 0, 255))
	content = None
	objects, above = [], []
	weeds_src = None
	for L in layers:
		name, group = L["name"], L["group"]
		if PREDRAWN_CROP.match(name):
			continue
		frame = full(L["im"], L["x"], L["y"], size)
		if name != "nen_den_ngoai_nha":
			b = frame.getbbox()
			if b is not None:
				content = b if content is None else (min(content[0], b[0]), min(content[1], b[1]),
					max(content[2], b[2]), max(content[3], b[3]))
		if name == "co_hoa_dai_vuon":
			weeds_src = frame
		# trang trí nền lấn lên ô đất (bụi cỏ) → vật sát nền, vẽ TRÊN lớp đất của luống
		on_plot = group == "02_Decor_Duo" and bool((np.array(frame)[:, :, 3] > 0)[plot_mask].any())
		if group == "00_Ground" or (group == "02_Decor_Duo" and not on_plot):
			ground.alpha_composite(frame)
			continue
		box = frame.getbbox()
		if box is None:
			continue
		img = frame.crop(box)
		prefix = {"03_Object": "obj_", "04_Above": "above_", "02_Decor_Duo": "floor_"}.get(group)
		if prefix is None:
			print("  bỏ qua layer nhóm lạ:", group, name)
			continue
		fname = prefix + name + ".png"
		save(img, fname)
		entry = {"name": name, "tex": fname, "pos": (box[0], box[1]), "size": (box[2] - box[0], box[3] - box[1])}
		if group == "03_Object":
			entry["sort"] = SORT_Y.get(name, box[3])
			objects.append(entry)
		elif group == "02_Decor_Duo":
			entry["sort"] = FLOOR
			objects.append(entry)
		else:
			above.append(entry)
	save(ground.convert("RGB"), "ground.png")

	# va chạm
	cimg, cx, cy = aux["va_cham_tuong_do_vat"]
	solid = np.array(full(cimg, cx, cy, size))[:, :, 3] > 0
	for (x, y, w, h) in EXTRA_BLOCKS:
		solid[y:y + h, x:x + w] = True
	for (x, y, w, h) in OPENINGS:
		solid[y:y + h, x:x + w] = False
	save(Image.fromarray(np.where(solid, 255, 0).astype(np.uint8), "L"), "collision.png")

	cols = soil_rows[0][2] // 32
	zones = {
		"hammock": zone("diem_nam_vong_troi_thoi_gian"),
		"sale": zone("diem_ban_rau_kiem_tien"),
		"water": zone("diem_lay_nuoc_tuoi"),
		"exit": zone("cua_ra_vao_map"),
	}
	# bóng người mẫu: cao bao nhiêu
	gim, gx, gy = aux["guide_nhan_vat_64x64"]
	gm = np.array(full(gim, gx, gy, size))[:, :, 3] > 0
	heights = sorted(set(r[3] for r in components(gm)))
	print("guide figure heights:", heights)

	weeds = make_weeds(weeds_src)
	if preview:
		make_preview(preview, ground, objects, above, solid, plots, zones)
	return {"size": size, "content": content, "objects": objects, "above": above, "plots": plots,
		"rows": len(soil_rows), "cols": cols, "zones": zones, "guide": max(heights), "weeds": weeds}


def make_weeds(src: Image.Image, variants: int = 6) -> int:
	"""Cỏ dại cho luống chưa cuốc: cắt các bụi cỏ 9×8–9×10 (kèm chấm hoa trong khung) từ layer co_hoa_dai_vuon, rải
	3–4 bụi mỗi ô 32×32 (tất định). Trả số biến thể (dải ngang weeds.png)."""
	a = np.array(src)
	lab, _n = ndimage.label(a[:, :, 3] > 0, structure=np.ones((3, 3)))
	tufts = []
	for i, s in enumerate(ndimage.find_objects(lab)):
		h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
		if 8 <= w <= 10 and 7 <= h <= 10:
			tufts.append(Image.fromarray(a[s[0], s[1]].copy()))
	assert len(tufts) >= 4, "không tìm thấy bụi cỏ trong co_hoa_dai_vuon"
	rng = np.random.default_rng(11)
	strip = Image.new("RGBA", (32 * variants, 32), (0, 0, 0, 0))
	spots = [(3, 3), (18, 5), (8, 16), (21, 18), (12, 8), (4, 21)]
	for v in range(variants):
		order = rng.permutation(len(spots))[: 3 + (v % 2)]
		for k in order:
			t = tufts[int(rng.integers(len(tufts)))]
			sx, sy = spots[k]
			strip.alpha_composite(t, (v * 32 + min(sx, 32 - t.width), min(sy, 32 - t.height)))
	strip.save(os.path.join(CROPS_OUT, "weeds.png"))
	return variants


# =================================================================== cây trồng

def untilled(tile: Image.Image) -> Image.Image:
	"""Đất chưa cuốc (đất cứng, nén chặt): lấy ô đất khô, làm phẳng luống xới (kéo màu mỗi điểm về màu trung bình của
	hàng đó, giữ viền tối mép dưới) và hơi tối/xỉn hơn – cỏ dại rải lên bằng weeds.png."""
	a = np.array(tile).astype(np.float32)
	alpha = a[:, :, 3] > 0
	out = a.copy()
	h = a.shape[0]
	for y in range(h):
		row = alpha[y]
		if not row.any():
			continue
		mean = a[y][row][:, :3].mean(axis=0)
		edge = y >= h - 5 or y <= 1
		k = 0.25 if edge else 0.7
		out[y, :, :3] = a[y, :, :3] * (1.0 - k) + mean * k
	lum = out[:, :, :3].mean(axis=2, keepdims=True)
	out[:, :, :3] = (out[:, :, :3] * 0.8 + lum * 0.2) * 0.86
	# đốm sỏi/đất cục lấy từ điểm sáng nhất của ô gốc (giữ chút hạt sần)
	bright = a[:, :, :3].sum(axis=2) > np.percentile(a[:, :, :3].sum(axis=2)[alpha], 97)
	out[bright & alpha, :3] = a[bright & alpha, :3] * 0.85
	out[:, :, 3] = a[:, :, 3]
	return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def build_crops(tmp: str) -> dict:
	layers, _aux, size = load_manifest(tmp)
	by_name = {L["name"]: full(L["im"], L["x"], L["y"], size) for L in layers}
	n_hand = len(HAND_CROPS)
	rows = HAND_CROPS + OLD_CROP_IDS
	sheet = Image.new("RGBA", (CELL_W * 5, CELL_H * len(rows)), (0, 0, 0, 0))
	for i, cid in enumerate(HAND_CROPS):
		lay = by_name["%d_%s_giai_doan_0_4" % (i + 1, cid)]
		for st in range(5):
			cell = lay.crop(((2 + st) * CELL_W, i * CELL_H, (3 + st) * CELL_W, (i + 1) * CELL_H))
			sheet.alpha_composite(cell, (st * CELL_W, i * CELL_H))
		icon = by_name["%d_%s_thu_hoach_icon" % (i + 1, cid)]
		icon = icon.crop(icon.getbbox())
		icon.save(os.path.join(CROPS_OUT, "icon_%s.png" % cid))
	# cây cũ (dải 5 khung 22×30 của trang vườn cũ): giữa-đáy ô, chân cây ngang chân cây vẽ tay (2 px trên đáy ô đất)
	for j, cid in enumerate(OLD_CROP_IDS):
		strip = Image.open(os.path.join(OLD_CROPS, "crop_%s.png" % cid)).convert("RGBA")
		fw = strip.width // 5
		for st in range(5):
			fr = strip.crop((st * fw, 0, (st + 1) * fw, strip.height))
			ox = (CELL_W - fw) // 2
			oy = CELL_H - 6 - strip.height + 2
			sheet.alpha_composite(fr, (st * CELL_W + ox, (n_hand + j) * CELL_H + oy))
	sheet.save(os.path.join(CROPS_OUT, "crops.png"))
	# đất: 5 biến thể (hàng) × [khô, ướt, chưa cuốc]
	soil = Image.new("RGBA", (96, 32 * 5), (0, 0, 0, 0))
	dry, wet = by_name["dat_xoi_kho"], by_name["dat_xoi_uot_da_tuoi"]
	for v in range(5):
		y = v * CELL_H + 16
		d = dry.crop((0, y, 32, y + 32))
		soil.alpha_composite(d, (0, v * 32))
		soil.alpha_composite(wet.crop((32, y, 64, y + 32)), (32, v * 32))
		soil.alpha_composite(untilled(d), (64, v * 32))
	soil.save(os.path.join(CROPS_OUT, "soil.png"))
	# hàng hoá mới: cà chua, hành lá (+ gói hạt)
	for cid in ("ca_chua", "hanh_la"):
		icon = Image.open(os.path.join(CROPS_OUT, "icon_%s.png" % cid)).convert("RGBA")
		square(icon).save(os.path.join(GOODS_OUT, "%s.png" % cid))
		seed_packet(icon, SEED_PAPER["hat_" + cid]).save(os.path.join(GOODS_OUT, "hat_%s.png" % cid))
	# chân cây (hàng đục thấp nhất) của từng ô – để kiểm neo
	return {"rows": rows}


# =================================================================== dữ liệu GDScript

def gd_vec(x, y) -> str:
	return "Vector2(%d, %d)" % (x, y)


def gd_rect(r) -> str:
	return "Rect2i(%d, %d, %d, %d)" % tuple(r)


def write_data(h: dict, c: dict) -> None:
	out = []
	out.append("extends RefCounted")
	out.append("")
	out.append("## TỰ SINH bởi tools/art/build_neighbor_house.py từ NhaKeBen_VuonRau.aseprite + CayTrong_GiaiDoan.aseprite –")
	out.append("## ĐỪNG SỬA TAY. Toạ độ = px ảnh = px thế giới (gốc 0,0 góc trên trái). Ảnh trong %s" % RES)
	out.append("")
	out.append('const ART: String = "%s"' % RES)
	out.append("const SIZE: Vector2i = Vector2i(%d, %d)" % h["size"])
	c0 = h["content"]
	out.append("## Vùng có nét vẽ (bỏ nền tối ngoài nhà) – camera không ra ngoài vùng này.")
	out.append("const CONTENT: Rect2i = Rect2i(%d, %d, %d, %d)" % (c0[0], c0[1], c0[2] - c0[0], c0[3] - c0[1]))
	out.append("const FLOOR_SORT: int = %d" % FLOOR)
	out.append("## Chiều cao bóng người mẫu 06_Guide (px) – người chơi phóng cho khớp.")
	out.append("const GUIDE_HEIGHT: int = %d" % h["guide"])
	out.append("## Đồ vật y-sort: pos = góc trên trái, sort = gốc y-sort (FLOOR_SORT = sát nền).")
	out.append("const OBJECTS: Array[Dictionary] = [")
	for e in h["objects"]:
		out.append('\t{"name": "%s", "tex": "%s", "pos": %s, "size": %s, "sort": %d},' % (
			e["name"], e["tex"], gd_vec(*e["pos"]), gd_vec(*e["size"]), e["sort"]))
	out.append("]")
	out.append("## Lớp trên (mái hiên, dây phơi đồ, giàn bầu, lá chuối): làm trong khi người chơi đứng dưới.")
	out.append("const ABOVE: Array[Dictionary] = [")
	for e in h["above"]:
		out.append('\t{"name": "%s", "tex": "%s", "pos": %s, "size": %s},' % (
			e["name"], e["tex"], gd_vec(*e["pos"]), gd_vec(*e["size"])))
	out.append("]")
	out.append("## Ô đất trồng rau (07_Interact/vung_dat_trong_rau_32px): PLOT_ROWS luống × PLOT_COLS ô, hàng trên→dưới, trái→phải.")
	out.append("const PLOT_ROWS: int = %d" % h["rows"])
	out.append("const PLOT_COLS: int = %d" % h["cols"])
	out.append("const PLOTS: Array[Rect2i] = [")
	for k in range(0, len(h["plots"]), h["cols"]):
		out.append("\t" + ", ".join(gd_rect(r) for r in h["plots"][k:k + h["cols"]]) + ",")
	out.append("]")
	out.append("## Vùng tương tác (07_Interact): đứng trong vùng là bấm E được.")
	for key, const in (("hammock", "HAMMOCK_ZONES"), ("sale", "SALE_ZONES"), ("water", "WATER_ZONES"), ("exit", "EXIT_ZONES")):
		out.append("const %s: Array[Rect2i] = [%s]" % (const, ", ".join(gd_rect(r) for r in h["zones"][key])))
	out.append("## Cây trồng: crops/crops.png – hàng = CROP_ROW[id], cột = giai đoạn 0..4, ô CROP_CELL neo đáy ô đất 32×32.")
	out.append("const CROP_CELL: Vector2i = Vector2i(%d, %d)" % (CELL_W, CELL_H))
	out.append("const CROP_ROW: Dictionary = {%s}" % ", ".join('&"%s": %d' % (cid, i) for i, cid in enumerate(c["rows"])))
	out.append("## Cây có art vẽ tay (CayTrong_GiaiDoan.aseprite) + biểu tượng thu hoạch crops/icon_<id>.png.")
	out.append("const HAND_DRAWN: Array[StringName] = [%s]" % ", ".join('&"%s"' % k for k in HAND_CROPS))
	out.append("## crops/soil.png: SOIL_VARIANTS hàng × [khô, ướt, chưa cuốc] ô 32×32. crops/weeds.png: WEED_VARIANTS ô 32×32 cỏ dại.")
	out.append("const SOIL_VARIANTS: int = 5")
	out.append("const WEED_VARIANTS: int = %d" % h["weeds"])
	out.append("")
	with open(DATA, "w", encoding="utf-8", newline="\n") as f:
		f.write("\n".join(out) + "\n")


def make_preview(preview, ground, objects, above, solid, plots, zones):
	canvas = ground.copy().convert("RGBA")
	for e in sorted(objects, key=lambda e: e["sort"]):
		im = Image.open(os.path.join(OUT, e["tex"])).convert("RGBA")
		canvas.alpha_composite(im, e["pos"])
	for e in above:
		im = Image.open(os.path.join(OUT, e["tex"])).convert("RGBA")
		canvas.alpha_composite(im, e["pos"])
	canvas.save(os.path.join(preview, "neighbor_composite.png"))
	a = np.array(canvas).astype(np.float32)
	a[solid] = a[solid] * 0.45 + np.array([255, 0, 0, 255]) * 0.55
	for (x, y, w, h) in plots:
		a[y, x:x + w] = (255, 255, 0, 255)
		a[y:y + h, x] = (255, 255, 0, 255)
	for key, col in (("hammock", (255, 128, 0)), ("sale", (255, 0, 255)), ("water", (0, 160, 255)), ("exit", (255, 255, 255))):
		for (x, y, w, h) in zones[key]:
			a[y, x:x + w, :3] = col
			a[y + h - 1, x:x + w, :3] = col
			a[y:y + h, x, :3] = col
			a[y:y + h, x + w - 1, :3] = col
	Image.fromarray(a.astype(np.uint8)).save(os.path.join(preview, "neighbor_collision.png"))


def main():
	preview = None
	if "--preview" in sys.argv:
		preview = sys.argv[sys.argv.index("--preview") + 1]
		os.makedirs(preview, exist_ok=True)
	os.makedirs(CROPS_OUT, exist_ok=True)
	tmp = tempfile.mkdtemp(prefix="neighbor_house_")
	try:
		th, tc = os.path.join(tmp, "house"), os.path.join(tmp, "crops")
		run_export(SOURCE, th, "05_Collision,06_Guide,07_Interact")
		run_export(CROPS_SRC, tc, "03_Guide")
		written: set[str] = set()
		house = build_house(th, written, preview)
		crops = build_crops(tc)
		# xoá ảnh cũ không còn dùng trong neighbor/ (cùng .import)
		for f in os.listdir(OUT):
			if f.endswith(".png") and f not in written:
				os.remove(os.path.join(OUT, f))
				if os.path.exists(os.path.join(OUT, f + ".import")):
					os.remove(os.path.join(OUT, f + ".import"))
		assert len(house["plots"]) == house["rows"] * house["cols"]
		write_data(house, crops)
		print("neighbor house -> %s (%d files, %d plots %d×%d), crops -> %s, data -> %s" % (
			OUT, len(written), len(house["plots"]), house["rows"], house["cols"], CROPS_OUT, DATA))
		if preview:
			sheet = Image.open(os.path.join(CROPS_OUT, "crops.png"))
			bg = Image.new("RGBA", sheet.size, (40, 90, 50, 255))
			bg.alpha_composite(sheet)
			bg.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(preview, "crops_x3.png"))
	finally:
		shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
	main()
