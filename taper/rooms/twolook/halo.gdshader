shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
#include "res://rooms/twolook/light.gdshaderinc"
// 一盏灯在雨雾里照亮的那一团。立在灯跟前、人的身后，所以人走过去是压在亮雾上的黑影。中间那一点是灯火自己。
uniform float strong = 0.165;
uniform float core = 1.0;            // 灯火那一点有多大多亮
uniform vec3 hot = vec3(1.0, 0.95, 0.82);
uniform float only = 0.0;            // 是第几盏（取它的强弱和节拍）
uniform float foot = -50.0;          // 灯底下那块地多高：光照不到地底下、桥底下去
varying vec2 at;

float n2(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); float a = hash1(i.x + i.y * 57.0); float b = hash1(i.x + 1.0 + i.y * 57.0); float c = hash1(i.x + i.y * 57.0 + 57.0); float d = hash1(i.x + i.y * 57.0 + 58.0); return mix(mix(a, b, f.x), mix(c, d, f.x), f.y); }

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; }

void fragment() {
	vec4 l = lamp_at[int(only)];
	vec2 d = at - l.xy;
	vec2 far_ = abs(UV - 0.5) * 2.0;
	float edge = smoothstep(1.0, 0.45, far_.x) * smoothstep(1.0, 0.45, far_.y);       // 卡片的边化掉，看不出是一张卡
	float mist = 0.74 + 0.52 * (n2(vec2(at.x * 0.55 - TIME * 0.10, at.y * 0.95 + TIME * 0.03)) * 0.6 + n2(vec2(at.x * 1.3 + TIME * 0.07, at.y * 2.1)) * 0.4);
	float f = flame(l.x) * l.w;
	float a = haze(d) * strong * mist * f;
	float c = exp(-dot(d * vec2(1.25, 0.85), d * vec2(1.25, 0.85)) / 0.0075) * core;
	ALBEDO = mix(lamp_col, hot, clamp(c * 1.6, 0.0, 1.0));
	ALPHA = clamp(pow(a, 0.4545) * 0.86 * edge * smoothstep(foot - 0.40, foot - 0.10, at.y) + c, 0.0, 1.0);
}
