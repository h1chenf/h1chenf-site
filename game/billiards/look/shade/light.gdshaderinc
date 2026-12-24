// 台球桌共用：头顶一盏灯、球投在台呢上的影子、屏幕换色。所有东西都自己算光，不用引擎的灯，所以没有实时阴影贴图的开销。
// 坐标：台面正中是原点，y 朝上，单位米。
const float BALL = 0.028575;
const vec2 HALF = vec2(0.635, 1.27);                // 台面半宽、半长（到库嘴）
const float FLOOR_Y = -0.80;
uniform vec3 lamp = vec3(0.0, 1.12, 0.0);           // 灯口正中
uniform float lamp_r = 0.15;
uniform vec4 balls[16];                             // 每颗球在哪；w = 0 是不在
uniform vec3 paint[16];                             // 每颗球什么颜色，反光里用
uniform vec4 stick_a = vec4(0.0);                   // 球杆的杆头、杆尾；w 是粗细，0 = 没有
uniform vec4 stick_b = vec4(0.0);

const vec3 WARM = vec3(1.0, 0.83, 0.62);
const vec3 COOL = vec3(0.050, 0.056, 0.068);

vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
// 这个渲染器不受光的材质写进 ALBEDO 的就是屏幕上的颜色，而且 40/255 以下会被压黑，这里垫回来
vec3 to_screen(vec3 s) { return s + 0.0265 * exp(-pow(max(s, 0.0) / 0.11, vec3(1.2))); }
float speck(vec2 fc) { return fract(52.9829189 * fract(dot(fc, vec2(0.06711056, 0.00583715)))) - 0.5; }
// 亮的地方慢慢收住，不冲成一片白
vec3 show(vec3 c, vec2 fc) {
	c = max(c, 0.0);
	c = mix(c, 1.0 - exp(-c * 1.15), smoothstep(0.45, 1.0, max(c.r, max(c.g, c.b))));
	return to_screen(pow(c, vec3(1.0 / 2.2)) + speck(fc) / 255.0);
}

float dice(vec2 q) { q = fract(q * vec2(0.1031, 0.1030)); q += dot(q, q.yx + 33.33); return fract((q.x + q.y) * q.x * 7.13); }
float wave(vec2 q) {
	vec2 i = floor(q), f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y);
}
float clouds(vec2 q) {
	return wave(q) * 0.5 + wave(q * 2.03 + 17.1) * 0.27 + wave(q * 4.1 + 5.3) * 0.15 + wave(q * 8.3 + 9.7) * 0.08;
}

// 灯照到 p 有多亮（还没算朝向）：正下方 1，桌角四成多，再远慢慢没入黑
float reach(vec3 p) {
	vec3 d = lamp - p;
	float q = dot(d, d);
	float down = max(d.y, 0.0) / sqrt(q);
	return pow(clamp(lamp.y * lamp.y / q, 0.0, 4.0), 0.78) * smoothstep(0.22, 0.62, down);
}

// 从 p 往灯看，被球挡掉多少。灯口有大小，所以影子边是软的：离球越远越软
float ball_shade(vec3 p, int skip) {
	vec3 l = lamp - p;
	float far = length(l);
	l /= far;
	float lit = 1.0;
	for (int i = 0; i < 16; i++) {
		if (balls[i].w < 0.5 || i == skip) continue;
		vec3 c = balls[i].xyz - p;
		float t = dot(c, l);
		if (t < 0.0) continue;
		float gap = sqrt(max(dot(c, c) - t * t, 0.0));
		float soft = lamp_r * 0.8 * t / max(far - t, 0.05) + 0.0012;
		lit *= mix(1.0, smoothstep(-soft, soft, gap - BALL), min(1.0, BALL / soft));
	}
	return lit;
}

// 球压着的地方，四周的漫光也进不来
float ball_ao(vec3 p, vec3 n, int skip) {
	float a = 1.0;
	for (int i = 0; i < 16; i++) {
		if (balls[i].w < 0.5 || i == skip) continue;
		vec3 c = balls[i].xyz - p;
		float q = dot(c, c);
		a *= 1.0 - clamp(dot(n, c) / sqrt(q), 0.0, 1.0) * min(BALL * BALL / q, 1.0);
	}
	return a;
}

// 球杆的影子：把杆从灯口投到 p 这个高度上，量离投影线多远
float stick_shade(vec3 p) {
	if (stick_a.w <= 0.0) return 1.0;
	float ka = (lamp.y - p.y) / max(lamp.y - stick_a.y, 0.1), kb = (lamp.y - p.y) / max(lamp.y - stick_b.y, 0.1);
	vec2 a = lamp.xz + (stick_a.xz - lamp.xz) * ka, b = lamp.xz + (stick_b.xz - lamp.xz) * kb;
	vec2 d = b - a;
	float t = dot(p.xz - a, d) / dot(d, d);
	if (t < -0.02 || t > 1.02) return 1.0;
	t = clamp(t, 0.0, 1.0);
	float high = mix(stick_a.y, stick_b.y, t) - p.y;
	float r = mix(stick_a.w, stick_b.w, t);
	float soft = lamp_r * 0.8 * max(high, 0.0) / max(lamp.y - p.y - high, 0.05) + 0.0015;
	float gap = length(p.xz - a - d * t);
	return mix(1.0, smoothstep(-soft, soft, gap - r), min(1.0, r * 1.2 / soft) * smoothstep(-0.02, 0.0, t + 0.0));
}

// 台呢：灰蓝的呢子上落了一层灰，中间厚、边上薄，被球和手蹭出一道道淡的
vec3 cloth_col(vec2 q) {
	float thick = 1.0 - smoothstep(0.20, 1.15, length(q / HALF) * 0.88);
	float grit = clouds(q * 34.0 + 3.0);
	float drift = clouds(q * vec2(7.0, 5.0) + 40.0);
	float wipe = clouds(vec2(q.x * 3.0 + q.y * 1.2, q.y * 21.0 - q.x * 9.0));
	float k = thick * 0.62 + (drift - 0.5) * 0.42 + (grit - 0.5) * 0.34 - smoothstep(0.55, 0.8, wipe) * 0.13;
	return mix(lin(vec3(0.225, 0.272, 0.305)), lin(vec3(0.515, 0.515, 0.50)), clamp(k, 0.0, 1.0) * 0.85);
}

// 光滑的面上，灯口的倒影：hard 越大边越实
float lamp_glint(vec3 p, vec3 r, float hard) {
	if (r.y < 0.02) return 0.0;
	vec3 h = p + r * ((lamp.y - p.y) / r.y);
	return 1.0 - smoothstep(lamp_r * hard, lamp_r * (2.0 - hard) + 0.02, length(h.xz - lamp.xz));
}
