// 绷着的银线：离得再远也不比一个像素细，不然断成一截一截的虚线；离得再近也不粗成柱子。UV.x 是线有多粗（半径，米）。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "day.gdshaderinc"
uniform vec3 body = vec3(0.90, 0.90, 0.94);
uniform vec3 edge_col = vec3(0.42, 0.42, 0.50); // 背着光的那一侧
uniform float range = 3.0;
uniform float thin = 0.75; // 最少半个线宽占几个像素
uniform float by_light = 0.0; // 1：线有多亮听点上的光
uniform float hang = 0.0; // 1：吊着裙子的线。上头钉死、下头跟着裙子转和升降，UV.y 是跟着走几成
uniform vec3 home = vec3(0.0); // 裙子的轴心本来在哪
uniform float fat = 2.6; // 最多半个线宽占几个像素（按 1080 高算）：贴着镜头过去的线不变成一根白柱子
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying float faint;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	if (hang > 0.5) {
		world = mix(VERTEX + home, world, UV.y);
		facing = mix(NORMAL, facing, UV.y);
		VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
	}
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	float away = length(world - CAMERA_POSITION_WORLD);
	float px = away * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float need = max(px * thin, 0.0001);
	faint = clamp(UV.x / need, 0.35, 1.0); // 本来比这细的，淡一点
	VERTEX += NORMAL * (clamp(UV.x, need, max(need, px * fat * VIEWPORT_SIZE.y / 1080.0)) * smoothstep(0.8, 2.6, away) - UV.x); // 擦着镜头过去的收成没有，不挡人
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	float side = clamp(dot(n, normalize(vec3(0.62, 0.42, 0.30))) * 0.5 + 0.5, 0.0, 1.0);
	vec3 c = mix(edge_col, body, smoothstep(0.15, 0.75, side)) * mix(0.55, 1.0, lit.a);
	c *= mix(vec3(1.0), lit.rgb, by_light);
	c += sun_col * 0.35 * pow(max(dot(n, normalize(sun_dir + v)), 0.0), 8.0);
	vec3 back = mix(fog_low, fog_high, smoothstep(fog_band.x, fog_band.y, world.y));
	c = mix(back, c, 0.45 + 0.55 * faint);
	ALBEDO = finish(ease(airy(c, world, eye) * dim), OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
