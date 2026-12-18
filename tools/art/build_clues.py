"""Vẽ 4 hình manh mối gà chín cựa (pixel art 112×84, game phóng ×3 – lọc NEAREST):
  photo.png   tấm hình cũ của ông (ảnh nâu đỏ: ông nội hồi trẻ ôm con Ô Tía, chân gà bị khoanh mực đỏ)
  letter.png  lá thư viết dở (giấy ố, chữ mực tím than, cuối thư nhòe nước, phong bì tem đỏ)
  spur.png    chiếc cựa trong rương (rương gỗ mở nắp, khăn rằn, chiếc cựa to như sừng có khắc dấu, ánh sáng)
  fisher.png  lời kể của ông câu cá (đêm bến sông: ông đội nón lá ngồi câu, đèn dầu, trăng in mặt nước)
Ba hình đầu đặt trên mặt bàn gỗ dưới ánh đèn dầu; hình cuối là khung cảnh. Viền 1 px tối cho cả bốn.
Chạy: python tools/art/build_clues.py  (ghi vào game/art/clues/)
"""
import math
import os
import random

from PIL import Image

W, H = 112, 84
OUT = "game/art/clues"


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.px = self.img.load()

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            if len(c) == 4 and c[3] < 255:
                base = self.px[x, y]
                a = c[3] / 255.0
                self.px[x, y] = tuple(int(base[i] * (1 - a) + c[i] * a) for i in range(3)) + (255,)
            else:
                self.px[x, y] = c

    def get(self, x, y):
        return self.px[min(max(x, 0), W - 1), min(max(y, 0), H - 1)]

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n)), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / max(rx, 0.1)) ** 2 + ((y - cy) / max(ry, 0.1)) ** 2 <= 1.0:
                    self.put(x, y, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
                if (y0 <= y + 0.5 < y1) or (y1 <= y + 0.5 < y0):
                    xs.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[i] - 0.5)), int(math.floor(xs[i + 1] - 0.5)) + 1):
                    self.put(x, y, c)

    def border(self, c=rgb("#120a06")):
        for x in range(W):
            self.put(x, 0, c)
            self.put(x, H - 1, c)
        for y in range(H):
            self.put(0, y, c)
            self.put(W - 1, y, c)

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        self.img.save(os.path.join(OUT, name))
        print("wrote", name)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(x, y, t):
    """True nếu điểm (x, y) lấy màu thứ hai ở tỉ lệ t (ma trận Bayer 4×4)."""
    return t * 16 > BAYER[y % 4][x % 4] + 0.5


# ------------------------------------------------------------------ nền: mặt bàn gỗ dưới đèn dầu

