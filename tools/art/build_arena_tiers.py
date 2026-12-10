# -*- coding: utf-8 -*-
"""Khán đài nhiều tầng + đám đông nhỏ cho BattleArena (cả 3 sân).

Sau hai hàng khán giả lớn đứng sát rào (arena_crowd.png) là KHÁN ĐÀI NHIỀU TẦNG đầy người nhỏ hơn (xa hơn) →
sân trông rộng và sâu thay vì một bức tường đầu người:

  chieu / toi (Ao Làng) – hai cánh giàn tre có bạt xanh che, chừa giữa để thấy đình.
  lien_tinh             – khán đài bê tông 12 bậc, lối đi có bậc thang + cột thép đỡ mái.
  olympic               – khán đài ghế nhựa 15 bậc trong nhà thi đấu tối, bậc thang có đèn, băng LED tầng trên.

Xuất ra game/art/arena/:
  arena_minicrowd.png        – atlas người nhỏ: ô 12×20 (×2 px thế giới), cột = kiểu người, hàng = tư thế
                               (0 đứng, 1 giơ hai tay, 2 vẫy cờ/khăn/biển/gậy sáng).
  arena_tiers.png            – khán đài Ao Làng (toi dùng chung, tô màu tối bằng modulate).
  arena_lien_tinh_tiers.png, arena_olympic_tiers.png
  arena_tiers.json           – hình học từng khán đài (hàng, độ cong, khoảng, mật độ, màu mờ xa, bộ kiểu người)
                               để game/battle/arena_tiers.gd đặt người khớp đúng bậc ghế.

Lớp "tiers": gốc thế giới (-400, -520), 900×240 px ảnh, thị sai h = 0.7, vy = 0.06 (giữa mid và bunt).
Chạy: python tools/art/build_arena_tiers.py [--preview <thư_mục>]
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import build_arena as BA  # noqa: E402

PX = BA.PX
rgba = BA.rgba
mix = BA.mix
rect = BA.rect
w2a = BA.w2a

L_TIERS = (-400, -520, 900, 240)
CELL_W, CELL_H = 12, 20
OUTLINE = (44, 32, 34)

# ------------------------------------------------------------------ hình học khán đài (thế giới)

TIERS = {
    "chieu": {"rows": 6, "y0": -118.0, "step": 20.0, "curve": 20.0, "spacing": 24.0, "empty": 0.12,
              "spans": [[-400.0, 228.0], [772.0, 1400.0]],
              "tint_low": [255, 255, 255], "tint_high": [236, 226, 214]},
    "lien_tinh": {"rows": 12, "y0": -116.0, "step": 19.0, "curve": 22.0, "spacing": 23.0, "empty": 0.06,
                  "aisles": [-230.0, 140.0, 860.0, 1230.0], "aisle_w": 30.0,
                  "tint_low": [255, 255, 255], "tint_high": [214, 212, 220]},
    "olympic": {"rows": 15, "y0": -116.0, "step": 19.0, "curve": 22.0, "spacing": 22.0, "empty": 0.02,
                "aisles": [-250.0, 120.0, 500.0, 880.0, 1250.0], "aisle_w": 26.0,
                "tint_low": [196, 196, 214], "tint_high": [92, 92, 128]},
}


def q_of(wx):
    return ((wx - 500.0) / 610.0) ** 2


def feet_y(cfg, r, wx):
    return cfg["y0"] - cfg["step"] * r + cfg["curve"] * q_of(wx)


def spans_of(cfg):
    if "spans" in cfg:
        return cfg["spans"]
    out = []
    x = -400.0
    for a in cfg.get("aisles", []):
        out.append([x, a - cfg["aisle_w"] * 0.5])
        x = a + cfg["aisle_w"] * 0.5
    out.append([x, 1400.0])
    return out


def in_spans(spans, wx):
    return any(a <= wx < b for a, b in spans)


# ------------------------------------------------------------------ người nhỏ

SKINS = [((236, 190, 150), (204, 150, 112)), ((214, 160, 118), (176, 124, 88)), ((178, 124, 86), (140, 92, 62))]
HAIR_BLACK = (34, 28, 30)
HAIR_GREY = (176, 172, 168)
NON_LA = ((236, 218, 166), (196, 170, 110))

# Kiểu người: (tóc, mũ, áo, màu áo, màu phụ, vật cầm khi vẫy, trẻ em)
# tóc: short/long/grey/bun ; mũ: none/nonla/cap/helmet/khan/bucket ; áo: plain/stripe/baba/jersey/collar/tank
VILLAGE = [
    ("short", "nonla", "baba", (120, 84, 56), None, "towel", False),
    ("long", "nonla", "plain", (236, 236, 226), None, "fan", False),
    ("short", "khan", "plain", (70, 90, 150), None, "towel", False),
    ("grey", "none", "baba", (82, 62, 52), None, "hat", False),
    ("short", "bucket", "stripe", (60, 120, 70), (230, 226, 210), "towel", False),
    ("bun", "none", "baba", (150, 60, 70), None, "fan", False),
    ("short", "cap", "plain", (220, 220, 214), (190, 50, 44), "towel", False),
    ("short", "none", "tank", (236, 236, 226), None, "hat", False),
    ("long", "none", "plain", (230, 160, 180), None, "fan", True),
    ("short", "none", "stripe", (60, 110, 190), (236, 236, 230), "flag", True),
    ("short", "nonla", "plain", (150, 150, 150), None, "towel", False),
    ("grey", "khan", "baba", (60, 52, 70), None, "hat", False),
    ("short", "cap", "collar", (200, 70, 50), (240, 240, 230), "towel", False),
    ("long", "nonla", "baba", (90, 120, 160), None, "fan", False),
    ("short", "helmet", "plain", (240, 200, 70), (60, 150, 220), "towel", False),
    ("short", "none", "plain", (110, 150, 90), None, "flag", False),
]
TOWN = [
    ("short", "cap", "plain", (220, 60, 50), (240, 240, 240), "towel", False),
    ("short", "helmet", "collar", (60, 90, 170), (230, 70, 60), "flag", False),
    ("long", "none", "plain", (250, 210, 70), None, "fan", False),
    ("short", "none", "stripe", (40, 40, 50), (220, 220, 220), "towel", False),
    ("short", "cap", "plain", (240, 240, 236), (40, 90, 180), "sign", False),
    ("bun", "none", "plain", (90, 190, 170), None, "fan", False),
    ("short", "none", "tank", (60, 70, 90), None, "towel", False),
    ("short", "bucket", "collar", (200, 160, 110), (90, 70, 50), "towel", False),
    ("long", "cap", "plain", (240, 140, 60), (250, 250, 250), "flag", False),
    ("short", "helmet", "plain", (130, 60, 150), (240, 240, 240), "towel", False),
    ("grey", "none", "collar", (180, 200, 230), (240, 240, 240), "hat", False),
    ("short", "none", "plain", (200, 40, 50), None, "flag", True),
    ("short", "khan", "plain", (120, 120, 120), None, "towel", False),
    ("long", "none", "stripe", (240, 120, 160), (255, 236, 236), "fan", False),
    ("short", "cap", "stripe", (40, 140, 80), (240, 240, 230), "sign", False),
    ("short", "nonla", "plain", (70, 110, 180), None, "towel", False),
]
STADIUM = [
    ("short", "none", "jersey", (210, 36, 40), (250, 210, 60), "stick", False),
    ("short", "cap", "jersey", (210, 36, 40), (250, 210, 60), "flag", False),
    ("long", "none", "jersey", (250, 200, 50), (200, 40, 40), "stick", False),
    ("short", "none", "jersey", (40, 90, 200), (240, 240, 240), "sign", False),
    ("bun", "none", "plain", (240, 240, 240), None, "stick", False),
    ("short", "cap", "plain", (30, 30, 40), (210, 36, 40), "towel", False),
    ("short", "none", "jersey", (250, 200, 50), (40, 40, 40), "flag", False),
    ("long", "cap", "jersey", (40, 90, 200), (250, 210, 60), "stick", False),
    ("short", "none", "collar", (230, 230, 236), (210, 36, 40), "sign", False),
    ("grey", "none", "plain", (90, 90, 110), None, "towel", False),
    ("short", "helmet", "jersey", (210, 36, 40), (240, 240, 240), "flag", False),
    ("short", "none", "jersey", (240, 120, 40), (240, 240, 240), "stick", True),
    ("long", "none", "plain", (200, 80, 160), None, "stick", False),
    ("short", "bucket", "jersey", (250, 200, 50), (200, 40, 40), "towel", False),
    ("short", "none", "stripe", (210, 36, 40), (250, 250, 250), "sign", False),
    ("short", "cap", "jersey", (40, 160, 90), (250, 250, 250), "flag", False),
]
TYPES = VILLAGE + TOWN + STADIUM
POOLS = {"chieu": list(range(0, 16)) + [16 + 2, 16 + 6, 16 + 12, 16 + 15],
         "lien_tinh": list(range(16, 32)) + [0, 2, 6, 10, 14, 32 + 4, 32 + 9],
         "olympic": list(range(32, 48)) + [16, 19, 20, 24, 29]}


def _px(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), rgba(c))


def _hline(img, x0, x1, y, c):
    for x in range(x0, x1 + 1):
        _px(img, x, y, c)


def paint_person(kind, pose, idx):
    hair, hat, shirt, col, col2, prop, kid = kind
    img = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    skin, skin_d = SKINS[idx % 3]
    dy = 3 if kid else 0  # trẻ em thấp hơn
    shirt_d = mix(col, (20, 16, 24), 0.32)
    # Thân (vai y 11, thân 12..19).
    _hline(img, 3, 7, 11 + dy, col)
    for y in range(12 + dy, CELL_H):
        _hline(img, 2, 8, y, col)
        _px(img, 8, y, shirt_d)
    if shirt == "stripe" and col2:
        for y in range(13 + dy, CELL_H, 2):
            _hline(img, 2, 7, y, col2)
    elif shirt == "baba":
        for y in range(13 + dy, CELL_H, 2):
            _px(img, 5, y, mix(col, (240, 230, 200), 0.6))
        _px(img, 4, 11 + dy, skin)
        _px(img, 5, 12 + dy, skin)
    elif shirt == "jersey" and col2:
        _hline(img, 3, 7, 11 + dy, col2)
        _px(img, 2, 12 + dy, col2)
        _px(img, 8, 12 + dy, col2)
        _hline(img, 2, 8, 15 + dy, col2)
    elif shirt == "collar" and col2:
        _px(img, 4, 11 + dy, col2)
        _px(img, 6, 11 + dy, col2)
        _px(img, 5, 12 + dy, skin)
    elif shirt == "tank":
        _px(img, 2, 12 + dy, skin)
        _px(img, 8, 12 + dy, skin)
        _px(img, 2, 13 + dy, skin)
        _px(img, 8, 13 + dy, skin_d)
    # Cổ + đầu (x 3..7, y 5..10).
    _px(img, 5, 11 + dy, skin) if shirt not in ("baba",) else None
    for y in range(5 + dy, 11 + dy):
        _hline(img, 3, 7, y, skin)
        _px(img, 7, y, skin_d)
    _px(img, 4, 8 + dy, (40, 30, 30))
    _px(img, 6, 8 + dy, (40, 30, 30))
    # Tóc.
    hc = HAIR_GREY if hair == "grey" else HAIR_BLACK
    _hline(img, 3, 7, 4 + dy, hc)
    _hline(img, 3, 7, 5 + dy, hc)
    _px(img, 3, 6 + dy, hc)
    _px(img, 7, 6 + dy, hc)
    if hair == "long":
        for y in range(6 + dy, 13 + dy):
            _px(img, 2, y, hc)
            _px(img, 8, y, hc)
    elif hair == "bun":
        _hline(img, 4, 6, 3 + dy, hc)
    # Mũ.
    if hat == "nonla":
        lit, sh = NON_LA
        for k, (a, b) in enumerate([(5, 5), (4, 6), (3, 7), (2, 8), (1, 9)]):
            _hline(img, a, b, 1 + dy + k, lit if k < 4 else sh)
        _px(img, 6, 3 + dy, sh)
        _px(img, 7, 4 + dy, sh)
    elif hat == "cap" and col2:
        _hline(img, 3, 7, 3 + dy, col2)
        _hline(img, 3, 7, 4 + dy, col2)
        _hline(img, 2, 8, 5 + dy, mix(col2, (0, 0, 0), 0.3))
    elif hat == "helmet":
        hcol = col2 or (220, 40, 40)
        _hline(img, 3, 7, 2 + dy, hcol)
        for y in range(3 + dy, 6 + dy):
            _hline(img, 2, 8, y, hcol)
        _px(img, 3, 3 + dy, mix(hcol, (255, 255, 255), 0.5))
        _hline(img, 3, 7, 6 + dy, (40, 40, 50))
    elif hat == "khan":
        for x in range(3, 8):
            for y in (4 + dy, 5 + dy):
                _px(img, x, y, (30, 30, 34) if (x + y) % 2 else (236, 236, 230))
    elif hat == "bucket":
        hc2 = (120, 130, 80)
        _hline(img, 3, 7, 3 + dy, hc2)
        _hline(img, 3, 7, 4 + dy, hc2)
        _hline(img, 2, 8, 5 + dy, mix(hc2, (0, 0, 0), 0.25))
    # Tay.
    sleeve = col if shirt != "tank" else skin
    if pose == 0:
        for y in range(12 + dy, 17 + dy):
            c = shirt_d if y < 14 + dy else skin_d
            _px(img, 1, y, c)
            _px(img, 9, y, c)
    else:
        right_up = True
        left_up = pose == 1
        for side, up in ((1, left_up), (9, right_up)):
            if up:
                for y in range(2 + dy, 12 + dy):
                    c = sleeve if y >= 9 + dy else skin
                    _px(img, side, y, c)
            else:
                for y in range(12 + dy, 17 + dy):
                    _px(img, side, y, shirt_d if y < 14 + dy else skin_d)
        if pose == 2:
            _paint_prop(img, prop, col, col2, dy)
    img = BA.outline(img, OUTLINE)
    return img


def _paint_prop(img, prop, col, col2, dy):
    """Vật cầm trên tay phải đang giơ (x 9, đỉnh y 2)."""
    top = 2 + dy
    if prop == "flag":
        c = col2 or (250, 210, 60)
        for y in range(top - 2, top + 3):
            _px(img, 9, y, (90, 70, 50))
        for y in range(top - 2, top + 1):
            _hline(img, 10, 11, y, col if col != (240, 240, 240) else (210, 40, 40))
        _px(img, 11, top - 2, c)
    elif prop == "towel":
        c = col2 or (240, 240, 236)
        for y in range(top - 1, top + 3):
            _px(img, 10, y, c)
        _px(img, 11, top - 1, c)
    elif prop == "sign":
        for y in range(top - 2, top + 1):
            _hline(img, 6, 11, y, (248, 246, 236))
        _hline(img, 7, 10, top - 1, (200, 40, 40))
    elif prop == "stick":
        for y in range(top - 3, top + 1):
            _px(img, 9, y, (255, 240, 140))
        _px(img, 9, top - 3, (255, 255, 230))
    elif prop == "fan":
        _hline(img, 9, 11, top - 1, (236, 220, 170))
        _hline(img, 9, 11, top, (210, 190, 140))
    elif prop == "hat":
        _hline(img, 9, 11, top - 1, NON_LA[0])
        _px(img, 10, top - 2, NON_LA[0])


def build_minicrowd():
    cols = len(TYPES)
    atlas = Image.new("RGBA", (cols * CELL_W, 3 * CELL_H), (0, 0, 0, 0))
    for i, kind in enumerate(TYPES):
        for pose in range(3):
            atlas.alpha_composite(paint_person(kind, pose, i), (i * CELL_W, pose * CELL_H))
    return atlas


# ------------------------------------------------------------------ khán đài

def _column_rows(cfg, wx):
    """Các bậc (r, y ảnh) tại cột thế giới wx, từ trên xuống."""
    out = []
    for r in range(cfg["rows"] - 1, -1, -1):
        _, ay = w2a(L_TIERS, wx, feet_y(cfg, r, wx))
        out.append((r, ay))
    return out


def tiers_ao_lang():
    cfg = TIERS["chieu"]
    spec = L_TIERS
    w, h = spec[2], spec[3]
    img = BA.new_layer(spec)
    d = ImageDraw.Draw(img)
    plank, plank_d, plank_l = (206, 176, 108), (150, 118, 66), (230, 206, 146)
    pole, pole_d = (176, 142, 84), (120, 92, 50)
    spans = cfg["spans"]
    step_a = int(cfg["step"] / PX)
    _, ground = w2a(spec, 0, -60)
    for x in range(w):
        wx = spec[0] + x * PX
        if not in_spans(spans, wx):
            continue
        for r, ay in _column_rows(cfg, wx):
            # Ván ngồi tre (mắt tre mỗi 9 px) + khoảng hở bên dưới (thấy bóng tối giữa các bậc).
            c = plank_l if ((x + r * 3) % 9) else plank_d
            _px(img, x, ay - 2, plank_l)
            _px(img, x, ay - 1, c)
            _px(img, x, ay, plank)
            for y in range(ay + 1, ay + step_a - 2):
                _px(img, x, y, (64, 52, 44) if y < ay + 3 else (88, 72, 56))
        # Gầm giàn dưới bậc thấp nhất.
        _, a0 = w2a(spec, wx, feet_y(cfg, 0, wx))
        for y in range(a0 + 1, ground):
            _px(img, x, y, (70, 58, 46))
    # Cột tre + giằng chéo.
    for a, b in spans:
        for wx in np.arange(a + 14, b, 56.0):
            x, _ = w2a(spec, wx, 0)
            _, top = w2a(spec, wx, feet_y(cfg, cfg["rows"] - 1, wx) - 74)
            for y in range(top, ground):
                _px(img, x, y, pole)
                _px(img, x + 1, y, pole_d)
                if (y - top) % 11 == 0:
                    _px(img, x, y, pole_d)
        # Lan can trên cùng.
        for wx in np.arange(a, b, PX):
            x, ay = w2a(spec, wx, feet_y(cfg, cfg["rows"] - 1, wx) - 30)
            _px(img, x, ay, pole)
            _px(img, x, ay + 1, pole_d)
    # Cột đầu cánh + ván chắn hông (cánh không bị cắt cụt giữa chừng).
    for a, b in spans:
        for edge in (a, b - PX):
            if edge <= -398 or edge >= 1398:
                continue
            x, _ = w2a(spec, edge, 0)
            _, top = w2a(spec, edge, feet_y(cfg, cfg["rows"] - 1, edge) - 74)
            for y in range(top, ground):
                for k in range(3):
                    _px(img, x - 1 + k, y, pole if k < 2 else pole_d)
            _, ylo = w2a(spec, edge, feet_y(cfg, 0, edge))
            _, yhi = w2a(spec, edge, feet_y(cfg, cfg["rows"] - 1, edge))
            d.line([x, ylo, x + (12 if edge == a else -12), yhi], fill=rgba(pole_d))
            d.line([x, yhi, x + (12 if edge == a else -12), ylo], fill=rgba(pole_d))
    # Bạt che xanh (hai cánh) trên 4 cột: mép răng cưa, sọc trắng.
    for a, b in spans:
        x0, _ = w2a(spec, a + 4, 0)
        x1, _ = w2a(spec, b - 4, 0)
        for x in range(max(0, x0), min(w, x1)):
            wx = spec[0] + x * PX
            _, top = w2a(spec, wx, feet_y(cfg, cfg["rows"] - 1, wx) - 86)
            stripe = ((x - x0) // 14) % 2
            col = (40, 110, 200) if stripe else (60, 140, 220)
            for y in range(top - 9, top + 1):
                _px(img, x, y, mix(col, (255, 255, 255), 0.18) if y < top - 7 else col)
            if (x - x0) % 8 < 4:
                _px(img, x, top + 1, col)
                _px(img, x, top + 2, mix(col, (0, 0, 0), 0.2))
            # Bóng râm dưới bạt (rơi lên hàng trên cùng).
            for y in range(top + 2, top + 22):
                if img.getpixel((x, y))[3] == 0:
                    continue
                p = img.getpixel((x, y))
                img.putpixel((x, y), rgba(mix(p[:3], (40, 46, 70), 0.28)))
    return BA.haze(img, BA.HAZE_CROWD, 0.18)


def tiers_lien_tinh():
    cfg = TIERS["lien_tinh"]
    spec = L_TIERS
    w, h = spec[2], spec[3]
    img = BA.new_layer(spec)
    spans = spans_of(cfg)
    step_a = int(cfg["step"] / PX)
    _, ground = w2a(spec, 0, -60)
    sections = [(56, 104, 180), (236, 236, 228), (200, 54, 46)]
    for x in range(w):
        wx = spec[0] + x * PX
        aisle = not in_spans(spans, wx)
        sec = sum(1 for a in cfg["aisles"] if a < wx) % 3
        rows = _column_rows(cfg, wx)
        top_r, top_y = rows[0]
        # Tường sau khán đài + cửa thông gió.
        for y in range(max(0, top_y - 36), top_y - 2):
            c = (118, 114, 118) if y > top_y - 30 else (150, 146, 148)
            if (top_y - 24) <= y <= (top_y - 16) and (x // 6) % 4 == 0:
                c = (60, 60, 70)
            _px(img, x, y, c)
        _px(img, x, top_y - 37, (190, 188, 186))
        for r, ay in rows:
            if aisle:
                # Bậc thang lối đi: hai nửa bậc mỗi hàng, tay vịn giữa.
                for y in range(ay - 2, ay + step_a - 2):
                    k = (y - (ay - 2)) % (step_a // 2 or 1)
                    c = (214, 212, 204) if k < 2 else (168, 166, 160)
                    _px(img, x, y, c)
                continue
            _px(img, x, ay - 2, (226, 224, 216))
            _px(img, x, ay - 1, (206, 204, 198))
            _px(img, x, ay, sections[sec] if r % 2 == 0 else mix(sections[sec], (40, 40, 50), 0.25))
            for y in range(ay + 1, ay + step_a - 2):
                _px(img, x, y, (150, 148, 146) if y < ay + 3 else (172, 170, 166))
        _, a0 = w2a(spec, wx, feet_y(cfg, 0, wx))
        for y in range(a0 + 1, ground):
            _px(img, x, y, (140, 138, 136))
    # Tay vịn thép giữa lối đi + cột thép đỡ mái (đứng ở lối đi, vươn lên khỏi tường sau).
    d = ImageDraw.Draw(img)
    for a in cfg["aisles"]:
        x, _ = w2a(spec, a, 0)
        _, ytop = w2a(spec, a, feet_y(cfg, cfg["rows"] - 1, a) - 36)
        _, ybot = w2a(spec, a, feet_y(cfg, 0, a))
        d.line([x, ytop + 36 // PX, x, ybot], fill=rgba((196, 200, 206)))
        for y in range(0, ytop + 2):
            _px(img, x - 2, y, (70, 76, 88))
            _px(img, x - 1, y, (96, 104, 118))
            _px(img, x, y, (70, 76, 88))
        for y in range(4, ytop, 26):
            d.line([x + 1, y, x + 12, y + 10], fill=rgba((70, 76, 88)))
            d.line([x - 3, y, x - 14, y + 10], fill=rgba((70, 76, 88)))
    return BA.haze(img, BA.HAZE_MID, 0.16)


def tiers_olympic():
    cfg = TIERS["olympic"]
    spec = L_TIERS
    w, h = spec[2], spec[3]
    img = BA.new_layer(spec)
    spans = spans_of(cfg)
    step_a = int(cfg["step"] / PX)
    _, ground = w2a(spec, 0, -60)
    for x in range(w):
        wx = spec[0] + x * PX
        aisle = not in_spans(spans, wx)
        rows = _column_rows(cfg, wx)
        top_r, top_y = rows[0]
        # Băng LED tầng trên + tường VIP tối phía trên.
        for y in range(max(0, top_y - 60), top_y - 2):
            k = top_y - 2 - y
            if k < 20:
                c = (20, 20, 34)
            elif k < 32:
                c = (34, 20, 18) if 22 <= k <= 29 else (18, 16, 30)
            else:
                c = (24, 24, 40) if k < 56 else (40, 40, 60)
            _px(img, x, y, c)
        for r, ay in rows:
            dark = 0.15 + 0.55 * (r / (cfg["rows"] - 1))
            if aisle:
                for y in range(ay - 2, ay + step_a - 2):
                    k = (y - (ay - 2)) % (step_a // 2 or 1)
                    _px(img, x, y, mix((70, 70, 90), (10, 10, 20), dark) if k < 2 else mix((40, 40, 56), (8, 8, 16), dark))
                continue
            seat = (176, 32, 40) if r < 7 else (36, 70, 170)
            # Lưng ghế nhựa mỗi 11 px (ghế trống lộ ra khi không có người).
            seat_x = (x % 11)
            back = mix(seat, (8, 8, 18), dark)
            for y in range(ay - 6, ay - 1):
                if 2 <= seat_x <= 8:
                    _px(img, x, y, back if y > ay - 6 else mix(back, (255, 255, 255), 0.18))
            _px(img, x, ay - 1, mix((90, 90, 110), (8, 8, 16), dark))
            _px(img, x, ay, mix((60, 60, 80), (8, 8, 16), dark))
            for y in range(ay + 1, ay + step_a - 2):
                _px(img, x, y, mix((36, 36, 52), (6, 6, 12), dark))
        _, a0 = w2a(spec, wx, feet_y(cfg, 0, wx))
        for y in range(a0 + 1, ground):
            _px(img, x, y, (30, 30, 44))
    # Đèn bậc thang lối đi (vàng, nhỏ) + chữ chạy trên băng LED.
    for a in cfg["aisles"]:
        for r in range(cfg["rows"]):
            for side in (-1, 1):
                wx = a + side * (cfg["aisle_w"] * 0.5 - 3)
                x, ay = w2a(spec, wx, feet_y(cfg, r, wx))
                _px(img, x, ay - 1, (255, 206, 90))
    for x0 in range(0, w, 160):
        wx = spec[0] + (x0 + 40) * PX
        _, top_y = w2a(spec, wx, feet_y(cfg, cfg["rows"] - 1, wx))
        import build_arena_venues as BV
        BV.draw_text(img, "OLYMPIC ĐÁ GÀ", x0 + 6, top_y - 30, (255, 190, 60))
    # Cửa sổ phòng VIP sáng.
    for x0 in range(10, w, 48):
        wx = spec[0] + (x0 + 10) * PX
        _, top_y = w2a(spec, wx, feet_y(cfg, cfg["rows"] - 1, wx))
        rect(img, x0, top_y - 52, 22, 9, (70, 80, 120))
        rect(img, x0 + 1, top_y - 51, 20, 7, (150, 160, 200))
        rect(img, x0 + 1, top_y - 51, 20, 2, (200, 210, 236))
    return img


def write_json(path):
    out = {}
    for key, cfg in TIERS.items():
        c = dict(cfg)
        c["spans"] = spans_of(cfg)
        c["pool"] = POOLS[key]
        out[key] = c
    out["cell"] = [CELL_W, CELL_H]
    out["types"] = len(TYPES)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


# ------------------------------------------------------------------ xem trước (không thị sai, camera ở giữa)

def preview(out_dir, atlas, layers):
    rng = np.random.default_rng(7)
    os.makedirs(out_dir, exist_ok=True)
    A = BA.OUT_DIR
    spec_pos = {"sky": (-400, -1100), "far": (-400, -340), "mid": (-400, -520), "tiers": (-400, -520),
                "bunt": (-400, -440), "stands": (-400, -240), "fence": (-400, -170), "floor": (-400, -80),
                "front": (-400, 20)}
    for venue, prefix in (("chieu", "arena_"), ("lien_tinh", "arena_lien_tinh_"), ("olympic", "arena_olympic_")):
        canvas = Image.new("RGBA", (900, 620), (0, 0, 0, 255))
        for k in ["sky", "far", "mid", "tiers", "bunt", "stands", "floor", "fence", "front"]:
            if k == "tiers":
                im = layers[venue]
            else:
                f = os.path.join(A, prefix + k + ".png")
                if not os.path.exists(f):
                    f = os.path.join(A, "arena_" + k + ".png")
                im = Image.open(f).convert("RGBA")
            x, y = spec_pos[k]
            canvas.alpha_composite(im, ((x + 400) // 2, (y + 1100) // 2))
            if k == "tiers":
                cfg = TIERS[venue]
                spans = spans_of(cfg)
                pool = POOLS[venue]
                for r in range(cfg["rows"] - 1, -1, -1):
                    wx = -400.0 + rng.random() * 8
                    while wx < 1400:
                        if in_spans(spans, wx) and in_spans(spans, wx - 10) and in_spans(spans, wx + 10) and rng.random() > cfg["empty"]:
                            t = pool[int(rng.integers(0, len(pool)))]
                            pose = 0 if rng.random() < 0.7 else int(rng.integers(1, 3))
                            cell = atlas.crop((t * CELL_W, pose * CELL_H, (t + 1) * CELL_W, (pose + 1) * CELL_H))
                            k2 = r / max(1, cfg["rows"] - 1)
                            tint = [cfg["tint_low"][i] + (cfg["tint_high"][i] - cfg["tint_low"][i]) * k2 for i in range(3)]
                            a = np.asarray(cell).astype(np.float32)
                            a[..., :3] *= np.array(tint) / 255.0
                            cell = Image.fromarray(a.astype(np.uint8), "RGBA")
                            fy = feet_y(cfg, r, wx)
                            canvas.alpha_composite(cell, (int((wx - 12 + 400) // 2), int((fy - 40 + 1100) // 2)))
                        wx += cfg["spacing"] + rng.random() * 4 - 2
        canvas.crop((0, 300, 900, 620)).resize((1800, 640), Image.NEAREST).save(os.path.join(out_dir, "tiers_%s.png" % venue))
    atlas.resize((atlas.width * 4, atlas.height * 4), Image.NEAREST).save(os.path.join(out_dir, "minicrowd_x4.png"))


def main():
    atlas = build_minicrowd()
    layers = {"chieu": tiers_ao_lang(), "lien_tinh": tiers_lien_tinh(), "olympic": tiers_olympic()}
    BA.save(atlas, "arena_minicrowd.png")
    BA.save(BA.paint_stands(), "arena_stands.png")  # chỉ lớp bậc ghế (không dựng lại cả sân Ao Làng)
    BA.save(layers["chieu"], "arena_tiers.png")
    BA.save(layers["lien_tinh"], "arena_lien_tinh_tiers.png")
    BA.save(layers["olympic"], "arena_olympic_tiers.png")
    write_json(os.path.join(BA.OUT_DIR, "arena_tiers.json"))
    print("wrote minicrowd", atlas.size, "+ 3 tiers layers + arena_tiers.json")
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], atlas, layers)


if __name__ == "__main__":
    main()
