shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 吊灯：黄铜钟罩，里头烧得亮。镜头太高挡着台面时整盏淡掉。顶点颜色 r：0 罩子，1 灯芯
uniform float seen = 1.0;
varying vec3 wp;
varying vec3 wn;
varying float bulb;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	bulb = COLOR.r;
}

void fragment() {
	if (seen < 0.999 && speck(FRAGCOORD.xy) + 0.5 > seen) discard;
	vec3 n = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	vec3 o;
	if (bulb > 0.5) {
		o = vec3(1.6, 1.30, 0.86);
	} else if (FRONT_FACING) {
		float worn = clouds(vec2(atan(wn.z, wn.x) * 3.0, wp.y * 30.0));
		vec3 brass = mix(lin(vec3(0.27, 0.19, 0.11)), lin(vec3(0.58, 0.43, 0.24)), worn);
		float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
		float up = smoothstep(lamp.y + 0.10, lamp.y, wp.y);
		o = brass * (0.16 + 0.30 * up + 0.25 * max(-n.y, 0.0)) + brass * rim * 0.35;
		o += vec3(1.0, 0.7, 0.36) * smoothstep(lamp.y + 0.010, lamp.y + 0.001, wp.y) * 0.8;
	} else {
		float deep = clamp((wp.y - lamp.y) / 0.16, 0.0, 1.0);
		o = mix(vec3(0.98, 0.70, 0.38), vec3(1.5, 1.2, 0.8), deep) * 0.9;
	}
	ALBEDO = show(o, FRAGCOORD.xy);
}
