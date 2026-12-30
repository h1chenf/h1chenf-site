shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"

// 倒下的敌人从上往下化成墨：edge 这个高度以上的已经没了，边上是一缕一缕的，不是一刀切
uniform float edge = 10.0;
varying vec3 at;

float lump(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	vec4 h = fract(sin(vec4(i.x + i.y * 57.0, i.x + 1.0 + i.y * 57.0, i.x + i.y * 57.0 + 57.0, i.x + i.y * 57.0 + 58.0)) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (at.y > edge + (lump(at.xy * vec2(14.0, 5.0)) - 0.5) * 0.6) {
		discard;
	}
	ALBEDO = into_mist(vec3(0.045, 0.048, 0.060), at.z, SCREEN_UV);
}
