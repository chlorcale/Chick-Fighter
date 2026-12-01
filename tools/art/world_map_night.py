# -*- coding: utf-8 -*-
"""Dữ liệu đèn ban đêm cho bản đồ thế giới (build_world_map.py gọi sau khi đã có world_layers.json + atlas).

Kết quả (game/art/world_map/):
    night.json        {"version", "lamps": [...], "windows": [...]}
    night_atlas.png   quầng đèn đường (vẽ tay của chủ dự án) + mặt kính cửa sổ sáng đèn

  lamps   : từ layer ẨN "N_quang_sang_den_duong_ban_dem" (nhóm 04_Above/NEW_ANH_DEN_DEM) của tranh v7 – mỗi mảng quầng
            sáng = một đèn đường: {"pos": tâm quầng, "radius", "halo": [x, y, w, h] vùng atlas, "at": góc trên-trái}.
            game/world/night_lights.gd vẽ quầng (cộng sáng, lớp trên) + một PointLight2D chiếu sáng mặt đất quanh đèn.
  windows : mặt kính (xanh nhạt, hình chữ nhật nhỏ) trong ảnh tường nhà/quán (node object tên có "tuong"…) →
            {"node", "region" (atlas), "at" (góc trên-trái bản đồ), "sort_y" (gốc Y-sort của tường), "seed"}.
            Về tối kính sáng vàng ấm (cộng sáng), khuya tắt dần theo seed.
Đầu vào quầng đèn: <export>/night/glow.png + glow.txt ("x y") do export_world_layers.lua xuất (layer ẩn nhóm
NEW_ANH_DEN_DEM). Thiếu thì bỏ qua đèn đường (vẫn có cửa sổ).
"""
from __future__ import annotations

import json
import os
import re

import numpy as np
from PIL import Image
from scipy import ndimage

import world_map_traffic as T

WALL_RE = re.compile(r"(tuong|_nha_|nha_|quan_|kho_lua|biet_thu|truong|THPT|chua|dinh|mieu|tram_y_te|tiem_)")
SKIP_RE = re.compile(r"(npc|NV_|xe_|ghe_|vo_lai|cay|dua|bui|olympia_khan_dai|khan_dai)")
WARM = np.array([255, 206, 120], np.float32)


def _glass(arr):
    """Mặt nạ pixel kính cửa sổ: xanh nhạt/xanh lơ, đủ sáng."""
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    a = arr[..., 3] > 200
    return a & (b > r + 35) & (b >= g + 5) & (b > 120) & (r < 190)


def _windows_in(arr):
    """Các mảng kính dạng ô cửa (chữ nhật nhỏ) trong ảnh tường → mặt nạ cửa sổ (đã gộp)."""
    m = _glass(arr)
    lab, n = ndimage.label(m)
    keep = np.zeros_like(m)
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        comp = lab[sl] == k
        area = int(comp.sum())
        if area < 4 or h > 26 or w > 30 or h < 2 or w < 2:
            continue
        if area < 0.55 * h * w:
            continue
        keep[sl] |= comp
    return keep


def _dark_windows(arr):
    """Ô cửa tối (kính tối/chấn song: nhà gỗ, nhà lá) – mảng tối hình chữ nhật có viền sáng hơn quanh. Chỉ pixel tối
    được thắp (chấn song giữ nguyên) → nhìn ra cửa có song sáng đèn."""
    a = arr[..., 3] > 200
    rgb = arr[..., :3].astype(np.int16)
    lum = rgb.mean(axis=2)
    dark = a & (rgb.max(axis=2) < 80)
    closed = ndimage.binary_closing(dark, structure=np.ones((1, 4), bool)) & a
    lab, n = ndimage.label(closed)
    keep = np.zeros_like(dark)
    H, W = dark.shape
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        comp = lab[sl] == k
        if not (4 <= h <= 24 and 6 <= w <= 30) or comp.sum() < 0.6 * h * w:
            continue
        y0, y1 = max(sl[0].start - 2, 0), min(sl[0].stop + 2, H)
        x0, x1 = max(sl[1].start - 2, 0), min(sl[1].stop + 2, W)
        ring = a[y0:y1, x0:x1].copy()
        ring[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] &= ~comp
        if ring.sum() < 6 or lum[y0:y1, x0:x1][ring].mean() < lum[sl][comp].mean() + 45:
            continue
        keep[sl] |= comp & dark[sl]
    return keep


