shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 深红木、铜件、袋里的皮子、球网。顶点颜色 r 是哪种料（0 木头台帮，0.25 木头竖着，0.5 铜，0.75 皮子，1 网），g 是压暗多少
varying vec3 wp;
varying vec3 wn;
varying vec4 kind;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	kind = COLOR;
}

float grain(vec2 q) {                               // q.x 顺着木头，q.y 横着
	float bend = wave(q * vec2(1.6, 7.0)) * 0.6;
	float rings = 0.5 + 0.5 * sin((q.y * 46.0 + bend * 7.0 + wave(q * vec2(5.0, 30.0)) * 2.0) * 2.0);
	return rings * 0.45 + wave(q * vec2(9.0, 260.0)) * 0.35 + wave(q * vec2(2.0, 14.0)) * 0.35;
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	float dist = length(CAMERA_POSITION_WORLD - wp);
	vec3 l = normalize(lamp - wp);
	vec3 c;
	float gloss;
	float metal = 0.0;
	vec2 e = abs(wp.xz) - HALF;
	if (kind.r < 0.4) {
		vec2 q = kind.r > 0.12 ? vec2(wp.y, atan(wn.z, wn.x) * 0.06 + wp.x) : (e.x > e.y ? vec2(wp.z, wp.x + wp.y) : vec2(wp.x, wp.z + wp.y));
		float g = mix(0.55, grain(q), 1.0 - smoothstep(1.2, 4.0, dist) * 0.6);
		c = mix(lin(vec3(0.118, 0.072, 0.064)), lin(vec3(0.270, 0.152, 0.118)), g);
		gloss = 0.55;
		if (n.y > 0.9 && wp.y > 0.03) {             // 台帮上嵌的菱形记号，瞄库用
			vec2 a = abs(wp.xz);
			float mid = 0.103;
			vec2 q2 = e.x > e.y ? vec2(a.x - HALF.x - mid, abs(a.y - round(a.y / 0.3175) * 0.3175)) : vec2(a.y - HALF.y - mid, abs(a.x - round(a.x / 0.3175) * 0.3175));
			float s = abs(q2.x) / 0.0065 + q2.y / 0.0125;
			float w = fwidth(s) + 0.03;
			float pearl = 1.0 - smoothstep(1.0 - w, 1.0 + w, s);
			c = mix(c, lin(vec3(0.66, 0.63, 0.56)), pearl);
		}
	} else if (kind.r < 0.6) {
		// 旧铜：大片磨得发亮，凹处发暗发乌
		float worn = clouds(wp.xz * 13.0 + wp.y * 21.0);
		float pits = wave(wp.xz * 420.0 + wp.y * 380.0);
		c = mix(lin(vec3(0.150, 0.138, 0.112)), lin(vec3(0.395, 0.330, 0.225)), smoothstep(0.30, 0.70, worn));
		c *= 1.0 - 0.18 * smoothstep(0.72, 0.9, pits) * (1.0 - smoothstep(0.8, 2.0, dist));
		if (n.y < 0.5 && wp.y > -0.08) {             // 侧面两道凹线，中间一排小圆钉
			float w = fwidth(wp.y) + 0.0004;
			float groove = max(1.0 - smoothstep(0.0009, 0.0009 + w, abs(wp.y - 0.034)), 1.0 - smoothstep(0.0009, 0.0009 + w, abs(wp.y + 0.054)));
			c *= 1.0 - 0.75 * groove;
			float run = abs(wn.x) > abs(wn.z) ? wp.z : wp.x;
			vec2 pin = vec2((fract(run / 0.03) - 0.5) * 0.03, wp.y + 0.010);
			float dot_r = length(pin);
			float pw = fwidth(dot_r) + 0.0003;
			c *= 1.0 + 0.7 * (1.0 - smoothstep(0.004, 0.004 + pw, dot_r)) - 0.55 * (1.0 - smoothstep(0.0, 0.0012 + pw, abs(dot_r - 0.0050)));
		}
		gloss = 0.9;
		metal = 1.0;
	} else if (kind.r < 0.9) {
		c = lin(vec3(0.10, 0.075, 0.065)) * (0.7 + 0.6 * wave(vec2(atan(wn.z, wn.x) * 9.0, wp.y * 120.0)));
		gloss = 0.12;
	} else {
		vec2 q = vec2(atan(wn.z, wn.x) * 12.0 / 6.2832 * 1.0, wp.y * 38.0);
		vec2 k = abs(fract(vec2(q.x + q.y, q.x - q.y)) - 0.5);
		if (max(k.x, k.y) < 0.38) discard;
		c = lin(vec3(0.44, 0.42, 0.38));
		gloss = 0.1;
	}
	float hide = kind.g;
	float up = wp.y > -0.01 ? 1.0 : 0.16;     // 台帮底下照不到灯，只有地上反上来的一点
	float lit = reach(wp) * max(dot(n, l), 0.0) * up * stick_shade(wp);
	if (wp.y > 0.0) lit *= ball_shade(wp, -1);
	vec3 r = reflect(-v, n);
	float f = 0.05 + 0.95 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
	vec3 h = wp + r * (max(lamp.y - wp.y, 0.0) / max(r.y, 0.05));
	float spread = mix(0.62, 0.30, gloss);
	float glow = r.y > 0.05 ? exp(-dot(h.xz - lamp.xz, h.xz - lamp.xz) / (spread * spread)) : 0.0;
	vec3 ground = WARM * 0.030 * smoothstep(1.0, -0.6, n.y) + COOL * (0.75 + 0.7 * max(n.y, 0.0));
	vec3 o = c * (WARM * lit * mix(1.7, 0.60, metal) + ground * 1.7);
	vec3 shine = mix(vec3(1.0), c * 3.2, metal);
	o += shine * WARM * glow * up * mix(f * 1.4 + 0.035, 1.0, metal) * gloss * reach(wp);
	o += shine * lin(vec3(0.20, 0.19, 0.19)) * (f * 0.6 + metal * 0.35) * gloss * smoothstep(-0.4, 0.8, r.y);
	ALBEDO = show(o * (1.0 - hide), FRAGCOORD.xy);
}
