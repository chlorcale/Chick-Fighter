# -*- coding: utf-8 -*-
"""Bản đồ minh hoạ (phím M) – vẽ lại toàn xã kiểu bản đồ du lịch vẽ tay: mảng màu phẳng, sông rạch xanh viền mực,
đường sá màu kem viền nâu, cầu ván, giấy dó. Không phải ảnh chụp thu nhỏ của bản đồ chơi.

Đầu vào (game/art/world_map/, do build_world_map.py dựng):
    minimap.png   ảnh thu nhỏ 1/4 của bản đồ – chỉ dùng để phân loại nền (cỏ, cây, ruộng, sân, mái nhà…)
    water.png     mặt nạ nước (0/1, đủ cỡ)        roads.png   mặt nạ mặt đường (0/1, đủ cỡ)
    traffic.json  "bridges" (cầu qua sông/rạch)
Kết quả:
    map_illustrated.png  (1/SCALE cỡ bản đồ, mặc định 1/2 → 2560×1440), game/world/world_map_overlay.gd vẽ khi bấm M.

Chạy: python -I tools/art/build_illustrated_map.py   (build_world_map.py cũng gọi sau khi dựng bản đồ)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MAP_DIR = os.path.join(ROOT, "game", "art", "world_map")
OUT_NAME = "map_illustrated.png"
SCALE = 2  # 1 px ảnh = SCALE px bản đồ
MIN_PATCH = 40  # mảng nền nhỏ hơn (px ảnh) bị nhập vào xung quanh
MAX_WATER_HOLE = 220  # lỗ trong mặt nước (ghe neo, bè, rác) nhỏ hơn được lấp bằng nước

# Bảng màu nền (màu gốc ảnh thu nhỏ → lớp). Mỗi lớp: (màu nhận dạng, màu vẽ).
CLASSES = [
    ("grass", (112, 150, 78), (150, 188, 104)),
    ("grass_light", (150, 176, 96), (176, 204, 122)),
    ("trees", (58, 98, 56), (96, 146, 82)),
    ("trees_dark", (36, 66, 42), (74, 122, 70)),
    ("field", (190, 178, 98), (222, 208, 128)),
    ("soil", (150, 112, 74), (196, 160, 112)),
    ("plaza", (200, 190, 160), (232, 220, 186)),
    ("stone", (150, 150, 146), (198, 194, 180)),
    ("roof_red", (176, 74, 56), (204, 104, 80)),
    ("roof_dark", (96, 62, 52), (150, 100, 80)),
    ("roof_blue", (70, 104, 150), (112, 150, 190)),
    ("wall_light", (226, 214, 190), (240, 230, 206)),
]
BUILDINGS = {"roof_red", "roof_dark", "roof_blue", "wall_light"}
TREES = {"trees", "trees_dark"}
INK = np.array((74, 52, 36), np.float32)
WATER = np.array((104, 170, 214), np.float32)
WATER_DEEP = np.array((80, 146, 198), np.float32)
WATER_EDGE = np.array((58, 104, 156), np.float32)
WATER_HI = np.array((170, 214, 236), np.float32)
ROAD = np.array((238, 222, 180), np.float32)
ROAD_EDGE = np.array((156, 122, 84), np.float32)
BRIDGE = np.array((184, 134, 86), np.float32)
BRIDGE_EDGE = np.array((96, 64, 40), np.float32)


def log(*a):
    try:
        print(*a, flush=True)
    except UnicodeEncodeError:
        print(*(str(v).encode("ascii", "replace").decode() for v in a), flush=True)


def _down(mask, s):
    """Mặt nạ đủ cỡ → 1/s (ô có ≥ 40% điểm thuộc mặt nạ)."""
    H, W = mask.shape
    h, w = H // s, W // s
    m = mask[:h * s, :w * s].reshape(h, s, w, s).mean(axis=(1, 3))
    return m >= 0.4


def _edge(mask, width=1):
    """Viền trong của mặt nạ (rộng width px)."""
    return mask & ~ndimage.binary_erosion(mask, iterations=width, border_value=1)


def classify(mini, size):
    """Phân lớp nền theo màu gần nhất rồi lọc đa số (mảng màu phẳng, bỏ chi tiết lắt nhắt)."""
    img = np.asarray(Image.fromarray(mini).resize(size, Image.NEAREST)).astype(np.float32)
    keys = np.array([c[1] for c in CLASSES], np.float32)
    d = ((img[:, :, None, :] - keys[None, None, :, :]) ** 2 * np.array((0.30, 0.59, 0.11))).sum(axis=3)
    lab = d.argmin(axis=2)
    # lọc đa số 7×7 (đếm từng lớp bằng hộp trượt) – hai lượt cho mép mềm, mảng gọn
    for k in (7, 5):
        counts = np.stack([ndimage.uniform_filter((lab == i).astype(np.float32), size=k) for i in range(len(CLASSES))])
        lab = counts.argmax(axis=0)
    # mảng vụn (người, xe đẩy, sạp nhỏ…) < MIN_PATCH px → nhập vào lớp xung quanh (lớp của điểm "lành" gần nhất)
    junk = np.zeros(lab.shape, bool)
    for i in range(len(CLASSES)):
        comp, n = ndimage.label(lab == i)
        if n == 0:
            continue
        sizes = ndimage.sum(np.ones_like(comp), comp, range(1, n + 1))
        small = np.zeros(n + 1, bool)
        small[1:] = sizes < MIN_PATCH
        junk |= small[comp]
    if junk.any():
        idx = ndimage.distance_transform_edt(junk, return_distances=False, return_indices=True)
        lab = lab[idx[0], idx[1]]
    return lab


def paper_noise(h, w, seed=7):
    rng = np.random.default_rng(seed)
    n = np.zeros((h, w), np.float32)
    for sigma, amp in ((40, 0.5), (12, 0.3), (3, 0.2)):
        r = ndimage.gaussian_filter(rng.random((h, w)).astype(np.float32), sigma)
        r = (r - r.min()) / max(r.max() - r.min(), 1e-6)
        n += amp * r
    return n


def build(map_dir=MAP_DIR, out_name=OUT_NAME, scale=SCALE):
    mini = np.asarray(Image.open(os.path.join(map_dir, "minimap.png")).convert("RGB"))
    water_full = np.asarray(Image.open(os.path.join(map_dir, "water.png")).convert("L")) > 0
    roads_full = np.asarray(Image.open(os.path.join(map_dir, "roads.png")).convert("L")) > 0
    H, W = water_full.shape
    h, w = H // scale, W // scale
    lab = classify(mini, (w, h))
    names = [c[0] for c in CLASSES]
    paint = np.array([c[2] for c in CLASSES], np.float32)
    out = paint[lab]

    # cây: tán đậm dần vào giữa + viền mực mờ
    trees = np.isin(lab, [names.index(n) for n in TREES])
    dist = ndimage.distance_transform_edt(trees)
    out[trees] *= (0.92 + 0.08 * np.clip(1.0 - dist[trees] / 6.0, 0.0, 1.0))[:, None]
    e = _edge(trees)
    out[e] = out[e] * 0.6 + INK * 0.4
    # nhà: viền mực rõ + bóng đổ nhẹ phía nam-đông
    bld = np.isin(lab, [names.index(n) for n in BUILDINGS])
    bld = ndimage.binary_opening(bld, iterations=1)
    shadow = np.zeros_like(bld)
    shadow[2:, 2:] = bld[:-2, :-2]
    shadow &= ~bld
    out[shadow] *= 0.8
    e = _edge(bld)
    out[e] = out[e] * 0.35 + INK * 0.65

    # đường: kem, viền nâu
    roads = _down(roads_full, scale)
    roads = ndimage.binary_closing(roads, iterations=1)
    out[roads] = ROAD
    e = _edge(roads)
    out[e] = ROAD_EDGE
    # nước: xanh, sâu dần vào giữa dòng, viền mực, gợn sóng
    water = _down(water_full, scale)
    water = ndimage.binary_closing(water, iterations=1)
    holes, nh = ndimage.label(ndimage.binary_fill_holes(water) & ~water)
    if nh:
        hs = ndimage.sum(np.ones_like(holes), holes, range(1, nh + 1))
        fill = np.zeros(nh + 1, bool)
        fill[1:] = hs < MAX_WATER_HOLE
        water |= fill[holes]
    wd = ndimage.distance_transform_edt(water)
    k = np.clip(wd / 14.0, 0.0, 1.0)[..., None]
    out[water] = (WATER * (1 - k) + WATER_DEEP * k)[water]
    hi = water & (wd > 1.5) & (wd <= 3.0)
    out[hi] = out[hi] * 0.5 + WATER_HI * 0.5
    yy, xx = np.mgrid[0:h, 0:w]
    waves = water & (wd > 5) & ((xx + (yy // 6) * 7) % 23 < 5) & (yy % 6 == 0)
    out[waves] = out[waves] * 0.45 + WATER_HI * 0.55
    e = _edge(water, 2)
    out[e] = out[e] * 0.3 + WATER_EDGE * 0.7
    # cầu: ván gỗ qua sông rạch (traffic.json "bridges")
    tpath = os.path.join(map_dir, "traffic.json")
    if os.path.exists(tpath):
        with open(tpath, encoding="utf8") as f:
            bridges = json.load(f).get("bridges", [])
        for b in bridges:
            x, y, bw, bh = (int(v) for v in b["rect"])
            x0, y0 = x // scale, y // scale
            x1, y1 = max(x0 + 2, (x + bw) // scale), max(y0 + 2, (y + bh) // scale)
            m = np.zeros((h, w), bool)
            m[max(y0, 0):min(y1, h), max(x0, 0):min(x1, w)] = True
            m &= ndimage.binary_dilation(water, iterations=3)
            if not m.any():
                continue
            out[m] = BRIDGE
            # vân ván ngang/dọc theo chiều cầu
            if bh > bw:
                planks = m & (yy % 3 == 0)
            else:
                planks = m & (xx % 3 == 0)
            out[planks] = out[planks] * 0.82
            ed = _edge(m)
            out[ed] = BRIDGE_EDGE

    # giấy dó: nhiễu mịn + tối dần ra mép
    n = paper_noise(h, w)
    out *= (0.92 + 0.10 * n)[..., None]
    vy = np.abs(yy / (h - 1) - 0.5) * 2.0
    vx = np.abs(xx / (w - 1) - 0.5) * 2.0
    vig = 1.0 - 0.10 * np.clip(np.maximum(vx, vy) ** 3, 0, 1)
    out *= vig[..., None]
    # tông ấm như mực in trên giấy
    out = out * np.array((1.0, 0.97, 0.9), np.float32) + np.array((6, 4, 0), np.float32)
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    path = os.path.join(map_dir, out_name)
    img.save(path, optimize=True)
    log("bản đồ minh hoạ: %s %dx%d (nước %d px, đường %d px)" % (out_name, w, h, int(water.sum()), int(roads.sum())))
    return path


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else MAP_DIR)