def table(cv, seed):
    rnd = random.Random(seed)
    dark, mid, light = rgb("#2a160c"), rgb("#4a2814"), rgb("#6b3c1e")
    lamp = (W * 0.42, H * 0.30)
    for y in range(H):
        plank = (y // 12) % 2
        for x in range(W):
            d = math.hypot((x - lamp[0]) / W, (y - lamp[1]) / H)
            t = max(0.0, 1.0 - d * 1.55)
            base = mix(dark, mid if plank else mix(mid, dark, 0.25), 0.3 + 0.7 * t)
            if dither(x, y, t * 0.6):
                base = mix(base, light, 0.35)
            cv.put(x, y, base)
        if y % 12 == 0:
            for x in range(W):
                cv.put(x, y, mix(cv.get(x, y), rgb("#12080a"), 0.55))
    # vân gỗ
    for _ in range(26):
        y = rnd.randrange(1, H - 1)
        x = rnd.randrange(0, W - 20)
        ln = rnd.randrange(8, 24)
        for i in range(ln):
            yy = y + int(math.sin((x + i) * 0.4) * 0.6)
            cv.put(x + i, yy, mix(cv.get(x + i, yy), rgb("#1c0e08"), 0.35))


def shadow(cv, x0, y0, x1, y1, off=(2, 2), a=110):
    for y in range(y0 + off[1], y1 + off[1] + 1):
        for x in range(x0 + off[0], x1 + off[0] + 1):
            cv.put(x, y, (8, 4, 2, a))


# ------------------------------------------------------------------ 1. tấm hình cũ

def photo():
    cv = Canvas()
    table(cv, 1)
    x0, y0, x1, y1 = 22, 8, 89, 77
    shadow(cv, x0, y0, x1, y1, (3, 3), 140)
    paper = rgb("#e6d6b4")
    cv.rect(x0, y0, x1, y1, paper)
    # ố vàng ở mép
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            e = min(x - x0, x1 - x, y - y0, y1 - y)
            if e < 3 and dither(x, y, 0.5 - e * 0.15):
                cv.put(x, y, rgb("#c9b28a"))
    ix0, iy0, ix1, iy1 = x0 + 4, y0 + 4, x1 - 4, y1 - 13
    sky_top, sky_bot = rgb("#d9bf93"), rgb("#b8935f")
    ground, ground_d = rgb("#8a6238"), rgb("#6b4526")
    for y in range(iy0, iy1 + 1):
        t = (y - iy0) / (iy1 - iy0)
        for x in range(ix0, ix1 + 1):
            if t < 0.62:
                c = mix(sky_top, sky_bot, t / 0.62)
            else:
                c = ground if dither(x, y, 0.5) else ground_d
            cv.put(x, y, c)
    # hàng rào sới phía sau
    fence = rgb("#7a5330")
    for x in range(ix0 + 1, ix1, 5):
        cv.rect(x, iy0 + 20, x + 1, iy0 + 30, fence)
    cv.rect(ix0, iy0 + 22, ix1, iy0 + 22, fence)
    cv.rect(ix0, iy0 + 27, ix1, iy0 + 27, fence)
    # cây dừa xa bên trái
    trunk = rgb("#6e4a2a")
    for i in range(16):
        cv.put(ix0 + 6 + i // 6, iy0 + 20 - i, trunk)
    for a in range(0, 360, 45):
        r = math.radians(a)
        for k in range(1, 7):
            cv.put(ix0 + 8 + int(math.cos(r) * k), iy0 + 4 + int(math.sin(r) * k * 0.6) + (k * k) // 12, rgb("#5d3d22"))
    # ông nội (áo bà ba, tóc ngắn) đứng giữa ôm gà
    skin, skin_d = rgb("#8c5e36"), rgb("#5e3a1e")
    shirt, shirt_d = rgb("#efe0c0"), rgb("#cdb58b")
    hair = rgb("#3a2414")
    cx = (ix0 + ix1) // 2 + 6
    cv.ellipse(cx, iy0 + 11, 4, 5, skin)                         # đầu
    cv.rect(cx - 4, iy0 + 6, cx + 4, iy0 + 7, hair)                # tóc
    cv.put(cx - 4, iy0 + 8, hair)
    cv.put(cx + 4, iy0 + 8, hair)
    cv.put(cx - 5, iy0 + 11, skin_d)                               # tai
    cv.put(cx + 5, iy0 + 11, skin_d)
    cv.rect(cx - 3, iy0 + 9, cx - 1, iy0 + 9, hair)                # chân mày
    cv.rect(cx + 1, iy0 + 9, cx + 3, iy0 + 9, hair)
    cv.put(cx - 2, iy0 + 11, rgb("#1e1008"))                       # mắt
    cv.put(cx + 2, iy0 + 11, rgb("#1e1008"))
    cv.put(cx, iy0 + 12, skin_d)                                   # mũi
    cv.rect(cx - 2, iy0 + 14, cx + 2, iy0 + 14, rgb("#3a1e10"))    # miệng cười
    cv.put(cx - 2, iy0 + 13, rgb("#3a1e10"))
    cv.put(cx + 2, iy0 + 13, rgb("#3a1e10"))
    cv.rect(cx - 1, iy0 + 16, cx + 1, iy0 + 17, skin)              # cổ
    cv.poly([(cx - 9, iy0 + 18), (cx + 9, iy0 + 18), (cx + 11, iy1), (cx - 11, iy1)], shirt)
    for y in range(iy0 + 18, iy1 + 1):
        cv.put(cx, y, shirt_d)
        if y % 4 == 0:
            cv.put(cx + 1, y, rgb("#8a6a44"))                      # hàng nút
    cv.poly([(cx + 7, iy0 + 18), (cx + 9, iy0 + 18), (cx + 11, iy1), (cx + 8, iy1)], shirt_d)
    # con Ô Tía (thân sẫm, đuôi cong) trên tay
    body, body_l = rgb("#2e1a10"), rgb("#5a3420")
    gx, gy = cx - 13, iy0 + 27
    cv.ellipse(gx, gy, 9, 6, body)
    cv.ellipse(gx - 1, gy - 1, 6, 3, body_l)
    cv.ellipse(gx - 8, gy - 7, 3, 3, body)                         # đầu
    cv.rect(gx - 10, gy - 11, gx - 7, gy - 10, rgb("#5c2a1a"))     # mào
    cv.put(gx - 12, gy - 7, rgb("#c49a5a"))                        # mỏ
    cv.put(gx - 9, gy - 8, rgb("#e8d6a8"))                         # mắt
    for i, (dx, dy) in enumerate([(9, -4), (12, -9), (14, -13), (13, -16)]):
        cv.line(gx + 6, gy - 2, gx + dx, gy + dy, body if i % 2 else body_l)
    cv.line(gx + 6, gy - 1, gx + 15, gy - 6, body)
    # tay ông ôm ngang
    cv.rect(gx - 4, gy + 2, cx - 4, gy + 4, skin)
    cv.rect(gx - 4, gy + 4, cx - 4, gy + 4, skin_d)
    # chân gà buông xuống + nhiều cựa
    leg = rgb("#c9a060")
    for lx in (gx - 3, gx + 2):
        cv.line(lx, gy + 5, lx, gy + 12, leg)
        cv.put(lx - 1, gy + 12, leg)
        cv.put(lx + 1, gy + 12, leg)
        for k, sy in enumerate((gy + 7, gy + 9, gy + 11)):
            cv.put(lx - 1 - (k % 2), sy, rgb("#e8d2a0"))
    # vòng khoanh mực đỏ quanh chân gà
    red = rgb("#b0201a")
    for a in range(0, 340, 8):
        r = math.radians(a)
        cv.put(int(gx + math.cos(r) * 7.5), int(gy + 9 + math.sin(r) * 5.5), red)
    cv.line(gx + 7, gy + 5, gx + 12, gy + 1, red)                   # nét kéo ra
    # vết trầy + đốm mốc
    rnd = random.Random(7)
    for _ in range(5):
        x = rnd.randrange(ix0, ix1)
        y = rnd.randrange(iy0, iy1 - 6)
        for i in range(rnd.randrange(4, 10)):
            cv.put(x + i // 3, y + i, (240, 228, 200, 150))
    for _ in range(30):
        cv.put(rnd.randrange(ix0, ix1), rnd.randrange(iy0, iy1), (60, 36, 18, 90))
    # chữ viết tay ở lề dưới: "Ô Tía – 19.."
    ink = rgb("#4a3020")
    tx = x0 + 6
    for w in (5, 3, 6, 4):
        for i in range(w):
            cv.put(tx + i, y1 - 6 + (1 if (i + tx) % 3 == 0 else 0), ink)
            if i % 2 == 0:
                cv.put(tx + i, y1 - 7, ink)
        tx += w + 3
    # băng keo vàng ở hai góc trên
    for (bx, by, dx) in ((x0 - 3, y0 - 1, 1), (x1 - 8, y0 - 1, -1)):
        for i in range(12):
            for j in range(4):
                cv.put(bx + i, by + j + (i // 4) * dx * -1 + (2 if dx < 0 else 0), (235, 215, 140, 150))
    cv.border()
    cv.save("photo.png")


# ------------------------------------------------------------------ 2. lá thư viết dở

def letter():
    cv = Canvas()
    table(cv, 2)
    # phong bì nằm chéo phía sau
    env = rgb("#b88a55")
    cv.poly([(12, 50), (58, 38), (66, 66), (20, 78)], (10, 5, 2, 120))
    cv.poly([(10, 47), (56, 35), (64, 63), (18, 75)], env)
    cv.line(10, 47, 37, 60, rgb("#8f6538"))
    cv.line(56, 35, 37, 60, rgb("#8f6538"))
    cv.rect(46, 42, 52, 48, rgb("#a82820"))                         # tem đỏ
    cv.rect(47, 43, 51, 47, rgb("#d24a36"))
    cv.put(49, 45, rgb("#f0d090"))
    # tờ thư
    x0, y0, x1, y1 = 40, 5, 98, 79
    shadow(cv, x0, y0, x1, y1, (3, 3), 140)
    paper, paper_d = rgb("#eadcbc"), rgb("#d2bd94")
    rnd = random.Random(3)
    torn = [y1 - (1 if rnd.random() < 0.5 else 0) - (2 if rnd.random() < 0.2 else 0) for _ in range(x1 - x0 + 1)]
    for x in range(x0, x1 + 1):
        for y in range(y0, torn[x - x0] + 1):
            t = (y - y0) / (y1 - y0)
            c = paper
            if dither(x, y, 0.15 + 0.35 * t):
                c = paper_d
            cv.put(x, y, c)
    # nếp gấp ba khúc
    for fy in (y0 + 24, y0 + 49):
        for x in range(x0, x1 + 1):
            cv.put(x, fy, mix(cv.get(x, fy), rgb("#a88e64"), 0.55))
            cv.put(x, fy + 1, mix(cv.get(x, fy + 1), rgb("#fff4dc"), 0.5))
    # dòng chữ viết tay (mực tím than), dòng đầu thụt vào
    ink = rgb("#2c2440")
    y = y0 + 6
    line_i = 0
    while y < y1 - 18:
        x = x0 + (10 if line_i == 0 else 5)
        end = x1 - 4 - rnd.randrange(0, 8)
        while x < end:
            wlen = rnd.randrange(2, 7)
            for i in range(wlen):
                if x + i >= end:
                    break
                cv.put(x + i, y + (1 if (x + i) % 4 == 1 else 0), ink)
                if rnd.random() < 0.35:
                    cv.put(x + i, y - 1, ink)
            x += wlen + 2
        y += 5
        line_i += 1
    # vết nhòe nước ở cuối thư: chữ loang, quầng tím xám
    cx, cy = (x0 + x1) // 2 + 4, y1 - 12
    for yy in range(cy - 11, cy + 10):
        for xx in range(x0 + 2, x1 - 1):
            d = math.hypot((xx - cx) / 22.0, (yy - cy) / 10.0)
            if d < 1.0 and yy <= torn[xx - x0]:
                t = 1.0 - d
                if dither(xx, yy, t * 0.8):
                    cv.put(xx, yy, mix(cv.get(xx, yy), rgb("#6c5f86"), 0.45 + 0.3 * t))
                if d > 0.86 and d < 0.96:
                    cv.put(xx, yy, mix(cv.get(xx, yy), rgb("#7a6a58"), 0.5))
    for _ in range(14):
        xx = rnd.randrange(cx - 16, cx + 16)
        yy = rnd.randrange(cy - 7, cy + 6)
        cv.line(xx, yy, xx + rnd.randrange(2, 5), yy + rnd.randrange(-1, 2), mix(ink, rgb("#8c7fa8"), 0.5))
    # cây bút lông ngỗng / bút mực nằm cạnh
    cv.line(100, 18, 108, 60, rgb("#1e1a26"))
    cv.line(101, 18, 109, 60, rgb("#3c3450"))
    cv.put(108, 61, rgb("#c8a040"))
    cv.border()
    cv.save("letter.png")


# ------------------------------------------------------------------ 3. chiếc cựa trong rương

def spur():
    cv = Canvas()
    table(cv, 3)
    wood, wood_d, wood_l = rgb("#7a4422"), rgb("#4e2a14"), rgb("#9c5c2e")
    metal, metal_d = rgb("#8e8a7a"), rgb("#4e4a40")
    # nắp rương mở ngả ra sau
    cv.poly([(16, 34), (96, 34), (90, 6), (22, 6)], wood_d)
    cv.poly([(19, 32), (93, 32), (88, 9), (24, 9)], wood)
    for x in range(26, 90, 9):
        cv.line(x, 10, x - 2, 31, wood_d)
    cv.rect(20, 18, 92, 19, metal_d)
    # lòng rương (tối)
    cv.rect(16, 34, 96, 46, rgb("#1c0e08"))
    # khăn rằn (ca rô đen trắng) phủ trong rương và vắt ra mép
    def checker(x, y):
        return rgb("#e8e2d0") if ((x // 3) + (y // 3)) % 2 == 0 else rgb("#1e1c22")
    for y in range(36, 48):
        for x in range(20, 92):
            wave = int(math.sin(x * 0.25) * 1.5)
            if y + wave >= 37:
                cv.put(x, y, checker(x, y + wave))
    for y in range(46, 66):          # vạt khăn vắt qua mép trước
        for x in range(28 + (y - 46) // 3, 46 - (y - 46) // 4):
            cv.put(x, y, checker(x + y // 2, y))
    # thân rương phía trước
    cv.rect(14, 46, 98, 76, wood)
    for y in range(46, 77, 6):
        cv.rect(14, y, 98, y, wood_d)
    for x in range(14, 99):
        cv.put(x, 47, wood_l)
    # đai sắt + khóa
    for bx in (18, 92):
        cv.rect(bx - 2, 44, bx + 2, 76, metal_d)
        cv.rect(bx - 1, 44, bx + 1, 76, metal)
        for ry in (50, 62, 72):
            cv.put(bx, ry, rgb("#d0ccb8"))
    cv.rect(50, 50, 62, 60, metal_d)
    cv.rect(51, 51, 61, 59, rgb("#b89a48"))
    cv.rect(55, 54, 57, 57, rgb("#3a2a10"))
    # vạt khăn che một phần mặt rương (vẽ lại sau thân)
    for y in range(46, 66):
        for x in range(28 + (y - 46) // 3, 46 - (y - 46) // 4):
            cv.put(x, y, checker(x + y // 2, y))
    # quầng sáng quanh chiếc cựa
    sx, sy = 56, 26
    for y in range(sy - 16, sy + 12):
        for x in range(sx - 26, sx + 26):
            d = math.hypot((x - sx) / 26.0, (y - sy) / 14.0)
            if d < 1.0 and dither(x, y, (1.0 - d) * 0.55):
                cv.put(x, y, mix(cv.get(x, y), rgb("#ffe6a0"), 0.35 * (1.0 - d) + 0.1))
    # chiếc cựa: hình lưỡi liềm cong, gốc dày, mũi nhọn – sừng ngà chuyển hổ phách
    pts = []
    for i in range(0, 31):
        t = i / 30.0
        ang = math.radians(200 - 150 * t)
        r = 22
        thick = 6.0 * (1.0 - t) + 0.5
        pts.append((sx + math.cos(ang) * r, sy + 10 + math.sin(ang) * r * 0.75, thick))
    for (x, y, th) in pts:
        for yy in range(int(y - th), int(y + th) + 1):
            for xx in range(int(x - th * 0.7), int(x + th * 0.7) + 1):
                if math.hypot((xx - x) / max(th * 0.7, 0.5), (yy - y) / max(th, 0.5)) <= 1.0:
                    t = (yy - (y - th)) / max(2 * th, 1)
                    cv.put(xx, yy, mix(rgb("#fff0cc"), rgb("#c07a2a"), min(1.0, t * 1.1)))
    for (x, y, th) in pts[::2]:
        cv.put(int(x), int(y - th), rgb("#fffbe8"))              # viền sáng
        cv.put(int(x), int(y + th), rgb("#7a4a1a"))              # viền tối
    # dấu khắc trên gốc cựa: hình chữ thập có chín chấm
    # dấu khắc dọc thân cựa: chín vạch nhỏ (chín cựa)
    carve = rgb("#6a3612")
    for i in range(9):
        x, y, th = pts[3 + i * 2]
        cv.put(int(x), int(y - th * 0.2), carve)
        cv.put(int(x), int(y + th * 0.3), carve)
    # lấp lánh
    for (lx, ly) in ((sx - 18, sy - 8), (sx + 16, sy - 10), (sx + 4, sy - 14)):
        cv.put(lx, ly, rgb("#fffbe0"))
        cv.put(lx - 1, ly, rgb("#ffe9a0"))
        cv.put(lx + 1, ly, rgb("#ffe9a0"))
        cv.put(lx, ly - 1, rgb("#ffe9a0"))
        cv.put(lx, ly + 1, rgb("#ffe9a0"))
    cv.border()
    cv.save("spur.png")


# ------------------------------------------------------------------ 4. lời kể của ông câu cá

def fisher():
    cv = Canvas()
    rnd = random.Random(4)
    horizon = 40
    sky_top, sky_bot = rgb("#0c1030"), rgb("#2c2c5a")
    for y in range(horizon):
        t = y / horizon
        for x in range(W):
            c = mix(sky_top, sky_bot, t)
            if dither(x, y, t * 0.4):
                c = mix(c, rgb("#3a3466"), 0.4)
            cv.put(x, y, c)
    for _ in range(40):
        cv.put(rnd.randrange(W), rnd.randrange(horizon - 8), rgb("#e8e4ff") if rnd.random() < 0.3 else rgb("#8c88c0"))
    # trăng
    mx, my = 82, 13
    for y in range(my - 12, my + 13):
        for x in range(mx - 12, mx + 13):
            d = math.hypot(x - mx, y - my)
            if d < 6.5:
                cv.put(x, y, rgb("#f6eec8") if d < 5.5 else rgb("#d8cfa0"))
            elif d < 12 and dither(x, y, (12 - d) / 12 * 0.5):
                cv.put(x, y, mix(cv.get(x, y), rgb("#5a5a90"), 0.6))
    cv.put(mx - 2, my - 1, rgb("#d8cfa0"))
    cv.put(mx + 1, my + 2, rgb("#d8cfa0"))
    # bờ xa: hàng dừa đen
    far = rgb("#0a0a1c")
    for x in range(W):
        h = 3 + int(2 * math.sin(x * 0.15))
        cv.rect(x, horizon - h, x, horizon, far)
    for px_ in (12, 30, 47, 66, 98):
        top = horizon - 14 - rnd.randrange(0, 5)
        cv.line(px_, horizon - 2, px_ + 2, top, far)
        for a in range(-160, 0, 30):
            r = math.radians(a)
            for k in range(1, 7):
                cv.put(px_ + 2 + int(math.cos(r) * k), top + int(math.sin(r) * k * 0.5) + (k * k) // 10, far)
    # mặt sông + bóng trăng
    for y in range(horizon + 1, H):
        t = (y - horizon) / (H - horizon)
        for x in range(W):
            c = mix(rgb("#1a1c44"), rgb("#0c0e26"), t)
            if (y + x // 7) % 5 == 0 and rnd.random() < 0.25:
                c = mix(c, rgb("#3c3c78"), 0.6)
            cv.put(x, y, c)
    for y in range(horizon + 2, H - 6, 2):
        w = 3 + (y - horizon) // 3 + rnd.randrange(0, 3)
        off = rnd.randrange(-2, 3)
        cv.rect(mx - w // 2 + off, y, mx + w // 2 + off, y, rgb("#d8cf9a") if y < horizon + 14 else rgb("#9a9270"))
    # bờ gần (góc trái dưới): đất + cỏ
    bank = rgb("#141008")
    cv.poly([(0, 56), (30, 58), (48, 66), (58, 84), (0, 84)], bank)
    for x in range(0, 54, 2):
        h = rnd.randrange(2, 6)
        base = 57 + int(x * 0.18) if x < 30 else 58 + (x - 30) // 2
        cv.line(x, base, x + rnd.randrange(-1, 2), base - h, rgb("#1e2a12"))
    # ông câu cá ngồi ghế đẩu, đội nón lá
    ox, oy = 26, 52
    coat, coat_l = rgb("#2a2a30"), rgb("#44444e")
    skin = rgb("#8a6040")
    cv.rect(ox - 3, oy + 2, ox + 3, oy + 4, rgb("#3a2614"))       # ghế đẩu
    cv.line(ox - 3, oy + 5, ox - 4, oy + 9, rgb("#3a2614"))
    cv.line(ox + 3, oy + 5, ox + 4, oy + 9, rgb("#3a2614"))
    cv.poly([(ox - 5, oy + 2), (ox + 4, oy + 2), (ox + 3, oy - 9), (ox - 4, oy - 9)], coat)  # thân (khom lưng)
    cv.line(ox - 4, oy - 8, ox - 5, oy + 1, coat_l)
    cv.poly([(ox + 2, oy + 1), (ox + 10, oy + 2), (ox + 10, oy + 4), (ox + 2, oy + 4)], coat)  # đùi
    cv.line(ox + 10, oy + 4, ox + 11, oy + 9, coat)                # cẳng chân
    cv.ellipse(ox + 1, oy - 11, 2.5, 2.5, skin)                    # mặt
    cv.poly([(ox - 7, oy - 11), (ox + 9, oy - 11), (ox + 1, oy - 19)], rgb("#c8b47a"))  # nón lá
    cv.line(ox - 7, oy - 11, ox + 9, oy - 11, rgb("#8a7a4a"))
    cv.line(ox + 1, oy - 19, ox + 5, oy - 13, rgb("#e6d6a0"))
    cv.line(ox + 3, oy - 7, ox + 9, oy - 5, coat)                  # tay cầm cần
    # cần câu + dây
    rod_end = (ox + 46, oy - 26)
    cv.line(ox + 8, oy - 5, rod_end[0], rod_end[1], rgb("#7a5a30"))
    for i in range(0, 21):
        t = i / 20.0
        x = rod_end[0] + (rod_end[0] + 8 - rod_end[0]) * t
        y = rod_end[1] + (horizon + 12 - rod_end[1]) * t + math.sin(t * math.pi) * 3
        cv.put(int(x), int(y), rgb("#8c8cae"))
    cv.ellipse(rod_end[0] + 8, horizon + 12, 2, 0.6, rgb("#5a5a9a"))  # vòng nước ở phao
    cv.put(rod_end[0] + 8, horizon + 11, rgb("#e04030"))             # phao đỏ
    # đèn dầu + quầng sáng ấm
    lx, ly = 12, 58
    for y in range(ly - 16, ly + 14):
        for x in range(lx - 18, lx + 20):
            d = math.hypot((x - lx) / 18.0, (y - ly) / 14.0)
            if d < 1.0 and dither(x, y, (1.0 - d) * 0.7):
                cv.put(x, y, mix(cv.get(x, y), rgb("#ffb050"), 0.28 * (1.0 - d) + 0.06))
    cv.rect(lx - 2, ly - 2, lx + 2, ly + 3, rgb("#4a3a20"))
    cv.rect(lx - 1, ly - 1, lx + 1, ly + 2, rgb("#ffd070"))
    cv.put(lx, ly - 1, rgb("#fff4c0"))
    cv.rect(lx - 2, ly - 4, lx + 2, ly - 3, rgb("#2a2010"))
    # khói thuốc của ông bay lên
    for i in range(10):
        cv.put(ox + 4 + int(math.sin(i * 0.8) * 2), oy - 13 - i * 2, (180, 180, 210, 90 - i * 7))
    # viền mờ (vignette) như ký ức
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
            if d > 0.86 and dither(x, y, min(1.0, (d - 0.86) * 3.0)):
                cv.put(x, y, mix(cv.get(x, y), rgb("#05040c"), 0.7))
    cv.border()
    cv.save("fisher.png")


if __name__ == "__main__":
    photo()
    letter()
    spur()
    fisher()
