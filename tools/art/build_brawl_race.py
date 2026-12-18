"""Hình cho ĐUA XE ĐỐI KHÁNG ở trường đua (game/world/race/brawl_race.gd) – vẽ pixel bằng code, nhìn từ sau lưng.
Mật độ điểm ảnh bằng tranh tiệm xe (màn đua dựng 576×324, phóng ×2).

    python -I tools/art/build_brawl_race.py [--preview <file.png>]

→ game/art/brawl/
  riders.png + riders.json  khung 128×104, gốc = giữa đáy (bánh chạm đường). Mỗi khung 4 lớp cùng chỗ, MỖI ĐIỂM ẢNH THUỘC
        ĐÚNG MỘT LỚP (game ghép thứ tự nào cũng được, nhân màu từng lớp):
        base (không nhân màu) · paint (thân xe – màu sơn) · shirt (áo đối thủ) · helmet (nón bảo hiểm đối thủ)
        Tư thế: ride0 ride1 · lean_l1..3 lean_r1..3 (ôm cua: xe + người nghiêng 8°/16°/25°) · punch_l/r · kick_l/r ·
        hit · crash_bike · crash_rider0..3
        Người chơi (tiền tố "p_"): áo sơ mi caro đỏ, quần jean, nón kết đen lưỡi trai đỏ – như nhân vật chính ngoài bản đồ.
  props.png + props.json    vật bên đường (gốc giữa đáy): dừa, chuối, rơm, cột điện, bảng, mũi tên, nhà lá, nhà ngói,
                            chồng lốp, khán đài, cổng xuất phát / đích, đá, đèn đường, xe ba gác chở dừa, bảng quảng cáo
  sky_ / far_ / mid_ <day|river|night>.png  nền 3 lớp lặp ngang (576 rộng): trời · cảnh xa mờ · hàng dừa + nhà gần
                            chân trời – game cuộn mỗi lớp một tốc độ, chậm (khỏi chóng mặt khi vào cua)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from pixel_kit import (  # noqa: E402
    AMBER, BLACKP, CHROME, DENIM, LAMP, OL, SEAT, TAIL, TIRE, Layer, Mask, dilate, rgb, shade_map, stamp)

OUT = os.path.join(ROOT, "game", "art", "brawl")
RW, RH = 128, 104
GX, GY = 64, 103   # gốc (bánh chạm đường)
LAYERS = ["base", "paint", "shirt", "helmet"]
GRAY = [rgb("ffffff"), rgb("e6e6e6"), rgb("c2c2c2"), rgb("969696"), rgb("6c6c6c")]

# bảng màu nhân vật chính (tools/art/build_player.py PAL)
P_CAP = [rgb("4a4658"), rgb("2e2a38"), rgb("1e1a26")]
P_BRIM = [rgb("e04848"), rgb("c8323a"), rgb("8e1e2c")]
P_HAIR = [rgb("4a3a40"), rgb("2c2028"), rgb("1c141a")]
P_SKIN = [rgb("ffd9a8"), rgb("f2b47e"), rgb("d08a5c"), rgb("a5603f")]
SHOE = [rgb("5a5a6a"), rgb("3a3a46"), rgb("2a2a34")]


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


# ================================================================== vẽ có biến đổi (nghiêng xe)

class Canvas:
    """Ảnh RGBA + bản đồ "lớp sở hữu" từng điểm ảnh; mọi hình vẽ qua phép biến đổi T (xoay quanh gốc bánh)."""

    def __init__(self):
        self.a = np.zeros((RH, RW, 4), np.uint8)
        self.own = np.zeros((RH, RW), np.int8)
        self.T = lambda p: p

    def mask(self):
        return Mask(RW, RH)

    def pts(self, pts):
        return [self.T(p) for p in pts]

    def put(self, m, ramp, owner=0, kx=0.3, ky=0.7, edge=True, spec=None):
        if not m.any():
            return
        lay = Layer(RW, RH)
        lay.set_arr(self.a.copy())
        stamp(lay, m, ramp, edge=edge, kx=kx, ky=ky, spec=spec)
        self.a = lay.arr()
        if edge:
            self.own[dilate(m) & ~m] = 0
        self.own[m] = owner

    def poly(self, pts, ramp, owner=0, **kw):
        m = self.mask().poly(self.pts(pts)).arr()
        self.put(m, ramp, owner, **kw)
        return m

    def ellipse(self, cx, cy, rx, ry, ramp, owner=0, n=28, **kw):
        pts = [(cx + math.cos(t) * rx, cy + math.sin(t) * ry) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        return self.poly(pts, ramp, owner, **kw)

    def tube(self, pts, w, ramp, owner=0, **kw):
        q = self.pts(pts)
        m = self.mask().tube(q, w).arr()
        self.put(m, ramp, owner, kx=kw.pop("kx", 0.6), ky=kw.pop("ky", 0.4), **kw)
        return m

    def px(self, p, c, owner=0):
        x, y = self.T(p)
        x, y = int(round(x)), int(round(y))
        if 0 <= x < RW and 0 <= y < RH:
            self.a[y, x] = c
            self.own[y, x] = owner

    def pattern(self, m, fn):
        """Tô hoa văn lên vùng m (fn(x, y, shade) → màu)."""
        s, up, dn = shade_map(m, 0.35, 0.65)
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            self.a[y, x] = fn(x, y, s[y, x])

    def layers(self):
        out = []
        for i in range(len(LAYERS)):
            arr = self.a.copy()
            arr[self.own != i] = 0
            out.append(Image.fromarray(arr, "RGBA"))
        return out


def rot_about(cx, cy, deg, inner=None):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)

    def T(p):
        x, y = p
        if inner is not None:
            x, y = inner(p)
        dx, dy = x - cx, y - cy
        return (cx + dx * c - dy * s, cy + dx * s + dy * c)
    return T


# ================================================================== tay đua nhìn từ sau

def caro(x, y, s):
    """Áo caro đỏ của nhân vật chính (đỏ – sọc đỏ sẫm – chỉ vàng/trắng), đổ bóng theo s."""
    xi, yi = int(x), int(y)
    base = [rgb("e2584a"), rgb("b8303a"), rgb("86202e"), rgb("561a2c")]
    k = 0 if s < 0.2 else (1 if s < 0.55 else (2 if s < 0.85 else 3))
    vx = xi % 7 in (0, 1)
    hy = yi % 7 in (0, 1)
    c = base[min(k, 3)]
    if vx and hy:
        c = base[min(k + 2, 3)]
    elif vx or hy:
        c = base[min(k + 1, 3)]
    if xi % 7 == 4 and not hy:
        c = rgb("e8b04a") if k < 2 else rgb("a8782a")
    if yi % 7 == 4 and not vx:
        c = rgb("fff4e0") if k < 2 else rgb("c8b8a0")
    return c


def draw_bike_rear(cv, owner_paint=1):
    """Xe nhìn từ sau: bánh, chắn bùn, đuôi + đèn hậu, biển số, hông xe, pô (bên phải)."""
    cv.ellipse(GX, 91, 5.5, 12, TIRE)
    cv.poly([(GX - 1, 80), (GX + 1, 80), (GX + 1, 102), (GX - 1, 102)], [rgb("4a4854"), rgb("3a3843")], edge=False)
    cv.tube([(GX + 15, 80), (GX + 22, 84)], 7, CHROME, spec=(0.25, rgb("ffffff")))
    cv.ellipse(GX + 22, 84, 2.6, 3.2, [rgb("3a3e4c"), rgb("22242c")])
    cv.poly([(GX - 19, 56), (GX - 9, 54), (GX - 9, 74), (GX - 17, 72)], GRAY, owner_paint)
    cv.poly([(GX + 19, 56), (GX + 9, 54), (GX + 9, 74), (GX + 17, 72)], GRAY, owner_paint)
    cv.poly([(GX - 13, 50), (GX + 13, 50), (GX + 12, 57), (GX - 12, 57)], SEAT, ky=0.9, kx=0.1)
    cv.poly([(GX - 12, 58), (GX + 12, 58), (GX + 9, 79), (GX - 9, 79)], GRAY, owner_paint, spec=(0.18, rgb("ffffff")))
    cv.poly([(GX - 6, 78), (GX + 6, 78), (GX + 5, 85), (GX - 5, 85)], BLACKP)
    cv.poly([(GX - 7, 62), (GX + 7, 62), (GX + 6, 66), (GX - 6, 66)], TAIL)
    cv.px((GX - 4, 63), rgb("ffe0d0"))
    cv.ellipse(GX - 15, 63, 1.8, 1.6, AMBER)
    cv.ellipse(GX + 15, 63, 1.8, 1.6, AMBER)
    cv.poly([(GX - 6, 68), (GX + 6, 68), (GX + 6, 75), (GX - 6, 75)], [rgb("f4f2ea"), rgb("dedad0")])
    for x in range(GX - 4, GX + 5, 2):
        cv.px((x, 70), rgb("2a2a34"))
        cv.px((x + 1, 73), rgb("2a2a34"))


def draw_rider_rear(cv, pose, player, owner_shirt=2, owner_helmet=3, body_T=None):
    """Người ngồi trên xe nhìn từ sau. pose: ride0 / ride1 / punch_l / punch_r / kick_l / kick_r / hit."""
    base_T = cv.T
    if body_T is not None:
        cv.T = body_T
    bob = 1 if pose == "ride1" else 0
    hx = GX + (3 if pose == "hit" else 0)
    for side, leg in ((-1, "kick" if pose == "kick_l" else "peg"), (1, "kick" if pose == "kick_r" else "peg")):
        hip = (GX + side * 8, 54)
        if leg == "kick":
            knee = (GX + side * 26, 52)
            foot = (GX + side * 44, 54)
            cv.tube([hip, knee], 9, DENIM)
            cv.tube([knee, foot], 8, DENIM)
            cv.ellipse(foot[0] + side * 3, foot[1], 4, 5, SHOE)
        else:
            knee = (GX + side * 19, 60)
            foot = (GX + side * 20, 76)
            cv.tube([hip, knee], 9, DENIM)
            cv.tube([knee, foot], 7, DENIM)
            cv.poly([(foot[0] - 4, foot[1] - 1), (foot[0] + 4, foot[1] - 1), (foot[0] + 4, foot[1] + 4),
                     (foot[0] - 4, foot[1] + 4)], SHOE)
    cv.poly([(GX - 12, 48 + bob), (GX + 12, 48 + bob), (GX + 12, 54), (GX - 12, 54)], DENIM)
    torso = [(hx - 13, 22 + bob), (hx + 13, 22 + bob), (hx + 15, 36 + bob), (hx + 12, 50 + bob), (hx - 12, 50 + bob),
             (hx - 15, 36 + bob)]
    if player:
        m = cv.poly(torso, GRAY, 0)
        cv.pattern(m, caro)
    else:
        cv.poly(torso, GRAY, owner_shirt, spec=(0.2, rgb("ffffff")))
    for side in (-1, 1):
        sh = (hx + side * 12, 26 + bob)
        punching = pose == ("punch_l" if side < 0 else "punch_r")
        if punching:
            elbow = (hx + side * 28, 24 + bob)
            fist = (hx + side * 44, 23 + bob)
        else:
            elbow = (hx + side * 22, 34 + bob)
            fist = (GX + side * 30, 40)
        if player:
            m1 = cv.tube([sh, elbow], 8, GRAY, 0)
            m2 = cv.tube([elbow, fist], 7, GRAY, 0)
            cv.pattern(m1 | m2, caro)
        else:
            cv.tube([sh, elbow], 8, GRAY, owner_shirt)
            cv.tube([elbow, fist], 7, GRAY, owner_shirt)
        cv.ellipse(fist[0] + side * 2, fist[1], 4, 4, P_SKIN)
        if not punching:
            cv.tube([(fist[0] + side * 3, fist[1] + 1), (fist[0] + side * 7, fist[1] + 1)], 4, BLACKP)
    for side in (-1, 1):
        if pose != ("punch_l" if side < 0 else "punch_r"):
            cv.tube([(GX + side * 28, 37), (GX + side * 34, 22)], 1, CHROME)
            cv.ellipse(GX + side * 35, 20, 4.5, 3.5, BLACKP)
    tilt = 3 if pose == "hit" else 0
    cx, cy = hx + tilt, 12 + bob
    cv.poly([(cx - 4, cy + 6), (cx + 4, cy + 6), (cx + 4, cy + 12), (cx - 4, cy + 12)], P_SKIN)
    if player:
        cv.ellipse(cx, cy + 2, 8.5, 9, P_HAIR)
        cv.ellipse(cx - 9, cy + 4, 2, 2.6, P_SKIN)
        cv.ellipse(cx + 9, cy + 4, 2, 2.6, P_SKIN)
        cv.poly([(cx - 9.5, cy + 1), (cx - 8, cy - 5), (cx - 3, cy - 8), (cx + 3, cy - 8), (cx + 8, cy - 5),
                 (cx + 9.5, cy + 1)], P_CAP, spec=(0.25, rgb("6a6680")))
        cv.poly([(cx - 3, cy + 1), (cx - 2, cy - 2), (cx + 2, cy - 2), (cx + 3, cy + 1)], P_HAIR, edge=False)
        cv.poly([(cx - 3, cy - 2), (cx + 3, cy - 2), (cx + 3, cy - 1), (cx - 3, cy - 1)], [rgb("5a5668")], edge=False)
        cv.px((cx, cy - 8), P_BRIM[0])
        # lưỡi trai đỏ (đội xuôi) ló ra hai bên trán – nhìn từ sau hơi cao thấy rõ
        cv.poly([(cx - 13, cy - 1), (cx - 8, cy - 3), (cx - 8, cy + 1), (cx - 13, cy + 1)], P_BRIM)
        cv.poly([(cx + 8, cy - 3), (cx + 13, cy - 1), (cx + 13, cy + 1), (cx + 8, cy + 1)], P_BRIM)
        cv.tube([(cx - 7, cy - 4), (cx, cy - 7), (cx + 7, cy - 4)], 1, [rgb("6a6680")], edge=False)
    else:
        cv.ellipse(cx, cy + 1, 10, 10.5, GRAY, owner_helmet, spec=(0.22, rgb("ffffff")))
        cv.poly([(cx - 1, cy - 9), (cx + 1, cy - 9), (cx + 1, cy + 10), (cx - 1, cy + 10)],
                [rgb("4a4a52"), rgb("3a3a42")], 0, edge=False)
        cv.poly([(cx - 9, cy + 8), (cx + 9, cy + 8), (cx + 8, cy + 11), (cx - 8, cy + 11)], BLACKP)
    cv.T = base_T


def rider_frame(pose, player, lean=0.0):
    cv = Canvas()
    cv.T = rot_about(GX, GY, lean)
    body_T = None
    if lean:
        # người nghiêng vào cua thêm (treo người) quanh yên
        body_T = rot_about(GX, GY, lean, rot_about(GX, 54, lean * 0.35))
    draw_bike_rear(cv)
    draw_rider_rear(cv, pose, player, body_T=body_T)
    return cv


def crash_bike_frame():
    cv = Canvas()
    cv.T = rot_about(GX, GY - 8, 78)
    draw_bike_rear(cv)
    cv.T = lambda p: p
    for k in range(7):
        cv.px((14 + k * 3, GY - (k % 2)), rgb("ffd060"))
    return cv


def crash_rider_frame(f, player):
    cv = Canvas()
    rot = rot_about(GX, 50, f * 90)
    draw_rider_rear(cv, "ride0", player, body_T=lambda p: rot((p[0], p[1] + 10)))
    return cv


POSES = [("ride0", "ride0", 0), ("ride1", "ride1", 0),
         ("lean_l1", "ride0", -8), ("lean_l2", "ride0", -16), ("lean_l3", "ride0", -25),
         ("lean_r1", "ride0", 8), ("lean_r2", "ride0", 16), ("lean_r3", "ride0", 25),
         ("punch_l", "punch_l", -4), ("punch_r", "punch_r", 4), ("kick_l", "kick_l", -5), ("kick_r", "kick_r", 5),
         ("hit", "hit", 6)]


def build_riders():
    frames = {}
    for player in (False, True):
        pre = "p_" if player else ""
        for name, pose, lean in POSES:
            frames[pre + name] = rider_frame(pose, player, lean).layers()
        frames[pre + "crash_bike"] = crash_bike_frame().layers()
        for f in range(4):
            frames[pre + "crash_rider%d" % f] = crash_rider_frame(f, player).layers()
    names = list(frames.keys())
    sheet = Image.new("RGBA", (RW * len(LAYERS), RH * len(names)), (0, 0, 0, 0))
    meta = {"frame": [RW, RH], "layers": LAYERS, "origin": [GX, GY], "poses": {}}
    for j, name in enumerate(names):
        for i, img in enumerate(frames[name]):
            sheet.alpha_composite(img, (i * RW, j * RH))
        meta["poses"][name] = j
    sheet.save(os.path.join(OUT, "riders.png"))
    return meta, sheet


# ================================================================== vật bên đường

def put(lay, m, ramp, **kw):
    stamp(lay, m, ramp, **kw)


LEAF = [rgb("8ad04a"), rgb("5aa83a"), rgb("3e8030"), rgb("2a5a26"), rgb("1c3e1e")]
TRUNK = [rgb("b08a5a"), rgb("8a6a44"), rgb("6a4e32"), rgb("4a3624")]
STRAW = [rgb("ffe08a"), rgb("f0c050"), rgb("c89430"), rgb("8a6220")]
THATCH = [rgb("e0c888"), rgb("c0a060"), rgb("9a7c44"), rgb("6a5430")]
WOOD = [rgb("d8a878"), rgb("b08050"), rgb("86603a"), rgb("5a4028")]
TILE = [rgb("f08a5a"), rgb("d0603a"), rgb("a0402a"), rgb("6a2a20")]
WALLY = [rgb("fff0b8"), rgb("f0d888"), rgb("d0b468"), rgb("a08848")]
STEEL = [rgb("c8ccd8"), rgb("9aa0b0"), rgb("6e7486"), rgb("4a5060")]
ROCK = [rgb("c8c0b0"), rgb("a29a8a"), rgb("7e7668"), rgb("5a544a")]


def text_on(lay, x, y, s, col, bold=True, shadow=None):
    from build_racetrack import text
    text(lay, x, y, s, col, bold, True, shadow)


def prop_palm():
    w, h = 110, 240
    lay = Layer(w, h)
    pts = [(55 + math.sin(k / 39 * 1.7) * 12 - 6, 60 + k / 39 * (h - 62)) for k in range(40)]
    put(lay, Mask(w, h).line(pts, 7).arr(), TRUNK, kx=0.7, ky=0.3)
    a = lay.arr()
    for k in range(4, 40, 2):
        x, y = pts[k]
        for dx in range(-3, 4):
            xi, yi = int(x + dx), int(y)
            if 0 <= xi < w and a[yi, xi, 3]:
                a[yi, xi] = TRUNK[3]
    lay.set_arr(a)
    top = pts[0]
    for k in range(10):
        ang = -math.pi / 2 + (k - 4.5) * 0.36
        mm = Mask(w, h)
        frond = [(top[0] + math.cos(ang) * 52 * t, top[1] + math.sin(ang) * 30 * t + 34 * t * t)
                 for t in np.linspace(0, 1, 18)]
        mm.line(frond, 4)
        for i, (x, y) in enumerate(frond[3:], 3):
            ln = 9 * (1 - i / 18)
            mm.line([(x, y), (x - math.sin(ang) * ln, y + math.cos(ang) * ln * 0.7 + 4)], 2)
            mm.line([(x, y), (x + math.sin(ang) * ln * 0.6, y + 5)], 2)
        put(lay, mm.arr(), LEAF, kx=0.4, ky=0.6)
    m3 = Mask(w, h)
    for dx, dy in ((-4, 4), (3, 6), (0, 9)):
        m3.disc(top[0] + dx, top[1] + dy, 3.6)
    put(lay, m3.arr(), [rgb("8ab84a"), rgb("5a8a2a"), rgb("3a5a1a")])
    return lay.img


def prop_banana():
    w, h = 90, 110
    lay = Layer(w, h)
    put(lay, Mask(w, h).line([(45, 108), (45, 50)], 7).arr(), [rgb("a8c868"), rgb("78a048"), rgb("587a34")])
    for k in range(7):
        ang = -math.pi / 2 + (k - 3) * 0.48
        mm = Mask(w, h)
        leaf = [(45 + math.cos(ang) * 44 * t, 54 + math.sin(ang) * 38 * t + 22 * t * t) for t in np.linspace(0, 1, 14)]
        for i in range(len(leaf) - 1):
            mm.line([leaf[i], leaf[i + 1]], int(8 * math.sin(math.pi * (i + 1) / len(leaf)) + 1))
        put(lay, mm.arr(), LEAF, kx=0.5, ky=0.5)
        a = lay.arr()
        for x, y in leaf[1:-1]:
            if 0 <= int(y) < h and 0 <= int(x) < w:
                a[int(y), int(x)] = LEAF[0]
        lay.set_arr(a)
    return lay.img


def prop_straw():
    w, h = 90, 76
    lay = Layer(w, h)
    put(lay, Mask(w, h).spline([(6, 74), (12, 44), (30, 18), (45, 12), (60, 18), (78, 44), (84, 74)]).arr(), STRAW,
        kx=0.4, ky=0.6)
    a = lay.arr()
    rng = np.random.default_rng(4)
    for _ in range(140):
        x, y = rng.integers(8, 82), rng.integers(16, 72)
        if a[y, x, 3]:
            a[y, x] = STRAW[rng.integers(0, 4)]
    lay.set_arr(a)
    put(lay, Mask(w, h).line([(45, 4), (45, 14)], 3).arr(), WOOD)
    return lay.img


def prop_pole():
    w, h = 64, 200
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(29, 8, 35, 199).arr(), [rgb("d8d8d0"), rgb("b0b0a8"), rgb("88887e"), rgb("626258")],
        kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(4, 16, 60, 20).arr(), STEEL)
    for x in (8, 32, 56):
        put(lay, Mask(w, h).rect(x - 2, 11, x + 2, 16).arr(), [rgb("f4f4f0"), rgb("c8c8c0"), rgb("98988e")])
    put(lay, Mask(w, h).rect(36, 40, 46, 60).arr(), [rgb("6a7080"), rgb("4a5060"), rgb("343844")])
    return lay.img


def prop_sign(label, sub=None, bg=rgb("d8342c")):
    w, h = 120, 92
    lay = Layer(w, h)
    for x in (22, 98):
        put(lay, Mask(w, h).rect(x - 2, 40, x + 2, 91).arr(), WOOD, kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(2, 4, 117, 46).arr(), [rgb("fafaf4"), rgb("e4e2d8"), rgb("c4c2b8")])
    put(lay, Mask(w, h).rect(6, 8, 113, 42).arr(), [shade(bg, 1.25), bg, shade(bg, 0.8), shade(bg, 0.6)], edge=False)
    text_on(lay, 60, 11 if sub else 18, label, rgb("ffffff"), True, shadow=rgb("2a0a0a"))
    if sub:
        text_on(lay, 60, 26, sub, rgb("ffe080"), False)
    return lay.img


def prop_arrow(direction):
    w, h = 80, 86
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(37, 38, 42, 85).arr(), STEEL, kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(2, 2, 77, 42).arr(), [rgb("ffe070"), rgb("f4c430"), rgb("c89a20"), rgb("8a6a14")])
    for k in range(3):
        x = 14 + k * 20
        pts = [(x, 10), (x + 14, 22), (x, 34), (x + 5, 34), (x + 19, 22), (x + 5, 10)] if direction > 0 else \
            [(x + 19, 10), (x + 5, 22), (x + 19, 34), (x + 14, 34), (x, 22), (x + 14, 10)]
        put(lay, Mask(w, h).poly(pts).arr(), [rgb("3a3a42"), rgb("222228")], edge=False)
    return lay.img


def prop_hut():
    w, h = 170, 120
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(16, 56, 154, 118).arr(), WOOD, kx=0.2, ky=0.8)
    a = lay.arr()
    for x in range(18, 154, 6):
        a[57:118, x] = WOOD[3]
    lay.set_arr(a)
    put(lay, Mask(w, h).poly([(0, 64), (85, 6), (170, 64), (160, 70), (10, 70)]).arr(), THATCH, kx=0.3, ky=0.7)
    a = lay.arr()
    rng = np.random.default_rng(7)
    for _ in range(260):
        x, y = rng.integers(4, 166), rng.integers(10, 68)
        if a[y, x, 3] and rng.random() < 0.6:
            a[y, x] = THATCH[rng.integers(1, 4)]
    lay.set_arr(a)
    put(lay, Mask(w, h).rect(70, 78, 98, 118).arr(), [rgb("4a3020"), rgb("2e1e14")])
    for x0 in (28, 116):
        put(lay, Mask(w, h).rect(x0, 78, x0 + 26, 96).arr(), [rgb("3a2818"), rgb("22180e")])
        a = lay.arr()
        a[79:96, x0 + 13] = WOOD[1]
        lay.set_arr(a)
    return lay.img


def prop_house():
    """Nhà ngói tường vàng miền Tây, hiên có cột."""
    w, h = 180, 130
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(14, 60, 166, 128).arr(), WALLY, kx=0.2, ky=0.8)
    put(lay, Mask(w, h).poly([(2, 64), (40, 20), (140, 20), (178, 64)]).arr(), TILE, kx=0.3, ky=0.7)
    a = lay.arr()
    for y in range(24, 64, 4):
        for x in range(w):
            if a[y, x, 3] and a[y, x, 0] > 60:
                a[y, x] = TILE[3]
    lay.set_arr(a)
    for x0 in (26, 124):
        put(lay, Mask(w, h).rect(x0, 80, x0 + 30, 104).arr(), [rgb("6aa8d0"), rgb("3a78a8"), rgb("24507a")])
        a = lay.arr()
        a[81:104, x0 + 15] = WALLY[3]
        a[92, x0 + 1:x0 + 30] = WALLY[3]
        lay.set_arr(a)
    put(lay, Mask(w, h).rect(76, 76, 104, 128).arr(), [rgb("8a5a3a"), rgb("6a4028"), rgb("4a2c1c")])
    for x in (18, 70, 110, 160):
        put(lay, Mask(w, h).rect(x, 64, x + 4, 128).arr(), [rgb("fafaf4"), rgb("dcdad0"), rgb("b4b2a8")], kx=0.8, ky=0.2)
    return lay.img


def prop_tires():
    w, h = 72, 66
    lay = Layer(w, h)
    for k in range(3):
        for j in range(2):
            cx, cy = 18 + j * 36, 56 - k * 18
            put(lay, Mask(w, h).ellipse(cx, cy, 17, 9).arr(), TIRE)
            put(lay, Mask(w, h).ellipse(cx, cy - 2, 9, 4).arr(), [rgb("16151a")], edge=False)
            stripe = Mask(w, h).ring(cx, cy, 15, 17, 10, 170).arr()
            a = lay.arr()
            a[stripe & (a[..., 3] > 0)] = rgb("e04040") if (j + k) % 2 else rgb("f4f2ec")
            lay.set_arr(a)
    return lay.img


def prop_crowd(seed):
    rng = np.random.default_rng(seed)
    w, h = 140, 70
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(0, 40, 139, 69).arr(), [rgb("c8c4bc"), rgb("a8a49c"), rgb("88847c")], kx=0.1, ky=0.9)
    put(lay, Mask(w, h).rect(0, 52, 139, 54).arr(), [rgb("e04040"), rgb("a02a2a")], edge=False)
    cols = [rgb("e04848"), rgb("3a78d8"), rgb("f4c430"), rgb("f4f2ec"), rgb("40a860"), rgb("e86ab0"), rgb("f08a30")]
    for row in range(2):
        for k in range(12):
            x = 6 + k * 11 + rng.integers(-2, 3) + row * 5
            y = 10 + row * 14 + rng.integers(0, 3)
            c = cols[rng.integers(0, len(cols))]
            put(lay, Mask(w, h).rect(x, y + 8, x + 7, y + 22).arr(), [shade(c, 1.2), c, shade(c, 0.75)])
            put(lay, Mask(w, h).ellipse(x + 3.5, y + 4, 3.5, 4).arr(), P_SKIN)
            put(lay, Mask(w, h).rect(x, y - 1, x + 7, y + 2).arr(), P_HAIR, edge=False)
            if rng.random() < 0.35:
                put(lay, Mask(w, h).line([(x + 7, y + 10), (x + 11, y - 4)], 2).arr(), P_SKIN, edge=False)
                put(lay, Mask(w, h).rect(x + 9, y - 10, x + 15, y - 5).arr(), [c, shade(c, 0.7)])
    return lay.img


def prop_gate(label, color):
    w, h = 340, 150
    lay = Layer(w, h)
    for x in (10, 318):
        put(lay, Mask(w, h).rect(x, 20, x + 12, 149).arr(), STEEL, kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(6, 8, 333, 46).arr(), [rgb("ffffff"), rgb("e8e8e8")])
    a = lay.arr()
    for y in range(9, 46):
        for x in range(7, 333):
            if color is None:
                a[y, x] = rgb("1e1e24") if ((x // 6) + (y // 6)) % 2 == 0 else rgb("f4f4f0")
            else:
                a[y, x] = shade(color, 1.15 if y < 14 else (1.0 if y < 38 else 0.75))
    lay.set_arr(a)
    if color is None:
        put(lay, Mask(w, h).rect(w // 2 - 40, 12, w // 2 + 40, 42).arr(), [rgb("ff5a48"), rgb("d8342c"), rgb("a02420")])
    text_on(lay, w // 2, 20, label, rgb("ffffff"), True, shadow=rgb("1a0a0a"))
    return lay.img


def prop_rock():
    w, h = 96, 78
    lay = Layer(w, h)
    put(lay, Mask(w, h).spline([(4, 76), (10, 40), (30, 10), (52, 4), (74, 18), (90, 48), (92, 76)]).arr(), ROCK,
        kx=0.4, ky=0.6)
    put(lay, Mask(w, h).spline([(30, 16), (52, 8), (60, 24), (38, 34)]).arr(), [rgb("dcd4c4"), rgb("bcb4a4")], edge=False)
    a = lay.arr()
    a[Mask(w, h).line([(52, 10), (66, 60), (60, 74)], 1).arr() & (a[..., 3] > 0)] = ROCK[3]
    lay.set_arr(a)
    return lay.img


def prop_lamp():
    w, h = 60, 170
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(28, 14, 32, 169).arr(), [rgb("6a7080"), rgb("4a5060"), rgb("343844")], kx=0.8, ky=0.2)
    put(lay, Mask(w, h).line([(30, 16), (46, 8)], 3).arr(), [rgb("6a7080"), rgb("4a5060")])
    put(lay, Mask(w, h).ellipse(48, 10, 9, 4).arr(), [rgb("5a6070"), rgb("3a4050")])
    put(lay, Mask(w, h).ellipse(48, 13, 6, 2).arr(), LAMP, edge=False)
    return lay.img


def prop_bagac():
    w, h = 110, 96
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(8, 26, 101, 70).arr(), WOOD, kx=0.2, ky=0.8)
    a = lay.arr()
    for y in range(30, 70, 8):
        a[y, 9:101] = WOOD[3]
    lay.set_arr(a)
    rng = np.random.default_rng(3)
    for k in range(22):
        cx, cy = 14 + (k % 11) * 8 + rng.integers(-1, 2), 22 - (k // 11) * 7 + rng.integers(-1, 2)
        put(lay, Mask(w, h).disc(cx, cy, 6).arr(), [rgb("9ad050"), rgb("6aa838"), rgb("4a7a2a"), rgb("2e5220")])
    for cx in (18, 92):
        put(lay, Mask(w, h).ellipse(cx, 80, 8, 14).arr(), TIRE)
    put(lay, Mask(w, h).rect(36, 70, 74, 80).arr(), BLACKP)
    put(lay, Mask(w, h).rect(46, 58, 64, 66).arr(), [rgb("f4f2ea"), rgb("dedad0")])
    for x in (12, 92):
        put(lay, Mask(w, h).rect(x, 48, x + 6, 54).arr(), TAIL)
    return lay.img


def prop_billboard():
    w, h = 170, 130
    lay = Layer(w, h)
    for x in (40, 128):
        put(lay, Mask(w, h).rect(x - 3, 60, x + 3, 129).arr(), STEEL, kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(2, 2, 167, 70).arr(), [rgb("fafaf4"), rgb("e0ded4")])
    put(lay, Mask(w, h).rect(6, 6, 163, 66).arr(), [rgb("2a6ad0"), rgb("1e50a8"), rgb("163a7a")], edge=False)
    put(lay, Mask(w, h).disc(30, 36, 20).arr(), [rgb("ffe070"), rgb("f4c430"), rgb("c89a20")])
    text_on(lay, 30, 30, "NHỚT", rgb("1e3a7a"), True)
    text_on(lay, 104, 18, "NHỚT ÔNG BẢY", rgb("ffffff"), True, shadow=rgb("0a1a3a"))
    text_on(lay, 104, 36, "chạy êm – máy bền", rgb("ffe080"), False)
    return lay.img


# ------------------------------------------------------------------ nhà + vật miền Tây (vòng 2: "2 bên có nhà")

TOLE_B = [rgb("8ad0d8"), rgb("5aa8b8"), rgb("3a7e94"), rgb("265a70")]       # tôn xanh ngọc
TOLE_R = [rgb("e8846a"), rgb("c85a48"), rgb("9a3e34"), rgb("6a2a26")]       # tôn đỏ sậm
WALL_G = [rgb("c8ecd0"), rgb("9cd4ac"), rgb("74b48a"), rgb("4e8a66")]       # vôi xanh lá mạ
WALL_P = [rgb("ffd8e0"), rgb("f0b0c0"), rgb("c88898"), rgb("9a6070")]       # vôi hồng
WALL_W = [rgb("fffaf0"), rgb("ece4d4"), rgb("cfc4b0"), rgb("a89c88")]
GLASS = [rgb("a8d8f0"), rgb("6aa8d0"), rgb("3a78a8"), rgb("24507a")]
NIPA = [rgb("a8d860"), rgb("78b440"), rgb("528a30"), rgb("366226"), rgb("22421c")]
BRICK = [rgb("e89a6a"), rgb("c87048"), rgb("9a4e34"), rgb("6a3424")]
HIBIS = [rgb("ff7a8a"), rgb("e83a50"), rgb("a8203a")]
BOUG = [rgb("ff9ad8"), rgb("e858b0"), rgb("a83080")]


def roof_lines(lay, x0, x1, y0, y1, col, step=4, vertical=True):
    a = lay.arr()
    for x in range(x0, x1, step) if vertical else []:
        for y in range(y0, y1):
            if a[y, x, 3] and tuple(a[y, x, :3]) != OL[:3]:
                a[y, x] = col
    lay.set_arr(a)


def shutters(lay, x0, y0, x1, y1, ramp, step=3):
    put(lay, Mask(lay.w, lay.h).rect(x0, y0, x1, y1).arr(), ramp, kx=0.1, ky=0.9)
    a = lay.arr()
    for y in range(y0 + 2, y1, step):
        a[y, x0 + 1:x1] = ramp[-1]
    lay.set_arr(a)


def window(lay, x0, y0, w, h, frame=WOOD, bars=True):
    put(lay, Mask(lay.w, lay.h).rect(x0, y0, x0 + w, y0 + h).arr(), frame)
    put(lay, Mask(lay.w, lay.h).rect(x0 + 2, y0 + 2, x0 + w - 2, y0 + h - 2).arr(), [rgb("3a3040"), rgb("22202c")], edge=False)
    a = lay.arr()
    if bars:
        for x in range(x0 + 4, x0 + w - 2, 3):
            a[y0 + 2:y0 + h - 1, x] = rgb("8a8a96")
    a[y0 + 2, x0 + 2:x0 + w - 1] = rgb("4a4458")
    lay.set_arr(a)


def plant_pot(lay, x, y, leaf=LEAF, flower=None, r=6):
    put(lay, Mask(lay.w, lay.h).poly([(x - 4, y - 7), (x + 4, y - 7), (x + 3, y), (x - 3, y)]).arr(), BRICK)
    put(lay, Mask(lay.w, lay.h).ellipse(x, y - 7 - r * 0.7, r, r * 0.8).arr(), leaf, kx=0.4, ky=0.6)
    if flower:
        a = lay.arr()
        rng = np.random.default_rng(x * 7 + y)
        for _ in range(5):
            fx, fy = x + rng.integers(-r + 2, r - 1), int(y - 7 - r * 0.7 + rng.integers(-r // 2, r // 2 + 1))
            a[fy, fx] = flower[0]
            a[fy + 1, fx] = flower[1]
        lay.set_arr(a)


def prop_tube_house(wall=WALL_G, roof=TOLE_B, sign="TẠP HÓA", sign_bg=rgb("2a6ad0")):
    """Nhà ống 2 tầng mặt tiền: tầng trệt bán tạp hoá (cửa sắt kéo + kệ hàng), ban công kiểng, mái tôn."""
    w, h = 150, 200
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(8, 40, 142, 198).arr(), wall, kx=0.2, ky=0.8)
    # mái tôn dốc + diềm
    put(lay, Mask(w, h).poly([(2, 44), (22, 12), (128, 12), (148, 44)]).arr(), roof, kx=0.3, ky=0.7)
    roof_lines(lay, 6, 146, 14, 44, roof[-1], 5)
    put(lay, Mask(w, h).rect(2, 42, 148, 47).arr(), [rgb("f4f2ec"), rgb("d8d4c8")])
    # tầng 2: cửa sổ + ban công
    window(lay, 22, 58, 30, 34)
    window(lay, 98, 58, 30, 34)
    put(lay, Mask(w, h).rect(58, 56, 92, 104).arr(), [rgb("b07850"), rgb("8a5a3a"), rgb("6a4028")])
    put(lay, Mask(w, h).rect(10, 104, 140, 108).arr(), [rgb("f4f2ec"), rgb("cfcabc")])
    a = lay.arr()
    for x in range(14, 138, 5):
        a[96:104, x:x + 2] = rgb("e8e4da")
    a[95, 12:139] = rgb("e8e4da")
    lay.set_arr(a)
    for x in (24, 46, 104, 126):
        plant_pot(lay, x, 96, flower=BOUG if x < 60 else HIBIS)
    # bảng hiệu
    put(lay, Mask(w, h).rect(14, 112, 136, 130).arr(), [shade(sign_bg, 1.2), sign_bg, shade(sign_bg, 0.75)])
    text_on(lay, 75, 114, sign, rgb("ffffff"), True, shadow=rgb("0a1a3a"))
    # tầng trệt: cửa kéo mở, kệ hàng
    put(lay, Mask(w, h).rect(16, 134, 134, 198).arr(), [rgb("4a3a34"), rgb("362a26"), rgb("261c1a")], kx=0.1, ky=0.9)
    rng = np.random.default_rng(len(sign))
    goods = [rgb("e84a4a"), rgb("f4c430"), rgb("3a9ad8"), rgb("f4f2ec"), rgb("40a860"), rgb("f08a30")]
    a = lay.arr()
    for row, y in enumerate((142, 156, 170)):
        a[y + 10, 20:131] = rgb("8a6a4a")
        x = 22
        while x < 128:
            bw = int(rng.integers(3, 7))
            bh = int(rng.integers(5, 10))
            c = goods[int(rng.integers(0, len(goods)))]
            a[y + 10 - bh:y + 10, x:x + bw] = c
            a[y + 10 - bh, x:x + bw] = shade(c, 1.25)
            x += bw + 1
    lay.set_arr(a)
    for x0 in (16, 128):
        shutters(lay, x0, 134, x0 + 6, 198, STEEL, 2)
    # thùng nước ngọt + ghế nhựa đỏ trước cửa
    put(lay, Mask(w, h).rect(24, 182, 44, 198).arr(), [rgb("ff5a48"), rgb("d8342c"), rgb("a02420")])
    put(lay, Mask(w, h).rect(104, 186, 116, 198).arr(), [rgb("3a9ad8"), rgb("2a6aa8")])
    return lay.img


def prop_cafe():
    """Quán cà phê võng: mái lá/tôn, cột gỗ, võng xanh đỏ, bảng CÀ PHÊ VÕNG."""
    w, h = 190, 120
    lay = Layer(w, h)
    for x in (10, 70, 120, 178):
        put(lay, Mask(w, h).rect(x, 30, x + 4, 119).arr(), WOOD, kx=0.8, ky=0.2)
    put(lay, Mask(w, h).poly([(0, 34), (16, 8), (174, 8), (190, 34), (186, 38), (4, 38)]).arr(), THATCH, kx=0.3, ky=0.7)
    a = lay.arr()
    rng = np.random.default_rng(9)
    for _ in range(300):
        x, y = rng.integers(2, 188), rng.integers(10, 37)
        if a[y, x, 3] and tuple(a[y, x, :3]) != OL[:3] and rng.random() < 0.6:
            a[y, x] = THATCH[rng.integers(1, 4)]
    lay.set_arr(a)
    put(lay, Mask(w, h).rect(56, 40, 134, 56).arr(), [rgb("ffe070"), rgb("f4c430"), rgb("c89a20")])
    text_on(lay, 95, 42, "CÀ PHÊ VÕNG", rgb("6a1a10"), True)
    # võng: dây + lưới chùng
    for (x0, x1, c) in ((14, 70, rgb("e04848")), (74, 120, rgb("3a9ad8")), (124, 178, rgb("40a860"))):
        pts = [(x0, 62)] + [(x0 + (x1 - x0) * t, 62 + 26 * math.sin(math.pi * t)) for t in np.linspace(0.1, 0.9, 9)] + [(x1, 62)]
        put(lay, Mask(w, h).line(pts, 5).arr(), [shade(c, 1.3), c, shade(c, 0.7)], kx=0.5, ky=0.5)
    # bàn ghế nhựa thấp
    for x in (40, 96, 150):
        put(lay, Mask(w, h).rect(x - 8, 100, x + 8, 104).arr(), [rgb("f4f2ec"), rgb("d0ccc0")])
        put(lay, Mask(w, h).rect(x - 2, 104, x + 2, 119).arr(), [rgb("d0ccc0"), rgb("a8a498")], edge=False)
        put(lay, Mask(w, h).rect(x + 12, 108, x + 20, 119).arr(), [rgb("ff5a48"), rgb("d8342c")])
        put(lay, Mask(w, h).rect(x - 3, 95, x + 1, 100).arr(), [rgb("6a3a20"), rgb("4a2814")])
    return lay.img


def prop_stilt():
    """Nhà sàn ven kênh: cột tràm, sàn ván, vách lá, mái lá, xuồng buộc dưới chân."""
    w, h = 170, 150
    lay = Layer(w, h)
    for x in range(14, 160, 22):
        put(lay, Mask(w, h).rect(x, 86, x + 4, 149).arr(), [rgb("c8b090"), rgb("a08868"), rgb("7a6448")], kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(6, 82, 164, 90).arr(), WOOD, kx=0.2, ky=0.8)
    put(lay, Mask(w, h).rect(20, 40, 150, 84).arr(), [rgb("c8a868"), rgb("a88848"), rgb("886a34"), rgb("5e4824")], kx=0.2, ky=0.8)
    a = lay.arr()
    for x in range(22, 150, 4):
        a[41:84, x] = rgb("886a34")
    lay.set_arr(a)
    put(lay, Mask(w, h).poly([(0, 46), (40, 4), (130, 4), (170, 46), (164, 50), (6, 50)]).arr(), THATCH, kx=0.3, ky=0.7)
    window(lay, 34, 56, 24, 18, WOOD, bars=False)
    put(lay, Mask(w, h).rect(74, 52, 98, 84).arr(), [rgb("4a3020"), rgb("2e1e14")])
    window(lay, 112, 56, 24, 18, WOOD, bars=False)
    # phơi đồ trên dây
    a = lay.arr()
    a[94, 10:160] = rgb("5a4a3a")
    lay.set_arr(a)
    for x, c in ((20, rgb("e04848")), (40, rgb("f4f2ec")), (62, rgb("3a9ad8")), (120, rgb("f4c430"))):
        put(lay, Mask(w, h).rect(x, 95, x + 10, 108).arr(), [shade(c, 1.2), c, shade(c, 0.75)])
    # xuồng ba lá
    put(lay, Mask(w, h).poly([(30, 136), (140, 136), (128, 146), (42, 146)]).arr(), WOOD, kx=0.3, ky=0.7)
    return lay.img


def prop_nipa():
    """Bụi dừa nước ven kênh."""
    w, h = 130, 90
    lay = Layer(w, h)
    for k in range(11):
        ang = -math.pi / 2 + (k - 5) * 0.26
        base = (30 + k * 7, 88)
        ln = 70 + (5 - abs(k - 5)) * 4
        pts = [(base[0] + math.cos(ang) * ln * t + 8 * t * t * (k - 5) / 5, base[1] + math.sin(ang) * ln * t + 30 * t * t)
               for t in np.linspace(0, 1, 14)]
        mm = Mask(w, h)
        mm.line(pts, 3)
        for i, (x, y) in enumerate(pts[2:], 2):
            l2 = 7 * (1 - i / 14) + 2
            mm.line([(x, y), (x - l2, y + l2 * 0.8)], 1)
            mm.line([(x, y), (x + l2, y + l2 * 0.8)], 1)
        put(lay, mm.arr(), NIPA, kx=0.4, ky=0.6)
    return lay.img


def prop_thotnot():
    """Thốt nốt (Thất Sơn): thân thẳng cao, tán tròn lá quạt."""
    w, h = 100, 250
    lay = Layer(w, h)
    put(lay, Mask(w, h).line([(50, 248), (50, 50)], 7).arr(), [rgb("8a7a6a"), rgb("6a5a4a"), rgb("4a3e34")], kx=0.7, ky=0.3)
    a = lay.arr()
    for y in range(60, 248, 6):
        a[y, 47:54] = rgb("4a3e34")
    lay.set_arr(a)
    for k in range(16):
        ang = k / 16 * 2 * math.pi
        cx, cy = 50 + math.cos(ang) * 30, 40 + math.sin(ang) * 20
        mm = Mask(w, h)
        mm.line([(50, 44), (cx, cy)], 2)
        fan = [(cx + math.cos(ang + d) * 12, cy + math.sin(ang + d) * 9) for d in np.linspace(-0.9, 0.9, 6)]
        mm.poly([(cx, cy)] + fan)
        put(lay, mm.arr(), LEAF, kx=0.4, ky=0.6)
    put(lay, Mask(w, h).disc(50, 46, 6).arr(), [rgb("5a4a3a"), rgb("3a2e24")])
    return lay.img


def prop_jars():
    """Lu nước + hàng rào bông bụp trước nhà."""
    w, h = 150, 70
    lay = Layer(w, h)
    hed = Mask(w, h)
    for x in range(4, 150, 9):
        hed.ellipse(x, 34 + (x % 3), 9, 12)
    hed.rect(0, 34, 149, 54)
    put(lay, hed.arr(), LEAF, kx=0.3, ky=0.7)
    a = lay.arr()
    rng = np.random.default_rng(5)
    for _ in range(26):
        x, y = rng.integers(3, 146), rng.integers(26, 50)
        if a[y, x, 3]:
            a[y, x] = HIBIS[0]
            a[y, x + 1] = HIBIS[1]
            a[y + 1, x] = HIBIS[2]
    lay.set_arr(a)
    for x in (22, 52, 118):
        put(lay, Mask(w, h).ellipse(x, 56, 12, 13).arr(), [rgb("b87048"), rgb("9a5634"), rgb("7a4026"), rgb("56301e")],
            spec=(0.22, rgb("e8a070")))
        put(lay, Mask(w, h).ellipse(x, 44, 9, 2.5).arr(), [rgb("6a4026"), rgb("4a2c1c")])
    return lay.img


def prop_gate_ap():
    """Cổng ấp văn hoá bắc ngang đường."""
    w, h = 340, 160
    lay = Layer(w, h)
    for x in (8, 316):
        put(lay, Mask(w, h).rect(x, 30, x + 16, 159).arr(), [rgb("fff4d0"), rgb("f0d898"), rgb("c8ac68"), rgb("9a8048")],
            kx=0.8, ky=0.2)
        put(lay, Mask(w, h).rect(x - 3, 26, x + 19, 32).arr(), TILE)
    put(lay, Mask(w, h).poly([(0, 26), (30, 4), (310, 4), (340, 26)]).arr(), TILE, kx=0.3, ky=0.7)
    put(lay, Mask(w, h).rect(30, 28, 310, 56).arr(), [rgb("ff5a48"), rgb("d8342c"), rgb("a02420")])
    text_on(lay, 170, 30, "ẤP BÌNH KÊ", rgb("ffe070"), True, shadow=rgb("4a0a0a"))
    text_on(lay, 170, 42, "ấp văn hoá – chạy chậm nghen bà con", rgb("ffffff"), False)
    return lay.img


def prop_altar():
    """Bàn thờ thiên trước sân (trụ + mái nhỏ, nhang khói)."""
    w, h = 40, 80
    lay = Layer(w, h)
    put(lay, Mask(w, h).rect(17, 34, 23, 79).arr(), [rgb("f4f2ec"), rgb("d8d4c8"), rgb("aca898")], kx=0.8, ky=0.2)
    put(lay, Mask(w, h).rect(8, 22, 32, 36).arr(), [rgb("ff5a48"), rgb("d8342c"), rgb("a02420")])
    put(lay, Mask(w, h).poly([(4, 24), (12, 12), (28, 12), (36, 24)]).arr(), TILE)
    put(lay, Mask(w, h).rect(16, 28, 24, 34).arr(), [rgb("ffe070"), rgb("c89a20")])
    return lay.img


PROPS = {
    "palm": prop_palm, "banana": prop_banana, "straw": prop_straw, "pole": prop_pole,
    "sign": lambda: prop_sign("BÌNH KÊ", "trường đua"), "arrow_l": lambda: prop_arrow(-1), "arrow_r": lambda: prop_arrow(1),
    "hut": prop_hut, "house": prop_house, "tires": prop_tires, "crowd0": lambda: prop_crowd(1), "crowd1": lambda: prop_crowd(2),
    "finish": lambda: prop_gate("ĐÍCH", None), "start": lambda: prop_gate("XUẤT PHÁT", rgb("1e8a44")),
    "rock": prop_rock, "lamp": prop_lamp, "bagac": prop_bagac, "billboard": prop_billboard,
    "tube_g": lambda: prop_tube_house(WALL_G, TOLE_B, "TẠP HÓA CÔ BA", rgb("2a6ad0")),
    "tube_p": lambda: prop_tube_house(WALL_P, TOLE_R, "SỬA XE HONHA", rgb("1e8a44")),
    "tube_w": lambda: prop_tube_house(WALL_W, TOLE_B, "HỦ TIẾU MÌ", rgb("d8342c")),
    "cafe": prop_cafe, "stilt": prop_stilt, "nipa": prop_nipa, "thotnot": prop_thotnot, "jars": prop_jars,
    "gate_ap": prop_gate_ap, "altar": prop_altar,
}


def build_props():
    imgs = {k: fn() for k, fn in PROPS.items()}
    x, y, row_h, width = 0, 0, 0, 1024
    meta, placed = {}, []
    for k, img in imgs.items():
        w, h = img.size
        if x + w > width:
            x, y, row_h = 0, y + row_h + 1, 0
        placed.append((img, (x, y)))
        meta[k] = [x, y, w, h]
        x += w + 1
        row_h = max(row_h, h)
    sheet = Image.new("RGBA", (width, y + row_h + 1), (0, 0, 0, 0))
    for img, pos in placed:
        sheet.alpha_composite(img, pos)
    sheet.save(os.path.join(OUT, "props.png"))
    return meta, sheet


# ================================================================== nền xa

def sky(kind):
    """Bầu trời (lặp ngang) – chỉ trời + mây + mặt trời/trăng; cảnh xa/gần ở far_/mid_ (parallax riêng)."""
    W, H = 576, 176
    if kind == "night":
        top, bot = np.array([10, 12, 34]), np.array([70, 48, 104])
    elif kind == "river":
        top, bot = np.array([72, 120, 200]), np.array([255, 196, 132])
    else:
        top, bot = np.array([64, 136, 226]), np.array([206, 232, 252])
    t = (np.arange(H)[:, None] / H) * np.ones((1, W))
    steps = 12
    q = np.floor(t * steps) / steps
    frac = t * steps - np.floor(t * steps)
    bayer = np.tile(np.array([[0, 2], [3, 1]]) / 4.0, (H // 2, W // 2))
    qq = q + (frac > bayer + 0.25) / steps
    a = np.zeros((H, W, 4), np.uint8)
    a[..., :3] = (top + (bot - top) * qq[..., None]).astype(np.uint8)
    a[..., 3] = 255
    lay = Layer(W, H)
    lay.set_arr(a)
    rng = np.random.default_rng({"day": 1, "river": 2, "night": 3}[kind])
    if kind == "night":
        a = lay.arr()
        for _ in range(220):
            x, y = rng.integers(0, W), rng.integers(0, 130)
            a[y, x] = rgb("ffffff") if rng.random() < 0.4 else rgb("a8b0ff")
            if rng.random() < 0.08 and 0 < x < W - 1 and 0 < y < H - 1:
                a[y - 1, x] = a[y + 1, x] = a[y, x - 1] = a[y, x + 1] = rgb("6a70b0")
        lay.set_arr(a)
        put(lay, Mask(W, H).disc(450, 40, 15).arr(), [rgb("fffbe0"), rgb("f0e6b8"), rgb("c8bc90")], edge=False)
        put(lay, Mask(W, H).disc(457, 35, 13).arr(), [rgb("161838")], edge=False)
    else:
        if kind == "river":
            put(lay, Mask(W, H).disc(150, 132, 26).arr(), [rgb("fff8e0"), rgb("ffe8b0"), rgb("ffd090")], edge=False)
        for _ in range(9):
            cx, cy = rng.integers(0, W), rng.integers(12, 96)
            cm = Mask(W, H)
            n = int(rng.integers(4, 7))
            for k in range(n):
                cm.ellipse(cx + k * 12 - n * 6, cy + (k % 2) * 3, 15 - abs(k - n / 2) * 2, 8 - abs(k - n / 2))
            cm.rect(cx - n * 6, cy + 2, cx + n * 6 - 4, cy + 7)
            cl = [rgb("ffffff"), rgb("f4f6fa"), rgb("dce2ee"), rgb("bcc6da")] if kind == "day" else \
                [rgb("fff4e8"), rgb("ffe0c8"), rgb("f0b8a0"), rgb("c88a80")]
            put(lay, cm.arr(), cl, edge=False, kx=0.2, ky=0.8)
    lay.img.save(os.path.join(OUT, "sky_%s.png" % kind))


def _palm_sil(m, x, base, hgt, lean, frond=16):
    top = (x + lean, base - hgt)
    m.line([(x, base), (x + lean * 0.6, base - hgt * 0.6), top], 2)
    for j in range(8):
        ang = -math.pi / 2 + (j - 3.5) * 0.42
        pts = [(top[0] + math.cos(ang) * frond * t, top[1] + math.sin(ang) * frond * 0.55 * t + frond * 0.6 * t * t)
               for t in np.linspace(0, 1, 6)]
        m.line(pts, 2)


def far(kind):
    """Cảnh xa (lặp ngang, nền trong suốt, đáy = chân trời): rặng cây/núi mờ sương."""
    W, H = 576, 96
    lay = Layer(W, H)
    rng = np.random.default_rng({"day": 11, "river": 12, "night": 13}[kind])
    if kind == "night":
        # Thất Sơn: núi Cấm + các đỉnh nhỏ, đèn chùa trên núi
        m = Mask(W, H)
        for cx, hh, wd in ((80, 70, 170), (250, 88, 220), (420, 60, 160), (540, 76, 150), (-36, 76, 150), (612, 76, 150)):
            m.poly([(cx - wd, H), (cx - wd * 0.3, H - hh * 0.8), (cx, H - hh), (cx + wd * 0.35, H - hh * 0.75),
                    (cx + wd, H)])
        put(lay, m.arr(), [rgb("3e3868"), rgb("302c58"), rgb("26224a"), rgb("1e1a3e")], edge=False, kx=0.6, ky=0.4)
        a = lay.arr()
        for _ in range(26):
            x, y = int(rng.integers(0, W)), int(rng.integers(H - 40, H - 2))
            if a[y, x, 3]:
                a[y, x] = rgb("ffd070")
        a[H - 88, 250] = rgb("ffe8a0")
        lay.set_arr(a)
    else:
        haze = [rgb("a8c8c0"), rgb("94b8b0"), rgb("84a8a0")] if kind == "day" else [rgb("d8b8a8"), rgb("c4a498"), rgb("b09088")]
        m = Mask(W, H)
        for x in range(0, W, 2):
            hh = 16 + int(5 * math.sin(x * 0.05) + 3 * math.sin(x * 0.17))
            m.rect(x, H - hh, x + 1, H)
        for k in range(22):
            x = int(rng.integers(0, W))
            _palm_sil(m, x, H - 12, int(rng.integers(26, 40)), int(rng.integers(-4, 5)), 12)
        put(lay, m.arr(), haze, edge=False, kx=0.1, ky=0.9)
        # mái chùa Khmer xa xa (ngày) / chòi + cột điện (sông)
        if kind == "day":
            pm = Mask(W, H)
            pm.poly([(300, H - 14), (308, H - 30), (316, H - 30), (324, H - 14)])
            pm.poly([(306, H - 30), (312, H - 52), (318, H - 30)])
            pm.line([(312, H - 52), (312, H - 62)], 1)
            put(lay, pm.arr(), [rgb("d8a060"), rgb("b88040"), rgb("8a6030")], edge=False)
    lay.img.save(os.path.join(OUT, "far_%s.png" % kind))


def mid(kind):
    """Cảnh gần chân trời (lặp ngang): hàng dừa, nhà mái tôn, ruộng / sông."""
    W, H = 576, 110
    lay = Layer(W, H)
    rng = np.random.default_rng({"day": 21, "river": 22, "night": 23}[kind])
    if kind == "night":
        tm = Mask(W, H)
        for k in range(12):
            x = 20 + k * 48 + int(rng.integers(-10, 10))
            hh = int(rng.integers(50, 86))
            tm.line([(x, H), (x, H - hh)], 2)
            for j in range(12):
                ang = j / 12 * 2 * math.pi
                tm.line([(x, H - hh), (x + math.cos(ang) * 11, H - hh + math.sin(ang) * 7)], 2)
        tm.rect(0, H - 8, W - 1, H)
        put(lay, tm.arr(), [rgb("1a2030"), rgb("141a28"), rgb("10141e")], edge=False)
        lay.img.save(os.path.join(OUT, "mid_%s.png" % kind))
        return
    green = [rgb("5aa040"), rgb("4a8a36"), rgb("3a722e"), rgb("2c5a26")] if kind == "day" else \
        [rgb("6a9a4a"), rgb("58843e"), rgb("486e34"), rgb("36562a")]
    # dải cây bụi chân trời
    bm = Mask(W, H)
    for x in range(0, W, 3):
        hh = 10 + int(4 * math.sin(x * 0.11) + 2 * math.sin(x * 0.37))
        bm.ellipse(x, H - hh + 4, 5, 7)
    bm.rect(0, H - 6, W - 1, H)
    put(lay, bm.arr(), green, edge=False, kx=0.1, ky=0.9)
    # nhà mái tôn / mái ngói nhỏ thấp thoáng
    for k in range(6):
        x = 30 + k * 96 + int(rng.integers(-16, 16))
        wd, hh = int(rng.integers(22, 34)), int(rng.integers(12, 18))
        roof = [TOLE_B, TOLE_R, TILE, THATCH][int(rng.integers(0, 4))]
        wall = [WALL_W, WALLY, WALL_G, WOOD][int(rng.integers(0, 4))]
        put(lay, Mask(W, H).rect(x, H - 6 - hh, x + wd, H - 4).arr(), wall[1:], kx=0.2, ky=0.8)
        put(lay, Mask(W, H).poly([(x - 4, H - 4 - hh), (x + 4, H - 12 - hh), (x + wd - 4, H - 12 - hh),
                                   (x + wd + 4, H - 4 - hh)]).arr(), roof[1:], kx=0.3, ky=0.7)
        put(lay, Mask(W, H).rect(x + wd // 2 - 2, H - 12, x + wd // 2 + 2, H - 5).arr(), [rgb("3a2818")], edge=False)
    # hàng dừa cao
    for k in range(16):
        x = int(rng.integers(0, W))
        pm = Mask(W, H)
        _palm_sil(pm, x, H - 4, int(rng.integers(40, 70)), int(rng.integers(-8, 9)), 18)
        put(lay, pm.arr(), [rgb("4a8a36"), rgb("3a722e"), rgb("2c5a26")], edge=False, kx=0.4, ky=0.6)
    lay.img.save(os.path.join(OUT, "mid_%s.png" % kind))


def build():
    os.makedirs(OUT, exist_ok=True)
    rmeta, rsheet = build_riders()
    pmeta, psheet = build_props()
    for kind in ("day", "river", "night"):
        sky(kind)
        far(kind)
        mid(kind)
    with open(os.path.join(OUT, "riders.json"), "w", encoding="utf8") as f:
        json.dump(rmeta, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "props.json"), "w", encoding="utf8") as f:
        json.dump(pmeta, f, ensure_ascii=False, indent=1)
    return rmeta, rsheet, psheet


def preview(path):
    rmeta, rsheet, psheet = build()
    names = ["p_ride0", "p_lean_l1", "p_lean_l2", "p_lean_l3", "p_lean_r3", "p_punch_l", "p_kick_r", "p_hit",
             "ride0", "lean_r2", "punch_r", "crash_bike", "p_crash_rider1"]
    cols = [None, (40, 90, 210), (230, 200, 40), (230, 60, 50)]
    canvas = Image.new("RGBA", (RW * len(names), RH), (90, 92, 104, 255))
    for j, name in enumerate(names):
        row = rmeta["poses"][name]
        for i in range(4):
            tile = rsheet.crop((i * RW, row * RH, (i + 1) * RW, (row + 1) * RH))
            if cols[i]:
                a = np.array(tile).astype(float)
                a[..., :3] *= np.array(cols[i]) / 255.0
                tile = Image.fromarray(a.astype(np.uint8), "RGBA")
            canvas.alpha_composite(tile, (j * RW, 0))
    canvas.resize((canvas.width * 2, canvas.height * 2), Image.NEAREST).save(path.replace(".png", "_riders.png"))
    sky_img = Image.open(os.path.join(OUT, "sky_day.png")).convert("RGBA")
    out = Image.new("RGBA", (max(psheet.width, sky_img.width), psheet.height + sky_img.height + 4), (60, 60, 70, 255))
    out.alpha_composite(psheet, (0, 0))
    out.alpha_composite(sky_img, (0, psheet.height + 4))
    out.save(path)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
    else:
        build()
