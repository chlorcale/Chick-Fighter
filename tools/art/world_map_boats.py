# -*- coding: utf-8 -*-
"""Hậu xử lý đường vỏ lãi (build_world_map.py gọi SAU world_map_fixes.apply) – sửa lỗi "vỏ lãi chạy trên bờ".

Nguyên nhân cũ:
  * Đường vỏ lãi lấy theo vị trí layer trong tranh. Bản đồ v7 thêm cầu tàu tiệm cá + cù lao giữa sông chính phía đông,
    tranh vẫn cho vỏ lãi chạy xuyên qua → thuyền chạy trên cù lao/cầu tàu.
  * Tim sông chợ nổi (traffic.gd MARKET_CENTER) là toạ độ bản đồ trước v6 (chưa cộng 720) → vỏ lãi chạy trên đường
    phía bắc giữa nhà dân.
Cách sửa (tự động, đúng với mọi lần vẽ lại tranh):
  1. water.png bỏ phần cầu tàu/bến (PIERS của world_map_traffic) – thuyền không chạy xuyên mặt sàn bến.
  2. Mọi điểm đường vỏ lãi phải nằm trong "nước sâu" (cách bờ ≥ CLEAR px). Đoạn nào lệch → tìm lại đường A* trên lưới
     4 px trong nước sâu (ưu tiên giữa dòng) giữa hai điểm tốt hai bên, rồi đơn giản hoá. Vị trí xuất phát (phase_px)
     của xe được chiếu lại lên đường mới.
  3. Tim sông chợ nổi tính lại bằng A* (cách bờ ≥ 16 px) từ cuối river_main_west về tây → traffic.json "market_center"
     (traffic.gd đọc thay hằng số cũ).
"""
from __future__ import annotations

import heapq
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage

import world_map_traffic as T

CELL = 4
CLEAR = 7            # tâm thân vỏ lãi cách bờ tối thiểu (px)
MARKET_CLEAR = 16    # tim sông chợ nổi: hai làn ±12 px vẫn trong nước
MARKET_END_X = 1836  # đầu phía tây đường chợ nổi (trước cầu gỗ x≈1390, quay đầu ở đây)


def _dense(points, step=4.0):
    return T.densify(points, step)


def _grid(mask):
    c = CELL // 2
    return mask[c::CELL, c::CELL]


