extends RefCounted

## Bộ thông số ánh sáng theo trang mini-game (minigame_light.gd / .gdshader). Toạ độ theo khung 384×216.
## Khoá: tint, lift, saturation, contrast, vignette, darkness, shadow_color, sun (Vector4 x, y, bán kính, cường độ),
## sun_color, rays (Vector4 gốc x, y, góc rad, cường độ), ray_color, ray_length, dust, water_strength,
## lights [[x, y, bán kính, cường độ, Color, lập loè]], water [[x, y, w, h, loại 0 lấp lánh / 1 dưới nước]].

const WARM_DAY: Dictionary = {
	"tint": Color(1.03, 1.0, 0.95), "lift": Color(0.012, 0.006, 0.0), "saturation": 1.08, "contrast": 1.04,
	"vignette": 0.22,
}

const PRESETS: Dictionary = {
	# chòi cá tra: nắng sáng muộn từ trên trái, tia sáng xiên xuống ao, sóng sáng dưới nước, đèn dầu trong chòi
	"fish": {
		"sun": Vector4(40, -20, 170, 0.2), "sun_color": Color(1.0, 0.95, 0.78),
		"rays": Vector4(110, 60, 1.2, 0.15), "ray_color": Color(0.8, 0.95, 1.0), "ray_length": 150.0, "dust": 0.25,
		"lights": [[333, 45, 16, 0.7, Color(1.0, 0.78, 0.38), 0.8], [272, 54, 10, 0.4, Color(1.0, 0.72, 0.38), 0.0]],
		"water": [[59, 104, 177, 96, 1], [236, 154, 148, 46, 1], [59, 100, 325, 8, 0]], "water_strength": 0.3,
	},
	# ruộng lúa chín: chiều vàng, nắng trên trái + tia sáng, rơm bay; lấp lánh ô ruộng đã gặt + vũng nước
	"farm": {
		"tint": Color(1.05, 1.0, 0.9), "saturation": 1.1, "sun": Vector4(40, 14, 210, 0.22),
		"sun_color": Color(1.0, 0.85, 0.56), "rays": Vector4(40, 14, 0.5, 0.12), "ray_color": Color(1.0, 0.88, 0.6),
		"ray_length": 300.0, "dust": 0.35,
		"water": [[140, 100, 212, 50, 0], [128, 192, 44, 8, 0], [206, 204, 52, 8, 0], [14, 183, 32, 6, 0]],
		"water_strength": 0.3,
	},
	# công trường: sáng muộn nắng gắt từ trên trái, tia sáng xiên qua giàn giáo, bụi xi măng lơ lửng
	"site": {
		"tint": Color(1.04, 1.0, 0.94), "contrast": 1.06, "sun": Vector4(-30, -20, 200, 0.18),
		"sun_color": Color(1.0, 0.95, 0.78), "rays": Vector4(-30, -20, 0.62, 0.12), "ray_color": Color(1.0, 0.93, 0.75),
		"ray_length": 320.0, "dust": 0.45,
	},
	# quán cơm: trưa nắng; trong mái hiên tối hơn, bóng đèn treo + lửa bếp, ngoài phố nắng xuyên tán me
	"stall": {
		"sun": Vector4(380, 0, 150, 0.16), "sun_color": Color(1.0, 0.93, 0.72),
		"rays": Vector4(370, 0, 2.11, 0.12), "ray_color": Color(1.0, 0.94, 0.75), "ray_length": 220.0, "dust": 0.3,
		"lights": [[118, 38, 40, 0.55, Color(1.0, 0.84, 0.59), 0.15], [241, 38, 40, 0.55, Color(1.0, 0.84, 0.59), 0.15],
			[90, 124, 50, 0.75, Color(1.0, 0.55, 0.24), 0.9], [226, 73, 14, 0.7, Color(1.0, 0.31, 0.24), 0.0],
			[60, 165, 22, 0.3, Color(0.85, 0.95, 1.0), 0.0], [190, 165, 22, 0.3, Color(0.85, 0.95, 1.0), 0.0]],
	},
	# chở ghe (nhìn từ trên, trưa): nắng từ trên trái, lấp lánh dòng sông giữa hai bờ
	"boat": {"tint": Color(1.02, 1.01, 0.98), "sun": Vector4(-30, -40, 220, 0.12), "sun_color": Color(1.0, 0.95, 0.8),
		"water": [[82, 0, 220, 216, 0]], "water_strength": 0.28},
	# lớp học: sáng sớm, nắng xiên qua cửa sổ trái xuống bàn, đèn tuýp hai bên
	"class": {
		"rays": Vector4(36, 59, 1.03, 0.18), "ray_color": Color(1.0, 0.93, 0.75), "ray_length": 220.0, "dust": 0.5,
		"sun": Vector4(348, 59, 70, 0.1), "sun_color": Color(1.0, 0.95, 0.8),
		"lights": [[36, 17, 40, 0.35, Color(0.9, 0.96, 1.0), 0.1], [352, 17, 40, 0.35, Color(0.9, 0.96, 1.0), 0.1]],
		"vignette": 0.28,
	},
	# đình làng: tối ấm khói hương; nến đỏ + đèn lồng lụa lập loè, quầng trong khám thờ, nắng lọt cửa sổ song gỗ
	# (temple_game.gd thêm đèn lư hương sáng dần theo số nén nhang)
	"temple": {
		"darkness": 0.45, "shadow_color": Color(0.32, 0.17, 0.16), "saturation": 1.05, "vignette": 0.32,
		"rays": Vector4(68, 55, 1.23, 0.13), "ray_color": Color(1.0, 0.94, 0.78), "ray_length": 160.0, "dust": 0.55,
		"sun": Vector4(316, 55, 46, 0.1), "sun_color": Color(1.0, 0.94, 0.78),
		"lights": [[118, 90, 48, 0.85, Color(1.0, 0.67, 0.35), 1.0], [266, 90, 48, 0.85, Color(1.0, 0.67, 0.35), 1.0],
			[92, 14, 30, 0.6, Color(1.0, 0.43, 0.27), 0.4], [292, 14, 30, 0.6, Color(1.0, 0.43, 0.27), 0.4],
			[192, 88, 14, 0.6, Color(1.0, 0.78, 0.47), 0.9], [192, 80, 60, 0.4, Color(1.0, 0.75, 0.43), 0.0],
			[127, 37, 6, 0.5, Color(1.0, 0.45, 0.2), 0.6], [271, 37, 6, 0.5, Color(1.0, 0.45, 0.2), 0.6],
			[192, 196, 70, 0.35, Color(1.0, 0.7, 0.45), 0.0]],
	},
	# chùa Khmer: vàng rực, hào quang tượng Phật, nến sáp ong + đèn ngôi sao, nắng lọt cửa sổ vòm
	"khmer": {
		"darkness": 0.4, "shadow_color": Color(0.36, 0.2, 0.12), "vignette": 0.32,
		"rays": Vector4(70, 80, 1.23, 0.14), "ray_color": Color(1.0, 0.94, 0.78), "ray_length": 150.0, "dust": 0.55,
		"sun": Vector4(314, 80, 46, 0.1), "sun_color": Color(1.0, 0.94, 0.78),
		"lights": [[192, 42, 32, 0.8, Color(1.0, 0.84, 0.55), 0.1], [192, 70, 50, 0.45, Color(1.0, 0.84, 0.55), 0.0],
			[118, 90, 48, 0.85, Color(1.0, 0.75, 0.39), 1.0], [266, 90, 48, 0.85, Color(1.0, 0.75, 0.39), 1.0],
			[92, 14, 30, 0.6, Color(1.0, 0.84, 0.47), 0.4], [292, 14, 30, 0.6, Color(1.0, 0.84, 0.47), 0.4],
			[192, 88, 14, 0.6, Color(1.0, 0.78, 0.47), 0.9], [192, 196, 70, 0.35, Color(1.0, 0.7, 0.45), 0.0]],
	},
	# vé số: phố chiều muộn ấm, nắng xiên từ phải xuống vỉa hè, đèn quán cà phê + thánh giá xanh nhà thuốc
	"lottery": {
		"tint": Color(1.04, 0.99, 0.93), "sun": Vector4(370, 0, 170, 0.16), "sun_color": Color(1.0, 0.84, 0.58),
		"rays": Vector4(365, 0, 2.11, 0.12), "ray_color": Color(1.0, 0.9, 0.68), "ray_length": 240.0, "dust": 0.25,
		"lights": [[64, 70, 30, 0.55, Color(1.0, 0.82, 0.5), 0.0], [106, 78, 22, 0.35, Color(0.85, 0.95, 1.0), 0.0],
			[268, 48, 16, 0.7, Color(0.24, 0.9, 0.47), 0.3]],
	},
	# câu cá lóc: chiều trong, nắng trên trái xiên xuống, lấp lánh mặt kênh, đèn lồng đỏ trước chòi bên kia
	"fishing": {
		"tint": Color(1.04, 1.0, 0.94), "sun": Vector4(40, -20, 190, 0.18), "sun_color": Color(1.0, 0.94, 0.78),
		"rays": Vector4(40, -20, 0.75, 0.1), "ray_color": Color(1.0, 0.93, 0.75), "ray_length": 200.0, "dust": 0.2,
		"lights": [[297, 88, 12, 0.7, Color(1.0, 0.69, 0.38), 0.8], [272, 92, 9, 0.4, Color(1.0, 0.85, 0.56), 0.3]],
		"water": [[0, 118, 384, 28, 0], [110, 146, 274, 70, 0]], "water_strength": 0.32,
	},
	# thả diều: hoàng hôn rực quanh mặt trời (300,124), đèn cửa sổ chân trời, nắng lấp lánh mặt kênh
	"kite": {
		"tint": Color(1.05, 0.98, 0.95), "saturation": 1.12, "sun": Vector4(300, 124, 115, 0.3),
		"sun_color": Color(1.0, 0.69, 0.44), "vignette": 0.3,
		"lights": [[57, 146, 3, 0.8, Color(1.0, 0.82, 0.48), 0.2], [99, 146, 3, 0.8, Color(1.0, 0.82, 0.48), 0.2],
			[150, 146, 3, 0.8, Color(1.0, 0.82, 0.48), 0.2], [209, 146, 3, 0.8, Color(1.0, 0.82, 0.48), 0.2],
			[340, 146, 3, 0.8, Color(1.0, 0.82, 0.48), 0.2]],
		"water": [[0, 196, 384, 20, 0]], "water_strength": 0.35,
	},
	# ao tôm (nhìn từ trên, trưa): lấp lánh mặt ao + kênh, sáng nhất quanh máy sục khí
	"shrimp": {"tint": Color(1.0, 1.02, 1.0), "sun": Vector4(-40, -60, 240, 0.14), "sun_color": Color(1.0, 0.96, 0.84),
		"water": [[30, 44, 324, 138, 0], [46, 9, 338, 13, 0], [182, 21, 12, 27, 0]], "water_strength": 0.3,
		"lights": [[318, 64, 40, 0.25, Color(0.85, 1.0, 0.95), 0.0], [368, 60, 3, 0.8, Color(1.0, 0.31, 0.25), 0.0]]},
	# ruộng muối: trưa chói từ trên phải, biển + kênh nước mặn lấp lánh, hạt muối trong ô lấp lánh
	"salt": {
		"tint": Color(1.03, 1.02, 1.0), "contrast": 1.06, "sun": Vector4(300, 6, 200, 0.2),
		"sun_color": Color(1.0, 0.98, 0.91), "rays": Vector4(300, 6, 1.9, 0.07), "ray_length": 220.0,
		"water": [[0, 50, 384, 9, 0], [0, 114, 384, 12, 0], [39, 140, 306, 46, 0], [0, 64, 384, 35, 0]],
		"water_strength": 0.38,
	},
	# vườn rau: sáng sớm nắng thấp bên trái, lấp lánh kênh + mương + sương trên luống
	"veg": {
		"sun": Vector4(20, 50, 190, 0.16), "sun_color": Color(1.0, 0.89, 0.69),
		"rays": Vector4(20, 50, 0.3, 0.1), "ray_color": Color(1.0, 0.92, 0.75), "ray_length": 280.0, "dust": 0.3,
		"water": [[0, 74, 384, 15, 0], [0, 189, 384, 6, 0], [36, 160, 312, 24, 0]], "water_strength": 0.26,
	},
	# vườn nhà: chiều, nắng trên trái + tia sáng xiên, đèn hiên ấm nhẹ
	"garden": {"sun": Vector4(-30, -40, 220, 0.16), "sun_color": Color(1.0, 0.94, 0.78),
		"rays": Vector4(-30, -40, 0.75, 0.09), "ray_length": 300.0, "dust": 0.25,
		"lights": [[98, 28, 22, 0.35, Color(1.0, 0.82, 0.48), 0.3]]},
	# võng: hiên mát, trời sáng phía sau cột, hắt nắng ấm lên mép sàn (hammock_game.gd nhân màu theo giờ vào tint)
	"hammock": {"sun": Vector4(300, 50, 170, 0.16), "sun_color": Color(1.0, 0.86, 0.6),
		"rays": Vector4(320, 40, 2.6, 0.08), "dust": 0.35, "vignette": 0.32,
		"lights": [[192, 160, 80, 0.2, Color(1.0, 0.78, 0.5), 0.0]]},
}


static func preset(page: String) -> Dictionary:
	var out: Dictionary = WARM_DAY.duplicate()
	var p: Dictionary = PRESETS.get(page, {})
	for k in p:
		out[k] = p[k]
	return out
