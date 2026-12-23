// 白蜡双拱大殿的天窗：自己发白，隔着雾看。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "color.gdshaderinc"
uniform vec3 col = vec3(1.60, 1.615, 1.645); // 线性
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869);
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0;
const vec3 CLOUDY = vec3(0.52, 0.54, 0.58); // 天窗两边：镜头挪到头，云和蜡塔之间会露出一条缝，看出去得像云
varying float aside;

void vertex() {
	aside = abs((MODEL_MATRIX * vec4(VERTEX, 1.0)).x);
}

void fragment() {
	ALBEDO = color_out(mix(mix(col, CLOUDY, smoothstep(26.0, 34.0, aside)), fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
