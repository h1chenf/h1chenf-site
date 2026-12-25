// 最里头那片细花格：一张透明的图，铺在灯罩里面，后头是天。RG 凹凸，B 深浅，A 有没有石条。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
#include "common.gdshaderinc"
#include "day.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 body = vec3(0.42, 0.45, 0.55);
uniform vec3 mist = vec3(0.25, 0.33, 0.45); // 灯罩里头那团蓝灰的雾气：底下的
uniform vec3 mist_up = vec3(0.68, 0.73, 0.83); // 高处的
uniform vec3 cloud = vec3(0.60, 0.63, 0.71); // 天上的云
uniform sampler2D puff : filter_linear_mipmap, repeat_enable, hint_default_white; // 雾气一块浓一块淡
uniform float fill = 0.0; // 没有石条的地方雾气盖住几成
uniform vec2 rise = vec2(6.0, 34.0); // 雾气从多高亮到多高
uniform float solid = 1.0;
uniform float melt = 0.35; // 细格子化进天里几成
uniform vec3 lit_dir = vec3(0.8, 0.4, 0.2);
varying vec3 world;
varying vec3 facing;
varying float seen; // 这一片后头亮几成：近处那几间后头是暗的

void vertex() {
	world = VERTEX;
	facing = NORMAL;
	seen = COLOR.r * COLOR.r * 3.0;
}

void fragment() {
	vec4 t = texture(tex, UV);
	float a = t.a * solid;
	vec2 q = t.rg * 2.0 - 1.0;
	vec3 e1 = normalize(cross(vec3(0.0, 1.0, 0.0), facing)), e2 = cross(facing, e1);
	vec3 m = normalize(facing + e1 * q.x * 1.6 + e2 * q.y * 1.6);
	vec3 c = body * (0.55 + 0.75 * max(dot(m, normalize(lit_dir)), 0.0)) * (0.6 + 0.4 * t.b);
	float up = smoothstep(rise.x, rise.y, world.y + 16.0 * (texture(puff, UV * vec2(0.31, 0.27)).r - 0.5));
	vec2 w = UV * vec2(1.1, 1.5);
	float white = texture(puff, w + vec2(0.13, 0.4)).r * 0.6 + texture(puff, w * 2.7).r * 0.4;
	vec3 deep = mix(mix(mist, mist_up, up), cloud, smoothstep(0.46, 0.62, white) * (0.35 + 0.65 * up)) * seen;
	float all = a + (1.0 - a) * fill;
	c = mix(deep, mix(c, deep, melt), a / max(all, 0.001));
	ALBEDO = finish(ease(airy(c, world, CAMERA_POSITION_WORLD) * dim), OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = all;
}
