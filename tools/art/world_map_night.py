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
            Nhà không dò được kính: thử lần hai dễ hơn (_openings – ô cửa/khung song/cửa ra vào/lòng tiệm tối hơn tường)
            → cũng là "windows" (kèm "soft": true).
  porches : nhà/quán vẫn không có ô sáng (cửa cuốn, quán mở, miếu…) → bóng đèn hiên trước cửa:
            {"node", "at" (bóng đèn), "base" (chân tường giữa nhà), "w" (bề ngang tường), "sort_y", "seed"}.
  leds    : dây đèn LED nhiều màu (game/world/night_decor.gd vẽ): {"kind", "pts": [[x, y]…] điểm treo, "sag": độ võng
            mỗi nhịp (px), "water_y"?: mặt nước dưới ghe (bóng đèn in xuống nước)}. Chợ: căng giữa các cột đèn hai bên
            chợ + dọc bờ sông; quán (cafe, karaoke…): dọc mép trên tường; sân Olympia: dọc mép trên tường vòm (chừa cổng);
            ghe chợ nổi: dọc mạn ghe.
  fires   : lửa đuốc sân Olympia, lò nướng, bếp quán: {"kind": "torch"|"stove", "pos": tâm ngọn lửa, "size"}.
  glows   : đèn lồng, đèn pha sân Olympia, đèn tiệm: {"pos", "radius", "color": "red"|"white"|"warm"}.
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


HOUSE_RE = re.compile(r"(nha_|quan_|kho_lua|biet_thu|tiem_|dinh_tuong|mieu|chua_binh_ke)")
NOT_HOUSE_RE = re.compile(r"(ga_nha|cot$|tam_cap|rao_|dang_xay|OLD_|olympia|cong_|thung|bep_|den_)")


