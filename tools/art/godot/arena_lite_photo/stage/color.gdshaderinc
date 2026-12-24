// 兼容模式里 texture() 给的、ALBEDO 要的都是显示值（sRGB），Forward+ 里都是线性值。
// 混雾要按线性算，所以进来先换成线性，出去再换回去。
vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

vec3 to_srgb(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThan(c, vec3(0.0031308)));
}

vec3 tex_in(vec3 c, bool srgb) {
	return srgb ? to_linear(c) : c;
}

// 兼容模式自己还要用近似公式来回换一遍，最暗的地方会被压黑（0.04 变 0.02）。先垫回去。
// 开了晕光（Environment 的 glow）要多换一遍，toe 改成 (0.048, 8.5)
uniform vec2 toe = vec2(0.030, 11.0);

vec3 color_out(vec3 c, bool srgb) {
	vec3 s = to_srgb(c);
	return srgb ? s + toe.x * exp(-toe.y * s) : c;
}

// 兼容模式混透明也是按显示值混的，比按光混要暗。c 是自己的颜色，behind 是身后一般有多亮（都是线性），倒推该多浓
float see_through(vec3 c, float a, float behind, bool srgb) {
	const vec3 W = vec3(0.2126, 0.7152, 0.0722);
	float g = dot(c, W);
	if (!srgb || g < behind * 1.1) {
		return a;
	}
	float back = to_srgb(vec3(behind)).x;
	return clamp((to_srgb(vec3(mix(behind, g, a))).x - back) / (to_srgb(vec3(g)).x - back), 0.0, 1.0);
}

// 第 id 朵火（0–1）这一刻比平时亮多少、歪多少：-1..1，几个不成比例的快慢叠在一起，看不出重复
float waver(float id, float t) {
	float p = id * 97.0;
	return 0.5 * sin(t * (2.1 + id) + p) + 0.3 * sin(t * (5.3 + 2.0 * id) + p * 1.7) + 0.2 * sin(t * 11.7 + p * 2.9);
}

// 离镜头 d 米，雾有多浓：start 米开始，再走 half 米淡掉一半
float haze(float d, float start, float half_way) {
	return 1.0 - exp2(-max(d - start, 0.0) / half_way);
}
