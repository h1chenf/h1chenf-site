shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 天：一张画好的长卷，画了两遍，一遍丝暗、一遍丝亮。笔触钉着不动，只有亮顺着每一丝从塔顶往外走。
uniform sampler2D lo : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D hi : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 box = vec4(-92.0, 162.0, -22.0, 44.0);
uniform vec2 fire = vec2(77.0, 27.5);
uniform float tall = 95.1;
uniform float bend = 0.62;           // 光丝被自己坠弯多少，画的时候用的那个数
uniform float pace = 0.10;
uniform float surge = 0.0;           // 打起来的时候天跟着亮一下

varying vec2 at;

float hash(float n) { return fract(sin(n * 91.7) * 4375.85); }
float wob(float x) { float i = floor(x); float f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(hash(i), hash(i + 1.0), f); }

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy;
}

void fragment() {
	vec2 uv = vec2((at.x - box.x) / (box.y - box.x), (box.w - at.y) / (box.w - box.z));
	vec2 d = (at - fire) / tall;
	float ax = abs(d.x) + 0.001;
	float fall = bend * ax * ax / (1.0 + pow(ax / 0.80, 1.35));
	float th = atan((-d.y - fall) / ax) * 57.2958 + (d.x < 0.0 ? 0.0 : 200.0);      // 在哪一丝上
	float r = length(d);
	float n = wob(th * 0.55) * 6.28 + wob(th * 0.13) * 9.0;
	float w = 0.5 + 0.5 * sin(r * 7.0 - TIME * pace * 6.283 * (0.8 + 0.5 * wob(th * 0.21)) + n);
	w = w * w * (3.0 - 2.0 * w);
	float k = 0.30 + 0.62 * w + surge * exp(-r * 1.6);
	ALBEDO = mix(texture(lo, uv).rgb, texture(hi, uv).rgb, clamp(k, 0.0, 1.0));
}
