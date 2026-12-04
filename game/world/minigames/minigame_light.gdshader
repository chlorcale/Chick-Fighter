shader_type canvas_item;
render_mode unshaded;

// Lớp ánh sáng phủ lên cảnh mini-game (khung 384×216, quad phủ đúng khung nên UV × view = toạ độ trang).
// Đọc màn hình đã vẽ rồi: chỉnh màu, phủ tối (nội thất), đèn/nến (nhân sáng + quầng), nắng, tia sáng xuyên + bụi
// lơ lửng, sóng sáng dưới nước / lấp lánh mặt nước, viền tối. Mọi hiệu ứng tính theo lưới pixel của trang và
// lượng tử hoá + pha điểm Bayer cho hợp pixel-art.

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform vec2 view = vec2(384.0, 216.0);
uniform float time_s = 0.0;

// chỉnh màu
uniform vec3 tint = vec3(1.0);
uniform vec3 lift = vec3(0.0);
uniform float saturation = 1.0;
uniform float contrast = 1.0;
uniform float vignette = 0.25;

// phủ tối (0 = không) + màu bóng tối
uniform float darkness = 0.0;
uniform vec3 shadow_color = vec3(0.18, 0.12, 0.22);

// đèn: (x, y, bán kính, cường độ) + (r, g, b, độ lập loè)
uniform int light_count = 0;
uniform vec4 lights[12];
uniform vec4 light_cols[12];

// nắng / quầng sáng lớn
uniform vec4 sun = vec4(320.0, 30.0, 120.0, 0.0);   // x, y, bán kính, cường độ
uniform vec3 sun_color = vec3(1.0, 0.85, 0.55);

// tia sáng xuyên (god rays)
uniform vec4 rays = vec4(300.0, -20.0, 2.2, 0.0);   // gốc x, y, góc (rad, hướng chiếu), cường độ
uniform vec3 ray_color = vec3(1.0, 0.92, 0.7);
uniform float ray_length = 260.0;
uniform float dust = 0.0;

// mặt nước: (x, y, w, h) + loại (0 = lấp lánh mặt nước, 1 = sóng sáng dưới nước)
uniform int water_count = 0;
uniform vec4 water[4];
uniform float water_kind[4];
uniform float water_strength = 0.35;

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int i = x + y * 4;
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[i] + 0.5) / 16.0;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// lượng tử hoá theo bậc + pha điểm → vệt sáng có bậc như vẽ tay
float steps(float v, float n, vec2 px) {
	float q = v * n;
	return (floor(q) + step(bayer4(px), fract(q))) / n;
}

float caustic(vec2 p, float t) {
	vec2 q = p * 0.09;
	float a = sin(q.x * 1.7 + t * 1.1 + sin(q.y * 2.3 + t * 0.7) * 1.4);
	float b = sin(q.y * 2.1 - t * 0.9 + sin(q.x * 1.3 - t * 0.6) * 1.6);
	float c = abs(a + b) * 0.5;
	return pow(1.0 - c, 6.0);
}

void fragment() {
	vec2 px = floor(UV * view);              // pixel của trang
	vec3 col = texture(screen_tex, SCREEN_UV).rgb;

	// --- chỉnh màu
	float l = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(l), col, saturation);
	col = (col - 0.5) * contrast + 0.5;
	col = col * tint + lift;

	// --- đèn (nhân sáng trên nền tối) + quầng
	float lit = 0.0;
	vec3 glow = vec3(0.0);
	for (int i = 0; i < light_count; i++) {
		vec4 L = lights[i];
		vec4 C = light_cols[i];
		float fl = 1.0 + C.a * (0.12 * sin(time_s * 9.0 + float(i) * 2.7) + 0.08 * sin(time_s * 23.0 + float(i) * 5.1));
		float d = length(px + 0.5 - L.xy) / max(L.z * fl, 1.0);
		float f = clamp(1.0 - d, 0.0, 1.0);
		f = f * f;
		lit += f * L.w;
		glow += C.rgb * f * L.w;
	}
	lit = steps(clamp(lit, 0.0, 1.0), 5.0, px);
	if (darkness > 0.0) {
		float dark = darkness * (1.0 - lit);
		col = mix(col, col * shadow_color * 2.2, dark);
	}
	col += col * glow * 0.6 + glow * 0.12 * (1.0 - darkness * 0.5);

	// --- nắng: quầng mềm cộng màu
	if (sun.w > 0.0) {
		float d = length(px + 0.5 - sun.xy) / sun.z;
		float f = clamp(1.0 - d, 0.0, 1.0);
		f = steps(f * f, 6.0, px);
		col += sun_color * f * sun.w;
	}

	// --- tia sáng xuyên: các vệt theo hướng chiếu, đậm nhạt theo nhiễu, mờ dần theo khoảng cách
	if (rays.w > 0.0) {
		vec2 dir = vec2(cos(rays.z), sin(rays.z));
		vec2 rel = px - rays.xy;
		float along = dot(rel, dir);
		float across = dot(rel, vec2(-dir.y, dir.x));
		if (along > 0.0) {
			float spread = across / (along * 0.35 + 18.0);
			float band = noise(vec2(spread * 6.0 + time_s * 0.15, 0.5)) * noise(vec2(spread * 13.0 - time_s * 0.1, 3.1));
			band = smoothstep(0.12, 0.55, band);
			float fade = clamp(1.0 - along / ray_length, 0.0, 1.0) * clamp(1.0 - abs(spread) * 0.9, 0.0, 1.0);
			float r = steps(band * fade, 4.0, px);
			col += ray_color * r * rays.w;
			// bụi lơ lửng trong tia sáng
			if (dust > 0.0) {
				vec2 cell = floor((px + vec2(time_s * 3.0, -time_s * 5.0)) / 7.0);
				float h = hash(cell);
				vec2 spot = fract((px + vec2(time_s * 3.0, -time_s * 5.0)) / 7.0);
				if (h > 0.9 && spot.x < 0.16 && spot.y < 0.16) {
					col += ray_color * dust * fade * band * (0.6 + 0.4 * sin(time_s * 3.0 + h * 40.0));
				}
			}
		}
	}

	// --- nước
	for (int i = 0; i < water_count; i++) {
		vec4 W = water[i];
		if (px.x >= W.x && px.x < W.x + W.z && px.y >= W.y && px.y < W.y + W.w) {
			if (water_kind[i] > 0.5) {
				float depth = (px.y - W.y) / max(W.w, 1.0);
				float c = caustic(px, time_s) * (1.0 - depth * 0.7);
				col += vec3(0.75, 0.95, 1.0) * steps(c, 3.0, px) * water_strength;
			} else {
				// lấp lánh: hạt sáng chớp tắt, dày hơn ở gần
				vec2 cell = floor(px / vec2(5.0, 3.0));
				float h = hash(cell + floor(time_s * 1.5) * 0.37);
				float tw = step(0.965, h) * (0.5 + 0.5 * sin(time_s * 8.0 + hash(cell) * 30.0));
				vec2 inner = mod(px, vec2(5.0, 3.0));
				float shape = (inner.y == 1.0 && inner.x >= 1.0 && inner.x <= 3.0) ? 1.0 : 0.0;
				col += vec3(1.0, 0.98, 0.9) * tw * shape * water_strength * 1.6;
			}
		}
	}

	// --- viền tối
	vec2 c = UV - 0.5;
	float v = clamp(1.0 - dot(c, c) * 2.6, 0.0, 1.0);
	col *= mix(1.0, steps(v, 8.0, px), vignette);

	COLOR = vec4(clamp(col, 0.0, 1.0), 1.0);
}
