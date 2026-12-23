// 白蜡双拱大殿的天窗：自己发白，隔着雾看。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
uniform vec3 col = vec3(1.60, 1.615, 1.645); // 线性
uniform vec3 night = vec3(0.1528, 0.1611, 0.184); // 天光收掉以后的颜色
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869);
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0;
const vec3 CLOUDY = vec3(0.52, 0.54, 0.58); // 天窗两边：镜头挪到头，云和蜡塔之间会露出一条缝，看出去得像云
const float CLOUDY_NIGHT = 0.11; // 天光收掉以后云剩几成
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float g = gone(world, CAMERA_POSITION_WORLD);
	float aside = smoothstep(26.0, 34.0, abs(world.x));
	vec3 c = mix(mix(col, CLOUDY, aside), mix(night, CLOUDY * CLOUDY_NIGHT, aside), g);
	ALBEDO = color_out(mix(c, mix(fog, night_fog, g), haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
