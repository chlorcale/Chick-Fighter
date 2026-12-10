"""In khung bao từng frame của các tag trong sheet một kit, đổi sang toạ độ trận (gốc ở chân, ×scale, nhìn phải,
y âm là lên) – để đặt hộp va chạm (box) cho bảng chiêu game/battle/kits/kit_<id>.gd.

    python tools/art/kit_boxes.py <kit> [tag ...] [--foot x,y] [--scale 2]

Mặc định foot/scale đọc từ DEF trong kit file nếu có. Cột: chỉ số frame trong tag (0-based, đúng khóa "frames" của
bảng chiêu), tick 60 Hz, hộp toàn hình Rect2(x, y, w, h) và hộp riêng layer hiệu ứng nếu có <kit>_fx.json.
Chỉ đọc.
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    kit = args[0]
    tags = args[1:]
    meta_path = os.path.join(ROOT, "game", "art", "fighters", kit + ".json")
    if not os.path.exists(meta_path):
        meta_path = os.path.join(ROOT, "game", "art", kit + ".json")
    m = json.load(open(meta_path, encoding="utf8"))
    foot, scale = None, 2.0
    kp = os.path.join(ROOT, "game", "battle", "kits", "kit_%s.gd" % kit)
    if os.path.exists(kp):
        t = open(kp, encoding="utf8").read()
        mm = re.search(r'"foot":\s*Vector2\(([-\d.]+),\s*([-\d.]+)\)', t)
        if mm: foot = (float(mm.group(1)), float(mm.group(2)))
        mm = re.search(r'"scale":\s*([\d.]+)', t)
        if mm: scale = float(mm.group(1))
    for a in sys.argv[1:]:
        if a.startswith("--foot="): foot = tuple(float(v) for v in a[7:].split(","))
        if a.startswith("--scale="): scale = float(a[8:])
    if foot is None:
        sys.exit("cần --foot=x,y")
    for tag, (a, b) in m["tags"].items():
        if tags and tag not in tags:
            continue
        print("== %s  frames %d-%d" % (tag, a, b))
        for i, fr in enumerate(range(a, b + 1)):
            x0, y0, x1, y1 = m["boxes"][fr - 1]
            ticks = max(1, round(m["durations"][fr - 1] * 0.06))
            print("  [%d] %2dt  Rect2(%d, %d, %d, %d)" % (i, ticks, (x0 - foot[0]) * scale, (y0 - foot[1]) * scale,
                                                        (x1 - x0) * scale, (y1 - y0) * scale))

main()
