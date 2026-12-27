shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_premul_alpha;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 看得见的那道光：气里的雾和灰被照亮了。立在人的身后，人走进去是一个黑影。
// 光是加上去的，不是盖上去的：算出它多亮，再照“两样亮加起来该是多少”折成贴上去多少、底下留多少。
uniform float strong = 0.10;         // 气里那道光多亮（线性）
uniform float dust = 0.6;
varying vec2 at;

float h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float soft2(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y); }

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; }

void fragment() {
	vec2 q = shaft_at(at);
	float k = shaft(at, 0.17);
	float ray = 0.50 + 0.62 * wob(q.x * 2.1 + 3.0) + 0.34 * (wob(q.x * 6.3 + 11.0) - 0.5);        // 顺着光有几道深浅，是裂口的边分出来的，不动
	float mist = 0.62 + 0.76 * soft2(vec2(at.x * 0.42 - TIME * 0.06, at.y * 0.55 + TIME * 0.025)) * (0.6 + 0.8 * soft2(at * 1.3 + vec2(TIME * 0.05, 0.0)));
	float fall = mix(1.0, 0.70, smoothstep(0.0, 10.0, q.y)) * smoothstep(-0.10, 0.45, at.y);
	float l = k * max(ray, 0.1) * mist * fall * strong;
	l += exp(-max(abs(q.x) - shaft_wide * 0.8, 0.0) / 1.5) * 0.045 * strong * smoothstep(-0.10, 0.8, at.y) * shaft_on;        // 光外头的气也沾着一点亮
	// 灰：很小的点，慢慢往下沉
	vec2 g = vec2(at.x * 3.1 + 0.35 * sin(TIME * 0.21 + at.y), at.y * 3.1 + TIME * 0.16);
	vec2 c = floor(g);
	float r = h2(c);
	vec2 m = fract(g) - 0.5 - (vec2(h2(c + 7.0), h2(c + 13.0)) - 0.5) * 0.7;
	l += smoothstep(0.050, 0.012, length(m)) * step(0.80, r) * max(0.4 + 0.6 * sin(TIME * 0.7 + r * 40.0), 0.0) * dust * k * strong * 2.0;
	vec3 s = scr(shaft_col * l);
	float a = 1.0 - exp(-3.9 * s.g);
	ALBEDO = s;
	ALPHA = a;
}
