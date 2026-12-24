// 近处的火星：真在场景里，慢慢往上飘，镜头走它也跟着错开。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform float speed = 0.22;         // 一秒升几米
uniform float top = 9.0;
varying float fade;
varying float r;
void vertex() {
	r = UV2.x;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float y = mod(w.y + TIME * speed * (0.5 + r), top);
	w = vec3(w.x + sin(TIME * (0.4 + 0.5 * r) + r * 50.0) * 0.35 * (0.3 + y * 0.12), y, w.z + sin(TIME * 0.31 + r * 90.0) * 0.3);
	w += (INV_VIEW_MATRIX[0].xyz * (UV.x - 0.5) + INV_VIEW_MATRIX[1].xyz * (UV.y - 0.5)) * 3.6 * UV2.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
	fade = COLOR.a * smoothstep(0.0, 0.5, y) * smoothstep(top, top * 0.45, y) * (0.5 + 0.5 * sin(TIME * (1.3 + 2.0 * r) + r * 70.0));
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	q *= 0.75 + 0.9 * wave(q * 1.7 + r * 90.0);          // 灰屑不是正圆的
	float f = exp(-dot(q, q) * 5.0) * max(fade, 0.0);
	vec3 c = COLOR.rgb * f * 1.1 + mix(COLOR.rgb, vec3(1.0), 0.3) * f * f * 0.35;
	ALBEDO = pow(max(c * dim, 0.0), vec3(1.0 / 2.2)) * smoothstep(0.0, 0.05, f);
}
