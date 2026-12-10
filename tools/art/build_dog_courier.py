"""Chó giao xe (easter egg "2311"): chú chó vàng quàng khăn lái xe Dream của người chơi tới trả, rồi gắn chong
chóng tre lên đầu bay đi. Dùng: python tools/art/build_dog_courier.py [<project_root>] [--preview <png>]

Xe lấy nguyên từ tools/art/build_dream_bike.py (cùng hình, cùng cỡ với bike_ride_*.png); chó vẽ bằng khối pixel,
viền 1 px như nhân vật. Ảnh ra (game/art/world_map/dog/), mỗi file là một dải khung ngang:
    dog_ride_side.png   2 khung 68x60  (quay phải; lật để quay trái), gốc = giữa mép dưới (như bike_ride_side.png)
    dog_ride_front.png  2 khung 30x60  (nhìn từ trước – đi xuống), gốc = giữa mép dưới
    dog_ride_back.png   2 khung 30x60  (nhìn từ sau – đi lên), gốc = giữa mép dưới
    dog_stand.png       4 khung 32x28  (quay phải: vẫy đuôi A/B, sủa A/B), chân chạm đất ở y = 26, x = 16
    dog_fly.png         4 khung 32x48  (nhìn thẳng, chong chóng tre quay), mép dưới = chân
Chong chóng tre là đồ chơi dân gian chung (que tre + cánh quạt tre), không theo nhân vật có bản quyền nào."""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_dream_bike as bdb  # noqa: E402

OL = bdb.HOL
FUR = (224, 158, 80, 255)
FUR_L = (246, 196, 118, 255)
FUR_D = (184, 114, 56, 255)
FUR_DD = (140, 80, 42, 255)
CREAM = (253, 240, 208, 255)
CREAM_D = (232, 206, 164, 255)
EAR = (156, 90, 48, 255)
EAR_IN = (232, 150, 132, 255)
NOSE = (38, 28, 34, 255)
GLINT = (255, 255, 255, 255)
BLUSH = (240, 140, 120, 255)
MOUTH = (124, 62, 58, 255)
TONGUE = (238, 106, 120, 255)
SCARF = (58, 146, 196, 255)
SCARF_L = (112, 190, 226, 255)
SCARF_D = (36, 98, 146, 255)
BAMBOO = (150, 176, 74, 255)
BAMBOO_D = (102, 128, 52, 255)
BLADE = (232, 204, 128, 255)
BLADE_D = (188, 150, 82, 255)
BLUR = (250, 236, 196, 150)


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def px(img, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), c)


def rect(img, x0, y0, x1, y1, c):
    ImageDraw.Draw(img).rectangle((x0, y0, x1, y1), fill=c)


def poly(img, pts, c):
    ImageDraw.Draw(img).polygon(pts, fill=c)


def line(img, a, b, c, w=1):
    ImageDraw.Draw(img).line((a, b), fill=c, width=w)


