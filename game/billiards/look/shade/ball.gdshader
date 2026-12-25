shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 球：号码、色带按球自己的朝向画，球一滚就跟着滚。亮面上能看见灯口、台呢和旁边球的倒影
uniform sampler2D digits : filter_linear, repeat_disable;
uniform int id = 0;
uniform vec3 tint = vec3(0.8);
uniform float stripe = 0.0;
uniform float fade = 1.0;                           // 掉进袋里慢慢看不见
uniform float ghost = 0.0;                          // 自由球放不下的时候压暗
varying vec3 wp;
varying vec3 core;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	core = MODEL_MATRIX[3].xyz;
}

const vec3 IVORY = vec3(0.80, 0.77, 0.69);

vec3 skin(vec3 o, float px) {
	vec3 base = lin(tint);
	if (id == 0) {                                  // 母球：六个暗红点，加塞、高低杆转起来看得清
		vec3 a = abs(o);
		float m = max(a.x, max(a.y, a.z));
		return mix(base, lin(vec3(0.50, 0.16, 0.13)), smoothstep(0.9905 - px * 0.12, 0.9905 + px * 0.12, m));
	}
	vec3 cream = lin(IVORY);
	if (stripe > 0.5) base = mix(base, cream, smoothstep(0.56 - px, 0.56 + px, abs(o.y)));
	float r = length(o.xy) / 0.47;                  // 号码圆：占得比真球大一点，远处也认得出
	float e = px / 0.47;
	base = mix(cream, base, smoothstep(1.0 - e, 1.0 + e, r));
	if (r < 1.0) {
		vec2 q = vec2(o.x * sign(o.z), -o.y) / 0.47;
		vec2 uv = q * 0.62 + 0.5;
		float d = texture(digits, vec2((float(id) + clamp(uv.x, 0.02, 0.98)) / 10.0, clamp(uv.y, 0.02, 0.98))).r;
		float w = clamp(e * 2.2, 0.03, 0.30);
		base = mix(base, lin(vec3(0.07, 0.065, 0.07)), smoothstep(0.5 - w, 0.5 + w, d));
	}
	return base;
}

void fragment() {
	vec3 n = normalize(wp - core);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	float px = length(CAMERA_POSITION_WORLD - core) / BALL * length(fwidth(SCREEN_UV)) * 0.55;
	vec3 c = skin(normalize(transpose(mat3(MODEL_MATRIX)) * n), clamp(px, 0.004, 0.4));
	vec3 l = normalize(lamp - wp);
	float face = dot(n, l);
	float lit = reach(wp) * smoothstep(-0.12, 1.0, face) * ball_shade(wp + n * 0.002, id) * mix(stick_shade(wp), 1.0, 0.35);
	float open = ball_ao(wp, n, id);
	float under = clamp(0.5 - 0.5 * n.y, 0.0, 1.0);
	vec3 bed = cloth_col(wp.xz) * WARM * reach(vec3(wp.x, 0.0, wp.z));
	float touch = smoothstep(0.0, 0.030, wp.y);     // 贴着台呢那一圈最暗
	vec3 o = c * (WARM * lit * 1.45 + COOL * 2.0 * open * (1.0 - 0.7 * under) + bed * under * under * 1.1 * touch * open);

	vec3 r = reflect(-v, n);
	float f = 0.045 + 0.955 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
	vec3 mirror = vec3(0.0);
	if (r.y < -0.01) {
		vec3 h = wp + r * (-wp.y / r.y);
		vec2 e = abs(h.xz) - HALF;
		mirror = max(e.x, e.y) < 0.0 ? cloth_col(h.xz) * WARM * reach(h) * 1.4 * ball_shade(h, -1) : lin(vec3(0.16, 0.13, 0.12));
	} else {
		mirror = lin(vec3(0.15, 0.15, 0.16)) * (1.0 - r.y * 0.5);
	}
	float near = 1e3;
	for (int i = 0; i < 16; i++) {                  // 旁边的球映在上面
		if (balls[i].w < 0.5 || i == id) continue;
		vec3 q = balls[i].xyz - wp;
		float t = dot(q, r);
		float s = dot(q, q) - t * t;
		if (t > 0.0 && s < BALL * BALL && t < near) {
			near = t;
			vec3 m = normalize(r * (t - sqrt(BALL * BALL - s)) - q);
			mirror = lin(paint[i]) * (WARM * reach(balls[i].xyz) * max(m.y, 0.0) * 1.3 + 0.03);
		}
	}
	o = mix(o, mirror, f * 0.85);
	float glint = near > 1e2 ? lamp_glint(wp, r, 0.80) : 0.0;
	o += vec3(1.0, 0.93, 0.80) * glint * (0.75 + f) * 0.9;
	o += WARM * pow(max(dot(r, l), 0.0), 60.0) * 0.16 * step(0.0, face);
	o *= mix(1.0, 0.35, ghost);
	ALBEDO = show(o * fade, FRAGCOORD.xy);
}
