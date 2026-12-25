// 薄玻璃灯罩：只加亮，边上斜着看才显，里头让火照得发暖。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform vec3 body = vec3(0.30, 0.20, 0.11);
uniform float range = 3.0;
varying vec3 world;
varying vec3 facing;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
}

void fragment() {
	float up = abs(dot(normalize(facing), normalize(CAMERA_POSITION_WORLD - world)));
	vec3 c = body * (0.10 + 0.90 * pow(1.0 - up, 2.5)) * dim;
	ALBEDO = OUTPUT_IS_SRGB ? to_srgb(c + 0.02) - to_srgb(vec3(0.02)) : c;
}
