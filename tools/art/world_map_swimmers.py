# -*- coding: utf-8 -*-
"""Cá, vịt bơi trong ao/ruộng nước: tách thành vật thể rời lúc chơi (build_world_map.py gọi).

Trong file art, mỗi con vịt/cá là một layer chạy thẳng một đoạn rồi quay lại (vòng 96 frame) nên nhìn như bơi khỏi
ao. Node bản đồ của chúng vẫn được dựng (race_game.gd còn lấy ảnh E_vit_01…) nhưng game/world/pond_life.gd ẩn đi lúc
chơi và cho từng con bơi vòng vòng trong đúng ao/ruộng/khúc kênh của nó, theo dữ liệu
    swimmers.json + swimmers_atlas.png

swimmers.json: {"frame_ms", "kinds": [{"name", "kind": "duck"|"fish", "frames": [[x, y, w, h]...] (atlas),
"anim": [chỉ số khung...] (vòng hoạt hình gốc), "dirs": [+1/−1/0 mỗi ảnh: ảnh hiện khi con vật đi sang phải/trái],
"speed": px/s, "water": bơi dưới nước?, "region": [x, y, w, h] (khung vùng bơi, toạ độ bản đồ), "cell": 4,
"mask": ["0101…" mỗi hàng ô] (ô đi/bơi được trong khung), "start": [x, y] (tâm lúc đầu)}]}
"""
from __future__ import annotations

import json
import os
import re

import numpy as np
from PIL import Image
from scipy import ndimage

## Layer là con vật bơi/đi lang thang (vịt, cá tra) – tên theo file art.
SWIMMER_RE = re.compile(r"^(N_bac_vit__\d+|N_vit__\d+|E_vit_\d+|N_bac_ca_tra__\d+|C_ca_tra_con_\d+)$")
## Layer mặt nước/ruộng có thể chứa con vật.
WATER_RE = re.compile(r"(ao_|ruong|dam_sen|song|kenh|ao$|_ao|E_ruong)")
## Lề trong (px) so với bờ ao.
INSET = 3
## Khung tối đa quanh tâm con vật khi vùng bơi là sông/kênh lớn.
WINDOW = (280, 160)
## Ô của mặt nạ vùng bơi (px).
CELL = 4


def is_swimmer(row) -> bool:
    return bool(SWIMMER_RE.match(row["name"]))


def _kind(name: str) -> str:
    return "fish" if "ca_tra" in name else "duck"


