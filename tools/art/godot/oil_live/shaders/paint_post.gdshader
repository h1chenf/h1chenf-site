// 屏幕后期（只过 3D 背景，角色之后才画）：
//  1. 揉边：取样位置按一张笔触噪声偏几个像素，模型的直边变成手抖的笔边。噪声跟着镜头平移，钉在活动层上。
//  2. 圆形八扇区 Kuwahara：每个像素在周围八个扇形里找颜色最均匀的那一片取平均。细节并成一块块颜料面，边缘还在。
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform int radius = 4;
uniform float amount = 1.0;
uniform float warp_px = 2.2;
uniform vec2 pan_px = vec2(0.0);       // 镜头在活动层上平移了多少像素
uniform float zoom = 1.0;
uniform float sharp = 8.0;

void fragment() {
	vec2 ps = SCREEN_PIXEL_SIZE;
	vec2 fp = (FRAGCOORD.xy - vec2(960.0, 540.0)) / zoom + pan_px;
	vec2 wv = vec2(texture(noise_tex, fp / 190.0).r, texture(noise_tex, fp.yx / 230.0 + 0.41).r) - 0.5;
	vec2 uv = SCREEN_UV + wv * warp_px * zoom * ps * 2.0;
	vec3 orig = texture(screen_tex, uv).rgb;
	vec3 m[8];
	vec3 s[8];
	float wsum[8];
	for (int k = 0; k < 8; k++) { m[k] = vec3(0.0); s[k] = vec3(0.0); wsum[k] = 0.0; }
	float rr = float(radius);
	for (int j = -radius; j <= radius; j++) {
		for (int i = -radius; i <= radius; i++) {
			vec2 o = vec2(float(i), float(j));
			float d2 = dot(o, o);
			if (d2 > rr * rr) { continue; }
			vec3 c = texture(screen_tex, uv + o * ps).rgb;
			float g = exp(-d2 / (rr * rr * 0.6));
			if (d2 < 0.5) {
				for (int k = 0; k < 8; k++) { m[k] += c * g; s[k] += c * c * g; wsum[k] += g; }
			} else {
				float a = atan(o.y, o.x) / 6.2831853 * 8.0 + 8.0;
				int k0 = int(floor(a)) % 8;
				int k1 = (k0 + 1) % 8;
				float f = fract(a);
				m[k0] += c * g * (1.0 - f); s[k0] += c * c * g * (1.0 - f); wsum[k0] += g * (1.0 - f);
				m[k1] += c * g * f; s[k1] += c * c * g * f; wsum[k1] += g * f;
			}
		}
	}
	vec3 acc = vec3(0.0);
	float wacc = 0.0;
	for (int k = 0; k < 8; k++) {
		vec3 mean = m[k] / wsum[k];
		vec3 var = abs(s[k] / wsum[k] - mean * mean);
		float sd = sqrt(var.r + var.g + var.b);
		float wk = 1.0 / (1.0 + pow(sd * 255.0, sharp * 0.5));
		acc += mean * wk;
		wacc += wk;
	}
	vec3 res = acc / max(wacc, 1e-6);
	COLOR = vec4(mix(orig, res, amount), 1.0);
}
