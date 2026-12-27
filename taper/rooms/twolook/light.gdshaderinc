// 两套画法共用：线性亮度和屏幕上的数来回换；沿街的几盏灯各在哪、在雨雾里照亮多大一团。
const int LAMPS = 8;
uniform int lamps = 0;
uniform vec4 lamp_at[LAMPS];         // 在哪（世界里），第四个数：这一盏比别的强几倍
uniform vec3 lamp_col = vec3(1.0, 0.87, 0.68);
uniform float breath = 0.0;          // 灯火一明一暗差几成

vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
vec3 scr(vec3 c) { return pow(max(c, vec3(0.0)), vec3(0.4545)); }

float hash1(float n) { return fract(sin(n * 91.7) * 4375.85); }
float wob(float x) { float i = floor(x); float f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(hash1(i), hash1(i + 1.0), f); }

// 灯火的明暗：慢的一起一伏，偶尔轻轻一抖。每盏的节拍错开。
float flame(float x) {
	float p = x * 0.37;
	return 1.0 + breath * ((wob(TIME * 1.3 + p) - 0.5) * 1.3 + (wob(TIME * 6.1 + p * 2.0) - 0.5) * 0.7);
}

// 离灯 h 米的那条视线上，雨雾被照亮多少（线性）。灯罩盖着顶，光往下、往四周多，往上少。
float haze(vec2 d) {
	float h = sqrt(dot(d, d) + 0.012);
	float up = mix(0.42, 1.0, smoothstep(1.5, -0.3, d.y));
	return exp(-h / 2.6) / (h + 0.10) * up;
}