def ellipse(img, cx, cy, rx, ry, c, where=None):
    """Elip đặc theo phép thử từng điểm ảnh (tròn trịa hơn ImageDraw ở cỡ nhỏ). where(x, y) lọc thêm."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and (where is None or where(x, y)):
                px(img, x, y, c)


def recolor(img, box, src, dst, where=None):
    x0, y0, x1, y1 = box
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= x < img.width and 0 <= y < img.height and img.getpixel((x, y)) == src and (where is None or where(x, y)):
                img.putpixel((x, y), dst)


def outline(img):
    bdb.outline(img)  # viền 4 hướng, màu viền NPC
    return img


def over(base, layer):
    """Dán layer lên base, viền 1 px quanh layer đè lên phần dưới (tách khối như art xe/người)."""
    bdb.layer_over(base, layer, OL)


# ------------------------------------------------------------------ đầu chó

def head_side(img, ox, oy, ear="up", mouth="smile"):
    """Đầu nhìn ngang quay phải. (ox, oy) = góc trên-trái hộp 16x14; sọ tâm (ox+6.5, oy+6.5)."""
    # tai sau gáy: dựng đứng / cụp ra sau theo gió
    if ear == "up":
        poly(img, [(ox + 2, oy + 4), (ox + 4, oy - 3), (ox + 7, oy + 2)], EAR)
        px(img, ox + 4, oy, EAR_IN)
        px(img, ox + 4, oy + 1, EAR_IN)
        px(img, ox + 5, oy + 1, EAR_IN)
    elif ear == "back":
        poly(img, [(ox + 1, oy + 5), (ox - 4, oy + 1), (ox + 6, oy + 2)], EAR)
        px(img, ox, oy + 2, EAR_IN)
        px(img, ox + 1, oy + 3, EAR_IN)
    else:  # "flap": hất cao hơn một chút (khung thứ hai khi gió thổi)
        poly(img, [(ox + 1, oy + 4), (ox - 3, oy - 1), (ox + 6, oy + 2)], EAR)
        px(img, ox, oy + 1, EAR_IN)
        px(img, ox + 1, oy + 2, EAR_IN)
    ellipse(img, ox + 6.5, oy + 6.5, 5.6, 5.1, FUR)
    ellipse(img, ox + 6.5, oy + 6.5, 5.6, 5.1, FUR_L, lambda x, y: y <= oy + 3 and ox + 4 <= x <= ox + 9)
    ellipse(img, ox + 6.5, oy + 6.5, 5.6, 5.1, FUR_D, lambda x, y: y >= oy + 10 or x <= ox + 2)
    # mõm kem
    rect(img, ox + 10, oy + 7, ox + 14, oy + 10, CREAM)
    rect(img, ox + 11, oy + 6, ox + 14, oy + 6, CREAM)
    px(img, ox + 14, oy + 10, (0, 0, 0, 0))
    rect(img, ox + 10, oy + 10, ox + 13, oy + 10, CREAM_D)
    rect(img, ox + 14, oy + 6, ox + 15, oy + 7, NOSE)      # mũi
    px(img, ox + 14, oy + 6, (96, 80, 88, 255))
    # mắt 2x2 có đốm sáng + lông mày
    rect(img, ox + 8, oy + 5, ox + 9, oy + 6, NOSE)
    px(img, ox + 9, oy + 5, GLINT)
    px(img, ox + 8, oy + 3, FUR_DD)
    px(img, ox + 9, oy + 3, FUR_DD)
    px(img, ox + 9, oy + 8, BLUSH)
    if mouth == "open":
        # hàm dưới hạ xuống, lưỡi hồng
        rect(img, ox + 10, oy + 9, ox + 14, oy + 9, MOUTH)
        rect(img, ox + 11, oy + 10, ox + 13, oy + 10, TONGUE)
        rect(img, ox + 9, oy + 11, ox + 13, oy + 12, CREAM)
        px(img, ox + 13, oy + 12, (0, 0, 0, 0))
    else:
        px(img, ox + 11, oy + 9, MOUTH)
        px(img, ox + 12, oy + 9, MOUTH)
        px(img, ox + 13, oy + 8, MOUTH)


def head_front(img, cx, top, mouth="smile", ears="up"):
    """Đầu nhìn thẳng, tâm ngang cx, mép trên sọ ở top (tai nhô lên trên ~5 px)."""
    cy = top + 5.5
    for s in (-1, 1):
        ex = cx + s * 4.5
        if ears == "up":
            tri = [(ex - 2.5, cy - 2), (ex + s * 1.5, cy - 9), (ex + 2.5, cy - 2)]
        else:  # "wind": hơi xoè ra hai bên
            tri = [(ex - 2.5, cy - 1), (ex + s * 4, cy - 7), (ex + 2.5, cy - 3)]
        poly(img, tri, EAR)
        px(img, ex + s * 0.5, cy - 4, EAR_IN)
        px(img, ex + s * 0.5, cy - 3, EAR_IN)
    ellipse(img, cx, cy, 6.6, 5.6, FUR)
    ellipse(img, cx, cy, 6.6, 5.6, FUR_L, lambda x, y: y <= cy - 3 and abs(x - cx) <= 3)
    ellipse(img, cx, cy, 6.6, 5.6, FUR_D, lambda x, y: y >= cy + 4)
    # mõm kem, mũi, mắt
    # (trục đối xứng là cột cx: mũi 3 px, mắt 2x2 cách đều hai bên)
    ellipse(img, cx, cy + 2.6, 3.6, 2.4, CREAM)
    rect(img, cx - 1, cy + 1, cx + 1, cy + 1, NOSE)
    px(img, cx - 1, cy + 1, (96, 80, 88, 255))
    for ex in (cx - 4, cx + 3):
        rect(img, ex, cy - 1, ex + 1, cy, NOSE)
        px(img, ex + 1, cy - 1, GLINT)
    px(img, cx - 5, cy + 1, BLUSH)
    px(img, cx + 5, cy + 1, BLUSH)
    if mouth == "open":
        rect(img, cx - 2, cy + 3, cx + 2, cy + 3, MOUTH)
        rect(img, cx - 1, cy + 4, cx + 1, cy + 4, TONGUE)
    else:
        px(img, cx - 2, cy + 3, MOUTH)
        px(img, cx + 2, cy + 3, MOUTH)
        rect(img, cx - 1, cy + 3, cx + 1, cy + 3, CREAM_D)


def head_back(img, cx, top, ears="up"):
    cy = top + 5.5
    for s in (-1, 1):
        ex = cx + s * 4.5
        if ears == "up":
            tri = [(ex - 2.5, cy - 2), (ex + s * 1.5, cy - 9), (ex + 2.5, cy - 2)]
        else:
            tri = [(ex - 2.5, cy - 1), (ex + s * 4, cy - 7), (ex + 2.5, cy - 3)]
        poly(img, tri, EAR)
    ellipse(img, cx, cy, 6.6, 5.6, FUR)
    ellipse(img, cx, cy, 6.6, 5.6, FUR_L, lambda x, y: y <= cy - 3 and abs(x - cx) <= 3)
    ellipse(img, cx, cy, 6.6, 5.6, FUR_D, lambda x, y: y >= cy + 3)


def scarf_front(img, cx, y):
    """Khăn quàng cổ nhìn thẳng: dải ngang + vạt tam giác chĩa xuống."""
    rect(img, cx - 5, y, cx + 4, y + 1, SCARF)
    rect(img, cx - 4, y, cx + 3, y, SCARF_L)
    poly(img, [(cx - 3, y + 2), (cx + 2, y + 2), (cx - 0.5, y + 5)], SCARF)
    px(img, cx - 1, y + 3, SCARF_D)
    px(img, cx, y + 3, SCARF_D)


# ------------------------------------------------------------------ chó đứng (nhìn ngang)

def build_stand(frame):
    """frame 0/1: đứng vẫy đuôi; 2/3: sủa (miệng mở, đuôi vẫy). 32x28, chân ở y 26."""
    im = canvas(32, 28)
    wag = frame % 2
    # đuôi cong vểnh
    tip = (2, 8) if wag == 0 else (5, 7)
    line(im, (6, 15), (3, 12), FUR, 2)
    line(im, (3, 12), tip, FUR, 2)
    px(im, tip[0], tip[1], CREAM)
    px(im, tip[0] + 1, tip[1], CREAM)
    # chân xa (tối)
    rect(im, 9, 19, 10, 25, FUR_D)
    rect(im, 20, 19, 21, 25, FUR_D)
    rect(im, 9, 25, 11, 25, CREAM_D)
    rect(im, 20, 25, 22, 25, CREAM_D)
    # thân
    ellipse(im, 13.5, 16.5, 8.4, 4.4, FUR)
    ellipse(im, 13.5, 16.5, 8.4, 4.4, FUR_L, lambda x, y: y <= 13 and 8 <= x <= 18)
    ellipse(im, 13.5, 16.5, 8.4, 4.4, CREAM, lambda x, y: y >= 19 and 9 <= x <= 19)
    ellipse(im, 13.5, 16.5, 8.4, 4.4, FUR_D, lambda x, y: x <= 7 and y >= 17)
    # chân gần
    rect(im, 6, 19, 8, 25, FUR)
    rect(im, 17, 19, 19, 25, FUR)
    px(im, 8, 20, FUR_D)
    px(im, 19, 20, FUR_D)
    rect(im, 6, 25, 9, 26, CREAM)
    rect(im, 17, 25, 20, 26, CREAM)
    # đầu + khăn
    head_side(im, 15, 3, "up", "open" if frame >= 2 else "smile")
    rect(im, 16, 14, 21, 15, SCARF)
    rect(im, 17, 14, 21, 14, SCARF_L)
    poly(im, [(16, 16), (20, 16), (18, 19)], SCARF)
    px(im, 18, 17, SCARF_D)
    return outline(im)


# ------------------------------------------------------------------ chó lái xe (ghép với xe Dream)

def dog_ride_side(frame):
    """Lớp (thân + đầu + đuôi + khăn, chân gần, tay gần) trong toạ độ ảnh ghép 68x60.
    Mặt yên y=32, tay nắm x 41..43 y 24..26, sàn để chân y 45 (xem build_dream_bike.rider_side)."""
    W, H = 68, 60
    body = canvas(W, H)
    # đuôi phất sau lưng + vạt khăn bay theo gió (hai khung so le)
    if frame == 0:
        line(body, (22, 28), (17, 24), FUR, 2)
        px(body, 16, 23, CREAM)
        px(body, 17, 23, CREAM)
        poly(body, [(25, 20), (18, 18), (17, 20), (24, 22)], SCARF)
        line(body, (18, 19), (23, 20), SCARF_L)
    else:
        line(body, (22, 28), (17, 26), FUR, 2)
        px(body, 16, 25, CREAM)
        px(body, 16, 26, CREAM)
        poly(body, [(25, 20), (18, 21), (18, 23), (24, 22)], SCARF)
        line(body, (19, 21), (23, 21), SCARF_L)
    # mông ngồi trên yên + lưng hơi chồm tới
    ellipse(body, 26.0, 29.5, 6.2, 3.2, FUR)
    ellipse(body, 27.5, 25.0, 5.2, 6.4, FUR)
    ellipse(body, 27.5, 25.0, 5.2, 6.4, FUR_L, lambda x, y: y <= 21 and x <= 28)
    ellipse(body, 27.5, 25.0, 5.2, 6.4, CREAM, lambda x, y: x >= 30 and y >= 23)
    ellipse(body, 26.0, 29.5, 6.2, 3.2, FUR_D, lambda x, y: y >= 32)
    # khăn quanh cổ
    rect(body, 24, 19, 32, 20, SCARF)
    rect(body, 25, 19, 31, 19, SCARF_L)
    poly(body, [(29, 21), (33, 21), (31, 24)], SCARF)
    px(body, 31, 22, SCARF_D)
    head_side(body, 24, 6, "back" if frame == 0 else "flap", "open")
    # chân gần: đùi trên yên → cẳng chân thả xuống sàn
    leg = canvas(W, H)
    ellipse(leg, 30.0, 31.0, 5.0, 2.6, FUR)
    ellipse(leg, 30.0, 31.0, 5.0, 2.6, FUR_L, lambda x, y: y <= 29)
    rect(leg, 33, 31, 35, 42, FUR)
    rect(leg, 33, 38, 33, 42, FUR_D)
    rect(leg, 33, 43, 37, 44, CREAM)
    # tay gần: vai → tay nắm
    arm = canvas(W, H)
    line(arm, (30, 22), (35, 25), FUR, 3)
    line(arm, (35, 25), (39, 25), FUR, 3)
    line(arm, (31, 24), (36, 26), FUR_D, 1)
    rect(arm, 39, 24, 41, 26, CREAM)
    px(arm, 41, 24, CREAM_D)
    return body, leg, arm


def build_ride_side(frame):
    W, H = 68, 60
    im = canvas(W, H)
    bike = bdb.shifted(bdb.build_side(0.0 if frame == 0 else math.pi / 6), 0, bdb.RIDE_OY, W, H)
    bdb.layer_over(im, bike, None)
    body, leg, arm = dog_ride_side(frame)
    over(im, body)
    over(im, leg)
    over(im, arm)
    return im


def build_ride_front(frame):
    """Nhìn từ trước (đi xuống màn hình): thân + đầu sau đèn pha, tay ra hai tay nắm, chân hai bên yếm."""
    W, H = 30, 60
    back = canvas(W, H)
    ellipse(back, 15, 27, 5.6, 6.0, FUR)
    ellipse(back, 15, 27, 3.6, 4.6, CREAM, lambda x, y: y >= 24)
    head_front(back, 15, 9 + (1 if frame == 1 else 0), "open", "wind")
    scarf_front(back, 15, 20 + (1 if frame == 1 else 0))
    front = canvas(W, H)
    for sx, gx in ((10, 4), (20, 25)):
        line(front, (sx, 23), ((sx + gx) // 2, 26), FUR, 3)
        line(front, ((sx + gx) // 2, 26), (gx, 27), FUR, 3)
    rect(front, 3, 26, 5, 28, CREAM)
    rect(front, 24, 26, 26, 28, CREAM)
    legs = canvas(W, H)
    rect(legs, 5, 33, 8, 40, FUR)
    rect(legs, 5, 38, 5, 40, FUR_D)
    rect(legs, 4, 41, 8, 42, CREAM)
    legs.alpha_composite(ImageOps.mirror(legs))
    im = canvas(W, H)
    over(im, back)
    over(im, bdb.shifted(bdb.build_front_layers(), 0, bdb.RIDE_OY, W, H))
    over(im, legs)
    over(im, front)
    return im


def build_ride_back(frame):
    """Nhìn từ sau (đi lên): tay lái xa → lưng chó + đầu sau gáy + nút khăn → tay → đuôi xe gần + đuôi chó vẫy."""
    W, H = 30, 60
    far, near = bdb.build_back_layers()
    im = canvas(W, H)
    bdb.layer_over(im, bdb.shifted(far, 0, bdb.RIDE_OY, W, H), None)
    body = canvas(W, H)
    legs = canvas(W, H)
    rect(legs, 5, 32, 8, 39, FUR)
    rect(legs, 5, 37, 5, 39, FUR_D)
    rect(legs, 4, 40, 8, 41, CREAM_D)
    legs.alpha_composite(ImageOps.mirror(legs))
    body.alpha_composite(legs)
    ellipse(body, 15, 26, 5.8, 6.4, FUR)
    ellipse(body, 15, 26, 5.8, 6.4, FUR_D, lambda x, y: x == 15 or x == 14 and y >= 22)
    head_back(body, 15, 9 + (1 if frame == 1 else 0), "wind")
    rect(body, 10, 20, 20, 21, SCARF)
    rect(body, 11, 20, 19, 20, SCARF_L)
    # nút khăn sau gáy, hai vạt bay
    if frame == 0:
        poly(body, [(15, 21), (10, 24), (12, 25)], SCARF)
        poly(body, [(15, 21), (19, 25), (21, 23)], SCARF_D)
    else:
        poly(body, [(15, 21), (11, 25), (13, 26)], SCARF)
        poly(body, [(15, 21), (18, 26), (20, 24)], SCARF_D)
    arm = canvas(W, H)
    line(arm, (10, 22), (5, 24), FUR, 3)
    line(arm, (20, 22), (25, 24), FUR, 3)
    rect(arm, 2, 23, 4, 25, CREAM)
    rect(arm, 25, 23, 27, 25, CREAM)
    tail = canvas(W, H)
    tip = (13, 24) if frame == 0 else (17, 24)
    line(tail, (15, 30), tip, FUR, 2)
    px(tail, tip[0], tip[1] - 1, CREAM)
    over(im, body)
    over(im, arm)
    over(im, bdb.shifted(near, 0, bdb.RIDE_OY, W, H))
    over(im, tail)
    return im


# ------------------------------------------------------------------ chó bay chong chóng tre

BLADE_HALF = (10, 6, 2, 6)


def build_fly(frame):
    """32x48 nhìn thẳng: chong chóng tre trên đỉnh đầu (cánh quay: 4 khung), chân lủng lẳng, tay vẫy chào."""
    W, H = 32, 48
    im = canvas(W, H)
    cx = 16
    # đuôi vẫy sau lưng
    tip = (25, 30) if frame % 2 == 0 else (26, 34)
    line(im, (20, 35), tip, FUR, 2)
    px(im, tip[0], tip[1], CREAM)
    # chân lủng lẳng
    for x0, dy in ((12, 0), (18, frame % 2)):
        rect(im, x0, 36 + dy, x0 + 2, 42 + dy, FUR)
        rect(im, x0, 43 + dy, x0 + 2, 44 + dy, CREAM)
    # thân
    ellipse(im, cx, 30, 6.2, 7.0, FUR)
    ellipse(im, cx, 31, 3.8, 5.2, CREAM)
    # tay: trái nắm hờ, phải vẫy (lên/xuống theo khung)
    line(im, (11, 26), (7, 31), FUR, 3)
    rect(im, 5, 31, 7, 33, CREAM)
    hand = (26, 20) if frame < 2 else (27, 23)
    line(im, (21, 26), hand, FUR, 3)
    rect(im, hand[0] - 1, hand[1] - 2, hand[0] + 1, hand[1], CREAM)
    head_front(im, cx, 12, "open", "up")
    scarf_front(im, cx, 22)
    # đế + que tre
    rect(im, cx - 2, 11, cx + 1, 12, BAMBOO_D)
    rect(im, cx - 1, 4, cx, 10, BAMBOO)
    px(im, cx - 1, 7, BAMBOO_D)
    px(im, cx, 7, BAMBOO_D)
    outline(im)
    # cánh quạt (vẽ sau viền: vệt mờ + cánh tre có viền riêng)
    half = BLADE_HALF[frame]
    for x in range(cx - 12, cx + 12):
        if abs(x - cx + 0.5) > half + 0.5 and abs(x - cx + 0.5) <= 12:
            if (x + frame) % 3 != 0:
                px(im, x, 3, BLUR)
    blade = canvas(W, H)
    rect(blade, cx - half, 2, cx + half - 1, 3, BLADE)
    rect(blade, cx - half, 3, cx + half - 1, 3, BLADE_D)
    rect(blade, cx - 1, 2, cx, 4, BAMBOO_D)
    over(im, blade)
    return im


# ------------------------------------------------------------------ ghi file

def strip(frames):
    w, h = frames[0].size
    out = canvas(w * len(frames), h)
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * w, 0))
    return out


def build_all():
    return {
        "dog_ride_side.png": strip([build_ride_side(i) for i in range(2)]),
        "dog_ride_front.png": strip([build_ride_front(i) for i in range(2)]),
        "dog_ride_back.png": strip([build_ride_back(i) for i in range(2)]),
        "dog_stand.png": strip([build_stand(i) for i in range(4)]),
        "dog_fly.png": strip([build_fly(i) for i in range(4)]),
    }


def preview(sheets, root, path, scale=4):
    """Ảnh xem thử: các dải khung trên nền cỏ, kèm người chơi trên xe để so cỡ."""
    art = os.path.join(root, "game", "art")
    refs = [Image.open(os.path.join(art, n)).convert("RGBA") for n in ("bike_ride_side.png", "bike_ride_front.png")]
    player = Image.open(os.path.join(art, "player_sheet_v2.png")).convert("RGBA").crop((0, 0, 64, 64))
    rows = [refs + [player]] + [[s] for s in sheets.values()]
    w = max(sum(i.width + 8 for i in r) for r in rows) + 8
    h = sum(max(i.height for i in r) + 8 for r in rows) + 8
    out = Image.new("RGBA", (w, h), (122, 160, 92, 255))
    y = 8
    for r in rows:
        x = 8
        for i in r:
            out.alpha_composite(i, (x, y))
            x += i.width + 8
        y += max(i.height for i in r) + 8
    out.resize((w * scale, h * scale), Image.NEAREST).save(path)


def main(argv):
    root = "."
    prev = None
    args = list(argv)
    if "--preview" in args:
        i = args.index("--preview")
        prev = args[i + 1]
        del args[i:i + 2]
    if args:
        root = args[0]
    out_dir = os.path.join(root, "game", "art", "world_map", "dog")
    os.makedirs(out_dir, exist_ok=True)
    sheets = build_all()
    for name, img in sheets.items():
        img.save(os.path.join(out_dir, name))
    if prev:
        preview(sheets, root, prev)
    print("dog courier: " + ", ".join("%s %dx%d" % (n, i.width, i.height) for n, i in sheets.items()))


if __name__ == "__main__":
    main(sys.argv[1:])
