"""Sinh hình đi 4 hướng (+ áo mưa) cho NPC đi bộ trên bản đồ (chủ dự án 2026-12-17: "làm cho các npc có 4 chiều đi như
nhân vật chính", "1 số mặc áo mưa").

NPC bản đồ chỉ có một hình đứng nhìn thẳng (game/art/world_map/people_atlas.png qua people.json; người đi chợ ở
game/art/world_map/shoppers.png). Script này giữ đúng người đó (màu da, tóc, nón, áo, quần) và dựng thêm:
  • xuống (nhìn thẳng): 4 khung bước – chân nhấc luân phiên, tay đưa, thân nhún 1 px;
  • lên (quay lưng): mặt thành tóc (hoặc da đầu nếu đầu trọc / tóc tối dưới nón lá), xoá chi tiết trước ngực;
  • ngang (phải; trái = lật): đầu nửa sau thành tóc + mũi nhô, thân hẹp lại, một tay đánh qua lại, hai chân sải chéo;
  • áo mưa: cùng 16 khung, thân + đùi phủ áo mưa nhựa (vàng/xanh/lá/hồng, 3 sắc độ + vệt bóng), mũ trùm nếu không đội nón lá.
Mọi phần được ghép từ lòng hình (đã bóc viền) rồi viền lại 1 px bằng màu viền gốc → không lộ vết cắt.

Ra: game/art/world_map/npc_walk.png – mỗi người một hàng ô CW×CH: [xuống 0-3, lên 4-7, trái 8-11, phải 12-15,
    áo mưa: +16] ; chân ở (FOOT_X, FOOT_Y) của ô. game/art/world_map/npc_walk.json: {"cell", "foot", "frames",
    "rows": {id: hàng}} – id người đi bộ = id trong people.json, người đi chợ = "shopper_<hàng>".
Chạy: python tools/art/build_npc_walk.py [--preview <file.png>]
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
WM = os.path.join(ROOT, "game", "art", "world_map")
CW, CH = 32, 54
FOOT_X, FOOT_Y = 16, 52
FRAMES = 16
SKIP_IDS = {"NV_dam_trang_o_nha_vuon", "NV_non_den_jean_goi_dien", "NV_vest_ca_vat_do_o_san_den"}  # có chu kỳ đi thật
COATS = [  # (sáng, giữa, tối)
    ((252, 226, 92), (234, 190, 46), (176, 128, 30)),
    ((120, 186, 240), (66, 136, 214), (40, 86, 160)),
    ((140, 214, 110), (82, 168, 76), (46, 116, 56)),
    ((246, 150, 180), (220, 96, 140), (160, 58, 100)),
]
HAIR_DEFAULT = (52, 38, 36)


# ----------------------------------------------------------------------------------------------- tiện ích màu

def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def shade(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))), max(0, min(255, int(c[2] * k))))


def is_skin_like(c):
    r, g, b = c
    return r > 120 and r >= g >= b - 6 and r - b > 34 and r - g < 110 and lum(c) > 95


class Grid:
    """Ảnh nhỏ dạng dict (x, y) → (r, g, b) cho lòng hình."""

    def __init__(self):
        self.px = {}

    def put(self, x, y, c):
        self.px[(x, y)] = c

    def get(self, x, y):
        return self.px.get((x, y))


# ----------------------------------------------------------------------------------------------- phân tích người

class Person:
    def __init__(self, img: Image.Image):
        img = img.convert("RGBA")
        bbox = img.getbbox()
        img = img.crop(bbox)
        self.w, self.h = img.size
        a = img.load()
        opaque = {(x, y) for y in range(self.h) for x in range(self.w) if a[x, y][3] > 40}
        col = {(x, y): a[x, y][:3] for (x, y) in opaque}

        def edge(x, y):
            return any((x + dx, y + dy) not in opaque for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

        outline = {p for p in opaque if edge(*p) and lum(col[p]) < 95}
        dark = [col[p] for p in outline]
        dark.sort(key=lum)
        self.outline_col = dark[len(dark) // 2] if dark else (40, 30, 36)
        self.inner = {p: col[p] for p in opaque if p not in outline}
        # các viền tối còn sót bên trong (đường chia tay/chân) vẫn nằm trong inner – giữ nguyên
        self.cx = self.w // 2
        self._segment()

    # -- hàng nào là đầu / thân / chân
    def row_span(self, y, src=None):
        src = self.inner if src is None else src
        xs = [x for (x, yy) in src if yy == y]
        return (min(xs), max(xs)) if xs else None

    def _segment(self):
        h = self.h
        inner = self.inner
        head_zone = int(h * 0.5)
        # nón rộng (nón lá rơm cùng tông da): màu ở các hàng trên cùng khi hàng đó rộng hơn mặt ≥ 5 px → loại khỏi màu da
        hat_cols = set()
        ref = self.row_span(int(h * 0.32))
        ref_w = (ref[1] - ref[0]) if ref else self.w
        for yy in range(0, int(h * 0.24)):
            sp = self.row_span(yy)
            if sp and (sp[1] - sp[0]) >= ref_w + 5:
                for (x, y), c in inner.items():
                    if y <= yy:
                        hat_cols.add(c)
        skins = {}
        # da = màu giống da phổ biến nhất ở GIỮA mặt (cột giữa ±2, 12–45 % chiều cao) – tóc nâu dài hai bên không lẫn
        for (x, y), c in inner.items():
            if int(h * 0.12) <= y < int(h * 0.45) and abs(x - self.w // 2) <= 2 and is_skin_like(c) \
                    and not any(dist(c, hc) < 30 for hc in hat_cols):
                skins[c] = skins.get(c, 0) + 1
        if not skins:
            for (x, y), c in inner.items():
                if y < head_zone and is_skin_like(c) and c not in hat_cols:
                    skins[c] = skins.get(c, 0) + 1
        self.skin = max(skins, key=skins.get) if skins else (230, 180, 140)
        self.skin_set = {c for c in skins if dist(c, self.skin) < 70}

        def skin(c):
            # cả sắc độ tối/sáng của da (bóng dưới cằm, má) – cùng tông, lệch độ sáng
            if c is None or c in hat_cols:
                return False
            if c in self.skin_set or dist(c, self.skin) < 46:
                return True
            if not is_skin_like(c) and not (c[0] > c[1] > c[2] and c[0] - c[2] > 40 and lum(c) > 80):
                return False
            k = lum(c) / max(1.0, lum(self.skin))
            return dist(c, shade(self.skin, k)) < 60 and 0.6 < k < 1.25

        self.is_skin = skin
        # mặt: hàng đầu tiên có da ở giữa (±2 cột)
        face_top = None
        for y in range(head_zone):
            if any(skin(inner.get((self.cx + d, y))) for d in (-2, -1, 0, 1)):
                face_top = y
                break
        if face_top is None:
            face_top = int(h * 0.18)
        self.face_top = face_top
        # cằm/cổ: dò cột giữa xuống, còn da (cho phép 5 hàng đầu có mắt/kính/miệng)
        y = face_top
        last_skin = face_top
        while y < head_zone + 4:
            row = [inner.get((self.cx + d, y)) for d in (-1, 0, 1)]
            if any(skin(c) for c in row):
                last_skin = y
            elif y > face_top + 6:
                break
            y += 1
        # vai: hàng đầu tiên (dưới mặt ≥ 4 hàng) có ≥ 3 điểm màu áo (lấy mẫu ở bụng); không có thì hàng rộng hơn mặt ≥ 4 px
        lr0 = max(5, min(12, round(h * 0.26)))
        belly = {}
        for (x, y), c in inner.items():
            if h - lr0 - 6 <= y < h - lr0 and abs(x - self.w // 2) <= 3 and not skin(c):
                belly[c] = belly.get(c, 0) + 1
        shirt_hint = sorted(belly, key=belly.get, reverse=True)[:2]
        fs = self.row_span(face_top + 2)
        face_w = (fs[1] - fs[0]) if fs else 8
        shoulder = None
        for yy in range(face_top + 5, head_zone + 6):
            n = sum(1 for x in range(self.w) if inner.get((x, yy)) is not None
                    and any(dist(inner[(x, yy)], c) < 40 for c in shirt_hint))
            if n >= 3:
                shoulder = yy
                break
        if shoulder is None:
            for yy in range(face_top + 5, head_zone + 6):
                sp = self.row_span(yy)
                if sp and (sp[1] - sp[0]) >= face_w + 4:
                    shoulder = yy
                    break
        if shoulder is not None:
            self.head_bottom = shoulder - 1
        else:
            self.head_bottom = max(last_skin, face_top + 5)
        self.torso_top = self.head_bottom + 1
        lr = max(5, min(12, round(h * 0.26)))
        self.leg_top = h - lr
        if self.leg_top <= self.torso_top + 4:
            self.leg_top = self.torso_top + 5
        # tóc: màu ở hàng ngay trên mặt; nón rộng (rộng hơn mặt ≥ 4) → tóc tối mặc định
        top_rows = [self.row_span(yy) for yy in range(0, face_top)]
        face_span = self.row_span(face_top + 2) or (self.cx - 5, self.cx + 5)
        widest = max(((s[1] - s[0]) for s in top_rows if s), default=0)
        self.wide_hat = widest >= (face_span[1] - face_span[0]) + 4
        above = inner.get((self.cx, face_top - 1)) if face_top > 0 else None
        if self.wide_hat:
            self.hair = HAIR_DEFAULT
        elif above is None or skin(above):
            self.hair = None  # đầu trọc
        else:
            # màu tóc = màu phổ biến nhất (không phải da) trong vài hàng trên mặt
            cnt = {}
            for (x, yy), c in inner.items():
                if face_top - 4 <= yy < face_top and not skin(c):
                    cnt[c] = cnt.get(c, 0) + 1
            self.hair = max(cnt, key=cnt.get) if cnt else HAIR_DEFAULT
        # tay: cột ngoài cùng của thân
        spans = [self.row_span(yy) for yy in range(self.torso_top + 1, self.leg_top - 1)]
        spans = [s for s in spans if s]
        self.torso_l = min(s[0] for s in spans) if spans else self.cx - 6
        self.torso_r = max(s[1] for s in spans) if spans else self.cx + 6
        tw = self.torso_r - self.torso_l + 1
        self.arm_w = max(2, min(4, round(tw * 0.2)))
        # màu áo chính (để xoá chi tiết khi quay lưng/ngang)
        cnt = {}
        for (x, y), c in inner.items():
            if self.torso_top + 1 <= y < self.leg_top and self.torso_l + self.arm_w <= x <= self.torso_r - self.arm_w:
                if not skin(c):
                    cnt[c] = cnt.get(c, 0) + 1
        top = sorted(cnt, key=cnt.get, reverse=True)
        self.shirt = top[0] if top else (200, 200, 200)
        self.shirt_cols = [c for c in top[:3] if dist(c, self.shirt) < 120] or [self.shirt]
        # tóc dài: các hàng thân mà mép ngoài còn màu tóc
        self.long_hair_rows = []
        if self.hair is not None and not self.wide_hat:
            for y in range(self.torso_top, self.leg_top):
                edge = [inner.get((x, y)) for x in (self.torso_l, self.torso_l + 1, self.torso_r, self.torso_r - 1)]
                if any(c is not None and dist(c, self.hair) < 50 for c in edge):
                    self.long_hair_rows.append(y)
                else:
                    break

    # -- các phần (toạ độ gốc) ------------------------------------------------------------------------------
    def part(self, y0, y1, x0=None, x1=None):
        out = {}
        for (x, y), c in self.inner.items():
            if y0 <= y <= y1 and (x0 is None or x0 <= x <= x1):
                out[(x, y)] = c
        return out

    def clean_shirt(self, px, keep_arms=True):
        """Xoá chi tiết trước ngực (nút, logo, dây túi, cổ áo hở da) → màu áo gần nhất."""
        out = {}
        for (x, y), c in px.items():
            in_arm = x < self.torso_l + self.arm_w or x > self.torso_r - self.arm_w
            if self.torso_top <= y < self.leg_top and not (keep_arms and in_arm):
                hair = self.hair is not None and y in self.long_hair_rows and dist(c, self.hair) < 50
                if in_arm and self.is_skin(c):
                    pass  # cánh tay trần (áo ngắn tay) giữ da
                elif hair:
                    pass
                elif self.is_skin(c) or min(dist(c, s) for s in self.shirt_cols) > 60:
                    c = min(self.shirt_cols, key=lambda s: dist(s, c))
            out[(x, y)] = c
        return out


# ----------------------------------------------------------------------------------------------- dựng khung

def outline(px, col):
    """Thêm viền 1 px (4 hướng) quanh vùng px."""
    out = dict(px)
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px:
                out[q] = col
    return out


def shift(px, dx, dy):
    return {(x + dx, y + dy): c for (x, y), c in px.items()}


def shear(px, y0, y1, amount):
    """Lệch ngang tăng dần từ y0 (0) tới y1 (amount)."""
    out = {}
    span = max(1, y1 - y0)
    for (x, y), c in px.items():
        t = (y - y0) / span
        out[(x + round(amount * t), y)] = c
    return out


def layer(base, top):
    out = dict(base)
    out.update(top)
    return out


def front_frames(p: Person, back=False):
    """Khung đi xuống (nhìn thẳng) hoặc lên (quay lưng): [bước T, chụm, bước P, chụm]."""
    head = p.part(0, p.head_bottom)
    body = p.part(p.torso_top, p.leg_top - 1)
    legs = p.part(p.leg_top, p.h - 1)
    # tay kéo dài xuống tới hàng chân: phần cột ngoài cùng thuộc rows chân là bàn tay
    if back:
        head = back_head(p, head)
        body = p.clean_shirt(body, keep_arms=False)
        # tóc dài xoã sau lưng
        for y in p.long_hair_rows:
            for x in range(p.torso_l + 1, p.torso_r):
                if (x, y) in body and not p.is_skin(body[(x, y)]):
                    body[(x, y)] = p.hair if y < p.long_hair_rows[-1] else shade(p.hair, 0.8)
        body = {(p.w - 1 - x, y): c for (x, y), c in body.items()}
        legs = {(p.w - 1 - x, y): c for (x, y), c in legs.items()}
        head = {(p.w - 1 - x, y): c for (x, y), c in head.items()}
    cx = p.cx
    left_leg = {k: v for k, v in legs.items() if k[0] < cx}
    right_leg = {k: v for k, v in legs.items() if k[0] >= cx}
    hand_l = {k: v for k, v in legs.items() if k[0] < p.torso_l + p.arm_w and k[1] < p.leg_top + 4}
    hand_r = {k: v for k, v in legs.items() if k[0] > p.torso_r - p.arm_w and k[1] < p.leg_top + 4}
    arm_l = {k: v for k, v in body.items() if k[0] < p.torso_l + p.arm_w}
    arm_r = {k: v for k, v in body.items() if k[0] > p.torso_r - p.arm_w}
    core = {k: v for k, v in body.items() if k not in arm_l and k not in arm_r}
    left_leg = {k: v for k, v in left_leg.items() if k not in hand_l}
    right_leg = {k: v for k, v in right_leg.items() if k not in hand_r}
    frames = []
    for f in range(4):
        bob = 1 if f in (0, 2) else 0
        lift_l = 1 if f == 2 else 0  # khung 0: chân phải nhấc; khung 2: chân trái
        lift_r = 1 if f == 0 else 0
        px = {}
        ll = shift(left_leg, 0, -lift_l)
        rl = shift(right_leg, 0, -lift_r)
        # chân nhấc: mất hàng trên cùng (khuất dưới thân), bàn chân lên 1 px
        px = layer(px, ll)
        px = layer(px, rl)
        up = {k: v for k, v in layer(head, core).items()}
        up = shift(up, 0, bob)
        al = shift(layer(arm_l, hand_l), 0, bob + (1 if f == 0 else (-1 if f == 2 else 0)))
        ar = shift(layer(arm_r, hand_r), 0, bob + (1 if f == 2 else (-1 if f == 0 else 0)))
        px = layer(px, up)
        px = layer(px, al)
        px = layer(px, ar)
        frames.append(px)
    return frames


def hair_tex(p: Person, head, x, y):
    """Màu tóc ở (x, y) lấy theo vân tóc phía trên mặt (lặp lại các hàng tóc) – không ra mảng phẳng như mặt nạ."""
    rows = [yy for yy in range(max(0, p.face_top - 3), p.face_top)]
    if p.hair is None or p.wide_hat or not rows:
        return p.hair or p.skin
    yy = rows[(y - p.face_top) % len(rows)]
    for xx in (x, x - 1, x + 1, p.cx):
        c = head.get((xx, yy))
        if c is not None and not p.is_skin(c) and dist(c, p.hair) < 90:
            return c
    return p.hair


def back_head(p: Person, head):
    """Đầu nhìn từ sau: mặt → tóc (vân tóc lặp xuống) hoặc da đầu trơn; giữ hàng cổ."""
    out = {}
    neck_from = p.head_bottom - 1
    for (x, y), c in head.items():
        if p.face_top <= y < neck_from:
            if p.hair is None:
                c = p.skin if y < neck_from - 1 else shade(p.skin, 0.88)  # đầu trọc: da trơn
            elif dist(c, p.hair) > 70 or p.is_skin(c):  # da, mắt, kính, môi, má hồng → tóc
                c = hair_tex(p, head, x, y)
                if y == neck_from - 1:
                    c = shade(c, 0.82)
        out[(x, y)] = c
    return out


def side_head(p: Person, head):
    """Đầu nhìn ngang (quay phải): nửa trái thành tóc, nửa phải giữ mặt + mũi nhô 1 px."""
    out = {}
    cx = p.cx
    eye_row = None
    for (x, y), c in head.items():
        if p.face_top <= y < p.head_bottom - 1 and x >= cx and lum(c) < 80:
            eye_row = y if eye_row is None else min(eye_row, y)
    for (x, y), c in head.items():
        if p.face_top <= y < p.head_bottom - 1 and x < cx:
            if p.hair is None:
                c = p.skin
            elif dist(c, p.hair) > 70 or p.is_skin(c):
                c = hair_tex(p, head, x, y)
        out[(x, y)] = c
    # mũi
    if eye_row is not None:
        ny = eye_row + 2
        span = [x for (x, y) in out if y == ny]
        if span and p.face_top <= ny < p.head_bottom - 1:
            out[(max(span) + 1, ny)] = p.skin
    return out


def side_frames(p: Person):
    """Khung đi ngang quay phải: [sải, chụm, sải (đổi chân), chụm]."""
    cx = p.cx
    head = side_head(p, p.part(0, p.head_bottom))
    body = p.clean_shirt(p.part(p.torso_top, p.leg_top - 1), keep_arms=False)
    tw = p.torso_r - p.torso_l + 1
    sw = max(7, round(tw * 0.62))
    sx0 = cx - sw // 2
    torso = {(x, y): c for (x, y), c in body.items() if sx0 <= x < sx0 + sw}
    # tóc dài xoã sau gáy (phía lưng = bên trái khi quay phải)
    for y in p.long_hair_rows:
        for x in (sx0 - 2, sx0 - 1, sx0):
            torso[(x, y)] = p.hair if y < p.long_hair_rows[-1] else shade(p.hair, 0.8)
    # vạt sau áo (lưng) 1 px tối hơn để có khối
    for y in range(p.torso_top, p.leg_top):
        if (sx0, y) in torso:
            torso[(sx0, y)] = shade(torso[(sx0, y)], 0.85)
    # tay: dải cột phải của hình gốc, kèm bàn tay (da) ở hàng chân trên
    arm_src = {(x, y): c for (x, y), c in p.inner.items()
               if p.torso_top <= y < p.leg_top + 4 and x > p.torso_r - p.arm_w}
    arm_src = p.clean_shirt(arm_src, keep_arms=False)
    arm = {(x - (p.torso_r - p.arm_w + 1) + cx - p.arm_w // 2, y): c for (x, y), c in arm_src.items()}
    arm_bottom = max((y for (_, y) in arm), default=p.leg_top)
    # chân: lấy một ống (nửa phải) làm chân gần, nửa trái làm chân xa (tối hơn)
    legs = p.part(p.leg_top, p.h - 1)
    near_src = {(x, y): c for (x, y), c in legs.items() if cx <= x <= cx + 4 and not (x > p.torso_r - p.arm_w and y < p.leg_top + 4)}
    far_src = {(x, y): c for (x, y), c in legs.items() if cx - 4 <= x < cx and not (x < p.torso_l + p.arm_w and y < p.leg_top + 4)}
    lw_near = max(1, len({x for (x, _) in near_src}))
    lw_far = max(1, len({x for (x, _) in far_src}))
    near = {(x - cx - lw_near // 2 + cx, y): c for (x, y), c in near_src.items()}
    far = {(x - (cx - lw_far) - lw_far // 2 + cx, y): shade(c, 0.78) for (x, y), c in far_src.items()}
    foot_y = p.h - 1
    frames = []
    strides = [3, 0, -3, 0]
    for f in range(4):
        s = strides[f]
        bob = 1 if f in (0, 2) else 0
        px = {}
        fl = shear(far, p.leg_top, foot_y, -s)
        nl = shear(near, p.leg_top, foot_y, s)
        if f == 2:  # đổi chân: chân gần ra sau
            fl, nl = shear(far, p.leg_top, foot_y, s), shear(near, p.leg_top, foot_y, -s)
        # mũi giày nhô về trước 1 px
        for leg in (fl, nl):
            row = [(x, y) for (x, y) in leg if y == foot_y]
            if row:
                xr = max(x for x, _ in row)
                leg[(xr + 1, foot_y)] = leg[(xr, foot_y)]
        px = layer(px, fl)
        px = layer(px, nl)
        up = shift(layer(head, torso), 0, bob)
        px = layer(px, up)
        a = shear(arm, p.torso_top + 1, arm_bottom, -s * 0.8)
        a = shift(a, 0, bob)
        # đường ngăn tay/thân: viền sẫm bên trái + phải của tay
        for (x, y) in list(a):
            for dx in (-1, 1):
                q = (x + dx, y)
                if q not in a and q in px and y < p.leg_top + bob:
                    px[q] = shade(px[q], 0.7)
        px = layer(px, a)
        frames.append(px)
    return frames


def raincoat(p: Person, px, view: str, coat):
    """Phủ áo mưa: thân + đùi (tới ~40 % chân), loe 1 px; mũ trùm (cùng màu) nếu không đội nón rộng."""
    light, mid, dark = coat
    if not px:
        return px
    out = dict(px)
    coat_bottom = p.leg_top + round((p.h - p.leg_top) * 0.4)
    top = p.torso_top
    for (x, y), c in px.items():
        if top <= y <= coat_bottom + 1:
            if p.is_skin(c) and y >= p.leg_top - 2:
                continue  # bàn tay lộ ra
            l = lum(c)
            out[(x, y)] = light if l > 175 else (mid if l > 70 else dark)
    # loe vạt áo
    for y in range(top + 3, coat_bottom + 2):
        xs = [x for (x, yy) in out if yy == y]
        if not xs:
            continue
        out.setdefault((min(xs) - 1, y), dark)
        if view != "side":
            out.setdefault((max(xs) + 1, y), dark)
    # vệt bóng nhựa (sáng)
    xs = sorted({x for (x, y) in out if y == top + 4})
    if len(xs) > 4:
        hx = xs[1] + 1
        for y in range(top + 2, coat_bottom - 1):
            if (hx, y) in out:
                out[(hx, y)] = (min(255, light[0] + 3), min(255, light[1] + 25), min(255, light[2] + 60))
    # mũ trùm
    if not p.wide_hat:
        for (x, y), c in list(out.items()):
            if y >= p.head_bottom - 1:
                continue
            if y < p.face_top:
                out[(x, y)] = light if y <= 1 else mid
            elif view == "up":
                out[(x, y)] = mid
            elif view == "side" and x < p.cx:
                out[(x, y)] = mid
            elif not (p.is_skin(c) or lum(c) < 90 or c[0] > c[1] + 60):
                out[(x, y)] = mid  # tóc hai bên mặt
        for y in range(p.face_top, p.head_bottom - 1):
            row = [x for (x, yy) in out if yy == y]
            if row:
                out[(min(row) - 1, y)] = dark
                if view != "side":
                    out[(max(row) + 1, y)] = dark
    return out


def render(px, outline_col, flip=False):
    """Vẽ một khung vào ô CW×CH, chân (đáy, giữa) ở (FOOT_X, FOOT_Y)."""
    full = outline(px, outline_col)
    if not full:
        return Image.new("RGBA", (CW, CH))
    xs = [x for x, _ in full]
    ys = [y for _, y in full]
    bottom = max(ys)
    # tâm ngang theo phần chân (đáy) để đổi khung không bị trượt
    feet = [x for (x, y) in full if y >= bottom - 2]
    mid = (min(feet) + max(feet) + 1) // 2
    img = Image.new("RGBA", (CW, CH))
    a = img.load()
    for (x, y), c in full.items():
        ox = x - mid + FOOT_X
        if flip:
            ox = 2 * FOOT_X - 1 - ox
        oy = y - bottom + FOOT_Y
        if 0 <= ox < CW and 0 <= oy < CH:
            a[ox, oy] = (c[0], c[1], c[2], 255)
    return img


def build_person(img: Image.Image, coat_index: int):
    p = Person(img)
    down = front_frames(p)
    up = front_frames(p, back=True)
    right = side_frames(p)
    coat = COATS[coat_index % len(COATS)]
    row = Image.new("RGBA", (CW * FRAMES * 2, CH))
    sets = [("down", down, False), ("up", up, False), ("left", right, True), ("right", right, False)]
    for k, (view, frames, flip) in enumerate(sets):
        for f, px in enumerate(frames):
            row.paste(render(px, p.outline_col, flip), ((k * 4 + f) * CW, 0))
            v = "side" if view in ("left", "right") else view
            row.paste(render(raincoat(p, px, v, coat), p.outline_col, flip), ((FRAMES + k * 4 + f) * CW, 0))
    return row


def main(argv) -> int:
    preview = None
    if "--preview" in argv:
        preview = argv[argv.index("--preview") + 1]
    people = json.load(open(os.path.join(WM, "people.json"), encoding="utf-8"))["people"]
    atlas = Image.open(os.path.join(WM, "people_atlas.png")).convert("RGBA")
    sources = []
    for person in people:
        if person.get("walker_candidate") and not person.get("keep_static") and person["id"] not in SKIP_IDS:
            r = person["regions"][0]
            sources.append((person["id"], atlas.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))))
    shoppers = Image.open(os.path.join(WM, "shoppers.png")).convert("RGBA")
    for i in range(shoppers.height // 46):
        sources.append(("shopper_%d" % i, shoppers.crop((0, i * 46, 24, i * 46 + 46))))
    sheet = Image.new("RGBA", (CW * FRAMES * 2, CH * len(sources)))
    rows = {}
    for i, (pid, img) in enumerate(sources):
        sheet.paste(build_person(img, (i * 3 + i // 4) % len(COATS)), (0, i * CH))
        rows[pid] = i
    sheet.save(os.path.join(WM, "npc_walk.png"))
    json.dump({"version": 1, "cell": [CW, CH], "foot": [FOOT_X, FOOT_Y], "frames": FRAMES,
               "order": ["down", "up", "left", "right"], "rain_offset": FRAMES, "rows": rows},
              open(os.path.join(WM, "npc_walk.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("npc_walk: %d people, sheet %dx%d" % (len(sources), sheet.width, sheet.height))
    if preview:
        pick = list(range(0, len(sources), max(1, len(sources) // 10)))[:10]
        pv = Image.new("RGBA", (sheet.width, CH * len(pick)), (96, 150, 96, 255))
        for j, i in enumerate(pick):
            pv.alpha_composite(sheet.crop((0, i * CH, sheet.width, (i + 1) * CH)), (0, j * CH))
        pv.resize((pv.width * 2, pv.height * 2), Image.NEAREST).save(preview)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
