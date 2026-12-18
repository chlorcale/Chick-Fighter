"""Mặt nạ "che chân" cho NPC đi bộ (chủ dự án 2026-12-17: NPC "mất nửa thân dưới").

Người đi bộ (game/world/pedestrians.gd) và người đi chợ (market_crowd.gd) được Y-sort cùng vật thể bản đồ; lớp
"above" (mái che, dù, tán cây thấp…) luôn vẽ đè lên họ, vật Y-sort (sạp, bàn, nhà) vẽ đè khi họ đứng phía sau. Đứng
ở những chỗ đó thì phần chân/thân dưới bị che → nhìn như người cụt nửa. Script này dựng lại độ phủ của bản đồ từ
game/art/world_map/world_layers.json + atlas rồi đánh dấu từng ô 8 px mà vùng chân (±4 px, 12 px trên chân) bị che
≥ 30 % (hoặc thân bị che ≥ 35 %): pedestrians.gd tính ô đó nặng ×6 khi tìm đường và không dừng ở đó; market_crowd.gd hầu như không rẽ vào và không dừng xem hàng ở đó.

Chạy:  python tools/art/build_npc_occlusion.py   → game/art/world_map/npc_occlude.png (L8 640×360, 255 = bị che)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
WM = os.path.join(ROOT, "game", "art", "world_map")
CELL = 8
LEG_HALF_W = 4
LEG_H = 12
THRESHOLD = 0.3
## thân (trên vùng chân tới đỉnh đầu): mái che/dù che ngang người cũng nhìn như "cụt" (đầu + chân lòi ra)
BODY_HALF_W = 5
BODY_H = 40
BODY_THRESHOLD = 0.35
INF = 1 << 30


def main() -> int:
    man = json.load(open(os.path.join(WM, "world_layers.json"), encoding="utf-8"))
    W, H = man["size"]
    atlases = [np.array(Image.open(os.path.join(WM, a)).convert("RGBA"))[:, :, 3] for a in man["atlases"]]
    # occ[y, x] = sort_y lớn nhất của pixel đục đè lên điểm đó (INF = lớp above, luôn đè)
    occ = np.full((H, W), -1, dtype=np.int64)

    def paste(region, x, y, sort_y):
        a = atlases[region[0]][region[2]:region[2] + region[4], region[1]:region[1] + region[3]] > 40
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + region[3], W), min(y + region[4], H)
        if x1 <= x0 or y1 <= y0:
            return
        sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
        view = occ[y0:y1, x0:x1]
        np.maximum(view, np.where(sub, sort_y, -1), out=view)

    for node in man["above"]:
        if "static" in node:
            st = node["static"]
            paste(st, node["pos"][0], node["pos"][1], INF)
        else:
            reg_i, x, y = node["states"][0]
            paste(node["regions"][reg_i], x, y, INF)
    for node in man["object"]:
        states = node["states"]
        if int(node.get("seq", -1)) >= 0 and len({(s[1], s[2]) for s in states}) > 1:
            continue  # vật chạy (ghe, xe) – không cố định
        reg_i, x, y = states[0]
        region = node["regions"][reg_i]
        sort_y = int(node.get("sort_y", y + region[4]))
        paste(region, x, y, sort_y)

    gw, gh = W // CELL, H // CELL
    mask = np.zeros((gh, gw), dtype=np.uint8)
    area = (2 * LEG_HALF_W + 1) * LEG_H
    body_area = (2 * BODY_HALF_W + 1) * (BODY_H - LEG_H)
    for cy in range(gh):
        fy = cy * CELL + CELL // 2
        band = occ[max(fy - LEG_H, 0):fy]
        body = occ[max(fy - BODY_H, 0):max(fy - LEG_H, 0)]
        for cx in range(gw):
            fx = cx * CELL + CELL // 2
            rect = band[:, max(fx - LEG_HALF_W, 0):fx + LEG_HALF_W + 1]
            torso = body[:, max(fx - BODY_HALF_W, 0):fx + BODY_HALF_W + 1]
            if (rect > fy).sum() >= THRESHOLD * area or (torso > fy).sum() >= BODY_THRESHOLD * body_area:
                mask[cy, cx] = 255
    Image.fromarray(mask, "L").save(os.path.join(WM, "npc_occlude.png"))
    print("npc_occlude: %d / %d cells covered" % (int((mask > 0).sum()), gw * gh))
    return 0


if __name__ == "__main__":
    sys.exit(main())
