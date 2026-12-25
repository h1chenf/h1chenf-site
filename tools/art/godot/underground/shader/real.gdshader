// 真布的幕：形和光都照着存好的放（playing.gdshaderinc）。停着的时候轻轻起伏。UV.x 是离撕口多远（米，负的撕掉了），UV2 是在布上第几米。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "playing.gdshaderinc"
uniform float clock = -1.0;
uniform float sway = 0.0;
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

void fragment() {
	float away = own.a > 0.0 && fwidth(UV.x) > 0.03 ? own.a : UV.x;
	if (away < 0.0) {
		discard;
	}
	vec3 c = steady(tone, own.rgb) * creased(UV2) * mix(0.72, 1.0, smoothstep(0.0, max(hem, 1e-4), away));
	ALBEDO = finish(airy(c, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
