"""Tiện ích vẽ chung cho các trang mini-game HD (fish, shrimp) – phong cách Stardew Valley.

Dùng lại Cv/hx/dith/h2/vnoise/per của tools/art/build_race_backdrop.py, thêm:
  tone()      đổ bóng ngả màu (tối → xanh tím, sáng → vàng ấm)
  fill_poly() tô đa giác theo hàm màu từng điểm
  outline()   viền màu đậm (lấy màu bên trong làm tối + ngả tím, không đen tuyền)
  band()      dải màu dọc nhiều bậc, chỉ pha điểm (dither) 2–3 hàng ở chỗ chuyển bậc
  cloud()     mây phồng, sáng từ trên-trái
"""
from __future__ import annotations

import colorsys
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from build_race_backdrop import Cv, dith, h2, hx, per, vnoise  # noqa: E402,F401

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "game", "art", "minigames")


def C(c) -> tuple:
	if isinstance(c, str):
		return hx(c)
	if len(c) == 3:
		return tuple(c) + (255,)
	return tuple(c)


def mix(a, b, t: float) -> tuple:
	a, b = C(a), C(b)
	return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (a[3],)


def alpha(c, a: int) -> tuple:
	c = C(c)
	return c[:3] + (a,)


def _hue_toward(h: float, target: float, amt: float) -> float:
	d = (target - h + 0.5) % 1.0 - 0.5
	step = max(-abs(amt), min(abs(amt), d))
	return (h + step) % 1.0


def tone(c, k: float) -> tuple:
	"""k < 0: tối, ngả xanh-tím, đậm hơn; k > 0: sáng, ngả vàng ấm, nhạt hơn."""
	c = C(c)
	r, g, b = (v / 255.0 for v in c[:3])
	h, s, v = colorsys.rgb_to_hsv(r, g, b)
	if k < 0:
		a = -k
		if s > 0.04:
			h = _hue_toward(h, 0.70, 0.028 * a)
		else:
			h, s = 0.70, 0.02
		s = min(1.0, s * (1 + 0.10 * a) + 0.02 * a)
		v = v * (1 - 0.13 * a)
	elif k > 0:
		a = k
		if s > 0.04:
			h = _hue_toward(h, 0.12, 0.022 * a)
		else:
			h = 0.12
		s = max(0.0, s * (1 - 0.07 * a))
		v = v + (1 - v) * 0.16 * a
	r, g, b = colorsys.hsv_to_rgb(h, s, max(0.0, min(1.0, v)))
	return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)), c[3])


def new(w: int, h: int) -> Cv:
	return Cv(w, h, wrap=False)


def poly_mask(w: int, h: int, pts) -> Image.Image:
	m = Image.new("L", (w, h), 0)
	ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in pts], fill=255)
	return m


def fill_poly(cv: Cv, pts, fn) -> list:
	"""Tô đa giác: fn(x, y) → màu (hoặc None). Trả về danh sách điểm đã tô."""
	m = poly_mask(cv.w, cv.h, pts)
	bb = m.getbbox()
	out = []
	if not bb:
		return out
	mp = m.load()
	for y in range(bb[1], bb[3]):
		for x in range(bb[0], bb[2]):
			if mp[x, y]:
				c = fn(x, y) if callable(fn) else fn
				if c is not None:
					cv.set(x, y, c)
				out.append((x, y))
	return out


def disc(cv: Cv, cx: float, cy: float, rx: float, ry: float, fn) -> None:
	for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
		for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
			dx = (xx + 0.5 - cx) / max(rx, 0.01)
			dy = (yy + 0.5 - cy) / max(ry, 0.01)
			if dx * dx + dy * dy <= 1.0:
				c = fn(xx, yy, dx, dy) if callable(fn) else fn
				cv.set(xx, yy, c)


def outline(cv: Cv, col=None, diag: bool = False, amt: float = -4.0, mix_to="#2b1b2c", mix_t: float = 0.45) -> Cv:
	"""Viền 1 px bao ngoài phần đục; màu = màu bên trong làm tối ngả tím (hoặc col cố định)."""
	src = cv.im.copy()
	sp = src.load()
	w, h = cv.w, cv.h
	nb = [(0, 1), (0, -1), (1, 0), (-1, 0)]
	if diag:
		nb += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
	for y in range(h):
		for x in range(w):
			if sp[x, y][3] > 0:
				continue
			for dx, dy in nb:
				xx, yy = x + dx, y + dy
				if 0 <= xx < w and 0 <= yy < h and sp[xx, yy][3] > 160:
					if col is not None:
						cv.p[x, y] = C(col)
					else:
						cv.p[x, y] = mix(tone(sp[xx, yy], amt), mix_to, mix_t)[:3] + (255,)
					break
	return cv


