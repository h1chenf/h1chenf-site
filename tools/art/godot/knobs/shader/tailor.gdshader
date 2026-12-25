// 裁缝：只在这里换画法，身子和动作不动。三种人物画法看她像不像 3D 人物。
// 颜色压过：银发版的贴图平均饱和 22%，docs/08 最多 15%，不压的话看的是颜色，不是画法。
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_always, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float steel = 0.0; // 1：剪刃
uniform int body = 0; // 0 照常受光，1 三档明暗，2 剪影加边光
uniform float sat = 0.30;
uniform vec3 lamp_dir = vec3(0.4, 0.8, 0.4); // 最近那盏灯在哪边
uniform vec3 lamp_col = vec3(0.0);
uniform vec3 sky = vec3(0.30, 0.34, 0.39); // 头顶的冷光
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying float shut;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	shut = COLOR.r;
}

vec3 bumped(vec3 n, vec3 p, vec2 uv) {
	vec3 a = dFdx(p), b = dFdy(p);
	vec2 s = dFdx(uv), t = dFdy(uv);
	vec3 bp = cross(b, n), ap = cross(n, a);
	vec3 T = bp * s.x + ap * t.x, B = bp * s.y + ap * t.y;
	float k = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
	vec3 m = texture(nrm, uv).xyz * 2.0 - 1.0;
	return normalize(mat3(T * k, B * k, n) * vec3(m.xy * 0.7, m.z));
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	vec3 v = normalize(CAMERA_POSITION_WORLD - world), n = normalize(facing);
	n *= dot(n, v) < 0.0 ? -1.0 : 1.0;
	vec3 flat_n = n;
	float ao = mix(mix(0.22, 1.0, shut), 1.0, steel);
	vec3 t = texture(tex, UV).rgb;
	float l = dot(t, vec3(0.2126, 0.7152, 0.0722));
	float pale = mix(smoothstep(0.16, 0.42, l), 1.0, steel); // 头发、皮肤、衬里、刃是浅的，衣服是深的
	vec3 c;
	float face = max(dot(flat_n, v), 0.0);
	float rim = pow(1.0 - face, 3.0) * smoothstep(0.04, 0.28, face) // 最边上那一丝不算，不然一走就冒白点
			 * smoothstep(-0.2, 0.7, flat_n.y + 0.5 * dot(flat_n, lamp_dir));
	if (body == 0) {
		n = steel > 0.5 ? n : bumped(n, world, UV);
		float top = 0.5 + 0.5 * n.y, side = max(dot(n, lamp_dir), 0.0);
		vec3 base = mix(vec3(l), t, sat) * mix(0.22, 2.2, pale);
		c = base * (sky * (0.25 + 1.3 * top * top) + lamp_col * side * 0.9) * ao;
		c += (sky * 0.10 + lamp_col * 0.10) * rim * ao;
		c += steel * sky * 0.55 * smoothstep(0.2, 0.9, reflect(-v, n).y) * l;
	} else if (body == 1) { // 明暗只剩三档，花纹只留一点，浅的和深的各是一套
		float g = ((0.25 + 1.3 * pow(0.5 + 0.5 * n.y, 2.0)) * 0.45 + dot(lamp_col, vec3(0.33)) * max(dot(n, lamp_dir), 0.0)) * mix(0.55, 1.0, ao);
		float s = fwidth(g) * 0.7 + 0.004;
		float lift = 0.22 + 0.78 * smoothstep(0.36 - s, 0.36 + s, g) + 1.00 * smoothstep(0.62 - s, 0.62 + s, g);
		lift = mix(lift, max(lift, 1.2), steel);
		float tone = mix(0.008, 0.360, smoothstep(0.35, 0.65, pale)) * mix(1.0, clamp(l / mix(0.04, 0.45, pale), 0.5, 1.5), 0.35);
		c = tone * lift * mix(vec3(0.93, 1.0, 1.10), vec3(1.12, 1.0, 0.82), clamp(dot(lamp_col, vec3(0.5)) * max(dot(n, lamp_dir), 0.0), 0.0, 0.7));
	} else { // 近乎剪影：浅的地方只比深的亮一丝，认得出头发和刃，靠边光勾形
		c = mix(vec3(0.0046, 0.0048, 0.0058), vec3(0.0150, 0.0160, 0.0185), pale) * mix(0.6, 1.0, ao);
		c += (sky * 0.80 + lamp_col * 0.55) * smoothstep(0.10, 0.34, rim) * mix(0.55, 1.0, pale) * ao;
	}
	c = mix(c, airy(c, world, CAMERA_POSITION_WORLD), 0.12); // 路上的薄雾垫在人身后，她身上只沾一点
	float y = dot(c, vec3(0.2126, 0.7152, 0.0722)); // 最亮那一档留给灯和预警，她再亮也压在底下
	c *= (min(y, 0.42) + 0.20 * (1.0 - exp(-max(y - 0.42, 0.0) / 0.20))) / max(y, 1e-4);
	ALBEDO = finish(c * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = 1.0;
}
