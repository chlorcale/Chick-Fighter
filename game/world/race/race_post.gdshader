// Hậu kỳ màn đua (đặt trên TextureRect hiện SubViewport 576×324 phóng ×2) – brawl_race.gd chỉnh uniform mỗi khung.
// Chỉnh màu như tranh tiệm xe: bóng hơi tím, sáng hơi vàng ấm; loá sáng mềm (bloom), hơi nóng rung chân trời ban
// ngày, mờ tốc độ toả từ tâm khi xả lửa / chạy nhanh, viền tối (vignette).
shader_type canvas_item;

uniform float speed : hint_range(0.0, 1.0) = 0.0;      // 0..1 – mờ tốc độ ở mép màn hình
uniform float bloom : hint_range(0.0, 1.0) = 0.35;
uniform float vignette : hint_range(0.0, 1.0) = 0.45;
uniform float haze : hint_range(0.0, 1.0) = 0.0;       // hơi nóng ban ngày
uniform float horizon = 0.52;                           // y (0..1) chân trời
uniform float saturation = 1.12;
uniform vec3 shadow_tint = vec3(0.92, 0.9, 1.06);
uniform vec3 light_tint = vec3(1.05, 1.0, 0.9);
uniform float flash : hint_range(0.0, 1.0) = 0.0;       // loé trắng khi bị đánh / về đích

vec3 grade(vec3 c) {
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(vec3(l), c, saturation);
	c *= mix(shadow_tint, light_tint, smoothstep(0.2, 0.8, l));
	return c;
}

void fragment() {
	vec2 uv = UV;
	vec2 px = TEXTURE_PIXEL_SIZE;
	// hơi nóng: lượn ngang một dải mỏng ngay trên mặt đường gần chân trời
	float band = haze * smoothstep(0.06, 0.0, abs(uv.y - horizon - 0.03));
	uv.x += sin(uv.y * 340.0 + TIME * 7.0) * px.x * 0.9 * band;
	vec3 col = texture(TEXTURE, uv).rgb;
	// mờ tốc độ: lấy mẫu dọc tia từ tâm, mạnh dần ra mép
	vec2 dir = uv - vec2(0.5, 0.55);
	float edge = smoothstep(0.18, 0.7, length(dir));
	if (speed > 0.01) {
		vec3 acc = col;
		for (int k = 1; k <= 4; k++) {
			acc += texture(TEXTURE, uv - dir * float(k) * 0.012 * speed * edge).rgb;
		}
		col = acc / 5.0;
	}
	// bloom: chỗ sáng toả nhẹ ra xung quanh (8 mẫu cách 2 điểm ảnh)
	vec3 glow = vec3(0.0);
	for (int k = 0; k < 8; k++) {
		float a = float(k) * 0.785398;
		vec3 s = texture(TEXTURE, uv + vec2(cos(a), sin(a)) * px * 2.5).rgb;
		glow += max(s - vec3(0.72), vec3(0.0));
	}
	col += glow / 8.0 * bloom * 2.2;
	col = grade(col);
	// vignette
	vec2 v = UV - vec2(0.5, 0.48);
	v.x *= 1.25;
	float vg = smoothstep(0.38, 0.92, length(v));
	col *= 1.0 - vg * vignette;
	col = mix(col, vec3(1.0), flash);
	COLOR = vec4(col, 1.0);
}
