shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 台呢和库边。开球线、置球点也画在这里
uniform float marks = 1.0;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wn);
	bool flat_bed = n.y > 0.995 && wp.y < 0.004;
	vec3 c = cloth_col(wp.xz);
	vec2 px = fwidth(wp.xz);
	float fine = 1.0 - smoothstep(0.0004, 0.0016, max(px.x, px.y));
	c *= 1.0 + (dice(floor(wp.xz * 900.0)) - 0.5) * 0.16 * fine;                 // 凑近了看得见绒
	vec3 l = normalize(lamp - wp);
	float lit = reach(wp) * max(dot(n, l), 0.0) * ball_shade(wp, -1) * stick_shade(wp);
	float open = ball_ao(wp, n, -1);
	if (flat_bed) {
		vec2 e = HALF - abs(wp.xz);
		float rail = min(e.x, e.y);
		open *= 0.42 + 0.58 * smoothstep(-0.012, 0.055, rail);                   // 库边底下暗一圈
		lit *= 0.55 + 0.45 * smoothstep(-0.010, 0.010, rail);
		float w = 0.0012 + max(px.x, px.y) * 0.6;
		float line = (1.0 - smoothstep(w * 0.6, w * 1.4, abs(wp.z - HALF.y * 0.5))) * step(abs(wp.x), HALF.x);
		float dots = 1.0 - smoothstep(0.0055, 0.0055 + px.x + px.y, length(vec2(wp.x, abs(wp.z) - HALF.y * 0.5)));
		c = mix(c, lin(vec3(0.70, 0.69, 0.65)), max(line * 0.34, dots * 0.60) * marks);
	} else {
		c *= 0.92;
		open *= 0.5 + 0.5 * smoothstep(0.0, 0.036, wp.y);
	}
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	float sheen = pow(1.0 - max(dot(n, v), 0.0), 4.0) * 0.10;                    // 呢子斜着看泛一层白
	vec3 o = c * (WARM * lit * 1.75 + COOL * 2.2 * open) + WARM * sheen * lit * 0.35;
	ALBEDO = show(o, FRAGCOORD.xy);
}
