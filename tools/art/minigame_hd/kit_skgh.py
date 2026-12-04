"""Bộ cọ vẽ chung cho 4 trang mini-game HD kiểu Stardew Valley: site (phụ hồ), kite (thả diều), garden (vườn nhà),
hammock (nằm võng). Chỉ là thư viện – mỗi trang có build_<trang>.py riêng trong thư mục này.

Nguyên tắc màu: tô bóng đổi sắc (bóng ngả tím/lạnh, sáng ngả vàng/ấm), viền sẫm có màu (không đen tuyền),
pha điểm Bayer chỉ ở mép dải chuyển, vật liệu có vân (gạch + vữa, tre có mắt + dây buộc, ngói, đất cuốc…).
"""
from __future__ import annotations

import colorsys
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_race_backdrop import dith, h2, vnoise  # noqa: E402,F401

ROOT = HERE.parents[2]
OUT = ROOT / "game" / "art" / "minigames"
W, H = 384, 216

INK = (42, 27, 46, 255)        # mực viền: nâu tím sẫm
INK_SOFT = (66, 44, 58, 255)


# ============================================================================ màu

def C(c, a: int | None = None) -> tuple:
	if isinstance(c, str):
		s = c.lstrip("#")
		c = (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
	if len(c) == 3:
		c = tuple(c) + (255,)
	if a is not None:
		c = (c[0], c[1], c[2], a)
	return tuple(int(v) for v in c)


def mix(a, b, t: float) -> tuple:
	a, b = C(a), C(b)
	return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


def _rot(h: float, target: float, amt: float) -> float:
	d = (target - h + 0.5) % 1.0 - 0.5
	if abs(d) < amt:
		return target
	return (h + math.copysign(amt, d)) % 1.0


def sh(c, k: float) -> tuple:
	"""Đổi sắc theo bậc k: k<0 tối + ngả tím lạnh, k>0 sáng + ngả vàng ấm."""
	c = C(c)
	r, g, b = (v / 255.0 for v in c[:3])
	h, s, v = colorsys.rgb_to_hsv(r, g, b)
	if k < 0:
		n = -k
		if s < 0.06:
			h = 0.72
			s += 0.05 * n
		h = _rot(h, 0.74, 0.022 * n)
		v *= 0.83 ** n
		s = min(1.0, s + 0.05 * n)
	elif k > 0:
		n = k
		if s < 0.06:
			h = 0.12
			s += 0.04 * n
		h = _rot(h, 0.13, 0.018 * n)
		v = min(1.0, v + (1.0 - v) * 0.22 * n + 0.04 * n)
		s = max(0.0, s * (0.9 ** n))
	r, g, b = colorsys.hsv_to_rgb(h, s, v)
	return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)), c[3])


def ramp(c, lo: int = 2, hi: int = 2) -> list:
	"""[tối nhất … gốc … sáng nhất]."""
	return [sh(c, -k) for k in range(lo, 0, -1)] + [C(c)] + [sh(c, k) for k in range(1, hi + 1)]


# ============================================================================ khung vẽ

