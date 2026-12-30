shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://world/air.gdshaderinc"
// 烛塔：白蜡石，一面迎光一面背光，蜡一道道往下淌。点上存的是朝向，不是颜色。

uniform vec3 foot = vec3(140.04, -16.0, -374.09);          // 塔脚正中
uniform vec2 lean = vec2(0.1014, 0.0330);                   // 每高一米，中轴往哪边偏多少

varying vec3 at;
varying vec3 eye;
varying vec3 face;

void vertex() {
	at = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	face = COLOR.rgb * 2.0 - 1.0;
}

void fragment() {
	vec2 off = at.xz - foot.xz - lean * (at.y - foot.y);
	float round_ = atan(off.x, off.y);
	float runs = cloud(vec2(round_ * 30.0, at.y * 0.030)) * 0.55 + cloud(vec2(round_ * 84.0, at.y * 0.010 + 4.0)) * 0.45;
	vec3 n = normalize(mix(face, vec3(off.x, 0.0, off.y) / max(length(off), 0.01), 0.72));
	float light = pow(clamp(dot(n, normalize(vec3(0.67, 0.22, 0.66))), 0.0, 1.0), 1.15);
	vec3 c = mix(vec3(0.205, 0.228, 0.248), vec3(0.82, 0.84, 0.82), light) * (0.66 + 0.58 * runs) * (0.72 + 0.28 * smoothstep(-0.5, 0.1, face.y));
	ALBEDO = grained(mix(c, air(normalize(at - eye)), veil(at, eye)), SCREEN_UV);
}
