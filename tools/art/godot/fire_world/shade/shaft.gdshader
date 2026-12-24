// 从水面慢慢升起来的一道光尘：细、直、上头散掉。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform float power = 0.30;
varying float id;
void vertex() {
	id = UV2.x;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz + INV_VIEW_MATRIX[0].xyz * (UV.x - 0.5) * (0.35 + 0.5 * id) + vec3(0.0, UV.y * UV2.y, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}
void fragment() {
	float x = UV.x * 2.0 - 1.0;
	float n = wave(vec2(UV.x * 5.0 + id * 40.0, UV.y * 7.0 - TIME * (0.25 + 0.2 * id))), m = wave(vec2(id * 90.0, TIME * 0.22));
	float f = exp(-x * x * 7.0) * pow(1.0 - UV.y, 1.6) * smoothstep(0.0, 0.04, UV.y) * (0.35 + 0.9 * n) * smoothstep(0.25, 0.8, m);
	vec3 c = COLOR.rgb * f * COLOR.a * power;
	ALBEDO = pow(max(c * dim, 0.0), vec3(1.0 / 2.2)) * smoothstep(0.0, 0.05, f);
}
