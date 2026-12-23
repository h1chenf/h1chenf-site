// 白蜡双拱大殿的石头、蜡和云：光已经烘在图里，这里只贴图，再按离镜头多远混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869); // 线性
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
varying float high;

void vertex() {
	high = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < 0.0 && high < 0.0) { // 在画倒影：埋在地底下的那一截不要
		discard;
	}
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
