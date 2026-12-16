// 收尾：整屏一次调色 + 很淡的画布纹 + 轻压角。参数先按参考图 B1 的量数取（整屏饱和度中位约 3%）。
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D canvas_tex : filter_linear, repeat_enable;
uniform float desat = 0.35;          // 往灰收多少
uniform vec3 shadow_tint = vec3(0.985, 0.995, 1.02);   // 暗部微冷
uniform vec3 high_tint = vec3(1.015, 1.0, 0.975);      // 亮部微暖
uniform float contrast = 1.04;
uniform float pivot = 0.42;
uniform float canvas_amount = 0.035;
uniform float vignette = 0.16;
uniform bool enabled = true;

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	if (enabled) {
		float l = dot(c, vec3(0.299, 0.587, 0.114));
		c = mix(c, vec3(l), desat);
		c = (c - pivot) * contrast + pivot;
		c *= mix(shadow_tint, high_tint, smoothstep(0.2, 0.8, l));
		float cv = texture(canvas_tex, FRAGCOORD.xy / 512.0).r - 0.5;
		c += cv * canvas_amount * (0.4 + 0.6 * l);
		vec2 q = SCREEN_UV - 0.5;
		c *= 1.0 - vignette * smoothstep(0.25, 0.85, length(q * vec2(1.0, 1.25)));
	}
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
