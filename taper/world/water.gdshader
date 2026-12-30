shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://world/air.gdshaderinc"
// 水：黑的，斜着看才照见一点天。大半盖在雾海底下。

varying vec3 at;
varying vec3 eye;

void vertex() {
	at = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

void fragment() {
	vec3 dir = normalize(at - eye);
	float ripple = (dots(at.xz * vec2(0.10, 0.9)) + 0.5 * dots(at.xz * vec2(0.35, 2.4)) - 0.75) * 0.05;
	vec3 seen = air(normalize(vec3(dir.x + ripple * 0.3, -dir.y + ripple, dir.z)));
	vec3 c = mix(INK * 0.5, seen * 0.84, 0.26 + 0.62 * pow(1.0 - clamp(-dir.y, 0.02, 1.0), 5.0));
	ALBEDO = grained(mix(c, air(dir), veil(at, eye) * 0.96), SCREEN_UV);
}
