// 亮着的窗、殿外头的天光：一个颜色，不烘图，按远近混一层雾。颜色可以比 1 亮。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform vec3 col = vec3(1.0); // 线性
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495);
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压

void fragment() {
	ALBEDO = color_out(mix(col, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
