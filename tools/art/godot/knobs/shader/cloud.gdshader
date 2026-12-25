// 一团雾或一片光：总朝着镜头的一片，边上化开。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D puff : filter_linear_mipmap, repeat_enable;
uniform vec3 col = vec3(0.05, 0.06, 0.08);
uniform float thick = 0.5; // 最浓盖住几成
uniform float rag = 0.6; // 边有多碎
uniform vec2 scale = vec2(0.6, 0.9); // 花一铺多大（占整片的几分之几）
uniform vec2 drift = vec2(0.01, 0.0);
uniform float upright = 1.0; // 1：只左右转着朝镜头，竖着不歪
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;

void vertex() {
	vec3 at = MODEL_MATRIX[3].xyz;
	vec3 to = normalize((CAMERA_POSITION_WORLD - at) * vec3(1.0, 1.0 - upright, 1.0));
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	vec3 up = cross(to, side);
	world = at + side * VERTEX.x + up * VERTEX.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	float t = clock < 0.0 ? TIME : clock;
	vec2 q = UV * 2.0 - 1.0;
	float n = texture(puff, UV * scale + drift * t).r * 0.6 + texture(puff, UV * scale * 2.7 - drift * t * 1.7 + 0.3).r * 0.4;
	float a = smoothstep(1.0, 0.0, length(q) + (0.5 - n) * rag * 2.0) * thick * smoothstep(1.0, 0.75, max(abs(q.x), abs(q.y)));
	ALBEDO = finish(airy(col, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = clamp(a, 0.0, 1.0);
}
