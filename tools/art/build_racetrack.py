"""TRƯỜNG ĐUA BÌNH KÊ – thay nhà thờ cũ trên bản đồ (chủ dự án 2026-12-15).

Nhà thờ trên bản đồ = node N_nha_tho_tuong (tường, lớp object, y 2224–2316) + mái/tháp chuông/thánh giá nằm trong ô
tĩnh của lớp above (x 1830–1990, y 2120–2228, không tên – không ẩn được). Ảnh này phủ đúng vùng đó:
  - phần trên (y < SPLIT): bảng hiệu "TRƯỜNG ĐUA", mái khán đài + khán giả – World vẽ ĐÈ LÊN lớp above (che mái cũ);
  - phần dưới: mặt tiền khán đài, cổng ca rô + giàn đèn xuất phát, quầy vé, chồng lốp, cờ – Y-sort theo chân tường.
Chữ dùng font pixel của game (game/fonts/chick_bold.ttf, đủ dấu tiếng Việt).

    python -I tools/art/build_racetrack.py [--preview <file.png>] [--drawn]
→ game/art/world_map/racetrack.png + racetrack.json

Mặc định lấy TRANH CỦA CHỦ DỰ ÁN D:/GameArt/TruongDua_BinhKe.aseprite (172×202, 8 khung × 80 ms, cùng khung + SPLIT
112 + chân tường 200 như ảnh vẽ bằng code): xuất tấm ngang 8 khung (bỏ nhóm 08_Guide). --drawn: dùng ảnh vẽ bằng code
bên dưới (bản cũ).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from build_garage import Layer, outline, rgb  # noqa: E402

WM = os.path.join(ROOT, "game", "art", "world_map")
ORIGIN = (1824, 2116)
W, H = 172, 202
SPLIT = 112          # hàng (cục bộ) chia phần trên (đè lớp above) / phần dưới (Y-sort)
SORT_Y = 2316        # chân tường mặt tiền (toạ độ bản đồ)
GATE = (1909, 2334)  # điểm tương tác trước cổng
FONT = os.path.join(ROOT, "game", "fonts", "chick_bold.ttf")
FONT_BODY = os.path.join(ROOT, "game", "fonts", "chick_body.ttf")

OL = rgb("2a2230")
CONC = rgb("c8c4bc")
CONC_D = rgb("9e9a92")
CONC_L = rgb("e6e2da")
RED = rgb("d8342c")
RED_D = rgb("9a2220")
WHITE = rgb("f4f2ec")
BLACK = rgb("24222a")
YELLOW = rgb("f4c430")
STEEL = rgb("8a90a0")
STEEL_D = rgb("5a6070")
ASPH = rgb("4a4a52")
TIRE = rgb("26242a")


def text(L, x, y, s, color, bold=True, center=True, shadow=None):
    f = ImageFont.truetype(FONT if bold else FONT_BODY, 11)
    tmp = Image.new("RGBA", (L.w, L.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    d.fontmode = "1"
    bb = d.textbbox((0, 0), s, font=f)
    tx = x - (bb[2] - bb[0]) // 2 - bb[0] if center else x
    if shadow:
        d.text((tx + 1, y + 1), s, font=f, fill=shadow)
    d.text((tx, y), s, font=f, fill=color)
    L.img.alpha_composite(tmp)


def checker(L, x0, y0, x1, y1, s=2):
    for y in range(y0, y1):
        for x in range(x0, x1):
            L.px(x, y, BLACK if ((x - x0) // s + (y - y0) // s) % 2 == 0 else WHITE)


def build():
    L = Layer(W, H)
    rr = np.random.default_rng(42)
    # ================================================================ PHẦN TRÊN: mái khán đài + khán giả + bảng hiệu
    # khán đài bậc (nhìn từ trên xuống, chéo): các bậc ghế xám xen khán giả nhiều màu
    for k in range(9):
        y = 40 + k * 8
        L.rect(4, y, W - 5, y + 7, CONC if k % 2 == 0 else CONC_D)
        L.rect(4, y + 6, W - 5, y + 7, rgb("7c786f"))
        for x in range(7, W - 7, 3):
            if rr.random() < 0.78:
                c = [RED, rgb("2a6ad0"), YELLOW, WHITE, rgb("30a050"), rgb("f07a20"), rgb("e05aa0"), BLACK][rr.integers(0, 8)]
                hy = y + 1 + rr.integers(0, 2)
                L.rect(x, hy + 2, x + 1, hy + 4, c)          # áo
                L.px(x, hy + 1, rgb("e0a878"))               # đầu
                L.px(x + 1, hy + 1, rgb("2a1e18") if rr.random() < 0.7 else rgb("e0a878"))
                if rr.random() < 0.12:                        # giơ cờ / tay
                    L.px(x, hy - 1, RED if rr.random() < 0.5 else YELLOW)
    # mái tôn sọc đỏ trắng (che nắng khán đài) – dải trên cùng, giàn thép
    L.rect(2, 26, W - 3, 42, WHITE)
    for x in range(2, W - 3, 8):
        L.rect(x, 26, x + 3, 42, RED)
    for y in (28, 33, 38):
        L.rect(2, y, W - 3, y, rgb("e8e4dc"))
    L.rect(2, 42, W - 3, 44, STEEL_D)
    for x in range(6, W - 6, 16):
        L.line((x, 44), (x + 8, 52), STEEL, 1)
        L.line((x + 16, 44), (x + 8, 52), STEEL, 1)
    L.rect(2, 52, W - 3, 53, STEEL_D)
    # cột đèn sân (2 bên) với dàn đèn pha
    for cx in (10, W - 11):
        L.rect(cx - 1, 6, cx + 1, 44, STEEL_D)
        L.rect(cx - 6, 2, cx + 6, 9, BLACK)
        for k in range(4):
            L.rect(cx - 5 + k * 3, 3, cx - 4 + k * 3, 7, rgb("fff6c0"))
    # bảng hiệu lớn giữa (che thánh giá): khung ca rô, nền đỏ đô, chữ vàng
    bx0, bx1, by0, by1 = 40, W - 40, 0, 30
    L.rect(bx0 + 10, by1, bx0 + 12, 40, STEEL_D)
    L.rect(bx1 - 12, by1, bx1 - 10, 40, STEEL_D)
    checker(L, bx0, by0, bx1, by1, 2)
    L.rect(bx0 + 3, by0 + 3, bx1 - 4, by1 - 4, rgb("8a1a26"))
    L.rect(bx0 + 3, by0 + 3, bx1 - 4, by0 + 4, rgb("b83040"))
    text(L, W // 2, by0 + 3, "TRƯỜNG ĐUA", YELLOW, True, True, shadow=rgb("3a0a10"))
    text(L, W // 2, by0 + 15, "BÌNH KÊ", WHITE, False, True, shadow=rgb("3a0a10"))
    # cờ ca rô trên đỉnh bảng
    for fx in (bx0 + 2, bx1 - 3):
        L.rect(fx, by0 - 1, fx, by0, STEEL_D)
    # ================================================================ PHẦN DƯỚI: mặt tiền
    fy0 = 100  # mép trên tường mặt tiền
    L.rect(8, fy0, W - 9, H - 3, CONC)
    L.rect(8, fy0, W - 9, fy0 + 2, CONC_L)
    # sọc đua đỏ trắng chạy ngang tường
    for x in range(8, W - 9, 6):
        L.rect(x, fy0 + 8, x + 2, fy0 + 12, RED)
        L.rect(x + 3, fy0 + 8, x + 5, fy0 + 12, WHITE)
    # cửa sổ khán đài (lưới thép) hai bên
    for wx in (16, 34, W - 50, W - 32):
        L.rect(wx, fy0 + 18, wx + 13, fy0 + 32, rgb("3a3e48"))
        for k in range(0, 14, 3):
            L.line((wx + k, fy0 + 18), (wx + k, fy0 + 32), rgb("6a7080"))
        L.rect(wx, fy0 + 18, wx + 13, fy0 + 18, CONC_L)
    # băng rôn hai bên cổng (chữ pixel)
    for (x0, x1, label, col) in ((12, 58, "AN TOÀN", rgb("2a6ad0")), (W - 59, W - 13, "SÂN KÍN", rgb("1e8a44"))):
        L.rect(x0, fy0 + 40, x1, fy0 + 52, col)
        L.rect(x0, fy0 + 40, x1, fy0 + 40, WHITE)
        L.rect(x0, fy0 + 52, x1, fy0 + 52, rgb("1a1a20"))
        text(L, (x0 + x1) // 2, fy0 + 41, label, WHITE, False, True)
    # cổng vòm ca rô giữa + đường nhựa nhìn xuyên qua
    gx0, gx1 = W // 2 - 26, W // 2 + 26
    gy0 = fy0 + 14
    L.rect(gx0 + 6, gy0 + 14, gx1 - 6, H - 3, ASPH)
    # đường đua nhìn qua cổng: vạch trắng đứt thu nhỏ dần + lề đỏ trắng
    for k in range(6):
        y = H - 6 - k * 9
        w = 2 + (5 - k) // 2
        L.rect(W // 2 - w // 2, y - 3, W // 2 + w // 2, y, WHITE)
    for y in range(gy0 + 14, H - 3, 3):
        c = RED if (y // 3) % 2 == 0 else WHITE
        L.rect(gx0 + 6, y, gx0 + 8, y + 2, c)
        L.rect(gx1 - 8, y, gx1 - 6, y + 2, c)
    # vạch xuất phát ca rô ngang đường
    checker(L, gx0 + 9, H - 22, gx1 - 9, H - 18, 2)
    # trụ cổng + vòm
    checker(L, gx0, gy0, gx0 + 6, H - 3, 2)
    checker(L, gx1 - 6, gy0, gx1, H - 3, 2)
    checker(L, gx0, gy0, gx1, gy0 + 8, 2)
    L.rect(gx0 + 2, gy0 + 8, gx1 - 2, gy0 + 13, BLACK)
    # giàn đèn xuất phát: 5 đèn đỏ
    for k in range(5):
        L.disc(gx0 + 12 + k * 7, gy0 + 10.5, 2.0, RED if k < 4 else rgb("40ff60"))
    # quầy vé bên trái cổng
    L.rect(gx0 - 22, fy0 + 58, gx0 - 4, H - 3, rgb("f4e2b0"))
    L.rect(gx0 - 24, fy0 + 54, gx0 - 2, fy0 + 58, RED)
    L.rect(gx0 - 19, fy0 + 64, gx0 - 7, fy0 + 74, rgb("3a5a7a"))
    L.rect(gx0 - 19, fy0 + 64, gx0 - 7, fy0 + 64, rgb("8ab0d0"))
    text(L, gx0 - 13, fy0 + 76, "VÉ", RED_D, True, True)
    # chồng lốp xe hai bên (đen viền trắng/đỏ)
    for (sx, n) in ((14, 3), (W - 34, 3), (gx1 + 6, 2)):
        for k in range(n):
            for j in range(2):
                cx, cy = sx + j * 9 + 4, H - 6 - k * 5
                L.ellipse(cx, cy, 5, 3, TIRE)
                L.ellipse(cx, cy - 1, 3, 1, rgb("3a3840"))
                L.rect(cx - 5, cy, cx + 5, cy, RED if (k + j) % 2 else WHITE)
    # cờ trên cột đèn sân (ca rô bên trái, đỏ bên phải)
    checker(L, 12, 12, 22, 19, 2)
    L.poly([(W - 13, 12), (W - 24, 15), (W - 13, 19)], RED)
    # chân tường đậm
    L.rect(8, H - 4, W - 9, H - 3, CONC_D)
    outline(L, OL)
    img = L.img
    top = img.crop((0, 0, W, SPLIT))
    bottom = img.crop((0, SPLIT, W, H))
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sheet.alpha_composite(top, (0, 0))
    sheet.alpha_composite(bottom, (0, SPLIT))
    sheet.save(os.path.join(WM, "racetrack.png"))
    data = {"version": 1, "atlas": "res://game/art/world_map/racetrack.png", "origin": list(ORIGIN), "size": [W, H],
            "split": SPLIT, "sort_y": SORT_Y, "gate": list(GATE), "hide": ["N_nha_tho_tuong"]}
    with open(os.path.join(WM, "racetrack.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return img


USER_ART = "D:/GameArt/TruongDua_BinhKe.aseprite"
ASEPRITE = "D:/aseprite/build/bin/aseprite.exe"


def import_user_art():
    import subprocess
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "chick_racetrack")
    os.makedirs(tmp, exist_ok=True)
    sheet = os.path.join(tmp, "sheet.png")
    meta = os.path.join(tmp, "sheet.json")
    subprocess.run([ASEPRITE, "-b", "--ignore-layer", "08_Guide", "--ignore-layer", "guide_split112_chan_tuong200",
                    USER_ART, "--sheet", sheet, "--sheet-type", "horizontal", "--data", meta, "--format", "json-array"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(meta, encoding="utf8") as f:
        frames = json.load(f)["frames"]
    img = Image.open(sheet).convert("RGBA")
    assert img.height == H and img.width == W * len(frames), img.size
    img.save(os.path.join(WM, "racetrack.png"))
    data = {"version": 2, "atlas": "res://game/art/world_map/racetrack.png", "origin": list(ORIGIN), "size": [W, H],
            "split": SPLIT, "sort_y": SORT_Y, "gate": list(GATE), "hide": ["N_nha_tho_tuong"],
            "frames": len(frames), "frame_ms": int(frames[0]["duration"])}
    with open(os.path.join(WM, "racetrack.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("racetrack: user art, %d frames x %d ms" % (len(frames), data["frame_ms"]))
    return img.crop((0, 0, W, H))


if __name__ == "__main__":
    img = build() if "--drawn" in sys.argv or not os.path.exists(USER_ART) else import_user_art()
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        bg = Image.new("RGBA", img.size, (70, 120, 60, 255))
        bg.alpha_composite(img)
        bg.resize((W * 4, H * 4), Image.NEAREST).save(sys.argv[2])
