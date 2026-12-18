"""Miếng vá nhỏ cho bản đồ thế giới (không phải dựng lại cả bản đồ) – chủ dự án 2026-12-15:
  1. sân bóng: xoá bóng đổ của cầu thủ / trọng tài đã bỏ (layer N_bong_do trong khung sân) → vẽ lại cỏ + vạch vôi
     đúng những điểm ảnh đó. World đặt bằng MapView.add_ground (trên nền, dưới mọi vật).
  2. Miếu Ông (cạnh sông, x≈2478) trùng tên Miếu Ông Trường Con → đổi bảng thành "QUAN CÔNG" (Miếu Quan Công), chữ
     pixel 3×5 cùng kiểu chữ "MIEU ONG" cũ. World Y-sort ngay sau thân miếu.

    python -I tools/art/build_map_patches.py
→ game/art/world_map/patches.png + patches.json  (mỗi miếng: vùng ảnh, toạ độ bản đồ, kiểu "ground" / "sort")
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
ASEPRITE = "D:/aseprite/build/bin/aseprite.exe"
MAP_ART = "D:/GameArt/Chick_Fighter_World_Map_Expanded_v7.aseprite"
WM = os.path.join(ROOT, "game", "art", "world_map")

FIELD = (1445, 1712, 1966, 2019)          # khung cỏ sân bóng (toạ độ bản đồ, x0 y0 x1 y1)
SIGN = (2456, 2503, 2497, 2514)           # lòng bảng hiệu miếu (41×11)
SIGN_BG = (126, 30, 42, 255)
SIGN_INK = (246, 212, 74, 255)
TEMPLE_SORT_Y = 2566                      # chân thân miếu (node N_mieu_ong_than)

GLYPHS = {
    "Q": [".A..", "A.A.", "A.A.", "A.A.", ".AAA"],
    "U": ["A.A", "A.A", "A.A", "A.A", "AAA"],
    "A": [".A.", "A.A", "AAA", "A.A", "A.A"],
    "N": ["AA.", "A.A", "A.A", "A.A", "A.A"],
    "C": [".AA", "A..", "A..", "A..", ".AA"],
    "O": [".A.", "A.A", "A.A", "A.A", ".A."],
    "G": [".AA", "A..", "A.A", "A.A", ".AA"],
}


def export_layer(name, out_dir):
    path = os.path.join(out_dir, name + ".png")
    if not os.path.exists(path):
        subprocess.run([ASEPRITE, "-b", "--layer", name, "--frame-range", "0,0", MAP_ART, "--save-as", path],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return np.array(Image.open(path).convert("RGBA"))


def field_patch(tmp):
    shadow = export_layer("N_bong_do", tmp)
    grass = export_layer("N_san_bong_co", tmp)
    lines = export_layer("N_vach_san_bong", tmp)
    x0, y0, x1, y1 = FIELD
    sh = shadow[y0:y1, x0:x1, 3] > 0
    g = grass[y0:y1, x0:x1].copy()
    ln = lines[y0:y1, x0:x1]
    on = ln[..., 3] > 0
    g[on] = ln[on]
    out = np.zeros_like(g)
    keep = sh & (g[..., 3] > 0)
    out[keep] = g[keep]
    out[keep, 3] = 255
    ys, xs = np.nonzero(keep)
    print("field: %d px of shadow repainted" % int(keep.sum()))
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    return Image.fromarray(out[by0:by1, bx0:bx1], "RGBA"), (x0 + int(bx0), y0 + int(by0))


def sign_patch():
    x0, y0, x1, y1 = SIGN
    w, h = x1 - x0, y1 - y0
    a = np.zeros((h, w, 4), np.uint8)
    a[:, :] = SIGN_BG
    text = "QUAN CONG"
    widths = [2 if ch == " " else len(GLYPHS[ch][0]) for ch in text]
    total = sum(widths) + len(text) - 1
    x = (w - total) // 2
    top = 3                                      # hàng chữ = y 2506 như chữ cũ
    for ch, cw in zip(text, widths):
        if ch != " ":
            for r, row in enumerate(GLYPHS[ch]):
                for c, v in enumerate(row):
                    if v == "A":
                        a[top + r, x + c] = SIGN_INK
        x += cw + 1
    # mũ chữ Ô (CÔNG): ô thứ 2 của chữ sau dấu cách
    ox = (w - total) // 2 + sum(widths[:6]) + 6
    a[0, ox + 1] = SIGN_INK
    a[1, ox] = SIGN_INK
    a[1, ox + 2] = SIGN_INK
    return Image.fromarray(a, "RGBA"), (x0, y0)


def build():
    tmp = os.path.join(tempfile.gettempdir(), "chick_map_patches")
    os.makedirs(tmp, exist_ok=True)
    pieces = [("san_bong_bong", "ground", 0) + field_patch(tmp), ("mieu_quan_cong", "sort", TEMPLE_SORT_Y) + sign_patch()]
    width = sum(p[3].width for p in pieces) + len(pieces)
    height = max(p[3].height for p in pieces)
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    meta = {"version": 1, "atlas": "res://game/art/world_map/patches.png", "patches": []}
    x = 0
    for name, kind, sort_y, img, pos in pieces:
        sheet.paste(img, (x, 0))
        meta["patches"].append({"name": name, "kind": kind, "region": [x, 0, img.width, img.height],
                                "pos": [int(pos[0]), int(pos[1])], "sort_y": sort_y})
        x += img.width + 1
    sheet.save(os.path.join(WM, "patches.png"))
    with open(os.path.join(WM, "patches.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("patches:", [p["name"] for p in meta["patches"]])


if __name__ == "__main__":
    sys.exit(build())
