"""TIỆM ĐỘ XE BẢY ĐEN – hình cho game/ui/garage_screen.gd.

    python -I tools/art/build_garage.py [--preview <thư_mục>]

Nền tiệm: TRANH CỦA CHỦ DỰ ÁN D:/GameArt/TiemXe_Garage.aseprite (640×360, 8 khung, 110 ms) – xuất bằng Aseprite CLI:
  interior.png   tấm 2 cột × 4 hàng: mọi lớp trừ nhóm 06_Anh_sang (xe + thợ đứng lên trên lớp này)
  light_mul.png  ao_goc_khuat × vignette (nhân – game vẽ blend MUL đè lên xe + thợ, 1 khung)
  light_add.png  tấm 8 khung các lớp "screen" (đèn trần, nắng qua cửa, tia nắng, toả sáng) – game vẽ blend ADD
  light_dust.png tấm 8 khung bụi trong nắng (normal)
Xe (vẽ bằng code, tỉ lệ đúng tranh: ~72 px/m ở chỗ cầu nâng) – 5 mẫu tên nhại xe thật (không logo/nhãn hiệu thật):
  drim (Honha Đrim 100) · uay (Honha Uây Anpha 110) · sachia (Suzuka Sachia 150) · xh (Honha XH 150i) · hali (Hạli 84)
  bikes/<mẫu>_<lớp>.png  176×100, mặt đất y = GROUND, cùng gốc; thứ tự game ghép:
      back → wheels_<vỏ>_<0|1> → body (×màu sơn) → decal_<id> → base → engine_<id> → carb_<id> → exhaust_<id>
Thợ Bảy Đen: mechanic.png 3 khung 64×132 (đứng thở / giơ cờ lê / chống nạnh), cao ~1m65 so với xe.
garage.json: "lift" (tâm x, mặt đất y trên cầu nâng – toạ độ tranh 640×360), "mechanic" (chân), "models" {lamp, tail,
              exhaust_tip {id: [x, y, hướng]}, wheels, r}.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from pixel_kit import (  # noqa: E402,F401  (re-export cho build_racetrack / build_brawl_race)
    ALU, AMBER, BLACKP, BLUE_A, CHROME, CREAMR, DENIM, GOLD_A, LAMP, OL, PAINT, RED_A, SEAT, SKIN, TAIL, TI, TIRE,
    Layer, Mask, bevel, catmull, clip, dilate, erode, mask_of, mix, outline, paste, ramp_of, rgb, shade, shade_map, stamp)

OUT = os.path.join(ROOT, "game", "art", "garage")
SRC = r"D:\GameArt\TiemXe_Garage.aseprite"
ASEPRITE = os.environ.get("ASEPRITE", r"D:\aseprite\build\bin\aseprite.exe")
W, H = 176, 100
GROUND = 96
# Chỗ đặt xe trên cầu nâng trong tranh (640×360): tâm x, mặt đất (giữa mặt bàn nâng).
LIFT = (226, 268)
MECH_FOOT = (86, 302)

WHITE = rgb("ffffff")
SPEC = rgb("ffffff")


def M():
    return Mask(W, H)


def L():
    return Layer(W, H)


# ================================================================== linh kiện chung

def tire_mask(cx, cy, r, tw, kind):
    m = M().ring(cx, cy, r - tw, r)
    if kind == "banh_gai":
        m = M().ring(cx, cy, r - tw, r - 1)
        for k in range(18):
            a = math.radians(k * 20)
            for dr in (0.0, 1.2):
                x, y = cx + math.cos(a) * (r - 0.6 + dr), cy + math.sin(a) * (r - 0.6 + dr)
                m.rect(x - 1, y - 1, x + 1, y + 1)
    return m.arr()


def wheel(lay, cx, cy, r, tw, tire_kind, rim, frame, brake="drum", rim_col=None):
    """Bánh xe: vỏ (zin / banh_gai / vo_tron), vành (spoke = căm, cast5/cast6 = mâm đúc), phanh (drum / disc)."""
    tw2 = tw + (1 if tire_kind == "vo_tron" else 0)
    stamp(lay, tire_mask(cx, cy, r, tw2, tire_kind), TIRE, kx=0.3, ky=0.7)
    a = lay.arr()
    # gân vỏ / hông vỏ sáng bên trên-trái
    hi = M().ring(cx, cy, r - tw2 + 1, r - tw2 + 1.9, 200, 290).arr()
    a[hi] = TIRE[0]
    if tire_kind == "zin":
        for k in range(24):
            ang = math.radians(k * 15 + frame * 7.5)
            x, y = cx + math.cos(ang) * (r - 1.2), cy + math.sin(ang) * (r - 1.2)
            if 0 <= int(y) < H and 0 <= int(x) < W:
                a[int(y), int(x)] = TIRE[3]
    if tire_kind == "vo_tron":
        gl = M().ring(cx, cy, r - 1.5, r - 0.5, 215, 255).arr()
        a[gl] = rgb("7a7886")
    lay.set_arr(a)
    rin = r - tw2
    rimc = CHROME if rim == "spoke" else (rim_col or BLACKP)
    stamp(lay, M().ring(cx, cy, rin - 2.2, rin).arr(), rimc, edge=False)
    if rim == "spoke":
        a = lay.arr()
        n = 18
        for k in range(n):
            ang = math.radians(k * 360 / n + frame * (180 / n))
            side = 1 if k % 2 else -1
            hx, hy = cx + math.cos(ang + side * 0.5) * 3.0, cy + math.sin(ang + side * 0.5) * 3.0
            ex, ey = cx + math.cos(ang) * (rin - 2), cy + math.sin(ang) * (rin - 2)
            for t in np.linspace(0, 1, int(rin * 1.5)):
                x, y = hx + (ex - hx) * t, hy + (ey - hy) * t
                xi, yi = int(round(x)), int(round(y))
                if 0 <= xi < W and 0 <= yi < H:
                    a[yi, xi] = CHROME[1] if k % 3 else CHROME[2]
        lay.set_arr(a)
    else:
        n = 5 if rim == "cast5" else 6
        sm = M()
        for k in range(n):
            ang = math.radians(k * 360 / n + frame * (180 / n) - 90)
            for off in ((-0.16, 0.16) if rim == "cast6" else (-0.11, 0.11)):
                p0 = (cx + math.cos(ang) * 4, cy + math.sin(ang) * 4)
                p1 = (cx + math.cos(ang + off) * (rin - 1.5), cy + math.sin(ang + off) * (rin - 1.5))
                sm.line([p0, p1], 2)
        stamp(lay, sm.arr(), rimc, edge=True, kx=0.4, ky=0.6)
    # phanh
    if brake == "disc":
        dm = M().ring(cx, cy, 5.5, rin * 0.72).arr()
        stamp(lay, dm, [rgb("d8dce6"), rgb("aab0be"), rgb("80869a"), rgb("5e6476")], edge=True)
        a = lay.arr()
        for k in range(10):
            ang = math.radians(k * 36 + frame * 18)
            x, y = cx + math.cos(ang) * rin * 0.55, cy + math.sin(ang) * rin * 0.55
            if 0 <= int(y) < H and 0 <= int(x) < W:
                a[int(y), int(x)] = rgb("3a3e4c")
        lay.set_arr(a)
        cal = M().spline([(cx - rin * 0.75, cy - rin * 0.25), (cx - rin * 0.45, cy - rin * 0.7),
                          (cx - rin * 0.2, cy - rin * 0.62), (cx - rin * 0.55, cy - rin * 0.12)]).arr()
        stamp(lay, cal, RED_A if rim_col is not None else ALU)
    else:
        stamp(lay, M().disc(cx, cy, rin * 0.38).arr(), ALU)
        a = lay.arr()
        ring = M().ring(cx, cy, rin * 0.38 - 1.2, rin * 0.38 - 0.4).arr()
        a[ring] = ALU[3]
        lay.set_arr(a)
    stamp(lay, M().disc(cx, cy, 2.4).arr(), CHROME)
    a = lay.arr()
    a[int(cy), int(cx)] = OL
    lay.set_arr(a)


def tube(lay, pts, w, ramp, edge=True, spec=None):
    stamp(lay, M().tube(pts, w).arr(), ramp, edge=edge, kx=0.1, ky=0.9, spec=spec)


def blob(lay, pts, ramp, spec=None, kx=0.25, ky=0.75, edge=True):
    m = M().spline(pts).arr()
    stamp(lay, m, ramp, spec=spec, kx=kx, ky=ky, edge=edge)
    return m


def seat(lay, pts, piping=True):
    """Yên: nệm phồng (đổ bóng), viền chỉ sáng dưới mặt yên, đế nhựa đen bên dưới."""
    m = M().spline(pts).arr()
    base = dilate(m) & ~m
    lower = np.zeros_like(m)
    lower[2:, :] = m[:-2, :]
    trim = lower & ~m
    a = lay.arr()
    a[trim] = BLACKP[2]
    lay.set_arr(a)
    stamp(lay, m, SEAT, kx=0.15, ky=0.85, spec=(0.12, rgb("8a8496")))
    if piping:
        s, up, dn = shade_map(m, 0.0, 1.0)
        a = lay.arr()
        a[m & (up == 3)] = rgb("6e687a")
        a[m & (dn == 2)] = rgb("15131a")
        lay.set_arr(a)
    return m


def shadow(lay, x0, x1, y, alpha=110):
    """Bóng xe dưới bánh (mềm, nửa trong suốt) – nằm ở lớp back."""
    a = lay.arr()
    cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - y) / 2.2) ** 2
    sel = d <= 1.0
    k = np.clip(1.0 - d, 0, 1)
    a[sel, :3] = 10
    a[sel, 3] = np.maximum(a[sel, 3], (alpha * (0.5 + 0.5 * k[sel])).astype(np.uint8))
    lay.set_arr(a)


def seam(lay, pts, col=rgb("6e6e6e")):
    """Đường ráp nắp nhựa (vẽ thẳng lên lớp, dùng màu xám – sẽ nhân theo màu sơn)."""
    a = lay.arr()
    m = M().line(pts, 1).arr() & (a[..., 3] > 0)
    a[m] = col
    lay.set_arr(a)


def spring(lay, p0, p1, w, col_a, col_b, coils=7):
    """Lò xo phuộc: ống lõi + vòng lò xo xen màu."""
    tube(lay, [p0, p1], 2, CHROME)
    a = lay.arr()
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    for k in range(coils * 2):
        t = 0.12 + 0.76 * k / (coils * 2 - 1)
        cxp, cyp = p0[0] + dx * t, p0[1] + dy * t
        col = col_a if k % 2 == 0 else col_b
        for s in np.linspace(-w / 2, w / 2, int(w * 2) + 1):
            x, y = int(round(cxp + nx * s)), int(round(cyp + ny * s))
            if 0 <= x < W and 0 <= y < H:
                a[y, x] = col
    lay.set_arr(a)


def lens(lay, cx, cy, rx, ry, ramp, rim_ramp=CHROME):
    stamp(lay, M().ellipse(cx, cy, rx + 1, ry + 1).arr(), rim_ramp)
    stamp(lay, M().ellipse(cx, cy, rx, ry).arr(), ramp, edge=False, kx=0.5, ky=0.5)
    a = lay.arr()
    if 0 <= int(cy - ry * 0.4) < H:
        a[int(cy - ry * 0.4), int(cx - rx * 0.3)] = WHITE
    lay.set_arr(a)


def flower(lay, cx, cy, r, ramp=CHROME, petals=5, center=RED_A):
    """Bình bông mai: lọc gió mạ crôm hình hoa mai 5 cánh."""
    m = M()
    for k in range(petals):
        a = math.radians(k * 360 / petals - 90)
        m.ellipse(cx + math.cos(a) * r * 0.5, cy + math.sin(a) * r * 0.5, r * 0.52, r * 0.52)
    stamp(lay, m.arr(), ramp, kx=0.45, ky=0.55)
    stamp(lay, M().disc(cx, cy, r * 0.36).arr(), center, kx=0.5, ky=0.5)
    a = lay.arr()
    for k in range(petals):
        ang = math.radians(k * 360 / petals - 90 + 36)
        x, y = int(round(cx + math.cos(ang) * r * 0.62)), int(round(cy + math.sin(ang) * r * 0.62))
        if 0 <= x < W and 0 <= y < H:
            a[y, x] = CHROME[3]
    a[int(cy), int(cx)] = rgb("fff0a0")
    lay.set_arr(a)


def ti_pipe(lay, pts, w, edge=True):
    """Ống titan cháy: vàng → tím → xanh theo chiều dài, sáng trên tối dưới."""
    m = M().tube(pts, w).arr()
    if edge:
        a = lay.arr()
        a[dilate(m) & ~m] = OL
        lay.set_arr(a)
    s, up, dn = shade_map(m, 0.0, 1.0)
    xs = [p[0] for p in pts]
    x0, x1 = min(xs), max(xs)
    yy, xx = np.mgrid[0:H, 0:W]
    u = np.clip((xx - x0) / max(x1 - x0, 1), 0, 1)
    if pts[0][0] < pts[-1][0]:
        u = 1 - u
    stops = [(0.0, (232, 196, 120)), (0.3, (214, 150, 70)), (0.55, (150, 70, 180)), (0.8, (70, 90, 214)), (1.0, (40, 50, 130))]
    col = np.zeros((H, W, 3))
    for i in range(len(stops) - 1):
        a0, c0 = stops[i]
        a1, c1 = stops[i + 1]
        sel = (u >= a0) & (u <= a1)
        t = ((u - a0) / (a1 - a0))[..., None]
        col[sel] = (np.array(c0) + (np.array(c1) - np.array(c0)) * t)[sel]
    k = (1.35 - s * 0.75)[..., None]
    col = np.clip(col * k, 0, 255)
    a = lay.arr()
    a[m, :3] = col[m].astype(np.uint8)
    a[m, 3] = 255
    hi = m & (up == 2)
    a[hi, :3] = np.clip(col[hi] * 1.3 + 30, 0, 255).astype(np.uint8)
    lay.set_arr(a)


# ================================================================== động cơ (trái) dùng chung

def cylinder(lay, base, axis_deg, length, width, kind, fin_col=None):
    """Lốc máy + đầu bò dọc trục axis_deg (0 = hướng phải/trước, -90 = lên), gốc tại base (chân lốc).
    kind: zin (nhôm), trai_54 (đầu bò đỏ anode, to hơn), trai_63 (vàng anode, to hơn nữa, thêm lá tản nhiệt)."""
    grow = {"zin": 0.0, "trai_54": 1.5, "trai_63": 3.0}[kind]
    length += grow
    width += grow * 0.8
    a = math.radians(axis_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    bx, by = base

    def P(t, s):
        return (bx + ux * t + nx * s, by + uy * t + ny * s)

    body_len = length * 0.72
    blk = M().poly([P(0, -width / 2), P(body_len, -width / 2), P(body_len, width / 2), P(0, width / 2)]).arr()
    stamp(lay, blk, ALU if fin_col is None else fin_col)
    # lá tản nhiệt (gân ngang lốc)
    arr = lay.arr()
    fins = int(body_len / 2)
    for k in range(1, fins):
        t = k * 2.0
        for s in np.linspace(-width / 2 + 0.5, width / 2 - 0.5, int(width) * 2):
            x, y = P(t, s)
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H and blk[yi, xi]:
                arr[yi, xi] = OL if kind == "zin" else rgb("2a1a10")
    lay.set_arr(arr)
    head_ramp = {"zin": ALU, "trai_54": RED_A, "trai_63": GOLD_A}[kind]
    hw = width + 2 + grow
    head = M().poly([P(body_len - 0.5, -hw / 2), P(length, -hw / 2 + 1), P(length, hw / 2 - 1),
                     P(body_len - 0.5, hw / 2)]).arr()
    stamp(lay, head, head_ramp, spec=(0.2, rgb("ffffff")))
    arr = lay.arr()
    for k in range(int(length - body_len) // 2 + 1):
        t = body_len + 1 + k * 2
        for s in np.linspace(-hw / 2 + 1, hw / 2 - 1, int(hw) * 2):
            x, y = P(t, s)
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H and head[yi, xi]:
                arr[yi, xi] = head_ramp[-1]
    lay.set_arr(arr)
    if kind != "zin":
        # ốc đầu bò mạ crôm + chụp bugi
        for s in (-hw / 2 + 1.5, hw / 2 - 1.5):
            x, y = P(length - 1, s)
            lay.px(x, y, CHROME[0])
    cap = P(length + 1.5, 0)
    stamp(lay, M().disc(cap[0], cap[1], 1.6).arr(), [rgb("e05050"), rgb("b02a2a"), rgb("701a1a")] if kind == "trai_63"
          else BLACKP)
    return P(length * 0.85, width / 2 + 1)  # cổ pô (đáy đầu bò)


# ================================================================== pô (zin theo mẫu / móc pô / pô xăng lửa)

def exhaust(lay, kind, header, muffler, tip_dir=-1, stock="chrome", hd_w=3, mf_w=6, upswept=None):
    """header: đường cổ pô; muffler: (đầu, cuối) lon pô zin. Trả về đầu pô [x, y, hướng]."""
    if kind == "po_lua":
        path = upswept or [muffler[0], muffler[1]]
        ti_pipe(lay, header, hd_w)
        ti_pipe(lay, path, mf_w + 1)
        end = path[-1]
        stamp(lay, M().ellipse(end[0] + tip_dir * 0.5, end[1], 1.8, (mf_w + 1) / 2 + 0.5).arr(), BLACKP)
        a = lay.arr()
        if 0 <= int(end[1]) < H:
            a[int(end[1]), int(end[0] + tip_dir * 1.5)] = rgb("ff9a30")
        lay.set_arr(a)
        return [int(end[0] + tip_dir * 2), int(end[1]), tip_dir]
    tube(lay, header, hd_w, CHROME if stock == "chrome" else BLACKP)
    if kind == "moc_po":
        p0, p1 = muffler
        short = (p0[0] + (p1[0] - p0[0]) * 0.75, p0[1] + (p1[1] - p0[1]) * 0.75)
        tube(lay, [p0, short], max(3, mf_w - 3), [rgb("b8b0a8"), rgb("8a827c"), rgb("62606a"), rgb("44424e")])
        # đầu pô móc: cháy xanh + lỗ đen
        a = lay.arr()
        for t in np.linspace(0.75, 1.0, 6):
            x = p0[0] + (short[0] - p0[0]) * t
            y = p0[1] + (short[1] - p0[1]) * t
            for s in range(-1, 2):
                xi, yi = int(round(x)), int(round(y + s))
                if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3]:
                    a[yi, xi] = rgb("4a5ad0") if s else rgb("8a6ac8")
        lay.set_arr(a)
        stamp(lay, M().ellipse(short[0] + tip_dir * 0.5, short[1], 1.2, 1.8).arr(), [OL, OL], edge=False)
        return [int(short[0] + tip_dir * 2), int(short[1]), tip_dir]
    p0, p1 = muffler
    ramp = CHROME if stock == "chrome" else BLACKP
    tube(lay, [p0, p1], mf_w, ramp, spec=(0.22, rgb("ffffff")) if stock == "chrome" else None)
    # ốp chống nóng (lưới đục lỗ) ở nửa trước lon pô
    a = lay.arr()
    for t in np.linspace(0.05, 0.45, 9):
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        xi, yi = int(round(x)), int(round(y - 1))
        if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3]:
            a[yi, xi] = rgb("3a3e4c")
    lay.set_arr(a)
    stamp(lay, M().ellipse(p1[0] + tip_dir * 0.3, p1[1], 1.0, mf_w / 2 - 1.5).arr(), CHROME)
    return [int(p1[0] + tip_dir * 2), int(p1[1]), tip_dir]


# ================================================================== các mẫu xe

def fender(cx, cy, r0, r1, a0, a1):
    return M().ring(cx, cy, r0, r1, a0, a1).arr()


def model_drim(v, tire, frame):
    """Honha Đrim 100 – xe số ông nội (dáng Dream II: yếm to, đầu đèn tròn, baga crôm)."""
    R, F, r = (42, 76), (132, 76), 20
    out = {k: L() for k in ("back", "body", "base")}
    back, body, base = out["back"], out["body"], out["base"]
    # khung phía xa
    tube(back, [(118, 40), (106, 60), (88, 66)], 3, BLACKP)
    tube(back, [(108, 26), (114, 27)], 2, BLACKP)
    # thân sơn
    body_m = np.zeros((H, W), bool)
    for pts in (
        [(36, 54), (56, 51), (96, 53), (99, 59), (86, 68), (62, 69), (46, 65), (30, 60), (26, 56)],  # đuôi + ốp hông
        [(112, 44), (106, 58), (98, 66), (84, 67), (78, 60), (92, 56), (104, 48)],                     # thân (sống)
        [(112, 29), (122, 24), (134, 27), (141, 33), (139, 42), (128, 44), (116, 40)],                 # đầu đèn
    ):
        body_m |= blob(body, pts, PAINT, spec=(0.16, SPEC))
    fm = fender(R[0], R[1], r + 1, r + 4, 190, 300)
    fm |= M().poly([(24, 60), (30, 57), (34, 62), (27, 66)]).arr()
    stamp(body, fm, PAINT, spec=(0.2, SPEC))
    ff = fender(F[0], F[1], r + 1, r + 4, 200, 330)
    stamp(body, ff, PAINT, spec=(0.2, SPEC))
    # yếm (kem – không sơn)
    shield = L()
    blob(shield, [(117, 40), (122, 50), (119, 64), (113, 76), (103, 84), (95, 84), (98, 78), (106, 68), (111, 54),
                  (111, 44)], CREAMR)
    seam(body, [(98, 54), (92, 66)])
    seam(body, [(46, 58), (80, 60)])
    # base: xích hộp, phuộc sau, yên, baga, đèn hậu, đèn pha, tay lái, gương, phuộc trước, gác chân
    blob(base, [(36, 73), (60, 71), (86, 74), (91, 80), (86, 85), (60, 83), (40, 81), (35, 77)], BLACKP)
    spring(base, (50, 75), (48, 53), 4, CHROME[0], CHROME[3])
    paste(base, shield)
    seat(base, [(48, 46), (60, 42), (82, 43), (97, 46), (100, 50), (92, 52), (60, 52), (47, 51)])
    a = base.arr()
    for x in range(54, 94, 3):
        a[49, x] = SEAT[0]
    base.set_arr(a)
    tube(base, [(24, 49), (52, 48)], 2, CHROME)
    tube(base, [(30, 49), (34, 56)], 2, CHROME)
    lens(base, 26, 55, 2, 2.5, TAIL)
    lens(base, 31, 60, 1.2, 1.2, AMBER)
    tube(base, [(132, 76), (128, 58)], 4, ALU)
    tube(base, [(128, 58), (124, 44)], 3, CHROME, spec=(0.3, SPEC))
    tube(base, [(117, 27), (108, 25)], 2, CHROME)
    tube(base, [(108, 25), (104, 25)], 3, BLACKP)
    tube(base, [(114, 25), (110, 13)], 1, CHROME)
    stamp(base, M().ellipse(110, 11, 3, 2).arr(), CHROME)
    lens(base, 139, 36, 2, 4.5, LAMP)
    lens(base, 134, 43, 1.3, 1.3, AMBER)
    tube(base, [(76, 84), (84, 84)], 2, BLACKP)
    return out, body_m, dict(R=R, F=F, r=r, tw=4, rim="spoke", brake_f="drum", brake_r="drum", lamp=(141, 36),
                            tail=(24, 55), eng=dict(crank=[(78, 70), (94, 68), (104, 72), (104, 87), (96, 91), (82, 91),
                                                           (75, 85), (75, 74)], cover=(88, 80, 6.5), cyl=((101, 79), -4, 17, 8)),
                            carb=(97, 64), exh=dict(header=None, muffler=((80, 89), (36, 81)), stock="chrome", mf_w=6,
                                                    upswept=[(78, 89), (36, 72)]))


def model_uay(v, tire, frame):
    """Honha Uây Anpha 110 – xe số phổ thông dáng gọn, đầu nhọn, ốp yếm nhựa đen."""
    R, F, r = (42, 76), (133, 76), 20
    out = {k: L() for k in ("back", "body", "base")}
    back, body, base = out["back"], out["body"], out["base"]
    tube(back, [(118, 40), (106, 60), (88, 66)], 3, BLACKP)
    body_m = np.zeros((H, W), bool)
    for pts in (
        [(26, 50), (44, 50), (96, 52), (100, 58), (88, 67), (60, 69), (44, 64), (30, 58), (22, 53)],
        [(114, 42), (108, 56), (98, 65), (84, 66), (80, 59), (94, 54), (106, 46)],
        [(110, 30), (124, 23), (138, 27), (146, 34), (140, 41), (126, 43), (114, 39)],
        [(116, 42), (124, 48), (122, 62), (114, 72), (108, 70), (110, 56)],
    ):
        body_m |= blob(body, pts, PAINT, spec=(0.16, SPEC))
    stamp(body, fender(R[0], R[1], r + 1, r + 3.5, 195, 290), PAINT)
    stamp(body, fender(F[0], F[1], r + 1, r + 3.5, 205, 320), PAINT, spec=(0.2, SPEC))
    seam(body, [(30, 56), (96, 58)])
    seam(body, [(118, 46), (114, 66)])
    lower = L()
    blob(lower, [(110, 66), (118, 70), (112, 80), (100, 84), (94, 84), (98, 78)], BLACKP)
    blob(base, [(36, 73), (60, 71), (86, 74), (91, 80), (86, 85), (60, 83), (40, 81), (35, 77)], BLACKP)
    spring(base, (50, 75), (48, 52), 4, rgb("e04040"), rgb("801c1c"))
    paste(base, lower)
    seat(base, [(40, 46), (56, 43), (84, 43), (98, 47), (100, 51), (90, 52), (56, 51), (40, 50)])
    lens(base, 23, 52, 2, 2.5, TAIL)
    tube(base, [(133, 76), (129, 58)], 4, ALU)
    tube(base, [(129, 58), (125, 44)], 3, CHROME, spec=(0.3, SPEC))
    tube(base, [(118, 26), (106, 24)], 2, BLACKP)
    tube(base, [(115, 24), (112, 12)], 1, CHROME)
    stamp(base, M().ellipse(112, 10, 3, 2).arr(), BLACKP)
    lens(base, 144, 34, 1.6, 3.5, LAMP)
    lens(base, 137, 40, 1.3, 1.3, AMBER)
    tube(base, [(76, 84), (84, 84)], 2, BLACKP)
    return out, body_m, dict(R=R, F=F, r=r, tw=4, rim="spoke", brake_f="drum", brake_r="drum", lamp=(146, 34),
                            tail=(22, 52), eng=dict(crank=[(78, 70), (94, 68), (104, 72), (104, 87), (96, 91), (82, 91),
                                                           (75, 85), (75, 74)], cover=(88, 80, 6.5), cyl=((101, 79), -2, 17, 8)),
                            carb=(97, 64), exh=dict(header=None, muffler=((80, 89), (34, 80)), stock="black", mf_w=6,
                                                    upswept=[(78, 89), (34, 71)]))


def model_sachia(v, tire, frame):
    """Suzuka Sachia 150 – xe số côn tay thể thao: đầu nhọn đèn đôi, dàn áo góc cạnh, đuôi vểnh, mâm đúc 6 cây."""
    R, F, r = (40, 75), (134, 75), 21
    out = {k: L() for k in ("back", "body", "base")}
    back, body, base = out["back"], out["body"], out["base"]
    tube(back, [(122, 36), (100, 52), (80, 66)], 4, BLACKP)
    body_m = np.zeros((H, W), bool)
    for pts in (
        [(22, 40), (34, 42), (70, 45), (74, 52), (50, 58), (34, 54), (24, 47)],        # đuôi vểnh
        [(90, 40), (106, 34), (120, 38), (118, 47), (106, 53), (90, 50)],              # ốp bình (gù)
        [(82, 52), (112, 48), (122, 52), (114, 64), (96, 71), (80, 66)],               # dàn áo hông
        [(116, 26), (134, 22), (146, 31), (147, 41), (136, 47), (120, 44)],           # đầu
    ):
        body_m |= blob(body, pts, PAINT, spec=(0.18, SPEC))
    stamp(body, fender(F[0], F[1], r + 1, r + 3, 215, 300), PAINT, spec=(0.2, SPEC))
    seam(body, [(92, 58), (112, 54)])
    seam(body, [(98, 60), (110, 57)])
    seam(body, [(30, 48), (66, 50)])
    # khe gió dàn áo
    a = body.arr()
    for k in range(3):
        for x in range(96 + k * 4, 100 + k * 4):
            if a[62 - k, x, 3]:
                a[62 - k, x] = rgb("505050")
    body.set_arr(a)
    # base: gắp hộp, nhông xích, yên 2 tầng, đèn đôi, kính chắn gió, tay lái clip-on, phuộc trước vàng
    blob(base, [(38, 72), (70, 70), (92, 74), (90, 80), (66, 80), (40, 79)], BLACKP, spec=(0.25, rgb("8a8ca0")))
    a = base.arr()
    for t in np.linspace(0, 1, 60):
        x, y = 40 + (88 - 40) * t, 77 + (79 - 77) * t
        a[int(y) + 1, int(x)] = rgb("8a8a96") if int(t * 60) % 2 else rgb("4a4a56")
    base.set_arr(a)
    stamp(base, M().disc(88, 79, 3.5).arr(), ALU)
    seat(base, [(36, 42), (60, 40), (72, 42), (88, 38), (96, 42), (86, 47), (66, 48), (38, 46)])
    lens(base, 21, 44, 2, 2, TAIL)
    blob(base, [(130, 22), (138, 16), (142, 22), (136, 26)], [rgb("bfe0ff"), rgb("7aa8d8"), rgb("4a6a98"), rgb("2c3a5a")])
    lens(base, 143, 32, 1.4, 2, LAMP)
    lens(base, 144, 39, 1.4, 2, LAMP)
    tube(base, [(134, 75), (129, 57)], 4, GOLD_A)
    tube(base, [(129, 57), (125, 40)], 3, CHROME, spec=(0.3, SPEC))
    tube(base, [(124, 34), (114, 33)], 2, BLACKP)
    tube(base, [(120, 31), (118, 20)], 1, BLACKP)
    stamp(base, M().ellipse(118, 18, 3, 2).arr(), BLACKP)
    tube(base, [(72, 80), (80, 80)], 2, ALU)
    return out, body_m, dict(R=R, F=F, r=r, tw=5, rim="cast6", rim_col=GOLD_A, brake_f="disc", brake_r="disc",
                            lamp=(146, 36), tail=(20, 44),
                            eng=dict(crank=[(76, 68), (94, 66), (106, 70), (106, 86), (98, 90), (80, 90), (74, 84), (74, 72)],
                                     cover=(87, 79, 6.5), cyl=((102, 76), -24, 17, 9), black=True),
                            carb=(96, 60), exh=dict(header=None, muffler=((84, 90), (52, 77)), stock="black", mf_w=7,
                                                    upswept=[(84, 89), (48, 70)]))


def model_xh(v, tire, frame):
    """Honha XH 150i – tay ga sang: yếm trước cao, sàn để chân phẳng, đuôi đầy, mâm 16 in 5 cây, máy liền càng sau."""
    R, F, r = (40, 77), (136, 77), 19
    out = {k: L() for k in ("back", "body", "base")}
    back, body, base = out["back"], out["body"], out["base"]
    body_m = np.zeros((H, W), bool)
    for pts in (
        [(24, 56), (32, 50), (50, 46), (84, 48), (98, 54), (98, 64), (84, 70), (52, 70), (34, 66)],   # thân sau
        [(120, 32), (128, 24), (138, 26), (146, 36), (148, 52), (142, 64), (132, 72), (124, 72), (120, 54)],  # yếm trước
        [(118, 20), (130, 16), (144, 22), (142, 28), (124, 29)],                                       # ốp tay lái
    ):
        body_m |= blob(body, pts, PAINT, spec=(0.15, SPEC))
    stamp(body, fender(F[0], F[1], r + 1, r + 3.5, 215, 315), PAINT, spec=(0.2, SPEC))
    seam(body, [(40, 60), (94, 60)])
    seam(body, [(128, 34), (130, 66)])
    # sàn để chân + ốp gầm đen
    blob(base, [(96, 70), (124, 68), (126, 76), (98, 78)], BLACKP)
    seat(base, [(44, 41), (62, 37), (92, 39), (100, 44), (98, 49), (62, 48), (44, 46)])
    a = base.arr()
    for x in range(52, 94, 3):
        a[45, x] = SEAT[0]
    base.set_arr(a)
    tube(base, [(28, 46), (46, 44)], 2, CHROME)  # tay nắm sau
    lens(base, 25, 56, 2, 3, TAIL)
    blob(base, [(136, 21), (146, 22), (145, 26), (137, 26)], LAMP)  # đèn pha trên ốp
    lens(base, 146, 40, 1.4, 4, AMBER)
    tube(base, [(136, 77), (132, 60)], 4, ALU)
    tube(base, [(124, 21), (114, 20)], 2, BLACKP)
    tube(base, [(121, 19), (118, 8)], 1, CHROME)
    stamp(base, M().ellipse(118, 7, 3, 2).arr(), BLACKP)
    spring(base, (34, 74), (40, 52), 4, CHROME[0], CHROME[3])
    return out, body_m, dict(R=R, F=F, r=r, tw=4, rim="cast5", rim_col=ALU, brake_f="disc", brake_r="drum",
                            lamp=(147, 24), tail=(24, 56),
                            eng=dict(scooter=True, case=[(40, 70), (60, 68), (88, 70), (96, 76), (90, 86), (56, 86), (40, 82)],
                                     cyl=((96, 80), 0, 13, 8)),
                            carb=(80, 64), exh=dict(header=None, muffler=((64, 86), (26, 78)), stock="chrome", mf_w=7,
                                                    upswept=[(64, 86), (24, 70)]))


def model_hali(v, tire, frame):
    """Hạli 84 – mô-tô cruiser: máy V-twin, bình xăng hạt đậu, yên đơn, vè sau cụt, bánh trước bản to, pô đôi crôm."""
    R, F, r = (32, 73), (146, 73), 23
    out = {k: L() for k in ("back", "body", "base")}
    back, body, base = out["back"], out["body"], out["base"]
    tube(back, [(132, 34), (92, 42), (70, 62), (64, 80)], 4, BLACKP)
    tube(back, [(64, 80), (100, 84), (124, 58)], 4, BLACKP)
    tube(back, [(70, 56), (40, 70)], 3, BLACKP)
    body_m = np.zeros((H, W), bool)
    body_m |= blob(body, [(88, 40), (100, 33), (118, 34), (126, 40), (120, 47), (102, 49), (88, 46)], PAINT,
                   spec=(0.14, SPEC))
    rf = fender(R[0], R[1], r + 1, r + 4, 200, 285)
    stamp(body, rf, PAINT, spec=(0.2, SPEC))
    body_m |= rf
    stamp(body, fender(F[0], F[1], r + 1, r + 3, 220, 295), PAINT)
    # base: yên đơn, phuộc sau đôi, dây curoa, nắp hộp số crôm, phuộc trước to, đèn tròn, tay lái
    spring(base, (40, 70), (60, 48), 5, CHROME[0], CHROME[3])
    seat(base, [(62, 45), (74, 42), (88, 45), (90, 50), (78, 53), (64, 52)])
    a = base.arr()
    for x in range(66, 88, 3):
        a[49, x] = SEAT[0]
    base.set_arr(a)
    a = base.arr()
    for t in np.linspace(0, 1, 70):
        x, y = 34 + (80 - 34) * t, 70 + (80 - 70) * t
        a[int(y), int(x)] = rgb("2c2c34")
        a[int(y) + 4, int(x)] = rgb("2c2c34")
    base.set_arr(a)
    stamp(base, M().disc(R[0], R[1], 8).arr(), CHROME)
    # ốp hông đen (bình nhớt / ắc quy) dưới yên
    blob(base, [(62, 54), (80, 53), (82, 66), (70, 70), (60, 64)], BLACKP, spec=(0.2, rgb("7a7c92")))
    lens(base, 26, 62, 2, 1.6, TAIL)
    tube(base, [(146, 73), (138, 50)], 6, BLACKP)
    tube(base, [(138, 50), (132, 34)], 4, CHROME, spec=(0.3, SPEC))
    lens(base, 141, 40, 4, 5, LAMP)
    tube(base, [(132, 30), (120, 29)], 2, BLACKP)
    tube(base, [(128, 29), (126, 18)], 1, CHROME)
    stamp(base, M().ellipse(126, 16, 3, 2).arr(), CHROME)
    tube(base, [(108, 84), (116, 84)], 2, CHROME)
    return out, body_m, dict(R=R, F=F, r=r, tw=6, rim="cast5", rim_col=BLACKP, brake_f="disc", brake_r="disc",
                            lamp=(146, 40), tail=(25, 62),
                            eng=dict(vtwin=True, crank=[(76, 72), (100, 70), (108, 78), (104, 90), (80, 90), (70, 84)],
                                     cyls=(((88, 72), -118, 15, 10), ((98, 72), -62, 15, 10)),
                                     primary=[(60, 76), (80, 74), (84, 84), (72, 90), (58, 86)]),
                            carb=(93, 62), carb_zin="round",
                            exh=dict(headers=[[(106, 62), (112, 70), (108, 84), (96, 90), (76, 90)],
                                              [(82, 64), (88, 74), (84, 84), (74, 85)]],
                                     muffler=((76, 89), (20, 81)), stock="chrome", mf_w=6,
                                     upswept=[(76, 89), (18, 74)], twin=True))


MODELS = {"drim": model_drim, "uay": model_uay, "sachia": model_sachia, "xh": model_xh, "hali": model_hali}


# ================================================================== lớp tuỳ chọn theo mẫu

def engine_layer(spec, kind):
    lay = L()
    e = spec["eng"]
    if e.get("scooter"):
        blob(lay, e["case"], ALU, spec=(0.2, SPEC))
        a = lay.arr()
        for x in range(50, 86, 6):
            a[78, x:x + 3] = ALU[3]
        lay.set_arr(a)
        port = cylinder(lay, e["cyl"][0], e["cyl"][1], e["cyl"][2], e["cyl"][3], kind)
        return lay, port
    if e.get("vtwin"):
        blob(lay, e["crank"], CHROME, spec=(0.2, SPEC))
        fin = BLACKP
        ports = []
        for base_pt, ang, ln, wd in e["cyls"]:
            ports.append(cylinder(lay, base_pt, ang, ln, wd, kind, fin_col=fin))
        blob(lay, e["primary"], CHROME, spec=(0.25, SPEC))
        return lay, ports
    ramp = BLACKP if e.get("black") else ALU
    blob(lay, e["crank"], ramp)
    cx, cy, cr = e["cover"]
    stamp(lay, M().disc(cx, cy, cr).arr(), ALU if not e.get("black") else CHROME, spec=(0.3, SPEC))
    for k in range(3):
        ang = math.radians(k * 120 - 90)
        lay.px(cx + math.cos(ang) * (cr - 2), cy + math.sin(ang) * (cr - 2), OL)
    base_pt, ang, ln, wd = e["cyl"]
    port = cylinder(lay, base_pt, ang, ln, wd, kind)
    return lay, port


def carb_layer(spec, kind):
    lay = L()
    x, y = spec["carb"]
    if kind == "bong_mai":
        tube(lay, [(x + 6, y + 5), (x + 2, y + 2)], 3, BLACKP)
        flower(lay, x, y, 7.5)
    elif spec.get("carb_zin") == "round":
        stamp(lay, M().disc(x, y, 7).arr(), CHROME, kx=0.45, ky=0.55, spec=(0.25, SPEC))
        stamp(lay, M().disc(x, y, 4.5).arr(), BLACKP, kx=0.45, ky=0.55)
        lay.px(x, y, CHROME[0])
    else:
        blob(lay, [(x - 3, y - 3), (x + 3, y - 3), (x + 4, y + 3), (x - 2, y + 4)], BLACKP)
        tube(lay, [(x + 3, y + 1), (x + 7, y + 5)], 2, BLACKP)
    return lay


def exhaust_layer(spec, kind, port):
    lay = L()
    ex = spec["exh"]
    mf0, mf1 = ex["muffler"]
    ports = port if isinstance(port, list) else [port]
    tip = None
    if ex.get("headers"):
        ports = ex["headers"]
    for i, p in enumerate(ports):
        dy = i * -5
        if ex.get("headers"):
            header = [(x, y) for x, y in p]
            header[-1] = (header[-1][0], mf0[1] + dy)
        else:
            header = [p, (p[0] - 2, p[1] + 6), (mf0[0] + 6, mf0[1] + 1 + dy * 0.2), (mf0[0], mf0[1] + dy * 0.2)]
        muff = ((mf0[0], mf0[1] + dy), (mf1[0] + i * 6, mf1[1] + dy))
        up = [(ex["upswept"][0][0], ex["upswept"][0][1] + dy), (ex["upswept"][1][0] + i * 6, ex["upswept"][1][1] + dy)]
        t = exhaust(lay, kind, header, muff, -1, ex["stock"], 3, ex["mf_w"], up)
        tip = tip or t
    return lay, tip


def decal_layer(body_mask, kind, seed=3):
    lay = L()
    a = lay.arr()
    s, up, dn = shade_map(body_mask, 0.0, 1.0)
    yy, xx = np.mgrid[0:H, 0:W]
    m = body_mask & (up > 1) & (dn > 1)
    if kind == "soc_dua":
        sel = m & (((s > 0.30) & (s < 0.40)) | ((s > 0.48) & (s < 0.56)))
        a[sel] = rgb("f4f4f0")
        edge = dilate(sel) & m & ~sel
        a[edge] = rgb("1c1c24")
    elif kind == "tem_lua":
        wave = 0.35 + 0.22 * np.sin(xx * 0.55) + 0.12 * np.sin(xx * 0.21 + 1.0) + (xx - 40) / 260.0
        sel = m & (s > 1.0 - wave)
        t = np.clip((s - (1.0 - wave)) / 0.35, 0, 1)
        col = np.where(t[..., None] > 0.6, np.array(rgb("ffe060")), np.where(t[..., None] > 0.3, np.array(rgb("ff9a2a")),
                                                                               np.array(rgb("e0381e"))))
        a[sel] = col[sel]
        a[dilate(sel) & m & ~sel] = rgb("5a1208")
    elif kind == "ran_ri":
        rng = np.random.default_rng(seed)
        noise = np.zeros((H, W))
        for _ in range(26):
            cx, cy, rr = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(3, 7)
            noise += np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (rr * rr)) * rng.choice([-1, 1])
        a[m & (noise > 0.35)] = rgb("4a5a2a")
        a[m & (noise < -0.35)] = rgb("6a4a2a")
        a[m & (np.abs(noise) < 0.06)] = rgb("2a2a1e")
    elif kind == "ca_ro":
        sel = m & (s < 0.62) & (s > 0.18)
        chk = ((xx // 3) + (yy // 3)) % 2 == 0
        a[sel & chk] = rgb("1c1c22")
        a[sel & ~chk] = rgb("f4f4f0")
    lay.set_arr(a)
    return lay


# ================================================================== thợ Bảy Đen (~1m65)

MW, MH = 64, 132


def mechanic(frame):
    """Thợ Bảy Đen nhìn nghiêng 3/4: nón kết đen đội ngược, áo thun xám dính nhớt, yếm jean, khăn đỏ, ủng đen.
    frame 0: đứng thở · 1: giơ cờ lê · 2: chống nạnh."""
    lay = Layer(MW, MH)

    def Mk():
        return Mask(MW, MH)

    def st(m, ramp, **kw):
        stamp(lay, m.arr(), ramp, **kw)

    cx = 30
    foot = MH - 2
    breath = 1 if frame == 1 else 0
    # chân (quần jean yếm) + ủng
    st(Mk().poly([(cx - 9, 72), (cx - 1, 72), (cx - 2, foot - 8), (cx - 9, foot - 8)]), DENIM)
    st(Mk().poly([(cx + 1, 72), (cx + 9, 72), (cx + 10, foot - 8), (cx + 3, foot - 8)]), DENIM)
    st(Mk().spline([(cx - 11, foot - 9), (cx - 1, foot - 9), (cx, foot), (cx - 13, foot)]), BLACKP)
    st(Mk().spline([(cx + 2, foot - 9), (cx + 11, foot - 9), (cx + 14, foot), (cx + 2, foot)]), BLACKP)
    # thân áo thun xám
    shirt = [rgb("b8bcc6"), rgb("9296a4"), rgb("6c7080"), rgb("4c5060")]
    st(Mk().spline([(cx - 13, 40 + breath), (cx + 13, 40 + breath), (cx + 12, 74), (cx - 12, 74)]), shirt)
    # yếm jean (ngực + dây đeo)
    st(Mk().poly([(cx - 9, 54), (cx + 9, 54), (cx + 10, 76), (cx - 10, 76)]), DENIM)
    a = lay.arr()
    for x in range(cx - 8, cx + 9):
        a[66, x] = DENIM[3]
    for yy in (42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53):
        a[yy + breath, cx - 7] = DENIM[1]
        a[yy + breath, cx + 7] = DENIM[1]
    a[56, cx - 7] = CHROME[0]
    a[56, cx + 7] = CHROME[0]
    # vết nhớt
    for (x, y) in ((cx - 4, 60), (cx - 3, 61), (cx + 5, 70), (cx + 6, 70), (cx - 8, 46), (cx + 9, 48)):
        a[y, x] = rgb("2a2a30")
    lay.set_arr(a)
    # khăn lau đỏ giắt túi quần
    st(Mk().poly([(cx + 8, 72), (cx + 13, 72), (cx + 12, 86), (cx + 9, 84)]), RED_A)
    # cổ + đầu
    st(Mk().rect(cx - 3, 34, cx + 3, 41), SKIN)
    head = Mk().spline([(cx - 8, 22), (cx, 16), (cx + 8, 20), (cx + 9, 30), (cx + 5, 37), (cx - 3, 38), (cx - 8, 32)])
    st(head, SKIN, kx=0.45, ky=0.55)
    a = lay.arr()
    # mắt, mày, ria, tóc mai
    a[27, cx + 4] = OL
    a[27, cx + 0] = OL
    a[25, cx + 3:cx + 6] = rgb("2a1a14")
    a[25, cx - 1:cx + 2] = rgb("2a1a14")
    a[32, cx - 1:cx + 6] = rgb("2a1a14")
    a[33, cx:cx + 5] = rgb("4a2a20")
    a[29, cx + 7] = SKIN[2]
    a[24:31, cx - 8] = rgb("2a1a14")
    lay.set_arr(a)
    # nón kết đội ngược (lưỡi trai ra sau)
    st(Mk().spline([(cx - 9, 22), (cx - 2, 14), (cx + 7, 15), (cx + 9, 21), (cx, 22)]), BLACKP)
    st(Mk().poly([(cx - 9, 20), (cx - 16, 22), (cx - 15, 24), (cx - 8, 23)]), BLACKP)
    lay.px(cx + 1, 15, rgb("e04040"))
    # tay
    if frame == 1:
        # tay phải giơ cờ lê lên vai
        st(Mk().tube([(cx + 11, 44), (cx + 17, 54), (cx + 14, 38)], 5), SKIN)
        tube_l = Mk().tube([(cx + 14, 38), (cx + 13, 22)], 3)
        st(tube_l, CHROME)
        st(Mk().ellipse(cx + 13, 21, 3, 2), CHROME)
    elif frame == 2:
        st(Mk().tube([(cx + 11, 44), (cx + 18, 56), (cx + 11, 66)], 5), SKIN)
    else:
        st(Mk().tube([(cx + 11, 44), (cx + 14, 60), (cx + 14, 70)], 5), SKIN)
        st(Mk().tube([(cx + 14, 72), (cx + 15, 88)], 3), CHROME)
        st(Mk().ellipse(cx + 15, 90, 3, 2), CHROME)
    if frame == 2:
        st(Mk().tube([(cx - 11, 44), (cx - 18, 56), (cx - 11, 66)], 5), SKIN)
    else:
        st(Mk().tube([(cx - 11, 44), (cx - 14, 60), (cx - 13, 71)], 5), SKIN)
    # tay áo ngắn
    st(Mk().spline([(cx - 14, 41), (cx - 9, 41), (cx - 10, 50), (cx - 15, 50)]), shirt)
    st(Mk().spline([(cx + 9, 41), (cx + 14, 41), (cx + 15, 50), (cx + 10, 50)]), shirt)
    return lay


# ================================================================== nền từ Aseprite

def export_interior(out):
    if not os.path.exists(ASEPRITE) or not os.path.exists(SRC):
        print("! không thấy Aseprite hoặc file tranh – giữ interior cũ")
        return
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([ASEPRITE, "-b", "--ignore-layer", "06_Anh_sang", SRC, "--sheet", os.path.join(tmp, "bg.png"),
                        "--sheet-type", "rows", "--sheet-columns", "2"], check=True, capture_output=True)
        subprocess.run([ASEPRITE, "-b", "--split-layers", SRC, "--save-as", os.path.join(tmp, "{layer}{frame}.png")],
                       check=True, capture_output=True)
        shutil.copy(os.path.join(tmp, "bg.png"), os.path.join(out, "interior.png"))

        def layer(name, f):
            return np.array(Image.open(os.path.join(tmp, "%s%d.png" % (name, f))).convert("RGBA")).astype(float) / 255.0

        import glob
        nums = sorted(int(os.path.basename(f)[len("vignette"):-4]) for f in glob.glob(os.path.join(tmp, "vignette*.png")))
        first = nums[0]
        n = len(nums)

        def layer(name, f, _layer=layer):
            return _layer(name, f - 1 + first)
        # nhân: (1 − a) + a·màu, tích các lớp multiply
        mul = np.ones((360, 640, 3))
        for nm in ("ao_goc_khuat", "vignette"):
            lyr = layer(nm, 1)
            mul *= (1 - lyr[..., 3:4]) + lyr[..., 3:4] * lyr[..., :3]
        Image.fromarray((np.clip(mul, 0, 1) * 255).astype(np.uint8), "RGB").save(os.path.join(out, "light_mul.png"))
        add_sheet = Image.new("RGB", (1280, 360 * ((n + 1) // 2)))
        dust_sheet = Image.new("RGBA", (1280, 360 * ((n + 1) // 2)))
        for f in range(1, n + 1):
            acc = np.zeros((360, 640, 3))
            for nm in ("anh_den_tran", "nang_qua_cua", "tia_nang_bui", "toa_sang_anim"):
                lyr = layer(nm, f)
                c = lyr[..., :3] * lyr[..., 3:4]
                acc = 1 - (1 - acc) * (1 - c)  # screen
            pos = (((f - 1) % 2) * 640, ((f - 1) // 2) * 360)
            add_sheet.paste(Image.fromarray((acc * 255).astype(np.uint8), "RGB"), pos)
            dust_sheet.paste(Image.open(os.path.join(tmp, "bui_trong_nang_anim%d.png" % (f - 1 + first))).convert("RGBA"), pos)
        add_sheet.save(os.path.join(out, "light_add.png"))
        dust_sheet.save(os.path.join(out, "light_dust.png"))
        print("interior: %d khung" % n)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ================================================================== xuất

def build_model(name, out):
    fn = MODELS[name]
    files = {}
    meta = None
    for tire in ("zin", "banh_gai", "vo_tron"):
        for f in (0, 1):
            layers, body_m, spec = fn(None, tire, f)
            wl = L()
            for (cx, cy), brake in ((spec["R"], spec["brake_r"]), (spec["F"], spec["brake_f"])):
                wheel(wl, cx, cy, spec["r"], spec["tw"], tire, spec["rim"], f, brake, spec.get("rim_col"))
            files["wheels_%s_%d" % (tire, f)] = wl
            if meta is None:
                meta = (layers, body_m, spec)
    layers, body_m, spec = meta
    shadow(layers["back"], spec["R"][0] - spec["r"] - 4, spec["F"][0] + spec["r"] + 4, GROUND - 0.5)
    files["back"] = layers["back"]
    files["body"] = layers["body"]
    files["base"] = layers["base"]
    for kind in ("soc_dua", "tem_lua", "ran_ri", "ca_ro"):
        files["decal_" + kind] = decal_layer(body_m, kind)
    tips = {}
    for kind in ("zin", "trai_54", "trai_63"):
        lay, port = engine_layer(spec, kind)
        files["engine_" + kind] = lay
        if kind == "zin":
            zin_port = port
    for kind in ("zin", "bong_mai"):
        files["carb_" + kind] = carb_layer(spec, kind)
    for kind in ("zin", "moc_po", "po_lua"):
        lay, tip = exhaust_layer(spec, kind, zin_port)
        files["exhaust_" + kind] = lay
        tips[kind] = tip
    os.makedirs(os.path.join(out, "bikes"), exist_ok=True)
    for k, lay in files.items():
        lay.img.save(os.path.join(out, "bikes", "%s_%s.png" % (name, k)))
    r = spec["r"]
    return {"lamp": list(spec["lamp"]), "tail": list(spec["tail"]), "exhaust_tip": tips,
            "wheels": [[spec["R"][0], spec["R"][1]], [spec["F"][0], spec["F"][1]]], "r": r}


def compose(name, out, paint=(150, 30, 50), parts=None):
    parts = parts or {}

    def ld(k):
        return Image.open(os.path.join(out, "bikes", "%s_%s.png" % (name, k))).convert("RGBA")

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.alpha_composite(ld("back"))
    img.alpha_composite(ld("wheels_%s_0" % parts.get("tires", "zin")))
    body = np.array(ld("body")).astype(float)
    body[..., :3] *= np.array(paint) / 255.0
    img.alpha_composite(Image.fromarray(body.astype(np.uint8), "RGBA"))
    if parts.get("decal", "zin") != "zin":
        img.alpha_composite(ld("decal_" + parts["decal"]))
    img.alpha_composite(ld("base"))
    img.alpha_composite(ld("engine_" + parts.get("engine", "zin")))
    img.alpha_composite(ld("carb_" + parts.get("carb", "zin")))
    img.alpha_composite(ld("exhaust_" + parts.get("exhaust", "zin")))
    return img


def build(out=OUT, interior=True):
    os.makedirs(out, exist_ok=True)
    if interior:
        export_interior(out)
    meta = {"version": 2, "frame": [W, H], "ground": GROUND, "lift": list(LIFT), "mechanic": list(MECH_FOOT),
            "mech_frame": [MW, MH], "interior_frames": 8, "interior_ms": 110, "models": {}}
    for name in MODELS:
        meta["models"][name] = build_model(name, out)
    sheet = Image.new("RGBA", (MW * 3, MH), (0, 0, 0, 0))
    for f in range(3):
        sheet.alpha_composite(mechanic(f).img, (f * MW, 0))
    sheet.save(os.path.join(out, "mechanic.png"))
    with open(os.path.join(out, "garage.json"), "w", encoding="utf8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    return meta


def preview(path_dir):
    meta = build(OUT, interior=not os.path.exists(os.path.join(OUT, "light_mul.png")) or "--interior" in sys.argv)
    os.makedirs(path_dir, exist_ok=True)
    looks = [("drim", (138, 36, 62), {}), ("uay", (180, 182, 190), {"decal": "soc_dua"}),
             ("sachia", (30, 84, 200), {"engine": "trai_63", "carb": "bong_mai", "exhaust": "po_lua", "tires": "banh_gai"}),
             ("xh", (240, 238, 230), {"exhaust": "moc_po", "tires": "vo_tron"}),
             ("hali", (44, 44, 52), {"engine": "trai_54", "decal": "tem_lua", "exhaust": "po_lua"})]
    sheet = Image.new("RGBA", (W * len(looks), H), (110, 112, 124, 255))
    for i, (name, paint, parts) in enumerate(looks):
        sheet.alpha_composite(compose(name, OUT, paint, parts), (i * W, 0))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(path_dir, "bikes.png"))
    # trong tiệm: nền khung 1 + xe + thợ + ánh sáng
    bg = Image.open(os.path.join(OUT, "interior.png")).convert("RGBA").crop((0, 0, 640, 360))
    for name, paint, parts in looks[2:3]:
        bike = compose(name, OUT, paint, parts)
        bg.alpha_composite(bike, (LIFT[0] - W // 2, LIFT[1] - GROUND))
    mech = Image.open(os.path.join(OUT, "mechanic.png")).convert("RGBA").crop((0, 0, MW, MH))
    bg.alpha_composite(mech, (MECH_FOOT[0] - MW // 2, MECH_FOOT[1] - MH))
    mul = np.array(Image.open(os.path.join(OUT, "light_mul.png")).convert("RGB")).astype(float) / 255
    add = np.array(Image.open(os.path.join(OUT, "light_add.png")).convert("RGB").crop((0, 0, 640, 360))).astype(float) / 255
    a = np.array(bg).astype(float) / 255
    a[..., :3] = np.clip(a[..., :3] * mul + add, 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8), "RGBA")
    out.alpha_composite(Image.open(os.path.join(OUT, "light_dust.png")).convert("RGBA").crop((0, 0, 640, 360)))
    out.resize((1280, 720), Image.NEAREST).save(os.path.join(path_dir, "shop.png"))
    print("models:", list(meta["models"].keys()))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
    else:
        build()
