shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"
// 修锁铺屋里：一盏油灯照着的东西。每个面本来什么颜色存在点上（开过方，暗处才分得细），灯照得多亮、多暖在这里算，不用引擎的灯。
// 近灯的地方亮一点、暖一点，远处只慢慢暗下去，土墙从头到尾都比他亮得多。窗口另有一点冷光，只够得着窗边。

uniform vec3 lamp = vec3(0.0, 1.0, -2.3);
uniform vec3 pane = vec3(4.4, 1.5, 0.0);     // 窗在哪
uniform float lit = 1.0;                     // 0 = 不算灯，点上写多少就是多少
varying vec3 at;
varying vec3 paint;

float dots(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)),
		dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + vec2(1.0, 1.0), vec2(127.1, 311.7)))) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	paint = COLOR.rgb * COLOR.rgb;
}

void fragment() {
	vec3 n = normalize(cross(dFdx(at), dFdy(at)));
	n *= dot(n, CAMERA_POSITION_WORLD - at) < 0.0 ? -1.0 : 1.0;
	vec3 to = lamp - at;
	float close = 1.0 / (1.0 + dot(to, to) / 16.0);
	float face = 0.45 + 0.55 * max(dot(n, normalize(to)), 0.0);
	vec3 warm = mix(vec3(1.0), vec3(1.07, 0.98, 0.85), close);
	vec3 out_ = pane - at;
	float cold = max(dot(n, normalize(out_)), 0.0) / (1.0 + dot(out_, out_) * 1.1);
	vec3 light = warm * (0.50 + 0.78 * close * face) + vec3(0.42, 0.56, 0.72) * cold;
	float grain = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) - 0.5;
	float worn = 0.94 + 0.08 * dots(at.xy * vec2(0.9, 1.3) + at.z) + 0.04 * dots(at.xy * vec2(3.1, 5.3) + at.z * 3.0);          // 土墙、木头年头久了，深浅不匀
	ALBEDO = paint * mix(vec3(1.0), light * worn, lit) + grain / 200.0;
}
