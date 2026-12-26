// 真布怎么摆、什么颜色，幕和裙子共用。real.gdshader 画实的那一片，real_edge.gdshader 画撕口上半个像素的软边和透得过去的纱。
// 软边要等所有实的画完了再盖上去。和实的一起画，它会先占住深度，后头那层布画不上来，撕口就描出一圈断断续续的黑线。
#include "common.gdshaderinc"
#include "playing.gdshaderinc"
uniform float clock = -1.0;
uniform float sway = 0.0; // 停着的时候轻轻起伏几成
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 tone;
varying flat vec4 own; // 顶点自己的颜色、离撕口多远

void vertex() {
	vec3 at = play(VERTEX_ID);
	float t = clock < 0.0 ? TIME : clock;
	float loose = sway * pow(clamp(1.0 - at.y / 13.0, 0.0, 1.0), 1.5) * smoothstep(0.0, 1.2, at.y);
	float phase = at.x * 1.3 + at.y * 0.9;
	at.z += loose * (0.045 * sin(t * 0.9 + phase) + 0.016 * sin(t * 1.7 + phase * 2.3));
	at.x += loose * 0.030 * sin(t * 0.7 + at.y * 0.8);
	VERTEX = at;
	world = (MODEL_MATRIX * vec4(at, 1.0)).xyz;
	tone = shone(VERTEX_ID);
	own = vec4(tone, UV.x);
}

// 离撕口多远，米，负的撕掉了
float away_(vec2 uv) {
	return own.a > 0.0 && fwidth(uv.x) > 0.03 ? own.a : uv.x;
}

// 这个像素盖住几成；薄的布（纱）本来就透过去几成（sheer），叠几层自己就厚了
float cover(float away, float sheer) {
	return clamp(away / max(fwidth(away), 1e-5) + 0.5, 0.0, 1.0) * (1.0 - sheer);
}

vec3 look(float away, vec2 on, vec3 eye, bool srgb, vec2 at) {
	vec3 c = steady(tone, own.rgb) * creased(on) * mix(0.8, 1.0, smoothstep(0.0, max(hem, 1e-4), away));
	return finish(airy(c, world, eye) * dim, srgb, at);
}
