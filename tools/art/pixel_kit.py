"""Bộ vẽ pixel dùng chung cho các công cụ tools/art/build_garage.py, build_brawl_race.py, build_racetrack.py.

Ý chính: mỗi bộ phận là một MẶT NẠ (vẽ bằng đa giác / spline / vòng tròn), rồi "đóng dấu" lên lớp với một dải màu
(ramp, sáng → tối): đổ bóng theo vị trí trong hình (nắng chiếu từ trên-trái), mép trên 1 px sáng nhất, mép dưới tối
nhất, vùng chuyển tông có chấm dither 2×2 (giống tranh Aseprite của chủ dự án) và viền tối bao quanh từng bộ phận
(bộ phận vẽ sau đè lên bộ phận trước, viền của nó tách hai bộ phận).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

OL = (20, 19, 28, 255)


def rgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3)) + (255,)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (c[3] if len(c) > 3 else 255,)


def ramp_of(base, n=5, light=1.32, dark=0.5):
    """Dải n tông từ một màu: sáng (light×) → tối (dark×)."""
    out = []
    for i in range(n):
        k = light + (dark - light) * i / (n - 1)
        out.append(shade(base, k))
    return out


class Layer:
    def __init__(self, w, h):
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.w, self.h = w, h

    def px(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), c)

    def poly(self, pts, c):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=c)

    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle((round(x0), round(y0), round(x1), round(y1)), fill=c)

    def line(self, a, b, c, w=1):
        self.d.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], fill=c, width=w)

    def lines(self, pts, c, w=1):
        self.d.line([(round(x), round(y)) for x, y in pts], fill=c, width=w, joint="curve")

    def ellipse(self, cx, cy, rx, ry, c):
        self.d.ellipse((round(cx - rx), round(cy - ry), round(cx + rx), round(cy + ry)), fill=c)

    def disc(self, cx, cy, r, c):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.px(x, y, c)

    def ring(self, cx, cy, r0, r1, c):
        for y in range(int(cy - r1 - 1), int(cy + r1 + 2)):
            for x in range(int(cx - r1 - 1), int(cx + r1 + 2)):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r0 <= d <= r1:
                    self.px(x, y, c)

    def arr(self):
        return np.array(self.img)

    def set_arr(self, a):
        self.img = Image.fromarray(a, "RGBA")
        self.d = ImageDraw.Draw(self.img)


def mask_of(layer):
    return layer.arr()[..., 3] > 0


def bevel(layer, light, mid, dark, top=2, bottom=2, region=None):
    """Tô phần có hình (hoặc region) thành 3 tông: mép trên sáng, thân giữa, mép dưới tối."""
    a = layer.arr()
    m = a[..., 3] > 0 if region is None else region
    up = np.zeros_like(m)
    dn = np.zeros_like(m)
    for k in range(1, top + 1):
        up[k:, :] |= ~m[:-k, :]
    for k in range(1, bottom + 1):
        dn[:-k, :] |= ~m[k:, :]
    a[m] = mid
    a[m & dn] = dark
    a[m & up] = light
    layer.set_arr(a)


def outline(layer, color=OL):
    a = layer.arr()
    solid = a[..., 3] > 0
    edge = dilate(solid) & ~solid
    a[edge] = color
    layer.set_arr(a)


def clip(layer, mask):
    a = layer.arr()
    a[~mask] = 0
    layer.set_arr(a)


def dilate(m, diag=False):
    e = m.copy()
    e[1:, :] |= m[:-1, :]
    e[:-1, :] |= m[1:, :]
    e[:, 1:] |= m[:, :-1]
    e[:, :-1] |= m[:, 1:]
    if diag:
        e[1:, 1:] |= m[:-1, :-1]
        e[:-1, :-1] |= m[1:, 1:]
        e[1:, :-1] |= m[:-1, 1:]
        e[:-1, 1:] |= m[1:, :-1]
    return e


def erode(m):
    return ~dilate(~m)


# ------------------------------------------------------------------ mặt nạ

class Mask:
    """Mặt nạ vẽ bằng ImageDraw (L), đọc ra np.bool_."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("L", (w, h), 0)
        self.d = ImageDraw.Draw(self.img)

    def poly(self, pts, v=255):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=v)
        return self

    def rect(self, x0, y0, x1, y1, v=255):
        self.d.rectangle((round(x0), round(y0), round(x1), round(y1)), fill=v)
        return self

    def ellipse(self, cx, cy, rx, ry, v=255):
        self.d.ellipse((round(cx - rx), round(cy - ry), round(cx + rx), round(cy + ry)), fill=v)
        return self

    def line(self, pts, w=1, v=255):
        self.d.line([(round(x), round(y)) for x, y in pts], fill=v, width=w, joint="curve")
        return self

    def disc(self, cx, cy, r, v=255):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        m = (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r
        a = np.array(self.img)
        a[m] = v
        self.img = Image.fromarray(a, "L")
        self.d = ImageDraw.Draw(self.img)
        return self

    def ring(self, cx, cy, r0, r1, a0=None, a1=None, v=255):
        """Vành khăn r0..r1; a0..a1 (độ, 0 = phải, 90 = xuống) để cắt cung."""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
        d = np.hypot(dx, dy)
        m = (d >= r0) & (d <= r1)
        if a0 is not None:
            ang = (np.degrees(np.arctan2(dy, dx)) + 360.0) % 360.0
            lo, hi = a0 % 360.0, a1 % 360.0
            m &= (ang >= lo) & (ang <= hi) if lo <= hi else ((ang >= lo) | (ang <= hi))
        a = np.array(self.img)
        a[m] = v
        self.img = Image.fromarray(a, "L")
        self.d = ImageDraw.Draw(self.img)
        return self

    def tube(self, pts, w):
        """Ống (đường gấp khúc dày w), đầu tròn."""
        self.line(pts, w)
        for x, y in (pts[0], pts[-1]):
            self.disc(x, y, w / 2.0)
        return self

    def spline(self, pts, closed=True, steps=8):
        return self.poly(catmull(pts, closed, steps))

    def arr(self):
        return np.array(self.img) > 0


def catmull(pts, closed=True, steps=8):
    """Đường cong Catmull-Rom đi qua các điểm (để vẽ thân xe tròn trịa)."""
    p = list(pts)
    n = len(p)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = p[(i - 1) % n] if closed or i > 0 else p[0]
        p1 = p[i]
        p2 = p[(i + 1) % n]
        p3 = p[(i + 2) % n] if closed or i + 2 < n else p[-1]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(p[-1])
    return out


# ------------------------------------------------------------------ đổ bóng

BAYER = np.array([[0, 2], [3, 1]]) / 4.0


def _runs(m):
    """Số px liên tục trong hình tính tới mép trên/dưới/trái/phải (để biết vị trí tương đối trong hình)."""
    h, w = m.shape
    up = np.zeros((h, w), np.int32)
    dn = np.zeros((h, w), np.int32)
    lf = np.zeros((h, w), np.int32)
    rt = np.zeros((h, w), np.int32)
    for y in range(h):
        up[y] = np.where(m[y], (up[y - 1] if y > 0 else 0) + 1, 0)
    for y in range(h - 1, -1, -1):
        dn[y] = np.where(m[y], (dn[y + 1] if y < h - 1 else 0) + 1, 0)
    for x in range(w):
        lf[:, x] = np.where(m[:, x], (lf[:, x - 1] if x > 0 else 0) + 1, 0)
    for x in range(w - 1, -1, -1):
        rt[:, x] = np.where(m[:, x], (rt[:, x + 1] if x < w - 1 else 0) + 1, 0)
    return up, dn, lf, rt


def shade_map(m, kx=0.25, ky=0.75):
    """0 (sáng, trên-trái) → 1 (tối, dưới-phải) cho từng px của mặt nạ."""
    up, dn, lf, rt = _runs(m)
    v = (up - 1) / np.maximum(up + dn - 2, 1)
    hz = (lf - 1) / np.maximum(lf + rt - 2, 1)
    s = ky * v + kx * hz
    return np.clip(s, 0.0, 1.0), up, dn


def stamp(layer, m, ramp, edge=True, kx=0.25, ky=0.75, dither=True, rim=True, spec=None, cuts=None):
    """Đóng dấu bộ phận: viền tối (edge) + đổ bóng theo ramp (sáng → tối).
    spec: (vị trí 0..1, màu) – một dải bóng loáng (vd. crôm, sơn bóng)."""
    if not m.any():
        return
    a = layer.arr()
    if edge:
        ring = dilate(m) & ~m
        a[ring] = OL
    s, up, dn = shade_map(m, kx, ky)
    n = len(ramp)
    if cuts is None:
        cuts = [i / n for i in range(1, n)]
    idx = np.zeros(s.shape, np.int32)
    h, w = s.shape
    th = np.tile(BAYER, (h // 2 + 1, w // 2 + 1))[:h, :w] if dither else np.full((h, w), 0.5)
    for c in cuts:
        # dither trong ±0.04 quanh ngưỡng
        idx += (s > c + (th - 0.5) * 0.08).astype(np.int32)
    idx = np.clip(idx, 0, n - 1)
    col = np.array(ramp, np.uint8)[idx]
    if rim:
        col[(up == 1) & m] = ramp[0]
        col[(dn == 1) & m] = ramp[-1]
    if spec is not None:
        pos, c = spec
        band = (np.abs(s - pos) < 0.06) & (up > 1) & (dn > 1)
        col[band] = c
    a[m] = col[m]
    layer.set_arr(a)


def paste(dst, src):
    dst.img.alpha_composite(src.img)
    dst.d = ImageDraw.Draw(dst.img)


def flip_x(layer):
    n = Layer(layer.w, layer.h)
    n.img = layer.img.transpose(Image.FLIP_LEFT_RIGHT)
    n.d = ImageDraw.Draw(n.img)
    return n


# ------------------------------------------------------------------ bảng màu chung (hợp tranh tiệm)

CHROME = [rgb("f6f8ff"), rgb("c9d0e0"), rgb("8d95ab"), rgb("5c6278"), rgb("a9b1c6")]
ALU = [rgb("d6d9e0"), rgb("b2b6c2"), rgb("8b8f9e"), rgb("666a7a"), rgb("474a58")]
BLACKP = [rgb("62647a"), rgb("44465a"), rgb("33343f"), rgb("25262f")]
TIRE = [rgb("55535f"), rgb("3a3843"), rgb("2a2931"), rgb("1d1c23")]
SEAT = [rgb("5a5462"), rgb("3c3744"), rgb("2b2731"), rgb("1e1b23")]
PAINT = [rgb("ffffff"), rgb("e9e9e9"), rgb("c4c4c4"), rgb("9a9a9a"), rgb("707070")]
CREAMR = [rgb("fbf1d8"), rgb("ecdcb6"), rgb("d2bd92"), rgb("ad9670")]
RED_A = [rgb("ff8a6e"), rgb("e2463a"), rgb("b02a28"), rgb("761a1e")]
GOLD_A = [rgb("fff0a0"), rgb("f2c850"), rgb("c89430"), rgb("8a5e1c")]
BLUE_A = [rgb("9ad0ff"), rgb("4a8ae0"), rgb("2c56a8"), rgb("1c3470")]
TI = [rgb("f2d8a0"), rgb("d8a050"), rgb("a04ab8"), rgb("4a56d0"), rgb("283478")]
SKIN = [rgb("f2c8a0"), rgb("d8a074"), rgb("b07a52"), rgb("80533a")]
DENIM = [rgb("7ea2d8"), rgb("4f74b4"), rgb("37548a"), rgb("243a62")]
LAMP = [rgb("fffbe0"), rgb("ffe88a"), rgb("e8c050")]
TAIL = [rgb("ffb0a0"), rgb("ff4a3c"), rgb("b8201e")]
AMBER = [rgb("ffe0a0"), rgb("ffa030"), rgb("c86a10")]