class Cv:
	def __init__(self, w: int, h: int, fill=None):
		self.w, self.h = w, h
		self.im = Image.new("RGBA", (w, h), C(fill) if fill is not None else (0, 0, 0, 0))
		self.p = self.im.load()

	@classmethod
	def of(cls, im: Image.Image) -> "Cv":
		cv = cls(im.width, im.height)
		cv.im = im.convert("RGBA")
		cv.p = cv.im.load()
		return cv

	def set(self, x, y, c) -> None:
		if c is None:
			return
		x, y = int(math.floor(x)), int(math.floor(y))
		if x < 0 or y < 0 or x >= self.w or y >= self.h:
			return
		c = C(c)
		if c[3] >= 255:
			self.p[x, y] = c
			return
		if c[3] <= 0:
			return
		b = self.p[x, y]
		if b[3] == 0:
			self.p[x, y] = c
			return
		a = c[3] / 255.0
		self.p[x, y] = (int(round(b[0] + (c[0] - b[0]) * a)), int(round(b[1] + (c[1] - b[1]) * a)),
			int(round(b[2] + (c[2] - b[2]) * a)), max(b[3], c[3]))

	def get(self, x, y) -> tuple:
		x, y = int(x), int(y)
		if 0 <= x < self.w and 0 <= y < self.h:
			return self.p[x, y]
		return (0, 0, 0, 0)

	def has(self, x, y) -> bool:
		return self.get(x, y)[3] > 0

	def box(self, x0, y0, x1, y1, c) -> None:
		"""Hình chữ nhật [x0,x1)×[y0,y1)."""
		for y in range(int(y0), int(y1)):
			for x in range(int(x0), int(x1)):
				self.set(x, y, c)

	def hl(self, x0, x1, y, c) -> None:
		self.box(x0, y, x1, y + 1, c)

	def vl(self, x, y0, y1, c) -> None:
		self.box(x, y0, x + 1, y1, c)

	def mask_poly(self, pts) -> list:
		m = Image.new("L", (self.w, self.h), 0)
		ImageDraw.Draw(m).polygon([(float(a), float(b)) for a, b in pts], fill=255)
		bb = m.getbbox()
		if not bb:
			return []
		mp = m.load()
		return [(x, y) for y in range(bb[1], bb[3]) for x in range(bb[0], bb[2]) if mp[x, y]]

	def poly(self, pts, c) -> None:
		for x, y in self.mask_poly(pts):
			self.set(x, y, c)

	def ell(self, cx, cy, rx, ry, c) -> None:
		for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
			for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
				dx = (xx + 0.5 - cx) / max(rx, 0.01)
				dy = (yy + 0.5 - cy) / max(ry, 0.01)
				if dx * dx + dy * dy <= 1.0:
					self.set(xx, yy, c)

	def line(self, x0, y0, x1, y1, c) -> None:
		x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
		dx, dy = abs(x1 - x0), -abs(y1 - y0)
		sx = 1 if x0 < x1 else -1
		sy = 1 if y0 < y1 else -1
		err = dx + dy
		while True:
			self.set(x0, y0, c)
			if x0 == x1 and y0 == y1:
				return
			e2 = 2 * err
			if e2 >= dy:
				err += dy
				x0 += sx
			if e2 <= dx:
				err += dx
				y0 += sy

	def pline(self, pts, c) -> None:
		for a, b in zip(pts, pts[1:]):
			self.line(a[0], a[1], b[0], b[1], c)

	def paste(self, src, x, y) -> None:
		if isinstance(src, Cv):
			src = src.im
		self.im.alpha_composite(src, (int(x), int(y)))

	def grid(self, ox, oy, rows, pal) -> None:
		for j, row in enumerate(rows):
			for i, ch in enumerate(row):
				if ch in ". ":
					continue
				self.set(ox + i, oy + j, pal[ch])


def layer(w: int = W, h: int = H) -> Cv:
	return Cv(w, h)


def outline(src, ink=INK, amt: float = 0.72, diag: bool = False) -> Cv:
	"""Viền ngoài có màu: pha màu điểm kề với mực sẫm (không đen tuyền)."""
	cv = src if isinstance(src, Cv) else Cv.of(src)
	out = Cv(cv.w, cv.h)
	out.im = cv.im.copy()
	out.p = out.im.load()
	nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (-1, 1), (1, -1), (-1, -1)] if diag else [])
	for y in range(cv.h):
		for x in range(cv.w):
			if cv.p[x, y][3] > 0:
				continue
			for dx, dy in nb:
				q = cv.get(x + dx, y + dy)
				if q[3] > 160:
					out.p[x, y] = mix(q, ink, amt)[:3] + (255,)
					break
	return out


def selfline(cv: Cv, ink=INK, amt: float = 0.6) -> None:
	"""Tối mép trong của hình (cho vật đã dán lên nền): điểm đục kề điểm trong suốt → sẫm lại."""
	src = cv.im.copy()
	sp = src.load()
	for y in range(cv.h):
		for x in range(cv.w):
			if sp[x, y][3] == 0:
				continue
			for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
				xx, yy = x + dx, y + dy
				if not (0 <= xx < cv.w and 0 <= yy < cv.h) or sp[xx, yy][3] == 0:
					cv.p[x, y] = mix(sp[x, y], ink, amt)[:3] + (sp[x, y][3],)
					break