def _glow_image(mask, arr):
    """Ảnh cộng sáng cho kính: vàng ấm, giữa ô sáng hơn mép, giữ chút vân của kính gốc."""
    h, w = mask.shape
    dist = ndimage.distance_transform_edt(mask)
    k = np.clip(0.55 + 0.25 * np.minimum(dist, 2.0), 0, 1.0)
    lum = arr[..., :3].astype(np.float32).mean(axis=2) / 255.0
    k = k * (0.8 + 0.35 * lum)
    out = np.zeros((h, w, 4), np.uint8)
    rgb = np.clip(WARM[None, None, :] * k[..., None], 0, 255)
    out[..., :3] = rgb.astype(np.uint8)
    out[..., 3] = np.where(mask, 255, 0).astype(np.uint8)
    return out


def build(out_dir, export_dir, manifest, atlases, log=print):
    atlas = T.Atlas(2048)
    lamps = []
    gpath = os.path.join(export_dir, "night", "glow.png")
    tpath = os.path.join(export_dir, "night", "glow.txt")
    if os.path.exists(gpath) and os.path.exists(tpath):
        gx, gy = (int(v) for v in open(tpath).read().split()[:2])
        g = np.asarray(Image.open(gpath).convert("RGBA")).copy()
        lab, n = ndimage.label(g[..., 3] > 0)
        for k, sl in enumerate(ndimage.find_objects(lab), start=1):
            if sl is None:
                continue
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if h * w < 40:
                continue
            sub = g[sl].copy()
            sub[lab[sl] != k] = 0
            ref = atlas.add(np.ascontiguousarray(sub))
            ys, xs = np.nonzero(lab[sl] == k)
            wgt = sub[ys, xs, 3].astype(np.float32)
            cx = float((xs * wgt).sum() / wgt.sum()) + sl[1].start + gx
            cy = float((ys * wgt).sum() / wgt.sum()) + sl[0].start + gy
            lamps.append({"pos": [round(cx, 1), round(cy, 1)], "radius": round(max(w, h) * 0.5, 1),
                          "at": [sl[1].start + gx, sl[0].start + gy], "halo": ref})
    else:
        log("night: KHÔNG có quầng đèn đường xuất từ tranh (%s)" % gpath)

    pages = [Image.open(os.path.join(out_dir, a)).convert("RGBA") for a in atlases]
    pages_np = [np.asarray(p) for p in pages]
    windows = []
    seen = set()
    for node in manifest["object"]:
        name = node.get("name", "")
        if not name or not WALL_RE.search(name) or SKIP_RE.search(name):
            continue
        if not node.get("regions"):
            continue
        st = node["states"][0]
        reg = node["regions"][st[0]]
        page, ax, ay, w, h = reg
        arr = pages_np[page][ay:ay + h, ax:ax + w]
        m = _windows_in(arr) | _dark_windows(arr)
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        img = _glow_image(m[y0:y1, x0:x1], arr[y0:y1, x0:x1])
        key = (name, int(st[1]), int(st[2]))
        if key in seen:
            continue
        seen.add(key)
        ref = atlas.add(np.ascontiguousarray(img))
        sort_y = node.get("sort_y", st[2] + h)
        windows.append({"node": name, "region": ref, "at": [int(st[1] + x0), int(st[2] + y0)],
                        "sort_y": float(sort_y), "seed": (sum(map(ord, name)) * 2654435761) % 1000 / 1000.0,
                        "panes": int(ndimage.label(m)[1])})
    size = atlas.pack(os.path.join(out_dir, "night_atlas.png"))
    data = {"version": 1, "atlas": "night_atlas.png", "atlas_size": list(size), "lamps": lamps, "windows": windows,
            "notes": "tools/art/world_map_night.py – lamps từ layer ẩn N_quang_sang_den_duong_ban_dem (v7), windows dò mặt kính"}
    with open(os.path.join(out_dir, "night.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    log("night: %d đèn đường, %d tường có cửa sổ (%d ô kính), atlas %dx%d" % (
        len(lamps), len(windows), sum(w["panes"] for w in windows), size[0], size[1]))
    return data
