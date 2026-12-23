// 白蜡双拱大殿的光柱、天窗底下的白、尽头的雾、烛晕：顶点色存浓淡，自己也按远近混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
uniform vec3 col = vec3(0.95); // 线性
uniform vec3 night = vec3(0.14); // 天光收掉以后的颜色
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869);
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float behind = 0.6; // 身后一般有多亮
uniform float night_behind = 0.09;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float g = gone(world, CAMERA_POSITION_WORLD);
	vec3 c = mix(mix(col, night, g), mix(fog, night_fog, g), haze(length(VERTEX), fog_start, fog_half)) * dim;
	ALBEDO = color_out(c, OUTPUT_IS_SRGB);
	ALPHA = see_through(c, clamp(COLOR.r / 0.6, 0.0, 1.0), mix(behind, night_behind, g) * dim, OUTPUT_IS_SRGB);
}
