// 地底针尖黑湖的空气：按距离变浓的雾、远处五层薄雾、针尖针身针根的光晕。
// 都在每个面自己的着色器里按光算完，不另外画透明片：暗处不出条带，也不多画一遍。
// 式子和 Blender 那边一样：雾 = air.py，薄雾和光晕 = view.cards、paint.glow。改一边要改两边。
// 坐标是 Godot 的：x 右、y 上、z 朝镜头，水面 y = 0，人走 z = 0。
uniform sampler2D puff : filter_linear, repeat_disable; // 五层薄雾的花，一层一条，从上往下排
uniform float breath = 1.0; // 针尖的光晕一呼一吸，脚本里改

const vec3 FOG_LOW = vec3(0.01260, 0.01910, 0.02966); // 贴水的雾，发蓝灰
const vec3 FOG_HIGH = vec3(0.00192, 0.00298, 0.00562); // 高处的雾，几乎是黑的
const vec3 THIN = vec3(0.04632, 0.06527, 0.09966); // 薄雾
const vec3 HALO = vec3(0.644, 0.800, 0.920); // 针尖的光
const vec3 COLD = vec3(0.40, 0.67, 1.00); // 针根岩顶底下的冷光
const float TIP = -19.35; // 针尖那团光晕立在哪

float fade(float x) { // 边上化开
	return smoothstep(0.0, 0.35, 1.0 - abs(x));
}

// 针尖四周的光晕：离针尖横着 u 米、竖着 v 米的地方有多亮
float tip_glow(float u, float v) {
	float r = max(1.0 - length(vec2(u / 7.5, (v - 0.5) / 4.2)), 0.0);
	float a = u / 7.2;
	float b = (v - 0.02) / 0.77;
	return pow(r, 3.2) * 0.26 + pow(r, 12.0) * 0.8 + exp(-a * a - b * b) * 0.10;
}

// 第 i 层薄雾有多浓。q：视线穿过它的地方，w、h：半宽、高
float thin(int i, vec2 q, float w, float h, float a) {
	float v = (q.y - h * 0.5 + 0.02) / (h * 0.52);
	float u = q.x / w;
	if (v < -1.0 || v > 1.0) {
		return 0.0;
	}
	float up = (v + 1.0) * 0.5;
	float f = texture(puff, vec2(u * 0.5 + 0.5, (float(i) + clamp(up, 0.03, 0.97)) / 5.0)).r * 1.5;
	return clamp(a * exp(-up / 0.30) * smoothstep(0.02, 0.34, up * 2.0 * h * 0.52) * smoothstep(0.0, 0.3, 1.0 - v) * smoothstep(0.0, 0.15, 1.0 - abs(u)) * f, 0.0, 1.0);
}

// 从 eye 看过去，p 这一点的颜色 c 隔着空气变成什么样
vec3 through_air(vec3 c, vec3 p, vec3 eye) {
	c = mix(c, mix(FOG_LOW, FOG_HIGH, smoothstep(0.0, 26.0, abs(p.y))), haze(distance(p, eye), 50.0, 95.0));
	vec3 d = (p - eye) / min(p.z - eye.z, -0.001); // 往里走一米，横着竖着挪多少（z 是 1）
	const float Z[7] = { -109.0, -81.0, -55.0, -45.0, -37.0, -24.0, -20.3 };
	const float W[7] = { 120.0, 110.0, 84.0, 46.0, 60.0, 44.0, 5.5 };
	const float H[7] = { 11.0, 7.0, 4.5, 16.0, 3.0, 2.0, 7.4 };
	const float A[7] = { 0.34, 0.30, 0.28, 0.060, 0.26, 0.24, 0.07 };
	const int KIND[7] = { 4, 3, 2, -1, 1, 0, -2 }; // 0 到 4：第几层薄雾；-1：针根的冷光；-2：针身的光
	for (int i = 0; i < 7; i++) { // 从远到近
		if (p.z > Z[i]) {
			continue; // 这一层在它后头
		}
		vec2 q = (eye + d * (Z[i] - eye.z)).xy;
		if (q.y < 0.0) {
			continue; // 倒影里，水面以下的那一段由水面自己算
		}
		if (KIND[i] >= 0) {
			c = mix(c, THIN, thin(KIND[i], q, W[i], H[i], A[i]));
		} else if (KIND[i] == -1) {
			vec2 s = vec2(q.x / W[i], (q.y - 31.0) / H[i]);
			c += COLD * A[i] * exp(-s.x * s.x / 0.1296 - s.y * s.y / 0.1764) * fade(s.x) * fade(s.y);
		} else {
			vec2 s = vec2(q.x / W[i], (q.y - 6.4) / H[i]);
			float k = s.x / (0.20 + 0.10 * (s.y + 1.0));
			c += HALO * A[i] * breath * exp(-k * k) * fade(s.y) * smoothstep(-0.86, -0.45, s.y) * step(abs(s.y), 1.0);
		}
	}
	if (p.z < TIP) {
		vec2 q = (eye + d * (TIP - eye.z)).xy;
		c += HALO * breath * tip_glow(q.x - 0.1, q.y) * step(0.0, q.y);
	}
	return c;
}

// 存成 8 位以前撒一点点颗粒，暗的渐变不出条带
vec3 grain(vec3 c, vec2 at) {
	return c + (fract(52.9829189 * fract(dot(at, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
}