def _astar(ok, cost, start, goal, window=None):
    """A* 8 hướng trên lưới bool ok (ô) với chi phí ô cost. start/goal: (gx, gy). → list ô hoặc None."""
    H, W = ok.shape
    if window is not None:
        x0, y0, x1, y1 = window
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    sx, sy = start
    gx, gy = goal
    if not (x0 <= sx < x1 and y0 <= sy < y1 and x0 <= gx < x1 and y0 <= gy < y1):
        return None
    dist = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    nb = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
          (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    while pq:
        f, cur = heapq.heappop(pq)
        if cur == goal:
            path = [cur]
            while cur in prev:
                cur = prev[cur]
                path.append(cur)
            return path[::-1]
        cx, cy = cur
        d0 = dist[cur]
        if f - math.hypot(gx - cx, gy - cy) > d0 + 1e-6:
            continue
        for dx, dy, w in nb:
            nx, ny = cx + dx, cy + dy
            if not (x0 <= nx < x1 and y0 <= ny < y1) or not ok[ny, nx]:
                continue
            nd = d0 + w * cost[ny, nx]
            if nd < dist.get((nx, ny), 1e18):
                dist[(nx, ny)] = nd
                prev[(nx, ny)] = cur
                heapq.heappush(pq, (nd + math.hypot(gx - nx, gy - ny), (nx, ny)))
    return None


def _nearest_ok(ok_g, p):
    """Ô nước sâu gần điểm p (px) nhất."""
    gx, gy = int(p[0] // CELL), int(p[1] // CELL)
    H, W = ok_g.shape
    gx, gy = min(max(gx, 0), W - 1), min(max(gy, 0), H - 1)
    if ok_g[gy, gx]:
        return gx, gy
    for r in range(1, 60):
        best = None
        for yy in range(gy - r, gy + r + 1):
            for xx in (gx - r, gx + r) if abs(yy - gy) != r else range(gx - r, gx + r + 1):
                if 0 <= xx < W and 0 <= yy < H and ok_g[yy, xx]:
                    d = (xx - gx) ** 2 + (yy - gy) ** 2
                    if best is None or d < best[0]:
                        best = (d, (xx, yy))
        if best:
            return best[1]
    return None


def _smooth(pts, passes=2):
    pts = [list(p) for p in pts]
    for _ in range(passes):
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            out.append([(pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4.0,
                        (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4.0])
        out.append(pts[-1])
        pts = out
    return pts


def _cells_to_px(cells):
    return [[c[0] * CELL + CELL / 2.0, c[1] * CELL + CELL / 2.0] for c in cells]


def _inside(p, W, H):
    return 0 <= p[0] < W and 0 <= p[1] < H


def fix_route(pts, deep, ok_g, cost_g, W, H):
    """Thay các đoạn lệch khỏi nước sâu bằng đường A*. Điểm ngoài mép bản đồ (xe vào/ra) giữ nguyên.
    → (điểm mới, số đoạn đã sửa) hoặc (None, 0) khi không sửa được."""
    dense = _dense(pts, 4.0)
    good = []
    for x, y in dense:
        xi, yi = int(round(x)), int(round(y))
        if not _inside((xi, yi), W, H):
            good.append(None)        # ngoài mép: giữ
        else:
            good.append(bool(deep[yi, xi]))
    if all(g is not False for g in good):
        return pts, 0
    fixed = 0
    k = 0
    while k < len(good):
        if good[k] is False:
            fixed += 1
            while k < len(good) and good[k] is False:
                k += 1
        k += 1
    # Tìm lại CẢ đoạn trong bản đồ bằng một lần A* (không vá từng khúc → không thắt nút quanh cù lao): chi phí ô =
    # ưu tiên giữa dòng + phạt xa đường gốc (bám dáng tranh), chỉ đi trong nước sâu. Đầu/cuối ngoài mép bản đồ giữ.
    inside = [i for i, g in enumerate(good) if g is not None]
    first, last = inside[0], inside[-1]
    head = [list(p) for p in dense[:first]]
    tail = [list(p) for p in dense[last + 1:]]
    corridor = np.zeros(ok_g.shape, bool)
    for x, y in dense[first:last + 1]:
        gx, gy = int(x // CELL), int(y // CELL)
        if 0 <= gy < corridor.shape[0] and 0 <= gx < corridor.shape[1]:
            corridor[gy, gx] = True
    off = ndimage.distance_transform_edt(~corridor)
    cost = cost_g + 0.25 * off
    ca = _nearest_ok(ok_g, dense[first])
    cb = _nearest_ok(ok_g, dense[last])
    if ca is None or cb is None:
        return None, 0
    ys, xs = np.nonzero(corridor)
    margin = 60
    win = (max(int(xs.min()) - margin, 0), max(int(ys.min()) - margin, 0),
           min(int(xs.max()) + margin + 1, ok_g.shape[1]), min(int(ys.max()) + margin + 1, ok_g.shape[0]))
    path = _astar(ok_g, cost, ca, cb, win)
    if path is None:
        return None, 0
    mid = _smooth(_cells_to_px(path), 3)
    out = head + mid + tail
    simp = T.rdp([tuple(p) for p in out], 1.5)
    return [[round(x, 1), round(y, 1)] for x, y in simp], fixed


def market_center(start, deep_market, cost_g, W):
    """Tim sông từ start (cuối river_main_west) về tây tới MARKET_END_X qua chợ nổi."""
    ok_g = _grid(deep_market)
    ca = _nearest_ok(ok_g, start)
    # đích: ô nước sâu ở cột MARKET_END_X gần tim dòng nhất (xa bờ nhất)
    gx = MARKET_END_X // CELL
    col = ok_g[:, gx]
    ys = np.nonzero(col)[0]
    if ca is None or len(ys) == 0:
        return None
    # chọn đoạn nước liền gần start theo y nhất, lấy giữa đoạn
    runs = np.split(ys, np.nonzero(np.diff(ys) > 1)[0] + 1)
    runs.sort(key=lambda r: abs((r[0] + r[-1]) / 2 - ca[1]))
    cb = (gx, int((runs[0][0] + runs[0][-1]) // 2))
    path = _astar(ok_g, cost_g, ca, cb)
    if path is None:
        return None
    pts = _smooth(_cells_to_px(path), 4)
    pts[0] = [float(start[0]), float(start[1])]
    simp = T.rdp([tuple(p) for p in pts], 2.0)
    return [[round(x, 1), round(y, 1)] for x, y in simp]


# Lề an toàn quanh mặt cầu tàu/bến (px) – mặc định 2; số âm = gọt bớt mép mặt sàn. Bến kênh xáng S8 chiếm nửa lòng
# kênh ngay chỗ bờ kênh xiên: khe còn lại (24 px) chỉ lọt thân vỏ lãi dọc (15 px × 48 px) trong 1 px → gọt 3 px mép bến.
PIER_MARGIN = {"N_ben_kenh_xang_S8": -3}
# Ghe/xuồng neo vẽ cố định chắn ngang lòng kênh – nối lại nước dưới thân (xem apply()).
WATER_THROUGH = ["N_ghe_dua_kenh_xang", "D_ghe_neo_rach"]
# Lạch cho vỏ lãi người chơi trong rạch hẹp của tranh v7: ghe neo, gốc dừa nghiêng, lục bình làm đứt lòng rạch, và rạch
# uốn khúc gắt so với thân thuyền dọc dài 48 px. Dò tim lạch theo từng hàng trên lớp nước vẽ (WATER_LAYERS) trong khung,
# rồi mở mọi điểm nước vẽ cách tim ≤ CHANNEL_R px (≈ cả lòng rạch, chỉ chừa mương ruộng ngang) – chỉ trong nước vẽ,
# không qua mặt bến. Thuyền người chơi lướt qua lục bình/ghe neo vẽ trên mặt nước. (tên, khung x0, y0, x1, y1, tim đầu x)
CHANNELS = [("rạch vườn", (560, 1236, 820, 2600), 676)]
CHANNEL_R = 30
CHANNEL_MAX_RUN = 90   # hàng cắt ngang mương ruộng (mặt nước dài ngang) → giữ tim cũ


def carve_channel(drawn, box, x_start, r=CHANNEL_R):
    """Tim lạch đi theo từng hàng (đoạn nước vẽ chứa/gần tim hàng trên), làm mượt, rồi tô đĩa bán kính r – cắt trong
    nước vẽ."""
    x0, y0, x1, y1 = box
    H, W = drawn.shape
    cx = float(x_start)
    centers = []
    for y in range(y0, min(y1, H)):
        row = drawn[y, x0:x1]
        idx = np.nonzero(row)[0]
        if len(idx):
            runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
            runs.sort(key=lambda q: 0 if q[0] <= cx - x0 <= q[-1] else min(abs(q[0] + x0 - cx), abs(q[-1] + x0 - cx)))
            q = runs[0]
            if q[-1] - q[0] + 1 <= CHANNEL_MAX_RUN:
                cx = x0 + (q[0] + q[-1]) / 2.0
        centers.append(cx)
    cs = ndimage.uniform_filter1d(np.array(centers), 15, mode="nearest")
    line = np.zeros_like(drawn)
    for i, c in enumerate(cs):
        line[y0 + i, int(round(c))] = True
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = xx * xx + yy * yy <= r * r
    return ndimage.binary_dilation(line, structure=disk) & drawn


def apply(out_dir, rows, by_name, L, log=print):
    tpath = os.path.join(out_dir, "traffic.json")
    wpath = os.path.join(out_dir, "water.png")
    with open(tpath, encoding="utf8") as f:
        data = json.load(f)
    water = np.array(Image.open(wpath).convert("L")) > 0
    H, W = water.shape
    before = int(water.sum())
    # 1. bỏ mặt sàn cầu tàu/bến khỏi nước thuyền chạy
    piers = np.zeros_like(water)
    for name in T.PIERS:
        row = by_name.get(name)
        if row is not None and row["frames"][0] is not None:
            m = ndimage.binary_fill_holes(L.mask(row))
            margin = PIER_MARGIN.get(name, 2)
            if margin > 0:
                m = ndimage.binary_dilation(m, iterations=margin)
            elif margin < 0:
                m = ndimage.binary_erosion(m, iterations=-margin)
            piers |= m
    under_piers = water & piers     # nước dưới mặt bến (để xét ghe neo cập sát bến)
    water &= ~piers
    # ghe neo vẽ chắn ngang cả lòng kênh (tranh) → nước dưới ghe bị mất, kênh đứt đôi: nối lại cột nước có nước ở
    # ngay trên và ngay dưới thân ghe (thuyền người chơi lách qua được; ghe neo vẫn vẽ như cũ).
    for name in WATER_THROUGH:
        row = by_name.get(name)
        if row is None or row["frames"][0] is None:
            continue
        ys, xs = np.nonzero(L.mask(row))
        if len(ys) == 0:
            continue
        y0, y1 = max(int(ys.min()) - 3, 0), min(int(ys.max()) + 4, H - 1)
        wet = water | under_piers   # ghe cập sát bến: mép dưới chạm mặt bến vẫn tính là có nước
        for x in range(int(xs.min()) - 2, int(xs.max()) + 3):
            if 0 <= x < W and wet[y0, x] and wet[y1, x]:
                water[y0:y1 + 1, x] |= ~piers[y0:y1 + 1, x]
    # lạch rạch hẹp
    if CHANNELS:
        drawn = np.zeros_like(water)
        for name in T.WATER_LAYERS:
            if name in by_name:
                drawn |= L.mask(by_name[name])
        for name, box, x_start in CHANNELS:
            cut = carve_channel(drawn, box, x_start) & ~piers
            log("boats: lạch %s: khoét %d px" % (name, int((cut & ~water).sum())))
            water |= cut
    # giữ mảng nước nối với các bến/đường cũ (bỏ vụn nhỏ)
    lab, n = ndimage.label(water)
    if n:
        sizes = ndimage.sum(water, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= 400
        water = keep[lab]
    Image.fromarray(water.astype(np.uint8), "L").save(wpath, optimize=True)
    log("boats: nước %d → %d px (bỏ mặt bến/cầu tàu)" % (before, int(water.sum())))

    dist = ndimage.distance_transform_edt(water)
    deep = dist >= CLEAR
    ok_g = _grid(deep)
    dist_g = _grid(dist)
    cost_g = 1.0 + 12.0 / (1.0 + dist_g)   # ưu tiên giữa dòng
    # 2. đường vỏ lãi
    report = []
    for r in data["routes"]:
        if r["kind"] != "boat":
            continue
        old = [list(p) for p in r["points"]]
        new, fixed = fix_route(old, deep, ok_g, cost_g, W, H)
        if new is None:
            report.append("%s: KHÔNG sửa được" % r["id"])
            continue
        if fixed:
            r["points"] = new
            r["length_px"] = round(T.arc_lengths(new)[-1], 1)
            r["notes"].append("v7: %d đoạn lệch khỏi nước sâu đã tìm đường lại trong nước (world_map_boats.py)" % fixed)
            for sp in data["spawns"]:
                if sp["route"] != r["id"]:
                    continue
                p = T.point_at(old, sp["phase_px"])
                sp["phase_px"] = round(T.project_s(new, p)[0], 1)
                sp["segment"] = [round(T.project_s(new, T.point_at(old, s))[0], 1) for s in sp["segment"]]
            report.append("%s: sửa %d đoạn" % (r["id"], fixed))
    # 3. tim sông chợ nổi
    by_id = {r["id"]: r for r in data["routes"]}
    mw = by_id.get("river_main_west")
    if mw is not None:
        deep_m = dist >= MARKET_CLEAR
        center = market_center(mw["points"][-1], deep_m, cost_g, W)
        if center is None:
            report.append("market_center: KHÔNG tìm được")
        else:
            data["market_center"] = center
            report.append("market_center: %d điểm, dài %.0f px" % (len(center), T.arc_lengths(center)[-1]))
    # kiểm tra cuối: số điểm (4 px) của mọi đường vỏ lãi nằm ngoài nước
    bad_total = 0
    for r in data["routes"]:
        if r["kind"] != "boat":
            continue
        bad = 0
        for x, y in _dense(r["points"], 4.0):
            xi, yi = int(round(x)), int(round(y))
            if _inside((xi, yi), W, H) and not water[yi, xi]:
                bad += 1
        bad_total += bad
        report.append("  %-22s ngoài nước: %d" % (r["id"], bad))
    data.setdefault("fixes", {})
    if isinstance(data["fixes"], dict):
        data["fixes"]["boats_on_water"] = "world_map_boats.py: đường vỏ lãi luôn trong nước sâu ≥ %d px" % CLEAR
    with open(tpath, "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    for line in report:
        log("boats: " + line)
    return bad_total
