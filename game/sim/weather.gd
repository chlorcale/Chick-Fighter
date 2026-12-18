extends RefCounted

## THỜI TIẾT (owner duyệt 2026-12-14): mỗi ngày một kiểu, tất định theo số ngày (không cần lưu) – trình diễn là chính:
##   clear  nắng ráo
##   cloudy âm u cả ngày (trời xám, chim thưa)
##   rain   mưa chiều kiểu miền Tây: trời âm u, rồi mưa một khúc (thường 13–18 giờ), tạnh thì còn âm u
##   storm  giông: như rain nhưng mưa nặng hạt, chớp sáng + sấm
##   fog    sương mù sáng sớm, tan dần tới khoảng 9–10 giờ
## Đêm trước ngày có mưa (Goods.rains_on, tự tưới vườn) → sáng ngày đó chắc chắn có sương mù hoặc âm u cho khớp.
## Ngày 1–2 luôn nắng (cảnh mở đầu). Dùng: Weather.at() → {"kind", "rain", "fog", "cloud", "storm"} cường độ 0–1
## tại giờ hiện tại; Weather.label() → chữ cho đồng hồ ("Mưa chiều", "Sương mù sáng"…).
## Hiệu ứng: game/world/weather_fx.gd (bản đồ + sới ngoài trời), tiếng mưa: AudioDirector lớp &"rain".

const Goods := preload("res://game/data/goods.gd")

const KINDS: Array[StringName] = [&"clear", &"cloudy", &"rain", &"storm", &"fog"]
const NAMES: Dictionary = {&"clear": "Nắng ráo", &"cloudy": "Âm u", &"rain": "Mưa chiều", &"storm": "Giông chiều", &"fog": "Sương mù sáng"}
## Chỉnh tay khi cần test: khác &"" thì mọi ngày dùng kiểu này.
static var force_kind: StringName = &""


static func _roll(day: int, salt: int) -> float:
	return float(posmod(hash("weather|%d|%d" % [day, salt]), 10007)) / 10007.0


## Kiểu thời tiết của ngày day.
static func kind(day: int = -1) -> StringName:
	if force_kind != &"":
		return force_kind
	var d: int = GameState.day if day < 0 else day
	if d <= 2:
		return &"clear"
	var r: float = _roll(d, 1)
	if Goods.rains_on(d):
		return &"fog" if r < 0.6 else &"cloudy" # đêm qua mưa: sáng ra sương / âm u
	if r < 0.46:
		return &"clear"
	if r < 0.60:
		return &"cloudy"
	if r < 0.80:
		return &"rain"
	if r < 0.86:
		return &"storm"
	return &"fog"


## Khung giờ mưa [từ, tới] (phút) của ngày mưa/giông.
static func rain_window(day: int = -1) -> Vector2i:
	var d: int = GameState.day if day < 0 else day
	var start: int = 13 * 60 + int(_roll(d, 2) * 3.0) * 60 + int(_roll(d, 3) * 2.0) * 30 # 13:00–15:30
	var length: int = 90 + int(_roll(d, 4) * 4.0) * 30                                     # 1,5–3 giờ
	return Vector2i(start, start + length)


## Cường độ tại phút m của ngày day: {"kind", "rain" 0–1, "fog" 0–1, "cloud" 0–1, "storm": bool}.
static func at(m: int = -1, day: int = -1) -> Dictionary:
	var d: int = GameState.day if day < 0 else day
	var mm: int = GameState.minutes if m < 0 else m
	var k: StringName = kind(d)
	var out: Dictionary = {"kind": k, "rain": 0.0, "fog": 0.0, "cloud": 0.0, "storm": false}
	match k:
		&"cloudy":
			out["cloud"] = 0.7
		&"rain", &"storm":
			var w: Vector2i = rain_window(d)
			# mây kéo tới 1 giờ trước, mưa nặng hạt dần trong 20 phút, tạnh dần 20 phút cuối, còn âm u tới tối
			var before: float = smoothstep(float(w.x - 60), float(w.x), float(mm))
			var ramp_in: float = smoothstep(float(w.x), float(w.x + 20), float(mm))
			var ramp_out: float = 1.0 - smoothstep(float(w.y - 20), float(w.y), float(mm))
			var heavy: float = 1.0 if k == &"storm" else 0.65
			out["rain"] = heavy * ramp_in * ramp_out if mm < w.y else 0.0
			out["cloud"] = maxf(before, 0.6 if mm >= w.y else 0.0) * (1.0 if k == &"storm" else 0.85)
			out["storm"] = k == &"storm" and float(out["rain"]) > 0.3
		&"fog":
			out["fog"] = 1.0 - smoothstep(float(8 * 60), float(9 * 60 + 45), float(mm))
			out["cloud"] = 0.35 * float(out["fog"])
	return out


## Chữ ngắn cho đồng hồ/bảng: kiểu của ngày + trạng thái lúc này ("Mưa chiều · đang mưa").
static func label(m: int = -1, day: int = -1) -> String:
	var w: Dictionary = at(m, day)
	var k: StringName = w["kind"]
	var text: String = String(NAMES.get(k, ""))
	if k == &"rain" or k == &"storm":
		if float(w["rain"]) > 0.05:
			text += " · đang mưa"
		elif float(w["cloud"]) >= 0.6 and (GameState.minutes if m < 0 else m) >= rain_window(day).y:
			text = "Mưa tạnh, trời âm u"
	elif k == &"fog" and float(w["fog"]) <= 0.01:
		text = "Sương tan, nắng ráo"
	return text


## Lúc này đang mưa.
static func is_wet(m: int = -1, day: int = -1) -> bool:
	return float(at(m, day)["rain"]) > 0.05
