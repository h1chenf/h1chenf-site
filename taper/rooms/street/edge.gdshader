shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/street/sway.gdshaderinc"
// 勾线那套，东西外头那一圈粗的墨线。把模型往外鼓一层，只留背着镜头的那一面，露在轮廓外头的就是线。
// 整层再往后退一点：挨着的木板、瓦片、石缝后头有东西挡着，不会一条条都描出来，只有前后真的隔开了的地方才有线。
// 线在屏幕上一样粗，不管镜头远近；粗细沿着边慢慢变，像手勾的。
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float thick = 2.2;            // 画面高 1080 的时候几个点粗
uniform float back = 0.25;            // 往后退多少米
uniform vec3 ink = vec3(0.085, 0.094, 0.107);
uniform vec3 mist = vec3(0.40, 0.42, 0.45);
uniform vec3 fade = vec3(3.0, 60.0, 0.5);     // 从多深起、多深、最多，墨被雾冲淡几成
varying vec3 now;
varying float deep;
varying flat vec3 face;

void vertex() {
	vec3 rest = VERTEX;
	vec3 v = sway(VERTEX, CUSTOM0, TIME);
	now = (MODEL_MATRIX * vec4(v, 1.0)).xyz;
	deep = -rest.z;
	face = NORMAL;
	vec3 look = now - CAMERA_POSITION_WORLD;
	float hand = 0.70 + 0.60 * textureLod(noise, rest.xy * vec2(0.23, 0.31) + rest.z * 0.17, 0.0).r;
	float wide = thick * hand * max(-look.z, 1.0) * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * 1080.0);      // 引擎画到纹理上时上下是倒的，这个数会是负的
	vec3 p = now + CUSTOM1.xyz * wide;
	vec4 clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
	vec4 far = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p + normalize(look) * back, 1.0);
	clip.z = far.z / far.w * clip.w;
	POSITION = dot(CUSTOM1.xyz, CUSTOM1.xyz) < 0.01 ? vec4(2.0, 2.0, 2.0, 1.0) : clip;
}

void fragment() {
	if (dot(face, CAMERA_POSITION_WORLD - now) > 0.0) {
		discard;
	}
	ALBEDO = mix(ink, mist, fade.z * (1.0 - exp(-max(deep - fade.x, 0.0) / fade.y)));
}
