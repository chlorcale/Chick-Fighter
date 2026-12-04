# -*- coding: utf-8 -*-
"""Xe meme ở chợ Bình Kê (cùng kiểu xe khô gà Lão Gà Khô): xuất ảnh từ file Aseprite của chủ dự án.

Nguồn (CHỈ ĐỌC): D:/GameArt/xe_*.aseprite – 256×128, 8 frame × 100 ms, layer tách (Deco_Left/Deco_Right là đồ trang
trí hai bên xe: bao cát, thau cá, hoa hướng dương, lồng gà, tháp khay trứng…).
Ra:
  tools/art/market_carts/<id>_full.png – dải 8 frame (2048×128) đủ layer
  tools/art/market_carts/<id>_core.png – dải 8 frame chỉ xe + người bán (bỏ Deco_*), dùng khi chỗ trong chợ hẹp
  game/art/npc/<portrait>.png          – chân dung hội thoại 58×56 (cắt quanh đầu người bán, như lao_ga_kho.png)
world_map_extras.py (_meme_carts) đọc hai dải trên khi dựng bản đồ.
Chạy: python tools/art/build_market_carts.py [--aseprite PATH] [--art-dir D:/GameArt]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "tools", "art", "market_carts")
NPC_DIR = os.path.join(ROOT, "game", "art", "npc")
W, H, FRAMES = 256, 128, 8
DECO_LAYERS = ("Deco_Left", "Deco_Right")

## id điểm tương tác → (file nguồn, chân dung, tâm đầu người bán (x, y đỉnh đầu) trong khung 256×128).
CARTS = {
    "market_gear": ("xe_do_nghe_ga.aseprite", "meo_gong", (128, 20)),
    "market_produce": ("xe_thu_mua_nong_san.aseprite", "meo_lich_su", (128, 21)),
    "market_seeds": ("xe_hat_giong.aseprite", "cho_walter", (128, 23)),
    "market_chicken": ("xe_ban_ga.aseprite", "meo_den_vo_tay", (128, 18)),
    "market_eggs": ("xe_ban_trung.aseprite", "doge_trung", (128, 20)),
}


def export_frames(aseprite: str, src: str, tmp: str, tag: str, ignore=()) -> list[Image.Image]:
    args = [aseprite, "-b"]
    for name in ignore:
        args += ["--ignore-layer", name]
    pattern = os.path.join(tmp, tag + "_{frame}.png").replace("\\", "/")
    args += [src, "--save-as", pattern]
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
    out = []
    for f in range(FRAMES):
        im = Image.open(os.path.join(tmp, "%s_%d.png" % (tag, f))).convert("RGBA")
        if im.size != (W, H):
            raise SystemExit("%s: khung %s, cần %dx%d" % (src, im.size, W, H))
        out.append(im)
    return out


def strip(frames: list[Image.Image]) -> Image.Image:
    s = Image.new("RGBA", (W * FRAMES, H), (0, 0, 0, 0))
    for i, im in enumerate(frames):
        s.paste(im, (i * W, 0))
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aseprite", default="D:/aseprite/build/bin/aseprite.exe")
    ap.add_argument("--art-dir", default="D:/GameArt")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for cid, (fname, portrait, (hx, hy)) in CARTS.items():
            src = os.path.join(args.art_dir, fname)
            full = export_frames(args.aseprite, src, tmp, cid + "_full")
            core = export_frames(args.aseprite, src, tmp, cid + "_core", DECO_LAYERS)
            strip(full).save(os.path.join(OUT_DIR, cid + "_full.png"))
            strip(core).save(os.path.join(OUT_DIR, cid + "_core.png"))
            face = core[0].crop((hx - 29, hy - 5, hx + 29, hy + 51))
            face.save(os.path.join(NPC_DIR, portrait + ".png"))
            print("%-15s %s  full bbox %s  core bbox %s" % (cid, fname, full[0].getbbox(), core[0].getbbox()))


if __name__ == "__main__":
    main()
