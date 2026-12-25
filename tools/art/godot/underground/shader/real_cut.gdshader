// 真布的裙子：和 real.gdshader 一样照着放，多一样撕碎的边：UV.x 是离撕口多远（米，负的撕掉了），UV.y 是透掉几成（纱、线头）。
// 里头的层先画，外头的后画，碎边才透得出后头那层布。
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_always, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "playing.gdshaderinc"
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 tone;
varying flat vec4 own; // 顶点自己的颜色、离撕口多远

void vertex() {
	vec3 at = play(VERTEX_ID);
	VERTEX = at;
	world = (MODEL_MATRIX * vec4(at, 1.0)).xyz;
	tone = shone(VERTEX_ID);
	own = vec4(tone, UV.x);
}

void fragment() {
	float away = own.a > 0.0 && fwidth(UV.x) > 0.03 ? own.a : UV.x;
	float a = clamp(away / max(fwidth(away), 1e-5) + 0.5, 0.0, 1.0) * (1.0 - UV.y);
	if (a < 0.03) {
		discard;
	}
	vec3 c = steady(tone, own.rgb) * creased(UV2) * mix(0.66, 1.0, smoothstep(0.0, max(hem, 1e-4), away));
	ALBEDO = finish(airy(c, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = a;
}
