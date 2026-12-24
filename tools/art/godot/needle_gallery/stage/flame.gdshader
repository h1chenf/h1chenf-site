// 吊灯上的火：全场只有这几点是暖的。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"

void fragment() {
	float edge = 1.0 - pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.7);
	vec3 c = mix(vec3(1.0, 0.94, 0.76), vec3(1.0, 0.72, 0.40), edge);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
}
