// 裙子后头拖着的黑纱：一层透的布。斜着看过去叠得厚，就黑；边上碎开。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "turning.gdshaderinc"
uniform sampler2D puff : filter_linear_mipmap, repeat_enable, hint_default_white; // 碎边、厚薄不匀
uniform vec3 body = vec3(0.05);
uniform float veil = 0.42; // 正对着看挡住几成
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec3 lit;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = normalize(mat3(MODEL_MATRIX) * NORMAL);
	lit = (around(facing, world.y) + around(-facing, world.y)) * 0.6 * COLOR.a;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	float up = max(abs(dot(normalize(facing), normalize(eye - world))), 0.10);
	float n = texture(puff, UV * vec2(1.7, 1.1)).r, m = texture(puff, UV * vec2(5.0, 1.3) + 0.3).r;
	float edge = min(min(UV.x, 1.0 - UV.x) * 9.0, (1.0 - UV.y) * 5.0) + (n - 0.5) * 2.2 + (m - 0.5) * 1.2;
	float a = 1.0 - pow(1.0 - veil * (0.70 + 0.6 * m), 1.0 / up);
	a *= smoothstep(0.05, 0.75, edge + smoothstep(0.35, 0.0, UV.y)) * smoothstep(0.0, 0.04, UV.y);
	ALBEDO = finish(airy(body * lit, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = clamp(a, 0.0, 0.96);
}
