// 收尾：整屏一次调色 + 很淡的画布纹 + 轻压角。
// 明度只在亮度上做 S 曲线（不放大颜色），按参考图 B1 的量数取：暗框和亮雾两头拉开、中间调少（B1 缩小后 0–2 档 37%、4–6 档 39%、2–4 档只有 8%）。
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D canvas_tex : filter_linear, repeat_enable;
uniform float desat = 0.3;           // 往灰收多少（B1 整屏饱和度中位约 3%）
uniform vec3 shadow_tint = vec3(0.985, 0.995, 1.02);   // 暗部微冷
uniform vec3 high_tint = vec3(1.012, 1.0, 0.98);       // 亮部微暖
uniform float pivot = 0.34;          // S 曲线拐点（sRGB 亮度）
uniform float g_lo = 1.22;           // >1 压暗部
uniform float g_hi = 1.06;           // >1 提亮部（雾要留在 V5.4 上下，最亮让给针塔）
uniform float canvas_amount = 0.035;
uniform float vignette = 0.16;
uniform bool enabled = true;

float curve(float l) {
	if (l < pivot) {
		return pivot * pow(l / pivot, g_lo);
	}
	return 1.0 - (1.0 - pivot) * pow((1.0 - l) / (1.0 - pivot), g_hi);
}

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	if (enabled) {
		float l = max(dot(c, vec3(0.299, 0.587, 0.114)), 1e-4);
		c = mix(c, vec3(l), desat);
		float l2 = curve(clamp(l, 0.0, 1.0));
		c = c * (l2 / l);
		c *= mix(shadow_tint, high_tint, smoothstep(0.2, 0.8, l2));
		float cv = texture(canvas_tex, FRAGCOORD.xy / 512.0).r - 0.5;
		c += cv * canvas_amount * (0.4 + 0.6 * l2);
		vec2 q = SCREEN_UV - 0.5;
		c *= 1.0 - vignette * smoothstep(0.25, 0.85, length(q * vec2(1.0, 1.25)));
	}
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