def shadow(cv: Cv, cx, cy, rx, ry, col="#3b2a4a", a: int = 80) -> None:
	"""Bóng tiếp đất mềm: lõi đậm + mép pha điểm."""
	c = C(col, a)
	c2 = C(col, a // 2)
	for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
		for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
			dx = (xx + 0.5 - cx) / max(rx, 0.01)
			dy = (yy + 0.5 - cy) / max(ry, 0.01)
			d = dx * dx + dy * dy
			if d <= 0.55:
				cv.set(xx, yy, c)
			elif d <= 1.0:
				cv.set(xx, yy, c2 if (xx + yy) % 2 else c)


def save(cv, page: str, name: str, size=None) -> Path:
	im = cv.im if isinstance(cv, Cv) else cv
	if size is not None:
		assert im.size == tuple(size), f"{page}/{name}: {im.size} != {size}"
	d = OUT / page
	d.mkdir(parents=True, exist_ok=True)
	p = d / f"{name}.png"
	im.save(p)
	return p


def sheet(frames_: list, fw: int, fh: int) -> Cv:
	out = Cv(fw * len(frames_), fh)
	for i, f in enumerate(frames_):
		im = f.im if isinstance(f, Cv) else f
		out.im.alpha_composite(im, (i * fw, fh - im.height))
	out.p = out.im.load()
	return out


# ============================================================================ trời, mây

def sky(cv: Cv, y0: int, y1: int, stops, x0: int = 0, x1: int | None = None) -> None:
	"""Trời dải màu; chỉ 3 hàng cuối mỗi dải pha điểm sang dải sau (kiểu Stardew)."""
	x1 = cv.w if x1 is None else x1
	stops = [(y, C(c)) for y, c in stops]
	for y in range(y0, y1):
		k = max([i for i, (sy, _) in enumerate(stops) if sy <= y] or [0])
		c0 = stops[k][1]
		if k + 1 < len(stops):
			nxt, c1 = stops[k + 1]
			t = {nxt - 3: 0.25, nxt - 2: 0.5, nxt - 1: 0.75}.get(y, 0.0)
		else:
			c1, t = c0, 0.0
		for x in range(x0, x1):
			cv.set(x, y, c1 if dith(x, y, t) else c0)


def cloud_shape(w: int, h: int, seed: int) -> list:
	R = random.Random(seed)
	circles = []
	rb = h * 0.42
	n = max(3, int(w / (rb * 1.1)))
	for i in range(n):
		t = (i + 0.5) / n
		r = rb * (0.55 + 0.6 * math.sin(t * math.pi)) * R.uniform(0.85, 1.12)
		cx = r * 0.7 + t * (w - r * 1.4)
		cy = h - 2 - r * R.uniform(0.5, 0.8)
		circles.append((cx, cy, r))
	# đáy mây: chuỗi cụm thấp nối liền
	k = max(2, int(w / (h * 0.5)))
	for i in range(k):
		t = (i + 0.5) / k
		r = h * 0.3 * (0.6 + 0.5 * math.sin(t * math.pi))
		circles.append((2 + t * (w - 4), h - 1 - r * 0.6, r))
	return circles


def cloud(cv: Cv, ox: int, oy: int, w: int, h: int, seed: int, pal, light=(-0.45, -0.89), flat_rows: int = 2,
		bottom=None, vert: float = 0.0) -> None:
	"""pal = (hi, base, shade, deep); bottom: màu mép đáy (mặc định = deep, hoàng hôn thì là màu ánh hắt).
	vert: pha thêm chiều dọc (0..1) – mây hoàng hôn sáng dần xuống đáy thay vì sáng theo từng cụm."""
	hi, base, shd, deep = (C(c) for c in pal)
	bot = C(bottom) if bottom is not None else deep
	circles = cloud_shape(w, h, seed)
	flat = h - flat_rows
	lx, ly = light
	for y in range(h):
		for x in range(w):
			best = None
			for cx, cy, r in circles:
				dx = (x + 0.5 - cx) / r
				dy = (y + 0.5 - cy) / r
				d = dx * dx + dy * dy
				if d <= 1.0 and (best is None or cy > best[2] or (cy == best[2] and d < best[3])):
					best = (dx, dy, cy, d)
			if best is None or y > flat:
				continue
			s = best[0] * lx + best[1] * ly
			if vert:
				s = s * (1 - vert) + vert * ((y + 0.5) / h * 2.2 - 1.0)
			if y >= flat - 1:
				c = bot
			elif s > 0.45:
				c = hi
			elif s > -0.15:
				c = base
			elif s > -0.55:
				c = shd
			else:
				c = deep
			cv.set(ox + x, oy + y, c)


# ============================================================================ cây cối

def foliage(cv: Cv, circles, pal, seed: int, light=(-0.55, -0.83), fill_to: int | None = None, leafy: float = 0.32,
		rim: bool = True) -> None:
	"""Khối lá từ các cụm tròn (cx, cy, r). pal: 5 tông [sâu, tối, gốc, sáng, nắng].
	fill_to: tô kín từ chân các cụm xuống tới y này bằng tông tối (rặng cây)."""
	pal = [C(c) for c in pal]
	if not circles:
		return
	xs0 = int(min(c[0] - c[2] for c in circles)) - 1
	xs1 = int(max(c[0] + c[2] for c in circles)) + 2
	ys0 = int(min(c[1] - c[2] for c in circles)) - 1
	ys1 = int(max(c[1] + c[2] for c in circles)) + 2
	if fill_to is not None:
		ys1 = max(ys1, fill_to)
	lx, ly = light
	for y in range(ys0, ys1):
		for x in range(xs0, xs1):
			best = None
			for cx, cy, r in circles:
				dx = (x + 0.5 - cx) / r
				dy = (y + 0.5 - cy) / r
				d = dx * dx + dy * dy
				if d <= 1.0 and (best is None or cy > best[2]):
					best = (dx, dy, cy, d)
			if best is None:
				if fill_to is not None and y < fill_to:
					# dưới tán: chỉ tô nếu phía trên có lá
					above = any(abs(x + 0.5 - cx) <= r and y > cy for cx, cy, r in circles)
					if above:
						cv.set(x, y, pal[0] if (x * 7 + y * 3) % 11 else pal[1])
				continue
			dx, dy, _, d = best
			s = dx * lx + dy * ly
			n = (vnoise(x, y, 3, 4096, seed) - 0.5) * 2.0
			s += n * leafy
			if rim and d > 0.78 and dy > 0.1:
				s -= 0.5
			if s > 0.62:
				c = pal[4]
			elif s > 0.22:
				c = pal[3]
			elif s > -0.22:
				c = pal[2]
			elif s > -0.62:
				c = pal[1]
			else:
				c = pal[0]
			cv.set(x, y, c)
	# lốm đốm lá: vài chấm sáng/tối rời
	R = random.Random(seed)
	for cx, cy, r in circles:
		for _ in range(int(r * 0.8)):
			a = R.uniform(-math.pi, 0.2)
			rr = R.uniform(0.2, 0.85) * r
			x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
			cv.set(x, y, pal[4] if a < -1.4 else pal[3])


def tree_line(cv: Cv, x0: int, x1: int, base: int, hmin: int, hmax: int, pal, seed: int, rmin=5, rmax=9,
		light=(-0.55, -0.83), leafy=0.32) -> None:
	R = random.Random(seed)
	circles = []
	x = x0 - rmax
	while x < x1 + rmax:
		r = R.uniform(rmin, rmax)
		top = base - R.uniform(hmin, hmax)
		circles.append((x, top + r, r))
		if R.random() < 0.6:
			circles.append((x + r * 0.6, top + r * 1.6, r * 0.8))
		x += r * R.uniform(0.9, 1.4)
	foliage(cv, circles, pal, seed, light=light, fill_to=base, leafy=leafy)


def palm(cv: Cv, x: int, base: int, h: int, lean: float, pal: dict, size: int = 12, seed: int = 0, nuts: bool = True,
		fronds: int = 9) -> None:
	"""Dừa: thân cong có vằn đốt, tàu lá rủ có lá chét hai bên, buồng dừa.
	pal: trunk, trunk_d, trunk_l, leaf_d, leaf, leaf_l, nut (tuỳ chọn)."""
	R = random.Random(seed)
	pts = []
	for i in range(h):
		t = i / max(1, h - 1)
		pts.append((x + lean * t * t * h * 0.35, base - i))
	for i, (tx, ty) in enumerate(pts):
		wdt = 3 if i < h * 0.25 else 2
		ring = (i % 3 == 0)
		for k in range(wdt):
			c = pal["trunk_l"] if k == 0 else (pal["trunk_d"] if k == wdt - 1 else pal["trunk"])
			if ring:
				c = sh(c, -1)
			cv.set(tx + k - wdt // 2, ty, c)
	cx, cy = pts[-1][0], pts[-1][1] - 1
	base_angs = [math.pi - 0.55, -math.pi + 0.05, -math.pi * 0.8, -math.pi * 0.63, -math.pi * 0.5, -math.pi * 0.37,
		-math.pi * 0.2, -0.05, 0.55]
	angs = [a_ + R.uniform(-0.1, 0.1) for a_ in base_angs[: max(5, fronds)]] if fronds < 9 else 		[a_ + R.uniform(-0.1, 0.1) for a_ in base_angs]
	angs.sort(key=lambda a_: -math.sin(a_))   # tàu rủ thấp vẽ trước
	for a in angs:
		up = -math.sin(a)
		ln = size * R.uniform(0.88, 1.05) * (0.62 + 0.45 * (1 - abs(up)))
		if up > 0.6:
			col = pal["leaf_l"]
		elif up > 0.15:
			col = pal["leaf"]
		else:
			col = pal["leaf_d"]
		under = sh(col, -1)
		droop = 0.22 + 0.3 * (1 - max(0.0, up)) + (0.25 if up < 0 else 0.0)
		dirx = 1 if math.cos(a) >= 0 else -1
		steps = int(ln)
		for s in range(0, steps + 1):
			t = s / max(1, ln)
			px_ = cx + math.cos(a) * s
			py_ = cy + math.sin(a) * s * 0.85 + droop * t * t * ln
			cv.set(px_, py_, col)
			ll = int(round(2.0 * math.sin(math.pi * min(1.0, 0.1 + t)))) if s > 1 else 0
			for j in range(1, ll + 1):
				cv.set(px_ - dirx * (j // 2), py_ + j, under if j > 1 else col)
		cv.set(px_ + dirx, py_ + 1, under)
	cv.set(cx - 1, cy, pal["leaf_d"])
	cv.set(cx, cy, pal["leaf_d"])
	cv.set(cx + 1, cy, pal["leaf_d"])
	if nuts:
		for dx, dy in [(-1, 1), (1, 1), (0, 2)]:
			cv.set(cx + dx, cy + dy, pal.get("nut", "#6b5a2a"))
	cv.set(cx, cy - 1, pal["leaf_l"])


def hedge(cv: Cv, x0: int, x1: int, base: int, height: int, pal, seed: int, r: float = 6.0) -> None:
	"""Bụi rào/bụi cây thấp mép tròn."""
	R = random.Random(seed)
	circles = []
	x = x0 + r * 0.6
	while x < x1 - r * 0.4:
		rr = r * R.uniform(0.8, 1.2)
		circles.append((x, base - height + rr, rr))
		circles.append((x + rr * 0.5, base - rr * 0.8, rr * 0.9))
		x += rr * R.uniform(1.0, 1.4)
	foliage(cv, circles, pal, seed, fill_to=base)


def banana(cv: Cv, x: int, base: int, h: int, pal: dict, seed: int, leaves: int = 5, flip: int = 1) -> None:
	"""Bụi chuối: thân giả + tàu lá to cong rủ, gân giữa sáng, mép dưới tối, vài khe rách."""
	R = random.Random(seed)
	sh_ = int(h * 0.55)
	for i in range(sh_):
		wv = 4 if i < sh_ * 0.6 else 3
		for k in range(wv):
			c = pal["stem_l"] if k == 0 else (pal["stem_d"] if k == wv - 1 else pal["stem"])
			if (i * 3 + k * 5) % 11 == 0:
				c = pal["stem_d"]
			cv.set(x + k - 1, base - i, c)
	top = base - sh_
	specs = []
	for k in range(leaves):
		side = (-1 if k % 2 == 0 else 1) * flip
		lift = R.uniform(0.55, 1.2) if k > 1 else (1.5 if k == 0 else 1.35)
		specs.append((side, lift, R.uniform(0.85, 1.1)))
	specs.sort(key=lambda s_: s_[1])     # lá xoè thấp vẽ trước
	for side, lift, lscale in specs:
		a = -math.pi / 2 + side * (math.pi / 2 - lift * 0.95)
		ln = h * 0.9 * lscale
		wd = max(2.5, ln * 0.14)
		dark = lift < 0.8
		col, col_d, col_l = (pal["leaf_d"], sh(pal["leaf_d"], -1), pal["leaf"]) if dark else 			(pal["leaf"], pal["leaf_d"], pal["leaf_l"])
		steps = int(ln * 3)
		prev = None
		for s in range(steps + 1):
			t = s / steps
			px_ = x + math.cos(a) * t * ln
			py_ = top + math.sin(a) * t * ln + 0.75 * t * t * ln * (1.0 - 0.35 * lift / 1.5)
			if prev is not None:
				tx, ty = px_ - prev[0], py_ - prev[1]
				n = math.hypot(tx, ty) or 1.0
				nx, ny = -ty / n, tx / n
				if ny > 0:
					nx, ny = -nx, -ny     # pháp tuyến hướng lên
				w = wd * (math.sin(math.pi * min(1.0, t)) ** 0.6) if t > 0.08 else 0.6
				for jj in range(-int(w * 2), int(w * 2) + 1):
					j = jj / 2.0
					if R.random() < 0.025 and abs(j) > 1:
						continue
					c = col_l if j > w * 0.25 else (col if j > -w * 0.45 else col_d)
					cv.set(px_ + nx * j, py_ + ny * j, c)
				cv.set(px_, py_, pal["rib"])
			prev = (px_, py_)


def bamboo_clump(cv: Cv, x: int, base: int, h: int, pal: dict, seed: int, n: int = 6) -> None:
	"""Bụi tre: thân thẳng có mắt, ngọn cong + chòm lá thưa."""
	R = random.Random(seed)
	tops = []
	for k in range(n):
		bx = x + (k - n / 2) * 2 + R.randint(-1, 1)
		hh = h * R.uniform(0.75, 1.0)
		lean = (k - n / 2) * R.uniform(0.15, 0.35)
		for i in range(int(hh)):
			t = i / hh
			xx = bx + lean * t * t * hh * 0.5
			c = pal["stalk_l"] if k % 2 else pal["stalk"]
			if i % 7 == 0:
				c = pal["node"]
			cv.set(xx, base - i, c)
		tops.append((bx + lean * hh * 0.5, base - hh))
	circles = []
	for tx, ty in tops:
		for j in range(3):
			circles.append((tx + R.uniform(-5, 5), ty + R.uniform(0, h * 0.5), R.uniform(3, 5.5)))
	foliage(cv, circles, pal["leaf"], seed, leafy=0.55)


# ============================================================================ vật liệu

def grass_field(cv: Cv, x0, y0, x1, y1, pal, seed: int, blades: float = 0.05, flowers: float = 0.004,
		flower_cols=("#f4e27a", "#fff6e6", "#f29ab0", "#c9a4f0"), cell: int = 7, mask=None) -> None:
	"""Cỏ: mảng loang 3 tông (pha điểm ở mép mảng) + lá cỏ + hoa dại. pal: [sâu, tối, gốc, sáng, ngọn]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	for y in range(y0, y1):
		for x in range(x0, x1):
			if mask and not mask(x, y):
				continue
			n = vnoise(x, y * 1.3, cell, 4096, seed) + 0.35 * vnoise(x, y, 3, 4096, seed + 7)
			n /= 1.35
			if n < 0.3:
				c = pal[1]
				if n > 0.27 and dith(x, y, 0.5):
					c = pal[2]
			elif n < 0.64:
				c = pal[2]
				if n > 0.61 and dith(x, y, 0.5):
					c = pal[3]
			else:
				c = pal[3]
			cv.set(x, y, c)
	cnt = int((x1 - x0) * (y1 - y0) * blades)
	for _ in range(cnt):
		x, y = R.randrange(x0, x1), R.randrange(y0, y1)
		if mask and not mask(x, y):
			continue
		hgt = R.choice([1, 2, 2, 3])
		lean = R.choice([-1, 0, 0, 1])
		for i in range(hgt):
			cv.set(x + (lean if i == hgt - 1 else 0), y - i, pal[4] if i == hgt - 1 else pal[3])
		cv.set(x, y + 1, pal[0])
	cnt = int((x1 - x0) * (y1 - y0) * flowers)
	for _ in range(cnt):
		x, y = R.randrange(x0, x1), R.randrange(y0, y1)
		if mask and not mask(x, y):
			continue
		fc = C(R.choice(flower_cols))
		cv.set(x, y, fc)
		cv.set(x, y + 1, pal[1])


def tuft(cv: Cv, x, y, pal, seed: int, w: int = 5, h: int = 4) -> None:
	"""Búi cỏ nhô (vẽ đè lên nền)."""
	R = random.Random(seed)
	pal = [C(c) for c in pal]
	for i in range(w):
		hh = max(1, int(h * math.sin((i + 0.5) / w * math.pi) * R.uniform(0.6, 1.1)))
		lean = R.choice([-1, 0, 1])
		for k in range(hh):
			c = pal[4] if k == hh - 1 else (pal[3] if k > hh // 2 else pal[2])
			cv.set(x + i - w // 2 + (lean if k > hh // 2 else 0), y - k, c)
		cv.set(x + i - w // 2, y + 1, pal[0])


def dirt(cv: Cv, x0, y0, x1, y1, pal, seed: int, pebbles: float = 0.01, cell: int = 6, mask=None) -> None:
	"""Đất nện: loang 3 tông + sỏi có mặt sáng/bóng. pal: [sâu, tối, gốc, sáng, nắng]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	for y in range(y0, y1):
		for x in range(x0, x1):
			if mask and not mask(x, y):
				continue
			n = vnoise(x, y * 1.6, cell, 4096, seed) * 0.7 + vnoise(x, y, 2, 4096, seed + 3) * 0.3
			if n < 0.34:
				c = pal[1]
			elif n < 0.4:
				c = pal[1] if dith(x, y, 0.5) else pal[2]
			elif n < 0.64:
				c = pal[2]
			elif n < 0.7:
				c = pal[3] if dith(x, y, 0.5) else pal[2]
			else:
				c = pal[3]
			cv.set(x, y, c)
	for _ in range(int((x1 - x0) * (y1 - y0) * pebbles)):
		x, y = R.randrange(x0, x1), R.randrange(y0, y1)
		if mask and not mask(x, y):
			continue
		cv.set(x, y, pal[4])
		cv.set(x + 1, y, pal[3])
		cv.set(x, y + 1, pal[0])
		cv.set(x + 1, y + 1, pal[1])


def bricks(cv: Cv, x0, y0, x1, y1, seed: int, bw: int = 9, bh: int = 4, mortar="#cdb89c", pal=None,
		chips: float = 0.25, row_off: int = 0, burnt: float = 0.12) -> None:
	"""Tường gạch: từng viên có cạnh sáng trên, sẫm dưới/phải, sứt mẻ, vài viên sẫm cháy; mạch vữa 1 px."""
	R = random.Random(seed)
	pal = pal or ["#b65439", "#c2603f", "#a94a33", "#c86c4a", "#b85a44"]
	mortar = C(mortar)
	mortar_d = sh(mortar, -1)
	cv.box(x0, y0, x1, y1, mortar)
	r = row_off
	y = y0
	while y < y1:
		off = 0 if r % 2 == 0 else (bw + 1) // 2
		x = x0 - off
		while x < x1:
			bx0, bx1 = max(x, x0), min(x + bw, x1)
			by0, by1 = y, min(y + bh, y1)
			if bx1 - bx0 >= 1:
				base = C(R.choice(pal))
				if R.random() < burnt:
					base = sh(base, -1)
				lt, dk = sh(base, 1), sh(base, -1)
				for yy in range(by0, by1):
					for xx in range(bx0, bx1):
						c = base
						if yy == by0:
							c = lt
						elif yy == by1 - 1 or xx == bx1 - 1:
							c = dk
						if (xx * 5 + yy * 3 + seed) % 13 == 0:
							c = sh(c, -1)
						cv.set(xx, yy, c)
				if R.random() < chips:
					cx = R.choice([bx0, bx1 - 1])
					cv.set(cx, by0, mortar)
				if by1 < y1:
					cv.hl(bx0, bx1, by1, mortar_d if R.random() < 0.5 else mortar)
			x += bw + 1
		y += bh + 1
		r += 1


def plank_wood(cv: Cv, x0, y0, x1, y1, pal, seed: int, horizontal: bool = True, plank: int = 5, knots: bool = True) -> None:
	"""Ván gỗ có vân, mép ván sẫm, mắt gỗ. pal: [sâu, tối, gốc, sáng, nắng]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	if horizontal:
		y = y0
		k = 0
		while y < y1:
			ph = plank
			base = pal[2] if k % 2 == 0 else mix(pal[2], pal[3], 0.35)
			for yy in range(y, min(y + ph, y1)):
				for xx in range(x0, x1):
					c = base
					g = vnoise(xx * 0.25, yy * 3 + k * 17, 4, 4096, seed + k)
					if g > 0.68:
						c = sh(base, -1)
					elif g < 0.22:
						c = mix(base, pal[3], 0.6)
					if yy == y:
						c = pal[3]
					if yy == min(y + ph, y1) - 1:
						c = pal[1]
					cv.set(xx, yy, c)
			if knots and R.random() < 0.6:
				kx = R.randrange(x0 + 2, max(x0 + 3, x1 - 2))
				cv.set(kx, y + ph // 2, pal[0])
				cv.set(kx + 1, y + ph // 2, pal[1])
			y += ph
			k += 1
	else:
		x = x0
		k = 0
		while x < x1:
			pw = plank
			base = pal[2] if k % 2 == 0 else mix(pal[2], pal[3], 0.3)
			for xx in range(x, min(x + pw, x1)):
				for yy in range(y0, y1):
					c = base
					g = vnoise(xx * 3 + k * 13, yy * 0.25, 4, 4096, seed + k)
					if g > 0.68:
						c = sh(base, -1)
					elif g < 0.22:
						c = mix(base, pal[3], 0.6)
					if xx == x:
						c = pal[3]
					if xx == min(x + pw, x1) - 1:
						c = pal[1]
					cv.set(xx, yy, c)
			if knots and R.random() < 0.5:
				ky = R.randrange(y0 + 2, max(y0 + 3, y1 - 2))
				cv.set(x + pw // 2, ky, pal[0])
			x += pw
			k += 1


def bamboo_v(cv: Cv, x, y0, y1, pal: dict, w: int = 3, node: int = 9, phase: int = 0) -> None:
	"""Cây tre đứng: sáng trái, sẫm phải, mắt tre (vòng sẫm + gờ sáng)."""
	for y in range(int(y0), int(y1)):
		for k in range(w):
			c = pal["l"] if k == 0 else (pal["d"] if k == w - 1 else pal["m"])
			if (y + phase) % node == 0:
				c = pal["node"]
			elif (y + phase) % node == 1:
				c = pal["hi"] if k < w - 1 else pal["m"]
			cv.set(x + k, y, c)


def bamboo_h(cv: Cv, x0, x1, y, pal: dict, h: int = 2, node: int = 11, phase: int = 0) -> None:
	for x in range(int(x0), int(x1)):
		for k in range(h):
			c = pal["l"] if k == 0 else pal["d"]
			if (x + phase) % node == 0:
				c = pal["node"]
			cv.set(x, y + k, c)


def bamboo_line(cv: Cv, x0, y0, x1, y1, pal: dict, node: int = 10) -> None:
	"""Cây chéo dày 2 px (giằng)."""
	n = int(max(abs(x1 - x0), abs(y1 - y0)))
	for i in range(n + 1):
		t = i / max(1, n)
		x = x0 + (x1 - x0) * t
		y = y0 + (y1 - y0) * t
		c = pal["node"] if i % node == 0 else pal["l"]
		cv.set(x, y, c)
		cv.set(x, y + 1, pal["d"] if i % node else pal["node"])


def lash(cv: Cv, x, y, w: int, pal: dict, h: int = 3) -> None:
	"""Dây buộc quấn chéo (dây mây/dây dù)."""
	for j in range(h):
		for i in range(-1, w + 1):
			c = pal["rope_l"] if (i + j) % 2 == 0 else pal["rope"]
			cv.set(x + i, y + j, c)
	cv.set(x + w + 1, y + h, pal["rope"])
	cv.set(x + w + 1, y + h + 1, pal["rope_l"])


def clay_tiles(cv: Cv, x0, y0, x1, y1, pal, seed: int, tw: int = 6, th: int = 4, slant: float = 0.0) -> None:
	"""Mái ngói đất nung: hàng ngói vảy, mép dưới tròn có bóng, vài viên bạc màu/rêu.
	pal: [sâu, tối, gốc, sáng, nắng]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	for y in range(y0, y1):
		r = (y - y0) // th
		ry = (y - y0) % th
		off = (tw // 2) if r % 2 else 0
		for x in range(x0, x1):
			xx = int(x - slant * (y - y0)) + off
			rx = xx % tw
			key = (xx // tw, r)
			v = h2(key[0], key[1], seed)
			base = pal[2] if v < 0.7 else (pal[3] if v < 0.85 else mix(pal[2], "#7a8a5a", 0.25))
			c = base
			if ry == th - 1:
				c = pal[0] if rx in (0, tw - 1) else pal[1]
			elif ry == th - 2 and rx in (0, tw - 1):
				c = pal[1]
			elif ry == 0 and 1 <= rx <= tw - 3:
				c = pal[3] if base != pal[3] else pal[4]
			elif rx == tw - 1:
				c = pal[1]
			cv.set(x, y, c)


def concrete(cv: Cv, x0, y0, x1, y1, pal, seed: int, stains: bool = True) -> None:
	"""Bê tông: loang mịn + vệt ố chảy dọc + lỗ rỗ. pal: [sâu, tối, gốc, sáng, nắng]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	for y in range(y0, y1):
		for x in range(x0, x1):
			n = vnoise(x, y * 1.4, 5, 4096, seed) * 0.75 + vnoise(x, y, 2, 4096, seed + 5) * 0.25
			c = pal[2]
			if n > 0.7:
				c = pal[3]
			elif n < 0.26:
				c = mix(pal[2], pal[1], 0.55)
			cv.set(x, y, c)
	if stains:
		for _ in range(max(1, (x1 - x0) // 6)):
			sx = R.randrange(x0, max(x0 + 1, x1))
			ln = R.randint(2, max(3, (y1 - y0) // 2))
			sy = y0 + R.randint(0, max(0, (y1 - y0) // 3))
			for i in range(ln):
				if R.random() < 0.85:
					cv.set(sx, sy + i, mix(pal[1], pal[0], 0.3))
	for _ in range(int((x1 - x0) * (y1 - y0) * 0.015)):
		cv.set(R.randrange(x0, max(x0 + 1, x1)), R.randrange(y0, max(y0 + 1, y1)), pal[0])


def ripple_water(cv: Cv, x0, y0, x1, y1, pal, seed: int, refl=None) -> None:
	"""Mặt nước tĩnh: dải ngang + gợn sáng. pal: [sâu, tối, gốc, sáng, lấp lánh]."""
	pal = [C(c) for c in pal]
	R = random.Random(seed)
	for y in range(y0, y1):
		t = (y - y0) / max(1, y1 - y0)
		for x in range(x0, x1):
			c = pal[3] if t < 0.25 else pal[2]
			if t > 0.7:
				c = pal[1]
			cv.set(x, y, c)
	for _ in range(int((x1 - x0) * (y1 - y0) * 0.02)):
		x, y = R.randrange(x0, x1), R.randrange(y0, y1)
		ln = R.randint(2, 6)
		cv.hl(x, x + ln, y, pal[4] if R.random() < 0.4 else pal[3])


def preview_sheet(items, scale: int = 2, bg=(64, 72, 80, 255), maxw: int = 1600) -> Image.Image:
	"""Ghép ảnh xem thử: items = [(nhãn, Image)] – phóng ×scale, xếp dòng."""
	ims = [(n, i.resize((i.width * scale, i.height * scale), Image.NEAREST)) for n, i in items]
	rows = []
	x = y = rh = 0
	pos = []
	for n, im in ims:
		if x + im.width > maxw and x > 0:
			x = 0
			y += rh + 10
			rh = 0
		pos.append((x, y))
		x += im.width + 10
		rh = max(rh, im.height)
	out = Image.new("RGBA", (maxw, y + rh), bg)
	for (n, im), p in zip(ims, pos):
		out.alpha_composite(im, p)
	return out
