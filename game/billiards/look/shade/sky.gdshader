shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 四周的灰暗：没有墙，只有很慢很淡的一层灰雾
uniform vec3 night = vec3(0.105, 0.108, 0.116);
varying vec3 dir;

void vertex() { dir = VERTEX; }

void fragment() {
	vec3 d = normalize(dir);
	float a = atan(d.z, d.x);
	vec2 q = vec2(cos(a), sin(a)) * 1.6 + vec2(0.0, d.y * 2.2) + TIME * 0.006;
	float fog = clouds(q) * 0.7 + clouds(q * 2.3 + 8.0) * 0.3;
	vec3 c = lin(night) * mix(1.0, 0.36, smoothstep(0.0, 0.75, d.y)) * (0.72 + 0.56 * fog);
	ALBEDO = show(c, FRAGCOORD.xy);
}
