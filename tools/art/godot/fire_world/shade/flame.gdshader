// 小火苗：一片总对着镜头的方片，形状现算。COLOR 是颜色，UV2 = (各自的随机数, 多大)。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform float power = 0.75;
varying float id;
void vertex() {
	id = UV2.x;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz + (INV_VIEW_MATRIX[0].xyz * (UV.x - 0.5) * 1.24 + vec3(0.0, UV.y * 1.5, 0.0)) * UV2.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}
void fragment() {
	vec2 q = vec2(UV.x * 2.0 - 1.0, UV.y);
	float t = TIME * (1.5 + id) + id * 37.0;
	q.x += (wave(vec2(q.y * 2.6 - t * 1.6, id * 91.0)) - 0.5) * 1.1 * q.y;
	float wide = 0.62 * pow(1.0 - q.y, 0.75) * (0.55 + 0.45 * smoothstep(0.0, 0.22, q.y));
	float n = wave(vec2(q.x * 3.0 + id * 13.0, q.y * 3.4 - t * 2.2));
	float f = smoothstep(wide, wide * 0.15, abs(q.x) + n * 0.32 * q.y) * smoothstep(1.0, 0.55, q.y + n * 0.35);
	f *= 0.65 + 0.35 * wave(vec2(t * 2.1, id * 7.0));
	vec3 c = COLOR.rgb * vec3(1.0, 0.55, 0.22) * f * 0.8 + vec3(1.0, 0.82, 0.45) * pow(f, 3.0) * 1.1;
	ALBEDO = pow(max(c * power * dim, 0.0), vec3(1.0 / 2.2)) * step(0.004, f);
}
