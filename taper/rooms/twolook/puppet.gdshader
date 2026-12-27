shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 裁缝，另两种画法用。整个人是暗的，比主角浅一点点，两个人叠在一起分得开；走进那道光里，银发、白衬、剪刃接着亮。料子图、剪刃、挨刀、化掉这几样和她自己的那份一样。
uniform sampler2D cloth : filter_linear_mipmap;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform float glint = 0.0;
uniform vec3 glint_col = vec3(1.0, 0.86, 0.44);
uniform float steel = 0.0;
uniform float flash = 0.0;
uniform float melt = 0.0;
uniform vec3 dark = vec3(0.018);               // 布、浅的料子、擦着边的，各多亮（线性）
uniform vec3 pale_col = vec3(0.075);
uniform vec3 skim = vec3(0.05);
uniform float catch_ = 0.0;

varying vec3 rest;
varying vec3 wp;

void vertex() {
	rest = VERTEX;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (dot(n, v) < 0.0) {
		n = -n;
	}
	vec3 m = mix(texture(cloth, UV).rgb, vec3(0.75, 0.0, 0.0), steel);
	float pale = smoothstep(0.30, 0.60, m.r);
	float s = texture(grain, vec2(rest.x * 1.5 + rest.z * 1.1, rest.y * 0.24)).r - 0.5;
	float up = clamp(n.y * 0.6 + 0.4, 0.0, 1.0);
	float edge = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 2.2) * smoothstep(-0.3, 0.6, n.y);
	vec3 own = mix(dark * (0.75 + 0.6 * up), pale_col * (0.55 + 0.75 * up) * (1.0 + 1.1 * s), max(pale, m.b * 0.8));
	vec3 c = own + skim * edge;
	float side = clamp(dot(n, normalize(vec3(shaft_dir.x, shaft_dir.y, 0.18))) * 0.85 + 0.15, 0.0, 1.0);
	float skin = mix(0.055, 0.62, max(pale, m.b * 0.8));
	c += shaft_col * shaft(at.xy, 0.30) * catch_ * side * skin * (1.0 + 0.8 * s * pale);
	c += (pale_col * 3.0 + shaft_col * 0.10) * flash * (0.30 + 0.70 * max(edge, m.r));
	vec3 o = scr(c / (1.0 + max(c.r - 0.8, 0.0)));
	ALBEDO = mix(o, glint_col, glint * (0.55 + 0.45 * up));
	float h = texture(grain, rest.xy * 0.9 + 0.17).r * 0.7 + 0.3 * clamp(rest.y / 2.6, 0.0, 1.0);
	if (h < melt * 1.15 - 0.02) {
		discard;
	}
}
