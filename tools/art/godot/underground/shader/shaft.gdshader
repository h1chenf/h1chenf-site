// 光刀在雾里的样子：一前一后立着几片看不见的板，板上每一点都去问光刀照没照到，照到的雾就亮。几片叠起来，光柱的边和影子和墙上、地上的对得上。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "blade.gdshaderinc"
uniform sampler2D puff : filter_linear_mipmap, repeat_enable;
uniform float a_thick = 0.0; // 两束光各让雾亮多少
uniform float b_thick = 0.05;
uniform float rag = 0.55; // 雾匀不匀
uniform vec3 hue = vec3(0.86, 0.96, 1.08);
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	float t = clock < 0.0 ? TIME : clock;
	float s = a_thick * in_a(world, 0.0) + b_thick * in_b(world, 0.0);
	float n = texture(puff, world.xy / vec2(5.0, 9.0) + vec2(0.010, 0.035) * t + world.z * 0.13).r * 0.6 + texture(puff, world.xy / vec2(1.7, 4.1) + vec2(-0.02, 0.09) * t).r * 0.4;
	float edge = UV.x * UV.y; // 板的上下左右边上收掉
	vec3 c = hue * s * mix(1.0, 2.0 * n, rag) * edge;
	ALBEDO = to_srgb(c) * dim;
	ALPHA = 1.0;
}
