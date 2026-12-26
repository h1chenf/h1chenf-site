// 光刀在雾里的样子：顺着光立着二十来片看不见的斜板，每片上哪儿有光离线算好、边上糊开一点，拼在一张图里（room.py 的 shafts）。叠起来就是一根前后有厚度的光柱，边和墙上、地上的对得上。
// UV：在那张图上的哪儿；UV2：这一片画多重、（空）。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "blade.gdshaderinc"
uniform sampler2D sheet : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D puff : filter_linear_mipmap, repeat_enable;
uniform float thick = 0.40; // 整根叠起来，画面上亮起来多少（0 到 1，直接按显示值加）
uniform float rag = 0.55; // 雾匀不匀
uniform float low = 2.5; // 贴着地面几米更浓，更亮
uniform vec3 hue = vec3(0.80, 0.94, 1.10);
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;

// 每一片只加一点点，兼容模式会把 0.03 以下的吃掉（先当 sRGB 解开、再编回去，两头的近似公式对不上）。这儿倒着算一遍，要多少就显示多少
vec3 shown(vec3 c) {
	vec3 l = pow((c + 0.055) / 1.055, vec3(2.4));
	return (sqrt(0.000156822 + 2.728684444 * l) - 0.012522878) / 1.364342222;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	float t = clock < 0.0 ? TIME : clock;
	float s = texture(sheet, UV).r;
	if (s < 0.004) {
		discard;
	}
	s *= past_man(blade_b_man, blade_b_man_x, blade_b_man_y, blade_b_man_z, world);
	float n = texture(puff, world.xy / vec2(7.0, 11.0) + vec2(0.010, 0.030) * t + world.z * 0.05).r;
	float m = 0.75 + 0.7 * exp(-max(world.y, 0.0) / low);
	ALBEDO = shown(hue * s * UV2.x * thick * m * mix(1.0, 2.0 * n, rag) * dim);
	ALPHA = 1.0;
}
