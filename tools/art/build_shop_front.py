"""Trước tiệm "SỬA XE BẢY ĐEN" + quán gà nướng (chợ Bình Kê, ~x 3200–3440, y 1845–1945 của bản đồ v6).

Lỗi: trong bản đồ, 5 chiếc xe máy nhỏ + 2 cột đèn + bàn ghế + 2 bụi hoa nằm chung hai node
N_cay_vat_X5_Y3#3 / #4 – cả mảng sort theo chân cột đèn (y ≈ 1941) nên người chơi đứng ngay trước xe (y ≈ 1900)
vẫn bị xe vẽ đè lên người.
Sửa: World ẩn hai node đó và đặt lại từng vật riêng (sort theo chân từng vật) từ ảnh này; bỏ 5 xe nhỏ, thay bằng 2 xe
đậu cỡ xe NPC đang chạy trên bản đồ (cùng mẫu với tools/art/build_vehicles.py, vẽ lại không người lái + bóng).

    python -I tools/art/build_shop_front.py
→ game/art/world_map/shop_front.png + shop_front.json:
  {"hide": [tên node], "parts": [{"name", "region": [x, y, w, h], "pos": [x, y] (góc trên-trái, toạ độ bản đồ),
   "sort_y"}]}
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import build_vehicles as bv  # noqa: E402

WM = os.path.join(ROOT, "game", "art", "world_map")
NODES = {"N_cay_vat_X5_Y3#3": None, "N_cay_vat_X5_Y3#4": None}
## Vật giữ lại: tên, khung [x0, y0, x1, y1) toạ độ bản đồ, sort_y. Thứ tự = ưu tiên khi các khung chồng nhau.
KEEP = [
    ("lamp_l", (3236, 1883, 3250, 1944), 1942),
    ("lamp_r", (3335, 1882, 3350, 1944), 1942),
    ("bush_l", (3300, 1849, 3332, 1871), 1870),
    ("chair_1", (3333, 1857, 3347, 1878), 1877),
    ("chair_2", (3366, 1862, 3382, 1881), 1880),
    ("table_1", (3344, 1867, 3368, 1887), 1886),
    ("table_2", (3377, 1873, 3403, 1892), 1891),
    ("bush_r", (3396, 1882, 3434, 1905), 1904),
]
## Bụi hoa trái / ghế 1 đè lên chiếc xe đen cũ: bỏ pixel tối (thân/bánh xe đen), viền chỉ giữ chỗ sát pixel còn lại.
CLEAN_DARK = {"bush_l", "chair_1"}
## Cột đèn: mấy hàng trên cùng chạm bánh xe cũ – chỉ giữ phần chao đèn (cột x).
LAMP_CAP = {"lamp_l": (3238, 3247, 1887), "lamp_r": (3337, 3347, 1886)}
## Xe đậu: (tên, mẫu build_vehicles, biến thể, gốc giữa hai bánh chạm đất (x, y), quay trái?)
BIKES = [
    ("bike_a", "dream", 0, (3224, 1886), False),
    ("bike_b", "cruiser", 0, (3298, 1886), True),
]


def node_image(m, name):
    atlases = {}
    for n in m["object"]:
        if n.get("name") == name:
            st = n["states"][0]
            r = n["regions"][st[0]]
            if r[0] not in atlases:
                atlases[r[0]] = Image.open(os.path.join(WM, m["atlases"][r[0]])).convert("RGBA")
            return atlases[r[0]].crop((r[1], r[2], r[1] + r[3], r[2] + r[4])), (st[1], st[2])
    raise SystemExit("không thấy node " + name)


def clean_dark(sub):
    rgb = sub[..., :3].astype(int)
    solid = sub[..., 3] > 0
    dark = solid & (rgb.max(axis=2) < 80)
    keep = solid & ~dark
    near = np.zeros_like(keep)
    near[1:, :] |= keep[:-1, :]
    near[:-1, :] |= keep[1:, :]
    near[:, 1:] |= keep[:, :-1]
    near[:, :-1] |= keep[:, 1:]
    out = sub.copy()
    out[dark & ~near] = 0
    return out


def parked_bike(model, variant, flip):
    fn = dict((mm[0], mm[1]) for mm in bv.MODELS)[model]
    real_rider = bv.rider
    bv.rider = lambda *a, **k: None  # xe đậu: không người lái
    try:
        img = bv.outline(fn(0, variant).img)
    finally:
        bv.rider = real_rider
    box = img.getbbox()
    img = img.crop(box)
    a = np.array(img)[..., 3] > 0
    bottom = np.nonzero(a[-1])[0]
    ax = int((bottom.min() + bottom.max()) // 2)
    w, h = img.size
    # bóng đổ mềm dưới xe
    out = Image.new("RGBA", (w + 8, h + 3), (0, 0, 0, 0))
    sh = bv.shadow_img(max(40, int(w * 0.86)))
    out.alpha_composite(sh, (4 + ax - sh.size[0] // 2, h - sh.size[1] + 3))
    out.alpha_composite(img, (4, 0))
    ax += 4
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
        ax = out.size[0] - 1 - ax
    return out, int(ax), int(h - 1)


def build():
    m = json.load(open(os.path.join(WM, "world_layers.json"), encoding="utf-8"))
    big = Image.new("RGBA", (260, 120), (0, 0, 0, 0))
    ox, oy = 3200, 1840
    for name in NODES:
        img, pos = node_image(m, name)
        big.alpha_composite(img, (pos[0] - ox, pos[1] - oy))
    src = np.array(big)
    taken = np.zeros(src.shape[:2], bool)
    parts = []
    pk = bv.Packer(256)
    for name, (x0, y0, x1, y1), sort_y in KEEP:
        sub = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for y in range(y0, y1):
            for x in range(x0, x1):
                ix, iy = x - ox, y - oy
                if taken[iy, ix] or src[iy, ix, 3] == 0:
                    continue
                cap = LAMP_CAP.get(name)
                if cap and y < cap[2] and not (cap[0] <= x < cap[1]):
                    continue
                sub[y - y0, x - x0] = src[iy, ix]
                taken[iy, ix] = True
        if name in CLEAN_DARK:
            sub = clean_dark(sub)
        img = Image.fromarray(sub, "RGBA")
        b = img.getbbox()
        img = img.crop(b)
        region = pk.add(img)
        parts.append({"name": name, "region": region, "pos": [x0 + b[0], y0 + b[1]], "sort_y": sort_y})
    for name, model, variant, (gx, gy), flip in BIKES:
        img, ax, ay = parked_bike(model, variant, flip)
        region = pk.add(img)
        parts.append({"name": name, "region": region, "pos": [gx - ax, gy - ay], "sort_y": gy})
    size = pk.save(os.path.join(WM, "shop_front.png"))
    data = {"version": 1, "atlas": "res://game/art/world_map/shop_front.png", "atlas_size": size,
            "hide": list(NODES.keys()), "parts": parts}
    with open(os.path.join(WM, "shop_front.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data, big


def preview(path):
    data, _ = build()
    atlas = Image.open(os.path.join(WM, "shop_front.png"))
    canvas = Image.new("RGBA", (260, 120), (70, 110, 60, 255))
    for p in sorted(data["parts"], key=lambda q: q["sort_y"]):
        x, y, w, h = p["region"]
        canvas.alpha_composite(atlas.crop((x, y, x + w, y + h)), (p["pos"][0] - 3200, p["pos"][1] - 1840))
    canvas.resize((1040, 480), Image.NEAREST).save(path)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
    else:
        build()
