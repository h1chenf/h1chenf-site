// 白蜡双拱大殿的云和冰棱：颜色存在点上（存的显示值），再按离镜头多远混一层雾。
// UV 里是天光收掉以后的几倍，拆成两份：天光、烛光。COLOR.a 是 0 的是云。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
uniform vec3 cool = vec3(1.0);
uniform vec3 warm = vec3(1.0);
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869); // 线性
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float room = 1.0; // 存的时候整个除以这么多：云比白还亮，直接存会被削平
uniform float wisp = 0.22; // 云上那一缕缕有多重
varying vec3 world;

float rnd(vec3 p) {
	return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

float wave(vec3 p) { // 平滑的噪声，0 到 1
	vec3 i = floor(p);
	vec3 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	vec4 a = vec4(rnd(i), rnd(i + vec3(1, 0, 0)), rnd(i + vec3(0, 1, 0)), rnd(i + vec3(1, 1, 0)));
	vec4 b = vec4(rnd(i + vec3(0, 0, 1)), rnd(i + vec3(1, 0, 1)), rnd(i + vec3(0, 1, 1)), rnd(i + vec3(1, 1, 1)));
	a = mix(a, b, f.z);
	vec2 c = mix(a.xy, a.zw, f.y);
	return mix(c.x, c.y, f.x);
}

// 云的点半米一个，存不下细的。这里加一缕缕的深浅，不然一团团光溜溜的，像肥皂泡
float smoke(vec3 p) {
	p += 1.6 * (vec3(wave(p * 0.45), wave(p * 0.45 + 17.0), wave(p * 0.45 + 41.0)) - 0.5);
	vec3 q = p * vec3(0.9, 0.55, 0.9);
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		s += a * abs(wave(q) * 2.0 - 1.0);
		q = q * 2.03 + 3.1;
		a *= 0.55;
	}
	return s - 0.42;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float g = gone(world, CAMERA_POSITION_WORLD);
	vec3 c = to_linear(COLOR.rgb * room) * mix(vec3(1.0), UV.x * cool + UV.y * warm, g);
	if (COLOR.a < 0.5) {
		c *= 1.0 - wisp * smoke(world);
	}
	c = mix(c, mix(fog, night_fog, g), haze(length(VERTEX), fog_start, fog_half));
	ALBEDO = color_out(c * dim, OUTPUT_IS_SRGB);
}