def _openings(arr):
    """Lần dò thứ hai (nhà không có kính xanh): mảng tối hơn hẳn tường, có viền sáng hơn quanh – ô cửa có song, cửa
    ra vào, lòng tiệm/quán. Trả về cường độ 0..1 (ô nhỏ 1.0, mảng lớn như cửa/lòng tiệm 0.42 nhạt dần xuống dưới)."""
    a = arr[..., 3] > 200
    rgb = arr[..., :3].astype(np.float32)
    lum = rgb.mean(axis=2)
    H, W = lum.shape
    out = np.zeros((H, W), np.float32)
    if not a.any():
        return out
    ref = np.percentile(lum[a], 60)
    dark = a & (lum < ref * 0.62) & (rgb.max(axis=2) < 120)
    dark[: max(2, H // 5)] = False     # bỏ mép mái/viền trên
    closed = ndimage.binary_closing(dark, structure=np.ones((3, 3), bool)) & a
    closed = ndimage.binary_fill_holes(closed) & a
    lab, n = ndimage.label(closed)
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        comp = lab[sl] == k
        if not (5 <= h <= 40 and 4 <= w <= 150) or comp.sum() < 0.5 * h * w:
            continue
        grown = ndimage.binary_dilation(lab == k, iterations=2) & a & (lab != k)
        if grown.sum() < 6 or lum[grown].mean() < lum[sl][comp].mean() + 20:
            continue
        if comp.sum() > 260:
            yy = np.linspace(1.0, 0.6, h, dtype=np.float32)[:, None]
            lit = comp & (dark[sl] | (lum[sl] < ref * 0.75))
            out[sl] = np.maximum(out[sl], np.where(lit, 0.42 * yy, 0.0))
        else:
            out[sl] = np.maximum(out[sl], np.where(comp & (lum[sl] < ref * 0.8), 1.0, 0.0))
    return out


def _porch(arr):
    """Chỗ treo bóng đèn hiên cho nhà không có ô sáng: giữa bề ngang phần đặc của tường, dưới mép trên 5 px."""
    a = arr[..., 3] > 200
    ys, xs = np.nonzero(a)
    if len(xs) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return (x0 + x1) / 2.0, y0 + min(5, (y1 - y0) // 4), y1, x1 - x0


LED_SHOP_RE = re.compile(r"^N_(quan_(cafe|karaoke|tra_sua|nhau|banh_tam|ga|hot_toc)_tuong|cho_quan_hu_tieu|z1_ca_phe_vong_tuong)$")
MARKET_RECT = (2480, 1470, 3200, 1960)


def _node_img(node, pages_np):
    st = node["states"][0]
    page, ax, ay, w, h = node["regions"][st[0]]
    return pages_np[page][ay:ay + h, ax:ax + w], int(st[1]), int(st[2])


def _top_edge(arr, x0, y0, step, skip=None, pad=3):
    """Điểm dọc mép trên phần đặc của ảnh (mỗi `step` px), bỏ khoảng x trong skip=(a, b)."""
    a = arr[..., 3] > 200
    pts = []
    cols = np.nonzero(a.any(axis=0))[0]
    if len(cols) == 0:
        return pts
    for x in range(int(cols.min()) + pad, int(cols.max()) - pad + 1, step):
        if skip and skip[0] <= x0 + x <= skip[1]:
            pts.append(None)
            continue
        ys = np.nonzero(a[:, x])[0]
        if len(ys):
            pts.append([x0 + x, y0 + int(ys.min()) + 2])
    return pts


def _split(pts):
    out, cur = [], []
    for q in pts:
        if q is None:
            if len(cur) > 1:
                out.append(cur)
            cur = []
        else:
            cur.append(q)
    if len(cur) > 1:
        out.append(cur)
    return out


def _decor(manifest, pages_np, lamps):
    """Dây LED, lửa, đèn lồng/đèn pha cho ban đêm (xem docstring đầu file)."""
    leds, fires, glows = [], [], []
    # chợ: dây căng giữa cột đèn bờ trái (x≈2505) và bờ phải (x≈3170) của chợ, nhịp ~110 px
    x0, y0, x1, y1 = MARKET_RECT
    # (bỏ hàng cột đèn cuối chợ y≈1940: dây sẽ vắt qua tán cây ở mép dưới)
    inside = [l["pos"] for l in lamps if x0 <= l["pos"][0] <= x1 and y0 <= l["pos"][1] <= y1 - 60]
    left = sorted([q for q in inside if q[0] < 2600], key=lambda q: q[1])
    right = sorted([q for q in inside if q[0] > 3100], key=lambda q: q[1])
    for a in left:
        b = min(right, key=lambda q: abs(q[1] - a[1]), default=None)
        if b is None or abs(b[1] - a[1]) > 30:
            continue
        n = max(1, int(round((b[0] - a[0]) / 110.0)))
        pts = [[round(a[0] + (b[0] - a[0]) * i / n, 1), round(a[1] - 4 + (b[1] - a[1]) * i / n, 1)] for i in range(n + 1)]
        leds.append({"kind": "market", "pts": pts, "sag": 7})
    # bờ sông trước chợ: nối các cột đèn ven sông
    bank = sorted([l["pos"] for l in lamps if 2700 <= l["pos"][0] <= 3400 and 1385 <= l["pos"][1] <= 1420])
    if len(bank) > 1:
        leds.append({"kind": "market", "pts": [[q[0], q[1] - 4] for q in bank], "sag": 12})
    for node in manifest["object"]:
        name = node.get("name", "")
        if not name or not node.get("regions"):
            continue
        if LED_SHOP_RE.match(name):
            arr, nx, ny = _node_img(node, pages_np)
            for seg in _split(_top_edge(arr, nx, ny, 18)):
                leds.append({"kind": "shop", "pts": seg, "sag": 3})
        elif name == "N_olympia_tuong_vom":
            arr, nx, ny = _node_img(node, pages_np)
            for seg in _split(_top_edge(arr, nx, ny, 22, skip=(4030, 4232))):
                leds.append({"kind": "rim", "pts": seg, "sag": 3})
        elif name.startswith("N_cho_noi_ghe__") or name == "N_ghe_du_lich_cho_noi":
            # mạn ghe: hàng trên cùng có bề ngang ≥ 85% chỗ rộng nhất (thân ghe)
            if (sum(map(ord, name)) * 40503) % 100 >= 70 and "du_lich" not in name:
                continue
            arr, nx, ny = _node_img(node, pages_np)
            a = arr[..., 3] > 200
            rows = a.sum(axis=1)
            if rows.max() < 20:
                continue
            ok = np.nonzero(rows >= rows.max() * 0.85)[0]
            gy = int(ok.min())
            xs = np.nonzero(a[gy])[0]
            bottom = int(np.nonzero(rows > 0)[0].max())
            leds.append({"kind": "boat", "pts": [[nx + int(xs.min()) + 5, ny + gy], [nx + int(xs.max()) - 5, ny + gy]],
                         "sag": 2, "water_y": ny + bottom + 2})
        elif re.match(r"^N_(olympia_duoc|olympia_duoc_cong|lo_nuong|bep_quan)__\d+$", name):
            arr, nx, ny = _node_img(node, pages_np)
            r = arr[..., 0].astype(np.int16)
            g = arr[..., 1].astype(np.int16)
            b = arr[..., 2].astype(np.int16)
            fl = (arr[..., 3] > 200) & (r > 200) & (b < 150) & (r > g + 25) & (g > 50)
            kind = "torch" if "olympia" in name else "stove"
            if kind == "torch":
                # đuốc: ngọn lửa là ~45% phía trên (bầu đuốc vàng kim dễ lẫn màu lửa)
                h, w = arr.shape[:2]
                fl[int(h * 0.45):] = False
            if fl.sum() >= 3:
                ys, xs = np.nonzero(fl)
                pos = [nx + float(xs.mean()), ny + float(ys.mean())]
                size = max(xs.max() - xs.min(), ys.max() - ys.min()) + 1
            else:
                h, w = arr.shape[:2]
                pos = [nx + w / 2.0, ny + h * 0.3]
                size = 8
            fires.append({"kind": kind, "node": name, "pos": [round(pos[0], 1), round(pos[1], 1)], "size": int(size)})
        elif re.match(r"^N_olympia_den_pha__\d+$", name):
            arr, nx, ny = _node_img(node, pages_np)
            lum = arr[..., :3].astype(np.float32).mean(axis=2)
            top = lum[: max(4, arr.shape[0] // 4)]
            ys, xs = np.nonzero((top > 200) & (arr[: top.shape[0], :, 3] > 200))
            if len(xs):
                glows.append({"pos": [round(nx + float(xs.mean()), 1), round(ny + float(ys.mean()), 1)],
                              "radius": 26, "color": "white"})
        elif name in ("N_den_tiem_ca", "N_den_livestream"):
            arr, nx, ny = _node_img(node, pages_np)
            glows.append({"pos": [nx + arr.shape[1] / 2.0, ny + 6], "radius": 18, "color": "warm"})
    for node in manifest["above"]:
        name = node.get("name", "")
        if "den_long" in name and node.get("regions"):
            arr, nx, ny = _node_img(node, pages_np)
            glows.append({"pos": [nx + arr.shape[1] / 2.0, ny + arr.shape[0] / 2.0 + 1], "radius": 16, "color": "red"})
    return leds, fires, glows


def _glow_image(mask, arr):
    """Ảnh cộng sáng cho kính: vàng ấm, giữa ô sáng hơn mép, giữ chút vân của kính gốc."""
    h, w = mask.shape
    level = np.where(mask, 1.0, 0.0) if mask.dtype == bool else mask.astype(np.float32)
    mask = level > 0
    dist = ndimage.distance_transform_edt(mask)
    k = np.clip(0.55 + 0.25 * np.minimum(dist, 2.0), 0, 1.0) * level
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
    porches = []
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
        key = (name, int(st[1]), int(st[2]))
        if key in seen:
            continue
        seen.add(key)
        sort_y = node.get("sort_y", st[2] + h)
        seed = (sum(map(ord, name)) * 2654435761) % 1000 / 1000.0
        m = _windows_in(arr) | _dark_windows(arr)
        soft = False
        house = HOUSE_RE.search(name) and not NOT_HOUSE_RE.search(name)
        if not m.any() and house:
            m = _openings(arr)
            soft = True
        if not m.any():
            spot = _porch(arr) if house else None
            if spot is not None:
                cx, by, fy, ww = spot
                porches.append({"node": name, "at": [round(st[1] + cx, 1), int(st[2] + by)],
                                "base": [round(st[1] + cx, 1), int(st[2] + fy)], "w": int(ww),
                                "sort_y": float(sort_y), "seed": seed})
            continue
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        img = _glow_image(m[y0:y1, x0:x1], arr[y0:y1, x0:x1])
        ref = atlas.add(np.ascontiguousarray(img))
        win = {"node": name, "region": ref, "at": [int(st[1] + x0), int(st[2] + y0)],
               "sort_y": float(sort_y), "seed": seed, "panes": int(ndimage.label(m > 0)[1])}
        if soft:
            win["soft"] = True
        windows.append(win)
    leds, fires, glows = _decor(manifest, pages_np, lamps)
    size = atlas.pack(os.path.join(out_dir, "night_atlas.png"))
    data = {"version": 1, "atlas": "night_atlas.png", "atlas_size": list(size), "lamps": lamps, "windows": windows,
            "porches": porches, "leds": leds, "fires": fires, "glows": glows,
            "notes": "tools/art/world_map_night.py – lamps từ layer ẩn N_quang_sang_den_duong_ban_dem (v7), windows dò mặt kính"}
    with open(os.path.join(out_dir, "night.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    log("night: %d đèn đường, %d tường có cửa sổ (%d ô kính, %d dò lần hai), %d đèn hiên, %d dây LED, %d lửa, %d đèn lồng/pha, atlas %dx%d" % (
        len(lamps), len(windows), sum(w["panes"] for w in windows), sum(1 for w in windows if w.get("soft")),
        len(porches), len(leds), len(fires), len(glows), size[0], size[1]))
    return data
