# -*- coding: utf-8 -*-
"""Sinh lớp sprite trang bị (GDD 5.3) cho MỌI kit chiến kê – đồ dựng thủ tục, bám TỪNG BỘ PHẬN theo từng frame.

Đầu vào (bảng KITS bên dưới – mỗi kit một cấu hình riêng):
  * Sheet trận của kit + <kit>.json ("cell" [w, h], "cols", "count"): rooster/dongtao ở game/art/, bộ gà mới ở
    game/art/fighters/. Ô sheet (cell) đọc từ json → mỗi kit một cỡ ô (128×96, 192×96, 192×128, 128×128, 160×96…).
  * File art gốc D:/GameArt/<…>_fight_combo.aseprite (chỉ đọc) – xuất TỪNG LAYER từng frame bằng
    tools/art/export_fighter_layers.lua. Bảng KITS ánh xạ bộ phận → tên layer (đầu, cổ, thân, các layer cánh,
    các layer chân, mũ cao bồi của gà ác…) vì mỗi file đặt tên layer khác nhau (gà tre vàng dùng tên Việt:
    Dau, Bom_Co, Than, Canh, Chan_Truoc, Chan_Sau, Duoi).
    Kiểm tra: hợp các layer (trừ bóng) phải trùng khít alpha của sheet trận từng frame – lệch là dừng.
Đầu ra: game/art/gear/<kit>_<item>.png – cùng kích thước + bố cục ô với sheet của kit, shader rooster.gdshader
lấy mẫu bằng đúng UV.

Cách dựng:
  * Quyền sở hữu pixel: mỗi pixel thuộc layer trên cùng có màu (trừ bóng và các layer PHỦ: 06_Shader tô màu cả
    con khi gồng, 08_HitFlash chớp trắng khi trúng đòn – hai layer này không "sở hữu" pixel). Đồ gắn với bộ phận P
    chỉ được vẽ ở pixel trống hoặc pixel của layer KHÔNG cao hơn P → bị cánh / chân gần / hiệu ứng che đúng như lông.
  * Giáp: chỉ phủ pixel THÂN đang lộ, màu đổ bóng theo độ sáng ảnh gốc từng pixel, vân (nan tre đan, vảy đồng,
    lá thép tán đinh) tính trong toạ độ thân ước lượng từ CẢ layer thân – 1 px viền tối chỗ giáp gặp lông, mép sáng.
  * Cánh, mào: đổi chất liệu theo TỪNG PIXEL của các layer cánh / mào → khớp tuyệt đối, giữ nét lông gốc.
  * Mũ, nón, khăn trùm: pixel art vẽ bằng code trong toạ độ đầu tham chiếu (frame 1), đặt vào frame bằng phép
    biến đổi cứng khớp từ layer ĐẦU (tương quan FFT nhiều kênh sáng/tối, góc 0 được ưu tiên). Kích thước theo
    "scale" của kit (gà trụi lông vẽ ×1,75; gà chọi đầu nhỏ ×0,8) và hình học đầu đo từ frame 1 (mắt, gáy, mào).
  * Gà ác cao bồi (kit "ac", no_slots comb): KHÔNG dựng món ô Mào; món ô Đầu (và Nón bảo hiểm) KHÔNG đội chồng
    lên mũ cao bồi mà thành đồ trang trí gắn trên mũ – đai mũ, huy hiệu, nẹp vành, tai mèo, vỏ nhựa chóp mũ –
    dựng trên layer Hat tham chiếu, đặt theo phép biến đổi cứng khớp từ layer Hat (mũ nghiêng khi chào vẫn bám).
  * Khăn rằn: dải ca rô quấn ở chỗ cổ nối đầu của chính frame đó + nút + hai đuôi khăn bay ra sau.
  * Cựa / dao chân: trục cẳng chân từng layer chân (gối = chỗ chạm thân, bàn = điểm xa nhất), cựa mọc phía sau
    cẳng, cong lên, có đai buộc; chân xa bị thân/chân gần che đúng thứ tự. Gà chọi: chân đá (Leg_Front) mang dao.
  * Frame chớp trắng (art trắng ≥ 45 % hoặc layer 08_HitFlash phủ ≥ 45 %) → lớp trang bị cũng trắng.
Chất liệu (dải 5 tông: viền, tối, giữa, sáng, bóng): tre · sắt · đồng · thép · bạc · vàng · lụa · gió · mèo mun.
Mào cắt gọn dùng màu khoá magenta (255,0,255) để shader XOÁ phần mào gốc bị cắt.

Chạy: python tools/art/build_gear.py [kit ...] [món ...] [--poses] [--cache=THƯ_MỤC]
  (Pillow + numpy + scipy, cần Aseprite – biến môi trường ASEPRITE). --cache giữ ảnh layer đã xuất (xuất lại khi
  file .aseprite mới hơn). Không ghi tên kit → mọi kit trong KITS.
Sau đó: python tools/art/build_rooster_walk.py (bản nhỏ cho sân nhà) và godot --headless --path . --import.
Xem thêm game/battle/fighter_view.gd (GEAR_*), game/battle/rooster.gdshader (thứ tự vẽ lớp).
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
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ART = os.path.join(ROOT, "game", "art")
OUT = os.environ.get("GEAR_OUT", os.path.join(ART, "gear"))      # GEAR_OUT: thư mục ra khác (thử nghiệm)
ASEPRITE = os.environ.get("ASEPRITE", r"D:\aseprite\build\bin\aseprite.exe")
GAME_ART = os.environ.get("GAME_ART", r"D:\GameArt")
COLS = 12
# Cỡ ô của kit đang dựng (đặt lại theo <kit>.json trước khi dựng từng kit – mọi hàm dưới dùng W, H toàn cục).
W, H = 128, 112

# Cấu hình từng kit. Tên layer = đúng tên trong file .aseprite. eye = toạ độ mắt ở frame 1 (đo tay trên art;
# "white" = tự tìm pixel trắng của mắt). comb_dy: mào = pixel đầu cao hơn (mắt − comb_dy). head_keep: bán kính
# quanh mắt dùng để khớp tư thế đầu (bỏ mào/yếm rung lắc riêng); None = cả layer đầu. scale: tỉ lệ nét vẽ so với
# gà nòi gốc (mũ, cựa, quạt, khăn to/nhỏ theo). spur_frac: vị trí cựa dọc cẳng (0 = gối, 1 = bàn).
KITS = {
    "rooster": dict(src="rooster_fight_combo.aseprite", sheet="rooster_sheet.png", meta="rooster.json",
                    head="07_Head", neck=None, body="05_Body", wings=["08_Wing_Near", "02_Wing_Far"],
                    legs=["03_Leg_Far", "06_Leg_Near"], blade="06_Leg_Near", fan_wing="08_Wing_Near",
                    eye="white", comb_dy=3.5, head_keep=15, scale=1.0, spur_frac=0.62, folded=True),
    "noi": dict(src="rooster_new_fight_combo.aseprite", sheet="fighters/noi_sheet.png", meta="fighters/noi.json",
                head="Head", neck="Neck", body="Body", wings=["Wing_Near", "Wing_Far"],
                legs=["Leg_Far", "Leg_Near"], blade="Leg_Near", fan_wing="Wing_Near",
                eye=(83, 40), comb_dy=2.5, head_keep=13, scale=1.0, vest="visible"),
    "tre_vang": dict(src="ga_tre_duoi_dai_fight_v3_combo.aseprite", sheet="fighters/tre_vang_sheet.png",
                     meta="fighters/tre_vang.json", head="Dau", neck="Bom_Co", body="Than", wings=["Canh"],
                     legs=["Chan_Sau", "Chan_Truoc"], blade="Chan_Truoc", fan_wing="Canh",
                     eye=(137, 44), comb_dy=3.5, head_keep=13, scale=1.0, vest="visible",
                     front_dx=5, comb_dx=12),
    "dongtao": dict(src="dongtao_v2_fight_combo.aseprite", sheet="dongtao_sheet.png", meta="dongtao.json",
                    head="Head", neck="Neck", body="Body", wings=["Wing"], legs=["Right_leg", "Left_leg"],
                    blade="Left_leg", fan_wing="Wing", eye=(78, 54), comb_dy=2.5, head_keep=None, scale=1.0,
                    spur_len=1, vest="visible", outline_v=0.1),
    "choi": dict(src="ga_choi_fight_combo.aseprite", sheet="fighters/choi_sheet.png", meta="fighters/choi.json",
                 head="Head", neck="Neck", body="Body", wings=["Wing_Near", "Wing_Far"],
                 legs=["Leg_Far", "Leg_Near", "Leg_Front"], blade="Leg_Front", fan_wing="Wing_Near",
                 eye=(113, 56), comb_dy=2.0, head_keep=None, scale=0.8, vest="visible",
                 helm_scale=0.6, rim_dy=1, front_dx=3),
    "trui": dict(src="ga_trui_long_fight_combo.aseprite", sheet="fighters/trui_sheet.png", meta="fighters/trui.json",
                 head="Head", neck="Neck", body="Body", wings=["Wing_Near", "Wing_Far", "Wing_Front"],
                 legs=["Leg_Far", "Leg_Near"], blade="Leg_Near", fan_wing="Wing_Near",
                 eye=(75, 45), comb_dy=2.5, head_keep=None, scale=1.75, spur_frac=0.6, fan_scale=1.25, vest="visible"),
    "tre_trang": dict(src="ga_tre_trang_fight_combo.aseprite", sheet="fighters/tre_trang_sheet.png",
                      meta="fighters/tre_trang.json", head="Head", neck="Neck", body="Body",
                      wings=["Wing_Near", "Wing_Far"], legs=["Leg_Far", "Leg_Near"], blade="Leg_Near",
                      fan_wing="Wing_Near", eye=(80, 51), comb_dy=2.5, head_keep=None, scale=1.0, spur_frac=0.45,
                      shank_axis=True,
                      vest="visible"),
    # Gà ác đội mũ cao bồi: không có ô Mào; đồ ô Đầu gắn LÊN mũ (layer Hat). hat_geo: hình học mũ ở frame 1 –
    # chóp (x0, x1, đỉnh), hai hàng đai, hàng mặt vành.
    "ac": dict(src="ga_ac_fight_combo.aseprite", sheet="fighters/ac_sheet.png", meta="fighters/ac.json",
               head="Head", neck="Neck", body="Body", wings=["Wing_Near", "Wing_Far"], legs=["Leg_Far", "Leg_Near"],
               blade="Leg_Near", fan_wing="Wing_Near", eye=(81, 47), comb_dy=3.5, head_keep=None, scale=0.9,
               hat="Hat", no_slots=["comb"], vest="visible", bandana=True, outline_v=0.1,
               hat_geo=dict(crown_x=(75, 85), crown_top=36, band=(40, 41), brim=43)),
}
KIT_ORDER = ["rooster", "noi", "tre_vang", "dongtao", "choi", "trui", "tre_trang", "ac"]

SHADOW = "00_Shadow"
GHOSTS = ("01_Afterimage", "01_Aura_Afterimage")
OVERLAYS = ("06_Shader", "08_HitFlash")       # phủ màu lên cả con – không sở hữu pixel
FX = "09_FX"
HITFLASH = "08_HitFlash"

ERASE = (255, 0, 255)
# Dải màu chất liệu: [viền, tối, giữa, sáng, bóng]
O, D, M, L, HI = 0, 1, 2, 3, 4
RAMP = {
    "tre": [(56, 38, 16), (124, 94, 38), (178, 148, 66), (224, 198, 112), (248, 234, 172)],
    "sat": [(28, 30, 38), (70, 76, 90), (116, 124, 138), (168, 176, 188), (226, 232, 240)],
    "dong": [(56, 26, 12), (126, 68, 28), (186, 116, 50), (232, 166, 84), (255, 224, 150)],
    "thep": [(24, 30, 46), (68, 84, 112), (120, 140, 170), (182, 200, 224), (242, 248, 255)],
    "bac": [(42, 46, 60), (116, 124, 142), (176, 186, 202), (222, 228, 240), (255, 255, 255)],
    "vang": [(68, 38, 8), (156, 98, 16), (216, 158, 36), (250, 208, 74), (255, 246, 176)],
    "lua": [(58, 8, 22), (128, 18, 38), (196, 40, 54), (238, 98, 92), (255, 198, 154)],
    "gio": [(28, 66, 100), (66, 132, 174), (128, 194, 226), (196, 234, 248), (255, 255, 255)],
    "meo": [(12, 8, 20), (38, 26, 56), (70, 48, 102), (116, 84, 162), (190, 154, 236)],
    "do": [(64, 10, 16), (146, 22, 30), (206, 44, 44), (246, 98, 84), (255, 196, 176)],
    "go": [(46, 26, 12), (94, 56, 26), (140, 90, 46), (186, 132, 74), (222, 180, 122)],
    "nhua": [(72, 44, 8), (182, 122, 18), (236, 184, 38), (252, 222, 92), (255, 250, 206)],
    "kem": [(64, 52, 38), (168, 150, 120), (214, 200, 170), (240, 232, 210), (255, 252, 242)],
    "den": [(14, 12, 18), (30, 28, 36), (50, 46, 58), (82, 78, 92), (128, 124, 138)],
}
CORD = [(52, 10, 14), (120, 16, 24), (196, 36, 40), (236, 86, 76)]   # dây buộc đỏ


def col(mat, tone):
    return RAMP[mat][max(O, min(HI, tone))] + (255,)


def set_cell(w, h):
    global W, H
    W, H = int(w), int(h)


# ------------------------------------------------------------------ đọc dữ liệu

def read_layer_names(folder):
    names = []
    with open(os.path.join(folder, "layers.txt"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                names.append(parts[1])
    return names


def export_layers(kit, folder):
    src = os.path.join(GAME_ART, KITS[kit]["src"])
    if not os.path.exists(src):
        sys.exit("Không thấy file art gốc %s (đặt GAME_ART=...)" % src)
    stamp_file = os.path.join(folder, "layers.txt")
    if os.path.exists(stamp_file) and os.path.getmtime(stamp_file) >= os.path.getmtime(src):
        return read_layer_names(folder)            # bộ đệm còn mới
    os.makedirs(folder, exist_ok=True)
    subprocess.run([ASEPRITE, "-b", src, "--script-param", "out=" + folder,
                    "--script", os.path.join(HERE, "export_fighter_layers.lua")], check=True)
    return read_layer_names(folder)


def cell(arr, frame):
    x = ((frame - 1) % COLS) * W
    y = ((frame - 1) // COLS) * H
    return arr[y:y + H, x:x + W]


def luma(c):
    return (0.3 * c[:, :, 0] + 0.59 * c[:, :, 1] + 0.11 * c[:, :, 2]) / 255.0


def value(c):
    return c[:, :, :3].max(2) / 255.0


def hue_sat(c):
    rgb = c[:, :, :3].astype(np.float64) / 255.0
    mx = rgb.max(2)
    mn = rgb.min(2)
    d = mx - mn
    h = np.zeros_like(mx)
    nz = d > 1e-6
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    i = nz & (mx == r)
    h[i] = ((g - b)[i] / d[i]) % 6.0
    i = nz & (mx == g) & ~(mx == r)
    h[i] = (b - r)[i] / d[i] + 2.0
    i = nz & (mx == b) & ~(mx == r) & ~(mx == g)
    h[i] = (r - g)[i] / d[i] + 4.0
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    return h / 6.0, s


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def shift(m, dx, dy):
    out = np.zeros_like(m)
    ys = slice(max(dy, 0), H + min(dy, 0))
    yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0))
    xd = slice(max(-dx, 0), W + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def grow(m):
    g = m.copy()
    for dx, dy in N4:
        g |= shift(m, dx, dy)
    return g


def inner_edge(m):
    """Pixel của m có ít nhất một láng giềng 4 hướng không thuộc m."""
    e = np.zeros_like(m)
    for dx, dy in N4:
        e |= m & ~shift(m, dx, dy)
    return e


# ------------------------------------------------------------------ ước lượng tư thế (biến đổi cứng)

class Pose:
    """frame = R(ang)·(q − piv) + piv + t   (q: toạ độ tham chiếu frame 1)."""

    def __init__(self, ang, t, piv, score):
        self.ang, self.t, self.piv, self.score = ang, np.asarray(t, dtype=np.float64), np.asarray(piv), score

    def to_frame(self, qx, qy):
        c, s = math.cos(self.ang), math.sin(self.ang)
        dx, dy = qx - self.piv[0], qy - self.piv[1]
        return dx * c - dy * s + self.piv[0] + self.t[0], dx * s + dy * c + self.piv[1] + self.t[1]

    def to_ref(self, px, py):
        c, s = math.cos(-self.ang), math.sin(-self.ang)
        dx, dy = px - self.piv[0] - self.t[0], py - self.piv[1] - self.t[1]
        return dx * c - dy * s + self.piv[0], dx * s + dy * c + self.piv[1]

    def to_ref_arr(self, px, py):
        c, s = math.cos(-self.ang), math.sin(-self.ang)
        dx, dy = px - self.piv[0] - self.t[0], py - self.piv[1] - self.t[1]
        return dx * c - dy * s + self.piv[0], dx * s + dy * c + self.piv[1]

    def vec(self, vx, vy):
        c, s = math.cos(self.ang), math.sin(self.ang)
        return np.array([vx * c - vy * s, vx * s + vy * c])


def features(rgba, keep=None):
    a = rgba[:, :, 3] > 0
    if keep is not None:
        a &= keep
    v = value(rgba)
    return np.stack([a & (v < 0.3), a & (v >= 0.3) & (v < 0.65), a & (v >= 0.65)]).astype(np.float64)


class Matcher:
    def __init__(self, ref_feat):
        self.ref = ref_feat
        ys, xs = np.nonzero(ref_feat.sum(0))
        self.piv = np.array([xs.mean(), ys.mean()]) if len(xs) else np.array([W / 2, H / 2])
        self.n = max(len(xs), 1)
        self.box = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else (0, 0, 1, 1)
        self._tpl = {}

    def template(self, ang):
        key = round(ang, 5)
        if key in self._tpl:
            return self._tpl[key]
        x0, y0, x1, y1 = self.box
        corners = np.array([[x0, y0], [x1, y0], [x0, y1], [x1, y1]], dtype=np.float64) - self.piv
        c, s = math.cos(ang), math.sin(ang)
        rc = np.stack([corners[:, 0] * c - corners[:, 1] * s, corners[:, 0] * s + corners[:, 1] * c], 1) + self.piv
        ox, oy = int(math.floor(rc[:, 0].min())) - 1, int(math.floor(rc[:, 1].min())) - 1
        ex, ey = int(math.ceil(rc[:, 0].max())) + 2, int(math.ceil(rc[:, 1].max())) + 2
        gx, gy = np.meshgrid(np.arange(ox, ex), np.arange(oy, ey))
        dx, dy = gx - self.piv[0], gy - self.piv[1]
        qx = np.rint(dx * c + dy * s + self.piv[0]).astype(int)
        qy = np.rint(-dx * s + dy * c + self.piv[1]).astype(int)
        ok = (qx >= 0) & (qx < W) & (qy >= 0) & (qy < H)
        tpl = np.zeros((3, ey - oy, ex - ox))
        tpl[:, ok] = self.ref[:, qy[ok], qx[ok]]
        canvas = np.zeros((3, H * 2, W * 2))
        hh, ww = min(tpl.shape[1], H * 2), min(tpl.shape[2], W * 2)
        canvas[:, :hh, :ww] = tpl[:, :hh, :ww]
        G = np.fft.rfft2(canvas, axes=(1, 2))
        self._tpl[key] = (G, np.array([ox, oy], dtype=np.float64))
        return self._tpl[key]

    def match(self, frame_feat, angles):
        F = np.fft.rfft2(np.pad(frame_feat, ((0, 0), (0, H), (0, W))), axes=(1, 2))
        best = None
        for ang in angles:
            G, o = self.template(ang)
            corr = np.fft.irfft2((F * np.conj(G)).sum(0), s=(H * 2, W * 2))
            dy, dx = np.unravel_index(np.argmax(corr), corr.shape)
            val = corr[dy, dx] / self.n
            if dy >= H:
                dy -= H * 2
            if dx >= W:
                dx -= W * 2
            # Điểm tham chiếu q → (R(q − piv) + piv) − o + d
            t = np.array([dx, dy], dtype=np.float64) - o
            if best is None or val > best[0] + 1e-9:
                best = (val, ang, t)
        return best

    def fit(self, frame_feat):
        if frame_feat.sum() < self.n * 0.25:
            return None
        coarse = self.match(frame_feat, [math.radians(a) for a in range(-180, 180, 12)])
        fine = self.match(frame_feat, [coarse[1] + math.radians(d) for d in (-8, -4, 4, 8)])
        best = fine if fine[0] > coarse[0] else coarse
        finer = self.match(frame_feat, [best[1] + math.radians(d) for d in (-2, 2)])
        if finer[0] > best[0]:
            best = finer
        zero = self.match(frame_feat, [0.0])
        if zero[0] >= best[0] - 0.04:
            best = zero
        ang = best[1]
        if abs(ang) < 1e-9:
            ang = 0.0
        return Pose(ang, best[2], self.piv, best[0])


# ------------------------------------------------------------------ dữ liệu kit

class Frame:
    pass


class Kit:
    def __init__(self, name, layer_dir):
        self.name = name
        self.cfg = KITS[name]
        self.s = float(self.cfg.get("scale", 1.0))
        # Ngưỡng "nét viền": pixel tối hơn coi là viền art (gà lông đen – Đông Tảo v2, gà ác – hạ ngưỡng, không thì
        # cả mảng lông đen bị coi là viền, giáp/cánh không phủ được).
        self.dark_v = float(self.cfg.get("outline_v", 0.16))
        with open(os.path.join(ART, self.cfg["meta"]), encoding="utf-8") as f:
            self.meta = json.load(f)
        cw, ch = self.meta.get("cell", [128, 112])
        set_cell(cw, ch)
        self.W, self.H = W, H
        self.sheet = np.array(Image.open(os.path.join(ART, self.cfg["sheet"])).convert("RGBA")).astype(np.int32)
        self.count = int(self.meta["count"])
        self.layer_names = export_layers(name, layer_dir)
        self.rank = {n: i for i, n in enumerate(self.layer_names)}
        need = [self.cfg["head"], self.cfg["body"]] + list(self.cfg["wings"]) + list(self.cfg["legs"])
        need += [self.cfg[k] for k in ("neck", "hat") if self.cfg.get(k)]
        for n in need:
            if n not in self.rank:
                sys.exit("%s: thiếu layer %s" % (name, n))
        self.wings = [n for n in self.cfg["wings"]]
        self.legs = [n for n in self.cfg["legs"]]
        self.ghost_ranks = {self.rank[n] for n in GHOSTS if n in self.rank}
        keep_layers = set(need) | {self.cfg["fan_wing"], self.cfg["blade"]}
        self.frames = []
        for f in range(1, self.count + 1):
            fr = Frame()
            fr.index = f
            fr.c = cell(self.sheet, f)
            fr.layers = {}
            owner = np.full((H, W), -1, dtype=np.int32)
            union = np.zeros((H, W), dtype=bool)
            flash_px = 0
            for i, n in enumerate(self.layer_names):
                if n == SHADOW:
                    continue
                img = np.array(Image.open(os.path.join(layer_dir, "L%02d_%03d.png" % (i + 1, f))).convert("RGBA"))
                if img.shape[0] != H or img.shape[1] != W:
                    sys.exit("%s: canvas art %dx%d khác ô sheet %dx%d" % (name, img.shape[1], img.shape[0], W, H))
                if n in keep_layers:
                    fr.layers[n] = img                 # chỉ giữ layer bộ phận cần dùng (đỡ tốn RAM)
                a = img[:, :, 3] > 0
                union |= a
                if n == HITFLASH:
                    flash_px = int(a.sum())
                if n in OVERLAYS:
                    continue
                owner[a] = i
            vis = fr.c[:, :, 3] > 0
            bad = int((union ^ vis).sum())
            if bad > 0:
                sys.exit("%s frame %d: layer art không khớp sheet (%d px) – xuất lại sheet trước." % (name, f, bad))
            fr.owner = owner
            fr.vis = vis
            white = vis & (fr.c[:, :, 0] > 240) & (fr.c[:, :, 1] > 240) & (fr.c[:, :, 2] > 240)
            nvis = int(vis.sum())
            fr.flash = nvis > 0 and (white.sum() > 0.45 * nvis or flash_px > 0.45 * nvis)
            self.frames.append(fr)
        self._reference()
        self._poses()
        print("%s: %d frames, ô %dx%d, layers %s" % (name, self.count, W, H, self.layer_names))

    # -------- tiện ích
    def layer(self, part):
        """part: khoá bộ phận ("head", "neck", "body", "hat") hoặc tên layer."""
        if part in ("head", "neck", "body", "hat"):
            return self.cfg.get(part)
        return part

    def alpha(self, fr, part):
        n = self.layer(part)
        if n is None or n not in fr.layers:
            return np.zeros((H, W), dtype=bool)
        return fr.layers[n][:, :, 3] > 0

    def owned(self, fr, part):
        n = self.layer(part)
        if n is None:
            return np.zeros((H, W), dtype=bool)
        return fr.owner == self.rank[n]

    def allowed(self, fr, part):
        """Pixel đồ gắn với `part` được phép hiện: trống, hoặc layer trên cùng không cao hơn part."""
        r = self.rank[self.layer(part)]
        m = (fr.owner < 0) | (fr.owner <= r)
        for g in self.ghost_ranks:
            m |= fr.owner == g
        return m

    def px(self, n):
        """Số pixel art theo tỉ lệ kit (tối thiểu 1)."""
        return max(1, int(round(n * self.s)))

    def hp(self, n):
        """Chiều cao mũ / nón theo tỉ lệ đầu (gà chọi đầu nhỏ, dẹt → mũ thấp, không thành chóp nón)."""
        return max(2, int(round(n * float(self.cfg.get("helm_scale", self.s)))))

    # -------- hình học tham chiếu (frame 1)
    def _reference(self):
        fr = self.frames[0]
        head = fr.layers[self.cfg["head"]]
        ha = head[:, :, 3] > 0
        if self.cfg["eye"] == "white":
            white = ha & (head[:, :, 0] > 240) & (head[:, :, 1] > 240) & (head[:, :, 2] > 240)
            ey, ex = np.nonzero(white)
            self.eye = (int(round(ex.mean())), int(round(ey.mean())))
        else:
            self.eye = tuple(self.cfg["eye"])
        ex, ey = self.eye
        self.head_ref = ha
        hy, hx = np.nonzero(ha)
        self.head_box = (hx.min(), hy.min(), hx.max(), hy.max())
        self.comb_limit = ey - float(self.cfg.get("comb_dy", 3.5))
        self.rim_y = ey - int(self.cfg.get("rim_dy", self.px(2)))
        rows = [y for y in range(self.rim_y - self.px(3), self.rim_y + 1)]
        lefts = [np.nonzero(ha[y])[0].min() for y in rows if ha[y].any()]
        self.skull_back = int(min(lefts))
        self.skull_front = ex + int(self.cfg.get("front_dx", self.px(2)))
        ys = np.nonzero(ha.any(1))[0]
        self.comb_top = int(ys.min())
        body = self.alpha(fr, "body")
        by, bx = np.nonzero(body)
        self.body_box = (bx.min(), by.min(), bx.max(), by.max())
        # Dáng áo giáp tham chiếu: thân frame 1 co vào 1 px, cắt bởi một elip – mép dưới là cung tròn gọn (giáp ôm
        # ngực/lưng như tấm áo) thay vì răng cưa theo rìa lông bụng/đùi.
        bx0, by0, bx1, by1 = self.body_box
        bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
        gy, gx = np.mgrid[0:H, 0:W]
        cx = (bx0 + bx1) / 2.0 + 0.08 * bw
        cy = by0 + 0.22 * bh
        if self.cfg.get("vest") == "visible":
            # Bộ gà mới: cánh / cổ che gần hết nửa trên thân → tâm áo giáp đặt ở trọng tâm phần thân ĐANG LỘ (ngực,
            # bụng dưới cánh) để giáp thấy được, không nằm khuất sau cánh.
            vy_, vx_ = np.nonzero(self.owned(fr, "body"))
            cx = 0.5 * cx + 0.5 * (vx_.mean() + 0.08 * bw)
            cy = 0.35 * cy + 0.65 * vy_.mean()
        ell = ((gx - cx) / (0.6 * bw)) ** 2 + ((gy - cy) / (0.58 * bh)) ** 2 <= 1.0
        self.vest_ref = ndimage.binary_erosion(body) & ell
        vy = np.nonzero(self.vest_ref.any(1))[0]
        self.vest_low = vy.min() + 0.62 * (vy.max() - vy.min())
        reg = self.vest_ref & self.owned(fr, "body") & ~folded_wing(self, fr) & (value(fr.c) > self.dark_v)
        lum0 = luma(fr.c)
        ws = ndimage.gaussian_filter(reg.astype(np.float64), 1.6)
        sm = ndimage.gaussian_filter(np.where(reg, lum0, 0.0), 1.6) / np.maximum(ws, 1e-6)
        self.q_body_smooth = np.quantile(sm[reg], [0.3, 0.7])
        # Ngưỡng tông (độ sáng ảnh gốc) cho giáp / cánh / mào từ frame tham chiếu.
        c = fr.c
        lum = luma(c)
        v = value(c)
        self.q_body = np.quantile(lum[self.owned(fr, "body") & ~folded_wing(self, fr) & (v > self.dark_v)], [0.33, 0.72])
        wing = wing_region(self, fr) & (v > self.dark_v)
        if not wing.any():
            wing = None
            for f2 in self.frames:
                w2 = wing_region(self, f2) & (value(f2.c) > self.dark_v)
                if w2.sum() > 20:
                    wing = (w2, f2)
                    break
            self.q_wing = np.quantile(luma(wing[1].c)[wing[0]], [0.3, 0.65, 0.9])
        else:
            self.q_wing = np.quantile(lum[wing], [0.3, 0.65, 0.9])
        comb = self.comb_mask(fr, ref=True)
        self.q_comb = np.quantile(lum[comb & (v > 0.2)], [0.3, 0.7]) if (comb & (v > 0.2)).any() else np.array([0.3, 0.6])
        if self.cfg.get("hat"):
            self.hat_ref = fr.layers[self.cfg["hat"]].copy()

    def _poses(self):
        ex, ey = self.eye
        ref = self.frames[0]
        head = ref.layers[self.cfg["head"]]
        keep = None
        if self.cfg.get("head_keep"):
            gy, gx = np.mgrid[0:H, 0:W]
            keep = (gx - ex) ** 2 + (gy - ey) ** 2 <= float(self.cfg["head_keep"]) ** 2
        self.keep_head = keep
        hm = Matcher(features(head, keep))
        bm = Matcher(features(ref.layers[self.cfg["body"]]))
        tm = Matcher(features(ref.layers[self.cfg["hat"]])) if self.cfg.get("hat") else None
        for fr in self.frames:
            fr.head = hm.fit(features(fr.layers[self.cfg["head"]]))
            if fr.head is not None and fr.head.score < 0.5:
                fr.head = None          # đầu bị vẽ lại hoàn toàn (xoay lốc, nhoè) – không đoán bừa, bỏ đồ trên đầu frame đó
            fr.body = bm.fit(features(fr.layers[self.cfg["body"]]))
            fr.hat = None
            if tm is not None:
                fr.hat = tm.fit(features(fr.layers[self.cfg["hat"]]))
                if fr.hat is not None and fr.hat.score < 0.5:
                    fr.hat = None

    # -------- mào trong một frame
    def comb_mask(self, fr, ref=False):
        head = fr.layers[self.cfg["head"]]
        ha = (head[:, :, 3] > 0) & (fr.owner == self.rank[self.cfg["head"]])
        pose = None if ref else fr.head
        if not ref and pose is None:
            return np.zeros((H, W), dtype=bool)
        ys, xs = np.nonzero(ha)
        if ref:
            qx, qy = xs.astype(np.float64), ys.astype(np.float64)
        else:
            qx, qy = pose.to_ref_arr(xs.astype(np.float64), ys.astype(np.float64))
        ex, ey = self.eye
        h, s = hue_sat(head)
        v = value(head)
        reddish = ((h < 0.06) | (h > 0.92)) & (s > 0.3)
        dark = v < 0.3
        sel = (qy < self.comb_limit) & (qx < ex + int(self.cfg.get("comb_dx", self.px(6))))
        m = np.zeros((H, W), dtype=bool)
        m[ys[sel], xs[sel]] = True
        m &= reddish | dark
        # Chỉ giữ phần dính với pixel đỏ (bỏ nét mày / kính tối rời).
        red = m & reddish
        lab, n = ndimage.label(m, structure=np.ones((3, 3)))
        keep = np.unique(lab[red])
        m = np.isin(lab, keep[keep > 0])
        return m


# ------------------------------------------------------------------ vẽ

def blank():
    return np.zeros((H, W, 4), dtype=np.int32)


def outline(layer, mat, where=None, allow=None):
    """Viền 1 px màu tối của chất liệu quanh các pixel đã vẽ (không đè pixel đã có)."""
    a = layer[:, :, 3] > 0
    e = grow(a) & ~a
    if where is not None:
        e &= where
    if allow is not None:
        e &= allow
    layer[e] = col(mat, O)


def stamp(layer, design, pose, allow):
    """Đặt thiết kế (toạ độ tham chiếu) vào frame bằng ánh xạ ngược, lấy mẫu gần nhất; chỉ vẽ chỗ `allow`."""
    if pose is None or not design:
        return
    pts = np.array(list(design.keys()), dtype=np.float64)
    fx, fy = pose.to_frame(pts[:, 0], pts[:, 1])
    x0, x1 = int(math.floor(fx.min())) - 2, int(math.ceil(fx.max())) + 2
    y0, y1 = int(math.floor(fy.min())) - 2, int(math.ceil(fy.max())) + 2
    for py in range(max(0, y0), min(H, y1 + 1)):
        for px in range(max(0, x0), min(W, x1 + 1)):
            if not allow[py, px]:
                continue
            qx, qy = pose.to_ref(px, py)
            key = (int(round(qx)), int(round(qy)))
            if key in design:
                layer[py, px] = design[key]


def to_design(lay):
    ys, xs = np.nonzero(lay[:, :, 3])
    return {(int(x), int(y)): tuple(int(v) for v in lay[y, x]) for y, x in zip(ys, xs)}


def tone3(lum, q):
    return np.where(lum < q[0], D, np.where(lum < q[1], M, L))


def put(lay, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        lay[y, x] = c


# ------------------------------------------------------------------ ô Đầu: mũ / nón / khăn trùm (thiết kế tham chiếu)

def dome_mask(kit, top, pad_back=0, pad_front=0, bottom=None):
    bottom = kit.rim_y if bottom is None else bottom
    x0 = kit.skull_back - pad_back
    x1 = kit.skull_front + pad_front
    cx = (x0 + x1) / 2.0
    rx = (x1 - x0) / 2.0 + 0.5
    ry = bottom - top + 1.0
    gy, gx = np.mgrid[0:H, 0:W]
    m = (((gx - cx) / rx) ** 2 + ((gy - (bottom + 0.5)) / ry) ** 2 <= 1.0) & (gy <= bottom) & (gy >= top)
    return m, (cx, rx, top, bottom)


def shade_dome(lay, m, geo, mat, rim=True, n_hi=3):
    cx, rx, top, bottom = geo
    ry = bottom - top + 1.0
    lx, ly = 0.45, -0.89
    ys, xs = np.nonzero(m)
    nx = (xs - cx) / rx
    ny = (ys - (bottom + 0.5)) / ry
    d = nx * lx + ny * ly
    tone = np.where(d > 0.62, L, np.where(d > 0.15, M, D))
    for x, y, t in zip(xs, ys, tone):
        lay[y, x] = col(mat, int(t))
    # Bóng sáng: vài pixel gần đỉnh phía trước.
    order = np.argsort(-d)
    for i in order[:n_hi]:
        lay[ys[i], xs[i]] = col(mat, HI)
    if rim:
        for x in np.nonzero(m[bottom])[0]:
            lay[bottom, x] = col(mat, D)


def finish_head(kit, lay, mat):
    """Viền ngoài (không viền xuống mặt dưới vành mũ)."""
    rim = kit.rim_y
    gy = np.mgrid[0:H, 0:W][0]
    outline(lay, mat, where=gy <= rim)
    xs = np.nonzero(lay[rim, :, 3] > 0)[0]
    if len(xs):
        lay[rim, xs.min()] = col(mat, O)
        lay[rim, xs.max()] = col(mat, O)
    return lay


def design_mu_dong(kit):
    lay = blank()
    m, geo = dome_mask(kit, kit.rim_y - kit.hp(6), pad_back=1)
    shade_dome(lay, m, geo, "dong", n_hi=kit.px(3))
    cx, rx, top, bottom = geo
    # Đai đồng sáng ngay trên vành + đinh tán.
    for yy in range(bottom - kit.px(1), bottom):
        for x in np.nonzero(m[yy])[0]:
            lay[yy, x] = col("dong", L if (x - int(cx)) % kit.px(3) else HI)
    # Núm chóp.
    kx = int(round(cx - 1))
    for dy in range(1, kit.px(2) + 1):
        t = M if dy == 1 else L
        for w in range(kit.px(2)):
            put(lay, kx + w, top - dy, col("dong", t - (1 if w else 0)))
    finish_head(kit, lay, "dong")
    return to_design(lay)


def design_mu_thep(kit):
    lay = blank()
    m, geo = dome_mask(kit, kit.rim_y - kit.hp(7), pad_back=1)
    shade_dome(lay, m, geo, "thep", n_hi=kit.px(3))
    cx, rx, top, bottom = geo
    # Sống mũ: dải sáng giữa từ chóp xuống trán.
    for y in range(top, bottom - 1):
        x = int(round(cx + (bottom - y) * 0.15))
        if m[y, x]:
            lay[y, x] = col("thep", HI if y < top + kit.px(3) else L)
            if m[y, x - 1]:
                lay[y, x - 1] = col("thep", D)
    # Đinh tán trên vành.
    for x in np.nonzero(m[bottom])[0]:
        if (x - int(cx)) % kit.px(3) == 0:
            lay[bottom, x] = col("thep", HI)
    # Che gáy: lá thép xếp bậc phía sau.
    x0 = kit.skull_back - 1
    n, wd = kit.px(3), kit.px(4)
    for k in range(n):
        y = bottom + 1 + k
        for x in range(x0 - k, x0 + wd - k):
            lay[y, x] = col("thep", L if x == x0 - k else (M if k < n - 1 else D))
    finish_head(kit, lay, "thep")
    # Viền dưới của che gáy.
    a = lay[:, :, 3] > 0
    e = grow(a) & ~a
    gy, gx = np.mgrid[0:H, 0:W]
    e &= (gy > bottom) & (gx < x0 + wd + 1)
    lay[e] = col("thep", O)
    return to_design(lay)


def design_non_bao_hiem(kit):
    """Nón bảo hiểm nửa đầu: vỏ vàng bóng, sọc đỏ, kính chắn khói nhỏ phía trước, quai đen + khoá."""
    lay = blank()
    m, geo = dome_mask(kit, kit.rim_y - kit.hp(6), pad_back=1, pad_front=1)
    shade_dome(lay, m, geo, "nhua", n_hi=kit.px(3))
    cx, rx, top, bottom = geo
    sw = kit.px(2)
    for y in range(top, bottom):
        for k in range(sw):
            x = int(round(cx)) - sw // 2 + k
            if m[y, x]:
                lay[y, x] = col("do", L if (k == sw - 1 and y < top + 3) else M)
    for x in np.nonzero(m[bottom])[0]:
        lay[bottom, x] = (40, 34, 42, 255)
    finish_head(kit, lay, "nhua")
    # Kính chắn gió (khói xanh) chìa ra trước trán.
    x_front = int(np.nonzero(m[bottom])[0].max())
    vl = kit.px(3)
    for k, x in enumerate(range(x_front + 1, x_front + 1 + vl)):
        lay[bottom, x] = (70, 120, 160, 255)
        if k < vl - 1:
            lay[bottom - 1, x] = (150, 202, 232, 255)
    lay[bottom + 1, x_front + 1:x_front + 1 + vl] = (24, 18, 28, 255)
    lay[bottom - 1, x_front + vl] = (24, 18, 28, 255)
    lay[bottom - 2, x_front + 1:x_front + vl] = (24, 18, 28, 255)
    # Quai cài dưới cằm (sau mắt) + khoá bạc.
    ex, ey = kit.eye
    qx = ex - kit.px(3)
    for y in range(bottom + 1, ey + kit.px(6)):
        lay[y, qx] = (30, 26, 34, 255)
    lay[ey + kit.px(4), qx] = (210, 214, 224, 255)
    return to_design(lay)


def design_khan_meo(kit):
    """Khăn trùm Mèo Mun: mũ trùm đen tím phủ kín mào, hai tai mèo, vạt sau gáy."""
    lay = blank()
    top = kit.comb_top - 1
    m, geo = dome_mask(kit, top, pad_back=1, pad_front=0)
    comb = kit.comb_mask(kit.frames[0], ref=True)
    gy, gx = np.mgrid[0:H, 0:W]
    m |= grow(grow(comb)) & (gy <= kit.rim_y) & (gx <= kit.skull_front)
    m = ndimage.binary_closing(m, structure=np.ones((3, 3)), iterations=1) | m
    m = ndimage.binary_fill_holes(m)
    cx, rx, _, bottom = geo
    ex, ey = kit.eye
    # Vạt khăn sau gáy (chỉ phía sau, không che má/mắt), mép dưới vát.
    for y in range(bottom + 1, bottom + 1 + kit.px(4)):
        k = y - bottom
        x0 = kit.skull_back - 1 - k // 2
        for x in range(x0, min(ex - kit.px(4), kit.skull_back + kit.px(6) - k)):
            m[y, x] = True
    ys, xs = np.nonzero(m)
    ytop = ys.min()
    for x, y in zip(xs, ys):
        v = (y - ytop) / max(bottom - ytop, 1)
        u = (x - cx) / max(rx, 1.0)
        t = L if (v < 0.3 and u > -0.2) else (M if v < 0.75 else D)
        lay[y, x] = col("meo", t)
    # Tai mèo.
    eh = kit.px(4)
    for ear_x in (cx - rx * 0.45, cx + rx * 0.35):
        ex0 = int(round(ear_x))
        base = int(np.nonzero(m[:, ex0])[0].min()) if m[:, ex0].any() else ytop
        for k in range(eh):
            half = int(round((eh - 1 - k) * 0.6))
            for w in range(-half, half + 1):
                put(lay, ex0 + w, base - k, col("meo", M if k > 0 else D))
        for k in range(1, eh - 1):
            put(lay, ex0, base - k, (236, 140, 170, 255) if k < eh // 2 + 1 else (250, 176, 196, 255))
        put(lay, ex0, base - eh + 1, col("meo", L))
    # Mắt mèo thêu (vàng) trên trán khăn.
    lay[bottom - kit.px(2), int(cx) + 1] = (250, 220, 90, 255)
    lay[bottom - kit.px(2), int(cx) + 1 + kit.px(2)] = (250, 220, 90, 255)
    a = lay[:, :, 3] > 0
    e = grow(a) & ~a
    lay[e] = col("meo", O)
    return to_design(lay)


# ------------------------------------------------------------------ gà ác: đồ ô Đầu gắn LÊN mũ cao bồi

def hat_parts(kit):
    """Mặt nạ tham chiếu của mũ (frame 1): chóp, đai, mặt vành (gồm hai mép vểnh), + tông theo độ sáng gốc."""
    hat = kit.hat_ref
    a = hat[:, :, 3] > 0
    g = kit.cfg["hat_geo"]
    cx0, cx1 = g["crown_x"]
    b0, b1 = g["band"]
    gy, gx = np.mgrid[0:H, 0:W]
    v = value(hat)
    lum = luma(hat)
    in_crown_x = (gx >= cx0) & (gx <= cx1)
    crown = a & in_crown_x & (gy >= g["crown_top"]) & (gy < b0)
    band = a & (gx > cx0) & (gx < cx1) & (gy >= b0) & (gy <= b1)
    brim = a & ~crown & ~band & (gy <= g["brim"]) & ~((gy < b0) & in_crown_x)
    q = np.quantile(lum[a & (v > 0.2)], [0.35, 0.7])
    return a, crown, band, brim, v, lum, q


def recolor(lay, mask, mat, v, lum, q, dark_to_outline=True):
    ys, xs = np.nonzero(mask)
    t = tone3(lum, q)
    for x, y in zip(xs, ys):
        if v[y, x] < 0.22:
            lay[y, x] = col(mat, O) if dark_to_outline else col(mat, D)
        else:
            lay[y, x] = col(mat, int(t[y, x]))


def hat_band(kit, lay, mat, rivet=0, light=L):
    g = kit.cfg["hat_geo"]
    cx0, cx1 = g["crown_x"]
    b0, b1 = g["band"]
    for y in range(b0, b1 + 1):
        for x in range(cx0 + 1, cx1):
            t = light if y == b0 else M
            if rivet and (x - cx0) % rivet == 0:
                t = HI if y == b0 else D
            lay[y, x] = col(mat, t)
    lay[b0:b1 + 1, cx0] = col(mat, O)
    lay[b0:b1 + 1, cx1] = col(mat, O)


def hat_tips(kit, lay, mat, brim, v, lum, q, rows_up_to=None):
    """Mép vành vểnh hai bên (phần vành cao hơn mặt vành) – bọc chất liệu."""
    g = kit.cfg["hat_geo"]
    gy = np.mgrid[0:H, 0:W][0]
    tips = brim & (gy < (g["brim"] if rows_up_to is None else rows_up_to))
    recolor(lay, tips, mat, v, lum, q)


def design_hat_mao_sat(kit):
    """Mào sắt → đai sắt tán đinh quanh chóp mũ + bịt sắt hai mép vành."""
    lay = blank()
    a, crown, band, brim, v, lum, q = hat_parts(kit)
    hat_band(kit, lay, "sat", rivet=2)
    hat_tips(kit, lay, "sat", brim, v, lum, q)
    return to_design(lay)


def design_hat_mu_dong(kit):
    """Mũ đồng → đai đồng + nẹp đồng trên mặt vành + huy hiệu sao đồng trước chóp."""
    lay = blank()
    a, crown, band, brim, v, lum, q = hat_parts(kit)
    recolor(lay, brim, "dong", v, lum, q)
    hat_band(kit, lay, "dong", rivet=3, light=L)
    g = kit.cfg["hat_geo"]
    bx, by = g["crown_x"][1] - 2, g["band"][0] - 1
    for dx, dy, t in ((0, -1, L), (-1, 0, L), (0, 0, HI), (1, 0, M), (0, 1, M)):
        lay[by + dy, bx + dx] = col("vang", t)
    return to_design(lay)


def design_hat_mu_thep(kit):
    """Mũ thép → vành bọc thép (mặt vành + mép vểnh), đai thép tán đinh, nẹp thép sống chóp."""
    lay = blank()
    a, crown, band, brim, v, lum, q = hat_parts(kit)
    recolor(lay, brim, "thep", v, lum, q)
    g = kit.cfg["hat_geo"]
    gy = np.mgrid[0:H, 0:W][0]
    lay[brim & (gy == g["brim"]) & (v >= 0.22)] = col("thep", L)
    # Đinh tán trên mặt vành.
    xs = np.nonzero((brim & (gy == g["brim"]) & (v >= 0.22))[g["brim"]])[0]
    for x in xs[1:-1:3]:
        lay[g["brim"], x] = col("thep", HI)
    hat_band(kit, lay, "thep", rivet=2)
    # Nẹp sống chóp: hàng trên cùng của chóp.
    top = g["crown_top"] + 1
    cxs = np.nonzero(crown[top])[0]
    for x in cxs:
        if v[top, x] >= 0.22:
            lay[top, x] = col("thep", HI if x == cxs.max() - 2 else L)
    return to_design(lay)


def design_hat_khan_meo(kit):
    """Khăn Mèo Mun → dải khăn đen tím quấn chóp mũ, mắt mèo thêu vàng, hai tai mèo nhô trên chóp."""
    lay = blank()
    a, crown, band, brim, v, lum, q = hat_parts(kit)
    g = kit.cfg["hat_geo"]
    cx0, cx1 = g["crown_x"]
    hat_band(kit, lay, "meo", light=M)
    b0 = g["band"][0]
    lay[b0, cx1 - 3] = (250, 220, 90, 255)
    lay[b0, cx1 - 1] = (250, 220, 90, 255)
    top = g["crown_top"]
    for ear_x in (cx0 + 2, cx1 - 2):
        for k, half in enumerate((1, 1, 0)):
            for w in range(-half, half + 1):
                lay[top - k, ear_x + w] = col("meo", M if k else D)
        lay[top - 1, ear_x] = (236, 140, 170, 255)
        lay[top - 2, ear_x] = col("meo", L)
    lay2 = lay.copy()
    a2 = lay2[:, :, 3] > 0
    gy = np.mgrid[0:H, 0:W][0]
    e = grow(a2) & ~a2 & (gy < top)          # viền tai (phần nhô trên mũ)
    lay[e] = col("meo", O)
    return to_design(lay)


def design_hat_non_bao_hiem(kit):
    """Nón bảo hiểm → chóp mũ bọc vỏ nhựa vàng bóng, sọc đỏ giữa, đai đen, quai cài cằm – vẫn dáng mũ cao bồi."""
    lay = blank()
    a, crown, band, brim, v, lum, q = hat_parts(kit)
    recolor(lay, crown, "nhua", v, lum, q)
    g = kit.cfg["hat_geo"]
    cx0, cx1 = g["crown_x"]
    mid = (cx0 + cx1) // 2 + 1
    gy = np.mgrid[0:H, 0:W][0]
    for x in (mid, mid + 1):
        ys = np.nonzero(crown[:, x] & (v[:, x] >= 0.22))[0]
        for y in ys:
            lay[y, x] = col("do", L if x == mid + 1 else M)
    # Bóng sáng phía trước chóp.
    top = g["crown_top"] + 1
    lay[top, cx1 - 2] = col("nhua", HI)
    lay[top + 1, cx1 - 1] = col("nhua", HI)
    hat_band(kit, lay, "den", light=M)
    # Quai cài cằm sau mắt + khoá bạc.
    ex, ey = kit.eye
    qx = ex - 3
    for y in range(g["brim"] + 3, ey + 4):
        lay[y, qx] = (30, 26, 34, 255)
    lay[ey + 2, qx] = (210, 214, 224, 255)
    return to_design(lay)


def design_bandana(kit):
    """Khăn rằn kiểu cao bồi (gà ác): dải ca rô đen trắng quấn dưới cằm, vạt tam giác rủ trước cổ họng, nút + hai
    đuôi ngắn sau gáy. Vẽ trong toạ độ đầu tham chiếu, đặt theo tư thế đầu."""
    lay = blank()
    ex, ey = kit.eye
    head = kit.head_ref
    hy = np.nonzero(head.any(1))[0]
    y0 = int(min(hy.max() - 1, ey + 7))                 # mép trên dải khăn: ngay dưới cằm
    xs_row = np.nonzero(head[y0])[0]
    xb = int(xs_row.min()) if len(xs_row) else ex - 7     # gáy
    xf = ex + 5                                          # cổ họng
    light, dark = (238, 232, 214, 255), (40, 36, 46, 255)

    def check(x, y):
        return light if ((x // 2) + (y // 2)) % 2 == 0 else dark

    for y in (y0, y0 + 1):
        for x in range(xb, xf + 1):
            lay[y, x] = check(x, y)
    # Vạt tam giác trước cổ.
    tip_x = ex + 1
    for k, half in enumerate((4, 3, 2, 1, 0)):
        y = y0 + 2 + k
        for x in range(tip_x - half, tip_x + half + 1):
            lay[y, x] = check(x, y)
    # Nút + hai đuôi ngắn sau gáy.
    for dx, dy in ((-1, 0), (-1, 1), (-2, 0)):
        lay[y0 + dy, xb + dx] = (36, 32, 40, 255)
    for k in range(1, 4):
        lay[y0 + k, xb - 2 - k] = light if k % 2 else dark
        lay[y0 + 1 + k, xb - 1 - k] = dark if k % 2 else light
    a = lay[:, :, 3] > 0
    e = grow(a) & ~a
    lay[e] = (20, 16, 24, 255)
    return to_design(lay)


# ------------------------------------------------------------------ dựng từng món theo frame

def render_head_stamp(kit, fr, layer, design, part="head"):
    pose = fr.hat if part == "hat" else fr.head
    stamp(layer, design, pose, kit.allowed(fr, part))


def render_comb(kit, fr, layer, item):
    comb = kit.comb_mask(fr)
    if not comb.any():
        return
    c = fr.c
    lum = luma(c)
    v = value(c)
    ys, xs = np.nonzero(comb)
    qx, qy = fr.head.to_ref_arr(xs.astype(np.float64), ys.astype(np.float64))
    if item == "mao_cat":
        top, bot = qy.min(), qy.max()
        cut = top + (bot - top) * 0.5
        hi = qy < cut
        layer[ys[hi], xs[hi]] = ERASE + (255,)
        # Mép cắt: hàng ngay dưới phần xoá → viền đỏ thẫm + mảng đỏ tươi bên dưới.
        er = np.zeros((H, W), dtype=bool)
        er[ys[hi], xs[hi]] = True
        # Nét viền / đốm lẻ của đầu dính sát phần mào bị cắt (không thuộc mặt nạ mào) cũng xoá – khỏi lơ lửng.
        hd = kit.owned(fr, "head")
        hy_, hx_ = np.nonzero(hd & grow(er) & ~er)
        if len(hx_):
            _, hq = fr.head.to_ref_arr(hx_.astype(np.float64), hy_.astype(np.float64))
            k_ = hq < cut - 0.5
            er[hy_[k_], hx_[k_]] = True
            layer[hy_[k_], hx_[k_]] = ERASE + (255,)
        edge = comb & ~er & shift(er, 0, 1)
        layer[edge] = (92, 14, 24, 255)
        return
    mat = {"mao_dong": "dong", "mao_vang_meo": "vang", "mao_sat": "sat"}[item]
    t = tone3(lum, kit.q_comb)
    for x, y in zip(xs, ys):
        layer[y, x] = col(mat, O) if v[y, x] < 0.3 else col(mat, int(t[y, x]))
    # Mép trên bắt sáng.
    top_edge = comb & ~shift(comb, 0, 1) & (v > 0.3)
    layer[top_edge] = col(mat, HI if mat != "dong" else L)
    if item == "mao_vang_meo":
        # Đốm lấp lánh cố định theo toạ độ đầu.
        order = np.lexsort((qx, qy))
        for k in (len(order) // 5, len(order) // 2):
            i = order[k]
            if v[ys[i], xs[i]] >= 0.3:
                layer[ys[i], xs[i]] = (255, 255, 255, 255)
    if item == "mao_sat":
        # Hàng đinh tán ở chân mào.
        base = qy > qy.max() - 1.5
        for x, y, b, q in zip(xs, ys, base, qx):
            if b and v[y, x] >= 0.3 and int(round(q)) % 3 == 0:
                layer[y, x] = col("sat", HI)
    # Viền ngoài mào ra khoảng trống.
    outline(layer, mat, where=~fr.vis)


def render_armor(kit, fr, layer, item):
    if fr.body is None:
        return
    c = fr.c
    lum = luma(c)
    v = value(c)
    body = kit.owned(fr, "body") & ~folded_wing(kit, fr)
    ys, xs = np.nonzero(body)
    if not len(xs):
        return
    qx, qy = fr.body.to_ref_arr(xs.astype(np.float64), ys.astype(np.float64))
    ix = np.clip(np.rint(qx).astype(int), 0, W - 1)
    iy = np.clip(np.rint(qy).astype(int), 0, H - 1)
    region = np.zeros((H, W), dtype=bool)
    sel = kit.vest_ref[iy, ix] & (v[ys, xs] > kit.dark_v)
    region[ys[sel], xs[sel]] = True
    # Làm gọn: bỏ gai 1 px và đốm lẻ – mảnh giáp rời trông như vỡ.
    region = ndimage.binary_opening(region, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool))
    lab, n = ndimage.label(region)
    if n:
        sizes = np.bincount(lab.ravel())
        sizes[0] = 0
        region &= sizes[lab] >= max(8, 0.25 * sizes.max())
    if not region.any():
        return
    qxa = np.zeros((H, W))
    qya = np.zeros((H, W))
    qxa[ys, xs] = qx
    qya[ys, xs] = qy
    # Khối sáng tối lấy từ ảnh gốc nhưng làm mượt (bỏ nét lông lắt nhắt) → tấm giáp phẳng, có khối.
    wsum = ndimage.gaussian_filter(region.astype(np.float64), 1.6)
    smooth = ndimage.gaussian_filter(np.where(region, lum, 0.0), 1.6) / np.maximum(wsum, 1e-6)
    base = tone3(smooth, kit.q_body_smooth)
    mat = {"giap_tre": "tre", "giap_dong": "dong", "giap_thep": "thep"}[item]
    # Vân giáp to theo tỉ lệ nét vẽ của kit (gà trụi lông ×1,75 → nan / vảy / lá thép to hơn).
    s = kit.s
    rys, rxs = np.nonzero(region)
    for y, x in zip(rys, rxs):
        t = int(base[y, x])
        ix, iy = int(math.floor(qxa[y, x] / s)), int(math.floor(qya[y, x] / s))
        if qya[y, x] > kit.vest_low:
            t = max(D, t - 1)                                          # nửa dưới giáp khuất sáng
        if item == "giap_tre":
            slat = ix % 4
            if iy % 7 == 3:
                layer[y, x] = col("go", M if (ix + iy) % 2 else D)      # dây lạt buộc ngang
                continue
            if slat == 0:
                t = max(D, t - 1) if t > D else O
            elif slat == 1:
                t = min(HI, t + 1)
            if iy % 7 == 0 and slat == 2:
                t = max(D, t - 1)                                      # mắt tre
            layer[y, x] = col(mat, t)
        elif item == "giap_dong":
            row = iy // 3
            cx = (ix + (row % 2) * 2) % 4
            yy = iy % 3
            if yy == 0:
                t = min(HI, t + 1) if cx in (1, 2) else t
            elif yy == 2:
                t = D if cx in (1, 2) else O
            elif cx == 0:
                t = D
            layer[y, x] = col(mat, t)
        else:
            yy = iy % 4
            if yy == 0:
                t = HI if t >= M else L
            elif yy == 3:
                t = D
            elif yy == 1 and ix % 6 == 2:
                t = HI                                                 # đinh tán
            elif yy == 2 and ix % 6 == 2:
                t = D
            layer[y, x] = col(mat, t)
    # Viền: chỗ giáp gặp lông (pixel gà không thuộc giáp, không phải nét viền gốc) → viền tối chất liệu;
    # mép giáp giáp nét viền gốc / khoảng trống → nẹp sáng (đồng, thép) .
    feathers = fr.vis & ~region & (v > kit.dark_v)
    near_feather = np.zeros((H, W), dtype=bool)
    near_rest = np.zeros((H, W), dtype=bool)
    for dx, dy in N4:
        near_feather |= shift(feathers, dx, dy)
        near_rest |= shift(~fr.vis | (fr.vis & (v <= kit.dark_v)), dx, dy)
    e1 = region & near_feather
    layer[e1] = col(mat, O)
    if item != "giap_tre":
        e2 = region & near_rest & ~e1
        layer[e2] = col(mat, L)


def folded_wing(kit, fr):
    """Gà nòi bản cũ (rooster): các tag cũ vẽ cánh xếp NGAY TRONG layer thân (mảng lông cam ở hông) – tách ra bằng màu."""
    if not kit.cfg.get("folded"):
        return np.zeros((H, W), dtype=bool)
    if not hasattr(fr, "_folded"):
        body = kit.owned(fr, "body")
        c = fr.c
        org = body & (c[:, :, 0] > 190) & (c[:, :, 1] > 80) & (c[:, :, 1] < 185) & (c[:, :, 2] < 130)
        m = ndimage.binary_closing(org, structure=np.ones((3, 3)), iterations=1)
        m = ndimage.binary_fill_holes(m) & body
        lab, n = ndimage.label(m)
        if n:
            sizes = np.bincount(lab.ravel())
            sizes[0] = 0
            m = sizes[lab] >= 12
        fr._folded = m
    return fr._folded


def wing_region(kit, fr):
    m = np.zeros((H, W), dtype=bool)
    for n in kit.wings:
        m |= kit.owned(fr, n)
    return m | folded_wing(kit, fr)


def render_wing(kit, fr, layer, item):
    c = fr.c
    lum = luma(c)
    v = value(c)
    wm = wing_region(kit, fr)
    if not wm.any():
        return
    q1, q2, q3 = kit.q_wing
    mat = {"canh_lua": "lua", "canh_gio": "gio", "canh_sat": "sat", "canh_meo": "meo"}[item]
    ys, xs = np.nonzero(wm)
    pose = fr.body
    s = kit.s
    for y, x in zip(ys, xs):
        if v[y, x] < kit.dark_v:
            layer[y, x] = col(mat, O)
            continue
        l = lum[y, x]
        t = D if l < q1 else (M if l < q2 else (L if l < q3 else HI))
        if item == "canh_sat" and pose is not None:
            qx, qy = pose.to_ref(x, y)
            if int(math.floor(qy / s)) % 4 == 1 and int(math.floor(qx / s)) % 5 == 2 and t >= M:
                t = HI
        layer[y, x] = col(mat, t)
    # Mép dưới cánh (đầu lông): lụa viền vàng, mèo mun ánh tím, sắt/gió tối hơn.
    bottom = wm & ~shift(wm, 0, -1) & (v >= kit.dark_v)
    if item == "canh_lua":
        layer[bottom] = col("vang", L)
    elif item == "canh_meo":
        layer[bottom] = col("meo", HI)
    elif item == "canh_sat":
        layer[bottom] = col("sat", D)
    if item == "canh_gio" and pose is not None and wm.sum() > 6:
        # Hai dải gió bay ra sau mép cánh.
        back = pose.vec(-1, 0)
        proj = xs * back[0] + ys * back[1]
        order = np.argsort(-proj)
        picks = [order[0]]
        for i in order[1:]:
            if abs(ys[i] - ys[picks[0]]) >= kit.px(3):
                picks.append(i)
                break
        free = ~fr.vis
        n = kit.px(6)
        for k, i in enumerate(picks):
            for st in range(1, n - k):
                px = int(round(xs[i] + back[0] * st))
                py = int(round(ys[i] + back[1] * st + (st // 3)))
                if 0 <= px < W and 0 <= py < H and free[py, px]:
                    layer[py, px] = (255, 255, 255, 255) if st < n // 2 else col("gio", L)


def leg_axis(kit, fr, part):
    """→ (mask chân, knee, foot, a = hướng gối→bàn, len) hoặc None."""
    leg = kit.alpha(fr, part)
    if leg.sum() < 6:
        return None
    body = kit.alpha(fr, "body")
    ys, xs = np.nonzero(leg)
    pts = np.stack([xs, ys], 1).astype(np.float64)
    if body.any():
        dist = ndimage.distance_transform_edt(~body)
        d = dist[ys, xs]
        near = d <= max(1.5, d.min() + 0.5)
        knee = pts[near].mean(0)
    else:
        knee = pts[np.argmin(pts[:, 1])]
    far = np.hypot(pts[:, 0] - knee[0], pts[:, 1] - knee[1])
    foot = pts[far >= far.max() * 0.82].mean(0)
    if kit.cfg.get("shank_axis"):
        # Chân ngắn, ngón dài (gà tre trắng): điểm xa nhất là mũi ngón → trục lệch ra trước, cựa nằm bẹp dưới đất.
        # Lấy trục cẳng từ phần TRÊN của chân (bỏ bàn/ngón), kéo dài bằng chiều dài chân.
        up_ = pts[(far <= far.max() * 0.6) & (far >= 1.0)]
        if len(up_) >= 3:
            dvec = up_.mean(0) - knee
            dn = float(np.hypot(*dvec))
            if dn > 0.5:
                foot = knee + dvec / dn * far.max() * 0.9
    axis = foot - knee
    n = float(np.hypot(*axis))
    if n < 4:
        return None
    return leg, knee, foot, axis / n, n


def spur_points(kit, fr, part, frac, length, up=0.3, curve=0.05):
    info = leg_axis(kit, fr, part)
    if info is None:
        return None
    leg, knee, foot, a, n = info
    post = np.array([-a[1], a[0]])                  # phía sau cẳng chân (gà nhìn phải)
    p = knee + a * n * frac
    # Trượt ra mép sau của cẳng.
    for _ in range(12):
        q = p + post
        xi, yi = int(round(q[0])), int(round(q[1]))
        if not (0 <= xi < W and 0 <= yi < H) or not leg[yi, xi]:
            break
        p = q
    base = np.array([round(p[0]), round(p[1])])
    # Hướng cựa: ra sau theo thân (cựa gà chĩa ra sau, hơi vểnh lên), nghiêng theo cẳng khi chân đá ra.
    if fr.body is not None:
        back, upv = fr.body.vec(-1, 0), fr.body.vec(0, -1)
    else:
        back, upv = np.array([-1.0, 0.0]), np.array([0.0, -1.0])
    d = 0.6 * post + back + upv * (0.3 + up) - a * up
    d /= np.hypot(*d)
    curve /= kit.s
    pts = []
    for k in range(1, length + 1):
        c = base + d * k - a * curve * k * k
        pts.append((int(round(c[0])), int(round(c[1])), k))
    return base.astype(int), a, post, pts, leg


def draw_spur(kit, fr, layer, part, mat, length, thick_until, strap=True, blade=False):
    sp = spur_points(kit, fr, part, float(kit.cfg.get("spur_frac", 0.7)), length,
                     up=0.08 if blade else 0.12, curve=0.03 if blade else 0.025)
    if sp is None:
        return
    base, a, post, pts, leg = sp
    lay = blank()
    thick = 2 if kit.s >= 1.5 else 1               # gà vẽ to: cựa dày thêm 1 hàng
    for x, y, k in pts:
        if not (0 <= x < W and 0 <= y < H):
            continue
        tip = k == length
        lay[y, x] = col(mat, HI if (tip or (blade and k % 3 == 1)) else L)
        if k <= thick_until:
            for w in range(1, thick + 1):
                lx, ly = int(round(x + a[0] * w)), int(round(y + a[1] * w))
                if 0 <= lx < W and 0 <= ly < H and lay[ly, lx, 3] == 0:
                    lay[ly, lx] = col(mat, M if blade else D)
    outline(lay, mat)
    # Đai buộc quanh cẳng chân ở gốc cựa.
    if strap:
        band = CORD if blade else None
        for st in range(0, kit.px(3)):
            for w in (range(0, kit.px(2)) if blade else range(0, thick)):
                q = base - post * st + a * w
                xi, yi = int(round(q[0])), int(round(q[1]))
                if 0 <= xi < W and 0 <= yi < H and leg[yi, xi]:
                    if band:
                        lay[yi, xi] = band[2 if (st + w) % 2 == 0 else 1] + (255,)
                    else:
                        lay[yi, xi] = col(mat, M if st % 2 == 0 else D)
    allow = kit.allowed(fr, part)
    m = (lay[:, :, 3] > 0) & allow
    layer[m] = lay[m]


def render_spur(kit, fr, layer, item):
    mat = {"cua_tre": "tre", "cua_sat": "sat", "cua_dong": "dong", "cua_bac": "bac"}[item]
    base = {"cua_tre": 4, "cua_sat": 5, "cua_dong": 5, "cua_bac": 6}[item] + int(kit.cfg.get("spur_len", 0))
    length = kit.px(base)
    for part in kit.legs:
        draw_spur(kit, fr, layer, part, mat, length, thick_until=length // 2, strap=item != "cua_tre")


def render_dao_chan(kit, fr, layer):
    n = kit.px(9 + int(kit.cfg.get("spur_len", 0)))
    draw_spur(kit, fr, layer, kit.cfg["blade"], "thep", n, thick_until=int(n * 0.67), strap=True, blade=True)


def render_fan(kit, fr, layer):
    pose = fr.body
    if pose is None:
        return
    fwd = pose.vec(1, 0)
    up = pose.vec(0, -1)
    wm = kit.alpha(fr, kit.cfg["fan_wing"])
    if wm.sum() >= 4:
        ys, xs = np.nonzero(wm)
        proj = xs * fwd[0] + ys * fwd[1] - 0.5 * (xs * up[0] + ys * up[1])
        i = int(np.argmax(proj))
        anchor = np.array([xs[i], ys[i]], dtype=np.float64)
    else:
        bx0, by0, bx1, by1 = kit.body_box
        anchor = np.array(pose.to_frame((bx0 + bx1) * 0.5 + 6 * kit.s, by0 + 10 * kit.s))
    radius = 10.0 * float(kit.cfg.get("fan_scale", kit.s))
    lay = blank()
    for py in range(max(0, int(anchor[1] - radius - 2)), min(H, int(anchor[1] + radius + 3))):
        for px in range(max(0, int(anchor[0] - radius - 2)), min(W, int(anchor[0] + radius + 3))):
            d = np.array([px - anchor[0], py - anchor[1]])
            r = float(np.hypot(d[0], d[1]))
            if r > radius or r < 1.5:
                continue
            ang = math.degrees(math.atan2(float(d @ up), float(d @ fwd)))
            if ang < 15 or ang > 150:
                continue
            sector = int((ang - 15) // 22.5)
            within = (ang - 15) % 22.5
            if r > radius - 1.5 and (within < 4 or within > 18.5):
                continue                                              # mép lượn sóng giữa hai nan
            t = L if sector % 2 == 0 else M
            if r > radius - 1.2:
                t = HI if sector % 2 == 0 else L
            c = col("kem", t)
            if abs(within - 11.25) < 1.2 * max(1.0, kit.s * 0.8) and r < radius - 1.0:
                c = col("go", D if r < radius * 0.6 else M)           # sống lông
            lay[py, px] = c
    for k in range(0, kit.px(4)):
        p = anchor - (fwd * 0.7 - up * 0.7) * k
        x, y = int(round(p[0])), int(round(p[1]))
        if 0 <= x < W and 0 <= y < H:
            lay[y, x] = col("go", L if k == 0 else M)
    outline(lay, "go")
    allow = (fr.owner < 0) | (fr.owner != kit.rank.get(FX, -9))
    m = (lay[:, :, 3] > 0) & allow
    layer[m] = lay[m]


def render_khan_ran(kit, fr, layer):
    pose = fr.head
    if pose is None:
        return
    ex, ey = kit.eye
    v = value(fr.c)
    s = kit.s
    band = None
    if kit.cfg.get("neck"):
        band_on = kit.owned(fr, "neck")
        near = ndimage.distance_transform_edt(~kit.alpha(fr, "head")) <= 3.2 * s
        band = band_on & near
        if band.sum() < 8 * s:
            band = None                              # cổ bị đầu / thân che hết (gà tre trắng) → quấn chỗ đầu nối thân
    if band is None:
        head = kit.owned(fr, "head")
        body = kit.owned(fr, "body")
        dh = ndimage.distance_transform_edt(~kit.alpha(fr, "head"))
        db = ndimage.distance_transform_edt(~kit.alpha(fr, "body"))
        band = (head & (db <= 2.5)) | (body & (dh <= 1.5))
        ys, xs = np.nonzero(band)
        qx, qy = pose.to_ref_arr(xs.astype(np.float64), ys.astype(np.float64))
        bad = (qy < ey + 2) | (qx > ex - 1)
        band[ys[bad], xs[bad]] = False
    band &= fr.vis
    lab, n = ndimage.label(band)
    if n == 0:
        return
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    band = lab == int(np.argmax(sizes))
    ys, xs = np.nonzero(band)
    qx, qy = pose.to_ref_arr(xs.astype(np.float64), ys.astype(np.float64))
    lo = band & ~shift(band, 0, -1)
    cs = 2.0 * max(1.0, s * 0.8)                   # ô ca rô to theo nét vẽ
    for x, y, a, b in zip(xs, ys, qx, qy):
        check = ((int(math.floor(a / cs))) + (int(math.floor(b / cs)))) % 2 == 0
        dark = lo[y, x]
        if check:
            c = (198, 190, 170) if dark else (238, 232, 214)
        else:
            c = (22, 20, 26) if dark else (44, 40, 50)
        layer[y, x] = c + (255,)
    # Viền trên/dưới dải khăn.
    e = grow(band) & ~band & fr.vis & (v > kit.dark_v)
    layer[e & ~(layer[:, :, 3] > 0)] = (24, 18, 28, 255)
    # Nút + hai đuôi khăn ở mép sau (theo hướng "sau" của đầu), bay nhẹ theo frame.
    back = pose.vec(-1, 0)
    down = pose.vec(0, 1)
    proj = xs * back[0] + ys * back[1]
    i = int(np.argmax(proj))
    k0 = np.array([xs[i], ys[i]], dtype=np.float64)
    lay = blank()
    tw = kit.px(2)
    for tail, (dl, dd, n_) in enumerate(((1.0, 0.45, kit.px(6)), (0.85, 1.0, kit.px(5)))):
        for k in range(1, n_ + 1):
            wave = 0.6 * s * math.sin(k * 0.9 / s + fr.index * 1.3 + tail)
            p = k0 + back * (dl * k) + down * (dd * k + wave + tail)
            for w in range(tw if k < n_ else max(1, tw - 1)):
                q = p + down * w
                x, y = int(round(q[0])), int(round(q[1]))
                if 0 <= x < W and 0 <= y < H and lay[y, x, 3] == 0:
                    check = (int(k / cs) + w + tail) % 2 == 0
                    lay[y, x] = ((238, 232, 214) if check else (40, 36, 46)) + (255,)
    kn = kit.px(2)
    for dx in range(kn):
        for dy in range(kn):
            x, y = int(round(k0[0])) + dx, int(round(k0[1])) + dy
            if 0 <= x < W and 0 <= y < H:
                lay[y, x] = (36, 32, 40, 255) if (dx + dy) % 2 == 0 else (238, 232, 214, 255)
    outline(lay, "den", where=~band)
    part = "neck" if kit.cfg.get("neck") and kit.owned(fr, "neck").sum() >= 8 * s else "head"
    m = (lay[:, :, 3] > 0) & kit.allowed(fr, part) & ~band
    layer[m] = lay[m]


# ------------------------------------------------------------------ chạy

HEAD_ITEMS = ["mao_sat", "khan_ran", "mu_dong", "mu_thep", "khan_meo"]
ARMOR_ITEMS = ["giap_tre", "giap_dong", "giap_thep"]
WING_ITEMS = ["canh_lua", "canh_gio", "canh_sat", "canh_meo"]
SPUR_ITEMS = ["cua_tre", "cua_sat", "cua_dong", "cua_bac"]
COMB_ITEMS = ["mao_cat", "mao_dong", "mao_vang_meo"]
WEAPON_ITEMS = ["dao_chan", "quat_long", "non_bao_hiem"]
ALL_ITEMS = HEAD_ITEMS + ARMOR_ITEMS + WING_ITEMS + SPUR_ITEMS + COMB_ITEMS + WEAPON_ITEMS

STAMPS = {"mu_dong": design_mu_dong, "mu_thep": design_mu_thep, "khan_meo": design_khan_meo,
          "non_bao_hiem": design_non_bao_hiem}
# Kit có mũ (gà ác): đồ ô Đầu thành đồ trang trí trên mũ (khăn rằn vẫn quấn cổ như khăn cao bồi).
HAT_STAMPS = {"mao_sat": design_hat_mao_sat, "mu_dong": design_hat_mu_dong, "mu_thep": design_hat_mu_thep,
              "khan_meo": design_hat_khan_meo, "non_bao_hiem": design_hat_non_bao_hiem}


def items_for(kit_name):
    """Món dựng cho kit: bỏ ô kit không gắn được (gà ác: không có Mào)."""
    no = KITS[kit_name].get("no_slots", [])
    out = []
    for item in ALL_ITEMS:
        if "comb" in no and item in COMB_ITEMS:
            continue
        out.append(item)
    return out


def is_fx_only(kit, fr):
    return not kit.alpha(fr, "head").any() and not kit.alpha(fr, "body").any()


def build(kit, item):
    rows = (kit.count + COLS - 1) // COLS
    sheet = np.zeros((rows * H, COLS * W, 4), dtype=np.uint8)
    on_hat = kit.cfg.get("hat") and item in HAT_STAMPS
    if on_hat:
        design = HAT_STAMPS[item](kit)
    elif item == "khan_ran" and kit.cfg.get("bandana"):
        design = design_bandana(kit)
    else:
        design = STAMPS[item](kit) if item in STAMPS else None
    for fr in kit.frames:
        layer = blank()
        if is_fx_only(kit, fr):
            pass
        elif design is not None:
            render_head_stamp(kit, fr, layer, design, "hat" if on_hat else "head")
        elif item in ARMOR_ITEMS:
            render_armor(kit, fr, layer, item)
        elif item in WING_ITEMS:
            render_wing(kit, fr, layer, item)
        elif item in SPUR_ITEMS:
            render_spur(kit, fr, layer, item)
        elif item in COMB_ITEMS or item == "mao_sat":
            if fr.head is not None:
                render_comb(kit, fr, layer, item)
        elif item == "khan_ran":
            render_khan_ran(kit, fr, layer)
        elif item == "dao_chan":
            render_dao_chan(kit, fr, layer)
        elif item == "quat_long":
            render_fan(kit, fr, layer)
        if fr.flash:
            a = layer[:, :, 3] > 0
            keep_erase = (layer[:, :, 0] == 255) & (layer[:, :, 1] == 0) & (layer[:, :, 2] == 255)
            layer[a & ~keep_erase, :3] = 255
        x = ((fr.index - 1) % COLS) * W
        y = ((fr.index - 1) // COLS) * H
        sheet[y:y + H, x:x + W] = np.clip(layer, 0, 255).astype(np.uint8)
    return sheet


def main():
    os.makedirs(OUT, exist_ok=True)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    kits = [a for a in args if a in KITS] or KIT_ORDER
    only = [a for a in args if a not in KITS]
    report = "--poses" in sys.argv
    cache = None
    for a in sys.argv[1:]:
        if a.startswith("--cache="):
            cache = a.split("=", 1)[1]
    for name in kits:
        if cache:
            folder = os.path.join(cache, name)
            kit = Kit(name, folder)
        else:
            tmp = tempfile.mkdtemp(prefix="gear_%s_" % name)
            try:
                kit = Kit(name, tmp)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        if report:
            for fr in kit.frames:
                h, b, t = fr.head, fr.body, fr.hat
                print("%s f%03d head %s body %s%s" % (name, fr.index,
                      "-" if h is None else "%.2f %+4.0f° (%+.0f,%+.0f)" % (h.score, math.degrees(h.ang), h.t[0], h.t[1]),
                      "-" if b is None else "%.2f %+4.0f°" % (b.score, math.degrees(b.ang)),
                      "" if not kit.cfg.get("hat") else (" hat -" if t is None else " hat %.2f %+4.0f°" % (
                          t.score, math.degrees(t.ang)))))
        for item in items_for(name):
            if only and item not in only:
                continue
            img = Image.fromarray(build(kit, item), "RGBA")
            path = os.path.join(OUT, "%s_%s.png" % (name, item))
            img.save(path, optimize=True)
            print("wrote", path)
        # Gà ác: xoá lớp Mào cũ nếu có (không được gắn).
        for item in ALL_ITEMS:
            if item not in items_for(name):
                stale = os.path.join(OUT, "%s_%s.png" % (name, item))
                if os.path.exists(stale):
                    print("lưu ý: %s tồn tại nhưng kit không gắn được món này" % os.path.relpath(stale, ROOT))


if __name__ == "__main__":
    main()
