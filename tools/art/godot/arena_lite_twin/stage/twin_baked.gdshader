// 白蜡双拱大殿的石头和蜡：光已经烘在图里，这里只贴图，再按离镜头多远混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D night : filter_linear_mipmap, repeat_disable; // 暗的是亮的几倍，存的是开过方的
uniform float top = 4.0; // 图里的 1 是几倍
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869); // 线性
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < 0.0 && world.y < 0.0) { // 在画倒影：埋在地底下的那一截不要
		discard;
	}
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	float g = gone(world, CAMERA_POSITION_WORLD);
	if (dusk > 0.0) {
		vec3 k = texture(night, UV).rgb;
		c *= mix(vec3(1.0), k * k * top, g);
	}
	c = mix(c, mix(fog, night_fog, g), haze(length(VERTEX), fog_start, fog_half));
	ALBEDO = color_out(c * dim, OUTPUT_IS_SRGB);
}