def band(cv: Cv, x0: int, x1: int, stops, rows: int = 3) -> None:
	"""stops = [(y, màu)…]; mỗi bậc đặc, pha điểm 'rows' hàng cuối trước bậc kế."""
	for k, (y0, c0) in enumerate(stops):
		y1 = stops[k + 1][0] if k + 1 < len(stops) else cv.h
		c1 = C(stops[k + 1][1]) if k + 1 < len(stops) else C(c0)
		c0 = C(c0)
		for y in range(y0, y1):
			d = y1 - y
			t = 0.0 if d > rows else (rows + 1 - d) / (rows + 1)
			for x in range(x0, x1):
				cv.set(x, y, c1 if dith(x, y, t) else c0)


def cloud(cv: Cv, ox: int, oy: int, circles, flat: int, pal=("#ffffff", "#f1f4f8", "#d3ddec", "#b2bfd8")) -> None:
	hi, base, sh, deep = (C(c) for c in pal)
	lx, ly = -0.45, -0.89
	xs = [c[0] - c[2] for c in circles] + [c[0] + c[2] for c in circles]
	ys = [c[1] - c[2] for c in circles]
	for y in range(int(min(ys)) - 1, flat + 1):
		for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
			best = None
			for cx, cy, r in circles:
				dx = (x + 0.5 - cx) / r
				dy = (y + 0.5 - cy) / r
				d = dx * dx + dy * dy
				if d <= 1.0 and (best is None or cy > best[2] or (cy == best[2] and d < best[3])):
					best = (dx, dy, cy, d)
			if best is None:
				continue
			s = best[0] * lx + best[1] * ly
			if y >= flat - 1:
				c = deep
			elif s > 0.5:
				c = hi
			elif s > -0.1:
				c = base
			elif s > -0.5:
				c = sh
			else:
				c = deep
			cv.set(ox + x, oy + y, c)


def comp(dst: Cv, src: Cv, x: int = 0, y: int = 0) -> None:
	dst.im.alpha_composite(src.im, (x, y))


def save(cv_or_im, page: str, name: str) -> str:
	d = os.path.join(OUT, page)
	os.makedirs(d, exist_ok=True)
	im = cv_or_im.im if isinstance(cv_or_im, Cv) else cv_or_im
	p = os.path.join(d, name + ".png")
	im.save(p)
	return p


def sheet(frames_) -> Image.Image:
	w = sum(f.w for f in frames_)
	h = max(f.h for f in frames_)
	im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	x = 0
	for f in frames_:
		im.alpha_composite(f.im, (x, h - f.h))
		x += f.w
	return im


def before_after(page: str, orig_dir: str, out_path: str, props) -> None:
	"""Ghép ảnh so sánh: nền cũ / mới ×2 (nearest) + bảng các mảnh cũ/mới ×4."""
	new_dir = os.path.join(OUT, page)
	old_bg = Image.open(os.path.join(orig_dir, "bg.png")).convert("RGBA")
	new_bg = Image.open(os.path.join(new_dir, "bg.png")).convert("RGBA")
	s = 2
	rows = []
	for name in props:
		o = Image.open(os.path.join(orig_dir, name + ".png")).convert("RGBA")
		n = Image.open(os.path.join(new_dir, name + ".png")).convert("RGBA")
		k = 4 if max(o.width, o.height) <= 80 else 2
		if o.width * k > 700:
			k = 1
		rows.append((o.resize((o.width * k, o.height * k), Image.NEAREST), n.resize((n.width * k, n.height * k), Image.NEAREST)))
	pw = max(max(a.width, b.width) for a, b in rows) * 2 + 30 if rows else 0
	ph = sum(max(a.height, b.height) + 8 for a, b in rows) + 8
	W = max(old_bg.width * s * 2 + 12, pw)
	H = old_bg.height * s + 12 + ph
	out = Image.new("RGBA", (W, H), (36, 32, 40, 255))
	out.alpha_composite(old_bg.resize((old_bg.width * s, old_bg.height * s), Image.NEAREST), (0, 0))
	out.alpha_composite(new_bg.resize((new_bg.width * s, new_bg.height * s), Image.NEAREST), (old_bg.width * s + 12, 0))
	y = old_bg.height * s + 12
	half = pw // 2
	chk = Image.new("RGBA", (W, ph), (36, 32, 40, 255))
	cp = chk.load()
	for yy in range(ph):
		for xx in range(W):
			if ((xx // 8) + (yy // 8)) % 2:
				cp[xx, yy] = (52, 48, 58, 255)
	out.alpha_composite(chk, (0, y))
	for a, b in rows:
		out.alpha_composite(a, (0, y))
		out.alpha_composite(b, (half, y))
		y += max(a.height, b.height) + 8
	out.save(out_path)
