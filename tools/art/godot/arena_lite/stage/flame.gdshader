// 灯芯上的火：正中亮，往边上转红。UV.x 是这一朵的号，UV.y 是离火根多高（米）。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "color.gdshaderinc"
uniform vec3 core = vec3(1.0, 0.80, 0.36); // 正中（线性）
uniform vec3 rim = vec3(1.0, 0.34, 0.05); // 边上
uniform float edge = 0.6; // 越小，边上那圈越宽
uniform float sway = 0.0; // 火苗晃不晃：0 = 不动，1 = 没有风时那样轻轻晃
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495);
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0;

void vertex() {
	float up = UV.y * clamp(UV.y / 0.12, 0.0, 1.0) * sway; // 火根不动
	VERTEX += up * vec3(0.16 * waver(UV.x, TIME), 0.12 * waver(UV.x + 0.37, TIME * 1.3), 0.0);
}

void fragment() {
	float w = 1.0 - pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), edge);
	ALBEDO = color_out(mix(mix(core, rim, w), fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
