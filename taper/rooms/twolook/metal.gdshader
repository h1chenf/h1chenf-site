shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 吊在半空的铁东西（八音盒、弦轮、线）：黑的，朝天的棱上有一线光，那道光扫到就亮。
uniform vec3 dark = vec3(0.007);
uniform vec3 skim = vec3(0.10);
uniform float catch_ = 0.0;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	if (dot(n, v) < 0.0) {
		n = -n;
	}
	float rim = pow(1.0 - abs(dot(n, v)), 2.4) * smoothstep(-0.2, 0.7, n.y);
	float side = clamp(dot(n, normalize(vec3(shaft_dir.x, shaft_dir.y, 0.15))), 0.0, 1.0);
	ALBEDO = scr(dark * (0.8 + 0.5 * n.z) + skim * rim + shaft_col * shaft(wp.xy, 0.30) * catch_ * side);
}
