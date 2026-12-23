// 白蜡双拱大殿的天窗：自己发白，隔着雾看。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "color.gdshaderinc"
uniform vec3 col = vec3(1.2296, 1.242, 1.2732); // 线性
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869);
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0;

void fragment() {
	ALBEDO = color_out(mix(col, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