def _region(row, rows, L, cx, cy):
    """Vùng bơi: thành phần liên thông (alpha) của layer mặt nước/ruộng trên cùng nằm dưới tâm con vật, cắt trong
    khung WINDOW quanh tâm. → (x0, y0, mặt nạ bool) hoặc None (con vật trên cạn)."""
    best = None
    for r in rows:
        if r["name"] == row["name"] or r["top"] not in ("00_Ground", "01_Water", "02_Decor_Duoi"):
            continue
        if not WATER_RE.search(r["name"]):
            continue
        fr = r["frames"][0]
        if fr is None:
            continue
        img = L.image(r, fr[0])
        if not (fr[1] <= cx < fr[1] + img.width and fr[2] <= cy < fr[2] + img.height):
            continue
        a = np.asarray(img)[..., 3] > 0
        if not a[cy - fr[2], cx - fr[1]]:
            continue
        best = (fr, a)  # layer vẽ sau (trên cùng) thắng
    if best is None:
        return None
    fr, a = best
    wx0, wy0 = max(cx - WINDOW[0] // 2, fr[1]), max(cy - WINDOW[1] // 2, fr[2])
    wx1, wy1 = min(cx + WINDOW[0] // 2, fr[1] + a.shape[1]), min(cy + WINDOW[1] // 2, fr[2] + a.shape[0])
    sub = a[wy0 - fr[2]:wy1 - fr[2], wx0 - fr[1]:wx1 - fr[1]]
    sub = ndimage.binary_erosion(sub, iterations=INSET)
    lab, _ = ndimage.label(sub)
    ly, lx = cy - wy0, cx - wx0
    if not (0 <= ly < sub.shape[0] and 0 <= lx < sub.shape[1]) or lab[ly, lx] == 0:
        return None
    m = lab == lab[ly, lx]
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return int(wx0 + x0), int(wy0 + y0), m[y0:y1, x0:x1]


def _encode(mask):
    """Mặt nạ bool → ô CELL px, mỗi hàng một chuỗi '0'/'1' (ô bơi được khi ≥ 75% điểm thuộc vùng)."""
    h, w = mask.shape
    gh, gw = (h + CELL - 1) // CELL, (w + CELL - 1) // CELL
    out = []
    for gy in range(gh):
        line = []
        for gx in range(gw):
            blk = mask[gy * CELL:(gy + 1) * CELL, gx * CELL:(gx + 1) * CELL]
            line.append("1" if blk.mean() >= 0.75 else "0")
        out.append("".join(line))
    return out


def build(rows, L, out_dir, frame_ms, log):
    swimmers = [r for r in rows if is_swimmer(r)]
    sheet_items = []  # (ảnh, chỉ số con, chỉ số ảnh)
    kinds = []
    for row in swimmers:
        frames = [f for f in row["frames"] if f is not None]
        if not frames:
            continue
        uniq, index, anim = [], {}, []
        for f in frames:
            if f[0] not in index:
                index[f[0]] = len(uniq)
                uniq.append(L.image(row, f[0], f[3]))
            anim.append(index[f[0]])
        cycle = []
        for a in anim:
            if not cycle or cycle[-1] != a:
                cycle.append(a)
        while len(cycle) > 1 and cycle[0] == cycle[-1]:
            cycle.pop()
        # bước dịch chuyển giữa hai frame liền kề (bỏ bước nhảy về đầu vòng) → tốc độ + hướng của từng ảnh
        steps, img_dx = [], {}
        for a, b in zip(row["frames"], row["frames"][1:]):
            if a is None or b is None:
                continue
            dx, dy = b[1] - a[1], b[2] - a[2]
            if abs(dx) + abs(dy) <= 12:
                steps.append((dx, dy))
                img_dx.setdefault(index[a[0]], []).append(dx)
        dirs = [int(np.sign(np.mean(img_dx.get(i, [0])))) for i in range(len(uniq))]
        dist = float(np.mean([abs(s[0]) + abs(s[1]) for s in steps])) if steps else 0.0
        speed = max(6.0, min(40.0, dist / (frame_ms / 1000.0)))
        w0, h0 = uniq[0].size
        cx, cy = frames[0][1] + w0 // 2, frames[0][2] + h0 // 2
        reg = _region(row, rows, L, cx, cy)
        if reg is None:
            # trên cạn / ruộng khô: quanh đoạn đường đi gốc (nới 12 px)
            xs = [f[1] + w0 // 2 for f in frames]
            ys = [f[2] + h0 // 2 for f in frames]
            rx0, ry0 = min(xs) - 12, min(ys) - 12
            mask = np.ones((max(ys) + 12 - ry0, max(xs) + 12 - rx0), bool)
            water = False
        else:
            rx0, ry0, mask = reg
            water = True
        k = len(kinds)
        for i, img in enumerate(uniq):
            sheet_items.append((img, k, i))
        kinds.append({"name": row["name"], "kind": _kind(row["name"]), "frames": [None] * len(uniq),
                      "anim": cycle, "dirs": dirs, "speed": round(speed, 1), "water": water,
                      "region": [int(rx0), int(ry0), int(mask.shape[1]), int(mask.shape[0])],
                      "cell": CELL, "mask": _encode(mask), "start": [int(cx), int(cy)]})
    # atlas: xếp hàng ngang, xuống dòng khi quá 1024 px
    x = y = row_h = 0
    places = []
    for img, k, i in sheet_items:
        if x + img.width > 1024:
            x, y, row_h = 0, y + row_h + 1, 0
        places.append((x, y))
        x += img.width + 1
        row_h = max(row_h, img.height)
    W, H = 1024, max(1, y + row_h)
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (img, k, i), (px, py) in zip(sheet_items, places):
        sheet.paste(img, (px, py))
        kinds[k]["frames"][i] = [px, py, img.width, img.height]
    sheet.save(os.path.join(out_dir, "swimmers_atlas.png"), optimize=True)
    with open(os.path.join(out_dir, "swimmers.json"), "w", encoding="utf8") as f:
        json.dump({"frame_ms": frame_ms, "kinds": kinds}, f, ensure_ascii=False, separators=(",", ":"))
    log("swimmers: %d con (%d vịt, %d cá; %d dưới nước), atlas %dx%d" % (
        len(kinds), sum(1 for k in kinds if k["kind"] == "duck"), sum(1 for k in kinds if k["kind"] == "fish"),
        sum(1 for k in kinds if k["water"]), W, H))
    return {r["name"] for r in swimmers}
