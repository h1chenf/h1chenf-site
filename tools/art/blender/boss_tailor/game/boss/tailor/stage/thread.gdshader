// 吊裙子的线：细细一条亮灰。
shader_type spatial;
render_mode unshaded, cull_disabled;
#include "stage_light.gdshaderinc"

uniform vec3 col = vec3(0.30, 0.33, 0.37);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float s = spot_at(spot, vec2(wpos.x, -wpos.z)) + spot_at(spot_b, vec2(wpos.x, -wpos.z));
	vec3 y = col * (house * 0.85 + 0.04 + 0.6 * s);
	ALBEDO = show(mix(y, FOG_COL * house, fog_at(CAM_Z - wpos.z)));
}
