shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 球杆：皮头、骨箍、枫木前节、深红后把。UV.y 是离杆头几米
uniform float seen = 1.0;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	if (seen < 0.999 && speck(FRAGCOORD.xy) + 0.5 > seen) discard;
	float s = UV.y;
	float turn = UV.x * 6.2832;
	vec3 c;
	float gloss = 0.5;
	if (s < 0.009) { c = lin(vec3(0.23, 0.29, 0.33)); gloss = 0.0; }
	else if (s < 0.032) c = lin(vec3(0.78, 0.75, 0.67));
	else if (s < 0.76) c = mix(lin(vec3(0.60, 0.46, 0.28)), lin(vec3(0.70, 0.56, 0.36)), wave(vec2(s * 14.0, turn * 9.0)));
	else if (s < 0.772) { c = lin(vec3(0.56, 0.44, 0.27)); gloss = 1.0; }
	else {
		float points = step(s - 0.80, 0.16 * abs(fract(turn / 1.5708) * 2.0 - 1.0));      // 后把前头四个尖
		c = mix(lin(vec3(0.27, 0.105, 0.075)), lin(vec3(0.56, 0.38, 0.21)), points * step(0.772, s));
		c *= 0.75 + 0.5 * wave(vec2(s * 20.0, turn * 14.0));
		if (s > 1.02 && s < 1.32) { c = lin(vec3(0.085, 0.08, 0.082)) * (0.7 + 0.6 * step(0.5, fract(s * 260.0))); gloss = 0.12; }
		if (abs(s - 1.017) < 0.0035 || abs(s - 1.323) < 0.0035 || s > 1.452) { c = lin(vec3(0.50, 0.40, 0.25)); gloss = 1.0; }
	}
	vec3 n = normalize(wn);
	vec3 l = normalize(lamp - wp);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	float lit = reach(wp) * smoothstep(-0.1, 1.0, dot(n, l)) * ball_shade(wp, -1);
	vec3 bed = cloth_col(wp.xz) * WARM * reach(vec3(wp.x, 0.0, wp.z)) * max(-n.y, 0.0) * 0.8;
	vec3 o = c * (WARM * lit * 1.45 + COOL * 2.0 + bed);
	o += WARM * pow(max(dot(reflect(-v, n), l), 0.0), 26.0) * gloss * 0.42 * reach(wp);
	ALBEDO = show(o, FRAGCOORD.xy);
}
