shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://world/air.gdshaderinc"
// 烛塔：白蜡石，一面迎光一面背光，蜡一道道往下淌。点上存的是朝向，不是颜色。
// 照设定 04：塔身淡到接近天色，塔脚化在雾里，往上雾才薄。远近和浓淡是主美调的。

uniform vec3 foot = vec3(215.0, 2.0, -700.0);               // 塔脚正中，和 tools/taper/world/pack.py 的 STAND 一样
uniform vec2 lean = vec2(0.1014, 0.0330);                   // 每高一米，中轴往哪边偏多少
uniform float thin_air = 0.446;                             // 当它离得多近来算雾，1 = 照实。照实就全化没了

varying vec3 at;
varying vec3 eye;
varying vec3 face;

void vertex() {
	at = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	face = COLOR.rgb * 2.0 - 1.0;
}

void fragment() {
	vec3 own = at - foot;
	vec2 off = own.xz - lean * own.y;
	float round_ = atan(off.x, off.y);
	float runs = cloud(vec2(round_ * 30.0, own.y * 0.030)) * 0.55 + cloud(vec2(round_ * 84.0, own.y * 0.010 + 4.0)) * 0.45;
	vec3 n = normalize(mix(face, vec3(off.x, 0.0, off.y) / max(length(off), 0.01), 0.72));
	float light = pow(clamp(dot(n, normalize(vec3(0.67, 0.22, 0.66))), 0.0, 1.0), 1.15);
	vec3 c = mix(vec3(0.205, 0.228, 0.248), vec3(0.82, 0.84, 0.82), light) * (0.66 + 0.58 * runs) * (0.72 + 0.28 * smoothstep(-0.5, 0.1, face.y));
	vec3 mist = air(normalize(at - eye));
	c = mix(c, mist, veil(eye + (at - eye) * thin_air * mix(1.0, 0.34, smoothstep(110.0, 420.0, own.y)), eye));
	float sink = 1.0 - smoothstep(1.0, 24.0, own.y + 9.0 * (cloud(vec2(at.x * 0.03, 2.0)) - 0.5));
	ALBEDO = grained(mix(c, mist, sink), SCREEN_UV);
}
