shader_type canvas_item;
// Hậu kỳ toàn màn hình (game/fx/post_fx.gd): đọc ảnh đã vẽ của các lớp bên dưới (sân, làng, nhà), chỉnh màu nhẹ cho
// rực kiểu tranh miền Tây, bloom mềm quanh chỗ sáng (đèn đêm, lửa, chớp đòn) và viền tối nhẹ. Điểm ảnh gốc giữ nét
// (lấy mẫu đúng mip 0), chỉ lớp sáng cộng thêm là mờ.
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float saturation = 1.12;
uniform float contrast = 1.05;
uniform float bloom = 0.55;
uniform float bloom_threshold = 0.76;
uniform float vignette = 0.28;
uniform vec3 lift = vec3(0.012, 0.008, 0.02);

float luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }

void fragment() {
	vec2 uv = SCREEN_UV;
	vec3 c = textureLod(screen_tex, uv, 0.0).rgb;
	// bloom: trung bình hai mức mip (mờ vừa + mờ rộng), chỉ phần vượt ngưỡng sáng
	vec3 b = textureLod(screen_tex, uv, 2.5).rgb * 0.45 + textureLod(screen_tex, uv, 4.0).rgb * 0.35
		+ textureLod(screen_tex, uv, 5.5).rgb * 0.2;
	float over = max(luma(b) - bloom_threshold, 0.0) / max(1.0 - bloom_threshold, 0.001);
	vec3 glow = b * over * bloom;
	// màu: tương phản quanh 0.5, bão hoà nhẹ, nâng bóng tối một chút (không đen kịt)
	c = (c - 0.5) * contrast + 0.5;
	float l = luma(c);
	c = mix(vec3(l), c, saturation);
	c = c + lift * (1.0 - l);
	c += glow;
	// viền tối: elip theo tỉ lệ khung hình
	vec2 d = (uv - 0.5) * vec2(1.0, 0.75);
	float v = smoothstep(0.3, 0.75, length(d) * 1.25);
	c *= 1.0 - vignette * v;
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
