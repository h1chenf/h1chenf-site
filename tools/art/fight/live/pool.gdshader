shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled, depth_draw_never;
// 贴着地的一摊：鹤腿淌下来的墨、人踩着的湿印子。边上高低不平，按世界里的位置取，不跟着滑。
uniform sampler2D fibre : filter_linear, repeat_enable;
uniform vec3 ink = vec3(0.045, 0.042, 0.045);
varying vec2 at;
varying vec4 tone;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	tone = COLOR;
}
void fragment() {
	vec2 d = (UV - 0.5) * 2.0;
	float n = (texture(fibre, vec2(at.x * 0.004 + at.y * 0.013, at.x * 0.021 + at.y * 0.008)).r - 0.5) * 6.0;
	float r = length(d) + 0.10 * n;
	ALBEDO = ink;
	ALPHA = smoothstep(0.92, 0.74, r) * tone.a;
}
