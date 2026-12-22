// 谷雾 / 腰云：夹在两层远山之间的一块半透明板，慢慢横着飘。
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D brush_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 mist_color : source_color = vec3(0.53, 0.54, 0.56);
uniform float density = 0.6;
uniform float drift = 0.004;
uniform float seed = 0.0;
uniform float t_override = -1.0;

void fragment() {
	float t = t_override >= 0.0 ? t_override : TIME;
	vec2 uv = UV;
	float n = texture(noise_tex, vec2(uv.x * 2.3 + seed + t * drift, uv.y * 0.9 + seed * 0.7)).r;
	float n2 = texture(brush_tex, vec2(uv.x * 6.0 - t * drift * 0.5, uv.y * 2.0 + seed)).r;
	// 下浓上淡，上沿被噪声啃成一缕一缕
	float prof = smoothstep(0.0, 0.75, uv.y + (n - 0.5) * 0.55);
	float a = prof * density * (0.75 + 0.5 * (n2 - 0.5));
	a *= smoothstep(0.0, 0.08, uv.x) * smoothstep(1.0, 0.92, uv.x);
	ALBEDO = mist_color * (1.0 + 0.06 * (n2 - 0.5));
	ALPHA = clamp(a, 0.0, 1.0);
}
